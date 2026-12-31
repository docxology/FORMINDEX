# Verification — FORMINDEX

Run verification from a clean checkout with Python 3.12 or newer. The offline checks use `requirements-dev.txt` and the retained sample fixture. They need no provider API key.

## Install dependencies

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

## Evidence commands

```bash
python Scripts/Verify_FORMIS_Sample.py
python -m unittest discover -s tests -v
```

The sample verifier reads `Initial_Files/FORMIS 2024(July)-Bibtext_316_sample.txt`, checks 317 decoded entry headings and parsed records (198 articles, 85 technical reports, 28 collection chapters, 4 doctoral theses, 2 books), 23 configured targets, 15 nonempty targets, 580 record-to-topic memberships, 47 `Foraging` memberships, and the 317-record `Art` substring artifact caused by "Part of FORMIS" notes. It also checks encoding fallback (`latin-1` restart), UTF-8 JSON export/reload round trips, and targeted bibliography save/reload round trips in a temporary directory. The unittest suite covers multiline BibTeX parsing, topic-label alignment, audit fixes, and round-two fixes.

For focused checks of batch failures, retries, retained translations and
Unicode chunk boundaries, run the following from the repository root.

```bash
python -m unittest discover -s tests -p 'test_llm_batches.py' -v
python -m unittest discover -s tests -p 'test_requirements_contract.py' -v
```

The batch tests simulate a good first reply followed by nonblank text
marked as truncated, filtered or refused. They check exit status 1,
unchanged bytes on a failed `--force` translation, absence of partial
files, and successful retries on unchanged inputs. They use temporary
files, synthetic replies and a local byte vocabulary.

The full suite also counts formatted summary text using `cl100k_base`.
For offline verification, provision its verified tokenizer cache in
`TIKTOKEN_CACHE_DIR` beforehand. The model name lookup confirms that
`gpt-4o-mini` maps to `o200k_base` without loading that vocabulary.
These checks cover the local text budget only. They measure neither chat
framing nor provider usage.

## Repository-standard checks

`Scripts/render_manuscript.py` requires PyYAML. Use an environment with PyYAML (for example `python -m pip install pyyaml` or `uv run --no-project --with pyyaml python scripts/...`):

```bash
python Scripts/check_versioning.py
python Scripts/render_manuscript.py --root . --validate-only
python Scripts/render_manuscript.py --root . --formats md,html --output-dir output/manuscript
python Scripts/render_manuscript.py --root . --check
```

The [planned version](guides/versioning-and-releases.md) must agree across the project, citation, CodeMeta, manuscript and first versioned changelog heading. The manuscript check verifies the seven listed sections exist, are non-empty, stay inside `docs/manuscript/`, and contain no unresolved placeholders, and that rendered output under `output/manuscript/` matches `render_manifest.json` SHA-256 digests.

Run the docxology compliance audit from a checkout of `docxology/template_docxology_public`:

```bash
python scripts/check_compliance.py --root /path/to/FORMINDEX
```

The metadata-only `pyproject.toml` has no `src/<package>/__init__.py` because FORMINDEX is a script collection; the checker reports the missing package as a recommended warning, not a failure, as documented in `compliance_profile.yaml`.

## What each surface proves

| Surface | Verified by | Proves |
| --- | --- | --- |
| Retained sample behavior | `python Scripts/Verify_FORMIS_Sample.py` | Parser, topic matching, and JSON exporters reproduce recorded sample counts offline |
| Unit tests | `python -m unittest discover -s tests -v` | Real fixture and synthetic temporary-data regressions pass |
| Versioning | `python Scripts/check_versioning.py` | `2026.12.30` agrees in `pyproject.toml`, `CITATION.cff`, and `CHANGELOG.md` |
| Manuscript standard | `Scripts/render_manuscript.py` validate/render/`--check` | Listed sections and manifest digests are valid |
| Full Template build | [rendering.md](rendering.md) | Pinned Template PDF/HTML render and validation reports; separate from the offline standard render |

## Verify the retained summaries

Six generated summaries contain 14 literal data values that look like
relative Markdown links. Their apparent targets are `2`, `3`, `bl` and `+`.
[The profile](../compliance_profile.yaml) lists those six paths individually.
[The integrity test](../tests/test_publication_metadata.py) checks the entire
file at each path against the SHA-256 recorded from
[the reviewed source](https://github.com/docxology/FORMINDEX/tree/fbe3d662be87708d4f9e0a99e3878f80a7b3b870).
Any change, including a new link, requires review. Leave the files intact.
If a maintainer regenerates an output, remove its exclusion and inspect its
links before deciding whether a new integrity record is appropriate.
All other tracked Markdown stays in the link audit. The
[rendering guide](rendering.md) explains how to generate the sample figure.

## Lint and coverage gates

CI runs `python -m ruff check Scripts tests Methods LLM_Methods` and measures
coverage over `Scripts`, `Methods`, and `LLM_Methods` with `coverage.py`. The
minimum accepted total coverage is 55% (configured in `pyproject.toml`), and
runtime dependencies are pinned in `requirements.txt` and
`LLM_Methods/requirements.txt`; `tests/test_requirements_contract.py` fails if a
requirement loses its exact pin or drifts from `pyproject.toml`.
