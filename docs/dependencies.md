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
| `mcp` | The official MCP Python SDK (company standard `ANI-064`): the lowlevel server (`mcp.server.lowlevel`), its dispatcher and lifecycle, the protocol types of `mcp-types`, and the negotiation of the protocol revision, for both `mcp serve --stdio` and the shared server. Its transports (stdio, SSE, Streamable HTTP, uvicorn) and its client are not used. Brings `mcp-types`, `pydantic`, `anyio`, `starlette`, `uvicorn`, `httpx2`, and the packages in the closure table below | MIT | 2026-12-20 |
| `pyyaml` | Event stream of YAML front matter; the safe subset, YAML 1.2 core scalar typing, and duplicate-key rejection are built on the events | MIT | 2026-11-11 |

## Optional extra `server`

The shared server (`processkit mcp serve --http`) imports three more
packages directly. They are the optional extra `processkit[server]`
(`[project.optional-dependencies].server`), so the CLI and
`mcp serve --stdio` import none of them (an architecture test enforces
this). Since the MCP SDK is a base dependency (`mcp`, above), its own
dependencies `pyjwt[crypto]` (brings `cryptography`) and `uvicorn`
(brings `h11`) are installed with the base package as well; the extra
stays, so that the packages the shared server imports are declared with
their own lower bounds and purpose. Without the packages,
`mcp serve --http` refuses to start with `cli.server-extra-missing`
(environment, exit code 3). The choice of an extra over plain
dependencies is a provisional default of the integration owner (PK1-P5
plan amendments).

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
`ruff`, and the three packages of the extra `server` (so that the unit
tests run the shared server). The unit tests also use `mcp` as an
independent client of `processkit mcp serve --stdio`.

### The MCP SDK (`ANI-064`)

`mcp` is pinned in `uv.lock` (2.3.0, with `mcp-types` 2.3.0) and declared
as `mcp>=2.3.0,<3`: the supported major is 2, and 2.3.0 is the lowest
version tested (the 1.x line has the older lowlevel API). Advisory review
(OSV, `api.osv.dev`, queried 2026-12-20 by package and locked version):
none for `mcp` and its closure. Only the modules under
`src/processkit/mcp/` import it (an architecture test enforces this, and
that none of them imports a transport or the client of the SDK). Moving
to a new major is a change of this bound with the tests of the supported
protocol revisions, within six months of its release. The protocol
revisions processkit serves are `2025-06-18` and `2025-11-25`
(`mcp-context-serving@v1`, `interfaces.yaml` `protocol`); the SDK also
negotiates older revisions and a stateless `2026-07-28` era, which
processkit does not offer (`CONTRIBUTING.md`, "MCP server").

Weight: the SDK adds 17 packages to the locked runtime closure of base
and extra, which grows from 12 to 29 on Linux and macOS (31 over every
platform; the base installation alone from 7 to 29, because `mcp` brings
`pyjwt[crypto]` and `uvicorn`, and with them `cryptography` and `h11`).
It sends no telemetry and opens
no connection of its own: processkit does not start its transports, its
client, or `uvicorn`, and does not install its span exporter.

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
| `annotated-types` | 0.8.0 | MIT | `pydantic` |
| `anyio` | 4.16.0 | MIT | `mcp`, `httpx2`, `starlette`, `sse-starlette`, `uvicorn` |
| `attrs` | 26.1.0 | MIT | `jsonschema`, `referencing` |
| `cffi` | 2.1.1 | MIT-0 | `cryptography` (not on PyPy) |
| `click` | 8.5.1 | BSD-3-Clause | `uvicorn` (not on Emscripten) |
| `cryptography` | 50.0.2 | Apache-2.0 OR BSD-3-Clause | extra `server`, `pyjwt[crypto]` of `mcp` |
| `h11` | 0.16.0 | MIT | extra `server`, `httpcore2`, `uvicorn` |
| `httpcore2` | 2.16.0 | BSD-3-Clause | `httpx2` |
| `httpx2` | 2.16.0 | BSD-3-Clause | `mcp` |
| `httpx2-jsfetch` | 1.0 | BSD-3-Clause | `httpx2` (Emscripten only) |
| `idna` | 3.20 | BSD-3-Clause | `anyio`, `httpx2` |
| `jsonschema` | 4.26.0 | MIT | direct, `mcp` |
| `jsonschema-specifications` | 2025.9.1 | MIT | `jsonschema` |
| `mcp` | 2.3.0 | MIT | direct |
| `mcp-types` | 2.3.0 | MIT | `mcp` |
| `opentelemetry-api` | 1.45.2 | Apache-2.0 | `mcp` (no exporter is installed or started) |
| `pycparser` | 3.12 | BSD-3-Clause | `cffi` |
| `pydantic` | 2.14.3 | MIT | `mcp`, `mcp-types` |
| `pydantic-core` | 2.50.4 | MIT | `pydantic` |
| `pyjwt` | 2.15.1 | MIT | extra `server`, `mcp` |
| `python-multipart` | 0.0.33 | Apache-2.0 | `mcp` |
| `pywin32` | 312 | PSF-2.0 | `mcp` (Windows only) |
| `pyyaml` | 6.0.3 | MIT | direct |
| `referencing` | 0.37.0 | MIT | `jsonschema` |
| `rpds-py` | 2026.9.1 | MIT | `jsonschema`, `referencing` |
| `sse-starlette` | 3.7.0 | BSD-3-Clause | `mcp` |
| `starlette` | 1.10.0 | BSD-3-Clause | `mcp`, `sse-starlette` |
| `truststore` | 0.10.5 | MIT | `httpx2`, `httpcore2` (not on Emscripten) |
| `typing-extensions` | 4.16.0 | PSF-2.0 | `referencing`, `pydantic`, `anyio`, and others |
| `typing-inspection` | 0.4.5 | MIT | `pydantic`, `mcp` |
| `uvicorn` | 0.54.0 | BSD-3-Clause | `mcp` (not started by processkit) |

`cryptography`, `cffi`, `rpds-py`, `pyyaml`, and `pydantic-core` are
installed as platform wheels; the wheel of `processkit` itself is pure Python
(`py3-none-any`). Reviewed 2026-11-12; the SDK closure 2026-12-20 (OSV,
`api.osv.dev`, queried by package and locked version: no advisories; the
license of `pywin32` and `httpx2-jsfetch`, which are installed on other
platforms only, is read from the index metadata).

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
