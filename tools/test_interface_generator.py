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
                    "event_report":13, "set_mission_time":13, "empty":0,
                    "p0_obc_health_extension":19, "p0_antenna_health_extension":32,
                    "p0_event_boot":4, "p0_event_supervision":4,
                    "p0_event_link":2, "p0_event_time":2}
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
                    if v["name"] in expected:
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


    def test_p0_endpoint_contract(self):
        bindings = self.model["p0_contract"]
        health = {self.s[e["producer"]]: e["layout"] for e in bindings["health_extensions"]}
        events = {self.s[e["event"]]: e for e in bindings["events"]}
        fixtures = json.loads((ROOT/"interfaces/vectors/p0.json").read_text())["vectors"]
        checked = 0
        for v in fixtures:
            if "p0_endpoint_contract_valid" not in v:
                continue
            checked += 1
            app = bytes.fromhex(v["application_hex"])
            with self.subTest(vector=v["name"]):
                try:
                    if v["service"] == 9:
                        values, end = decode(self.model, "set_mission_time", app)
                        valid = end == len(app) and values["source"] == self.s["EXN_TIME_SOURCE_GROUND"]
                    elif v["service"] == 3:
                        hk, end = decode(self.model, "hk_report", app)
                        body = hk["structure_body"]
                        prefix, end = decode(self.model, "hk_health", body)
                        ext = prefix["extension"]
                        values, used = decode(self.model, health[v["apid"]], ext)
                        valid = (hk["structure_id"] == self.s["EXN_HK_HEALTH"] and
                                 end == len(body) and used == len(ext) and
                                 prefix["health_flags"] == 0)
                        for field in ("uart_ready", "ground_connected", "router_connected"):
                            if field in values:
                                valid = valid and values[field] in (0, 1)
                    else:
                        prefix, end = decode(self.model, "event_report", app)
                        binding = events[prefix["event_id"]]
                        aux = prefix["data"]
                        values, used = decode(self.model, binding["layout"], aux)
                        valid = (end == len(app) and used == len(aux) and
                                 self.s[binding["producer"]] == v["apid"] and
                                 v["subservice"] in binding["subtypes"])
                        if binding["layout"] == "p0_event_supervision":
                            target = {"EXN_EVENT_OBC_STALE":2, "EXN_EVENT_OBC_OFFLINE":3,
                                      "EXN_EVENT_OBC_RESTORED":1}[binding["event"]]
                            valid = valid and values["affected_apid"] == self.s["APID_ANTENNA"]
                            valid = valid and values["new_state"] == target
                        if binding["layout"] == "p0_event_link":
                            valid = valid and values["link_id"] in (1, 2)
                            valid = valid and values["connected"] == int(binding["event"].endswith("_UP"))
                        if binding["layout"] == "p0_event_time":
                            valid = valid and values["previous_time_state"] in range(4)
                            valid = valid and values["new_time_state"] in range(4)
                            if binding["event"].endswith("_LOST"):
                                valid = valid and values["previous_time_state"] == 1 and values["new_time_state"] != 1
                            else:
                                valid = valid and values["previous_time_state"] != 1 and values["new_time_state"] == 1
                except (ValueError, KeyError):
                    valid = False
                self.assertEqual(valid, v["p0_endpoint_contract_valid"])
        self.assertEqual(checked, 19)

    def test_invalid_p0_event_binding(self):
        m = copy.deepcopy(self.model)
        m["p0_contract"]["events"][0]["producer"] = "APID_ANTENNA"
        with self.assertRaises(ValueError):
            gen.validate(m)


    def test_complete_hk_cache_contract(self):
        cache = self.model["p0_contract"]["system_hk_cache"]
        self.assertEqual(cache["encoding"], "complete_hk_application_data")
        vectors = json.loads((ROOT/"interfaces/vectors/p0.json").read_text())["vectors"]
        by_name = {v["name"]: v for v in vectors}
        checked = 0
        for v in vectors:
            if "p0_cache_valid" not in v:
                continue
            checked += 1
            with self.subTest(vector=v["name"]):
                app = bytes.fromhex(v["application_hex"])
                snapshot, end = decode(self.model, "system_hk", app)
                valid = end == len(app)
                for endpoint in snapshot["endpoints"]:
                    seen = set()
                    for block in endpoint["structures"]:
                        sid = block["structure_id"]
                        try:
                            hk, used = decode(self.model, "hk_report", block["block"])
                            body = hk["structure_body"]
                            valid = valid and used == len(block["block"]) and hk["structure_id"] == sid
                            valid = valid and sid not in seen
                            if sid == 1:
                                _, size = decode(self.model, "hk_heartbeat", body)
                                valid = valid and size == len(body)
                            elif sid == 2:
                                prefix, size = decode(self.model, "hk_health", body)
                                name = "p0_obc_health_extension" if endpoint["producer_apid"] == 256 else "p0_antenna_health_extension"
                                _, ext_size = decode(self.model, name, prefix["extension"])
                                valid = valid and size == len(body) and ext_size == len(prefix["extension"])
                            else:
                                valid = False
                        except ValueError:
                            valid = False
                        seen.add(sid)
                self.assertEqual(valid, v["p0_cache_valid"])
                if v["name"] == "tm_system_hk_complete_cache":
                    self.assertEqual(len(app), 265)
                    obc, antenna = snapshot["endpoints"]
                    for endpoint, health in [(obc, "tm_obc_health_extension"), (antenna, "tm_antenna_health_extension")]:
                        blocks = {b["structure_id"]: b["block"] for b in endpoint["structures"]}
                        self.assertEqual(blocks[1], bytes.fromhex(by_name["tm_hk_heartbeat_unsynced"]["application_hex"]))
                        self.assertEqual(blocks[2], bytes.fromhex(by_name[health]["application_hex"]))
        self.assertEqual(checked, 4)

    def test_independent_sequence_and_event_routing(self):
        contract = self.model["p0_contract"]
        self.assertEqual(contract["time_sequence"]["ownership"], "immediate_sender")
        self.assertEqual(contract["event_routing"]["forwarded_changes"], ["pus_destination_id", "crc16"])
        vectors = {v["name"]:v for v in json.loads((ROOT/"interfaces/vectors/p0.json").read_text())["vectors"]}
        g = vectors["tc_time_ground_provenance"]
        o = vectors["tc_time_obc_independent_sequence"]
        gt, _ = decode(self.model, "set_mission_time", bytes.fromhex(g["application_hex"]))
        ot, _ = decode(self.model, "set_mission_time", bytes.fromhex(o["application_hex"]))
        self.assertEqual(gt["source"], ot["source"])
        self.assertNotEqual(gt["sequence"], ot["sequence"])
        self.assertEqual((g["source_or_destination"],o["source_or_destination"]),(16,1))
        src = vectors["tm_antenna_ground_up"]
        dest = vectors["tm_antenna_event_forwarded_by_obc"]
        for field in ("apid", "sequence_count", "message_type_counter", "ack_or_time_status",
                      "cuc_coarse", "cuc_fine", "application_hex", "service", "subservice"):
            self.assertEqual(src[field], dest[field])
        self.assertEqual((src["source_or_destination"],dest["source_or_destination"]),(1,16))


if __name__ == "__main__":
    unittest.main()
