# Changelog

FORMINDEX follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
New development versions use [calendar versioning](docs/guides/versioning-and-releases.md).

## [Unreleased]

## [2026.12.30] (planned)

### Changed

- Align the development version across the project, citation, CodeMeta and manuscript. The Zenodo DOI still identifies version 0.1.
- Check the exact bytes of six retained summaries whose data fields resemble Markdown links. Keep checking all other tracked Markdown for broken links.

### Added

- Pinned runtime and LLM dependencies in `requirements.txt` and `LLM_Methods/requirements.txt`, plus pinned `requirements-dev.txt` for lint/coverage tooling, with a contract test enforcing exact pins and `pyproject.toml` parity.
- Ruff lint gate and `coverage.py` measurement with a 55% floor in CI, and per-entrypoint tests for `Read_in_FORMIS.py`, `Generate_Target_Bibliographies.py`, `Keyword_Analysis.py`, `Visualize_FORMIS.py`, `Verify_FORMIS_Sample.py`, and `Location_Analysis.py`.

### Fixed

- Aligned the minimum Python version with the pinned scientific dependencies at 3.12.
- Summary chunking advances even when the only space lies inside the overlap. It preserves whole Unicode characters and checks formatted user text against a local 7,000-token limit under `cl100k_base`.
- Truncated, filtered, refused, blank or non-text replies fail the output. A failed forced refresh preserves the previous translation.
- Summary and translation commands report failed outputs and exit nonzero on incomplete batches or missing inputs.
- `Keyword_Analysis.py` now handles empty datasets and missing location data without raising.

## [0.3.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `CONTRIBUTING.md`,
  `compliance_profile.yaml`, `codemeta.json`, `run.sh`, `docs/documentation-index.md`,
  `docs/repository-standard.md`, `docs/verification.md`, `docs/guides/`,
  `docs/api/index.md`, `docs/releases/v0.3.0.md`, and `docs/manuscript/figures/README.md`.
- Metadata-only `pyproject.toml` declaring `[project].version = "0.3.0"` and the
  dependencies mirrored from `requirements.txt`; FORMINDEX remains a direct-run
  script collection with no build backend or importable distribution.
- `Scripts/render_manuscript.py` and `Scripts/check_versioning.py`; manuscript
  configuration now declares `paper.version` and the ordered `files` list for the
  existing seven placeholder-free sections, rendered to `output/manuscript/` with
  a checked SHA-256 manifest.
- CI validates version consistency and manuscript sources/outputs alongside the
  retained FORMIS sample check and unit tests.

### Changed

- `CITATION.cff` now carries `version: "0.3.0"`; README and documentation map
  link to the new standard pages. Retained reports, exports, topic outputs, and
  the Zenodo archive `10.5281/zenodo.13927024` are unchanged.

## [0.1.0] - 2024-10-13

### Added

- Initial FORMINDEX release accompanying the October 2024 FORMIS bibliographic
  reports, conversion scripts, targeted bibliographies, and visualizations;
  archived at [Zenodo 13927024](https://doi.org/10.5281/zenodo.13927024).
