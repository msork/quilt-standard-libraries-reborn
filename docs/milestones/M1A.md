# M1A · No-remap toolchain spike

**Complete for the 26.3 smoke test on Linux x86-64.** Select plain Gradle Java
9.9.3, OpenJDK 25 and official Quilt Loader 0.30.2 for the next pilot. The plain
build produced the same SHA-256 on repeat, including with Gradle offline. Its
classpath needs only the verified Minecraft client JAR and official Quilt
Loader at compile time for this probe. Fabric Loom also worked but added
plugin dependencies and JAR manifest attributes. Quilt Loom could not
configure a 26.3 build using this no-remap setup.

## Pinned inputs and checks

Verified on 2026-12-08. The Python runner checks
[the lock](../../spikes/m1a/pins.json) and hashes from Mojang's version and
asset manifests before using downloads. The nine Quilt runtime libraries were
checked against the publishers' Maven SHA-1 sidecars and pinned by SHA-256.
The official Loader JAR also matched the Quilt Meta SHA-256. The Gradle
distribution matched its published SHA-256, and the OpenJDK archive matched
the OpenJDK archive page's checksum. The downloaded and Gradle-resolved
Loom implementation JARs matched their publisher SHA-1 records.

| Input | Hash |
| --- | --- |
| Minecraft 26.3 manifest SHA-1 | `d435b2abfa93b5c4170d29db9c1b1b07d82d4e51` |
| Minecraft 26.3 client SHA-1 | `e877b6a07acd633fb3bb475002175cec036e7b87` |
| Minecraft 26.3 server bundle SHA-1 | `33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c` |
| Quilt Loader 0.30.2 SHA-256 | `273033b1e92793e87f4800b02c6f3d8a89e14cbb71a8087a1f008837f24ab945` |
| OpenJDK 25.0.2+10-69 Linux x64 archive SHA-256 | `555ce0821e4fe175ea50d54518cd6fbece9663c1998de529bc6ce429534457df` |
| Gradle 9.9.3 binary distribution SHA-256 | `4f2135b741f272acc88c168a52202a0a63fceee0cd61ee753da79694cd2b1e4b` |
| Quilt Loom 1.15.1 SHA-1 | `66b6c5d409ddfaf2364390fb6b85fed2a85283f7` |
| Fabric Loom 1.19.7 SHA-1 | `de01de9cbe977a25b64aab1c15c235a5770ae54b` |

Sources are the [Mojang launcher manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json),
[Quilt client profile](https://meta.quiltmc.org/v3/versions/loader/26.3/0.30.2/profile/json),
[Quilt server profile](https://meta.quiltmc.org/v3/versions/loader/26.3/0.30.2/server/json),
[OpenJDK archive](https://jdk.java.net/archive/),
[Gradle distribution checksum](https://services.gradle.org/distributions/gradle-9.9.3-bin.zip.sha256),
[Quilt Loom checksum](https://maven.quiltmc.org/repository/release/org/quiltmc/loom/1.15.1/loom-1.15.1.jar.sha1)
and [Fabric Loom checksum](https://maven.fabricmc.net/net/fabricmc/fabric-loom/1.19.7/fabric-loom-1.19.7.jar.sha1).

## Reproduce

Run from the repository root with Python 3.11+, `tar`, `unzip`, network
access for the first fetch, an available loopback socket and a Linux x86-64
desktop with working Minecraft graphics support. Use a clean cache outside
the checkout. Only pass `--accept-eula` after accepting the
[Minecraft EULA](https://www.minecraft.net/en-us/eula). The runner writes consent
only to fresh disposable server directories. Servers bind an ephemeral
loopback port. The client uses a local smoke-test identity and the official
profile's inherited JVM and game arguments. `ALSOFT_DRIVERS=null` selects
OpenAL's no-output backend for the test.

```bash
runner=spikes/m1a/run.py
cache=/tmp/qsl-m1a

python3 "$runner" --cache "$cache" prepare --assets
python3 "$runner" --cache "$cache" build plain
python3 "$runner" --cache "$cache" build fabric-loom
python3 "$runner" --cache "$cache" build quilt-loom   # expected setup failure
python3 "$runner" --cache "$cache" launch server --control --accept-eula

python3 "$runner" --cache "$cache" launch server --accept-eula
ALSOFT_DRIVERS=null python3 "$runner" --cache "$cache" launch client

python3 "$runner" --cache "$cache" launch server --variant fabric-loom --accept-eula
ALSOFT_DRIVERS=null python3 "$runner" --cache "$cache" launch client --variant fabric-loom

python3 "$runner" --cache "$cache" compare-264 --server-smoke --accept-eula
```

Build logs record Gradle's version, task inventory, `jar --dry-run` and
`clean jar` under `$cache/build-logs/<variant>`. Each runtime prints its
disposable directory and records `command.txt`, `console.log`, the process
exit code and the probe JAR hash when applicable. The build outputs live in
each ignored Gradle build directory. Keep all game downloads, worlds and
launch logs outside Git. The graphical prerequisite is the only client step
that needs host setup. Once a working desktop exists, no interaction with the
game window is required.

## Results

| Variant | Artifact and namespaces | Dedicated server | Client |
| --- | --- | --- | --- |
| Official Quilt profile control | Vanilla 26.3 server bundle with the nine libraries and Quilt Knot server main from Quilt Meta | Ready, stopped via stdin, saved world, exit 0 | Covered by the modded profile runs below |
| Plain Java | `compileJava → processResources → classes → jar`, no remap task. SHA-256 `4f447bcdd81726622ade3396e920db2737aed60d742ef9a5d865af008da3d95d` | Mod discovered, common probe passed, ready, stop and save, exit 0 | Mod discovered, common and client probes passed, render thread ready and stopped, exit 0 |
| Fabric Loom 1.19.7 | `net.fabricmc.fabric-loom`, adds `processIncludeJars` to the plain plan, no remap task. Manifest reports `Fabric-Mapping-Namespace: official`. SHA-256 `ef4b1bc71ca10d5429794de06c51acce7af1ac9f6644a0182aa5bbc19e3894b1` | Same Quilt profile and pass criteria, exit 0 | Same Quilt profile and pass criteria, exit 0 |
| Quilt Loom 1.15.1 | Plugin resolved. `tasks --all` exited 1 during Minecraft setup because configuration `mappings` has no dependencies. | No artifact | No artifact |

No Loom run task was used. The runtime classpath comes from the official 26.3
Quilt launcher profiles and Mojang's client manifest or dedicated-server bundle.
Quilt's common `pre_launch` entrypoint is native. Quilt Loader's own bundled
`ClientModInitializer` compatibility interface dispatches the `client`
entrypoint. Both artifacts use `quilt.mod.json` and ship without a separate
Fabric Loader or Fabric API dependency. The JAR check allows exactly the two
probe class files, the QMJ, the license and the JAR manifest. The client
bytecode references the shipped `net/minecraft/client/Minecraft` class, and
both class files are Java 25 (major 69).

The QMJ needs the legacy literal `net.fabricmc:intermediary` in
`intermediate_mappings` for this Quilt release's parser. Omitting it
selected Hashed and caused mod discovery to fail on both sides. With the
accepted literal, the official 26.3 profile still supplies no Intermediary JAR,
the runtime mapping resolver reports `official` and no `intermediary`
namespace, and the Loader log confirms that it skips remapping.

Observed console markers from `client-k9tc03lu` (plain),
`client-7gcs6oi5` (Fabric Loom), `server-jvaany31` (plain),
`server-1668rfd3` (Fabric Loom) and `server-aaoydzs1` (control):

```text
Loading Minecraft 26.3 with Quilt Loader 0.30.2
Not remapping mods because intermediary is missing!
M1A_COMMON_OK loader=0.30.2 namespace=official java=25

M1A_CLIENT_ENTRYPOINT_OK minecraft=26.3
M1A_CLIENT_READY renderThread=Render thread
Stopping!

Starting minecraft server version 26.3
Done (2.322s)! For help, type "help"
Stopping server
Saving worlds
```

The dedicated runs also verified a saved `world/level.dat` and the absence
of the client entrypoint marker. The control did not contain a probe mod.
The client test exercised resource loading and render-thread shutdown.
Integrated-world and multiplayer joins, Mixin and access-rule checks,
interface injection and the QSL pilot modules remain M1B work.

## Separate Minecraft 26.4 check

Quilt Meta returned HTTP 404 for both client and server profiles on 26.4 for
0.30.2 and 0.31.0-beta.6. A separate unmodded 26.4 dedicated-server experiment
reused the verified 26.3 profile's Quilt libraries and Knot server entrypoint.
The 26.4 server bundle matched Mojang's SHA-1
`61082a6d523bb729ae1e775a0c3c74bdee576c27`. The run reached ready, handled
`stop`, saved the world and exited 0
(`26.4-server-9c59vqt8/console.log`). This establishes a server smoke result
for 0.30.2 with manually supplied 26.4 game inputs. Official 26.4 profiles
and 26.4 client or mod compatibility remain unverified. All spike artifacts
still target 26.3.

## Resolved failures

- The sandbox blocked Gradle's local socket detection and Netty's loopback bind.
  Running the scoped processes with local socket access allowed both to pass.
- The initial unmodded server exited 0 and saved the world but the harness
  required a shutdown message 26.3 does not emit. The final test checks the
  emitted shutdown and save messages plus the actual world metadata file.
- Initial modded launches hit the QMJ Hashed default described above. The client
  crash dialog also reported unavailable GTK look-and-feel libraries after
  that failure. The corrected descriptor finished the graphics and resource
  smoke test and exited 0.
- Quilt Loom remains blocked for the no-remap comparison. Supplying mappings
  would change the experiment, so the reproducible Quilt Loom build preserves
  the configuration failure.
