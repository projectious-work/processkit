"""Generate dev-notes/cycles/PK1-P8/conformance-matrix.md.

Run it from anywhere: it reads the text fragments from its own
directory and the specifications and traceability matrices from the
worktree that contains it.

    python3 dev-notes/cycles/PK1-P8/matrix-generator/\
p8-conformance-matrix-generator.py [--check]

With `--check` it writes nothing and exits 1 when the committed matrix
differs from the generated text.

Statuses come from the verification records. A row without an entry in
the override table has the status of the last verifier statement of the
phase that delivers it ("satisfied" in the per-phase traceability
matrices and verification reports). The override table is the hand-made
part; every entry cites its record. The entries follow the section
"Matrix corrections" of PK1-P8 `verification-1.md` (38 status changes,
23 evidence corrections, 75 PK1-P5 evidence pointers), of PK1-P8
`verification-2.md` (six rows), and the row classifications of
verification round 3 (PK1-P5 `verification-3.md`, "Counts"; PK1-P8
`verification-3.md`, "Matrix rows whose status should change"). Rows
whose code changed after round 3 because round 3 classified them not
satisfied are "corrected, closure not independently verified"; no
verification round is left. Owner decisions of `baseline.md` section 5
(2026-11-14 and 2026-11-15) are cited where they resolve a row.
"""

import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
os.chdir(ROOT)
OUT = "dev-notes/cycles/PK1-P8/conformance-matrix.md"
CHECK = sys.argv[1:] == ["--check"]
assert sys.argv[1:] in ([], ["--check"]), sys.argv[1:]

# The commits that PK1-P8 verification rounds 1, 2, and 3 judged. The
# statuses of the verifier are statements about these commits. Round 3
# (PK1-P5 and PK1-P8 parts) ran at 0aa6f25c, whose code is that of
# 9b453f70.
VERIFIED = "c147aa87"
VERIFIED2 = "ef6b43a4"
VERIFIED3 = "0aa6f25c"
# The commit whose product code the matrix describes: the merge of the
# corrections after verification round 3 (X-01 to X-04, merged with
# a89f03f7; V3-01 to V3-07, merged with c85ae610). Later commits of the
# branch change records only.
DESCRIBED = "c85ae610"
# Who closes a row whose correction after the last verification round
# no verifier has checked.
NOROUND = ("PK1-P9: the release candidates are verified again; no "
           "further verification round of PK1-P8 is authorized")
P8V2 = "P8 verification-2"
P8V3 = "P8 verification-3"
P5V3 = "P5 verification-3"
OWN14 = "owner decision of 2026-11-14, baseline section 5"
OWN15 = "owner decision of 2026-11-15, baseline section 5"
TOTAL = 496


def fragment(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as handle:
        return handle.read().rstrip() + "\n"


SPEC_ORDER = [
    "ontology", "repository-storage", "content-kinds", "cli",
    "mcp-context-serving", "inheritance", "access-control", "security",
    "v0-migration",
]
ids = {}
order = []
for slug in SPEC_ORDER:
    t = open(f"spec/{slug}/v1/requirements.md", encoding="utf-8").read()
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    found = re.findall(r"^- \*\*(PK-[A-Z]+-\d+):\*\*", t, flags=re.M)
    for i in found:
        assert i not in ids, i
        ids[i] = slug
        order.append(i)
assert len(ids) == 474, len(ids)

# The non-normative IDs of docs/v1 that no specification defines.
docs_ids = set()
for name in sorted(os.listdir("docs/v1")):
    if name.endswith(".md"):
        t = open(os.path.join("docs/v1", name), encoding="utf-8").read()
        t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
        docs_ids.update(
            re.findall(r"^- \*\*(PK-[A-Z]+-\d+):\*\*", t, flags=re.M))
docs_only = sorted(docs_ids - set(ids))
assert len(docs_only) == 22, docs_only

rows = collections.defaultdict(list)
for p in "23457":
    path = f"dev-notes/cycles/PK1-P{p}/traceability.md"
    for line in open(path, encoding="utf-8"):
        if not line.startswith("| PK-"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 6:
            rows[c[0]].append((p, c[3], c[-1]))
assert set(rows) == set(ids)

S = "satisfied"
SI = "satisfied under an interim reading"
CO = "corrected, closure not independently verified"
PS = "partially satisfied"
BO = "blocked by an owner decision"
DH = "deferred to host, P9, or P10"
SX = "specification inconsistency"
NA = "not applicable"
STAT = [S, SI, CO, PS, BO, DH, SX, NA]
SHORT = ["sat.", "interim", "corrected", "partial", "blocked",
         "deferred", "inconsist.", "n/a"]

P8V = "P8 verification-1"

V = {
    "1": "P2 verification-2, verification-closure",
    "2": "P2 verification-2, verification-closure",
    "3": "P3 verification-2",
    "4": "P4 verification-2",
    "5": "P5 verification-3",
    "7": "P7 verification-2",
}

# Who closes a row, by status, unless the entry names someone.
OWNER_READING = "owner: accepts the reading or schedules the `@v2` change"
CLOSER = {
    S: "—",
    SI: OWNER_READING,
    CO: NOROUND,
    BO: "owner",
    SX: "owner: the proposed `@v2` change (baseline section 5)",
    NA: "—",
}

# ID -> (status, qualifier, note, closer)
OVERRIDES = {}


def put(status, qualifier, note, *names, closer=None):
    for n in names:
        assert n in ids, n
        assert n not in OVERRIDES, n
        OVERRIDES[n] = (status, qualifier, note, closer)


put(NA, "", "optional; no semantic-web projection ships in v1 "
    "(P2 traceability)", "PK-MODEL-031")
put(NA, "", "review criterion, nothing to build (P2 traceability)",
    "PK-MODEL-042")

# --- specification inconsistencies ---------------------------------
put(SX, "IL1-04 (OD-06)", "implemented as any state of the process; "
    "P2 verification-2", "PK-PROC-012")
put(SX, "D-06 (OD-07)", "rule skipped for amending Standards; "
    "P2 verification-2", "PK-CONT-021")
put(SX, "revision scope (OD-03)", "item-set-wide flag against "
    "`revision.schema.json`; P2 verification-2", "PK-STORE-062")
put(SX, "V-03 (OD-19)", "frozen `outputSchema` cannot be resolved by a "
    "validating client; blocks release journey 5; P3 verification-2. "
    "OD-19 decided (" + OWN14 + "): `mcp-context-serving@v2` gives tools "
    "a self-contained output schema; release journey 5 waits for that "
    "version", "PK-PROD-004",
    closer="implementation track: `mcp-context-serving@v2` frozen and "
    "implemented (OD-19; roadmap proposal PK1-P13)")
put(SX, "V-05 (OD-20)", "fallback briefing can exceed the budget; "
    "P3 verification-2", "PK-MCP-011")
put(SX, "number preservation (OD-47)", "RFC 8785 cannot hold every "
    "number; P7 verification-2", "PK-MIG-016")
put(SX, "V-08 (OD-55)", "a proxy rejection falls through the chain; the "
    "contract behaviour is restored (`36b73c8b`); unchanged in " + P5V3,
    "PK-ACC-039")

# --- blocked by an owner decision (plan amendment F5) ---------------
put(BO, "OD-60", "second half of P2 R-03: `apply` binds a `-f` source "
    "outside the repository by its absolute path; FU-02 is not "
    "contract-neutral (P8 implementation log section 3)", "PK-CLI-012",
    closer="owner: OD-60 (a correction, or `cli@v2`)")
put(BO, "OD-93", "reference host: PK1-P9 (A8-03, " + OWN14 + "); "
    "development host: met in the steady state, not met for two seconds "
    "after a change of the working copy (`performance.md` sections 1 "
    "and 5.7; OD-93)", "PK-PERF-002",
    closer="owner: OD-93; host: the measurement on the reference host "
    "(PK1-P9, A8-03)")
put(BO, "OD-40, OD-78, OD-90", "W-01 (round 2, blocking) closed in " +
    P5V3 + " by reproduction (the original attack and ten variants); "
    "no new disclosure found. The row depends on the residuals that the "
    "owner has not accepted: N-17 and N-34 (OD-40), OD-78, OD-90",
    "PK-PROD-011", "PK-ACC-023",
    closer="owner: OD-40, OD-78, OD-90 (accept the residuals, or "
    "`access-control@v2`)")
put(BO, "OD-69 (A8-09)", "no migration statement for the step from the "
    "v1 alpha line is decided; the draft notes mark it open (\"Relative "
    "to the v1 alpha line\")", "PK-COMPAT-002",
    closer="owner: OD-69")

# --- deferred by an owner decision ----------------------------------
put(DH, "PK1-P9 on the reference host (A8-03)", "A8-03 decided (" +
    OWN14 + "): the reference host stays the one in "
    "`performance.method`, its measurement is PK1-P9 work; development "
    "host: met (`performance.md` section 1)", "PK-PERF-001",
    closer="host: PK1-P9, the measurement on the reference host")
put(DH, "PK1-P9 on the reference host (A8-03)", "A8-03 decided (" +
    OWN14 + "); nothing measured on the reference host or recorded in "
    "release evidence (`performance.md`)", "PK-PERF-004",
    closer="host: PK1-P9, the measurement on the reference host and its "
    "release evidence")
put(DH, "P10 (signing, A8-02)", "A8-02 decided (" + OWN14 + "): releases "
    "are signed as `security@v1` requires (Sigstore keyless, release "
    "workflow identity), no exception for an unsigned beta; signing is "
    "PK1-P10 work on the host. Nothing is signed yet; build record "
    "`signatures.present: false`; deferred with recorded authority in " +
    P5V3, "PK-SEC-010", "PK-SEC-030",
    closer="host: PK1-P10, the release workflow identity and the "
    "signatures (A8-02)")

# --- corrected after verification round 3, not verified -------------
put(CO, "X-01", "V-01 fixed in round 2 and closed in " + P5V3 + "; " +
    P5V3 + " classifies the row partially satisfied: two lists of one "
    "CA whose issuer names are canonically equal passed the start-up "
    "guard, and a revocation in the second list was ignored (X-01, "
    "minor). Corrected after that round (`5373927e`; implementation log "
    "section 12): names are compared in the canonical form of OpenSSL, "
    "and such a second list refuses the start (`access.file-unusable`)",
    "PK-ACC-014")
put(CO, "X-02", "interim reading E-03 (P5) for the issuer's trust store "
    "stays (OD-37). " + P5V3 + " classifies the row partially satisfied: "
    "a valid token with more than 1024 groups was rejected as "
    "`invalid-token`, a bound the contract does not state (X-02, minor). "
    "Corrected after that round (`32eff168`; implementation log section "
    "12): the bound is kept, documented, and logged with the cause "
    "`too-many-groups`; the bound was accepted as beta behaviour (OD-101, "
    + OWN15 + ")", "PK-ACC-036")
put(CO, "X-01, X-03", "W-03 (delta lists) closed in " + P5V3 + " by "
    "refusal (OD-77 open); " + P5V3 + " classifies the row partially "
    "satisfied for X-01 (a revoked certificate passed) and X-03 (an "
    "intermediate CA alone in a bundle anchored nothing, without a "
    "warning). Corrected after that round (`5373927e`, `d8bca17c`; "
    "implementation log section 12): canonical name comparison; a "
    "bundle without a self-signed certificate refuses the start "
    "(`access.file-unusable`), accepted as beta behaviour (OD-102, " +
    OWN15 + ")", "PK-ACC-038")
put(CO, "V3-01, V3-04", "writes, the `fetch` scratch directory, and "
    "reads under a racing writer: V2-01 closed in " + P8V3 + " (99,564 "
    "swept runs, 7,200 racing runs, 12,900 MCP stdio calls, no outside "
    "descriptor). The remaining window of OD-99 (checks by path and "
    "serving stamps; links inside their boundary; the root opened by "
    "path; Git reading the working tree) was accepted for the beta "
    "(OD-99, " + OWN14 + "). " + P8V3 + " classifies the row partially "
    "satisfied: an `apply -f` input inside the repository was read "
    "through a link out of it (V3-01), and a FIFO lock gave "
    "`cli.io-error` (V3-04). Corrected after that round (`7e5c0f6a`, "
    "`7a38d090`; implementation log section 13). The macOS window of "
    "`fetch` is open (OD-96)", "PK-STORE-013",
    closer=NOROUND + "; host: OD-96 (macOS)")
put(CO, "V3-06", "real-signal tests `tests/unit/cli/test_real_signals.py` "
    "(`52cbcb87`); the listing of references (V2-02, OD-95) closed in " +
    P8V3 + ". " + P8V3 + " classifies the row partially satisfied: a "
    "signal as `git ls-tree` ended let `fetch` write its cache and end "
    "`succeeded`, and a signal during the final Git call of `fetch`, "
    "`format`, or `lock` was dropped (V3-06). Corrected after that round "
    "(`dca38f18`, `f662269e`; implementation log section 13); a signal "
    "during the start of the interpreter remains (FU-03, OD-87)",
    "PK-CLI-029")

# --- partially satisfied, each with the one who closes it -----------
PLATFORMS = ("the beta may name the missing platforms as a recorded "
             "exception (OD-75, A8-06, " + OWN14 + ")")
put(PS, "Linux arm64 done", "`artifact-verification.md` section 2; "
    "x86_64 Linux and macOS not run; " + PLATFORMS, "PK-CLI-016",
    "PK-CLI-018",
    closer="host: x86_64 Linux and macOS (WP8-10)")
put(PS, "CPython 3.12, 3.13, 3.14 on Linux arm64", "`artifact-"
    "verification.md` section 2; other targets not run; " + PLATFORMS,
    "PK-CLI-045",
    closer="host: the other targets (WP8-10)")
put(PS, "request-rate model decided (OD-71)", "OD-71 decided (" + OWN14 +
    "): each of the 50 principals sends one request per second, stated "
    "by `mcp-context-serving@v2`; the reference host stays the one in "
    "`performance.method` (A8-03). Development host, request-rate "
    "reading: cached p95 23.8 ms, uncached 30.2 ms, both met; literal "
    "closed loop: cached p95 469 ms (`performance.md` section 1; raw "
    "`http-literal-up2.json`). " + P5V3 + ": W-02 closed, memory "
    "bounded. Open until `mcp-context-serving@v2` is implemented and "
    "measured", "PK-PERF-003",
    closer="implementation track: `mcp-context-serving@v2` (OD-71; "
    "roadmap proposal PK1-P13); then the measurement on the reference "
    "host (PK1-P9)")
put(PS, "", "artifact half shown on Linux arm64 with a `PATH` of `git` "
    "and `openssl` and an empty home directory (`artifact-"
    "verification.md`; `DEFERRED-part2.md`). A first-use run with a "
    "read-only home directory passed at `ef6b43a4` on CPython 3.12 "
    "(base install), 3.13 and 3.14 (base and extra `server` each); run "
    "by the integration owner, not by a verifier. The other targets "
    "are open", "PK-CLI-017",
    closer="host: the other targets (WP8-10)")

# --- interim readings ----------------------------------------------
put(SI, "E-01 (P2)", "", "PK-CONT-020")
put(SI, "E-02 (P2)", "", "PK-CLI-002")
put(SI, "N-03 (P2)", "", "PK-STORE-045", "PK-STORE-046")
put(SI, "D-06 (P2)", "", "PK-STD-006")
put(SI, "OD-04 (nested repository target, P2 R-04)", "R-04 re-verified "
    "in " + P8V + ": `storage.undeclared-path`, category `usage`, "
    "exit 2", "PK-STORE-001")
put(SI, "OD-05", "FU-10 (P7 R-02 as changed) re-verified in " + P8V,
    "PK-CLI-036")
put(SI, "hostile values (P2)", "", "PK-SEC-021")
put(SI, "D5-05 (OD-54)", "idle timeout until the first byte, header "
    "timeout from it (plan review finding 19)", "PK-SEC-025")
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
put(SI, "the R-01 reading of the P4 implementation log (OD-89); store "
    "versus follow, F-02 (P4)", "P4 R-01 (`942e3d11`) re-verified in " +
    P8V, "PK-INH-041")
put(SI, "store versus follow, F-02 (P4)", "", "PK-INH-046")
put(SI, "O-2 (P4)", "", "PK-INH-033")
put(SI, "N-09 after a mismatch (P4)", "", "PK-INH-004")
put(SI, "O-4 (P4)", "", "PK-INH-045", "PK-MCP-089")
put(SI, "N-17 (P5)", "", "PK-ACC-024")
put(SI, "N-38 (OD-62)", "V-05 fixed in round 2; P5 plan amendments, "
    "\"Open for the owner\"", "PK-ACC-026", "PK-ACC-053")
put(SI, "E-01, E-06 (P7)", "", "PK-MIG-019")
put(SI, "E-01 (P7)", "", "PK-MIG-023")
put(SI, "E-02 (P7)", "", "PK-MIG-010")
put(SI, "E-02, E-05 (P7)", "", "PK-MIG-011")
put(SI, "E-03 (P7)", "", "PK-MIG-025")
put(SI, "E-04 (P7)", "", "PK-MIG-022")
put(SI, "one dry run, N-01 (P7)", "", "PK-MIG-018")

# --- satisfied, with the evidence the verification names ------------
put(S, "", "P2 R-03 `format` half re-verified in " + P8V +
    " (`cli.plan-stale` on `processkit.toml`)", "PK-CLI-013")
put(S, "", "P2 R-02 re-verified in " + P8V + " (closure verified)",
    "PK-OUT-001", "PK-CLI-055")
V106 = ("P2 R-02 re-verified in " + P8V + "; the minor finding V1-06 (an "
        "internal error under a racing swap) was corrected twice "
        "(implementation log sections 9 and 10) and verified in " + P8V2 +
        ": no internal error in 2,250 racing runs over five commands on "
        "three interpreters, nor in 900 `fetch` runs; OD-100 corrected "
        "after that round (`8a6ef554`) and closed in " + P8V3 + ": no "
        "exit 5 in 3,000 racing runs on three interpreters")
put(S, "", V106 + ". " + P8V3 + " records the minor finding V3-05, a "
    "pre-existing false success (exit 0) when the root's "
    "`processkit.toml` vanished after root selection; corrected after "
    "that round (`54d13c3d`, `cli.root-not-found`; not verified)",
    "PK-CLI-027")
put(S, "", V106 + "; satisfied for the PK1-P8 part in " + P8V3,
    "PK-SEC-004")
put(S, "", P8V3 + ": the minor finding V3-05 (a non-`init` command "
    "ended `succeeded`, exit 0, with no diagnostic when the selected "
    "root's `processkit.toml` vanished after root selection); corrected "
    "after that round (`54d13c3d`; implementation log section 13): "
    "`cli.root-not-found`, exit 3; not verified", "PK-CLI-008")
put(S, "", "gates `lock-check`, `immutable-inputs`, `dependency-"
    "record`, `license-review`, and `locked-digests` (V1-09, attacked "
    "in " + P8V2 + "); V2-03 (a digest of another version passed) "
    "corrected after round 2 (`7ce31611`) and closed in " + P8V3 + " "
    "against the real index; " + P8V3 + ": satisfied with the minor "
    "finding V3-07 (a duplicated pin kept a false digest out of the "
    "check), corrected after that round (`b8df433c`, not verified)",
    "PK-SEC-011")
put(S, "", P5V3 + ": satisfied; the minor finding X-03 (an intermediate "
    "CA alone in a bundle started without a warning) names this row; "
    "corrected after that round (`d8bca17c`, the start is refused with "
    "`access.file-unusable`; not verified), accepted as beta behaviour "
    "(OD-102, " + OWN15 + ")", "PK-ACC-050")
put(S, "", "not a row of WP8-01 (plan review finding 4)",
    "PK-STORE-030")
put(S, "", "lock half closed in P4 (P4 verification-1 section 6)",
    "PK-MCP-047")
put(S, "", "contract behaviour restored (`36b73c8b`)", "PK-ACC-012",
    "PK-ACC-035", "PK-ACC-037")
put(S, "", "V-06 fixed in round 2", "PK-OUT-008", "PK-SEC-022")
put(S, "draft notes; the release commit finalizes", "`release-notes/"
    "v1.0.0-beta.1.md` \"Tested platforms\" equals `artifact-"
    "verification.md`; " + P8V, "PK-CLI-046")
put(S, "", "one pure wheel, no Windows artifact; the notes state it; " +
    P8V, "PK-CLI-047")
put(S, "", "`version -o json` of the installed wheel reports the built "
    "commit as `sourceCommit`; the build record binds commit and tree; "
    + P8V + "; the deferral authorization is pending (OD-12) and the "
    "provenance after a squash merge is open (OD-70)", "PK-OUT-005")
put(S, "", "gate `security-policy`; `SECURITY.md`; " + P8V,
    "PK-SEC-012")
put(S, "", "gate `lock-check` fails on a changed specifier; " + P8V +
    ". The finding V1-09 is filed on PK-SEC-011 only; its correction "
    "added the gate `locked-digests` and left `lock-check` and the "
    "dependency record unchanged, so the verifier's status stands",
    "PK-SEC-031")
put(S, "draft notes", "notes \"Breaking changes\" and \"Relative to "
    "v0.x\"; " + P8V + "; `migrate` seam", "PK-COMPAT-004")
put(S, "draft notes", "the notes classify every change as breaking; " +
    P8V, "PK-COMPAT-005")
put(S, "", "release-file half shown: `processkit/_data/ontology-"
    "registry.json` in the wheel, gate `artifact-content`; " + P8V,
    "PK-MODEL-001", "PK-MODEL-005")

# --- deferred to the host ------------------------------------------
put(DH, "host (WP8-10)", "needs macOS or a case-insensitive "
    "filesystem; not run", "PK-CLI-019",
    closer="host: WP8-10; the beta names the missing platforms as a "
    "recorded exception (OD-75, A8-06)")
put(DH, "host (WP8-10)", "needs black-box runs on macOS (signals, "
    "terminal, file locking, file replacement); not run", "PK-CLI-020",
    closer="host: WP8-10; the beta names the missing platforms as a "
    "recorded exception (OD-75, A8-06)")

# docs/v1 rows: (ID, group, delivered by, status, qualifier, evidence,
# closer)
DOC = [
    ("PK-PROD-002", "product", "P1, P8", S, "",
     "the wheel holds `processkit/` only (ontology, schemas, "
     "templates, validation, serving) and no governance content; gate "
     "`artifact-content`; " + P8V + ", release build", None),
    ("PK-PROD-013", "product", "—", BO, "OD-58",
     "dogfooding not done (P6 dev note); OD-68, A8-11",
     "owner: OD-58 (go-ahead, or split the dogfooding out of PK1-P6)"),
    ("PK-PROD-024", "product", "P1 to P7", S, "",
     "inspection in " + P8V + ": dependencies `jsonschema`, `pyyaml` "
     "(with the extra `cryptography`, `h11`, `pyjwt`); no model "
     "runtime, no agent loop", None),
    ("PK-ARCH-001", "architecture", "P2", S, "",
     "classified in " + P8V + ": `requires-python >=3.12`, only Python "
     "in the package", None),
    ("PK-ARCH-002", "architecture", "P2, P7", S, "weak evidence",
     "classified in " + P8V + ": no file of `src/processkit` is "
     "byte-identical to a Python file under `archive/`; nothing "
     "stronger was checked", None),
    ("PK-ARCH-010", "architecture", "P2, P3, P5", S, "",
     "`tests/unit/test_architecture.py`; P2 verification-1, risks "
     "item 6; P3 verification-1, architecture checks; " + V["5"], None),
    ("PK-ARCH-011", "architecture", "P2, P3, P4, P5", S, "",
     "`tests/unit/test_architecture.py`; P2 verification-1, risks "
     "item 6; " + V["5"], None),
    ("PK-ARCH-012", "architecture", "P1", S, "", "packaged schemas equal "
     "the frozen ones; P2 verification-1, risks item 6", None),
    ("PK-ARCH-013", "architecture", "P1", S, "", "`tools/generate.py "
     "--check`; P2 verification-1, risks item 6; the gate `spec-freeze` "
     "compares each frozen version with the tree of its tag (V1-08, "
     "attacked in " + P8V2 + "); a tag moved in the local repository "
     "is not detected (OD-98)", None),
    ("PK-ARCH-014", "architecture", "P4", S, "",
     "classified in " + P8V + ": the cache under `.processkit/` is "
     "rebuilt by `fetch`; ADR 0003", None),
    ("PK-ARCH-015", "architecture", "P2", S, "",
     "classified in " + P8V + ": the journeys run in a clean "
     "environment without any other product", None),
    ("PK-TEST-001", "verification", "P1, P8", S, "",
     "fixtures for every published schema (`f6d534d5`, "
     "`tests/unit/generator/test_schema_fixtures.py`, passes); " + P8V,
     None),
    ("PK-TEST-002", "verification", "P1", S, "",
     "classified in " + P8V + ": ontology generator and registry tests "
     "in `tests/unit/ontology/`", None),
    ("PK-TEST-003", "verification", "P4", S, "", "P4 verification-1 "
     "section 5 (matrix observed black-box)", None),
    ("PK-TEST-004", "verification", "P3", S, "", "P3 verification-2, "
     "regression probes (determinism, cache)", None),
    ("PK-TEST-005", "verification", "P3", S, "", "P3 verification-2 (CLI "
     "parity, 27 combinations); discovery against published schemas",
     None),
    ("PK-TEST-006", "verification", "P5", CO, "X-01, X-03",
     "negative matrix in the P5 dev note; the cases of V-01 to V-03 and "
     "of round 2 were added with the corrections and their findings "
     "closed in " + P5V3 + "; the permanent negative tests for X-01 and "
     "X-03 were added after that round (`5373927e`, `d8bca17c`; "
     "implementation log section 12), not verified", None),
    ("PK-TEST-007", "verification", "P2, P3", S, "", "P2 verification-2 "
     "(hostile values, links); P3 verification-1 (hostile arguments)",
     None),
    ("PK-TEST-008", "verification", "P2", S, "",
     "classified in " + P8V + ": temporary repositories and "
     "`clean_env` in both suites", None),
    ("PK-REL-001", "release", "P8", PS,
     "clean-tree build, checksums, and SBOM shown; tag and signatures "
     "PK1-P10 work (A8-02, decided 2026-11-14)", P8V +
     ", release build",
     "host: PK1-P10, the tag and the signatures (A8-02)"),
    ("PK-REL-002", "release", "P8", PS,
     "mechanism shown on Linux arm64 for a development candidate",
     "`artifact-verification.md`; " + P8V + ", artifact verification; "
     "the release candidates are PK1-P9",
     "integration owner: the artifact run on the final candidate; "
     "PK1-P9 with the host: the candidates on every target"),
    ("PK-REL-003", "release", "—", DH, "P10 (owner)",
     "applies once a tag is published",
     "owner: PK1-P10, with the first published tag"),
]
assert sorted(d[0] for d in DOC) == docs_only, (
    sorted(set(docs_only) ^ {d[0] for d in DOC}))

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
    """Journeys and existing unit test directories of the row."""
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


def show(status, qual, p5):
    # Since verification round 3 no row carries the OD-76 qualifier; p5
    # only feeds the counts of rows delivered by PK1-P5.
    del p5
    if status == CO:
        assert qual, "a corrected row names its findings"
        return (f"corrected ({qual}), closure not independently verified "
                f"(no verification round left)")
    if status == DH:
        return f"deferred to {qual}"
    return f"{status}: {qual}" if qual else status


Rec = collections.namedtuple(
    "Rec", "id spec delivered shown evidence status basis closer p5")


def record(i):
    ph = phases(i)
    status, qual, note, closer = OVERRIDES.get(i, (S, "", "", None))
    p5 = "5" in ph
    report = "; ".join(dict.fromkeys(V[p] for p in ph)) or "—"
    ev = [x for x in (note, report, area(i)) if x and x != "—"]
    return Rec(i, f"`{ids[i]}@v1`",
               ", ".join("P" + p for p in ph) or "—",
               show(status, qual, p5), "; ".join(ev), status,
               note or report, closer or CLOSER.get(status), p5)


recs = [record(i) for i in order]
for i, group, delivered, status, qual, evidence, closer in DOC:
    p5 = "P5" in delivered.split(", ")
    recs.append(Rec(i, f"`docs/v1` {group}", delivered,
                    show(status, qual, p5), evidence, status, evidence,
                    closer or CLOSER.get(status), p5))

# --- checks ----------------------------------------------------------
assert len(recs) == TOTAL, len(recs)
assert len({r.id for r in recs}) == TOTAL
assert {r.id for r in recs} == set(ids) | set(docs_only)
for r in recs:
    assert r.status in STAT, r
    assert r.evidence, r.id
    if r.status != S or r.p5:
        assert r.closer and (r.closer != "—" or r.status == NA
                             or r.status == S), r.id
    if r.status == PS:
        assert r.closer.split(":")[0] in (
            "implementation track", "host", "integration owner", "owner"
        ), r.id
    assert "not merged here" not in r.evidence, r.id
    assert "verification-1 (round 1" not in r.evidence, r.id
P5_NAMED = 94
assert sum(r.p5 for r in recs) == P5_NAMED, sum(r.p5 for r in recs)

PLATFORM = {
    "PK-CLI-016", "PK-CLI-017", "PK-CLI-018", "PK-CLI-019", "PK-CLI-020",
    "PK-CLI-045", "PK-CLI-046", "PK-CLI-047", "PK-PERF-001",
    "PK-PERF-002", "PK-PERF-003", "PK-PERF-004", "PK-REL-001",
    "PK-REL-002", "PK-REL-003", "PK-ARCH-001",
}


def matrix(r):
    if r.id in PLATFORM:
        return "platform"
    if "ontology" in r.spec or r.id == "PK-TEST-002":
        return "ontology"
    if "security" in r.spec or r.id == "PK-TEST-007":
        return "security"
    if "access-control" in r.spec or r.id == "PK-TEST-006":
        return "access-control"
    if "inheritance" in r.spec or r.id == "PK-TEST-003":
        return "inheritance"
    return "contract"


by_m = collections.defaultdict(collections.Counter)
by_s = collections.defaultdict(collections.Counter)
q_m = collections.Counter()
q_s = collections.Counter()
q_t = collections.Counter()
tot = collections.Counter()
for r in recs:
    by_m[matrix(r)][r.status] += 1
    by_s[r.spec][r.status] += 1
    tot[r.status] += 1
    if r.p5:
        q_m[matrix(r)] += 1
        q_s[r.spec] += 1
        q_t[r.status] += 1
assert sum(tot.values()) == TOTAL


def table(head, body):
    out = ["| " + " | ".join(head) + " |",
           "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(x) for x in b) + " |" for b in body]
    return "\n".join(out)


def para(text):
    """Wrap one paragraph at 78 columns."""
    words, lines, line = text.split(), [], ""
    for w in words:
        if line and len(line) + 1 + len(w) > 78:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}" if line else w
    lines.append(line)
    return "\n".join(lines)


specs = [f"`{s}@v1`" for s in SPEC_ORDER] + [
    "`docs/v1` product", "`docs/v1` architecture",
    "`docs/v1` verification", "`docs/v1` release"]
assert set(by_s) == set(specs)
ms = ["contract", "ontology", "security", "access-control", "inheritance",
      "platform"]
assert set(by_m) == set(ms)

# Numbers that the fragment matrix-doc.md states in prose.
assert by_m["contract"][SI] == 22 and by_m["contract"][SX] == 6
assert by_m["contract"][CO] == 2 and by_m["security"][CO] == 0
assert by_m["security"][SI] == 3
assert sum(by_m["access-control"].values()) == 46 == q_m["access-control"]
assert by_m["access-control"][SI] == 5 and by_m["access-control"][CO] == 4
assert by_m["inheritance"][SI] == 10
# Rows corrected after round 3: four of the PK1-P5 part (X-01 to X-03),
# two of the PK1-P8 part (V3-01, V3-04, V3-06).
P5_CO = 4
assert q_t[CO] == P5_CO and tot[CO] - P5_CO == 2
assert tot[PS] == 7

out = []
out.append("# PK1-P8 — conformance matrix\n")
out.append(fragment("matrix-head.md").replace("@VERIFIED@", VERIFIED)
           .replace("@VERIFIED2@", VERIFIED2)
           .replace("@VERIFIED3@", VERIFIED3)
           .replace("@DESCRIBED@", DESCRIBED))
out.append(para(
    f"Bottom line: of {TOTAL} rows, {tot[S]} are satisfied, {tot[SI]} "
    f"are satisfied under an interim reading that waits for the owner, "
    f"{tot[CO]} are corrected after verification round 3 without an "
    f"independent verification of the correction ({P5_CO} of the PK1-P5 "
    f"part, {tot[CO] - P5_CO} of the PK1-P8 part), {tot[PS]} are "
    f"partially satisfied, {tot[BO]} are blocked by an owner decision, "
    f"{tot[DH]} are deferred to the host, to PK1-P9, or to PK1-P10, "
    f"{tot[SX]} are specification inconsistencies, and {tot[NA]} are not "
    f"applicable. {P5_NAMED} rows are delivered by PK1-P5; verification "
    f"round 3 judged them, so none carries the OD-76 qualifier any more. "
    f"Every partially satisfied row names who closes it (section 4). "
    f"No verification round is left: the rows corrected after round 3 "
    f"stay \"closure not independently verified\", and PK1-P9 verifies "
    f"the release candidates again. The beta is held for standards "
    f"delivery (#220) by the owner's decision of 2026-11-14.") + "\n")
out.append(fragment("matrix-how.md"))
out.append("## 2. Counts\n")
out.append("### By status\n")
out.append(table(
    ["Status", "Rows", "Of these delivered by PK1-P5"],
    [(s, tot[s], q_t[s]) for s in STAT]
    + [("**Total**", TOTAL, P5_NAMED)]))
out.append("\n### By specification\n")
out.append(table(
    ["Source", "Rows"] + SHORT + ["P5"],
    [[sp, sum(by_s[sp].values())] + [by_s[sp][s] for s in STAT]
     + [q_s[sp]] for sp in specs]
    + [["**Total**", TOTAL] + [tot[s] for s in STAT] + [P5_NAMED]]))
out.append("\nColumns: satisfied; satisfied under an interim reading; "
           "corrected, closure\nnot independently verified; partially "
           "satisfied; blocked by an owner\ndecision; deferred to host, "
           "P9, or P10; specification inconsistency;\nnot applicable; "
           "rows delivered by PK1-P5.\n")
out.append("## 3. Summaries per matrix\n")
out.append(fragment("matrix-mid.md"))
out.append(table(
    ["Matrix", "Rows"] + SHORT + ["P5"],
    [[m, sum(by_m[m].values())] + [by_m[m][s] for s in STAT] + [q_m[m]]
     for m in ms]
    + [["**Total**", TOTAL] + [tot[s] for s in STAT] + [P5_NAMED]]))
out.append("")
out.append(fragment("matrix-doc.md"))
out.append("## 4. Rows that are not plainly \"satisfied\"\n")
out.append(para(
    "Every row whose status is not \"satisfied\", with its basis and "
    "with the one who closes it. No row is partially satisfied "
    "without a named closer: the implementation track, the integration "
    "owner, the host, or the owner.") + "\n")
out.append(table(
    ["ID", "Matrix", "Status", "Basis", "Who closes it"],
    [(r.id, matrix(r), r.shown, r.basis, r.closer)
     for r in recs if r.status != S]))
out.append("\n### Satisfied rows delivered by PK1-P5\n")
out.append(para(
    f"These {q_t[S]} rows are \"satisfied\" in PK1-P5 verification "
    f"round 3 (`{VERIFIED3}`), the round the owner authorized on "
    f"2026-11-14 (OD-76), or in the report of another phase that "
    f"delivers them with PK1-P5. Until that round they carried the "
    f"qualifier \"PK1-P5 closure not independently verified (OD-76)\"; "
    f"round 3 closed it. PK-ACC-050 names the minor finding X-03, "
    f"corrected after the round and not verified.") + "\n")
groups = collections.OrderedDict()
for r in recs:
    if r.status == S and r.p5:
        groups.setdefault(r.spec, []).append(r.id)
out.append(table(["Source", "Rows", "IDs"],
                 [(g, len(v), ", ".join(v)) for g, v in groups.items()]))
out.append("\n## 5. All rows\n")
groups = collections.OrderedDict()
for r in recs:
    groups.setdefault(r.spec, []).append(r)
for g in specs:
    rs = groups[g]
    out.append(f"### {g} ({len(rs)} rows)\n")
    out.append(table(
        ["ID", "Specification", "Delivered by", "Status", "Evidence"],
        [(r.id, r.spec, r.delivered, r.shown, r.evidence) for r in rs]))
    out.append("")
text = "\n".join(out).rstrip() + "\n"
assert "not merged here" not in text
assert "@VERIFIED" not in text and "@DESCRIBED@" not in text
assert "(OD-76)\"" not in text.split("## 5. All rows")[1]
if CHECK:
    with open(OUT, encoding="utf-8") as handle:
        same = handle.read() == text
    print("matrix", "up to date" if same else "differs: regenerate", OUT)
    sys.exit(0 if same else 1)
with open(OUT, "w", encoding="utf-8") as handle:
    handle.write(text)

print("rows", len(recs))
print("by status", {s: tot[s] for s in STAT})
print("delivered by PK1-P5", P5_NAMED, {s: q_t[s] for s in STAT if q_t[s]})
for m in ms:
    print(m, sum(by_m[m].values()), {s: by_m[m][s] for s in STAT
                                     if by_m[m][s]})
for sp in specs:
    print(sp, sum(by_s[sp].values()), {s: by_s[sp][s] for s in STAT
                                       if by_s[sp][s]})
sys.exit(0)
