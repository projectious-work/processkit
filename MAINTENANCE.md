# Maintenance and support

processkit has three version lines. Only one of them is supported.

| Line | Status | Branch | Policy |
| --- | --- | --- | --- |
| v0.x | **Supported and default** | `lts/v0` | Receives maintenance releases, compatibility fixes, and security fixes |
| v1 (`1.0.0-beta.1` development) | Prerelease under development; nothing is published | `main`, through feature branches | For evaluation and review only. Contracts are frozen as nine specifications, but owner decisions are open (the list is section 5 of `docs/dev-notes/cycles/PK1-P8/baseline.md`); behavior can change before v1.0.0 |
| v1 alpha (`v1.0.0-alpha.1` to `alpha.5`) | Ended | — | Not maintained. It was another product; nothing of it carries over into v1 |

v0.x stays the supported and default line until v1.0.0 is released.
Changing that needs a decision of the product owner.

Branching follows GitHub Flow with Conventional Commits (company
`git-branching-and-releases` standard). Every change is made on a
short-lived `feat/`, `fix/`, `chore/`, or `spec/` branch and
squash-merged into `main`, or into `lts/v0` for a v0 change. A fix that
applies to both lines lands on `main` first and is cherry-picked to
`lts/v0` with `git cherry-pick -x`. A release is prepared on
`release/vX.Y.Z`, squash-merged, and tagged on the squash commit.

## Maintenance posture

- Development is active.
- v0 remains the supported and default line. Its documentation is
  published at <https://projectious-work.github.io/processkit/> and its
  sources are on `lts/v0`.
- v1 is a pure-Python package (`processkit`, wheel `py3-none-any`).
  It needs CPython 3.12, 3.13, or 3.14, Git 2.47.0 or later, and `uv`
  for development and installation.
- v1 targets: Linux and macOS on x86_64 and arm64. Verified so far:
  Linux arm64, in the development container. The other targets wait
  for the platform runs on the human-controlled host. Windows gets no
  artifact, no test, and no support.
- v0 keeps its own requirements (Python 3.10 or later and `uv` for its
  MCP runtime); see the v0 documentation.
- GitHub Actions are not used. Tests, release evidence,
  documentation builds, and publication run through repository-owned
  local commands.
- The documentation site (`docs-site/`) describes the v0 line and,
  under `/v1.x/`, the ended alpha line. It does not describe the v1
  prerelease; the v1 documentation is `docs/guide/` and
  `docs/reference/` in the repository. Moving it into the site is an
  open owner decision.

## Reporting problems

- Use [GitHub Issues](https://github.com/projectious-work/processkit/issues)
  for reproducible bugs and feature requests. State the version line.
- Follow [SECURITY.md](SECURITY.md) for vulnerabilities; do not
  disclose security issues publicly.
- Read [SUPPORT.md](SUPPORT.md) before requesting usage help.

## v1 development and release workflow

Development commands (details in [CONTRIBUTING.md](CONTRIBUTING.md)):

```sh
uv sync
uv run pytest -q
uv run python tools/generate.py --check
uv run ruff check src tools tests/unit tests/fakes
uv run ruff format --check src tools tests/unit tests/fakes
uv lock --check
```

The release build of the v1 package
([docs/release-build.md](docs/release-build.md)):

```sh
uv run python -m tools.release.build --check-only   # source gates
uv run python -m tools.release.build                # artifacts and evidence
uv run python -m tools.release.artifact_env \
    --artifacts dist/release-evidence/<version>/<commit> \
    --work <new directory> --python 3.12 --python 3.13
```

It builds the wheel and the source distribution from a clean,
committed tree, checks them, and writes an unsigned evidence directory
under `dist/release-evidence/<version>/<commit>/`. It never signs,
tags, publishes, or pushes.

What is not in place for a v1 release, and who decides:

| Step | State |
| --- | --- |
| Signatures (Sigstore bundles, `security@v1`) | not possible yet: the release workflow that the specification names does not exist; owner decision |
| Platform runs on x86_64 Linux and on macOS | host work; not done |
| Measurement on the reference host | owner decision on the host |
| Owner decisions on the interim readings | pending |
| Tag, publication, verification of what was published | host and owner; not done |

A v1 prerelease is published only on an explicit decision of the
product owner, with a release record. The container prepares a
candidate and a handover; the human-controlled host validates, signs,
tags, and publishes.

## Historical: release operation of the alpha line

> **Historical.** The commands below released the ended v1 alpha line
> (an Ed25519-signed tarball of `src/context` and a native installer).
> They do not build, check, or release the v1 Python package. They are
> kept for the record. v0 maintenance releases follow the
> documentation on `lts/v0`.

```sh
./scripts/maintain.sh release-check-state vX.Y.Z
./scripts/maintain.sh release-doctors vX.Y.Z
./scripts/maintain.sh release vX.Y.Z --steps phase0,checks,build,docs
./scripts/maintain.sh release vX.Y.Z --steps publish,verify
```

Evidence was stored under
`dist/release-evidence/<version>/<candidate-commit>/`. Reuse was
allowed only when the exact version, commit, tree state, toolchain, and
environment binding still matched.
