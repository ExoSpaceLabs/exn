# EXN decision register

Owner-approved decisions, 2026-12-10. Source: explicit owner approvals following PR #20 and PR #21; recorded in [roadmap issue #19](https://github.com/ExoSpaceLabs/exn/issues/19).

| ID | Status | Decision | Consequence |
|---|---|---|---|
| DEC-01 | Approved | JSON is the authoritative machine-readable mission definition format. | Numeric IDs, field encodings and layouts migrate into the central model; operational semantics remain in the ICD. |
| DEC-02 | Approved | Commit generated artifacts. | Consumers do not require the generator; CI rejects stale or manually edited generated artifacts. |
| DEC-03 | Approved | Incremental P0-first generation. | Begin with common identities, verification, one-shot and System HK, event and time definitions; preserve unmigrated service contracts. |
| DEC-04 | Approved | Develop-based central repository integration. | Topic PRs target develop; reviewed promotion PRs target main after qualification. |
| DEC-05 | Approved | Defer periodic HK controls in P0. | OBC-controlled polling uses TC[3,27]; retain TC[3,5]/TC[3,6] identifiers for later definition without implementing endpoint scheduling. |
| DEC-06 | Approved | Use UINT64_MAX for unavailable event epoch timestamps. | Service 5 records the event occurrence time independently of TM emission time; Ground displays unavailable time as unknown. |
| DEC-07 | Approved | Preserve original time-source provenance. | Ground is 0x01; OBC preserves provenance when distributing time. |
| DEC-08 | Approved | P0 HEALTH and HEARTBEAT only. | Defer dedicated LINKS, SENSORS and other HK bodies; define essential OBC and Antenna HEALTH extensions. |
| DEC-09 | Approved | Structured essential P0 events. | Define typed event auxiliary bodies and central event IDs, including affected endpoint identity for supervision events. |
| DEC-10 | Approved | Adopt the detailed P0 endpoint wire contract in PR #23. | Fixed OBC/PI-COMMS HEALTH extensions, counters, eleven event bindings and typed auxiliary layouts; health_flags reserved zero in P0. |
| DEC-11 | Approved | Independent mission-time sequence ownership per immediate sender. | Ground owns its sequence to OBC; OBC independently owns its distribution sequence. Provenance is unchanged. |
| DEC-12 | Approved | Cache complete one-shot HK Application Data. | System HK embeds the original structure ID, acquisition timestamp and body, without CCSDS/PUS headers or CRC. |
| DEC-13 | Approved | Route onboard events through OBC before Ground. | OBC consumes onboard events and manages forwarding, retaining producer identity. |

## Remaining detailed wire review

DEC-10 approves the detailed HEALTH and event wire contract. DEC-11–13 establish sequence ownership, complete cached HK blocks and OBC-owned event routing. Numeric sequence freshness/restart handling, uncertainty semantics, clock freshness thresholds and event delivery/buffering policy remain separate decisions.

New architecture, protocol, dependency, governance and scope decisions must be presented to the owner and approved before implementation. Routine implementation and corrections against already approved specifications may proceed without redundant approval. An unresolved interface definition is a decision request, not permission to invent a wire layout.

The central develop branch was created at main commit e58ebc09058c6944a2cfdb8a715ae3efc308608f. This document does not claim branch protection or rulesets have been configured.
