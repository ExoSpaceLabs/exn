"""Host policy examples for DEC-11/14–17, not production endpoint code.

Expected results are specified independently of the generated model; use these
examples as downstream acceptance cases. No timing or memory qualification.
"""
from collections import deque
import json
from pathlib import Path
import unittest

import generate_interfaces as gen

ROOT = Path(__file__).resolve().parents[1]


def sequence_diagnostic(last, current):
    if last is None:
        return "first"
    if last == current:
        return "duplicate"
    if current == (last + 1) % 65536:
        return "continuous"
    return "discontinuity"


def clock_state(age_ms, representable=True, holdover=120000, invalid=300000):
    if age_ms is None:
        return "UNSYNCED"
    if not representable or age_ms >= invalid:
        return "INVALID"
    if age_ms >= holdover:
        return "HOLDOVER"
    return "SYNCED"


def uncertainty_bound(*bounds):
    if any(v is None or v == 65535 for v in bounds):
        return 65535
    total = sum(bounds)
    return total if total <= 65534 else 65535


class ReferenceEventQueue:
    def __init__(self, capacity):
        if capacity <= 0:
            raise ValueError("positive capacity required")
        self.capacity = capacity
        self.pending = deque()
        self.lost = 0

    def enqueue(self, packet):
        if len(self.pending) == self.capacity:
            self.pending.popleft()
            self.lost = min(0xffffffff, self.lost + 1)
        self.pending.append(packet)

    def drain(self, handoff):
        # Handoff false means known not accepted; never assume a TCP write is
        # Ground acknowledgement. Ambiguous delivery is not modelled here.
        while self.pending and handoff(self.pending[0]):
            self.pending.popleft()


class RuntimePolicy(unittest.TestCase):
    def setUp(self):
        self.model = gen.load(ROOT)
        self.symbols = gen.validate(self.model)
        self.contract = self.model["p0_contract"]
        self.vectors = {v["name"]: v for v in json.loads(
            (ROOT / "interfaces/vectors/p0.json").read_text())["vectors"]}

    def test_logical_tc_route(self):
        seq = self.contract["time_sequence"]
        self.assertEqual(seq["transport_path"], ["GS", "PI-COMMS", "exn-linkd", "OBC"])
        self.assertEqual(seq["transparent_carriers"], ["PI-COMMS", "exn-linkd"])
        ground = self.vectors["tc_time_ground_provenance"]
        self.assertEqual((ground["apid"], ground["source_or_destination"]), (0x100, 0x10))
        obc = self.vectors["tc_time_obc_independent_sequence"]
        self.assertEqual((obc["apid"], obc["source_or_destination"]), (0x103, 1))
        self.assertEqual(seq["validation"], "diagnostic_only")

    def test_sequence_boundary_examples(self):
        seqs = [65535, 0, 0, 400]
        expected = ["first", "continuous", "duplicate", "discontinuity"]
        last = None
        for seq, want in zip(seqs, expected):
            self.assertEqual(sequence_diagnostic(last, seq), want)
            last = seq
        for name, want in zip(("tc_time_sequence_max", "tc_time_sequence_wrap_unknown",
                               "tc_time_sequence_duplicate_unknown", "tc_time_sequence_restart"), seqs):
            app = bytes.fromhex(self.vectors[name]["application_hex"])
            self.assertEqual(int.from_bytes(app[-2:], "big"), want)

    def test_local_clock_age_boundaries(self):
        self.assertEqual([self.symbols[k] for k in (
            "EXN_TIME_RESYNC_DEFAULT_MS", "EXN_TIME_HOLDOVER_DEFAULT_MS",
            "EXN_TIME_INVALID_DEFAULT_MS")], [60000, 120000, 300000])
        for age, expected in ((None, "UNSYNCED"), (0, "SYNCED"),
                              (119999, "SYNCED"), (120000, "HOLDOVER"),
                              (299999, "HOLDOVER"), (300000, "INVALID"),
                              (999999, "INVALID")):
            self.assertEqual(clock_state(age), expected)
        self.assertEqual(clock_state(1, False), "INVALID")
        self.assertEqual(clock_state(0), "SYNCED")  # accepted new sample
        self.assertEqual(self.contract["clock_freshness"]["distribution_state"], "EXN_TIME_SYNCED")
        self.assertEqual(clock_state(150, holdover=100, invalid=200), "HOLDOVER")

    def test_uncertainty_bounds(self):
        self.assertEqual(self.symbols["EXN_TIME_UNCERTAINTY_UNKNOWN"], 65535)
        for args, expected in (((0, 0, 0), 0), ((20, 3, 2), 25),
                               ((65533, 1), 65534), ((65534, 1), 65535),
                               ((65535, 0), 65535), ((10, None), 65535)):
            self.assertEqual(uncertainty_bound(*args), expected)
        self.assertEqual(self.contract["time_uncertainty"]["propagation"], "conservative_sum")

    def test_event_fifo_outage_overflow_recovery(self):
        cfg = self.contract["event_delivery"]
        self.assertEqual((cfg["queue"], cfg["overflow"], cfg["persistent"]),
                         ("bounded_volatile_fifo", "drop_oldest_queued", False))
        # Capacity 2 is a test fixture, NOT a normative deployment value.
        queue = ReferenceEventQueue(2)
        packets = [bytes.fromhex(self.vectors[n]["wire_hex"]) for n in (
            "tm_obc_boot_structured", "tm_antenna_event_forwarded_by_obc",
            "tm_obc_time_lost")]
        queue.enqueue(packets[0])
        queue.enqueue(packets[1])
        queue.drain(lambda _: False)
        self.assertEqual(list(queue.pending), packets[:2])
        queue.enqueue(packets[2])
        self.assertEqual(queue.lost, 1)
        self.assertEqual(list(queue.pending), packets[1:])
        received = []
        def accept(packet):
            received.append(packet)
            return True
        queue.drain(accept)
        self.assertEqual(received, packets[1:])  # exact original bytes, FIFO
        self.assertEqual(len(queue.pending), 0)
        self.assertEqual(len(ReferenceEventQueue(2).pending), 0)  # volatile restart
        with self.assertRaises(ValueError):
            ReferenceEventQueue(0)


if __name__ == "__main__":
    unittest.main()
