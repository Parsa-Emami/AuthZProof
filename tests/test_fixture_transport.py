import unittest
from unittest.mock import patch

from authzproof.fixture_transport import FixtureError, simulate


def row(case_id, status=200, fault=None, delay_ms=0):
    return dict(case_id=case_id, status=status, fault=fault, delay_ms=delay_ms)


def fixture(*rows):
    return {"version": "1", "outcomes": list(rows)}


class FixtureTests(unittest.TestCase):
    def test_matching_and_mismatch(self):
        result = simulate({"a": 200, "b": 403}, fixture(row("a"), row("b")))
        self.assertEqual(result["summary"], {"total": 2, "passed": 1, "failed": 1})
        self.assertEqual(result["results"][1]["reason"], "status_mismatch")

    def test_missing(self):
        self.assertEqual(simulate({"a": 200}, fixture())["results"][0]["reason"], "missing_fixture")

    def test_timeout(self):
        result = simulate({"a": 200}, fixture(row("a", delay_ms=11)), timeout_ms=10)
        self.assertEqual(result["results"][0]["reason"], "timeout")
        self.assertEqual(result["virtual_elapsed_ms"], 10)

    def test_budget(self):
        result = simulate({"a": 200, "b": 200, "c": 200},
                          fixture(row("a", delay_ms=4), row("b", delay_ms=4), row("c")), budget_ms=5)
        self.assertEqual([r["reason"] for r in result["results"]], ["matched", "budget_exhausted", "budget_exhausted"])
        self.assertEqual(result["virtual_elapsed_ms"], 5)

    def test_cancel(self):
        result = simulate({"a": 200, "b": 200}, fixture(row("a", None, "cancelled"), row("b")))
        self.assertEqual([r["reason"] for r in result["results"]], ["cancelled", "cancelled"])

    def test_connection_failure(self):
        result = simulate({"a": 200}, fixture(row("a", None, "connection_error")))
        self.assertIsNone(result["results"][0]["observed_status"])

    def test_deterministic(self):
        self.assertEqual(simulate({"a": 200, "b": 403}, fixture(row("a"), row("b", 403))),
                         simulate({"b": 403, "a": 200}, fixture(row("b", 403), row("a"))))

    def test_no_network(self):
        with patch("socket.socket", side_effect=AssertionError), patch("socket.getaddrinfo", side_effect=AssertionError):
            result = simulate({"a": 200}, fixture(row("a")))
        self.assertFalse(result["network_requests"])
        self.assertFalse(result["execution_authorized"])

    def test_invalid_outcomes(self):
        for value in (fixture(row("b")), fixture(row("a"), row("a")), fixture(row("a", True)),
                      fixture(row("a", 200, "timeout")), fixture(row("a", None, [])),
                      fixture(row("a", delay_ms=-1)), fixture({**row("a"), "body": "secret"})):
            with self.subTest(value=value), self.assertRaises(FixtureError):
                simulate({"a": 200}, value)

    def test_invalid_limits(self):
        for kwargs in ({"timeout_ms": True}, {"budget_ms": 0}, {"timeout_ms": 60001}):
            with self.subTest(kwargs=kwargs), self.assertRaises(FixtureError):
                simulate({"a": 200}, fixture(row("a")), **kwargs)
        with self.assertRaises(FixtureError):
            simulate({f"a{i}": 200 for i in range(101)}, fixture())

    def test_reject_unknown_fields(self):
        with self.assertRaises(FixtureError):
            simulate({"a": 200}, {**fixture(row("a")), "url": "invalid"})
