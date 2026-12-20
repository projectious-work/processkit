# Runtime dependencies

One row per direct runtime dependency of `processkit`
(`[project].dependencies` in `pyproject.toml`), as security@v1 PK-SEC-011
and PK-SEC-031 require. `uv.lock` pins every version and digest. The
release build (`docs/release-build.md`) fails when a direct dependency
has no row here, when a row names no purpose, license, or review date,
or when the license differs from the license review of the locked
closure (section "Locked closure and license review").

| Package | Purpose | License | Reviewed |
|---|---|---|---|
| `jsonschema` | JSON Schema 2020-12 validation of content, configuration, and results against the packaged schemas, with `$ref` across them (brings `referencing`, `attrs`, `rpds-py`, `jsonschema-specifications`) | MIT | 2026-11-11 |
| `pyyaml` | Event stream of YAML front matter; the safe subset, YAML 1.2 core scalar typing, and duplicate-key rejection are built on the events | MIT | 2026-11-11 |

## Optional extra `server`

The shared server (`processkit mcp serve --http`) needs three more
packages. They are the optional extra `processkit[server]`
(`[project.optional-dependencies].server`), so the base installation,
every other command, and `mcp serve --stdio` import none of them (an
architecture test enforces this). Without the extra, `mcp serve --http`
refuses to start with `cli.server-extra-missing` (environment, exit
code 3). The choice of an extra over plain dependencies is a
provisional default of the integration owner (PK1-P5 plan amendments).

| Package | Purpose | License | Reviewed |
|---|---|---|---|
| `cryptography` | Signature verification of bearer tokens behind `pyjwt` (RSA PKCS#1 v1.5 and PSS, ECDSA P-256 and P-384); reading the subject, validity, and extended key usage of a client certificate that the TLS library verified, and the names in CA bundles and revocation lists for the start-up checks (brings `cffi`, `pycparser`) | Apache-2.0 OR BSD-3-Clause | 2026-11-12 |
| `h11` | HTTP/1.1 request parsing and response serialization of the shared server (sans-I/O, pure Python, no dependencies) | MIT | 2026-11-12 |
| `pyjwt` | Parsing of compact JWS bearer tokens and signature verification under an algorithm allow-list (needs `cryptography`) | MIT | 2026-11-12 |

Why not the standard library: it has no public-key signature
verification and no certificate parser (`cryptography`), no JOSE
implementation (`pyjwt`; hand-written token and signature handling is
forbidden by the company security standard), and only `http.server`
for HTTP/1.1, whose documentation excludes production use and whose
limits are fixed (`h11`; a parser written for this product would sit
behind reverse proxies, where parsing differences are an attack path).
TLS, certificate path validation, and revocation checks stay with the
standard-library `ssl` module (OpenSSL).

Lower bounds and advisory review (OSV database, `api.osv.dev`, queried
2026-11-12 by package and version):

| Package | Lower bound | Locked | Advisories at the bound | Why this bound |
|---|---|---|---|---|
| `cryptography` | 50.0.0 | 50.0.2 | none | 49.0.0 still has GHSA-g6cj-pr64-35w5; 46.0.5 to 48.0.1 have four to six advisories (among them GHSA-jwv3-5hgf-82ww and GHSA-m2h6-j472-rp4c in the path verifier, which processkit does not call) |
| `h11` | 0.16.0 | 0.16.0 | none | fixes the chunked-encoding acceptance defect CVE-2025-43859 (GHSA-vqfr-h8mv-ghfj) of 0.14.0 and earlier |
| `pyjwt` | 2.15.0 | 2.15.1 | none | 2.10.1, the bound of the plan review, has sixteen advisories (among them GHSA-752w-5fwx-jx9f, unknown `crit` accepted, and GHSA-jq35-7prp-9v3f, allow-list bypass with `PyJWK` keys); 2.14.0 still has GHSA-42vr-xj54-vc7v and GHSA-x33g-cr3x-6449 |

processkit does not use `PyJWKClient` (it fetches the issuer keys with
its own bounded, redirect-free client), passes key objects instead of
`PyJWK` values, never accepts an HMAC algorithm, and rejects every
token with a `crit` header itself, so most of the `pyjwt` advisories
concern code paths it does not reach; the bound is raised all the
same.

Development-only dependencies (`[dependency-groups].dev`): `pytest`,
`ruff`, the three packages of the extra `server` (so that the unit
tests run the shared server), and `mcp` (the MCP Python SDK, used only by the unit tests as an
independent client of `processkit mcp serve --stdio`). No module under
`src/` imports `mcp`; an architecture test enforces this. The SDK brings
an HTTP stack into the development environment only.

## Locked closure and license review

The licenses of the whole locked runtime closure (base and extra
`server`, every platform) are reviewed in `tools/release/licenses.json`.
The release build fails when a package of the closure has no entry,
when its license is not on the allow-list of that file (Apache-2.0,
BSD-2-Clause, BSD-3-Clause, ISC, MIT, MIT-0, PSF-2.0), or when the
license metadata of the installed version differs from the reviewed
value.

| Closure package | Locked | License | Brought by |
|---|---|---|---|
| `attrs` | 26.1.0 | MIT | `jsonschema`, `referencing` |
| `cffi` | 2.1.1 | MIT-0 | `cryptography` (not on PyPy) |
| `cryptography` | 50.0.2 | Apache-2.0 OR BSD-3-Clause | extra `server` |
| `h11` | 0.16.0 | MIT | extra `server` |
| `jsonschema` | 4.26.0 | MIT | direct |
| `jsonschema-specifications` | 2025.9.1 | MIT | `jsonschema` |
| `pycparser` | 3.12 | BSD-3-Clause | `cffi` |
| `pyjwt` | 2.15.1 | MIT | extra `server` |
| `pyyaml` | 6.0.3 | MIT | direct |
| `referencing` | 0.37.0 | MIT | `jsonschema` |
| `rpds-py` | 2026.9.1 | MIT | `jsonschema`, `referencing` |
| `typing-extensions` | 4.16.0 | PSF-2.0 | `referencing` (Python before 3.13) |

`cryptography`, `cffi`, `rpds-py`, and `pyyaml` are installed as
platform wheels; the wheel of `processkit` itself is pure Python
(`py3-none-any`). Reviewed 2026-11-12.

## Build requirements and release tools

Neither is installed with processkit. Both are pinned exactly and
locked with SHA-256 digests by `uv pip compile --generate-hashes
--universal`; the release build installs them with `--require-hashes`,
so a package outside the locked closure fails the build.

| Input | Pin | Locked closure | Used for |
|---|---|---|---|
| `[build-system].requires` | `hatchling==1.33.0` (MIT) | `tools/release/build-constraints.txt`: `hatchling`, `packaging`, `pathspec`, `pluggy`, `tomlkit`, `trove-classifiers` | building the source distribution and the wheel (`uv build --build-constraints`) |
| `tools/release/tools-requirements.in` | `pip-audit==2.10.1`, `bandit==1.9.4`, `detect-secrets==1.5.0`, `cyclonedx-python-lib==11.12.0` | `tools/release/tools-requirements.txt` (52 packages) | advisory scan, static security analysis, secret scan, and schema validation of the bill of materials, in a throwaway environment of the release build |

The advisory scan of the release build covers the runtime closure and
the build closure.

## External runtime prerequisites

Programs and libraries that processkit needs but does not ship (company
security standard, "external runtime prerequisites are inventoried").
The bill of materials of a release lists them as separate components
with the role `external-runtime-prerequisite`.

| Program | Used by | Minimum version | Why this floor | Reviewed |
|---|---|---|---|---|
| CPython | the package (`requires-python`) | 3.12 | the oldest version of the test matrix (3.12, 3.13, 3.14) | 2026-11-12 |
| OpenSSL | the shared server, through the standard-library `ssl` module: TLS, certificate path validation, revocation checks | the library the interpreter was built with | processkit links no TLS library itself; `cryptography` ships its own copy for signature verification only | 2026-11-12 |
| `git` | every command, read-only (`rev-parse`, `status`); `processkit fetch` for upstream sources (`ls-remote`, `fetch`, `ls-tree`, `cat-file` in a private bare repository) | 2.47.0 for `fetch` (probed with `git version`; older versions fail with `inheritance.upstream-unreachable`, reason `git-version`) | contains the fixes of 2.45.1 for untrusted local repositories (among them CVE-2024-32004) and is the version line tested in the development container (2.47.3); the platform matrix of supported versions is PK1-P8 | 2026-11-11 |

`processkit fetch` passes no credential to Git and adds none to its
environment or configuration; Git uses the credential configuration of
the operating-system user. The fixed arguments, variables, and bounds
are listed in `docs/reference/inheritance.md`.
