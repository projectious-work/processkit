# Install

> **Prerelease.** processkit v1 is under development. No v1 artifact is
> published: there is no package on a package index and no v1 release
> on GitHub. To try v1 you build the wheel from a clone. The supported
> release line is v0.x (`lts/v0`); see the
> [repository README](../../README.md).

## Prerequisites

| Requirement | Version | Note |
|---|---|---|
| CPython | 3.12, 3.13, or 3.14 | `requires-python = ">=3.12"` |
| Git | 2.47.0 or later, on `PATH` | every command needs it; the repository must be a Git working copy |
| `uv` | 0.7.22 was used | builds the wheel and installs the tool |
| Operating system | Linux or macOS | macOS and Linux on x86_64 are not verified in this release; no artifact is built or tested for Windows |

The shared server (`processkit mcp serve --http`) also needs the
optional extra `server` (`cryptography`, `h11`, `pyjwt`) and OpenSSL
through the `ssl` module of Python. It serves TLS 1.3 only.

Open decisions of the product owner, not settled facts: that the
three packages are an optional extra and not plain dependencies (a
provisional default), and that TLS 1.2 is refused (a deviation of the
implementation from its plan).

## Build the wheel

The release build needs a clean, committed worktree and the network
(package index and advisory database). It took about 20 seconds in the
run for this page, with a warm package cache.

```sh
git clone https://github.com/projectious-work/processkit.git
cd processkit
git switch <the v1 branch you want to try>
uv run python -m tools.release.build
```

The last line names the evidence directory:

```text
pass     checksums  [PK-REL-001]
passed: ~/processkit/dist/release-evidence/1.0.0b1.dev0/7c54ca3440dd191467f3d51d4777ec61b9611b92
```

It holds the wheel, the source distribution, the bill of materials
(`.cdx.json`), two hashed requirement files, and `SHA256SUMS`. What the
build checks is in [release-build.md](../release-build.md).

## Check the integrity

In the evidence directory:

```sh
sha256sum -c SHA256SUMS
```

```text
processkit-1.0.0b1.dev0-py3-none-any.whl: OK
processkit-1.0.0b1.dev0.cdx.json: OK
processkit-1.0.0b1.dev0.tar.gz: OK
requirements-base.txt: OK
requirements-server.txt: OK
```

This check is for integrity only. It shows that the files are the ones
the build wrote. It is not authentication: a checksum file from the
same location as the artifact proves nothing about who made the
artifact.

## Verify the signature (not yet applicable)

Nothing is signed yet. The specification (`security@v1`, PK-SEC-010 and
PK-SEC-030) requires a Sigstore bundle `<file>.sigstore.json` beside
every release artifact, signed by the release workflow identity. That
workflow does not exist, and whether it is introduced is an open owner
decision. Until then no v1 artifact can be authenticated, and no v1
artifact is published.

When signed releases exist, the documented verification is this
command, run before the installation. It is written from the
specification and is not verified in this release:

```sh
uvx sigstore verify identity \
  --bundle processkit-<version>-py3-none-any.whl.sigstore.json \
  --cert-identity "https://github.com/projectious-work/processkit/.github/workflows/release.yml@refs/tags/v<version>" \
  --cert-oidc-issuer "https://token.actions.githubusercontent.com" \
  processkit-<version>-py3-none-any.whl
```

If the verification fails, do not install the artifact.

## Install the command

Install the wheel as a tool. Use the absolute path of the wheel.

```sh
uv tool install "processkit @ /abs/path/processkit-1.0.0b1.dev0-py3-none-any.whl"
```

```text
Installed 8 packages in 12ms
 + attrs==26.1.0
 + jsonschema==4.26.0
 + jsonschema-specifications==2025.9.1
 + processkit==1.0.0b1.dev0 (from file:///abs/path/processkit-1.0.0b1.dev0-py3-none-any.whl)
 + pyyaml==6.0.3
 + referencing==0.37.0
 + rpds-py==2026.9.1
 + typing-extensions==4.16.0
Installed 1 executable: processkit
```

With the shared server:

```sh
uv tool install "processkit[server] @ /abs/path/processkit-1.0.0b1.dev0-py3-none-any.whl"
```

This adds `cffi`, `cryptography`, `h11`, `pycparser`, and `pyjwt`. To
choose the interpreter, add `--python 3.13`. If `uv` reports that its
tool directory is not on `PATH`, run `uv tool update-shell`.

To install exactly the versions that the release was tested with, use
`requirements-base.txt` or `requirements-server.txt` of the evidence
directory as constraints. `python -m tools.release.artifact_env` does
this ([release-build.md](../release-build.md), "Artifact
environments"). The plain `uv tool install` above resolves the
dependency ranges at install time.

## Check the version

```sh
processkit version
```

```text
release: 1.0.0-beta.1.dev.0
sourceCommit: 7c54ca3440dd191467f3d51d4777ec61b9611b92
ontologyVersion: 1.0.0
contentApiVersions: processkit.projectious.work/v1
mcpProtocolVersions: 2025-06-18, 2025-11-25
mcpToolContractVersion: mcp.processkit.projectious.work/v1
resultContractVersion: cli.processkit.projectious.work/v1
lockFormatVersion: lock.processkit.projectious.work/v1
```

`sourceCommit` is the commit the wheel was built from. Compare it with
the name of the evidence directory. `processkit version -o json` gives
the same facts as one result envelope.

## Run from a source tree instead

For development, or to look around without a build:

```sh
uv sync
uv run processkit version
```

A source tree has no build stamp. `sourceCommit` is then forty zeros,
and the text output ends with
`note: unstamped source tree; sourceCommit is a placeholder`.

## Without the extra

The base installation runs every command except the shared server:

```sh
processkit mcp serve --http --listen 127.0.0.1:8443
```

```text
error: cli.server-extra-missing: The shared server needs the optional dependencies of the extra processkit[server]; the module h11 is not installed.
  fix: Install the extra: processkit[server].
```

The exit code is 3. `cli.server-extra-missing` is an interim code
that the frozen CLI contract does not name; whether the contract gains
it, or the extra becomes a plain dependency, is an open decision.

## Where the release data is

The schemas, templates, the ontology registry, and the diagnostics
catalog are files inside the installed package, in the directory
`processkit/_data/`. No command prints a schema or a template yet. To
find the directory of a tool installation:

```sh
"$(uv tool dir)/processkit/bin/python" -c \
  "import processkit, pathlib; print(pathlib.Path(processkit.__file__).parent / '_data')"
```

```text
<tool directory>/processkit/lib/python3.12/site-packages/processkit/_data
```

It holds `schemas/`, `templates/`, `ontology-registry.json`,
`diagnostics.json`, `kinds.json`, `config-keys.json`, and
`mcp-tools.json`.

## Uninstall

```sh
uv tool uninstall processkit
```

```text
Uninstalled 1 executable: processkit
```

processkit writes nothing outside the repositories you run it in. A
repository holds `processkit.toml`, the content directory, and, with
upstreams, `processkit.lock` and the cache `.processkit/`.

## Next

[Quick start](quick-start.md).
