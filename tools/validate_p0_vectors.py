#!/usr/bin/env python3
"""Check fixed P0 bytes independently and emit a common C/C++ test fixture."""
import binascii
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "interfaces" / "vectors" / "p0.json"

def check(v):
    raw = bytes.fromhex(v["wire_hex"])
    app = bytes.fromhex(v["application_hex"])
    pid, seq, length = struct.unpack_from(">HHH", raw)
    tc = v["kind"] == "TC"
    structural = (len(raw) == length + 7 and
                  binascii.crc_hqx(raw[:-2], 0xffff) ==
                  int.from_bytes(raw[-2:], "big"))
    assert structural == v["library_valid"], v["name"]
    if not structural:
        assert not v["mission_policy_valid"], v["name"]
        return
    assert pid == ((0x1800 if tc else 0x0800) | v["apid"])
    assert seq == 0xc000 | v["sequence_count"]
    assert raw[6] == 0x20 | v["ack_or_time_status"]
    assert tuple(raw[7:9]) == (v["service"], v["subservice"])
    if tc:
        assert int.from_bytes(raw[9:11], "big") == v["source_or_destination"]
        assert raw[11:-2] == app
        policy = not (v["service"] == 200 and app[3] & 0xfe)
    else:
        counter, destination, coarse, fine = struct.unpack_from(">HHIH", raw, 9)
        assert (counter, destination, coarse, fine) == (
            v["message_type_counter"], v["source_or_destination"],
            v["cuc_coarse"], v["cuc_fine"])
        assert raw[19:-2] == app
        state = v["ack_or_time_status"]
        policy = state in (0, 1, 2, 3) and (state in (1, 2) or not (coarse or fine))
    assert policy == v["mission_policy_valid"], v["name"]
    if v["name"] == "tm_hk_heartbeat_unsynced":
        assert len(app) == 32 and app[:2] == b"\x00\x01"
        assert int.from_bytes(app[2:10], "big") == 2**64 - 1
        assert app[11] == 0
    if v["name"] == "tm_system_hk_p0_unsynced":
        assert int.from_bytes(app[4:12], "big") == 2**64 - 1
        assert app[12:14] == b"\x01\x02"
        offset, apids = 14, []
        for _ in range(app[13]):
            apids.append(int.from_bytes(app[offset:offset+2], "big"))
            assert int.from_bytes(app[offset+21:offset+29], "big") == 2**64-1
            assert app[offset+29] == 0  # this fixture has no cached structures
            offset += 30
        assert offset == len(app)
        topology = json.loads((ROOT / "interfaces/network/reference-topology.json").read_text())
        profile = topology["deployment_profiles"]["obc_pi_ground_mvp"]
        expected = {e["apid"] for e in topology["endpoints"]
                    if e["name"] in profile["required_endpoints"]}
        assert set(apids) == expected
    # Fixed DEC-06 cases: occurrence and emission clocks are independent.
    event_times = {
        "tm_event_boot_unsynced": 2**64-1,
        "tm_event_queued_before_sync": 2**64-1,
        "tm_event_valid_epoch_zero": 0,
        "tm_event_valid_occurrence_invalid_emission": 1700000000000,
    }
    if v["name"] in event_times:
        assert len(app) == 13
        event_id, occurrence, source_state, length = struct.unpack(">HQBH", app)
        assert event_id == 0x1001 and source_state == 2 and length == 0
        assert occurrence == event_times[v["name"]], v["name"]
    # Independent P0 endpoint examples; application validity is distinct from codec validity.
    if "p0_endpoint_contract_valid" in v:
        if v["service"] == 9:
            valid = len(app) == 13 and app[8] == 1
        elif v["service"] == 3:
            expected_size = {0x100: 19, 0x103: 32}[v["apid"]]
            valid = (len(app) == 22 + expected_size and app[:2] == b"\x00\x02"
                     and int.from_bytes(app[20:22], "big") == expected_size)
        elif v["service"] == 5:
            event, _, _, length = struct.unpack_from(">HQBH", app)
            expected = {0x1001:(0x100, (1,), 4), 0x1010:(0x100, (2,), 4),
                        0x1011:(0x100, (3,), 4), 0x1012:(0x100, (1,), 4),
                        0x1040:(0x100, (2,3), 2), 0x1041:(0x100, (1,), 2),
                        0x4001:(0x103, (1,), 4), 0x4010:(0x103, (1,), 2),
                        0x4011:(0x103, (2,), 2), 0x4040:(0x103, (2,3), 2),
                        0x4041:(0x103, (1,), 2)}
            producer, subtypes, size = expected[event]
            valid = (producer == v["apid"] and v["subservice"] in subtypes
                     and length == size and len(app) == 13 + size)
        else:
            raise AssertionError("unhandled endpoint contract fixture")
        assert valid == v["p0_endpoint_contract_valid"], v["name"]
    if not tc and v["service"] == 1 and v["subservice"] == 2:
        assert len(app) == 8 and int.from_bytes(app[6:8], "big") == 0

def emit(vectors, output):
    lines = ["#ifndef EXN_P0_FIXTURES_H", "#define EXN_P0_FIXTURES_H",
             "#include <stdint.h>", "#include <stddef.h>",
             "struct exn_fixture { const char *name; const uint8_t *wire; size_t size;",
             "  int tc, library_valid; unsigned apid, seq, service, subservice, id, flag, counter;",
             "  uint32_t coarse; uint16_t fine; };"]
    for i, v in enumerate(vectors):
        values = ",".join("0x%02xu" % b for b in bytes.fromhex(v["wire_hex"]))
        lines.append("static const uint8_t exn_wire_%d[] = {%s};" % (i, values))
    lines.append("static const struct exn_fixture exn_fixtures[] = {")
    for i, v in enumerate(vectors):
        fields = [int(v["kind"] == "TC"), int(v["library_valid"]), v["apid"],
                  v["sequence_count"], v["service"], v["subservice"],
                  v["source_or_destination"], v["ack_or_time_status"],
                  v["message_type_counter"], v["cuc_coarse"], v["cuc_fine"]]
        lines.append('  {"%s",exn_wire_%d,sizeof(exn_wire_%d),%s},' %
                     (v["name"], i, i, ",".join(str(f)+"u" for f in fields)))
    lines.extend(["};", "#endif", ""])
    Path(output).write_text("\n".join(lines))

def main():
    vectors = json.loads(FIXTURES.read_text())["vectors"]
    for v in vectors:
        check(v)
    by_name = {v["name"]: v for v in vectors}
    for tc_name, tm_name in [
        ("tc_hk_heartbeat", "tm_accept_success_unsynced"),
        ("tc_proxy_reserved_bit1", "tm_accept_failure_invalid_tc"),
        ("tc_proxy_no_mirror_absent_camera", "tm_accept_failure_target_not_configured"),
        ("tc_system_hk_empty", "tm_system_hk_p0_unsynced")]:
        tc, tm = by_name[tc_name], by_name[tm_name]
        assert bytes.fromhex(tm["application_hex"])[:4] == bytes.fromhex(tc["wire_hex"])[:4]
        if tc["expected_service1_failure"] is not None:
            assert int.from_bytes(bytes.fromhex(tm["application_hex"])[4:6], "big") == tc["expected_service1_failure"]
    print(f"PASS {len(vectors)} independent P0 reference vectors")
    if len(sys.argv) > 1:
        emit(vectors, sys.argv[1])

if __name__ == "__main__":
    main()
