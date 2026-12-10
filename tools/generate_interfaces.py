#!/usr/bin/env python3
"""Generate committed EXN P0 artifacts. No external Python dependencies."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MODEL = "interfaces/model/p0.json"
TEMPLATE = "interfaces/model/exn_interfaces.h.in"
WIDTHS = {"U8": 1, "U16": 2, "U32": 4, "U64": 8}
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def load(root):
    return json.loads((root / MODEL).read_text(), object_pairs_hook=unique_pairs)


def symbols(model):
    result = {}
    for group in list(model["enums"].values()) + list(model["macros"].values()):
        for entry in group:
            name, value = entry["symbol"], entry["value"]
            require(IDENT.fullmatch(name) and name not in result, "invalid/duplicate symbol: " + name)
            require(type(value) is int and 0 <= value <= 0xffffffff or value == "UINT64_MAX",
                    "invalid symbol value: " + name)
            if "bit" in entry:
                require(type(entry["bit"]) is int and 0 <= entry["bit"] < 32 and
                        value == 1 << entry["bit"], "invalid bit: " + name)
            result[name] = value
    return result


def fixed(model, name, stack=()):
    require(name in model["layouts"] and name not in stack, "unknown/cyclic layout: " + name)
    size = 0
    for field in model["layouts"][name]["fields"]:
        kind = field["type"]
        if kind in WIDTHS:
            size += WIDTHS[kind]
        elif kind == "REF":
            require(all(f["type"] not in ("BYTES", "REPEAT") for f in model["layouts"].get(
                field["layout"], {}).get("fields", [])), "REF must be fixed")
            size += fixed(model, field["layout"], stack + (name,))
        else:
            break
    return size


def validate(model):
    require(model["schema_version"] == 1 and model["scope"] == "p0", "unsupported model schema/scope")
    p = model["profile"]
    require(p == {"ccsds_version": 0, "packet_error_control": "crc16", "pus_revision": "C",
                  "identifier_octets": 2, "secondary_header_spare_octets": 0,
                  "sequence_flags": "UNSEG", "byte_order": "big",
                  "tm_time": {"format": "CUC", "epoch": "agency-defined:unix", "pField": "implicit",
                              "coarseOctets": 4, "fineOctets": 2}}, "unsupported P0 wire profile")
    s = symbols(model)
    for group, limit in (("exn_apid_t", 0x7fe), ("exn_pus_id_t", 0xffff), ("exn_service_t", 255)):
        values = [e["value"] for e in model["enums"][group]]
        require(all(type(v) is int and 0 <= v <= limit for v in values) and
                len(values) == len(set(values)), "invalid/duplicate ID in " + group)
    for name, layout in model["layouts"].items():
        require(IDENT.fullmatch(name), "invalid layout name")
        prior = {}
        variable = False
        for field in layout["fields"]:
            n, kind = field["name"], field["type"]
            require(IDENT.fullmatch(n) and n not in prior and not variable, "invalid field order: " + name)
            require(kind in WIDTHS or kind in ("REF", "BYTES", "REPEAT"), "unknown type: " + kind)
            if kind in ("REF", "REPEAT"):
                require(field["layout"] in model["layouts"], "unknown layout reference")
            for key in ("count_from", "length_from"):
                if key in field:
                    require(prior.get(field[key]) in WIDTHS, "invalid count/length reference")
            if kind == "REPEAT":
                require("count_from" in field, "repeat needs count")
            variable = kind in ("BYTES", "REPEAT")
            prior[n] = kind
        fixed(model, name)
    contract = model["p0_contract"]
    require(contract["supported_hk"] == ["EXN_HK_HEARTBEAT", "EXN_HK_HEALTH"], "P0 HK scope")
    producers = set()
    for entry in contract["health_extensions"]:
        producer, layout = entry["producer"], entry["layout"]
        require(producer in ("APID_OBC", "APID_ANTENNA") and producer not in producers, "health producer")
        require(layout in model["layouts"] and all(f["type"] in WIDTHS for f in model["layouts"][layout]["fields"]), "health extension layout")
        producers.add(producer)
    require(producers == {"APID_OBC", "APID_ANTENNA"}, "missing P0 HEALTH extension")
    event_ids = set()
    for entry in contract["events"]:
        event, producer, layout = entry["event"], entry["producer"], entry["layout"]
        require(event in s and event.startswith("EXN_EVENT_") and s[event] not in event_ids, "duplicate/unknown event")
        require(producer in producers and (s[event] >> 12) == (1 if producer == "APID_OBC" else 4), "event producer namespace")
        require(layout in model["layouts"] and all(f["type"] in WIDTHS for f in model["layouts"][layout]["fields"]), "event layout")
        require(entry["subtypes"] and len(set(entry["subtypes"])) == len(entry["subtypes"]) and all(v in (1, 2, 3, 4) for v in entry["subtypes"]), "event severity")
        event_ids.add(s[event])
    require(event_ids == {e["value"] for e in model["enums"]["exn_p0_event_id_t"]}, "missing event bindings")
    require(s["EXN_TIME_SOURCE_GROUND"] == 1, "approved Ground provenance allocation")
    require(contract["time_sequence"] == {"ownership": "immediate_sender", "width_bits": 16,
            "hops": [{"source": "PUSID_GS", "destination": "APID_OBC"},
                     {"source": "PUSID_OBC", "destination": "APID_ANTENNA"}],
            "transport_path": ["GS", "PI-COMMS", "exn-linkd", "OBC"],
            "transparent_carriers": ["PI-COMMS", "exn-linkd"],
            "validation": "diagnostic_only", "modulus": 65536}, "DEC-11/14 time sequence ownership")
    require(contract["clock_freshness"] == {"resync_ms": "EXN_TIME_RESYNC_DEFAULT_MS",
            "holdover_ms": "EXN_TIME_HOLDOVER_DEFAULT_MS", "invalid_ms": "EXN_TIME_INVALID_DEFAULT_MS",
            "age_clock": "local_monotonic_since_accepted_sync", "distribution_state": "EXN_TIME_SYNCED",
            "configurable": True}, "DEC-15 clock freshness")
    require(0 < s["EXN_TIME_RESYNC_DEFAULT_MS"] < s["EXN_TIME_HOLDOVER_DEFAULT_MS"] <
            s["EXN_TIME_INVALID_DEFAULT_MS"], "invalid default time ages")
    require(contract["time_uncertainty"] == {"units": "ms", "unknown": "EXN_TIME_UNCERTAINTY_UNKNOWN",
            "propagation": "conservative_sum", "overflow": "unknown", "unqualified_bound": "unknown"}
            and s["EXN_TIME_UNCERTAINTY_UNKNOWN"] == 65535, "DEC-16 uncertainty")
    require(contract["event_delivery"] == {"queue": "bounded_volatile_fifo", "overflow": "drop_oldest_queued",
            "count_losses": True, "drain_on_recovery": True, "persistent": False, "guaranteed_delivery": False,
            "capacity": "deployment_defined_positive"}, "DEC-17 event delivery")
    require(contract["system_hk_cache"] == {"encoding": "complete_hk_application_data",
            "embedded_structure_id_matches": True, "includes_sample_timestamp": True,
            "includes_packet_headers_or_crc": False}, "DEC-12 cache encoding")
    require(contract["event_routing"] == {"authority": "APID_OBC", "onboard_destination": "PUSID_OBC",
            "ground_destination": "PUSID_GS", "forwarded_changes": ["pus_destination_id", "crc16"],
            "preserve_producer": True}, "DEC-13 event routing")
    seen_names, seen_ids = set(), set()
    for m in model["messages"]:
        name = m["name"]
        require(IDENT.fullmatch(name) and name not in seen_names, "duplicate/invalid message: " + name)
        seen_names.add(name)
        require(m["kind"] in ("TC", "TM"), "invalid packet kind")
        for key, prefix in (("service", "SVC_"), ("subservice", "SUB_"), ("apid", "APID_"), ("pusid", "PUSID_")):
            require(m[key] in s and m[key].startswith(prefix), "invalid symbol: " + m[key])
        pair = (m["kind"], s[m["service"]], s[m["subservice"]])
        require(0 < pair[1] <= 255 and 0 < pair[2] <= 255 and pair not in seen_ids, "duplicate/invalid message ID")
        seen_ids.add(pair)
        require(m["layout"] in model["layouts"], "unknown message layout")
        require(type(m["template_capacity"]) is int and
                fixed(model, m["layout"]) + (5 if m["kind"] == "TC" else 13) <= m["template_capacity"] <= 8192,
                "invalid template capacity: " + name)
        if m["kind"] == "TC":
            require(m["ack"] in s and 0 <= s[m["ack"]] <= 15, "invalid ACK")
    return s


def literal(entry):
    value = entry["value"]
    if isinstance(value, str):
        return value
    if "bit" in entry:
        return "(1u << %d)" % entry["bit"]
    if entry.get("hex"):
        return "0x" + format(value, "0%dX" % entry["hex"]) + "u"
    return str(value) + "u"


def render_header(model, template):
    def replace(match):
        kind, name = match.groups()
        if kind == "ENUM":
            values = model["enums"][name]
            return "typedef enum {\n" + ",\n".join(
                "  " + e["symbol"] + " = " + literal(e) for e in values) + "\n} " + name + ";"
        if kind == "MACROS":
            return "\n".join("#define " + e["symbol"] + " " + literal(e) for e in model["macros"][name])
        layout = model["layouts"][name]
        lines = ["typedef struct EXN_PACKED {"]
        for f in layout["fields"]:
            t, n = f["type"], f["name"]
            if t == "REF":
                lines.append("  " + model["layouts"][f["layout"]]["c_type"] + " " + n + ";")
            elif t == "U8":
                lines.append("  uint8_t " + n + ";")
            elif t in WIDTHS:
                lines.append("  uint8_t %s_be[%d];" % (n, WIDTHS[t]))
        lines.append("} " + layout["c_type"] + ";")
        return "\n".join(lines)
    tokens = re.findall(r"@(ENUM|MACROS|STRUCT):(\w+)@", template)
    expected = ({("ENUM", n) for n in model["enums"]} | {("MACROS", n) for n in model["macros"]} |
                {("STRUCT", n) for n, layout in model["layouts"].items() if "c_type" in layout})
    require(len(tokens) == len(set(tokens)) and set(tokens) == expected, "missing/duplicate header template token")
    return re.sub(r"@(ENUM|MACROS|STRUCT):(\w+)@", replace, template)


def app_data(model, layout):
    result = []
    for f in model["layouts"][layout]["fields"]:
        t = f["type"]
        a = {"name": f["name"], "type": t if t in WIDTHS else "BYTES"}
        if t in WIDTHS:
            a["bits"] = WIDTHS[t] * 8
        if t == "REF":
            a["length"] = fixed(model, f["layout"])
        if "description" in f:
            a["description"] = f["description"]
        if "length_from" in f:
            a["lengthFrom"] = f["length_from"]
        if "count_from" in f:
            a["countFrom"] = f["count_from"]
        if t == "REPEAT":
            a["elementLayout"] = f["layout"]
        result.append(a)
    return result


def packet_json(model, m, s):
    p, tc = model["profile"], m["kind"] == "TC"
    header = {"selector": "PUS:rev" + p["pus_revision"] + ":" + m["kind"]}
    if tc:
        header["acknowledgementFlags"] = s[m["ack"]]
    header.update(service=s[m["service"]], subservice=s[m["subservice"]])
    if tc:
        header["sourceId"] = s[m["pusid"]]
    else:
        header.update(messageTypeCounter=0, timeReferenceStatus=0,
                      destinationId=s[m["pusid"]], time=p["tm_time"])
    result = {"name": m["name"], "packetErrorControl": p["packet_error_control"],
              "primaryHeader": {"version": p["ccsds_version"], "type": m["kind"],
                                "apid": s[m["apid"]], "apidPolicy": "destination" if tc else "producer",
                                "secHdrFlag": 1, "seqFlags": p["sequence_flags"]},
              "pusHeader": header}
    if m.get("proxyPreamble") is False:
        result["proxyPreamble"] = False
    result.update(appData=app_data(model, m["layout"]), notes=m["notes"])
    return json.dumps(result, indent=2, ensure_ascii=False) + "\n"


def packet_cfg(model, m, s):
    p, tc = model["profile"], m["kind"] == "TC"
    lines = ["# Generated from interfaces/model/p0.json; do not edit.", "# " + m["notes"], "",
             "ccsds_packet_error_control:string=" + p["packet_error_control"],
             "data_field_size:int=%d" % m["template_capacity"],
             "ccsds_version_number:int=%d" % p["ccsds_version"],
             "ccsds_APID:int=0x%X" % s[m["apid"]], "ccsds_segmented:bool=false", "",
             "define_secondary_header:bool=true", "secondary_header_type:string=PUS:rev" + p["pus_revision"] + ":" + m["kind"],
             "secondary_header_spare_octets:int=%d" % p["secondary_header_spare_octets"],
             "pus_service_type:uint=%d" % s[m["service"]],
             "pus_service_subtype:uint=%d" % s[m["subservice"]]]
    if tc:
        lines += ["pus_acknowledgement_flags:uint=0x%X" % s[m["ack"]],
                  "pus_source_id:uint=0x%04X" % s[m["pusid"]]]
    else:
        t = p["tm_time"]
        lines += ["pus_message_type_counter:uint=0", "pus_time_reference_status:uint=0",
                  "pus_destination_id:uint=0x%04X" % s[m["pusid"]],
                  "pus_time_format:string=" + t["format"].lower(),
                  "pus_time_epoch:string=" + t["epoch"].split(":")[0],
                  "pus_time_p_field:string=" + t["pField"],
                  "pus_time_coarse_octets:int=%d" % t["coarseOctets"],
                  "pus_time_fine_octets:int=%d" % t["fineOctets"],
                  "pus_time_coarse:uint=0", "pus_time_fine:uint=0"]
    return "\n".join(lines) + "\n"


def markdown(model, s):
    lines = ["# Generated P0 interface reference", "",
             "Generated from "+chr(96)+"interfaces/model/p0.json"+chr(96)+". Operational semantics remain in the [central ICD](ICD.md) and [common services](component-services.md).",
             "", "## Message catalogue", "",
             "| Message | Service/subservice | Default APID | PUS ID | Layout |",
             "|---|---|---|---|---|"]
    for m in model["messages"]:
        lines.append("| %s | %s[%d,%d] | 0x%03X | 0x%04X | %s |" %
                     (m["name"], m["kind"], s[m["service"]], s[m["subservice"]],
                      s[m["apid"]], s[m["pusid"]], m["layout"]))
    lines += ["", "## Fixed prefixes and variable bodies", ""]
    for n, layout in model["layouts"].items():
        lines += ["### " + n, "", "Fixed prefix: %d bytes." % fixed(model, n), ""]
        if layout["fields"]:
            lines += ["| Field | Encoding |", "|---|---|"]
            for f in layout["fields"]:
                encoding = f["type"] + (" " + f["layout"] if "layout" in f else "")
                if "length_from" in f:
                    encoding += " (length: " + f["length_from"] + ")"
                if "count_from" in f:
                    encoding += " (count: " + f["count_from"] + ")"
                lines.append("| " + f["name"] + " | " + encoding + " |")
            lines.append("")
    lines += ["## P0 endpoint-specific bindings", "",
              "Supported HK: " + ", ".join(model["p0_contract"]["supported_hk"]) + ".", "",
              "| Producer | HEALTH extension | Bytes |", "|---|---|---:|"]
    for entry in model["p0_contract"]["health_extensions"]:
        lines.append("| 0x%03X | %s | %d |" % (s[entry["producer"]], entry["layout"], fixed(model, entry["layout"])))
    lines += ["", "| Event | ID | Producer | Subtypes | Auxiliary layout | Bytes |", "|---|---|---|---|---|---:|"]
    for entry in model["p0_contract"]["events"]:
        lines.append("| %s | 0x%04X | 0x%03X | %s | %s | %d |" %
                     (entry["event"], s[entry["event"]], s[entry["producer"]],
                      ", ".join(str(v) for v in entry["subtypes"]), entry["layout"], fixed(model, entry["layout"])))
    lines += [""]
    lines += ["## P0 routing and cache policies","","- DEC-11: logical TC originator owns time sequence; Ground TC crosses PI-COMMS/exn-linkd unchanged; OBC originates independent distribution.","- DEC-12: complete HK Application Data cached; embedded structure ID matches outer ID; original sample timestamp retained; no packet headers or CRC.","- DEC-13: onboard event destination OBC; OBC forwards to Ground, changing only PUS destination and CRC.","- DEC-14: diagnostic application sequence, modulo 65536; no sequence-only rejection.","- DEC-15: reference resync 60000 ms, HOLDOVER 120000 ms, INVALID 300000 ms; distribute only while SYNCED.","- DEC-16: conservative uncertainty; unknown 0xFFFF, including unqualified or overflowing bounds.","- DEC-17: bounded volatile FIFO, drop oldest queued on overflow, count losses, drain after recovery; no guaranteed delivery.",""]
    lines += ["## Deferred", "", "\n".join("- " + x for x in model["deferred"]), ""]
    return "\n".join(lines)


def outputs(root, model):
    s = validate(model)
    result = {"interfaces/mcu-rtos/exn_interfaces.h": render_header(model, (root / TEMPLATE).read_text()),
              "docs/p0-interface-reference.md": markdown(model, s)}
    for m in model["messages"]:
        name = m["kind"].lower() + "/" + m["name"]
        result["interfaces/ccsdspack/" + name + ".cfg"] = packet_cfg(model, m, s)
        result["interfaces/json/" + name + ".json"] = packet_json(model, m, s)
    result["interfaces/model/generated-files.json"] = json.dumps({"paths": sorted(result)}, indent=2) + "\n"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="reject missing or stale generated outputs")
    args = parser.parse_args()
    try:
        model = load(ROOT)
        generated = outputs(ROOT, model)
        manifest = ROOT / "interfaces/model/generated-files.json"
        if manifest.is_file():
            previous = json.loads(manifest.read_text())["paths"]
            obsolete = [p for p in previous if p not in generated and (ROOT / p).is_file()]
            require(not obsolete, "remove obsolete generated outputs explicitly: " + ", ".join(obsolete))
        stale = []
        for path, content in generated.items():
            dest = ROOT / path
            if args.check:
                if not dest.is_file() or dest.read_bytes() != content.encode("utf-8"):
                    stale.append(path)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content.encode("utf-8"))
        if stale:
            print("Generated artifact drift:\n" + "\n".join(stale), file=sys.stderr)
            return 1
        print(("Checked" if args.check else "Generated") + " %d artifacts" % len(generated))
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print("Interface generation failed: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
