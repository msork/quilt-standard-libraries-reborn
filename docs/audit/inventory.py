#!/usr/bin/env python3
"""Generate a reproducible source inventory without checking out or building old refs."""

import argparse
import collections
import hashlib
import json
import pathlib
import re
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def tree(commit):
    for entry in git("ls-tree", "-rz", commit).split(b"\0"):
        if entry:
            metadata, path = entry.decode().split("\t", 1)
            _, kind, oid = metadata.split()
            if kind == "blob":
                yield path, oid


def read_blobs(oids):
    output = subprocess.run(
        ["git", "cat-file", "--batch"], input="".join(f"{oid}\n" for oid in sorted(oids)).encode(),
        stdout=subprocess.PIPE, check=True, cwd=ROOT,
    ).stdout
    blobs = {}
    offset = 0
    while offset < len(output):
        end = output.index(b"\n", offset)
        oid, kind, size = output[offset:end].decode().split()
        assert kind == "blob"
        start = end + 1
        offset = start + int(size) + 1
        blobs[oid] = output[start:offset - 1].decode()
    return blobs


def roles(path):
    parts = path.split("/")
    name = parts[-1]
    result = []
    if name == "DISABLE":
        result.append("disable_marker")
    if (re.search(r"(?:license|notice|copyright|copying)", name, re.I) and not name.endswith(".java")
            or name in {"HEADER", "DEVELOPER_CERTIFICATE_OF_ORIGIN.md", "gradlew", "gradlew.bat"}):
        result.append("license_or_notice")
    if name in {"build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts",
                "gradle.properties", "gradle-wrapper.properties", "Versions.java"} or name.endswith(".toml") or path.startswith(".github/workflows/"):
        result.append("build")
    if re.fullmatch(r"library/[^/]+/[^/]+/build\.gradle(?:\.kts)?", path):
        result.append("module_build")
    if name in {"fabric.mod.json", "quilt.mod.json"}:
        result.append("mod_metadata")
    if name.endswith((".mixins.json", ".mixin.json")):
        result.append("mixin_config")
    if name.endswith((".accesswidener", ".classtweaker")):
        result.append("access_rules")
    if name.endswith(".java") and "main" in parts and "api" in parts:
        result.append("api_source")
    if name.endswith(".java") and any(part in {"mixin", "mixins"} for part in parts):
        result.append("mixin_source")
    if re.search(r"/src/(?:test[^/]*|gametest[^/]*)/", "/" + path, re.I):
        result.append("test")
    return result


def module_index(paths, settings):
    libraries = {path.split("/")[1]: path for path in paths
                 if re.fullmatch(r"library/[^/]+/build\.gradle(?:\.kts)?", path)}
    modules = {}
    for path in paths:
        if not re.fullmatch(r"library/[^/]+/[^/]+/build\.gradle(?:\.kts)?", path):
            continue
        directory = path.rsplit("/", 1)[0]
        library = directory.split("/")[1]
        markers = [directory + "/DISABLE", f"library/{library}/DISABLE"]
        blockers = [marker for marker in markers if marker in paths]
        modules[directory] = {
            "build": path,
            "status": "disabled" if blockers else "included_by_settings" if library in settings else "review_settings",
            "disable_markers": blockers,
        }
    return libraries, modules


def parse_data(source):
    # Quilt metadata from older refs sometimes uses JSON5. Preserve it verbatim on parse failure.
    try:
        return {"json": json.loads(source)}
    except ValueError:
        return {"source": source}


def build_evidence(source):
    pattern = re.compile(
        r"dependencies|entrypoints|values\s*=|\bid\s*=|libraryName|moduleName|jars\s*=|"
        r"depends|\b(?:api|implementation|compileOnly|runtimeOnly|include|minecraft|mappings|provides)\b|"
        r"mixins?|accessWidener|injectedInterface|disable|optional|enabled|\bpublishing?\b|:.*:", re.I,
    )
    return [[number, line.strip()] for number, line in enumerate(source.splitlines(), 1) if pattern.search(line)]


def api_declarations(api_oids, blobs):
    records = collections.defaultdict(list)
    with tempfile.TemporaryDirectory(prefix="qsl-api-") as directory:
        for oid in api_oids:
            pathlib.Path(directory, oid + ".java").write_text(blobs[oid], encoding="utf-8")
        result = subprocess.check_output(["java", str(HERE / "ApiIndex.java"), directory], text=True)
        for row in result.splitlines():
            oid, line, kind, name = row.split("\t", 3)
            records[oid].append([int(line), kind, name])
    return records


def inventory():
    refs = git("for-each-ref", "--format=%(refname)", "refs/remotes/upstream", "refs/tags").decode().splitlines()
    snapshots, ref_index, contents, file_sets = {}, {}, {}, {}
    api_oids, all_sources = set(), set()
    for ref in refs:
        if ref == "refs/remotes/upstream/HEAD":
            continue
        commit, obj = (git("rev-parse", revision).decode().strip() for revision in (ref + "^{}", ref))
        ref_index[ref] = {"object": obj, "commit": commit}
        if commit in snapshots:
            continue
        paths = dict(tree(commit))
        selected = {}
        for path, oid in paths.items():
            labels = roles(path)
            if path.endswith(".java"):
                all_sources.add(oid)
                if not labels:
                    labels.append("java_source")
            if not labels:
                continue
            selected[path] = oid
            data = contents.setdefault(oid, set())
            data.update(labels)
            if "api_source" in labels:
                api_oids.add(oid)
        settings = git("show", commit + ":settings.gradle").decode()
        declared_libraries = re.findall(r'^\s*library\(["\']([^"\']+)', settings, re.M)
        libraries, modules = module_index(paths, declared_libraries)
        file_groups = collections.defaultdict(dict)
        for path, oid in selected.items():
            group = "/".join(path.split("/", 3)[:3]) if path.startswith("library/") else ""
            file_groups[group][path] = oid
        snapshot_sets = {}
        for group, files in file_groups.items():
            key = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
            file_sets[key] = files
            snapshot_sets[group] = key
        snapshots[commit] = {
            "libraries": libraries,
            "settings_libraries": declared_libraries,
            "modules": modules,
            "file_sets": snapshot_sets,
        }

    textual = {"build", "mod_metadata", "mixin_config", "access_rules"}
    blobs = read_blobs(all_sources | {oid for oid, labels in contents.items() if labels & textual})
    declarations = api_declarations(api_oids, blobs)
    details = {}
    for oid, labels in sorted(contents.items()):
        data = {"roles": sorted(labels)}
        source = blobs.get(oid, "")
        if "build" in labels:
            data["matched_lines"] = build_evidence(source)
        if "module_build" in labels:
            # Preserve multiline entrypoint lists, conditional dependencies and aliases.
            data["source"] = source
        if labels & {"mod_metadata", "mixin_config"}:
            data.update(parse_data(source))
        if "access_rules" in labels:
            data["source"] = source
        if "api_source" in labels:
            data["declarations"] = declarations[oid]
        if source and labels & {"mixin_source", "test"}:
            data["annotations"] = [[i, line.strip()] for i, line in enumerate(source.splitlines(), 1)
                                   if line.lstrip().startswith("@")]
        details[oid] = data

    notices = {}
    for oid in sorted(all_sources):
        lines = [line.strip() for line in blobs[oid].splitlines()
                 if re.search(r"Copyright|SPDX-License-Identifier", line) and "copyright owner" not in line]
        if lines:
            notices[oid] = sorted(set(lines))
    return {"schema": 1, "upstream": "https://github.com/QuiltMC/quilt-standard-libraries",
            "refs": ref_index, "snapshots": snapshots, "file_sets": file_sets,
            "blobs": details, "java_notice_blobs": notices}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the committed inventory against local upstream refs")
    args = parser.parse_args()
    output = HERE / "inventory.json"
    index = inventory()
    # Keep one record per line while deduplicating shared paths via blob IDs.
    groups = []
    for section, value in index.items():
        if isinstance(value, dict):
            records = ",\n".join(f"    {json.dumps(key)}: {json.dumps(record, sort_keys=True, ensure_ascii=False)}"
                                 for key, record in sorted(value.items()))
            groups.append(f'  "{section}": {{\n{records}\n  }}')
        else:
            groups.append(f'  "{section}": {json.dumps(value)}')
    data = "{\n" + ",\n".join(groups) + "\n}\n"
    if args.check:
        if output.read_text(encoding="utf-8") != data:
            parser.exit(1, "Inventory differs from the fetched refs.\n")
    else:
        output.write_text(data, encoding="utf-8")


if __name__ == "__main__":
    main()
