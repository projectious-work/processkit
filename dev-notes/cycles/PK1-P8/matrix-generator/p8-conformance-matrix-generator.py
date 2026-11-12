"""Generate dev-notes/cycles/PK1-P8/conformance-matrix.md (run from the
worktree root). Statuses come from the per-phase traceability matrices
and verification reports; the override table below is the hand-made
part and cites its source."""
import collections
import glob
import os
import re
import textwrap

SPEC_ORDER = [
    "ontology", "repository-storage", "content-kinds", "cli",
    "mcp-context-serving", "inheritance", "access-control", "security",
    "v0-migration",
]
ids = {}
order = []
for slug in SPEC_ORDER:
    t = open(f"spec/{slug}/v1/requirements.md").read()
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    found = re.findall(r"^- \*\*(PK-[A-Z]+-\d+):\*\*", t, flags=re.M)
    for i in found:
        assert i not in ids, i
        ids[i] = slug
        order.append(i)
assert len(ids) == 474, len(ids)

rows = collections.defaultdict(list)
for p in "23457":
    for line in open(f"dev-notes/cycles/PK1-P{p}/traceability.md"):
        if not line.startswith("| PK-"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 6:
            rows[c[0]].append((p, c[3], c[-1]))
assert set(rows) == set(ids)

S, SI, PS = "satisfied", "satisfied under an interim reading", \
    "partially satisfied"
D8, DH = "deferred to P8 work package", "deferred to P9, P10, or host"
SX, NA = "specification inconsistency", "not applicable"

V = {
    "1": "P2 verification-2, verification-closure",
    "2": "P2 verification-2, verification-closure",
    "3": "P3 verification-2",
    "4": "P4 verification-2",
    "5": "P5 verification-1 (round 1, at `8f797c29`)",
    "7": "P7 verification-2",
}

# ID -> (status, qualifier, note)
O = {}


def put(status, qualifier, note, *names):
    for n in names:
        assert n in ids or n.startswith(("PK-ARCH", "PK-TEST", "PK-REL")), n
        assert n not in O, n
        O[n] = (status, qualifier, note)


put(NA, "", "optional; no semantic-web projection ships in v1 "
    "(P2 traceability)", "PK-MODEL-031")
put(NA, "", "review criterion, nothing to build (P2 traceability)",
    "PK-MODEL-042")
# specification inconsistencies
put(SX, "IL1-04", "implemented as any state of the process; "
    "P2 verification-2", "PK-PROC-012")
put(SX, "D-06", "rule skipped for amending Standards; P2 verification-2",
    "PK-CONT-021")
put(SX, "revision scope", "item-set-wide flag against `revision.schema."
    "json`; P2 verification-2", "PK-STORE-062")
put(SX, "V-03", "frozen `outputSchema` cannot be resolved by a validating "
    "client; P3 verification-2", "PK-PROD-004")
put(SX, "V-05", "fallback briefing can exceed the budget; "
    "P3 verification-2", "PK-MCP-011")
put(SX, "number preservation", "RFC 8785 cannot hold every number; "
    "P7 verification-2", "PK-MIG-016")
put(SX, "V-08", "proxy rejection falls through the chain; "
    "P5 verification-1", "PK-ACC-039")
# partially satisfied
put(PS, "", "R-03 second half: `apply` binds `-f` sources outside the "
    "repository by absolute path; no closure recorded "
    "(P2 verification-2; FU-02)", "PK-CLI-012")
put(PS, "", "V-01 (blocking): a revoked intermediate CA is accepted; fix "
    "`62276557` is not merged here (WP8-00)", "PK-ACC-014", "PK-ACC-038")
put(PS, "", "V-02, V-03 (blocking), V-04: results of a readable item "
    "depend on unreadable items; open (WP8-00)", "PK-PROD-011",
    "PK-ACC-023")
put(PS, "", "V-05: decision records for decisions not made; open "
    "(WP8-00)", "PK-ACC-026", "PK-ACC-053")
put(PS, "", "V-06: a raw library warning reaches the log sink on the "
    "shared server; fix `62276557` is not merged here (WP8-00)",
    "PK-OUT-008", "PK-SEC-022")
# interim readings
put(SI, "E-01 (P2)", "", "PK-CONT-020")
put(SI, "E-02 (P2)", "", "PK-CLI-002")
put(SI, "N-03 (P2)", "", "PK-STORE-045", "PK-STORE-046")
put(SI, "D-06 (P2)", "", "PK-STD-006")
put(SI, "nested repository target (P2 R-04)", "", "PK-STORE-001")
put(SI, "hostile values (P2)", "", "PK-SEC-021")
put(SI, "E-01 (P3), IL3-04", "", "PK-MCP-085")
put(SI, "E-04 (P3)", "", "PK-MCP-081")
put(SI, "N-01 (P3), E-01 (P5)", "", "PK-SEC-019", "PK-ACC-034")
put(SI, "IL3-06 (P3)", "", "PK-MCP-088")
put(SI, "reload race, interim code (P3)", "", "PK-MCP-042")
put(SI, "local access set, N-21 (P3)", "", "PK-ACC-046")
put(SI, "instance concept as TYPE (P3)", "", "PK-CLI-049")
put(SI, "N-09, N-24 (P3)", "questioned by proof finding F-01 (OD-59)",
    "PK-CONT-011", "PK-CONT-018")
put(SI, "E-01 (P4)", "", "PK-INH-057")
put(SI, "E-02 (P4)", "", "PK-INH-044")
put(SI, "E-03 (P4)", "", "PK-INH-047")
put(SI, "IL4-06, O-3, D-06 (P4)", "", "PK-INH-048")
put(SI, "D-06 (P4)", "", "PK-INH-053")
put(SI, "store versus follow, F-02 (P4)", "R-01 closed by `942e3d11` "
    "after round 2, not re-verified by the verifier", "PK-INH-041")
put(SI, "store versus follow, F-02 (P4)", "", "PK-INH-046")
put(SI, "O-2 (P4)", "", "PK-INH-033")
put(SI, "N-09 after a mismatch (P4)", "", "PK-INH-004")
put(SI, "O-4 (P4)", "", "PK-INH-045", "PK-MCP-089")
put(SI, "E-03 (P5)", "", "PK-ACC-036")
put(SI, "N-17 (P5)", "", "PK-ACC-024")
put(SI, "E-01, E-06 (P7)", "", "PK-MIG-019")
put(SI, "E-01 (P7)", "", "PK-MIG-023")
put(SI, "E-02 (P7)", "", "PK-MIG-010")
put(SI, "E-02, E-05 (P7)", "", "PK-MIG-011")
put(SI, "E-03 (P7)", "", "PK-MIG-025")
put(SI, "E-04 (P7)", "", "PK-MIG-022")
put(SI, "one dry run, N-01 (P7)", "", "PK-MIG-018")
# closed after the last verifier round by the integration owner
for n, why in {
    "PK-STORE-013": "R-01 re-checked by the integration owner; residual "
                    "race FU-01",
    "PK-CLI-013": "R-01 re-checked by the integration owner; R-03 "
                  "(`format`) fixed, implementer evidence only",
    "PK-SEC-004": "R-02 re-checked by the integration owner",
    "PK-CLI-027": "R-02 re-checked by the integration owner",
    "PK-OUT-001": "R-02 re-checked by the integration owner",
    "PK-CLI-055": "R-02 re-checked by the integration owner",
    "PK-MCP-047": "lock half closed in P4 (P4 verification-1 section 6)",
}.items():
    put(S, "", why, n)
# deferred to P8 work packages
put(D8, "WP8-01", "`sourceCommit` is forty zeros; stamp at build",
    "PK-OUT-005")
put(D8, "WP8-01", "lockfile and dependency-record build gate",
    "PK-SEC-011", "PK-SEC-031")
put(D8, "WP8-01", "gate: advisory to test, `SECURITY.md` channel",
    "PK-SEC-012")
put(D8, "WP8-01, WP8-04", "no Windows artifact; statement in the notes",
    "PK-CLI-047")
put(D8, "WP8-04", "`Tested platforms` section", "PK-CLI-046")
put(D8, "WP8-04", "break policy and classification in the notes",
    "PK-COMPAT-002", "PK-COMPAT-005")
put(D8, "WP8-04", "`migrate` seam satisfied (P7 verification-2); "
    "`Breaking changes` section open", "PK-COMPAT-004")
put(D8, "WP8-03", "smoke without upstreams only (P3 dev note); measure "
    "with two locked upstreams", "PK-PERF-001", "PK-PERF-002")
put(D8, "WP8-03", "smoke only, classified unverifiable in "
    "P5 verification-1; smoke of 2026-11-12 on this host: `get_context` "
    "p50 392 ms at 50 principals, so the cached objective is missed "
    "(OD-56)", "PK-PERF-003")
# host, P9, P10
put(DH, "host", "arm64 Linux in WP8-02; x86_64 Linux and macOS on the "
    "host", "PK-CLI-016", "PK-CLI-018", "PK-CLI-045")
put(DH, "host", "needs macOS (case-insensitive filesystem)",
    "PK-CLI-019")
put(DH, "host", "needs macOS black-box runs", "PK-CLI-020")
put(DH, "P9, P10, owner (A8-02)", "signing and verified installation",
    "PK-SEC-010", "PK-SEC-030")
put(DH, "P9, host (A8-03)", "tool and development-host measurement in "
    "WP8-03; reference host and release evidence later", "PK-PERF-004")

DOC = [
    ("PK-ARCH-001", "architecture", "P2", S, "`pyproject.toml` "
     "`requires-python`; P2 baseline section 4; no verifier row"),
    ("PK-ARCH-002", "architecture", "P2, P7", S, "P2 baseline N-08; "
     "P7 verification-1 (adapter check); no verifier row"),
    ("PK-ARCH-010", "architecture", "P2, P3, P5", S,
     "`tests/unit/test_architecture.py`; P2 verification-1, risks item 6; "
     "P3 verification-1, architecture checks"),
    ("PK-ARCH-011", "architecture", "P2, P3, P4, P5", S,
     "`tests/unit/test_architecture.py`; P2 verification-1, risks "
     "item 6"),
    ("PK-ARCH-012", "architecture", "P1", S, "packaged schemas equal the "
     "frozen ones; P2 verification-1, risks item 6"),
    ("PK-ARCH-013", "architecture", "P1", S, "`tools/generate.py "
     "--check`; P2 verification-1, risks item 6"),
    ("PK-ARCH-014", "architecture", "P4", S, "ADR 0003; "
     "P4 verification-1 section 7; no verifier row"),
    ("PK-ARCH-015", "architecture", "P2", S, "no import of another "
     "product; P2 and P3 baselines section 4; no verifier row"),
    ("PK-TEST-001", "verification", "P1", S, "`tests/unit/generator/`, "
     "release fixtures; P2 verification-1; no verifier row"),
    ("PK-TEST-002", "verification", "P1", S, "`tests/unit/ontology/`; "
     "P2 verification-1; no verifier row"),
    ("PK-TEST-003", "verification", "P4", S, "P4 verification-1 "
     "section 5 (matrix observed black-box)"),
    ("PK-TEST-004", "verification", "P3", S, "P3 verification-2, "
     "regression probes (determinism, cache)"),
    ("PK-TEST-005", "verification", "P3", S, "P3 verification-2 (CLI "
     "parity, 27 combinations); discovery against published schemas"),
    ("PK-TEST-006", "verification", "P5", PS, "negative matrix in the "
     "P5 dev note; V-01 to V-03 of P5 verification-1 add cases whose "
     "fixes are open or not merged (WP8-00)"),
    ("PK-TEST-007", "verification", "P2, P3", S, "P2 verification-2 "
     "(hostile values, links); P3 verification-1 (hostile arguments)"),
    ("PK-TEST-008", "verification", "P2", S,
     "`tests/acceptance/conftest.py` (clean environment); no verifier "
     "row"),
    ("PK-REL-001", "release", "—", DH + " (P9, P10, host)", "clean tree, "
     "checksums, and unsigned SBOM in WP8-01; tag and signatures later"),
    ("PK-REL-002", "release", "—", DH + " (P9)", "mechanism proven on "
     "arm64 Linux in WP8-02; candidates are P9"),
    ("PK-REL-003", "release", "—", DH + " (P10, owner)", "applies once a "
     "tag is published"),
]

ACC_DIR = {
    "ontology": "ontology", "repository-storage": "repository_storage",
    "content-kinds": "content_kinds", "cli": "cli",
    "mcp-context-serving": "mcp", "inheritance": "inheritance",
    "access-control": "access", "security": "security",
    "v0-migration": "migration",
}


def phases(i):
    out = []
    for p, cls, _ in rows[i]:
        if cls.startswith("in scope") or (
            i == "PK-CLI-052" and p == "7"
        ):
            if p == "2":
                p = "1" if ids[i] in (
                    "ontology", "repository-storage", "content-kinds"
                ) else "2"
            if p not in out:
                out.append(p)
    return out


def area(i):
    """Journeys and existing unit test directories of the last row."""
    text = " ".join(r[2] for r in rows[i])
    j = []
    for m in re.findall(r"\b([a-z-]+/J\d+)", text):
        if m not in j:
            j.append(m)
    d = []
    for m in re.findall(r"tests/unit/[a-z_]+", text):
        if os.path.isdir(m) and m not in d:
            d.append(m)
    parts = []
    if j:
        parts.append("journey " + ", ".join(j[:3]))
    if d:
        parts.append(", ".join(f"`{x}/`" for x in d[:2]))
    if not parts:
        parts.append(f"`tests/acceptance/{ACC_DIR[ids[i]]}/`")
    return "; ".join(parts)


def record(i):
    ph = phases(i)
    status, qual, note = O.get(i, (S, "", ""))
    shown = f"{status}: {qual}" if qual else status
    report = "; ".join(dict.fromkeys(V[p] for p in ph)) or "—"
    ev = [x for x in (note, report, area(i)) if x and x != "—"]
    return (i, f"`{ids[i]}@v1`",
            ", ".join("P" + p for p in ph) or "—", shown, "; ".join(ev),
            status, note or report)


recs = [record(i) for i in order]
for d in DOC:
    base = d[3].split(" (")[0] if d[3].startswith(DH) else d[3]
    shown = d[3].replace(" (", ": ").rstrip(")") if d[3] != base else d[3]
    recs.append((d[0], f"`docs/v1` {d[1]}", d[2], shown, d[4], base,
                 d[4]))
assert len(recs) == 493

PLATFORM = {
    "PK-CLI-016", "PK-CLI-017", "PK-CLI-018", "PK-CLI-019", "PK-CLI-020",
    "PK-CLI-045", "PK-CLI-046", "PK-CLI-047", "PK-PERF-001",
    "PK-PERF-002", "PK-PERF-003", "PK-PERF-004", "PK-REL-001",
    "PK-REL-002", "PK-REL-003", "PK-ARCH-001",
}


def matrix(r):
    i, spec = r[0], r[1]
    if i in PLATFORM:
        return "platform"
    if "ontology" in spec or i == "PK-TEST-002":
        return "ontology"
    if "security" in spec or i == "PK-TEST-007":
        return "security"
    if "access-control" in spec or i == "PK-TEST-006":
        return "access-control"
    if "inheritance" in spec or i == "PK-TEST-003":
        return "inheritance"
    return "contract"


STAT = [S, SI, PS, D8, DH, SX, NA]
by_m = collections.defaultdict(collections.Counter)
by_s = collections.defaultdict(collections.Counter)
tot = collections.Counter()
for r in recs:
    by_m[matrix(r)][r[5]] += 1
    by_s[r[1]][r[5]] += 1
    tot[r[5]] += 1
assert sum(tot.values()) == 493


def wrap(s):
    return "\n".join(textwrap.wrap(s, 78, break_long_words=False,
                                   break_on_hyphens=False))


def table(head, body):
    out = ["| " + " | ".join(head) + " |",
           "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(x) for x in b) + " |" for b in body]
    return "\n".join(out)


out = []
out.append("# PK1-P8 — conformance matrix\n")
out.append(open(
    "/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/"
    "scratchpad/matrix-head.md").read().rstrip() + "\n")
out.append("## 2. Counts\n")
out.append("### By status\n")
out.append(table(["Status", "Rows"],
                 [(s, tot[s]) for s in STAT] + [("**Total**", 493)]))
out.append("\n### By specification\n")
specs = [f"`{s}@v1`" for s in SPEC_ORDER] + [
    "`docs/v1` architecture", "`docs/v1` verification",
    "`docs/v1` release"]
short = ["sat.", "interim", "partial", "P8 WP", "P9/P10/host",
         "inconsist.", "n/a"]
out.append(table(
    ["Source", "Rows"] + short,
    [[sp, sum(by_s[sp].values())] + [by_s[sp][s] for s in STAT]
     for sp in specs]
    + [["**Total**", 493] + [tot[s] for s in STAT]]))
out.append("\n## 3. Summaries per matrix\n")
out.append(open(
    "/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/"
    "scratchpad/matrix-mid.md").read().rstrip() + "\n")
ms = ["contract", "ontology", "security", "access-control", "inheritance",
      "platform"]
out.append(table(
    ["Matrix", "Rows"] + short,
    [[m, sum(by_m[m].values())] + [by_m[m][s] for s in STAT] for m in ms]
    + [["**Total**", 493] + [tot[s] for s in STAT]]))
out.append("")
out.append(open(
    "/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/"
    "scratchpad/matrix-doc.md").read().rstrip() + "\n")
out.append("## 4. Rows that are not \"satisfied\"\n")
out.append(table(
    ["ID", "Matrix", "Status", "Basis"],
    [(r[0], matrix(r), r[3], r[6]) for r in recs if r[5] not in (S,)]))
out.append("\n## 5. All rows\n")
groups = collections.OrderedDict()
for r in recs:
    groups.setdefault(r[1], []).append(r)
for g, rs in groups.items():
    out.append(f"### {g} ({len(rs)} rows)\n")
    out.append(table(
        ["ID", "Specification", "Delivered by", "Status", "Evidence"],
        [r[:5] for r in rs]))
    out.append("")
open("dev-notes/cycles/PK1-P8/conformance-matrix.md", "w").write(
    "\n".join(out).rstrip() + "\n")
print(dict(tot))
for m in ms:
    print(m, sum(by_m[m].values()), dict(by_m[m]))
for sp in specs:
    print(sp, sum(by_s[sp].values()), dict(by_s[sp]))
