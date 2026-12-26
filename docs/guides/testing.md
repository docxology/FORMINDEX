# Testing

Tests live under `tests/` and use the standard-library `unittest` runner with real tracked files, crafted temporary data, and refusal/regression fixtures. The file `Perplexity_Methods/test_perplexity_api.py` is a manual live API check, not a unit test.

## Run the offline checks

```bash
python Scripts/Verify_FORMIS_Sample.py
python -m unittest discover -s tests -v
```

The manifest-level sample verifier exercises the native parser, topic selector, and JSON exporters against the retained 316-record FORMIS sample; the unit suite covers multiline BibTeX parsing, topic column alignment, and audit regressions. Both run offline without provider credentials.

## CI

`.github/workflows/ci.yml` installs `requirements.txt` and `LLM_Methods/requirements.txt`, runs the retained FORMIS sample verifier and unit tests, and validates version consistency and manuscript sources/outputs with `scripts/check_versioning.py` and `scripts/render_manuscript.py`. Keep new tests deterministic and offline, and do not commit API keys or redistribute bulk FORMIS exports.
