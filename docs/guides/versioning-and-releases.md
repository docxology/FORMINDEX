# Versioning and releases

FORMINDEX uses Semantic Versioning. The declared version is `0.3.0`, aligned with the newest existing `0.3` tag line; this metadata adoption does not create a new tag or DOI.

Version `0.3.0` must agree across:

1. `pyproject.toml` → `[project].version = "0.3.0"` (metadata-only PEP 621 manifest; no build backend, as FORMINDEX is a script collection)
2. `CITATION.cff` → `version: "0.3.0"`
3. `CHANGELOG.md` → newest released heading `## [0.3.0] - 2026-12-26`, with `## [Unreleased]` kept

A `src/<package>/__init__.py` version does not exist because there is no installable package; the standard checker reports this as an expected recommended warning documented in `compliance_profile.yaml`.

Check consistency with:

```bash
python Scripts/check_versioning.py
```

Before release: keep scripts, docs, manuscript, tests, and `CHANGELOG.md` in sync; add release notes under `docs/releases/`; record validation evidence; and tag only with maintainer authorization. The Zenodo archive `10.5281/zenodo.13927024`, dated October 2024 reports, retained exports, and historical outputs keep their original provenance. Never move or delete tags or minted DOIs, and never hand-edit retained generated outputs.
