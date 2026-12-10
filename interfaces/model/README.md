# EXN P0 mission model

Approved under [DEC-01 through DEC-17](../../docs/decisions.md). The central JSON model is authoritative for migrated numeric definitions, packet IDs and application-data layouts; the ICD remains authoritative for behavior, operational constraints and unmigrated interfaces. Never modify only a generated file or invent a missing interface.

## Files and commands

- p0.json: schema version 1, common packet tailoring, existing symbolic IDs, common constants, P0 fixed/variable layouts, message definitions.
- exn_interfaces.h.in: C header scaffold and unmigrated definitions. Model-owned blocks are expanded in-place so the committed C header stays self-contained.
- ../../tools/generate_interfaces.py: deterministic generator and standard-library structural/semantic validation.
- ../../docs/p0-interface-reference.md: generated layout and packet table.

Run from repository root:

```sh
python3 tools/generate_interfaces.py
python3 tools/generate_interfaces.py --check
python3 -m unittest discover -s tools -p 'test_interface_generator.py' -v
```

Outputs are committed; --check rejects missing or byte-different outputs. No external Python package or CCSDSPack runtime is needed to generate them. CI additionally validates every CFG with the installed packet library.

## Model conventions

Symbols in enum/macro groups retain the previously assigned values and public C names. The service and subservice registries include existing non-P0 IDs for compatibility, not their payload migration. U8/U16/U32/U64 are unsigned wire values in big-endian order; REF embeds a fixed layout; BYTES uses an earlier length field when present, otherwise the remaining layout body; REPEAT refers to an earlier count field and element layout. Variable bodies follow the fixed prefix. A c_type marks a previously exposed C prefix; variable bodies are never cast to structs.

Packet JSON mirrors preserve the existing header/appData shape. Nested references resolve against the source model. CFG templates are header/profile exemplars, not full application-payload serializers. Default APID/PUS ID and template_capacity are tooling defaults, not new routing policy or service-specific limits. The generated reference is a technical rendering; refer to the central ICD for authoritative semantics.

The initial scope includes all eight Service 1 subtypes, one-shot HK, System HK, the four Service 5 subtypes and Set Mission Time. Common HEARTBEAT and HEALTH layouts, proxy envelope, state/failure codes and timing policy are represented. Periodic HK controls are explicitly deferred by DEC-05; their IDs remain in the registry but no P0 message layouts/templates are allocated. DEC-07 allocates Ground provenance; DEC-08/09 define the P0 HEALTH extensions and event bindings under p0_contract. Non-P0 HK/event bodies remain deferred. DEC-06 defines the event occurrence-time sentinel using the existing EXN_UNIX_MS_UNAVAILABLE constant. No service/subservice identifiers are changed.

Golden vectors in ../vectors/p0.json remain independently maintained and are never outputs of the generator. The test suite checks those fixed bytes against model layouts, topology identities and the ICD endpoint table. This is host contract evidence, not execution of component policy.

DEC-11 defines independent immediate-sender time-sequence ownership; DEC-12 defines complete HK application-data cache blocks; DEC-13 defines OBC-owned event forwarding preserving producer identity. The p0_contract model carries these policy bindings; operational behavior remains in the ICD.

DEC-14–17 add diagnostic sequence handling, clock freshness defaults, unknown uncertainty and bounded volatile event delivery; the model records policy, not endpoint execution. Ground-to-OBC logical commands use the deployed PI-COMMS/exn-linkd path unchanged.
