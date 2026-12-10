# EXN Interfaces for MCU/OBC

Bare-metal consumers may use `exn_interfaces.h` for mission identifiers and bounded Application Data layouts.

## Active profile

- CCSDS Space Packet Version 0;
- PUS Revision C;
- PUS-C 16-bit source/destination identifiers;
- CRC-16/CCITT-FALSE;
- big-endian mission Application Data;
- APID semantics and service allocations from the central EXN ICD.

The self-contained header contains mission constants, fixed application-data prefixes and endian helpers. It is generated from [the authoritative P0 model and non-P0 template](../model/README.md). Consumers can use the committed header without a generator. The OBC packet implementation shall use the CCSDSPack C11 PUS-C API.

## Authority

`docs/ICD.md`, `docs/services.md`, `docs/component-services.md`, and `docs/icd/` are normative.

If the MCU implementation needs a new field or identifier, obtain central approval and update the ICD and model (or the non-P0 template where not migrated), then regenerate the header. Never hand-edit the generated header.

There is no active ASTRaI/PUS-A compatibility interface in this directory.
