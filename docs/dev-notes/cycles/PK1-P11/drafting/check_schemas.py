"""Offline checks of the mcp-context-serving@v2 and inheritance@v2 schemas."""
import json, sys
from pathlib import Path
from jsonschema import Draft202012Validator
from jsonschema.validators import validator_for
from referencing import Registry

W = Path("/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/wt")
M = W / "spec-mcp-context-serving-v2/spec/mcp-context-serving/v2/schemas"
I = W / "spec-inheritance-v2/spec/inheritance/v2/schemas"
fails = 0
def refs(n):
    if isinstance(n, dict):
        for k, v in n.items():
            if k in ("$ref", "$dynamicRef"): yield k, v
            else: yield from refs(v)
    elif isinstance(n, list):
        for x in n: yield from refs(x)

def V(s):  # exactly the mcp SDK 2.3.0 construction
    cls = validator_for(s); cls.check_schema(s); return cls(s, registry=Registry())

def check(s, inst, ok, label):
    global fails
    errs = list(V(s).iter_errors(inst))
    good = (not errs) == ok
    if not good:
        fails += 1
        print("FAIL", label, [e.message[:160] for e in errs[:3]])
    else:
        print("ok  ", label)

for p in sorted(M.glob("*.json")) + sorted(I.glob("*.json")):
    s = json.loads(p.read_text())
    Draft202012Validator.check_schema(s)
    bad = [(k, v) for k, v in refs(s) if k == "$dynamicRef" or not v.startswith("#")]
    tag = "self-contained" if not bad else f"external refs {bad}"
    if p.name.startswith(("input-", "output-")) or p.name in ("context-result.schema.json", "list-result.schema.json", "explain-result.schema.json", "project-config.schema.json"):
        if bad: fails += 1; print("FAIL", p.name, tag); continue
        if p.name.startswith(("input-", "output-")) and s.get("type") != "object":
            fails += 1; print("FAIL", p.name, "root type not object"); continue
    print("schema", p.name, tag)

SHA = "sha256:" + "a" * 64
COMMIT = "0" * 40
prov = {"origin": {"upstream": "platform/company", "source": "https://git.example.com/company/standards.git", "commit": COMMIT, "path": "standards/secure-coding.json"},
        "overrides": [{"declaredAt": {"upstream": None, "source": None, "commit": COMMIT, "path": "x.json"}, "upstream": "platform", "name": "secure-coding",
                       "version": "1.0.0", "reason": "r", "effect": "amend", "stale": False}],
        "restricted": False, "visibility": "public"}
liststatus = {"validation": {"outcome": "valid"}, "digest": SHA, "source": {"path": "standards/x.json"}, "provenance": prov, "uncommitted": False}
fullstatus = dict(liststatus, validation={"outcome": "valid", "diagnostics": []}, references=[{"pointer": "/spec/x", "ref": "Standard/a", "resolved": True, "origin": prov["origin"]}])
entry = {"ref": {"kind": "Standard", "namespace": "root", "name": "secure-coding"}, "uri": "processkit://root/Standard/secure-coding",
         "trust": "instruction", "item": {"kind": "Standard", "metadata": {"name": "secure-coding"}}, "status": liststatus}
rev = {"commit": COMMIT, "uncommitted": False}
diag = {"code": "mcp-context-serving.exclusion-unknown-item", "severity": "warning", "category": "validation", "scope": "configuration", "message": "m", "evidence": {"item": "Standard/x"}}
def env(t, data, diags=()):
    return {"apiVersion": "mcp.processkit.projectious.work/v2", "tool": t, "revision": rev, "generation": SHA, "data": data, "diagnostics": list(diags)}
excl = {"items": [{"ref": entry["ref"], "reason": "selection"}], "pinned": {"count": 1, "reference": SHA, "listed": True}, "selection": {"count": 1, "digest": SHA}}
samples = {
 "get_context": dict(cacheKey=SHA, level=0, profileFilter=["cli"], items=[dict(entry, basis=[{"type": "always-on"}, {"type": "profile", "value": "*"}])], excluded=excl),
 "list": dict(cacheKey=SHA, items=[entry], nextCursor=None, excluded={"items": []}),
 "get": {"kind": "Standard", "metadata": {"name": "secure-coding"}, "spec": {}, "status": fullstatus},
 "explain": {"item": {"kind": "Standard", "metadata": {"name": "s"}, "status": fullstatus},
             "applicability": {"alwaysOn": True, "profiles": None, "labels": {}, "triggers": [], "withinPin": None, "withinSelection": False, "exclusionReason": "not used here"}},
 "validate": {"kind": "Standard", "outcome": "invalid"},
 "ontology": json.loads((W / "p8/src/processkit/_data/ontology-registry.json").read_text()),
}
for t, data in samples.items():
    s = json.loads((M / f"output-{t}.schema.json").read_text())
    check(s, env(t, data, [diag]), True, f"output-{t}: success result")
    check(s, dict(env(t, None, [dict(diag, severity="error", code="mcp-context-serving.invalid-argument", category="usage", scope="invocation")]), revision=None, generation=None), True, f"output-{t}: isError result, data null")
    check(s, dict(env(t, data), apiVersion="mcp.processkit.projectious.work/v1"), False, f"output-{t}: rejects v1 apiVersion")
    other = "list" if t != "list" else "get"
    check(s, dict(env(t, data), tool=other), False, f"output-{t}: rejects other tool name")
reg = samples["ontology"]
s = json.loads((M / "output-ontology.schema.json").read_text())
check(s, env("ontology", reg["concepts"][0]), True, "output-ontology: concept entry")
s = json.loads((M / "output-get_context.schema.json").read_text())
bad = json.loads(json.dumps(env("get_context", samples["get_context"])))
del bad["data"]["items"][0]["status"]["provenance"]["visibility"]
check(s, bad, False, "output-get_context: rejects provenance without visibility")
bad = json.loads(json.dumps(env("get_context", samples["get_context"])))
bad["data"]["excluded"]["selection"]["extra"] = 1
check(s, bad, False, "output-get_context: excluded.selection closed")
prov_s = json.loads((I / "provenance.schema.json").read_text())
check(prov_s, dict(prov, restricted=True, restrictedBy="company", visibility="public"), False, "provenance: restricted implies internal")
check(prov_s, dict(prov, restricted=True, restrictedBy="company", visibility="internal"), False, "provenance: restricted with class internal is rejected")
cfg = json.loads((I / "inheritance-config.schema.json").read_text())
check(cfg, {"upstream": [{"name": "company", "source": "/x", "ref": "v1.0.0", "track": "minor"}], "downstream": {"visibility": "public", "public": [], "internal": ["Standard/a"], "restricted": []}}, True, "inheritance-config: v2 keys")
check(cfg, {"upstream": [{"name": "company", "source": "/x", "ref": "v1.0.0", "track": "latest"}]}, False, "inheritance-config: bad track")
check(cfg, {"downstream": {"visibility": "secret"}}, False, "inheritance-config: bad visibility")
pc = json.loads((M / "project-config.schema.json").read_text())
check(pc, {"selection": {"profiles": ["cli"], "languages": ["python"], "exclude": [{"item": "Standard/release-notes", "reason": "No releases."}]}}, True, "project-config: selection")
check(pc, {"selection": {"exclude": [{"item": "Standard/x", "reason": ""}]}}, False, "project-config: empty reason")
check(pc, {"selection": {"exclude": [{"item": "Standard/x", "reason": "r" * 601}]}}, False, "project-config: reason over 600")
for t in ["get_context", "list", "get", "explain", "validate", "ontology"]:
    s = json.loads((M / f"input-{t}.schema.json").read_text())
    check(s, {"unknown": 1}, False, f"input-{t}: rejects unknown argument")
s = json.loads((M / "output-list.schema.json").read_text())
check(s, env("list", samples["list"], [dict(diag, scope="target", nextAction="run-generate")]), True, "output-list: cli@v2 diagnostic scope target, nextAction run-generate")
check(prov_s, dict(prov, visibility="restricted"), False, "provenance: restricted class needs restricted true")
check(prov_s, dict(prov, restricted=True, restrictedBy="company", visibility="restricted"), True, "provenance: restricted class")
st = json.loads((W / "spec-ontology-v2/spec/ontology/v2/schemas/status.schema.json").read_text())
Draft202012Validator.check_schema(st)
reg = Registry().with_resources([(prov_s["$id"], __import__("referencing").Resource.from_contents(prov_s))])
errs = list(Draft202012Validator(st, registry=reg).iter_errors(fullstatus))
print("ok  " if not errs else "FAIL", "ontology@v2 status accepts v2 provenance", [e.message for e in errs][:2]); fails += bool(errs)
print("FAILURES:", fails); sys.exit(1 if fails else 0)
