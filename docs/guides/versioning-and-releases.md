# Versioning and releases

The [changelog](../../CHANGELOG.md) lists **2026.12.30** as a planned
development version. It has no release date, tag or DOI.

## Prepare a development version

1. Choose a calendar date in `YYYY.MM.DD` format. For another revision on
   the same day, append a positive sequence number such as `.1`.
2. Set the same version in `pyproject.toml`, `CITATION.cff`, `codemeta.json`
   and `paper.version` in [the manuscript configuration](../manuscript/config.yaml).
   Set `publication.intended_version` to match and keep `release_status` set
   to `unreleased`. Omit the release date from the current citation.
3. Put a heading such as `## [2026.12.30] (planned)` below `## [Unreleased]`.
   Keep earlier version entries and published identifiers intact.
4. From the repository root, run `python Scripts/check_versioning.py` and
   the [verification checks](../verification.md). FORMINDEX runs directly
   from source and has no package version to update.

## Cite earlier work

The [Zenodo record](https://doi.org/10.5281/zenodo.13927024) identifies
[tag 0.1](https://github.com/docxology/FORMINDEX/tree/0.1). The
[changelog](../../CHANGELOG.md) dates that work to October 13, 2024.
[DataCite](https://api.datacite.org/dois/10.5281/zenodo.13927024) records
October 14 as the archive issue date. CodeMeta lists the archive under
`isBasedOn` so its DOI and issue date stay with that edition.

The [0.3.0 metadata record](../releases/v0.3.0.md) describes the alignment
with tag `0.3` on December 26, 2026. Preserve all historical tags, reports,
exports and generated outputs. Obtain maintainer authorization before
publishing a release or requesting a DOI. Record the newly released version,
date and validation evidence in the changelog and under `docs/releases/`.
