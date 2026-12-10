# P0 reference vectors

`p0.json` contains fixed complete Space Packet hex vectors for PUS-C Service 1, one-shot HK, System HK, proxy-mask handling, startup timestamp states, Service 5 occurrence versus emission time (DEC-06), bad CRC and truncated input. CRC values are fixed independently of the library; the reference decoder checks them using Python's CRC-16/CCITT calculation.

`library_valid` distinguishes malformed packets from structurally valid packets. `mission_policy_valid` evaluates only the proxy option mask and time-status rule. In particular a structurally valid TC for an absent target is still a valid packet; `expected_service1_failure` describes the OBC response required by the proposed ICD, not an observed response.

`tools/validate_p0_vectors.py` checks the fixed bytes and generates a temporary common fixture header for the C11 v2.1.0 and C++ v2.0.0/v2.1.0 codec tests. These tests are host wire-codec evidence, not proof of actual component behavior or physical link qualification.

Run independently: `python3 tools/validate_p0_vectors.py`.

The P0 System HK fixture includes the two configured APIDs (OBC and PI-COMMS) with no cached structures; the configured Antenna is OFFLINE and not omitted. Startup sample/snapshot/recovery epoch timestamps are unavailable.

DEC-06 fixtures use the existing OBC boot event ID `0x1001`, informative subtype, and an empty illustrative auxiliary body. They distinguish unsynchronized occurrence, queued pre-sync occurrence emitted after sync, valid epoch zero, and valid occurrence emitted with invalid current clock. No event-specific auxiliary contract is allocated by these fixtures.

DEC-07/08/09 candidate endpoint-contract vectors add independently fixed time-source, OBC/PI-COMMS HEALTH and all 11 essential event bindings, with negative source/size/producer cases. `p0_endpoint_contract_valid` is a separate application-contract expectation; the library still accepts structurally valid negative cases. The original four DEC-06 event fixtures intentionally have empty illustrative boot auxiliary data and are preserved byte-for-byte as timestamp/codec-only examples, not structured P0 boot events. No generated model output is used to calculate these fixed bytes.

DEC-11–13 add six independent vectors: per-hop application sequence, forwarded Antenna event, full 265-byte System HK Application Data and three structurally valid but invalid cached block examples. `p0_cache_valid` is independent of codec validity. Forwarded event comparison verifies every byte except the PUS destination and CRC is unchanged. Earlier vectors remain unchanged.

DEC-14/16 add four independent fixed time-command vectors for sequence maximum, wrap, duplicate, restart/discontinuity, finite maximum uncertainty, unknown uncertainty and zero bound. They are structural/application examples, not observations of executing component time logic. DEC-15/17 reference policy boundary tests are separate from packet vectors.
