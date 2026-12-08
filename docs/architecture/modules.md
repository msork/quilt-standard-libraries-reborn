# Module architecture

The root Gradle project aggregates publications and test runs. A library under
`library/` groups modules for Maven consumers. Each module has its own API,
runtime implementation and generated Quilt metadata. The QMJ convention
combines module IDs, provided aliases, entrypoints, Mixin definitions,
access wideners and dependency constraints. Test mods have separate
descriptors and source sets. Use the [source inventory](../audit/inventory.json)
to trace each declaration to its defining commit and file.

## Dependency order

This order follows the production and compile-only dependencies declared in
1.21.5. Modules at the same stage can be evaluated independently once prior
stages land. Test-only dependencies form additional edges. In particular,
registry test mods use the testing module, which itself compiles against
registry. Integrate these fixtures once both production modules build.

| Stage | Modules |
| --- | --- |
| 1 | `qsl_base` |
| 2 | `crash_info`, `lifecycle_events`, `screen`, `block_extensions`, `chat`, `client_command`, `dimension`, `entity_events`, `item_extensions`, `item_setting`, `multipart`, `status_effect`, `tooltip` |
| 3 | `networking`, `resource_loader`, `datafixerupper` (disabled upstream) |
| 4 | `data_callback`, `entity_rendering`, `registry`, `tags`, `item_group` (disabled upstream) |
| 5 | `biome`, `block_entity`, `command`, `entity_extensions`, `recipe`, `surface_rule`, `testing` |
| 6 | `registry_entry_attachment` |
| 7 | `block_content_registry`, `item_content_registry` |

M1 takes only QSL Base and Crash Info from this order. Stage ordering is a
dependency constraint for future milestones. Lifecycle, resources, networking
and registry have high downstream fan-out. Run their client, dedicated-server
and integration fixtures as soon as the prerequisite test modules are ready.
Later work should map older mod IDs and APIs to their successors, including
standalone advancement and the pre-consolidation entity modules. Keep aliases,
adapters or explicit compatibility dispositions with source and test evidence
for each old surface.
