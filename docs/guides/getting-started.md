# Getting started

FORMINDEX (FORMIS INtegrated Database EXploration) is a collection of scripts for the July 2024 FORMIS ant-literature bibliography. It parses bibliographic exports, creates topic subsets, and produces publication, venue, keyword and co-authorship visualizations. The repository also preserves dated exploratory reports and provider-generated summaries.

## Prerequisites

- Python 3.11 or newer
- Dependencies from `requirements.txt` (and optionally `LLM_Methods/requirements.txt` for historical provider scripts)
- No API key for the offline sample check or unit tests

## Setup and first check

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt -r LLM_Methods/requirements.txt
python Scripts/Verify_FORMIS_Sample.py
python -m unittest discover -s tests -v
```

The sample verifier uses the tracked fixture in `Initial_Files/` and prints an aggregate JSON summary. See the [local workflow](../workflow.md) for full-export scripts, the LLM pipeline, and attribution rules. Inspect [../verification.md](../verification.md) for what each check proves and [../repository-standard.md](../repository-standard.md) for the repository contract.
