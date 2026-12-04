import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from authzproof.input import InputError, MAX_BYTES, exact_fields, read_json
from authzproof.core import operations_from_spec, policy_cases, validate_observations

ROOT = Path(__file__).resolve().parents[1]


class StrictInputTests(unittest.TestCase):
    def read_bytes(self, raw):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.write_bytes(raw)
            return read_json(path)

    def test_valid_json(self):
        self.assertEqual(self.read_bytes(b'{"a":1,"b":{"c":2}}'), {"a": 1, "b": {"c": 2}})

    def test_duplicate_members(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":{"b":1,"b":2}}'):
            with self.subTest(raw=raw), self.assertRaises(InputError):
                self.read_bytes(raw)

    def test_nonfinite(self):
        for token in (b'NaN', b'Infinity', b'-Infinity', b'1e999'):
            with self.subTest(token=token), self.assertRaises(InputError):
                self.read_bytes(b'{"a":' + token + b'}')

    def test_malformed_unicode_and_deep_json(self):
        for raw in (b'{', b'{"a":"\xff"}', b'{"a":' + b'[' * 2000 + b'0' + b']' * 2000 + b'}'):
            with self.subTest(size=len(raw)), self.assertRaises(InputError):
                self.read_bytes(raw)

    def test_depth_limit(self):
        valid = b'{"a":' + b'[' * 62 + b'0' + b']' * 62 + b'}'
        self.assertIsInstance(self.read_bytes(valid), dict)
        invalid = b'{"a":' + b'[' * 63 + b'0' + b']' * 63 + b'}'
        with self.assertRaises(InputError):
            self.read_bytes(invalid)

    def test_size_limit(self):
        with self.assertRaises(InputError):
            self.read_bytes(b' ' * (MAX_BYTES + 1))

    def test_exact_fields(self):
        exact_fields({"version": "1"}, {"version"}, "test")
        for item in ({}, {"version": "1", "extra": 2}, []):
            with self.subTest(item=item), self.assertRaises(InputError):
                exact_fields(item, {"version"}, "test")


class ContractHardeningTests(unittest.TestCase):
    def setUp(self):
        self.policy = read_json(ROOT / "examples/policy.json")
        self.ops = operations_from_spec(read_json(ROOT / "examples/openapi.json"))
        self.cases = policy_cases(self.policy, self.ops)

    def test_unexpected_policy_fields(self):
        for target in ("root", "case", "actor"):
            policy = json.loads(json.dumps(self.policy))
            row = policy if target == "root" else policy["cases"][0] if target == "case" else policy["cases"][0]["actor"]
            row["unexpected"] = "synthetic"
            with self.subTest(target=target), self.assertRaises(InputError):
                policy_cases(policy, self.ops)

    def test_invalid_test_type_is_input_error(self):
        for value in ([], {}, None, 42):
            self.policy["cases"][0]["test_type"] = value
            with self.subTest(value=value), self.assertRaises(InputError):
                policy_cases(self.policy, self.ops)

    def test_observation_root_fields_rejected(self):
        obs = read_json(ROOT / "examples/observations-pass.json")
        obs["extra"] = "synthetic"
        with self.assertRaises(InputError):
            validate_observations(obs, self.cases)

    def test_cli_invalid_input_exit_two(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"version":"1","version":"1","cases":[]}', encoding="utf-8")
            run = subprocess.run([sys.executable, "-m", "authzproof", "plan", "--spec",
                                  str(ROOT / "examples/openapi.json"), "--policy", str(path)],
                                 capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 2)
            self.assertNotIn("Traceback", run.stderr)


if __name__ == "__main__":
    unittest.main()
