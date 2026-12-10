# EXN decision register

Owner-approved decisions, 2026-12-10. Source: explicit owner approvals following PRs #20–24; recorded in [roadmap issue #19](https://github.com/ExoSpaceLabs/exn/issues/19).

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
| DEC-11 | Approved | Independent mission-time sequence ownership per immediate sender. | Ground owns its logical TC sequence to OBC, routed unchanged via PI-COMMS and exn-linkd. OBC owns its new distribution TC sequence. Provenance is unchanged. |
| DEC-12 | Approved | Cache complete one-shot HK Application Data. | System HK embeds the original structure ID, acquisition timestamp and body, without CCSDS/PUS headers or CRC. |
| DEC-13 | Approved | Route onboard events through OBC before Ground. | OBC consumes onboard events and manages forwarding, retaining producer identity. |
| DEC-14 | Approved | Diagnostic time application sequence, modulo 65536. | Track duplicates/discontinuities; sequence alone does not reject authorized synchronization or identify replay. |
| DEC-15 | Approved | Bounded mission-clock holdover. | 60 s reference resync cadence; HOLDOVER at 120 s, INVALID at 300 s; configurable deployment thresholds; OBC distributes only while SYNCED. |
| DEC-16 | Approved | Conservative uncertainty propagation. | Include bounded transport delay and drift; 0xFFFF unknown; do not claim unmeasured accuracy. |
| DEC-17 | Approved | Bounded volatile event FIFO. | Retain pending events during temporary outages, forward in FIFO order after recovery, discard oldest on overflow and count losses; no persistence or delivery guarantee. |

## Remaining qualification

DEC-11 is a logical command-origin rule, not a direct physical GS–OBC connection. In deployed P0 the Antenna and exn-linkd route Ground's original complete TC unchanged. DEC-14–17 define the remaining P0 reference runtime policies. Deployment-specific capacities, delay/drift bounds and measured timings require implementation and qualification evidence. No new parameter IDs or security claims are introduced.

New architecture, protocol, dependency, governance and scope decisions must be presented to the owner and approved before implementation. Routine implementation and corrections against already approved specifications may proceed without redundant approval. An unresolved interface definition is a decision request, not permission to invent a wire layout.

The central develop branch was created at main commit e58ebc09058c6944a2cfdb8a715ae3efc308608f. This document does not claim branch protection or rulesets have been configured.
