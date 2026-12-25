[![DOI](https://zenodo.org/badge/869508969.svg)](https://doi.org/10.5281/zenodo.13927024)

# FORMINDEX

FORMINDEX (FORMIS INtegrated Database EXploration) is a collection of scripts
for the July 2024 FORMIS ant-literature bibliography. It parses bibliographic
exports, creates topic subsets, and produces publication, venue, keyword and
co-authorship visualizations. The repository also preserves dated exploratory
reports and provider-generated summaries.

![FORMINDEX architecture overview](assets/architecture-overview.svg)

Start with the [documentation](docs/README.md) for setup and file ownership.
The [local workflow](docs/workflow.md) includes a fixture check that needs no
external model API. The [manuscript](docs/manuscript/README.md) describes the
method and reproduces findings on the retained sample. The
[October 2024 report](Reports/FORMINDEX_10_13_2024.pdf) and
[Zenodo archive](https://doi.org/10.5281/zenodo.13927024) preserve earlier work.

## Install and run

Use Python 3.11 or newer in an isolated environment. Install the plotting and
text-analysis dependencies before running the offline checks:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt -r LLM_Methods/requirements.txt
python Scripts/Verify_FORMIS_Sample.py   # offline fixture check
python -m unittest discover -s tests     # unit tests
```

The LLM summary and translation pipeline additionally needs an
`OPENAI_API_KEY` in the environment. See the
[local workflow](docs/workflow.md) for full-export regeneration, script
entry points, and the LLM pipeline commands.

Cite the software using [CITATION.cff](CITATION.cff). See the [MIT
license](LICENSE) for the project code and the [data guide](docs/workflow.md)
for source attribution and reuse boundaries.
