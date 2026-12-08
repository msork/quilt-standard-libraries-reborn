# Working in Quilt Standard Libraries Reborn

- Treat this repository as an unofficial continuation. Keep the upstream remote, history and original tags. Use normal pushes and retain provenance when bringing in historical code or patches.
- Target Minecraft Java Edition 26.3 on official Quilt Loader with Java 25. Document exact artifact versions, checksums and command results for toolchain changes.
- Preserve existing and historical API surfaces, mod IDs and notices. Document namespace and behavioral changes, including bridges and tests, before enabling migrated modules.
- Keep port work incremental. Follow the [roadmap](docs/roadmap.md) and record any deviation from the [module order](docs/architecture/modules.md).
- Keep downloaded Minecraft binaries, decompiled sources, libraries and assets out of Git and publication artifacts. Review nested JARs and downstream publication metadata.
- Validate documentation and source inventory changes with `python3 docs/audit/inventory.py --check` using a full upstream fetch and JDK 25. Record which builds and tests actually ran.
