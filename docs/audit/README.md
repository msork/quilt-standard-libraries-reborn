# M0 upstream and source audit

Observed on 2026-12-08. The import uses upstream's default tip
`fef35afe5fb046e6339a3dfc8478a65b5bfce3bc` on `1.21.5` as the parent of
the bootstrap. The full fetch retains 12 branch tips and 122 tags with their
original objects. The destination had no advertised refs before bootstrap.

## Across upstream versions

“Included” is derived from the settings declaration, a module build file and
the absence of a module or library `DISABLE` marker. It describes Gradle
project selection. Runtime coverage and publication availability are separate
questions.

| Upstream branch | Tip | Libraries | Modules present | Included | Java API paths |
| --- | --- | ---: | ---: | ---: | ---: |
| 1.17 | 3a7c6fa1 | 1 | 2 | 2 | 3 |
| 1.17.1 | 98615b9e | 4 | 4 | 4 | 21 |
| 1.18 | 5d241174 | 8 | 20 | 20 | 124 |
| 1.19 | 0fac7a67 | 10 | 34 | 34 | 181 |
| 1.19.3 | 4af2e479 | 10 | 36 | 34 | 198 |
| 1.19.4 | ff5d1124 | 10 | 37 | 35 | 226 |
| 1.20 | 6552aac6 | 10 | 37 | 35 | 226 |
| 1.20.2 | d3f154e4 | 10 | 33 | 31 | 233 |
| 1.20.3 | 1f42bb80 | 10 | 33 | 31 | 233 |
| 1.20.6 | ad2808d1 | 10 | 32 | 2 | 230 |
| 1.21 | 871ca7ab | 10 | 32 | 30 | 231 |
| 1.21.5 | fef35afe | 10 | 32 | 30 | 232 |

The 122 tags cover the historical 1.18.2–1.20.1 release lines and their
pre-releases. Each has an object ID and peeled commit in the inventory, with
source snapshots shared where refs point to the same commit. Use `1.20`
for the broader set of modules, `1.20.3` for the last pre-1.20.6 baseline,
and `1.21.5` for the most recent upstream implementations.

The `1.20` branch contains advancement, entity, entity networking, point of
interest, vehicle and villager module paths absent from `1.21.5`. Some
functionality moved into entity extensions. Review API declarations and mod IDs
before assigning a successor to each historical module. The `1.20.3` branch
still has advancement, and 21 of its API source paths are absent from the
latest branch. Commit [ad2808d1](https://github.com/QuiltMC/quilt-standard-libraries/commit/ad2808d1a02b92dcdc1a5cdecd9b6dc4fc5f38fa)
marks the narrow 1.20.6 configuration. Later branches restore 30 modules in
settings. The current markers disable Item Group and the Misc library's
DataFixerUpper module. The DFU test configurations also leave Databreaker
and LazyDFU optional versions empty.

## Pull requests and continuations

The [GitHub metadata snapshot](github.json) records all 249 visible upstream
PRs and 84 direct forks returned by the API. Read the following port and
regression leads before changing the same areas.

- [#372](https://github.com/QuiltMC/quilt-standard-libraries/pull/372) and
  [#375](https://github.com/QuiltMC/quilt-standard-libraries/pull/375) document
  the narrow transition to 1.20.6 and partial 1.21 restoration.
- [#388](https://github.com/QuiltMC/quilt-standard-libraries/pull/388) is the
  merged 1.21.5 port. [#393](https://github.com/QuiltMC/quilt-standard-libraries/pull/393)
  is an open 1.21.6 port with 52 changed files. Review it for Minecraft signature
  and packaging changes.
- [#382](https://github.com/QuiltMC/quilt-standard-libraries/pull/382) and
  [#383](https://github.com/QuiltMC/quilt-standard-libraries/pull/383) identify
  interface injection and status effect regressions to carry forward. Open
  [#394](https://github.com/QuiltMC/quilt-standard-libraries/pull/394) and
  [#396](https://github.com/QuiltMC/quilt-standard-libraries/pull/396) cover
  status effect removal reasons and a proposed Registry Builder API.
- [#399](https://github.com/QuiltMC/quilt-standard-libraries/pull/399),
  [#400](https://github.com/QuiltMC/quilt-standard-libraries/pull/400) and
  [#401](https://github.com/QuiltMC/quilt-standard-libraries/pull/401) inform
  QFAPI integration and multiplayer and integrated-server smoke tests.

Olafcio1's fork has an unchanged default tip and a
[1.21.11 branch two commits ahead](https://github.com/Olafcio1/quilt-standard-libraries/compare/1.21.5...1.21.11).
It offers a pre-unobfuscation comparison. The remaining fork rows are a
metadata census, with recent push dates and default branches for follow-up.
A GitHub name/description search and public web search produced no independently
verified 26.3 QSL continuation. This search can miss renamed, unindexed or
nonpublic work.

[Quilted Fabric API](https://github.com/QuiltMC/quilted-fabric-api) is a
related official project and a historical interoperability reference.
QuiltMC retired QSL, QFAPI and QKL for 26.1 onward and kept older releases
in maintenance. Its announcement explains the separate official Loader path.
[QuiltMC announcement](https://quiltmc.org/en/blog/2026-02-03-non-obfuscated-updates/)

## Reading and checking the inventory

[`inventory.json`](inventory.json) maps each ref to a commit, then each
snapshot to shared file sets with original paths and Git blob IDs. Use `git show <commit>:<path>` for source or
`git cat-file -p <blob>` for original bytes. It includes source declarations
in `api` packages, test sources and fixtures, access rules, mixin classes and
configurations, metadata, build declarations, disable markers and Java notice
lines. Checked-in descriptors are parsed when they are strict JSON. Other
descriptors are preserved as text. For generated descriptors, consult matched
module build source and the convention code at the same commit.

The Java index records declaration line numbers and method parameter types.
It includes non-private declarations in API packages to preserve candidates for
review. It is a syntax index, so inherited members, visibility via enclosing
types, bytecode signatures and behavior require separate checks. Inclusion is
static, with no Gradle evaluation. Conditional declarations, optional tests and
disabled code still need execution against the selected M1 environment.

Run `python3 docs/audit/inventory.py --check` from a full clone with Python 3
and JDK 25. A new clone of Reborn needs the upstream remote and
`git fetch upstream --tags` to reproduce the historical inventory.
