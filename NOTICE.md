# Third-party and provenance notes

The authored core CLI currently uses Python's standard library at runtime. Packaging via setuptools is an optional development/build operation and GitHub Actions uses separate third-party CI actions, each under its own license. The example OpenAPI, authorization policy and observations are synthetic and authored for AuthZProof. No production credentials or logs are included. A full transitive dependency, container and asset attribution inventory is required before v1.0.0 release. The MIT license for repository code does not relicense third-party dependencies or trademarks.

Optional PyYAML and jsonschema test/YAML extras are declared separately. See docs/DEPENDENCY_INVENTORY.md for exact requirements and pending resolved license reviews. Core wheel SBOM does not represent optional/build/CI transitive dependencies.

The optional release/test inventory tool uses packaging (dual Apache/BSD license notice in the observed installed version). This is not a core runtime dependency. See docs/DEPENDENCY_INVENTORY.md and docs/release/LOCAL_DEPENDENCY_EVIDENCE.json for observed installed license evidence and outstanding vendor/native/CI audits.

FINAL-03 records actual hosted test dependency versions separately from declared dependencies; advisory comparison and license-file hashes do not establish redistribution rights. No third-party license approval or final SBOM is claimed. See docs/FINAL_03_SECURITY_AUDIT.md.
