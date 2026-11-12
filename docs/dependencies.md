# Runtime dependencies

One row per direct runtime dependency of `processkit`
(`[project].dependencies` in `pyproject.toml`), as security@v1 PK-SEC-011
and PK-SEC-031 require. `uv.lock` pins every version and digest.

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

## External runtime prerequisites

Programs that processkit starts but does not ship (company security
standard, "external runtime prerequisites are inventoried").

| Program | Used by | Minimum version | Why this floor | Reviewed |
|---|---|---|---|---|
| `git` | every command, read-only (`rev-parse`, `status`); `processkit fetch` for upstream sources (`ls-remote`, `fetch`, `ls-tree`, `cat-file` in a private bare repository) | 2.47.0 for `fetch` (probed with `git version`; older versions fail with `inheritance.upstream-unreachable`, reason `git-version`) | contains the fixes of 2.45.1 for untrusted local repositories (among them CVE-2024-32004) and is the version line tested in the development container (2.47.3); the platform matrix of supported versions is PK1-P8 | 2026-11-11 |

`processkit fetch` passes no credential to Git and adds none to its
environment or configuration; Git uses the credential configuration of
the operating-system user. The fixed arguments, variables, and bounds
are listed in `docs/reference/inheritance.md`.
