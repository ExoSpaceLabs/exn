# P0 endpoint contract

This is the detailed wire contract for the P0 OBC + PI-COMMS profile under [DEC-07–13](../decisions.md). Exact HEALTH and event allocations approved under DEC-10. The [generated reference](../p0-interface-reference.md#p0-endpoint-specific-bindings) and authoritative JSON model carry fixed field order, widths, event bindings and producer identities. All multibyte values use big-endian order.

## Mission time

TC[9,128] keeps its 13-byte application layout. Source 0x01 means Ground provenance; all other values are reserved in P0. Only an authorized Ground command may set OBC mission time; only OBC distributes it to the registered subordinate endpoint. Preserve provenance in distribution; the PUS source ID identifies the immediate sender. Reject reserved source values with INVALID_TC for attributable valid commands. DEC-11: Ground owns the 16-bit application sequence on its command hop to OBC; OBC independently owns the sequence on its distribution hop to onboard endpoints. Do not copy the Ground sequence as a required relationship. This sequence is distinct from the 14-bit CCSDS Packet Sequence Count. Sequence freshness/restart, uncertainty propagation and HOLDOVER/INVALID thresholds still require owner review before a full time-sync implementation is frozen.

## Housekeeping

P0 supports only structure IDs 1 (HEARTBEAT) and 2 (HEALTH). HEARTBEAT is 32 application bytes including the common 10-byte prefix. HEALTH is the 10-byte HK prefix followed by the 12-byte common HEALTH prefix and the following fixed producer-specific extension.

| Producer | Extension bytes | Full HEALTH application bytes |
|---|---:|---:|
| OBC | 19 | 41 |
| PI-COMMS | 32 | 54 |

No extra length/version octets are added. The existing extension_length field must match the exact extension size. Reject/cache no malformed block. The field orders are in the generated reference. Boolean readiness/connection fields use 0/1 only. P0 health_flags is zero (all bits reserved pending approved allocations); nonzero bits are not interpreted as health claims. For P0 last_error, zero means no recorded error; nonzero values are existing common verification failure codes when applicable, not arbitrary local enums. error_count counts local rejected commands and detected transport/forwarding errors, once per failed operation; it is not the sum of all counters. Use saturating unsigned counters since endpoint startup; reset at endpoint restart. An unavailable link is represented by its state and counters, not a fictional physical measurement.

### OBC HEALTH extension

- uart_ready: local UART transport initialized/available, not proof of Pi liveness.
- uart_rx_packets / uart_tx_packets: complete valid packets delivered by RX / completely emitted by TX; exclude rejected/dropped packets.
- uart_rx_rejected: rejected received frames/packets, once per rejected frame.
- uart_tx_dropped: complete outgoing packets discarded before successful TX, once per discarded packet.
- uart_tx_queue_depth: current queued complete packets, excluding in-flight transmission.

### Antenna HEALTH extension

- ground_connected: active trusted laboratory Ground TCP session.
- router_connected: attached local exn-linkd IPC, not proof of UART/OBC health.
- uplink_packets / uplink_bytes: complete CCSDS packets and decoded packet bytes successfully accepted by the next local forwarding stage toward OBC.
- downlink_packets / downlink_bytes: complete CCSDS packets and decoded packet bytes fully written to Ground TCP; not proof of remote application consumption.
- dropped_packets: complete forwarding packets rejected/discarded, counted once, both directions.
- forwarding_queue_depth: current queued complete packets across both directions, excluding in-flight transmission.

Dedicated LINKS/SENSORS and throughput/RSSI/hardware-specific counters are not required in P0. No extra fields in HEARTBEAT. System HK carries the same registered endpoint set. DEC-12: cache the complete validated TM[3,25] Application Data byte-for-byte, including its 10-byte HK prefix and body, without CCSDS/PUS headers or CRC. The enclosing System HK structure_id must match the embedded structure_id. For HEARTBEAT, block_length=32; for HEALTH, block_length=41 (OBC) or 54 (PI-COMMS). Retain original sample timestamp, use enclosing monotonic age for freshness, and omit only blocks that have never been validly acquired. A malformed new report must not overwrite the last valid cached block. The endpoint remains registered. Never duplicate a structure ID within an endpoint entry. With both blocks available for both registered endpoints, Application Data is 265 bytes and the complete unsegmented PUS-C packet with CRC is 286 bytes. These are wire sizes, not an MCU memory-budget qualification.

## Essential Service 5 events

Use the existing 13-byte event prefix and the event-specific auxiliary layout/length from the generated reference. No extra discriminator or padding. Event occurrence timestamp follows DEC-06. Producer APID and severity subtype must agree with the central binding. The source_state is the emitting endpoint state, not the affected endpoint state.

- Boot (OBC 0x1001, Antenna 0x4001): restart_or_reset_count as in HEARTBEAT.
- Supervision (OBC 0x1010 STALE, 0x1011 OFFLINE, 0x1012 restored): affected_apid (configured subordinate), previous/new OBC supervision enum. New state is STALE/OFFLINE/OK respectively; restored is a transition from a non-OK state.
- Link (Antenna 0x4010 up, 0x4011 down): link_id 1 Ground TCP, 2 local router IPC; connected 1 for up, 0 for down. Local router state never claims physical UART peer availability. Emit on observed state transitions; first established session is an up event.
- Time (OBC 0x1040 lost, 0x1041 acquired/restored; Antenna 0x4040 lost, 0x4041 acquired/restored): previous/new common time state. Loss leaves SYNCED; acquisition/restoration enters SYNCED. Existing OBC lost-event severity 5/2 or 5/3 is retained; acquisition/restoration is 5/1. Threshold/severity escalation policy is not frozen here.

The P0 auxiliary contract is intentionally bounded; recovery/watchdog event IDs remain reserved as already documented for later profiles. Unknown event IDs may be retained as raw diagnostic data but must not be interpreted using a different event's schema. DEC-13: PI-COMMS emits its own Service 5 TM to OBC (Destination ID 0x0001), never directly to Ground as an independent event source. OBC consumes and validates it, then owns forwarding to Ground. Forward a validated event by copying the original packet, changing only the PUS-C Destination ID to 0x0010 and recomputing CRC16. Preserve producer APID, Packet ID, Packet Sequence Control, message type counter, time-reference status, CUC emission time and complete Application Data; no OBC sequence allocation for another producer. This destination rewrite is an OBC-owned routing operation, not a new event or ordinary carrier forwarding. Antenna transports the Ground-addressed packet unchanged to the TCP session and must not loop it back to OBC or regenerate the event. OBC-originated events are addressed to Ground directly. Do not infer dropped events from sequence gaps alone: only a subset of a producer's TM stream reaches Ground. Actual event delivery, buffering and loss policy remain bounded component implementation and integration concerns; no guaranteed delivery is implied.
