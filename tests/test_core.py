"""Tests for IRIS diagnostic result and execution helpers."""

import unittest

from iris.core.result import DiagnosticResult, Status
from iris.core.runner import run_module, run_modules


class DiagnosticCoreTests(unittest.TestCase):
    def test_result_is_json_compatible(self) -> None:
        result = DiagnosticResult(
            module="example",
            status=Status.OK,
            summary="Everything looks good.",
            details={"count": 2},
        )

        data = result.to_dict()
        self.assertEqual(data["module"], "example")
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["details"], {"count": 2})
        self.assertIsInstance(data["timestamp"], str)

    def test_module_exception_becomes_error_result(self) -> None:
        def broken_module() -> DiagnosticResult:
            raise RuntimeError("test failure")

        result = run_module(broken_module)

        self.assertEqual(result.status, Status.ERROR)
        self.assertIn("RuntimeError", result.error or "")

    def test_one_failed_module_does_not_stop_others(self) -> None:
        def working_module() -> DiagnosticResult:
            return DiagnosticResult("working", Status.OK, "Done.")

        def broken_module() -> DiagnosticResult:
            raise RuntimeError("test failure")

        results = run_modules([working_module, broken_module, working_module])

        self.assertEqual(len(results), 3)
        self.assertEqual(results[0].status, Status.OK)
        self.assertEqual(results[1].status, Status.ERROR)
        self.assertEqual(results[2].status, Status.OK)


if __name__ == "__main__":
    unittest.main()
