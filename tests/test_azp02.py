import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from authzproof.contracts import ContractVersionError, migrate_v1, schema_document
from authzproof.core import policy_cases, validate_observations
from authzproof.input import InputError, read_json
from authzproof.openapi import SpecError, inspect_spec, load_spec, operations_from_spec

ROOT = Path(__file__).resolve().parents[1]


class OpenAPITests(unittest.TestCase):
    def setUp(self):
        self.spec = read_json(ROOT / "examples/openapi.json")

    def test_stable_registry(self):
        a = inspect_spec(self.spec)
        self.spec["paths"] = dict(reversed(list(self.spec["paths"].items())))
        self.assertEqual(a, inspect_spec(self.spec))

    def test_provenance_omits_urls(self):
        spec = {"openapi": "3.1.0", "servers": [{"url": "https://example.invalid"}],
                "paths": {"/a": {"get": {"operationId": "root"}},
                          "/b": {"servers": [{"url": "/b"}], "get": {"operationId": "path"},
                                 "post": {"operationId": "op", "servers": [{"url": "/c"}]}}}}
        report = inspect_spec(spec)
        self.assertEqual(report["server_provenance"]["root"]["declared_server_source"], "document")
        self.assertEqual(report["server_provenance"]["path"]["declared_server_source"], "path")
        self.assertEqual(report["server_provenance"]["op"]["declared_server_source"], "operation")
        self.assertNotIn("example.invalid", json.dumps(report))
        self.assertFalse(report["network_requests"])

    def test_local_path_reference(self):
        spec = {"openapi": "3.1.0", "paths": {"/a": {"$ref": "#/x-paths/a~1b"}},
                "x-paths": {"a/b": {"get": {"operationId": "read"}}}}
        self.assertEqual(operations_from_spec(spec), {"read": {"method": "GET", "path": "/a"}})

    def test_refs_fail_closed(self):
        for ref in ("https://example.invalid/x", "file:///tmp/x", "other.json#/a", "#/missing", "#/bad~3", "#/%ZZ"):
            spec = {"openapi": "3.1.0", "paths": {"/a": {"$ref": ref}}}
            with self.subTest(ref=ref), self.assertRaises(SpecError):
                inspect_spec(spec)

    def test_cycle_and_siblings_rejected(self):
        for item in ({"$ref": "#/paths/~1a"}, {"$ref": "#/paths/~1a", "get": {}}):
            spec = {"openapi": "3.1.0", "paths": {"/a": item}}
            with self.assertRaises(SpecError):
                inspect_spec(spec)

    def test_recursive_schema_not_expanded(self):
        self.spec["components"] = {"schemas": {"Node": {"properties": {"child": {"$ref": "#/components/schemas/Node"}}}}}
        self.assertEqual(len(operations_from_spec(self.spec)), 4)

    def test_invalid_servers(self):
        self.spec["servers"] = [{"url": 5}]
        with self.assertRaises(SpecError):
            inspect_spec(self.spec)

    def test_hop_limit(self):
        spec = {"openapi": "3.1.0", "paths": {"/a": {"$ref": "#/x-chain/0"}},
                "x-chain": [{"$ref": f"#/x-chain/{i+1}"} for i in range(33)] + [{"get": {"operationId": "read"}}]}
        with self.assertRaises(SpecError):
            inspect_spec(spec)


@unittest.skipUnless(importlib.util.find_spec("yaml"), "optional YAML extra not installed")
class YAMLTests(unittest.TestCase):
    def load(self, value):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "test.yaml"
            p.write_text(value, encoding="utf-8")
            return load_spec(p)

    def test_yaml_registry(self):
        spec = self.load("openapi: 3.0.3\npaths:\n  /a:\n    get:\n      operationId: read\n")
        self.assertEqual(operations_from_spec(spec)["read"]["path"], "/a")

    def test_yaml_json_equivalence(self):
        self.assertEqual(operations_from_spec(load_spec(ROOT / "examples/openapi.yaml")),
                         operations_from_spec(load_spec(ROOT / "examples/openapi.json")))

    def test_yaml_bad_inputs(self):
        for data in ("a: 1\na: 2", "a: &x [1]\nb: *x", "a: !!python/object:builtins.object {}", "a: .inf", "a: [", "a: 1\n---\nb: 2", "a: " + "[" * 70 + "0" + "]" * 70):
            with self.subTest(data=data[:30]), self.assertRaises(InputError):
                self.load(data)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.policy = read_json(ROOT / "examples/policy.json")
        self.obs = read_json(ROOT / "examples/observations-pass.json")
        self.ops = operations_from_spec(read_json(ROOT / "examples/openapi.json"))

    def test_version_and_migration(self):
        cases = policy_cases(self.policy, self.ops)
        normalized = migrate_v1(self.policy, "policy")
        self.assertEqual(policy_cases(normalized, self.ops), cases)
        self.assertEqual(migrate_v1(normalized, "policy"), normalized)
        self.assertEqual(validate_observations(migrate_v1(self.obs, "observations"), cases),
                         validate_observations(self.obs, cases))
        with self.assertRaises(ContractVersionError):
            migrate_v1(self.policy, "policy", "2")
        self.policy["version"] = "2"
        with self.assertRaises(ContractVersionError):
            policy_cases(self.policy, self.ops)

    def test_schema_resources(self):
        for kind in ("policy", "observations"):
            self.assertEqual(schema_document(kind)["$schema"], "https://json-schema.org/draft/2020-12/schema")

    @unittest.skipUnless(importlib.util.find_spec("jsonschema"), "optional test extra not installed")
    def test_schema_examples(self):
        from jsonschema import Draft202012Validator
        for kind, fixture in (("policy", self.policy), ("observations", self.obs)):
            schema = schema_document(kind)
            Draft202012Validator.check_schema(schema)
            validator = Draft202012Validator(schema)
            validator.validate(fixture)
            invalid = copy.deepcopy(fixture)
            invalid["unexpected"] = True
            self.assertFalse(validator.is_valid(invalid))
        bad = copy.deepcopy(self.policy)
        bad["cases"][0]["expected_status"] = 403
        self.assertFalse(Draft202012Validator(schema_document("policy")).is_valid(bad))

    def test_cli_contract_commands(self):
        base = [sys.executable, "-m", "authzproof"]
        args = ["--spec", str(ROOT / "examples/openapi.json"), "--policy", str(ROOT / "examples/policy.json")]
        for command, expected in ((["schema", "policy"], 0), (["inspect", *args[:2]], 0),
                                  (["migrate", *args], 0), (["migrate", *args, "--target-version", "2"], 2)):
            result = subprocess.run(base + command, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, expected, result.stderr)
            if expected == 0:
                json.loads(result.stdout)
            else:
                self.assertIn("ContractVersionError", result.stderr)


if __name__ == "__main__":
    unittest.main()
