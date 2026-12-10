# Ground Station (GS) Endpoint ICD

This document is the normative EXN ICD for the Ground/HIL endpoint.

Common packet rules are defined in `../ICD.md`, service semantics in `../services.md`, and shared payload models in `../component-services.md`.

## 1. Identity

| Item | Value |
|---|---|
| APID | `0x0F0` |
| PUS-C source/destination ID | `0x0010` |
| PUS revision | C |

Ground is an operator endpoint, not spacecraft command authority. Nominal flight-like control traffic enters through the Antenna and is supervised by the OBC.

## 2. Ground transport profiles

### 2.1 Flight-like profile

For the **reference integration profile**, GS/PC and Raspberry Pi 5 are on a secured Wi-Fi LAN, and EXN-GS connects to PI-COMMS at `tcp://<PI_WIFI_IP>:47000`. PI-COMMS passes Ground packets through the independently supervised Pi serial router, which forwards complete Space Packets to the OBC over 3.3 V UART with COBS framing. See the [reference link ICD](inter-node-links.md); the Wi-Fi gateway has not yet been implemented.

In flight-like deployments, Ground communication terminates at **PI-COMMS/Antenna**, which forwards complete Space Packets to the OBC.

### 2.2 HIL profile

For hardware-in-the-loop tests, Ground may connect directly to an OBC simulator or a physical OBC. The logical command authority, APIDs and PUS-C packet semantics are unchanged.

```mermaid
flowchart LR
  GS["Ground Station"]
  ANT["PI-COMMS / Antenna"]
  OBC["STM32 OBC"]
  HIL["OBC simulator / physical OBC"]

  GS -->|"flight-like transport"| ANT
  ANT -->|"complete TC packets"| OBC
  GS -.->|"direct HIL transport"| HIL
```

The dashed path is a **test topology alternative**, not an extra Ground ingress route on the flight-like spacecraft.

## 3. External Ground interface boundary

EXN-GS shall construct and consume the shared CCSDS/PUS-C packets according to this ICD and use the [selected Ground transport profile](inter-node-links.md#6-ground-wi-fi-interface). Flight-like ingress via PI-COMMS and direct HIL ingress shall not change endpoint APIDs, packet layouts, mission command authority or Service 1 verification semantics.

How EXN-GS divides transport, packet routing, TC generation, operator UI, simulator, periodic requests and local IPC between **daemon, UI and CLI processes** is implementation-private. The authoritative software architecture for those choices is [exn-gs/docs/architecture.md](https://github.com/ExoSpaceLabs/exn-gs/blob/main/docs/architecture.md); no daemon or UI internal protocol is allocated here.

## 4. OBC-routed commands

Ground operations that target PI-CAM, FPGA, Antenna, or PI-MGMT are sent to the OBC for supervision.

The GS -> OBC Application Data begins with this EXN routing envelope before the target-service payload:

| Field | Type | Meaning |
|---|---|---|
| `transaction_id` | uint16 | Ground/OBC end-to-end correlation; 0 reserved |
| `target` | uint8 | 1=PI-CAM, 2=FPGA, 3=Antenna, 4=PI-MGMT |
| `options` | uint8 | bit0 mirror target response to Ground; other bits reserved |

The OBC terminates the incoming Ground TC, verifies/authorizes it, removes the routing envelope, and emits a **new** target TC with the OBC source identity.

```mermaid
sequenceDiagram
  participant GS as Ground
  participant ANT as Antenna
  participant OBC as STM32 OBC
  participant EP as Target endpoint

  GS->>ANT: PUS-C TC · APID 0x100 · Source 0x0010
  ANT->>OBC: routing envelope + target payload
  OBC->>OBC: validate / authorize / remove envelope
  OBC->>EP: new PUS-C TC · target APID · Source 0x0001
  EP-->>OBC: PUS Service 1 verification / result
```

Only `0x00` and `0x01` are valid proxy option values. Reserved bits shall be zero; the OBC rejects invalid options before forwarding using common Service 1 `INVALID_TC`. Bit 0 controls optional target-response mirroring only; original TC verification is independent.

The OBC tracks the relationship between the original Ground request and the downstream request. PUS Service 1 verifies each actual TC hop; `transaction_id` exists only for the OBC's end-to-end routed-operation bookkeeping.

OBC-local requests do not carry this envelope.

## 5. OBC-local Ground operations

Examples of direct Ground -> OBC requests include:

- `TC[3,128]` EXN System HK — normal Ground spacecraft-HK request;
- `TC[3,27]` one-shot OBC HK — diagnostic/direct endpoint request, not the normal flight snapshot;
- `TC[9,128]` Set Mission Time (Ground-origin TC routed unchanged via PI-COMMS/exn-linkd; reference 60 s cadence, diagnostic sequence and conservative uncertainty per DEC-14–16);
- OBC Service 20 configuration;
- OBC Service 8 functions;
- OBC Service 230 software-management requests.

All use APID `0x100` and PUS-C Source ID `0x0010`.

## 6. System HK

System HK is deliberately simple for Ground.

### 6.1 Request

`TC[3,128]` means:

> **Return the current spacecraft housekeeping snapshot.**

It has **no Application Data**.

Ground does not select PI-CAM, FPGA, Antenna, PI-MGMT, or individual HK structures in the normal flight interface. The OBC already supervises all registered endpoints and owns the authoritative spacecraft-health cache.

The request uses the normal PUS-C TC identity and Service 1 acceptance verification; no extra Ground transaction ID is needed.

### 6.2 Report

`TM[3,129]` is produced by OBC and addressed to Ground.

Application Data:

```text
request_id[4]              # original TC Packet ID + Packet Sequence Control
snapshot_unix_ms:u64
system_status:u8           # 0=OK, 1=DEGRADED, 2=ERROR
endpoint_count:u8

repeat endpoint_count:
    producer_apid:u16
    supervision_state:u8   # UNKNOWN/OK/STALE/OFFLINE/ERROR
    endpoint_state:u8      # last self-reported common endpoint state
    recovery_state:u8      # NONE/PENDING/ACTION_SENT/WAITING/RECOVERED/FAILED/SUPPRESSED
    recovery_reason:u8
    recovery_action:u8
    recovery_flags:u8
    recovery_attempts:u16
    recovery_successes:u16
    last_recovery_result:u8
    heartbeat_age_ms:u32   # UINT32_MAX if never received
    health_age_ms:u32      # UINT32_MAX if never received
    last_recovery_unix_ms:u64
    structure_count:u8

    repeat structure_count:
        structure_id:u16
        age_ms:u32         # age at snapshot creation, saturating at UINT32_MAX
        block_length:u16
        block[block_length]
```

DEC-12: each block is exactly the original validated TM[3,25] Application Data (embedded structure_id, sample_unix_ms and body), not a whole Space Packet and not a body-only slice. The outer and embedded structure IDs must agree; decode the block with the standalone HK application decoder using the enclosing producer APID. P0 block lengths are 32 for HEARTBEAT, 41 for OBC HEALTH, 54 for Antenna HEALTH. Duplicate structure IDs, inconsistent lengths or embedded ID mismatch invalidate the snapshot; do not partially interpret malformed blocks. Missing never-acquired blocks are permitted without removing the endpoint.

Every registered spacecraft endpoint appears in the report, including the OBC itself. Future AOCS/EPS/thermal controllers therefore join the same snapshot model without changing the Ground request.

`system_status` is:

| Value | Meaning |
|---:|---|
| 0 | `OK` — all required endpoints are supervised OK |
| 1 | `DEGRADED` — at least one endpoint is stale/offline/error, but the OBC can provide a coherent snapshot |
| 2 | `ERROR` — the OBC could not construct a coherent spacecraft snapshot |

Ground shall load the active deployment manifest described in [the reference link ICD](inter-node-links.md#integration-deployment-profiles-and-priorities) and distinguish uninstalled endpoints from configured endpoints. Without a trusted matching manifest, omitted endpoints are of unknown deployment status; never infer OFFLINE solely from omission. A configured endpoint missing from a coherent snapshot is a manifest/snapshot inconsistency, not an ordinary OFFLINE report.

`snapshot_unix_ms` and `last_recovery_unix_ms` use `UINT64_MAX` when unavailable at the recorded instant (including no recovery yet). Cached blocks retain original sample values. Display unavailable times as unknown and use monotonic age and supervision state for freshness.

A stale/offline endpoint is **not omitted**. Its entry remains present with the OBC supervision state, last cached HK blocks and recovery summary. Ground can therefore distinguish:

- the endpoint's last self-reported state;
- how long heartbeat/health data have been missing;
- whether OBC recovery policy has triggered;
- which recovery action was attempted;
- whether recovery succeeded, failed, or was suppressed;
- how many recovery attempts and successful recoveries have occurred;
- the result and time of the most recent recovery decision.

In P0 decode only HEARTBEAT/HEALTH blocks and the producer-specific HEALTH extension from [P0 endpoint contract](p0-endpoints.md); no dedicated LINKS or SENSORS blocks are expected. The cached HEARTBEAT block contains the endpoint's last reported `uptime_ms` and `restart_or_reset_count`. After a successful reboot those values reset/change naturally and the OBC recovery summary explains why.

The System-HK report is built from the OBC cache and does not normally trigger downstream TCs. Supervision cadence, stale/offline thresholds, and which structures are maintained in the cache are configured separately through OBC Service 20.

### 6.3 Recovery diagnostics

System HK provides the compact recovery summary required for routine operations. For deeper diagnosis, Ground may command the OBC to create a diagnostic-log object using Service 8 function `CREATE_DIAGNOSTIC_LOG`, then retrieve that immutable object through Service 220.

The OBC diagnostic log includes its own supervision/recovery history even if the failed endpoint never becomes responsive again.

## 7. Parameter management from Ground

Service 20 is **runtime configuration**, not a generic command service.

For an OBC parameter, Ground sends the standard Service 20 payload directly to APID `0x100`.

For Camera/FPGA/Antenna/PI-MGMT parameters, Ground sends the same target Service 20 payload behind the routing envelope from Section 4.

Examples:

- read OBC heartbeat period -> Service 20;
- set Antenna `payload_forwarding.enable` -> routed Service 20;
- set Camera exposure -> **not** Service 20; routed Service 200;
- restart Camera -> **not** Service 20; routed Service 8 to PI-MGMT.

## 8. Operator-visible service coverage

The Ground application shall support the central EXN service catalogue rather than maintaining a separate local one.

Required operator coverage:

- Service 1 request verification;
- Service 3 heartbeat/HK/System HK;
- Service 5 event/alarm display with the P0 event dictionary and typed auxiliary layouts in [P0 endpoint contract](p0-endpoints.md); DEC-13 routes onboard events through OBC, which changes destination to Ground and recomputes CRC while preserving producer identity and original event/packet time. Ground decodes by producer APID, not by the physical gateway, and does not infer loss from gaps in a partially forwarded TM stream;
- Service 8 recovery/reboot functions;
- Service 9 OBC time synchronization/status;
- Service 12 monitoring/alarm state;
- Service 20 runtime configuration;
- Service 200 Camera control/capability/product catalog;
- Service 210 FPGA capabilities/jobs/results;
- Service 220 object transfer and transfer status;
- Service 230 software inventory/update lifecycle.

## 9. PUS-C construction

GS telecommands use:

- `PUS:revC:TC`;
- Source ID `0x0010`;
- CRC16;
- destination APID according to the direct hop;
- acknowledgement flags from `../ICD.md`.

GS decodes telemetry using `PUS:revC:TM` with the EXN six-octet CUC timestamp profile. For UNSYNCED/INVALID, require all-zero CUC and display time as unavailable rather than 1970-01-01. HOLDOVER is shown as estimated mission time; SYNCED as synchronized. Do not discard otherwise valid conforming verification, HK or event packets just because mission time is not yet synchronized. For Service 5, display `event_unix_ms == UINT64_MAX` as unknown occurrence time independently of the PUS-C emission time/status; zero is a valid epoch value. P0 Ground shall not issue periodic HK controls TC[3,5]/TC[3,6]; OBC owns one-shot supervision polling.

There is no GS Service 250 packet. Local daemon acknowledgements/status remain local IPC, while spacecraft request verification uses PUS Service 1.

