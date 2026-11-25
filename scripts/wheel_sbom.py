from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import re
import zipfile
from email.parser import BytesParser
from pathlib import Path, PurePosixPath

MAX_BYTES = 32 * 1024 * 1024
MAX_FILES = 500
REQUIRED = {"authzproof/cli.py", "authzproof/core.py", "authzproof/openapi.py", "authzproof/matrix.py",
            "authzproof/scope.py", "authzproof/fixture_transport.py", "authzproof/schemas/policy-v1.json",
            "authzproof/schemas/observations-v1.json", "authzproof/schemas/matrix-v1.json",
            "authzproof/schemas/scope-v1.json", "authzproof/semantic.py",
            "authzproof/schemas/semantic-v1.json", "authzproof/authn.py",
            "authzproof/schemas/authn-v1.json", "authzproof/mutation.py",
            "authzproof/schemas/mutation-v1.json", "authzproof/orchestration.py",
            "authzproof/schemas/orchestration-v1.json", "authzproof/reporting.py",
            "authzproof/schemas/report-v1.json", "authzproof/dashboard.py", "authzproof/performance.py"}
EXTRA = re.compile(r'[^;\r\n]+;\s*extra\s*==\s*["\'](?:yaml|test)["\']\s*')


class WheelError(ValueError):
    pass


def wheel_sbom(path: Path) -> dict:
    if path.stat().st_size > MAX_BYTES:
        raise WheelError("wheel_size_limit")
    with zipfile.ZipFile(path) as archive:
        items = archive.infolist()
        names = {item.filename for item in items}
        if (len(items) > MAX_FILES or len(items) != len(names) or
                sum(item.file_size for item in items) > MAX_BYTES):
            raise WheelError("wheel_member_limit")
        for name in names:
            p = PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name:
                raise WheelError("unsafe_member")
        if not REQUIRED <= names:
            raise WheelError("missing_core_or_schema")
        metadata_names = [n for n in names if n.endswith(".dist-info/METADATA")]
        if len(metadata_names) != 1:
            raise WheelError("metadata_count")
        prefix = metadata_names[0].rsplit("/", 1)[0]
        record = prefix + "/RECORD"
        if not {record, prefix + "/WHEEL", prefix + "/licenses/LICENSE", prefix + "/licenses/NOTICE.md"} <= names:
            raise WheelError("missing_distribution_metadata")
        rows = list(csv.reader(io.StringIO(archive.read(record).decode("utf-8"))))
        seen = set()
        for row in rows:
            if len(row) != 3 or row[0] in seen or row[0] not in names:
                raise WheelError("invalid_record")
            name, digest, size = row
            seen.add(name)
            if name == record:
                if digest or size:
                    raise WheelError("invalid_record_self_entry")
                continue
            content = archive.read(name)
            expected = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode("ascii").rstrip("=")
            if digest != "sha256=" + expected or size != str(len(content)):
                raise WheelError("record_mismatch")
        if seen != names:
            raise WheelError("record_coverage_mismatch")
        metadata = BytesParser().parsebytes(archive.read(metadata_names[0]))
        if metadata.get_all("Name") != ["authzproof"] or metadata.get_all("License-Expression") != ["MIT"]:
            raise WheelError("unexpected_package_metadata")
        version = metadata.get("Version", "")
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:a[0-9]+|b[0-9]+|rc[0-9]+)?", version):
            raise WheelError("unexpected_version")
        requirements = sorted(metadata.get_all("Requires-Dist", []))
        if any(not EXTRA.fullmatch(req) for req in requirements):
            raise WheelError("unexpected_core_dependency")
    ref = f"pkg:pypi/authzproof@{version}"
    component = {"type": "application", "bom-ref": ref, "name": "authzproof", "version": version,
                 "purl": ref, "licenses": [{"license": {"id": "MIT"}}],
                 "hashes": [{"alg": "SHA-256", "content": hashlib.sha256(path.read_bytes()).hexdigest()}],
                 "properties": [{"name": "authzproof:scope", "value": "core-wheel-only"}] +
                 [{"name": "authzproof:optional-requirement", "value": req} for req in requirements]}
    return {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
            "metadata": {"component": component}, "components": [],
            "dependencies": [{"ref": ref, "dependsOn": []}]}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verify AuthZProof core wheel and emit scoped SBOM")
    parser.add_argument("wheel", type=Path)
    args = parser.parse_args(argv)
    try:
        result = wheel_sbom(args.wheel)
    except (WheelError, OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(json.dumps({"error": str(exc) if isinstance(exc, WheelError) else type(exc).__name__}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
