# Generated P0 interface reference

Generated from `interfaces/model/p0.json`. Operational semantics remain in the [central ICD](ICD.md) and [common services](component-services.md).

## Message catalogue

| Message | Service/subservice | Default APID | PUS ID | Layout |
|---|---|---|---|---|
| pkt_hk_req_tc | TC[3,27] | 0x101 | 0x0001 | hk_request |
| pkt_system_hk_req_tc | TC[3,128] | 0x100 | 0x0010 | empty |
| pkt_time_set_tc | TC[9,128] | 0x101 | 0x0001 | set_mission_time |
| pkt_hk_report_tm | TM[3,25] | 0x101 | 0x0001 | hk_report |
| pkt_system_hk_tm | TM[3,129] | 0x100 | 0x0010 | system_hk |
| pkt_verification_accept_success_tm | TM[1,1] | 0x100 | 0x0010 | verification_success |
| pkt_verification_accept_failure_tm | TM[1,2] | 0x100 | 0x0010 | verification_failure |
| pkt_verification_start_success_tm | TM[1,3] | 0x100 | 0x0010 | verification_success |
| pkt_verification_start_failure_tm | TM[1,4] | 0x100 | 0x0010 | verification_failure |
| pkt_verification_progress_success_tm | TM[1,5] | 0x100 | 0x0010 | verification_progress |
| pkt_verification_progress_failure_tm | TM[1,6] | 0x100 | 0x0010 | verification_failure |
| pkt_verification_complete_success_tm | TM[1,7] | 0x100 | 0x0010 | verification_success |
| pkt_verification_complete_failure_tm | TM[1,8] | 0x100 | 0x0010 | verification_failure |
| pkt_event_info_tm | TM[5,1] | 0x100 | 0x0010 | event_report |
| pkt_event_low_tm | TM[5,2] | 0x100 | 0x0010 | event_report |
| pkt_event_medium_tm | TM[5,3] | 0x100 | 0x0010 | event_report |
| pkt_event_high_tm | TM[5,4] | 0x100 | 0x0010 | event_report |

## Fixed prefixes and variable bodies

### request_id

Fixed prefix: 4 bytes.

| Field | Encoding |
|---|---|
| packet_id | U16 |
| packet_sequence_control | U16 |

### verification_failure

Fixed prefix: 8 bytes.

| Field | Encoding |
|---|---|
| request_id | REF request_id |
| failure_code | U16 |
| failure_data_length | U16 |
| failure_data | BYTES (length: failure_data_length) |

### route_envelope

Fixed prefix: 4 bytes.

| Field | Encoding |
|---|---|
| transaction_id | U16 |
| target | U8 |
| options | U8 |

### system_hk

Fixed prefix: 14 bytes.

| Field | Encoding |
|---|---|
| request_id | REF request_id |
| snapshot_unix_ms | U64 |
| system_status | U8 |
| endpoint_count | U8 |
| endpoints | REPEAT system_hk_endpoint (count: endpoint_count) |

### system_hk_endpoint

Fixed prefix: 30 bytes.

| Field | Encoding |
|---|---|
| producer_apid | U16 |
| supervision_state | U8 |
| endpoint_state | U8 |
| recovery_state | U8 |
| recovery_reason | U8 |
| recovery_action | U8 |
| recovery_flags | U8 |
| recovery_attempts | U16 |
| recovery_successes | U16 |
| last_recovery_result | U8 |
| heartbeat_age_ms | U32 |
| health_age_ms | U32 |
| last_recovery_unix_ms | U64 |
| structure_count | U8 |
| structures | REPEAT system_hk_structure (count: structure_count) |

### system_hk_structure

Fixed prefix: 8 bytes.

| Field | Encoding |
|---|---|
| structure_id | U16 |
| age_ms | U32 |
| block_length | U16 |
| block | BYTES (length: block_length) |

### hk_report

Fixed prefix: 10 bytes.

| Field | Encoding |
|---|---|
| structure_id | U16 |
| sample_unix_ms | U64 |
| structure_body | BYTES |

### set_mission_time

Fixed prefix: 13 bytes.

| Field | Encoding |
|---|---|
| unix_ms | U64 |
| source | U8 |
| uncertainty_ms | U16 |
| sequence | U16 |

### empty

Fixed prefix: 0 bytes.

### verification_success

Fixed prefix: 4 bytes.

| Field | Encoding |
|---|---|
| request_id | REF request_id |

### verification_progress

Fixed prefix: 6 bytes.

| Field | Encoding |
|---|---|
| request_id | REF request_id |
| progress_step_id | U16 |

### hk_request

Fixed prefix: 2 bytes.

| Field | Encoding |
|---|---|
| structure_id | U16 |

### hk_heartbeat

Fixed prefix: 22 bytes.

| Field | Encoding |
|---|---|
| endpoint_state | U8 |
| time_state | U8 |
| software_version_major | U16 |
| software_version_minor | U16 |
| software_version_patch | U16 |
| uptime_ms | U64 |
| last_error | U16 |
| restart_or_reset_count | U32 |

### hk_health

Fixed prefix: 12 bytes.

| Field | Encoding |
|---|---|
| health_flags | U32 |
| last_error | U16 |
| error_count | U32 |
| extension_length | U16 |
| extension | BYTES (length: extension_length) |

### event_report

Fixed prefix: 13 bytes.

| Field | Encoding |
|---|---|
| event_id | U16 |
| event_unix_ms | U64 |
| source_state | U8 |
| data_length | U16 |
| data | BYTES (length: data_length) |

### p0_obc_health_extension

Fixed prefix: 19 bytes.

| Field | Encoding |
|---|---|
| uart_ready | U8 |
| uart_rx_packets | U32 |
| uart_tx_packets | U32 |
| uart_rx_rejected | U32 |
| uart_tx_dropped | U32 |
| uart_tx_queue_depth | U16 |

### p0_antenna_health_extension

Fixed prefix: 32 bytes.

| Field | Encoding |
|---|---|
| ground_connected | U8 |
| router_connected | U8 |
| uplink_packets | U32 |
| downlink_packets | U32 |
| uplink_bytes | U64 |
| downlink_bytes | U64 |
| dropped_packets | U32 |
| forwarding_queue_depth | U16 |

### p0_event_boot

Fixed prefix: 4 bytes.

| Field | Encoding |
|---|---|
| restart_or_reset_count | U32 |

### p0_event_supervision

Fixed prefix: 4 bytes.

| Field | Encoding |
|---|---|
| affected_apid | U16 |
| previous_state | U8 |
| new_state | U8 |

### p0_event_link

Fixed prefix: 2 bytes.

| Field | Encoding |
|---|---|
| link_id | U8 |
| connected | U8 |

### p0_event_time

Fixed prefix: 2 bytes.

| Field | Encoding |
|---|---|
| previous_time_state | U8 |
| new_time_state | U8 |

## P0 endpoint-specific bindings

Supported HK: EXN_HK_HEARTBEAT, EXN_HK_HEALTH.

| Producer | HEALTH extension | Bytes |
|---|---|---:|
| 0x100 | p0_obc_health_extension | 19 |
| 0x103 | p0_antenna_health_extension | 32 |

| Event | ID | Producer | Subtypes | Auxiliary layout | Bytes |
|---|---|---|---|---|---:|
| EXN_EVENT_OBC_BOOT | 0x1001 | 0x100 | 1 | p0_event_boot | 4 |
| EXN_EVENT_OBC_STALE | 0x1010 | 0x100 | 2 | p0_event_supervision | 4 |
| EXN_EVENT_OBC_OFFLINE | 0x1011 | 0x100 | 3 | p0_event_supervision | 4 |
| EXN_EVENT_OBC_RESTORED | 0x1012 | 0x100 | 1 | p0_event_supervision | 4 |
| EXN_EVENT_OBC_TIME_LOST | 0x1040 | 0x100 | 2, 3 | p0_event_time | 2 |
| EXN_EVENT_OBC_TIME_SYNCED | 0x1041 | 0x100 | 1 | p0_event_time | 2 |
| EXN_EVENT_ANTENNA_BOOT | 0x4001 | 0x103 | 1 | p0_event_boot | 4 |
| EXN_EVENT_ANTENNA_LINK_UP | 0x4010 | 0x103 | 1 | p0_event_link | 2 |
| EXN_EVENT_ANTENNA_LINK_DOWN | 0x4011 | 0x103 | 2 | p0_event_link | 2 |
| EXN_EVENT_ANTENNA_TIME_LOST | 0x4040 | 0x103 | 2, 3 | p0_event_time | 2 |
| EXN_EVENT_ANTENNA_TIME_SYNCED | 0x4041 | 0x103 | 1 | p0_event_time | 2 |

## P0 routing and cache policies

- DEC-11: logical TC originator owns time sequence; Ground TC crosses PI-COMMS/exn-linkd unchanged; OBC originates independent distribution.
- DEC-12: complete HK Application Data cached; embedded structure ID matches outer ID; original sample timestamp retained; no packet headers or CRC.
- DEC-13: onboard event destination OBC; OBC forwards to Ground, changing only PUS destination and CRC.
- DEC-14: diagnostic application sequence, modulo 65536; no sequence-only rejection.
- DEC-15: reference resync 60000 ms, HOLDOVER 120000 ms, INVALID 300000 ms; distribute only while SYNCED.
- DEC-16: conservative uncertainty; unknown 0xFFFF, including unqualified or overflowing bounds.
- DEC-17: bounded volatile FIFO, drop oldest queued on overflow, count losses, drain after recovery; no guaranteed delivery.

## Deferred

- DEC-05: periodic HK controls TC[3,5]/TC[3,6] are deferred; P0 uses OBC-controlled TC[3,27] polling. IDs retained, no P0 layouts.
- DEC-08: SENSORS, dedicated LINKS and later endpoint-specific HK blocks are outside P0; their existing IDs are retained.
- DEC-09: P0 essential event bindings are defined; recovery/watchdog and other non-P0 event payloads remain deferred. DEC-06 occurrence-time sentinel retained.
