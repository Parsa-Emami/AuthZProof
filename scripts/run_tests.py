import argparse
import json
import unittest
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run tests and enforce explicit skip policy")
    parser.add_argument("--start-directory", type=Path, default=Path(__file__).resolve().parents[1] / "tests")
    parser.add_argument("--require-no-skips", action="store_true")
    args = parser.parse_args(argv)
    suite = unittest.defaultTestLoader.discover(str(args.start_directory))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = bool(result.testsRun and result.wasSuccessful() and
                  (not args.require_no_skips or not result.skipped))
    print(json.dumps({"tests_run": result.testsRun, "failures": len(result.failures),
                      "errors": len(result.errors), "skipped": len(result.skipped),
                      "expected_failures": len(result.expectedFailures),
                      "unexpected_successes": len(result.unexpectedSuccesses),
                      "require_no_skips": args.require_no_skips, "passed": passed}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
