#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and smoke-test the isolated QSL Reborn M1A probes on Linux x86-64."""
import argparse
import concurrent.futures
import hashlib
import json
import os
import pathlib
import platform
import re
import shlex
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
PINS = json.loads((HERE / "pins.json").read_text())
MC = PINS["minecraft"]["version"]
QUILT = PINS["quilt"]["version"]
META = "https://meta.quiltmc.org/v3/versions/loader"
MOD = "qsl_reborn_m1a"
VARIANTS = ("plain", "fabric-loom", "quilt-loom")


def digest(path, algorithm):
    with path.open("rb") as source:
        return hashlib.file_digest(source, algorithm).hexdigest()


def download(url, path, expected, algorithm="sha1"):
    if path.is_file() and digest(path, algorithm) == expected:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", delete=False) as output:
        temporary = pathlib.Path(output.name)
    try:
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=45) as response, temporary.open("wb") as output:
                    shutil.copyfileobj(response, output)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
        if digest(temporary, algorithm) != expected:
            raise RuntimeError(f"{algorithm} mismatch: {url}")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return path


def artifact(record, path):
    return download(record["url"], path, record["sha1"])


def manifest(cache, version=MC):
    record = PINS["minecraft"]["manifest"] if version == MC else PINS["comparison_26_4_manifest"]
    data = json.loads(artifact(record, cache / f"{version}.json").read_text())
    if data["id"] != version or data["javaVersion"]["majorVersion"] != 25:
        raise RuntimeError("Unexpected Minecraft manifest")
    return data


def profile(cache, side):
    endpoint = "profile/json" if side == "client" else "server/json"
    url = f"{META}/{MC}/{QUILT}/{endpoint}"
    name = "profile.json" if side == "client" else "server-profile.json"
    data = json.loads(download(url, cache / name, PINS["quilt"]["profiles"][side], "sha256").read_text())
    if data["inheritsFrom"] != MC or data["id"] != f"quilt-loader-{QUILT}-{MC}":
        raise RuntimeError("Unexpected official Quilt profile")
    return data


def allowed(rules):
    if not rules:
        return True
    result = False
    for rule in rules:
        system = rule.get("os", {})
        if rule.get("features"):
            continue
        if system.get("name") not in (None, "linux"):
            continue
        if system.get("arch") not in (None, "x86_64", "amd64"):
            continue
        if system.get("version") and not re.search(system["version"], platform.release()):
            continue
        result = rule["action"] == "allow"
    return result


def client_records(game):
    return [library["downloads"]["artifact"] for library in game["libraries"]
            if allowed(library.get("rules")) and "artifact" in library["downloads"]]


def quilt_libraries(cache, data):
    paths = []
    for item in data["libraries"]:
        group, module, version = item["name"].split(":")
        if module in {"fabric-loader", "fabric-api", "intermediary", "hashed"}:
            raise RuntimeError(f"Forbidden profile dependency: {item['name']}")
        relative = f"{group.replace('.', '/')}/{module}/{version}/{module}-{version}.jar"
        expected = PINS["quilt"]["library_sha256"][item["name"]]
        path = cache / "profile-libraries" / relative
        paths.append(download(item["url"] + relative, path, expected, "sha256"))
    return paths


def fetch_client(cache, game, assets):
    records = [(record, cache / "client-libraries" / record["path"]) for record in client_records(game)]
    logging = game["logging"]["client"]["file"]
    records.append((logging, cache / logging["id"]))
    if assets:
        index = game["assetIndex"]
        asset_index = artifact(index, cache / "assets" / "indexes" / (index["id"] + ".json"))
        hashes = {entry["hash"] for entry in json.loads(asset_index.read_text())["objects"].values()}
        for sha in sorted(hashes):
            relative = sha[:2] + "/" + sha
            records.append(({"url": "https://resources.download.minecraft.net/" + relative, "sha1": sha},
                            cache / "assets" / "objects" / relative))
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        list(pool.map(lambda item: artifact(*item), records))


def tools(cache):
    jdk = PINS["java"]["linux_x64"]
    home = cache / f"jdk-{jdk['version']}"
    if not (home / "bin/javac").is_file():
        archive = download(jdk["url"], cache / "jdk.tar.gz", jdk["sha256"], "sha256")
        subprocess.run(["tar", "-xzf", archive, "-C", cache], check=True)
    gradle = PINS["gradle"]
    executable = cache / f"gradle-{gradle['version']}" / "bin/gradle"
    if not executable.is_file():
        archive = download(gradle["mirror"], cache / "gradle.zip", gradle["checksum"], "sha256")
        subprocess.run(["unzip", "-qo", archive, "-d", cache], check=True)
    return home, executable


def prepare(cache, assets):
    game = manifest(cache)
    for side in ("client", "server"):
        artifact(game["downloads"][side], cache / f"{side}.jar")
        quilt_libraries(cache, profile(cache, side))
    tools(cache)
    fetch_client(cache, game, assets)
    print(f"Verified 26.3 and Quilt {QUILT} runtime inputs in {cache}", flush=True)


def report_command(command, log):
    with log.open("w") as output:
        output.write(shlex.join(map(str, command)) + "\n")
        output.flush()
        result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, check=False)
    print(f"{log}: exit {result.returncode}", flush=True)
    result.check_returncode()


def build(cache, variant):
    home, gradle = tools(cache)
    client = artifact(manifest(cache)["downloads"]["client"], cache / "client.jar")
    loader = next(path for path in quilt_libraries(cache, profile(cache, "client"))
                  if path.name == f"quilt-loader-{QUILT}.jar")
    project = HERE / variant
    logs = cache / "build-logs" / variant
    logs.mkdir(parents=True, exist_ok=True)
    command = ["env", f"JAVA_HOME={home}", f"GRADLE_USER_HOME={cache / 'gradle-homes' / variant}",
               gradle, "--no-daemon", "--max-workers=4", "--console=plain", "-p", project,
               f"-PquiltLoaderJar={loader}", f"-PminecraftClientJar={client}"]
    if variant == "plain":
        command.append("--offline")
    report_command([*command, "--version"], logs / "version.log")
    if variant != "plain":
        plugin = PINS["loom"][variant]
        download(plugin["url"], cache / f"{variant}.jar", plugin["sha1"])
    report_command([*command, "tasks", "--all"], logs / "tasks.log")
    report_command([*command, "jar", "--dry-run"], logs / "jar-plan.log")
    if re.search(r"(?im)^:.*remap", (logs / "jar-plan.log").read_text()):
        raise RuntimeError("The JAR task graph would remap; refusing to execute it")
    report_command([*command, "clean", "jar"], logs / "jar.log")
    if variant != "plain":
        plugin = PINS["loom"][variant]
        filename = plugin["url"].rsplit("/", 1)[-1]
        resolved = list((cache / "gradle-homes" / variant).rglob(filename))
        if not resolved or any(digest(path, "sha1") != plugin["sha1"] for path in resolved):
            raise RuntimeError("Could not verify Gradle's resolved Loom plugin")
    jar = project / "build/libs/qsl-reborn-m1a-1.0.0.jar"
    inspect_jar(jar)
    print(f"{digest(jar, 'sha256')}  {jar}")


def inspect_jar(jar):
    classes = {"org/quiltmc/reborn/spike/" + name + ".class" for name in ("CommonProbe", "ClientProbe")}
    with zipfile.ZipFile(jar) as archive:
        entries = [entry for entry in archive.namelist() if not entry.endswith("/")]
        required = classes | {"META-INF/MANIFEST.MF", "LICENSE", "quilt.mod.json"}
        if sorted(entries) != sorted(required):
            raise RuntimeError(f"Unexpected JAR entries: {entries}")
        metadata = json.loads(archive.read("quilt.mod.json"))["quilt_loader"]
        if metadata["id"] != MOD or metadata.get("intermediate_mappings") != "net.fabricmc:intermediary":
            raise RuntimeError("Invalid spike metadata")
        client = archive.read("org/quiltmc/reborn/spike/ClientProbe.class")
        if b"net/minecraft/client/Minecraft" not in client or b"net/minecraft/class_" in client:
            raise RuntimeError("Client probe is outside the shipped namespace")
        if any(archive.read(name)[6:8] != bytes((0, 69)) for name in classes):
            raise RuntimeError("Expected Java 25 class files")


def substitute(items, values):
    arguments = []
    for item in items:
        if isinstance(item, dict):
            if not allowed(item.get("rules")):
                continue
            item = item["value"]
        for arg in [item] if isinstance(item, str) else item:
            arguments.append(re.sub(r"\$\{([^}]+)}", lambda match: str(values[match[1]]), arg))
    return arguments


def launch(cache, side, jar, accept_eula, game_version=MC):
    if side == "server" and not accept_eula:
        raise RuntimeError("Accept the Minecraft EULA before passing --accept-eula")
    home, _ = tools(cache)
    game, quilt = manifest(cache, game_version), profile(cache, side)
    libraries = quilt_libraries(cache, quilt)
    name = side if game_version == MC else f"{game_version}-{side}"
    original = artifact(game["downloads"][side], cache / f"{name}.jar")
    run_dir = pathlib.Path(tempfile.mkdtemp(prefix=f"{name}-", dir=cache))
    if jar:
        inspect_jar(jar)
        (run_dir / "mods").mkdir()
        shutil.copyfile(jar, run_dir / "mods" / jar.name)
        (run_dir / "mod.sha256").write_text(digest(jar, "sha256") + "\n")
    launch_args = [home / "bin/java", "-Xmx2G"]
    classpath = [*libraries, original]
    if side == "server":
        (run_dir / "eula.txt").write_text("eula=true\n")
        (run_dir / "server.properties").write_text(
            "server-ip=127.0.0.1\nserver-port=0\nview-distance=2\n"
            "simulation-distance=2\nonline-mode=false\nenable-query=false\nenable-rcon=false\n")
        launch_args += ["--enable-native-access=ALL-UNNAMED", "-cp", os.pathsep.join(map(str, classpath)),
                        quilt["mainClass"], "nogui"]
    else:
        fetch_client(cache, game, assets=True)
        classpath += [cache / "client-libraries" / record["path"] for record in client_records(game)]
        values = {
            "natives_directory": run_dir / "natives", "launcher_name": "qsl-reborn-m1a", "launcher_version": "1",
            "classpath": os.pathsep.join(map(str, classpath)), "auth_player_name": "QslSmokeTest",
            "version_name": quilt["id"], "game_directory": run_dir, "assets_root": cache / "assets",
            "assets_index_name": game["assetIndex"]["id"], "auth_uuid": "0" * 32, "auth_access_token": "0",
            "clientid": "0", "auth_xuid": "0", "version_type": quilt["type"],
        }
        launch_args += substitute(game["arguments"]["jvm"] + quilt["arguments"]["jvm"], values)
        launch_args += [game["logging"]["client"]["argument"].replace(
            "${path}", str(cache / game["logging"]["client"]["file"]["id"]))]
        launch_args += ["-Dqsl.reborn.m1a.autoStop=true", quilt["mainClass"]]
        launch_args += substitute(game["arguments"]["game"] + quilt["arguments"]["game"], values)
    log = run_dir / "console.log"
    (run_dir / "command.txt").write_text(shlex.join(map(str, launch_args)) + "\n")
    print(f"Launching Minecraft {game_version} using the 26.3 Quilt {side} profile inputs: {run_dir}", flush=True)
    with log.open("w") as output, subprocess.Popen(launch_args, cwd=run_dir, stdout=output,
                                                   stderr=subprocess.STDOUT, stdin=subprocess.PIPE) as process:
        try:
            if side == "server":
                deadline = time.monotonic() + 180
                while process.poll() is None and time.monotonic() < deadline:
                    if re.search(r'Done \([^)]+\)! For help', log.read_text(errors="replace")):
                        process.stdin.write(b"stop\n")
                        process.stdin.flush()
                        break
                    time.sleep(0.5)
                else:
                    raise RuntimeError(f"Dedicated server did not reach ready state; see {log}")
            process.wait(timeout=180)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            (run_dir / "exit-code.txt").write_text(str(process.returncode) + "\n")
    contents = log.read_text(errors="replace")
    markers = [f"Loading Minecraft {game_version} with Quilt Loader {QUILT}",
               "Not remapping mods because intermediary is missing!"]
    if jar:
        markers += [MOD, "M1A_COMMON_OK loader=0.30.2 namespace=official java=25"]
    if side == "server":
        markers += ["Stopping server", "Saving worlds"]
        if not (run_dir / "world/level.dat").is_file():
            raise RuntimeError(f"Server did not save world metadata; see {log}")
        if "M1A_CLIENT_ENTRYPOINT_OK" in contents:
            raise RuntimeError("Client entrypoint executed on the dedicated server")
    else:
        markers += ["M1A_CLIENT_ENTRYPOINT_OK minecraft=26.3", "M1A_CLIENT_READY renderThread=", "Stopping!"]
    missing = [marker for marker in markers if marker not in contents]
    if (process.returncode or missing or "M1A_CLIENT_PROBE_FAILED" in contents
            or any((run_dir / "crash-reports").glob("*"))):
        raise RuntimeError(f"Launch verification failed, exit={process.returncode}, missing={missing}; see {log}")
    print(f"PASS {side}: exit=0, required markers present; {log}", flush=True)


def compare_264():
    for version, suffix in [(QUILT, "profile/json"), (QUILT, "server/json"),
                            ("0.31.0-beta.6", "profile/json"), ("0.31.0-beta.6", "server/json")]:
        url = f"{META}/26.4/{version}/{suffix}"
        try:
            with urllib.request.urlopen(url, timeout=20) as response:
                data = json.load(response)
                print(f"{response.status} {url} ({data.get('id')}, {data.get('mainClass')})")
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            print(f"404 {url}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=pathlib.Path, required=True,
                        help="Disposable directory outside the source checkout")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare").add_argument("--assets", action="store_true")
    sub.add_parser("build").add_argument("variant", choices=VARIANTS)
    runtime = sub.add_parser("launch")
    runtime.add_argument("side", choices=("client", "server"))
    runtime.add_argument("--variant", choices=VARIANTS, default="plain")
    runtime.add_argument("--control", action="store_true", help="Run the dedicated server without a mod")
    runtime.add_argument("--accept-eula", action="store_true")
    comparison = sub.add_parser("compare-264")
    comparison.add_argument("--server-smoke", action="store_true",
                            help="Launch unmodded 26.4 with the verified Loader and 26.3 profile inputs")
    comparison.add_argument("--accept-eula", action="store_true")
    args = parser.parse_args()
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        parser.error("This spike pins the Linux x86-64 toolchain")
    cache = args.cache.resolve()
    if cache.is_relative_to(HERE.parent.parent):
        parser.error("Use a cache outside the repository")
    cache.mkdir(parents=True, exist_ok=True)
    if args.command == "prepare":
        prepare(cache, args.assets)
    elif args.command == "build":
        build(cache, args.variant)
    elif args.command == "launch":
        if args.control and args.side != "server":
            parser.error("The unmodded control is a dedicated server test")
        jar = HERE / args.variant / "build/libs/qsl-reborn-m1a-1.0.0.jar"
        launch(cache, args.side, None if args.control else jar, args.accept_eula)
    else:
        compare_264()
        if args.server_smoke:
            launch(cache, "server", None, args.accept_eula, game_version="26.4")


if __name__ == "__main__":
    main()
