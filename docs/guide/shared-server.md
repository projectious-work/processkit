# Shared server

> **Prerelease.** This page describes processkit v1, which is under
> development and not published. The shared server has not passed its
> independent security verification for a release. Do not expose it to
> a network you do not control. The supported release line is v0.x
> (`lts/v0`).

`processkit mcp serve --http` serves one working copy to many callers,
read-only, over TLS 1.3, and authenticates every request. This page is
the operator's procedure. Names and values:
[shared-server.md](../reference/shared-server.md). Threat model:
[shared-server-security.md](../reference/shared-server-security.md) and
[Security](security.md).

Everything below was run on Linux arm64 with the installed wheel, the
extra `server`, and CPython 3.13.5 (the Python 3.12 cases with
3.12.11). The certificates were made with OpenSSL 3.5.7. The OpenID
Connect issuer was the test issuer of the unit-test fixtures; a real
identity provider is not verified in this release.

## Before you start

| Need | Detail |
|---|---|
| The extra | `uv tool install "processkit[server] @ <wheel>"`; without it the start fails with `cli.server-extra-missing` (exit code 3). The extra is a provisional default; whether the three packages become plain dependencies is an open decision |
| TLS 1.3 | The server accepts TLS 1.3 only. A TLS 1.2 client gets a handshake alert (`curl --tls-max 1.2`: "tlsv1 alert protocol version"). There is no plain-HTTP listener and no redirect |
| A server certificate and key | PEM files; the key file must be readable by its owner only (`chmod 600`) |
| An operator file | TOML, passed with `--config` or `PROCESSKIT_CONFIG`. None of its keys is accepted in `processkit.toml` |
| At least one authenticator | `oidc`, `x509`, or `trusted-proxy`, listed in `auth.authenticators`. `auth.anonymous = true` is not an authenticator: a configuration without a listed authenticator is refused at start with `access.no-authenticator` (exit code 1) |
| Access content | Containers, Roles with access rules, and `grants-role` Bindings in the repository ([Authoring](authoring.md#roles-containers-and-bindings-by-hand)); without them every caller sees nothing |
| Python 3.13 or later | only when `x509` and `trusted-proxy` use different CA bundles (see below) |

processkit consumes identities and never manages them: it issues no
token, creates no certificate, and stores no user.

## 1. Content with access rules

Access is denied by default. A caller reads an item when a
`grants-role` Binding, scoped to the Container of the item or to an
ancestor and valid at the time of the request, binds its user or one
of its groups to a Role with a rule for the kind and the verb.

The repository of this procedure has two Containers (`engineering`,
`support`), one Role `standards-reader` (kind `Standard`, verbs `get`
and `list`), one always-on Standard per Container, and two Bindings:

| Binding | Subject | Scope |
|---|---|---|
| `engineering-reads-standards` | Group `engineering@example.com` | `Container/engineering` |
| `support-reads-standards` | Group `support` | `Container/support` |

```sh
processkit validate
processkit get standards -A
```

```text
valid Standard/engineering/code-review
valid Standard/support/ticket-triage
valid Container/root/engineering
valid Container/root/support
valid Role/root/standards-reader
valid Binding/root/engineering-reads-standards
valid Binding/root/support-reads-standards
outcome: valid
NAME           NAMESPACE    KIND      VALID  TITLE
code-review    engineering  Standard  valid  Code review
ticket-triage  support      Standard  valid  Ticket triage
```

On the command line you are the principal `local` and see every item.
The access rules apply to callers of the shared server only.

## 2. Certificates

For a test on one machine. In production the certificates come from
your certificate authority.

The server certificate, with its own CA:

```sh
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 \
  -subj "/CN=demo server CA" -keyout server-ca.key -out server-ca.pem
openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
  -subj "/CN=localhost" -keyout server.key -out server.csr
printf 'subjectAltName=IP:127.0.0.1,DNS:localhost\nextendedKeyUsage=serverAuth\n' > server.ext
openssl x509 -req -in server.csr -CA server-ca.pem -CAkey server-ca.key \
  -CAcreateserial -days 7 -extfile server.ext -out server.pem
chmod 600 server.key
```

A CA for client certificates, one client certificate, and a revocation
list. The only subject CN is the user; every subject O is a group. The
certificate needs the extended key usage `clientAuth`; a certificate
without an extended key usage extension is refused.

```sh
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 30 \
  -subj "/CN=demo client CA" -keyout client-ca.key -out client-ca.pem
openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
  -subj "/O=support/CN=bob" -keyout bob.key -out bob.csr
printf 'extendedKeyUsage=clientAuth\n' > client.ext
openssl x509 -req -in bob.csr -CA client-ca.pem -CAkey client-ca.key \
  -CAcreateserial -days 7 -extfile client.ext -out bob.pem

cat > crl.cnf <<'CNF'
[ca]
default_ca = demo
[demo]
database = index.txt
crlnumber = crlnumber
default_md = sha256
default_crl_days = 7
CNF
touch index.txt && echo 01 > crlnumber
openssl ca -config crl.cnf -gencrl -cert client-ca.pem -keyfile client-ca.key \
  -out client-ca.crl
```

Rules for these files:

- A CA bundle holds self-signed roots; clients send their
  intermediates. A bundle without a self-signed certificate, for
  example one with only an intermediate CA, would trust nothing, so
  the start is refused with `access.file-unusable` naming the bundle.
- **The revocation-list file must contain revocation lists only**
  (`X509 CRL` blocks). A file that also holds a CA certificate is
  refused at start, because the TLS library would trust that
  certificate.
- When `auth.x509.revocation-list` is set, it applies to every
  certificate of a client's chain. It needs exactly one full, current
  list for every CA of the bundles and for every intermediate CA that
  clients send; a chain with a CA without a list is refused. A file
  with a delta list, or with more than one list for one CA, is refused
  at start (`access.file-unusable`). Two issuer names that differ only
  in ASCII case, string type, or runs of white space name one CA, as
  for the TLS library.
- The list is read at start. A new list needs a restart. Prefer
  short-lived certificates.

## 3. The operator file

```toml
schema-version = 1

[tls]
certificate = "/etc/processkit/pki/server.pem"
private-key = "/etc/processkit/pki/server.key"

[auth]
authenticators = ["oidc", "x509"]

[auth.oidc]
issuer = "https://127.0.0.1:45913"
audience = "https://127.0.0.1:8443/mcp"

[auth.x509]
ca-bundle = "/etc/processkit/pki/client-ca.pem"
revocation-list = "/etc/processkit/pki/client-ca.crl"
```

`auth.authenticators` is an ordered chain. All keys with defaults and
ceilings: [configuration.md](../reference/configuration.md).

The three authenticators, and anonymous access:

| Authenticator | Credential | User and groups |
|---|---|---|
| `oidc` | `Authorization: Bearer <JWT>` | the claims `sub` and `groups` (configurable); `exp`, `iss`, and `aud` are required; asymmetric algorithms only; keys from the issuer's discovery document; at most 1024 distinct groups (see below) |
| `x509` | a client certificate that chains to `auth.x509.ca-bundle` | the only subject CN; every subject O |
| `trusted-proxy` | identity headers (`X-Remote-User`, `X-Remote-Group`) on a connection whose certificate chains to `auth.trusted-proxy.ca-bundle` and whose CN is in `auth.trusted-proxy.allowed-names` | the header values |
| anonymous access (`auth.anonymous = true`; not an authenticator) | none | user `system:anonymous`, group `system:unauthenticated` |

A principal has at most 1024 distinct groups. A token whose groups
claim holds more, a certificate with more subject O values, or a proxy
request with more group header lines is refused with HTTP 401
`access.unauthenticated`; the server log record has the reason
`invalid-token` and the cause `too-many-groups`. The contract states no
bound; this one protects the server. If your identity provider puts
many groups into tokens, limit the claim to the groups that Bindings
name.

Anonymous access is no entry of `auth.authenticators` and does not
replace one. It applies to a request for which every listed
authenticator abstains, that is, a request without a credential.
Observed for this page:

- An operator file with `[tls]` and `[auth] anonymous = true` and no
  `authenticators` key, and the same file with `authenticators = []`:

  ```text
  error: access.no-authenticator: The shared server needs at least one authenticator in auth.authenticators.
    fix: List oidc, x509, or trusted-proxy in auth.authenticators of the operator configuration file.
  ```

  The exit code is 1, and the server does not listen.
- With `authenticators = ["x509"]`, a request without a client
  certificate got HTTP 401 (`access.unauthenticated`) while
  `anonymous` was `false`, and was served (HTTP 200) with
  `anonymous = true`.

The server fetches the issuer's discovery document and keys over HTTPS
at start and again for an unknown key ID, at most once per 60 seconds.
It trusts the issuer's certificate through the trust store of the TLS
library. For an issuer with a private CA, set `SSL_CERT_FILE` in the
environment of the server (interim reading; an operator key for this
is proposed).

## 4. Start

```sh
cd /srv/governing-repository
processkit mcp serve --http --listen 127.0.0.1:8443 \
  --config /etc/processkit/operator.toml --log-level info
```

The server runs seven start-up checks and listens only when all pass.
With `--log-level info` it logs:

```text
{"component": "server", "event": "access.server-started", "fields": {"address": "127.0.0.1:8443", "authenticators": ["oidc", "x509"]}, "level": "info", "message": "the shared server listens", ...}
```

Standard output stays empty. SIGTERM or SIGINT ends the server with
exit code 0 and the record `access.server-stopped`.

A failed check prints one diagnostic and ends the process:
`access.tls-not-configured`, `access.no-authenticator`,
`access.config-missing-key` (exit code 1);
`security.credential-file-permissions`, `access.file-unusable`,
`access.oidc-unavailable`, `access.listen-failed` (exit code 3).

## 5. Check it

Health needs no credential:

```sh
curl -sS --cacert server-ca.pem https://127.0.0.1:8443/healthz
```

```text
{"state":"healthy"}
```

An MCP request is a POST to `/mcp`. The transport is stateless: every
request stands alone, and a request with `Mcp-Session-Id` is refused.

```sh
LIST='{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"list","arguments":{"kind":"Standard"}}}'
rpc() {
  curl -sS --cacert server-ca.pem \
    -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' \
    -H 'MCP-Protocol-Version: 2025-11-25' "$@" https://127.0.0.1:8443/mcp
}

rpc -d "$LIST"                                         # no credential
rpc -H "Authorization: Bearer $(cat alice.token)" -d "$LIST"
rpc --cert bob.pem --key bob.key -d "$LIST"
```

Without a credential (HTTP status 401):

```text
{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"The request is not authenticated.","data":{"code":"access.unauthenticated"}}}
```

`alice` (token, group `engineering@example.com`) gets
`engineering/code-review` and nothing else; `bob` (certificate, group
`support`) gets `support/ticket-triage` and nothing else. The briefing,
`get_context`, resources, and prompts are filtered in the same way,
and a forbidden item answers exactly like a missing one. The observed
output is in
[journey 6](journeys.md#6-run-the-shared-server-for-two-principals).

An expired token is rejected with the same body; the log has the
reason:

```text
{"component": "server", "event": "access.unauthenticated", "fields": {"reason": "expired", "status": 401}, "level": "warning", "message": "The request is not authenticated.", ...}
```

## 6. Explain a decision from the command line

`processkit auth whoami` shows the current principal;
`processkit auth can-i` explains what a user would be allowed. Both run
in the repository, without the server.

```sh
processkit auth whoami
```

```text
"authenticator": "local"
"groups": []
"user": "aibox"
```

The user is your operating-system user (`aibox` in this run).

`can-i` impersonates, so your user must be listed in
`access.impersonators` of an operator file:

```toml
schema-version = 1

[access]
impersonators = ["aibox"]
```

```sh
processkit auth can-i get standard code-review -n engineering \
  --as alice --as-group engineering@example.com --config can-i.toml
processkit auth can-i get standard code-review -n engineering \
  --as bob --as-group support --config can-i.toml
```

```text
allow Binding/engineering-reads-standards (Role/standards-reader, rule 0)
deny
```

Each call writes an `access.impersonation` record to the log. Without
the privilege the answer is `access.impersonation-denied`, exit code 3.
`can-i` works with the base installation; it does not need the extra.

## Operation

### Logs and decision records

Logs are JSON lines on standard error, or in the file that
`logging.file` names. The level is `--log-level` or `logging.level`
(default `warning`).

The server writes one `access.decision` record for every item and verb
that a request decides, with the principal, the outcome, and the
granting Binding. These records are written at every log level, before
the response is released; a request whose records cannot be written
fails. Plan for the volume: one `list` call on a repository with two
Standards wrote two records. The decision log names items that a
principal was denied; protect it like the repository.

### Health

`GET /healthz` answers `{"state": ...}` with status 200, or 503 when
the state is `blocked`. It reports the state of the whole served set,
so an invalid item that a caller cannot read still makes it `degraded`.

### Changes take effect at once

The server reads the working copy at the start of every request. A
commit, an edit, a pull, or a new lock is served by the next request;
no restart is needed.

This includes access content, committed or not. In the run for this
page, a Binding file that granted `support` the Container
`engineering` was written into the working copy and not committed.
The next `list` call of `bob` returned both Standards. After the file
was removed, the next call returned one again. The result does not
mark such a change: `revision.uncommitted` of a caller covers the
items that the caller may read and the two root files, and `bob`
cannot read the Binding. So:

- Treat write access to the served working copy as the right to grant
  access. Serve a checkout that only a reviewed process updates.
- Operator configuration, certificates, CA bundles, and the revocation
  list are read at start. Changing them needs a restart.

### Limits

Every limit comes from the operator file, has a ceiling, and cannot be
switched off. A limit key in `processkit.toml` is refused:

```text
error: cli.config-forbidden-key: The configuration key mcp.max-request-bytes is not allowed in project configuration: it is a limit.
  at: processkit.toml
  fix: Remove it from processkit.toml; operator settings belong in the operator configuration file.
```

| Key | Default |
|---|---|
| `limits.principal-requests-per-minute` | 600 |
| `limits.principal-concurrent-requests` | 8 |
| `limits.server-requests-per-minute` | 6000 |
| `mcp.max-concurrent-requests` | 64 |
| `mcp.max-request-bytes` | 2097152 |
| `mcp.request-timeout-seconds` | 30 |
| `transport.max-connections` | 256 |
| `transport.max-header-bytes` | 16384 |
| `transport.header-timeout-seconds` | 10 |
| `transport.idle-timeout-seconds` | 60 |

A principal over its limit gets `access.principal-limit` (HTTP 429).
Raise the per-principal limits for a load test. The limits were not
exercised for this guide; the values are those of the generated
reference.

### Performance

Not measured for this guide. The measurement of this prerelease was
made on a development container, not on the reference host of the
specification, and is recorded in the release notes ("Performance").
What an operator should plan with, from that record:

- The server uses one CPU and answered about 125 calls per second.
  With 50 callers that never pause, a cached `get_context` took 469 ms
  at the 95th percentile; the objective is 50 ms. With 50 callers at
  one call per second each it took 24 ms.
- Every `get_context` call writes one decision record per candidate
  item (500 on a corpus of 500 items).
- The server keeps the views of 64 access sets; with more in use,
  requests become slower.
- For two seconds after a change of the served working copy every
  request loads the repository again, and under load the server needed
  about 13 s to recover.
- The default request limits (600 calls per minute for a principal,
  6 000 for the server) refuse a client that calls without a pause.

The load model of the objective and the reference host are open
decisions; no performance claim is made.

### Origins

A request with an `Origin` header that is not in
`transport.allowed-origins` is refused before authentication. The
server never sends CORS headers. (From the reference; not exercised
for this guide.)

## Known limitations and open decisions

### Python 3.12 and two CA bundles

On Python 3.12, a configuration that lists `x509` and `trusted-proxy`
with different CA bundles is refused at start:

```text
error: access.file-unusable: The file /etc/processkit/pki/proxy-ca.pem of the operator key auth.trusted-proxy.ca-bundle cannot be used: different bundles for x509 and trusted-proxy need Python 3.13 or later.
  fix: Supply a readable file with the documented content.
```

The exit code is 3. On Python 3.13 the same configuration started and
worked. Use Python 3.13 or later for this case. This is a provisional
default; the decision is open.

### Proxy rejection falls through to the next authenticator

Behavior as built; the decision is open. The authenticators form a
chain. When `trusted-proxy` does not accept a connection (its
certificate CN is not an allowed proxy name), the request is not
rejected at that point. The next authenticator is tried, and the
identity headers are ignored.

Observed with `authenticators = ["trusted-proxy", "x509"]`:

| Bundles | Connection | Result |
|---|---|---|
| separate CAs | certificate of the proxy CA, CN `edge-proxy` (allowed), header `X-Remote-User: carol` | principal `carol`, authenticator `trusted-proxy` |
| separate CAs | certificate of the proxy CA, CN `intruder` (not allowed), header `X-Remote-User: carol` | 401, reason `untrusted-proxy-header` |
| separate CAs | certificate of the client CA, CN `bob`, header `X-Remote-User: carol` | principal `bob`, authenticator `x509`; the header is ignored |
| one CA in both bundles | certificate CN `intruder` (not allowed), header `X-Remote-User: carol` | principal `intruder`, authenticator `x509` |

The last row is the risk: with one CA for proxies and for clients,
every certificate of that CA is a valid client identity of its own,
also one that was issued for a proxy.

Operator mitigation: **use separate CAs for proxy certificates and for
client certificates** (which needs Python 3.13 or later), and make the
proxy remove `X-Remote-User` and `X-Remote-Group` from the requests of
its clients. When one CA is in both bundles, the server logs
`access.proxy-bundle-shared` at start, in either order of the
authenticators.

### Reserved names

Behavior as built; the decision is open. The names `system:anonymous`
and `system:unauthenticated` denote the anonymous principal, but the
prefix `system:` is not reserved for the server. An authenticator can
assert such a name.

Observed with `auth.anonymous` left at `false` and a Binding for the
user `system:anonymous`: a token whose `sub` claim is
`system:anonymous` was accepted and got the grant of that Binding. The
decision record shows the authenticator `oidc`:

```text
{"component": "access", "event": "access.decision", "fields": {"binding": "Binding/anonymous-reads-support", ..., "outcome": "allow", "principal": {"authenticator": "oidc", "groups": ["system:unauthenticated"], "user": "system:anonymous"}, "verb": "list"}, ...}
```

A request without a credential was still rejected with 401.

Operator mitigation: **do not grant Bindings to `system:` names that
you do not control.** Grant `system:anonymous` only what everyone who
can reach the server may read, and make sure that your identity
provider and your certificate authority cannot issue a subject, a
group, or a CN that starts with `system:`.

### Other limitations

- Clients that validate tool results against the output schema reject
  them ([MCP setup](mcp-setup.md#known-limitation-clients-that-validate-tool-results)).
- Residual disclosure, open for the owner: a reader of an item can
  infer that a forbidden target of its references exists; the
  generation, cursor staleness, and health change when content changes
  that the caller cannot read. The full list is in
  [shared-server-security.md](../reference/shared-server-security.md#residual-risks-all-open-for-the-owner).
- The server serves one working copy. There is no multi-repository
  mode and no write operation.
- Platforms: Linux arm64 only was run. Linux on x86_64 and macOS are
  not verified in this release.
