# Roadmap

## M0 · Provenance, source audit and port plan

Import the upstream graph, retain the published refs, compare old and new
branches and record the version, licensing and source audits. Local validation
covers repository integrity and inventory regeneration.

## M1 · Prove the 26.3 toolchain

Use isolated Gradle builds or worktrees with disposable Gradle homes and legal
local game installations. Log exact versions, artifact hashes, commands, exit
statuses and test evidence.

1. Create a minimal Quilt mod using Java 25, Quilt Loader 0.30.2 and 26.3.
   Start with a QMJ initializer and one observable assertion on each side.
   Boot from the official Quilt metadata as the control.
2. Test Quilt Loom 1.15.1 and Fabric Loom 1.19.7 independently with Gradle
   9.9.3. Inspect Gradle tasks, dependencies, generated runs and output
   JARs. For Fabric Loom, compile using its no-remap plugin and use the
   official Quilt runtime for launch. Test a plain Java build separately
   if the plugin paths prevent a clean Quilt launch or production output.
3. Add one client and one common Mixin with observable effects, one access
   rule and one interface-injection check. Verify descriptor generation,
   resource processing, test fixture discovery and a nested sample mod.
4. Bring up `qsl_base` and `crash_info` only. Retain IDs `quilt_base` and
   `quilt_crash_info`, public event and entrypoint behavior, and the original
   notices. Record the API signature diff and every namespace translation.

### Acceptance tests

- Fresh checkout with a pinned Java 25 distribution and verified wrapper
  resolves the pinned dependencies and builds the spike and both pilot modules.
- The module artifacts and their metadata use Mojang's shipped namespace.
  Packaging shows ordinary JAR outputs, no Intermediary mapping downloads or
  target remap tasks, and no Minecraft classes, assets or patched game binaries.
- A dedicated server reaches ready state and exits cleanly. A client starts,
  joins an integrated world, then connects to a dedicated server. Quilt logs
  show expected mod IDs and entrypoints, and the sentinel Mixin, access and
  interface-injection assertions pass on the intended sides.
- Event registration, ordering, invocation and Crash Info rendering are
  exercised by assertions. A downstream fixture compiles and runs against the
  repackaged API. Inspect nested artifacts, generated descriptors, license
  texts and dependency metadata before any release.
- Save failures alongside successful commands. Leave M1 open if no candidate
  satisfies the official-loader, no-remap and client/server criteria.

### Risks

Quilt Loom may still require remapped configurations or internal APIs. Fabric
Loom may prepare the correct classpath while its launch presets assume Fabric
Loader. Split development tooling from runtime launch where necessary.
Historical access wideners, refmaps and injected-interface targets may carry
mapped names. Verify each mechanism at runtime before relying on it.
Minecraft refactors can change behavior even when official names are stable.
The client and dedicated server differ in class availability and packaging.
Use side-specific fixtures and compare integrated and dedicated behavior.

## M2 and later · Restore libraries

Follow the [module dependency order](architecture/modules.md). Keep historical
fixtures and API surfaces available, including modules currently marked
disabled. Restore modules in focused changes with compatibility, dedicated
server and client tests scoped to each dependency group.
