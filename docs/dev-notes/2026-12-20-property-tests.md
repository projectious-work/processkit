# Property tests of the parsers

## 2026-12-20 Inventory and first suite

**Scope and reader.** No roadmap item. Rule VER-044 for the product owner
and whoever changes a parser next. It requires fuzz or property tests for
every parser, decoder, and archive reader of untrusted input. What counts
as untrusted is defined in `docs/specs/security/v1/requirements.md`: the
content of a repository and its upstreams, configuration and lock files,
and everything a client of the stdio or HTTP transport sends.

**Inventory.** The tests use `hypothesis` with the profile in
`tests/unit/property/conftest.py` (`ci`: 150 examples, derandomized, no
example database, 1 s deadline per example).

| Parser | Module:function | Input source | Test file |
|---|---|---|---|
| UTF-8 decoder (no BOM, no CR) | `core/text/encoding.py:decode_text` | any repository file | `tests/unit/property/test_property_text.py` |
| JSON with limits, duplicate keys | `core/text/jsonio.py:parse_json` | JSON front matter, lock, JSON-RPC | `test_property_text.py` |
| Deterministic JSON writer | `core/text/jsonio.py:dumps` | round trip | `test_property_text.py` |
| YAML safe subset | `core/text/yamlsubset.py:parse_yaml` | YAML front matter, v0 files | `test_property_text.py` |
| TOML configuration | `core/text/tomlio.py:parse_toml` | `processkit.toml`, operator config | `test_property_text.py` |
| Front matter split and parse | `core/text/frontmatter.py:split,parse,join_json` | Markdown content files | `test_property_text.py` |
| Markdown headings | `core/text/headings.py:heading_index,section_body` | Markdown content files | `test_property_text.py` |
| Selector grammar | `core/ontology/selectors.py:parse_selector` | MCP and CLI arguments, declarations | `test_property_selectors.py` |
| Line framing | `mcp/framing.py:LineReader` | stdio of the MCP client | `test_property_mcp.py` |
| JSON-RPC envelope | `mcp/jsonrpc.py:parse` | stdio and HTTP body | `test_property_mcp.py` |
| Lock file | `core/inheritance/lockfile.py:parse,serialize` | `processkit.lock`, upstream content | `test_property_lock_migration.py` |
| v0 file reader | `core/migration/v0reader.py:read,is_candidate,inexact_floats` | tracked files of a v0 repository | `test_property_lock_migration.py` |
| HTTP request head (h11 plus strict checks) | `server/http11.py:_Session.read_head` | TLS connection of the shared server | `test_property_server.py` |
| JWT verification | `adapters/jwt_pyjwt.py:PyJwtVerifier.verify` | bearer token, issuer key set | `test_property_server.py` |

**Not covered, on purpose.**

- Git objects and refs: `adapters/git_cli.py` and `adapters/git_fetch.py`
  run the `git` program and validate names with `valid_ref_name` and
  `source_problem`; the product has no object reader of its own. Their
  tests stay the pinned-fetch tests in `tests/unit/adapters`.
- Archive readers: there are none; upstreams are read through git.
- The JWKS and discovery documents (`adapters/oidc_http.py`) pass through
  `parse_json` and the verifier's key selection, both covered above.
- Schema validation and `x509_leaf.py` rest on the `jsonschema` and
  `cryptography` libraries.

**Results.** The `ci` profile runs in about 3 s. A run with
`HYPOTHESIS_PROFILE=thorough` (2000 examples per test, about 50 s) found no
crash on this date. A crashing input becomes an `@example` of its test and
stays.
