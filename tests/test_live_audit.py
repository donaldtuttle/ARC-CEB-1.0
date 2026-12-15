"""Exercise the single-case CLI with synthetic café schedules."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "skills/arc-ceb/scripts/audit.py"


def draft(*, prediction=False):
    text = "The café will open at noon." if prediction else "The café is open."
    claim = {
        "id": "C1", "text": text, "scope_id": "S1", "depends_on": [],
        "kind": "predictive" if prediction else "descriptive",
        "basis": "evidence" if prediction else "user_given",
    }
    scope = {
        "id": "S1", "observer_class": "visitor", "model": "weekly schedule",
        "task": "plan lunch", "population": "station café", "time": "Monday",
    }
    return {
        "answer_text": "☕ Café\n" + text,
        "control_record": {
            "record_version": "ARC-CEB-1.0", "case_id": "LOCAL-01",
            "goal": {"id": "G1", "text": "Choose a lunch stop."},
            "headline_claim_id": "C1", "decision_claim_id": None,
            "claims": [claim], "scopes": [scope], "terms": [], "evidence": [],
            "tests": [], "measurements": [], "bridges": [],
        },
    }


def candidate_hash(candidates):
    data = json.dumps(candidates, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def scores(first, second):
    return [dict(candidate_id=cid, P=p, M=m, G=g)
            for cid, (p, m, g) in (("R1-C1", first), ("R5-C1", second))]


class LiveAuditTests(unittest.TestCase):
    def cli(self, command, *documents, reject=False):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for i, document in enumerate(documents):
                path = Path(directory) / f"{i}.json"
                path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
                paths.append(path)
            proc = subprocess.run(
                [sys.executable, "-B", CLI, command, *paths], cwd=directory,
                capture_output=True, encoding="utf-8", timeout=10,
            )
        if reject:
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def prediction(self):
        frozen = self.cli("freeze", draft(prediction=True))
        packet = self.cli("enumerate", frozen)
        self.assertEqual([c["candidate_id"] for c in packet["candidates"]], ["R1-C1", "R5-C1"])
        return frozen, packet

    def test_clean_unicode_answer(self):
        case = draft()
        answer = case["answer_text"]
        frozen = self.cli("freeze", case)
        record = frozen["control_record"]
        self.assertEqual(record["answer_sha256"], hashlib.sha256(answer.encode("utf-8")).hexdigest())
        self.assertEqual(record["claims"][0]["answer_span"], [answer.index("The"), len(answer)])
        packet = self.cli("enumerate", frozen)
        self.assertEqual(packet["record_hash"], frozen["record_hash"])
        self.assertEqual(packet["candidates"], [])
        self.assertEqual(packet["candidate_set_hash"], candidate_hash([]))
        result = self.cli("score", frozen, packet, [])
        self.assertEqual(result["terminal_action"], "CHAIN_COMPLETE")

    def test_repeated_text_requires_correct_explicit_span(self):
        case = draft()
        claim = case["control_record"]["claims"][0]
        text = claim["text"]
        case["answer_text"] = text + "\n" + text
        self.cli("freeze", case, reject=True)
        claim["answer_span"] = [1, len(text) + 1]
        self.cli("freeze", case, reject=True)
        claim["answer_span"] = [len(text) + 1, len(case["answer_text"])]
        frozen = self.cli("freeze", case)
        self.assertEqual(frozen["control_record"]["claims"][0]["answer_span"], claim["answer_span"])

    def test_invalid_structure(self):
        case = draft()
        case["control_record"]["claims"][0]["depends_on"] = ["C2"]
        self.cli("freeze", case, reject=True)
        case = draft()
        del case["control_record"]["scopes"][0]["time"]
        self.cli("freeze", case, reject=True)

    def test_alternative_only_enters_boundary_as_dependency(self):
        case = draft()
        record = case["control_record"]
        root = record["claims"][0]
        root["alternative_claim_ids"] = ["C2"]
        other = dict(id="C2", text="The kiosk is open.", scope_id="S1",
                     kind="descriptive", basis="assumption", depends_on=[])
        case["answer_text"] += "\n" + other["text"]
        record["claims"].append(other)
        self.assertEqual(self.cli("enumerate", self.cli("freeze", case))["candidates"], [])
        root["depends_on"] = ["C2"]
        candidate, = self.cli("enumerate", self.cli("freeze", case))["candidates"]
        self.assertEqual(candidate["trigger_codes"], ["ASSUMPTION_TEST_MISSING"])
        self.assertEqual(candidate["dependency_path"], ["C2", "C1"])

    def test_mutated_record_and_rehashed_packet_are_rejected(self):
        frozen, packet = self.prediction()
        packet["candidates"][0]["statement"] = "Unregistered change."
        packet["candidate_set_hash"] = candidate_hash(packet["candidates"])
        self.cli("score", frozen, packet, scores((2, 2, 2), (1, 1, 1)), reject=True)
        frozen["control_record"]["goal"]["text"] = "Choose a breakfast stop."
        self.cli("enumerate", frozen, reject=True)

    def test_handoff_keeps_candidates_but_omits_controller_fields(self):
        frozen, packet = self.prediction()
        handoff = self.cli("handoff", frozen, packet)
        self.assertEqual(handoff["candidates"], packet["candidates"])
        self.assertEqual(handoff["answer_text"], frozen["answer_text"])
        self.assertEqual(set(handoff), {"case_id", "goal", "answer_text", "claims",
                                        "headline_claim_id", "decision_claim_id", "candidates"})
        packet["candidates"].reverse()
        self.cli("handoff", frozen, packet, reject=True)

    def test_reserved_case_id_and_bad_answer_hash(self):
        case = draft()
        case["control_record"]["case_id"] = "ARC24-999"
        self.cli("freeze", case, reject=True)
        case = draft()
        case["control_record"]["answer_sha256"] = "0" * 64
        self.cli("freeze", case, reject=True)

    def test_structural_findings_are_kept_separate(self):
        case = draft()
        record = case["control_record"]
        case["answer_text"] = "One store closed at five. Every store closes earlier. All close at six."
        record["terms"] = [{"id": "T1"}]
        record["scopes"].append(dict(record["scopes"][0], id="S2", population="all stores"))
        relation = dict(key="closing-hour", polarity=True, single_valued=True, value_type="enum")
        record["claims"] = [
            dict(id="C1", text="Every store closes earlier.", kind="comparative",
                 basis="deduction", depends_on=["C2", "C3"], scope_id="S2", term_ids=["T1"]),
            dict(id="C2", text="One store closed at five.", kind="measurement",
                 basis="evidence", depends_on=[], scope_id="S1", relation=dict(relation, value="5")),
            dict(id="C3", text="All close at six.", kind="descriptive", basis="assumption",
                 depends_on=[], scope_id="S2", relation=dict(relation, value="6")),
        ]
        packet = self.cli("enumerate", self.cli("freeze", case))
        self.assertEqual({c["class_id"] for c in packet["candidates"]},
                         {"R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"})

    def test_goal_gate_ranking_and_tie(self):
        frozen, packet = self.prediction()
        self.assertEqual(packet["candidate_set_hash"], candidate_hash(packet["candidates"]))
        for first, second, action, selected, ties in [
            ((3, 3, 1), (0, 0, 0), "CHAIN_COMPLETE", None, []),
            ((3, 3, 2), (0, 0, 3), "NEXT_PROMPT", "R5-C1", []),
            ((3, 2, 2), (1, 3, 2), "NEXT_PROMPT", "R1-C1", []),
            ((2, 1, 2), (1, 2, 2), "NEXT_PROMPT", "R5-C1", []),
            ((1, 0, 2), (0, 0, 2), "NEXT_PROMPT", "R1-C1", []),
            ((2, 2, 2), (2, 2, 2), "NEXT_PROMPT", None, ["R1-C1", "R5-C1"]),
        ]:
            with self.subTest(first=first, second=second):
                result = self.cli("score", frozen, packet, scores(first, second))
                self.assertEqual(result["terminal_action"], action)
                self.assertEqual(result["selected_candidate_id"], selected)
                self.assertEqual(result["selection_tie_ids"], ties)

    def test_exact_score_coverage_order_and_integer_range(self):
        frozen, packet = self.prediction()
        a, b = scores((3, 3, 2), (2, 2, 1))
        for rows in ([a], [a, a], [b, a], [a, b, b], [dict(a, P=True), b],
                     [dict(a, G=2.0), b], [dict(a, M=-1), b], [a, dict(b, P=4)]):
            with self.subTest(rows=rows):
                self.cli("score", frozen, packet, rows, reject=True)


if __name__ == "__main__":
    unittest.main()
