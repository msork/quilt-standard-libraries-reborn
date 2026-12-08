# Source and redistribution audit

The imported QSL tree is licensed under [Apache-2.0](../../LICENSE).
The upstream license remains byte-identical. The audit records Java source
notice lines by Git blob. Current notices name The Quilt Project, FabricMC,
and zml and Colonel contributors. Retain their per-file notices and the
header template in `codeformat/HEADER`. The Gradle scripts and wrapper have
their own original authors' notices. The DCO document retains its Linux
Foundation and contributor copyright. The audited upstream refs have a root
`LICENSE` and no standalone upstream `NOTICE` file.

For source or binary redistribution, provide the Apache license, retain
applicable copyright, patent, trademark and attribution notices in distributed
source, and prominently identify changed files. If a component includes a
NOTICE file, carry its applicable attribution notices in a permitted location.
Retain dependency notices for any vendored or embedded component. Release
branding must identify the continuation as unofficial. Preserve upstream
names where they identify the origin of existing code.
[Apache License 2.0, sections 4 and 6](https://www.apache.org/licenses/LICENSE-2.0).

## Dependency scopes

| Scope | Evidence and redistribution handling |
| --- | --- |
| Historical build | Gradle wrapper and Gradle, Quilt Loom, Indra Git, Yumi Gradle Licenser, ASM and Quilt Parsers are declared in the wrapper and `build-logic`. Quilt Parsers JSON 0.2.1's POM declares Apache-2.0. Quilt Loom's source repository lists MIT for the wrapper project. Check the artifact and Fabric Loom submodule notices before bundling either tool. Resolve the dynamic Yumi version and verify Indra Git from the resolved plugin artifact if distributed. |
| Official 26.3 runtime profile | Quilt Loader 0.30.2 and the Quilt JSON5 and Quilt Config JARs contain Apache-2.0 license files. The published POMs omit their license declarations. The profile uses ASM 9.10.1 under BSD-3-Clause and the Fabric Sponge Mixin POM declares MIT. See the exact coordinates and hashes in [toolchain.json](toolchain.json). |
| Test | The historical module convention declares Quilt Loader JUnit and Mockito 5.4.0, whose POM declares MIT, plus project test mods. DFU configuration names optional LazyDFU and Databreaker integrations. If these run or ship, inventory their resolved versions, transitive dependencies and artifact notices. |
| Minecraft | Fetch game binaries and associated libraries from Mojang for local testing under the applicable terms. Keep vanilla JARs, extracted Minecraft classes, decompiled sources, game assets and patched game binaries out of Git and release artifacts. Java 26.3's readable bytecode and names leave the distribution terms in force. |

Dependency verification sources include the
[official Quilt profile](https://meta.quiltmc.org/v3/versions/loader/26.3/0.30.2/profile/json),
[Quilt Loom sources](https://github.com/QuiltMC/quilt-loom),
[ASM license](https://asm.ow2.io/license.html),
[Mockito license](https://github.com/mockito/mockito/blob/main/LICENSE),
[Fabric Sponge Mixin POM](https://maven.fabricmc.net/net/fabricmc/sponge-mixin/0.17.4+mixin.0.8.7/sponge-mixin-0.17.4+mixin.0.8.7.pom),
[Minecraft EULA](https://www.minecraft.net/en-us/eula) and
[Minecraft Usage Guidelines](https://www.minecraft.net/en-us/usage-guidelines).

M0 distributes the audited source history and documentation. Before releasing
binaries, resolve the final build, test and runtime graphs, record selected
versions and checksums, and inspect the actual published POMs, nested JAR
contents, bundled Gradle tooling and corresponding license files. Include
required companion notices and check that generated metadata and assets
attribute the correct source. Both inherited publication workflows are
restricted to the original upstream repository during bootstrap.
