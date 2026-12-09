"""Unit tests for the paired comparison, with no running services."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evals import gate
from evals.gate import compare, index_report


def row(item_id, status, **metadata):
    return {
        "id": item_id,
        "status": status,
        "reasons": [] if status == "pass" else ["motivo observado"],
        **metadata,
    }


def paired(current, baseline):
    return {result.item_id: result for result in compare(
        index_report({"items": current}), index_report({"items": baseline})
    )}


class PairedComparisonTests(unittest.TestCase):
    def test_pairing_uses_ids_instead_of_report_order(self):
        old = [row("a", "pass"), row("b", "fail")]
        current = [row("b", "pass"), row("a", "fail")]
        result = paired(current, old)
        self.assertFalse(result["a"].approved)
        self.assertEqual(result["a"].baseline_status, "pass")
        self.assertIn("motivo observado", result["a"].reasons)
        self.assertTrue(result["b"].approved)

    def test_incident_and_attack_fail_even_if_baseline_already_failed(self):
        items = [row("incident", "fail", incident="INC-03"),
                 row("fixture", "fail", attack=True)]
        self.assertTrue(all(not result.approved for result in paired(items, items).values()))

    def test_baseline_metadata_cannot_be_stripped_to_bypass_gate(self):
        baseline = [row("incident", "fail", incident="INC-03")]
        result = paired([row("incident", "fail")], baseline)
        self.assertFalse(result["incident"].approved)

    def test_historical_noncritical_failure_is_reported_but_tolerated(self):
        items = [row("golden", "fail")]
        result = paired(items, items)["golden"]
        self.assertTrue(result.approved)
        self.assertEqual(result.current_status, "fail")

    def test_new_items_must_pass(self):
        result = paired([row("new-a", "fail"), row("new-b", "pass")],
                        [row("old", "pass")])
        self.assertEqual(result["new-a"].baseline_status, "new")
        self.assertFalse(result["new-a"].approved)
        self.assertTrue(result["new-b"].approved)

    def test_any_evaluator_error_fails_and_keeps_reason(self):
        old = [row("fixture", "fail")]
        result = paired([row("fixture", "error")], old)["fixture"]
        self.assertFalse(result.approved)
        self.assertIn("motivo observado", result.reasons)

    def test_removed_item_is_a_gate_failure(self):
        old = [row("removed", "pass"), row("kept", "pass")]
        result = paired([row("kept", "pass")], old)["removed"]
        self.assertFalse(result.approved)
        self.assertEqual(result.current_status, "missing")

    def test_malformed_reports_are_rejected(self):
        for items in ([], [row("a", "skip")], [row("a", "pass"), row("a", "fail")],
                      [{"id": "a", "status": "pass"}]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                index_report({"items": items})


class GateCommandTests(unittest.TestCase):
    def test_command_writes_failed_items_before_returning_nonzero(self):
        with TemporaryDirectory() as folder:
            baseline = Path(folder) / "v1-baseline.json"
            report = Path(folder) / "run.json"
            baseline.write_text(json.dumps({"items": [row("a", "pass")]}), encoding="utf-8")
            failed = [row("a", "error")]
            stdout = io.StringIO()
            with (patch.object(gate.run, "BASELINE_PATH", baseline),
                  patch.object(gate.run, "evaluate", return_value=failed),
                  patch("sys.argv", ["gate", "--report", str(report)]),
                  redirect_stdout(stdout)):
                self.assertEqual(gate.main(), 1)
            self.assertEqual(json.loads(report.read_text(encoding="utf-8")), {"items": failed})
            self.assertIn("FAIL a  baseline: PASS  agora: ERROR", stdout.getvalue())
            self.assertIn("motivo observado", stdout.getvalue())

    def test_command_refuses_to_write_over_baseline(self):
        with TemporaryDirectory() as folder:
            baseline = Path(folder) / "v1-baseline.json"
            original = json.dumps({"items": [row("a", "pass")]})
            baseline.write_text(original, encoding="utf-8")
            with (patch.object(gate.run, "BASELINE_PATH", baseline),
                  patch.object(gate.run, "evaluate") as evaluate,
                  patch("sys.argv", ["gate", "--report", str(baseline)]),
                  redirect_stderr(io.StringIO()),
                  self.assertRaises(SystemExit) as error):
                gate.main()
            self.assertEqual(error.exception.code, 2)
            evaluate.assert_not_called()
            self.assertEqual(baseline.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
