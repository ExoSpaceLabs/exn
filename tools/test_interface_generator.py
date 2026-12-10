"""Independent contract checks: do not regenerate golden vectors here."""
import copy
import json
from pathlib import Path
import re
import unittest

import generate_interfaces as gen

ROOT = Path(__file__).resolve().parents[1]


def decode(model, layout, data, offset=0):
    values = {}
    for field in model["layouts"][layout]["fields"]:
        name, kind = field["name"], field["type"]
        if kind in gen.WIDTHS:
            n = gen.WIDTHS[kind]
            if offset + n > len(data):
                raise ValueError("truncated " + name)
            values[name] = int.from_bytes(data[offset:offset+n], "big")
            offset += n
        elif kind == "REF":
            values[name], offset = decode(model, field["layout"], data, offset)
        elif kind == "REPEAT":
            count = values[field["count_from"]]
            values[name] = []
            for _ in range(count):
                row, end = decode(model, field["layout"], data, offset)
                if end <= offset:
                    raise ValueError("empty repeat")
                values[name].append(row)
                offset = end
        else:
            n = values[field["length_from"]] if "length_from" in field else len(data)-offset
            if offset+n > len(data):
                raise ValueError("truncated bytes: " + name)
            values[name] = data[offset:offset+n]
            offset += n
    return values, offset


class InterfaceModel(unittest.TestCase):
    def setUp(self):
        self.model = gen.load(ROOT)
        self.s = gen.validate(self.model)

    def test_committed_outputs(self):
        for path, content in gen.outputs(ROOT, self.model).items():
            with self.subTest(path=path):
                self.assertEqual((ROOT/path).read_bytes(), content.encode("utf-8"))

    def test_duplicate_and_invalid_ids(self):
        m = copy.deepcopy(self.model)
        m["enums"]["exn_apid_t"][1]["value"] = m["enums"]["exn_apid_t"][0]["value"]
        with self.assertRaises(ValueError):
            gen.validate(m)
        m = copy.deepcopy(self.model)
        m["messages"].append(copy.deepcopy(m["messages"][0]))
        with self.assertRaises(ValueError):
            gen.validate(m)

    def test_invalid_layout_reference(self):
        m = copy.deepcopy(self.model)
        m["layouts"]["system_hk"]["fields"][-1]["count_from"] = "missing"
        with self.assertRaises(ValueError):
            gen.validate(m)

    def test_fixed_prefix_sizes(self):
        expected = {"request_id":4, "verification_failure":8, "verification_success":4,
                    "verification_progress":6, "route_envelope":4, "system_hk":14,
                    "system_hk_endpoint":30, "system_hk_structure":8, "hk_report":10,
                    "hk_request":2, "hk_heartbeat":22, "hk_health":12,
                    "event_report":13, "set_mission_time":13, "empty":0}
        self.assertEqual({name:gen.fixed(self.model,name) for name in expected},expected)

    def test_topology_and_icd_identities(self):
        topology = json.loads((ROOT/"interfaces/network/reference-topology.json").read_text())
        names = {"OBC":"OBC", "PI-CAM":"PI_CAM", "FPGA":"FPGA",
                 "PI-COMMS":"ANTENNA", "PI-MGMT":"PI_MGMT", "GS":"GS"}
        for row in topology["endpoints"]:
            n = names[row["name"]]
            self.assertEqual((row["apid"],row["pus_id"]),(self.s["APID_"+n],self.s["PUSID_"+n]))
        icd = (ROOT/"docs/ICD.md").read_text()
        section = icd.split("### 0.1 Normative endpoint identities",1)[1].split("## 1.",1)[0]
        ids = re.findall(r"\|\s*\x600x([0-9A-Fa-f]+)\x60\s*\|\s*\x600x([0-9A-Fa-f]+)\x60\s*\|",section)
        self.assertEqual({(int(a,16),int(b,16)) for a,b in ids},
                         {(e["apid"],e["pus_id"]) for e in topology["endpoints"]})
        self.assertEqual(len(ids),len(names))
        self.assertEqual(set(topology["deployment_profiles"]["obc_pi_ground_mvp"]["required_endpoints"]),
                         {"OBC","PI-COMMS"})

    def test_approved_periodic_hk_deferral(self):
        self.assertEqual(self.s["SUB_HK_ENABLE_PERIODIC"], 5)
        self.assertEqual(self.s["SUB_HK_DISABLE_PERIODIC"], 6)
        self.assertFalse(any(m["service"] == "SVC_HK" and
                             self.s[m["subservice"]] in (5, 6)
                             for m in self.model["messages"]))
        self.assertTrue(any(m["service"] == "SVC_HK" and
                            self.s[m["subservice"]] == 27
                            for m in self.model["messages"]))

    def test_independent_vectors_against_layouts(self):
        vectors = json.loads((ROOT/"interfaces/vectors/p0.json").read_text())["vectors"]
        messages = {(m["kind"],self.s[m["service"]],self.s[m["subservice"]]):m
                    for m in self.model["messages"]}
        failure_codes = {e["value"] for e in self.model["enums"]["exn_verification_failure_code_t"]}
        for v in vectors:
            if not v["library_valid"]:
                continue
            with self.subTest(vector=v["name"]):
                app = bytes.fromhex(v["application_hex"])
                pair = v["kind"],v["service"],v["subservice"]
                if v["service"] == 200:  # proxy envelope belongs to P0; Camera body is not migrated
                    values,end = decode(self.model,"route_envelope",app)
                    self.assertEqual(end,4)
                    self.assertEqual(not bool(values["options"] & ~self.s["EXN_ROUTE_OPTIONS_MASK"]),
                                     v["mission_policy_valid"])
                    continue
                m = messages[pair]
                values,end = decode(self.model,m["layout"],app)
                self.assertEqual(end,len(app))
                if m["layout"] == "event_report":
                    expected = {"tm_event_boot_unsynced": 2**64-1,
                                "tm_event_queued_before_sync": 2**64-1,
                                "tm_event_valid_epoch_zero": 0,
                                "tm_event_valid_occurrence_invalid_emission": 1700000000000}
                    self.assertEqual(self.s["EXN_UNIX_MS_UNAVAILABLE"], "UINT64_MAX")
                    self.assertEqual(values["event_unix_ms"], expected[v["name"]])
                    self.assertEqual(values["data_length"], len(values["data"]))
                if m["layout"] == "verification_failure":
                    self.assertIn(values["failure_code"],failure_codes)
                    self.assertEqual(values["failure_data"],b"")
                if m["layout"] == "hk_report" and values["structure_id"] == self.s["EXN_HK_HEARTBEAT"]:
                    hb,end = decode(self.model,"hk_heartbeat",values["structure_body"])
                    self.assertEqual(end,len(values["structure_body"]))
                    self.assertEqual(hb["time_state"],self.s["EXN_TIME_UNSYNCED"])
                    self.assertEqual(values["sample_unix_ms"],2**64-1)
                if m["layout"] == "system_hk":
                    self.assertEqual(values["snapshot_unix_ms"],2**64-1)
                    self.assertEqual({e["producer_apid"] for e in values["endpoints"]},
                                     {self.s["APID_OBC"],self.s["APID_ANTENNA"]})
                    for e in values["endpoints"]:
                        self.assertEqual(e["last_recovery_unix_ms"],2**64-1)


if __name__ == "__main__":
    unittest.main()
