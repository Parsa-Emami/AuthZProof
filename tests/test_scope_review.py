import copy
import unittest
from datetime import timedelta

from authzproof.scope import ScopeError, check_scope, digest
import test_scope

NOW = test_scope.NOW


class ScopeReviewTests(unittest.TestCase):
    def setUp(self):
        base = test_scope.ScopeTests()
        base.setUp()
        self.addCleanup(base.doCleanups)
        self.manifest, self.plan, self.stop = base.manifest, base.plan, base.stop

    def check(self, loader, clock=lambda: NOW, confirm=True):
        return check_scope(self.manifest, self.plan,
                           confirm=digest(self.manifest) if confirm else None,
                           stop_file=self.stop, clock=clock, manifest_loader=loader)

    def test_reload_unchanged(self):
        result = self.check(lambda: copy.deepcopy(self.manifest))
        self.assertEqual(result['decision'], 'dry_run_pass')
        self.assertFalse(result['execution_authorized'])

    def test_revocation_during_simulation(self):
        calls = 0
        def reload():
            nonlocal calls
            calls += 1
            return {**self.manifest, 'revoked': calls >= 2}
        with self.assertRaisesRegex(ScopeError, 'manifest_changed_during_review'):
            self.check(reload)

    def test_reload_error_is_denied(self):
        def reload():
            raise FileNotFoundError('private-location')
        with self.assertRaisesRegex(ScopeError, '^manifest_reload_failed$'):
            self.check(reload)

    def test_review_drift_is_denied(self):
        with self.assertRaisesRegex(ScopeError, 'manifest_changed_during_review'):
            self.check(lambda: {**self.manifest, 'max_requests': 3}, confirm=False)

    def test_clock_reversal(self):
        times = iter([NOW, NOW, NOW - timedelta(seconds=1)])
        with self.assertRaisesRegex(ScopeError, 'approval_clock_reversed'):
            self.check(lambda: self.manifest, clock=lambda: next(times))

    def test_initial_clock_reversal(self):
        times = iter([NOW, NOW - timedelta(seconds=1)])
        with self.assertRaisesRegex(ScopeError, 'approval_clock_reversed'):
            self.check(lambda: self.manifest, clock=lambda: next(times))

    def test_parent_replacement_is_denied(self):
        original = self.stop.parent
        replacement = original.with_name(original.name + '-old')
        self.addCleanup(lambda: replacement.rename(original) if replacement.exists() and not original.exists() else None)
        calls = 0
        def clock():
            nonlocal calls
            calls += 1
            if calls == 2:
                original.rename(replacement)
                original.mkdir()
                self.addCleanup(original.rmdir)
            return NOW
        with self.assertRaisesRegex(ScopeError, 'stop_file_parent_changed'):
            self.check(lambda: self.manifest, clock=clock)
