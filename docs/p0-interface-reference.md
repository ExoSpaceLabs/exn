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

## Deferred

- DEC-05: periodic HK controls TC[3,5]/TC[3,6] are deferred; P0 uses OBC-controlled TC[3,27] polling. IDs retained, no P0 layouts.
- Endpoint-specific SENSORS/LINKS and later services retain existing ICD and artifacts; only common service/subservice identity registry is migrated.
- Event-specific IDs/data remain in endpoint ICDs; no new allocations. DEC-06 defines unavailable Service 5 occurrence time using EXN_UNIX_MS_UNAVAILABLE.
