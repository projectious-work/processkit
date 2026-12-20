## What this changes

<!-- What changed for a user. Link the issue, roadmap item, or spec. -->

## Why

<!-- What breaks or stays awkward without it. -->

## Contract impact

- [ ] No change to a frozen specification, schema, tool signature, or
      package content
- [ ] New specification version or breaking change, described below and
      in `CHANGELOG.md`

## Checks run locally

All gates run locally; this repository has no hosted CI. Give each
command's totals (see `CONTRIBUTING.md`, "Commands"):

- [ ] Unit tests: `uv run pytest -q`
- [ ] Acceptance tests, where behavior changed: `uv run pytest tests/acceptance -q`
- [ ] `uv run ruff check src tools tests/unit tests/fakes` and
      `uv run ruff format --check src tools tests/unit tests/fakes`
- [ ] `uv run python tools/generate.py --check` and `uv lock --check`
- [ ] `python3 .standards/standards.py check`
- [ ] Static security analysis, for code or dependency changes (SSC-026);
      paste the summary line:
      `uv run --no-project --with-requirements tools/release/tools-requirements.txt python -m tools.static_analysis`

<!-- Paste failures rather than omitting them. -->

## Documentation and changelog

<!-- Documentation impact (or why there is none) and the CHANGELOG.md entry. -->
