"""Build, verify and smoke-test a local candidate; never sign or publish."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import venv
import zipfile
from email.parser import BytesParser
from pathlib import Path

from acceptance import AcceptanceError, acceptance_environment, git
from distribution_check import DistributionError, expected_source, verify_sdist, verify_wheel
from release_build import BuildError, build
from wheel_sbom import WheelError

ROOT = Path(__file__).resolve().parents[1]
DIGEST = re.compile(r"[0-9a-f]{64}")


class CandidateError(ValueError):
    pass


def digest(path):
    if not path.is_file() or path.is_symlink():
        raise CandidateError("artifact_not_regular")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metadata_check(wheel, project):
    version = project["version"]
    if wheel.name != f"authzproof-{version}-py3-none-any.whl":
        raise CandidateError("unexpected_wheel_filename")
    with zipfile.ZipFile(wheel) as archive:
        prefix = f"authzproof-{version}.dist-info/"
        meta = BytesParser().parsebytes(archive.read(prefix + "METADATA"))
        info = BytesParser().parsebytes(archive.read(prefix + "WHEEL"))
        for key, value in (("Name", project["name"]), ("Version", version),
                           ("Requires-Python", project["requires-python"]),
                           ("License-Expression", project["license"])):
            if meta.get_all(key) != [value]:
                raise CandidateError("package_metadata_mismatch:" + key)
        if info.get_all("Root-Is-Purelib") != ["true"] or info.get_all("Tag") != ["py3-none-any"]:
            raise CandidateError("unexpected_wheel_tags")
        if set(meta.get_all("Provides-Extra", [])) != set(project["optional-dependencies"]):
            raise CandidateError("optional_extra_mismatch")


def smoke(wheel, version):
    env = acceptance_environment(os.environ)
    env.update(PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    with tempfile.TemporaryDirectory(prefix="authzproof-install-") as directory:
        root = Path(directory)
        target = root / "venv"
        venv.EnvBuilder(with_pip=True).create(target)
        scripts = target / ("Scripts" if os.name == "nt" else "bin")
        python = scripts / ("python.exe" if os.name == "nt" else "python")
        cli = scripts / ("authzproof.exe" if os.name == "nt" else "authzproof")

        def run(args, expected=0):
            result = subprocess.run([str(x) for x in args], cwd=root, env=env,
                                    capture_output=True, encoding="utf-8", timeout=90, check=False)
            if result.returncode != expected:
                raise CandidateError("installed_smoke_failed:" + str(expected))
            return result.stdout

        run([python, "-m", "pip", "--isolated", "install", "--no-index", "--no-deps", wheel.resolve()])
        run([python, "-m", "pip", "--isolated", "check"])
        actual = run([python, "-c", "import importlib.metadata as m; import authzproof; print(m.version('authzproof')); print(authzproof.__version__)"])
        if actual.splitlines() != [version, version]:
            raise CandidateError("installed_version_mismatch")
        doctor = json.loads(run([cli, "doctor"]))
        if doctor.get("version") != version or doctor.get("network_requests") is not False:
            raise CandidateError("installed_doctor_mismatch")
        for schema in ("policy", "observations", "matrix", "scope", "semantic", "authn", "mutation", "orchestration", "report"):
            if not isinstance(json.loads(run([cli, "schema", schema])), dict):
                raise CandidateError("installed_schema_mismatch")
        run([cli, "orchestration", "--lab", "fixed"])
        run([cli, "orchestration", "--lab", "vulnerable"], 1)
        run([python, "-m", "pip", "--isolated", "uninstall", "-y", "authzproof"])
        run([python, "-c", "import importlib.util; assert importlib.util.find_spec('authzproof') is None"])
        if cli.exists():
            raise CandidateError("console_entrypoint_not_removed")
    return {"fresh_venv": True, "no_index": True, "install": True, "pip_check": True,
            "metadata_version": True, "schemas": 9, "positive_negative_cli": True, "uninstall": True}


def manifest(commit, tree, files):
    if not all(re.fullmatch(r"[0-9a-f]{40}", x) for x in (commit, tree)):
        raise CandidateError("invalid_git_identity")
    if len(files) != 3 or "core-sbom.json" not in files or not all(
            isinstance(value, str) and DIGEST.fullmatch(value) for value in files.values()):
        raise CandidateError("invalid_manifest")
    if sum(k.endswith(".whl") for k in files) != 1 or sum(k.endswith(".tar.gz") for k in files) != 1:
        raise CandidateError("invalid_artifact_set")
    if any(Path(k).name != k or "/" in k or "\\" in k for k in files):
        raise CandidateError("invalid_artifact_name")
    return {"version": 1, "commit": commit, "tree": tree, "files": dict(sorted(files.items()))}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def candidate(repo, commit, output):
    output = output.resolve()
    if output.exists() or not output.parent.is_dir():
        raise CandidateError("output_must_be_new_directory")
    tree, expected = expected_source(repo, commit)
    raw = subprocess.check_output(["git", "-C", str(repo), "show", commit + ":pyproject.toml"],
                                  timeout=30)
    project = tomllib.loads(raw.decode("utf-8"))["project"]
    with tempfile.TemporaryDirectory(prefix="authzproof-candidate-", dir=output.parent) as tmp:
        stage = Path(tmp)
        result = build(repo, commit, stage / "build")
        if result["tree"] != tree or result["commit"] != commit:
            raise CandidateError("build_identity_mismatch")
        bundle = stage / "bundle"
        bundle.mkdir()
        import shutil
        wheel = bundle / result["artifacts"]["build_wheel"]["filename"]
        sdist = bundle / result["artifacts"]["build_sdist"]["filename"]
        for path in (wheel, sdist):
            shutil.copyfile(stage / "build" / path.name, path)
        if sdist.name != f"authzproof-{project['version']}.tar.gz":
            raise CandidateError("unexpected_sdist_filename")
        checked_wheel = verify_wheel(wheel, expected)
        verify_sdist(sdist, expected)
        metadata_check(wheel, project)
        install = smoke(wheel, project["version"])
        write_json(bundle / "core-sbom.json", checked_wheel["core_sbom"])
        files = {p.name: digest(p) for p in bundle.iterdir()}
        doc = manifest(commit, tree, files)
        write_json(stage / "bundle-manifest.json", doc)
        (stage / "SHA256SUMS").write_text("".join(f"{v}  {k}\n" for k, v in doc["files"].items()), encoding="utf-8")
        evidence = {"version": 1, "commit": commit, "tree": tree,
                    "package_version": project["version"], "build": result,
                    "install": install, "manifest_sha256": digest(stage / "bundle-manifest.json"),
                    "files": files, "builder": {"python": sys.version.split()[0],
                    "pip": importlib.metadata.version("pip"),
                    "setuptools": importlib.metadata.version("setuptools")},
                    "signed": False, "provenance": "unsigned-local-build-evidence",
                    "official_sbom_validation": False, "release_authorized": False}
        write_json(stage / "candidate-evidence.json", evidence)
        # Retain no unverified partial output.
        final = stage / "final"
        final.mkdir()
        for name in ("bundle", "bundle-manifest.json", "SHA256SUMS", "candidate-evidence.json"):
            (stage / name).rename(final / name)
        final.rename(output)
    return evidence


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        evidence = candidate(args.repo.resolve(), args.commit, args.output)
    except (CandidateError, AcceptanceError, DistributionError, BuildError, WheelError,
            OSError, ValueError, KeyError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(json.dumps({"passed": False, "error": type(exc).__name__, "release_authorized": False}))
        return 2
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
