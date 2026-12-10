# P0 integration acceptance checklist

Scope: deployed Ground -> PI-COMMS -> exn-linkd -> STM32 CM7 OBC, the obc_pi_ground_mvp manifest, central DEC-01–17. This is a checklist for evidence, not a declaration of qualification. Direct GS/OBC HIL injection is useful for component testing but does not satisfy physical P0 acceptance.

## Central host contract

Reference baseline `96e8cf2e4b1696488e259adc81a2bee379ec66b7` was promoted in [PR #26](https://github.com/ExoSpaceLabs/exn/pull/26). Recorded host evidence: [develop CI](https://github.com/ExoSpaceLabs/exn/actions/runs/48579038188), [promotion CI](https://github.com/ExoSpaceLabs/exn/actions/runs/48579658013), [main CI](https://github.com/ExoSpaceLabs/exn/actions/runs/48580209808). These runs passed both library profiles. The checklist below is reusable for future candidates and actual component campaigns; it is not a physical PASS record.

- [ ] Exact candidate Interface CI on CCSDSPack v2.0.0 C++ and v2.1.0 C/C++ passes, including deterministic regeneration, independently fixed packet bytes, topology, layout and policy example tests.
- [ ] Record exact central commit consumed by each implementation, dependency tags and any approved deployment overrides.

## Component and physical integration (all require evidence)

| Test | Required observable outcome | Owner |
|---|---|---|
| P0 deployment boot | OBC local operation without Pi; only OBC and Antenna registered; no Camera, FPGA, PI-MGMT, USB or CM4 dependency | OBC |
| Carrier transparency | Compare complete decoded packet bytes at GS transmit, Antenna ingress, router UART transmit and OBC receive: original APID/source/sequence/payload/CRC unchanged. TCP and COBS framing removed before comparison | GS / Pi / OBC |
| Real bidirectional commands | Ground TC routed via Pi; Service 1 correlation and acceptance/completion per approved flags; valid System HK reply | GS / Pi / OBC |
| Malformed transport | Split/coalesced TCP, corrupt COBS, bad CRC, length mismatch and oversize input rejected without command execution; recover at next valid boundary; bounded diagnostics | Pi / OBC |
| HK cache | Poll heartbeat 2 s and HEALTH 10 s reference cadence; preserve original complete HK data, monotonic ages and configured endpoints on disconnect; reject duplicate/mismatched blocks; full populated 286-byte packet | OBC / GS |
| Supervision | STALE at configured missed heartbeat threshold, OFFLINE at configured elapsed age, restoration on valid report; no fake recovery or absent-endpoint fault | OBC |
| Time sequence | Independent Ground/OBC application sequences; wrap/duplicate/discontinuity diagnostic only; valid authorized time still accepted after restart; verify original Ground TC through Antenna | GS / OBC / Pi |
| Clock state | Cold boot UNSYNCED; 60 s reference resync; local HOLDOVER at 120 s and INVALID at 300 s (or approved configured overrides); CUC status/zero and sentinel correct; distribute only while SYNCED | OBC / Pi / GS |
| Uncertainty | Known conservative bound includes measured/qualified transport/drift bounds, otherwise 0xFFFF; no unsupported accuracy claim | GS / OBC / Pi |
| Event route | Antenna -> OBC -> Pi -> GS; compare event original and forwarded bytes except destination/CRC; no loops; typed payload and original occurrence time retained | OBC / Pi / GS |
| Event outage | Finite configured queue, FIFO drain after recovery, drop oldest queued on overflow and count losses; no packet interleaving, no delivery guarantee; volatile restart | OBC / Pi |
| Backpressure and reboot | Measure queue high water, drops, stack and memory, scheduling latency, overload recovery; Pi/process restart and network reconnect; OBC local continuity | OBC / Pi / GS |
| Configuration and security | Trusted isolated lab network only; unauthorized requests rejected; sequence diagnostics not replay protection; deployment capacities and time thresholds recorded | All |

## Evidence record

For each test record PASS/FAIL/NOT RUN, exact component and central SHAs, hardware/firmware and dependency versions, deployment manifest and configuration, commands, captures/logs, measurements and unresolved failures. Bound queue and frame allocations, actual stack high water and ISR/task latency must be measured on the target. Central host checks do not prove MCU execution, wire delivery or real clock accuracy.

Tracking: [central #19](https://github.com/ExoSpaceLabs/exn/issues/19), [central #6](https://github.com/ExoSpaceLabs/exn/issues/6), [OBC #13](https://github.com/ExoSpaceLabs/exn-mcu-rtos/issues/13), [Pi #2](https://github.com/ExoSpaceLabs/exn-pi-cam/issues/2), [Pi #3](https://github.com/ExoSpaceLabs/exn-pi-cam/issues/3), [GS #8](https://github.com/ExoSpaceLabs/exn-gs/issues/8), [GS #9](https://github.com/ExoSpaceLabs/exn-gs/issues/9).
