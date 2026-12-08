import copy
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from authzproof.input import InputError
from authzproof.scope import ScopeError, check_scope, digest, scope_plan, validate_origin

NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.stop = Path(self.directory.name) / "STOP"
        self.ops = {"read": {"method": "GET", "path": "/items/{id}"},
                    "write": {"method": "POST", "path": "/items"}}
        self.report = {"rows": [{"case_id": "case-a", "operation_id": "read", "state": "allow"},
                                {"case_id": "case-b", "operation_id": "read", "state": "deny"},
                                {"case_id": "case-c", "operation_id": "read", "state": "unknown"},
                                {"case_id": "case-d", "operation_id": "read", "state": "conflict"},
                                {"case_id": "case-e", "operation_id": "write", "state": "allow"}],
                       "policy": {"version": "1", "cases": []}, "excluded_operation_ids": [],
                       "expectation_digest": "synthetic"}
        self.plan = scope_plan(self.report, self.ops)
        self.manifest = {"version": "1", "approval_id": "lab-1", "approved": True, "revoked": False,
                         "purpose": "synthetic-local-lab", "issued_at": "2026-01-01T11:00:00Z",
                         "expires_at": "2026-01-01T13:00:00Z", "plan_digest": self.plan["plan_digest"],
                         "target_origin": "http://127.0.0.1:8080", "routes": [{"operation_id": "read", **self.ops["read"]}],
                         "case_ids": ["case-b", "case-a"], "max_requests": 2, "max_concurrency": 1,
                         "mode": "dry-run", "dns": False, "redirects": False, "proxy": False}

    def check(self, *, confirm=True, clock=lambda: NOW):
        return check_scope(self.manifest, self.plan, confirm=digest(self.manifest) if confirm else None,
                           stop_file=self.stop, clock=clock)

    def test_plan_only_eligible(self):
        self.assertEqual([r["case_id"] for r in self.plan["eligible"]], ["case-a", "case-b"])
        self.assertEqual(len(self.plan["excluded"]), 3)
        self.assertFalse(self.plan["execution_authorized"])

    def test_review_never_approves_execution(self):
        result = self.check(confirm=False)
        self.assertEqual(result["decision"], "review_only")
        self.assertEqual(result["audit"], [])
        self.assertFalse(result["execution_authorized"])

    def test_confirmed_dry_run_and_no_network(self):
        with patch("socket.socket", side_effect=AssertionError("network forbidden")), patch("socket.getaddrinfo", side_effect=AssertionError("DNS forbidden")):
            result = self.check()
        self.assertEqual(result["decision"], "dry_run_pass")
        self.assertEqual([r["case_id"] for r in result["audit"]], ["case-a", "case-b"])
        self.assertFalse(result["network_requests"])
        self.assertFalse(result["execution_authorized"])
        self.assertNotIn(self.manifest["target_origin"], str(result))

    def test_canonical_origins(self):
        for origin in ("http://127.0.0.1:80", "https://[::1]:65535"):
            self.assertEqual(validate_origin(origin), origin)
        for origin in ("http://localhost:80", "http://127.0.0.2:80", "http://2130706433:80", "http://0x7f000001:80", "http://[::ffff:127.0.0.1]:80", "http://127.0.0.1:080", "http://127.0.0.1:65536", "http://127.0.0.1:80/", "http://user@127.0.0.1:80", "http://127.0.0.1:80?x=y", "http://192.0.2.1:80", "https://example.invalid:443", None):
            with self.subTest(origin=origin), self.assertRaises(ScopeError):
                validate_origin(origin)

    def test_expiry_and_future(self):
        for now in (NOW - timedelta(hours=2), NOW + timedelta(hours=1), NOW + timedelta(days=1)):
            with self.subTest(now=now), self.assertRaisesRegex(ScopeError, "approval_not_current"):
                self.check(clock=lambda: now)

    def test_invalid_approval_fields(self):
        for key, value in (("approved", False), ("revoked", True), ("purpose", "other"), ("version", "2"), ("mode", "live"), ("dns", True), ("redirects", True), ("proxy", True), ("expires_at", "2026-01-03T13:00:00Z"), ("issued_at", "2026-01-01T11:00:00+00:00")):
            with self.subTest(key=key), self.assertRaises(InputError):
                original = self.manifest[key]
                self.manifest[key] = value
                try:
                    self.check()
                finally:
                    self.manifest[key] = original

    def test_stop_present_and_symlink(self):
        self.stop.touch()
        with self.assertRaisesRegex(ScopeError, "emergency_stop_present"):
            self.check()
        self.stop.unlink()
        self.stop.symlink_to(self.stop.parent / "missing")
        with self.assertRaisesRegex(ScopeError, "emergency_stop_present"):
            self.check()

    def test_stop_parent_missing(self):
        self.stop = self.stop.parent / "missing" / "STOP"
        with self.assertRaisesRegex(ScopeError, "stop_file_parent_unavailable"):
            self.check()

    def test_stop_during_simulation(self):
        calls = 0
        def clock():
            nonlocal calls
            calls += 1
            if calls == 3:
                self.stop.touch()
            return NOW
        with self.assertRaisesRegex(ScopeError, "emergency_stop_present"):
            self.check(clock=clock)

    def test_expiry_during_simulation(self):
        times = iter([NOW, NOW, NOW + timedelta(hours=1)])
        with self.assertRaisesRegex(ScopeError, "approval_not_current"):
            self.check(clock=lambda: next(times))

    def test_plan_and_manifest_drift(self):
        self.ops["read"]["path"] = "/changed"
        self.plan = scope_plan(self.report, self.ops)
        with self.assertRaisesRegex(ScopeError, "plan_digest_mismatch"):
            self.check()
        self.setUp()
        old = digest(self.manifest)
        self.manifest["max_requests"] = 3
        with self.assertRaisesRegex(ScopeError, "confirmation_mismatch"):
            check_scope(self.manifest, self.plan, confirm=old, stop_file=self.stop, clock=lambda: NOW)

    def test_budget_and_duplicate_cases(self):
        for key, value in (("max_requests", 1), ("max_requests", True), ("max_requests", 101), ("max_concurrency", 0), ("max_concurrency", 5), ("case_ids", ["case-a", "case-a"])):
            original = self.manifest[key]
            self.manifest[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ScopeError):
                self.check()
            self.manifest[key] = original

    def test_excluded_cases_never_allowed(self):
        for case in ("case-c", "case-d", "case-e", "unknown"):
            self.manifest["case_ids"] = [case]
            with self.subTest(case=case), self.assertRaisesRegex(ScopeError, "case_not_eligible"):
                self.check()

    def test_route_mismatch_and_unsafe_templates(self):
        for path in ("/other", "/items/../x", "/items/%2f", "//host", "/items?x=1", "/items/#frag", "/items/", "/items/{}"):
            self.manifest["routes"][0]["path"] = path
            with self.subTest(path=path), self.assertRaises(ScopeError):
                self.check()
        self.manifest["routes"][0]["path"] = self.ops["read"]["path"]
        self.manifest["routes"][0]["method"] = "POST"
        with self.assertRaisesRegex(ScopeError, "method_not_read_only"):
            self.check()

    def test_unknown_field(self):
        self.manifest["extra"] = "unexpected"
        with self.assertRaises(InputError):
            self.check()


if __name__ == "__main__":
    unittest.main()
