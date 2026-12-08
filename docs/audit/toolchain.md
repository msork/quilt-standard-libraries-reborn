# Toolchain evidence for Minecraft 26.3

Verified on 2026-12-08. The user-selected stable target is **26.3**.
Mojang's launcher manifest reports 26.4 as the newer stable release.

| Component | Verified evidence | M1 selection |
| --- | --- | --- |
| Minecraft Java | 26.3 is a Mojang release dated 2026-09-15. Its per-version manifest specifies Java 25 and has client/server downloads with no mapping downloads. | Pin 26.3 and verify Mojang's download hashes. |
| Official Quilt Loader | Quilt Meta marks 26.3 stable and serves a 26.3 launcher profile for Loader 0.30.2. The official 0.31.0-beta.6 profile also exists. Both use Quilt Knot and omit the Hashed/Intermediary artifacts present in the 1.21.5 control profile. | Use 0.30.2. Keep the beta for a documented comparison if needed. |
| Java | Local OpenJDK reports 25.0.5.1 and the game metadata requires major version 25. | Use JDK 25 for Gradle, compilation and runtime. Pin the vendor and patch version in CI after the spike. |
| Gradle | Gradle's compatibility table lists 9.1.0 as the first release supporting Java 25 for the daemon and toolchains. The official current endpoint reports 9.9.3. | Start with 9.9.3 and verify its distribution checksum. |
| Quilt Loom | Quilt's release Maven lists 1.15.1. Gradle module metadata declares plugin API 9.2.0 and JVM 21 for runtime variants. | Evaluate setup of an official Quilt test mod and inspect the tasks and namespaces actually used. |
| Fabric Loom | Fabric Maven lists 1.19.7 as the newest stable numeric version. Its module metadata declares Gradle plugin API 9.8.0 and JVM 25. 1.20.0-alpha.37 is a prerelease. | Try 1.19.7 with the unobfuscated plugin for dependency preparation, compile and packaging. Launch with Quilt separately. |

Sources: [Mojang launcher manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json),
[Minecraft 26.3 release](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-3),
[Quilt 26.3 profile](https://meta.quiltmc.org/v3/versions/loader/26.3/0.30.2/profile/json),
[Quilt Loader index](https://meta.quiltmc.org/v3/versions/loader),
[Gradle compatibility](https://docs.gradle.org/current/userguide/compatibility.html),
[Gradle current release](https://services.gradle.org/versions/current),
[Quilt Loom metadata](https://maven.quiltmc.org/repository/release/org/quiltmc/loom/maven-metadata.xml),
[Fabric Loom metadata](https://maven.fabricmc.net/net/fabricmc/fabric-loom/maven-metadata.xml).
The [evidence record](toolchain.json) preserves exact artifact identifiers and
the metadata fields used here.

## Feasibility

Mojang ships original class and member names from 26.1 onward. Fabric Loom
documents `net.fabricmc.fabric-loom` for these versions, with plain dependency
configurations and `jar` output. For the 26.3 target, direct compile and
packaging in Mojang's shipped namespace are credible. Loader discovery,
access rules, Mixin application, interface injection and runtime launch are
still untested. Fabric Loom's documented run configurations target Fabric
Loader. Validate the Quilt launch independently before adopting that path.
[Mojang obfuscation announcement](https://www.minecraft.net/en-us/article/removing-obfuscation-in-java-edition),
[Fabric Loom documentation](https://docs.fabricmc.net/develop/loom/).

The historical build uses Gradle 8.11, Java 21, Quilt Loom 1.8.5,
Quilt Loader 0.27.1, Quilt Mappings build 7 and Intermediary metadata. Its main
obstacles are `RemapJarTask` and nested remapped testmod outputs in the
convention plugins, generated QMJ with an Intermediary declaration, Mixin
refmaps, namespace headers in access wideners, injected interfaces, and
`ClassAnalysisUtils`' dependency on internal named-Minecraft providers.
Revisit each at the spike boundary. Keep historical mapping inputs available
for translating old source and signatures once. The target artifacts should
link directly to the shipped namespace.

For Loom-free comparison, use a minimal Java build with Mojang-provided
artifacts and an official Quilt launcher profile. Explicitly test client and
dedicated-server classpaths, side filtering, Loader arguments, resources and
test packaging. The server download is a launcher bundle, so verify which
embedded runtime artifact supplies the compile classes.
