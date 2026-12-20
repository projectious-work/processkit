"""Build the self-contained schemas of mcp-context-serving@v2."""
import copy, json, sys
from pathlib import Path

S = Path("/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/wt")
SPEC = S / "spec-mcp-context-serving-v2/spec"
V1 = SPEC / "mcp-context-serving/v1/schemas"
V2 = SPEC / "mcp-context-serving/v2/schemas"
INH2 = S / "spec-inheritance-v2/spec/inheritance/v2/schemas/provenance.schema.json"
BASE = "https://schemas.projectious.work/processkit/v1/mcp-context-serving/v2/"
DRAFT = "https://json-schema.org/draft/2020-12/schema"
TOOLS = ["get_context", "list", "get", "explain", "validate", "ontology"]

def load(p): return json.loads(Path(p).read_text())
def strip(doc):
    d = copy.deepcopy(doc); d.pop("$schema", None); d.pop("$id", None); return d

def rewrite(node, fn):
    if isinstance(node, dict):
        return {k: (fn(v) if k == "$ref" else rewrite(v, fn)) for k, v in node.items()}
    if isinstance(node, list):
        return [rewrite(x, fn) for x in node]
    return node

def embed(doc, name, external=None):
    """Place doc at #/$defs/<name>; rewrite its local refs; map external refs."""
    external = external or {}
    def fn(ref):
        if ref in external: return external[ref]
        if ref.startswith("#"): return f"#/$defs/{name}" + ref[1:]
        sys.exit(f"unmapped external $ref {ref} in {name}")
    return rewrite(strip(doc), fn)

# --- shared pieces -------------------------------------------------------
diagnostic = embed(load(S / "spec-cli-v2/spec/cli/v2/schemas/diagnostic.schema.json"), "diagnostic")
diagnostic["description"] = ("One diagnostic in the shape of cli@v2 schemas/diagnostic.schema.json "
                             "(embedded so the schema is self-contained; mcp-context-serving@v2 PK-MCP-085). "
                             + diagnostic["description"])
revision = embed(load(SPEC / "repository-storage/v1/schemas/revision.schema.json"), "revision")
revision["description"] = ("The working-copy revision a result is attributed to "
                           "(repository-storage@v2 revision object, embedded).")
provenance = embed(load(INH2), "provenance")
provenance["description"] = ("status.provenance in the shape of inheritance@v2 schemas/provenance.schema.json "
                             "(embedded), including visibility.")
PROV = "https://schemas.projectious.work/processkit/v1/inheritance/v2/provenance.schema.json"
status = embed(load(S / "spec-ontology-v2/spec/ontology/v2/schemas/status.schema.json"), "status",
               {PROV: "#/$defs/provenance", PROV + "#/$defs/location": "#/$defs/provenance/$defs/location"})
status["description"] = ("Item status in the shape of ontology@v2 schemas/status.schema.json, whose provenance "
                         "and references[].origin have the shapes of inheritance@v2 (both embedded). $defs/listStatus "
                         "is the status of list and get_context entries.")
POOL_STATUS = {"status": status, "provenance": provenance}

# --- context-result ------------------------------------------------------
ctx = load(V1 / "context-result.schema.json")
ctx["$id"] = BASE + "context-result.schema.json"
ctx["description"] = ("The data member of a get_context result and of processkit get context -o json "
    "(mcp-context-serving@v2 PK-MCP-020, PK-MCP-033, PK-MCP-044, PK-MCP-072, PK-MCP-098). Self-contained.")
ctx["$defs"]["entry"]["properties"]["status"] = {"$ref": "#/$defs/status/$defs/listStatus"}
ex = ctx["$defs"]["excluded"]
ex["properties"]["items"]["description"] = ("Readable items left out, ordered as the result's entries would be. "
    "Reasons pinned-profile and selection appear only when the excluded argument is true; an item has the first "
    "reason that applies in the order selection, pinned-profile, profile (PK-MCP-073, PK-MCP-098).")
ex["properties"]["items"]["items"]["properties"]["reason"]["enum"] = ["profile", "pinned-profile", "selection"]
ex["properties"]["selection"] = {
    "description": "Present exactly while the selection applies and has at least one applied exclusion (PK-MCP-098); never on the shared server.",
    "type": "object", "additionalProperties": False, "required": ["count", "digest"],
    "properties": {
        "count": {"description": "Readable items the same call would return or report without the exclusions that an applied exclusion names (for list: over all pages).",
                  "type": "integer", "minimum": 0},
        "digest": {"description": "sha256 of the RFC 8785 serialization of the sorted array of the item values of the applied exclusions.",
                   "type": "string", "pattern": "^sha256:[0-9a-f]{64}$"}}}
ctx["$defs"].update(copy.deepcopy(POOL_STATUS))

# --- list-result ---------------------------------------------------------
lst = load(V1 / "list-result.schema.json")
lst["$id"] = BASE + "list-result.schema.json"
lst["description"] = ("The data member of a list result and of processkit get TYPE -o json (mcp-context-serving@v2 "
    "PK-MCP-021, PK-MCP-049, PK-MCP-050, PK-MCP-072, PK-MCP-098). Entries are level 0 and carry no basis. Self-contained.")
lst = rewrite(lst, lambda r: r.replace("context-result.schema.json#", "#"))
lst["$defs"] = copy.deepcopy(ctx["$defs"])

# --- explain-result ------------------------------------------------------
exp = load(V1 / "explain-result.schema.json")
exp["$id"] = BASE + "explain-result.schema.json"
exp["description"] = ("The data member of an explain result and of processkit describe TYPE NAME -o json "
    "(mcp-context-serving@v2 PK-MCP-065). Provenance, overrides, and visibility are in item.status.provenance "
    "(inheritance@v2). Self-contained.")
exp["properties"]["item"]["properties"] = {"status": {"$ref": "#/$defs/status"}}
app = exp["properties"]["applicability"]
app["required"] += ["withinSelection", "exclusionReason"]
app["properties"]["withinSelection"] = {
    "description": "True when the item is in the consumption set (PK-MCP-096); true on the shared server, which applies no selection.",
    "type": "boolean"}
app["properties"]["exclusionReason"] = {
    "description": "reason of the applied exclusion that names the item; null when none does and always on the shared server.",
    "oneOf": [{"type": "string", "minLength": 1, "maxLength": 600}, {"type": "null"}]}
exp["$defs"] = copy.deepcopy(POOL_STATUS)

# --- project-config ------------------------------------------------------
pc = load(V1 / "project-config.schema.json")
pc["$id"] = BASE + "project-config.schema.json"
pc["description"] = ("The top-level profiles key and the [briefing] and [selection] tables of processkit.toml, as their JSON "
    "equivalent (mcp-context-serving@v2 PK-MCP-069, PK-MCP-090, PK-MCP-095). Other keys are owned by other specifications; "
    "the file schema is closed (cli@v2 PK-CONFIG-001). Two exclusions naming one item fail with cli.config-invalid-value.")
PROF = {"type": "string", "pattern": "^[a-z][a-z0-9-]*$"}
pc["properties"]["selection"] = {
    "description": "What this repository consumes (PK-MCP-095). P = profiles union languages.",
    "type": "object", "additionalProperties": False,
    "properties": {
        "profiles": {"description": "Selected application profiles and overlays; known profiles only (PK-MCP-090).",
                     "type": "array", "items": PROF, "uniqueItems": True, "default": []},
        "languages": {"description": "Selected language profiles; known profiles only (PK-MCP-090).",
                      "type": "array", "items": PROF, "uniqueItems": True, "default": []},
        "exclude": {"description": "[[selection.exclude]] tables; at most one per item.",
                    "type": "array", "default": [],
                    "items": {"type": "object", "additionalProperties": False, "required": ["item", "reason"],
                              "properties": {
                                  "item": {"description": "Typed name <kind>/<name> (root Container) or <kind>/<namespace>/<name>.",
                                           "type": "string",
                                           "pattern": "^[A-Z][A-Za-z0-9]*/([a-z][a-z0-9]*(?:-[a-z0-9]+)*/)?[a-z][a-z0-9]*(?:-[a-z0-9]+)*$"},
                                  "reason": {"description": "Why the item is excluded.", "type": "string",
                                             "minLength": 1, "maxLength": 600}}}}}}

# --- per-tool data -------------------------------------------------------
val = strip(load(V1 / "validate-result.schema.json"))
reg_doc = load(SPEC / "ontology/v1/schemas/ontology-registry.schema.json")
reg = strip(reg_doc); reg_defs = reg.pop("$defs")
reg["description"] = "The ontology registry document of ontology@v1 ontology-registry.schema.json (embedded), without concept."
ont_data = {"description": "Data of ontology (ontology@v1 PK-MODEL-057): the registry document without concept, the concept entry with concept.",
            "oneOf": [{"$ref": "#/$defs/registry"}, {"$ref": "#/$defs/concept"}]}
get_data = {"description": "The served item at the requested level (content-kinds@v1 levels) with its full status.",
            "type": "object", "required": ["kind", "metadata", "status"],
            "properties": {"kind": {"type": "string", "pattern": "^[A-Z][A-Za-z0-9]*$"},
                           "metadata": {"type": "object"},
                           "status": {"$ref": "#/$defs/status"}}}

def data_of(t):
    if t == "get_context": d = copy.deepcopy(ctx)
    elif t == "list": d = copy.deepcopy(lst)
    elif t == "explain": d = copy.deepcopy(exp)
    elif t == "validate": d = copy.deepcopy(val); d["$defs"] = {}
    elif t == "get": d = copy.deepcopy(get_data); d["$defs"] = copy.deepcopy(POOL_STATUS)
    elif t == "ontology": d = copy.deepcopy(ont_data); d["$defs"] = dict(copy.deepcopy(reg_defs), registry=reg)
    d.pop("$schema", None); d.pop("$id", None)
    return d.pop("$defs"), d

inputs = load(V1 / "tool-inputs.schema.json")["$defs"]
out = {"context-result.schema.json": ctx, "list-result.schema.json": lst,
       "explain-result.schema.json": exp, "project-config.schema.json": pc}
for t in TOOLS:
    i = {"$schema": DRAFT, "$id": BASE + f"input-{t}.schema.json",
         "title": f"processkit MCP tool input: {t}",
         "description": f"The inputSchema of {t} as published in tools/list (mcp-context-serving@v2 PK-MCP-024, PK-MCP-093). "
                        "Unknown arguments fail with mcp-context-serving.invalid-argument. Self-contained.",
         **inputs[t]}
    out[f"input-{t}.schema.json"] = i
    defs, data = data_of(t)
    pool = {"diagnostic": diagnostic, "revision": revision}
    for k, v in defs.items():
        if k in pool: sys.exit(f"$defs clash {k} in {t}")
        pool[k] = v
    if "data" in pool: sys.exit("clash data")
    pool["data"] = data
    o = {"$schema": DRAFT, "$id": BASE + f"output-{t}.schema.json",
         "title": f"processkit MCP tool result: {t}",
         "description": (f"structuredContent of every {t} result and the outputSchema of {t} in tools/list "
                         "(mcp-context-serving@v2 PK-MCP-058, PK-MCP-093, PK-MCP-094). The text content item holds the same "
                         "document, serialized with RFC 8785. Self-contained: every $ref points into this document."),
         "type": "object", "additionalProperties": False,
         "required": ["apiVersion", "tool", "revision", "generation", "data", "diagnostics"],
         "properties": {
             "apiVersion": {"description": "MCP tool contract version; equals mcpToolContractVersion of processkit version -o json (cli@v2).",
                            "const": "mcp.processkit.projectious.work/v2"},
             "tool": {"const": t},
             "revision": {"description": "Working-copy revision; null only when the working copy cannot be read.",
                          "oneOf": [{"$ref": "#/$defs/revision"}, {"type": "null"}]},
             "generation": {"description": "Identifier of the generation the result belongs to (PK-MCP-092); null only when the working copy cannot be read.",
                            "oneOf": [{"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"}, {"type": "null"}]},
             "data": {"description": f"Data of {t}; null when the call failed.",
                      "oneOf": [{"$ref": "#/$defs/data"}, {"type": "null"}]},
             "diagnostics": {"type": "array", "items": {"$ref": "#/$defs/diagnostic"}}},
         "$defs": pool}
    out[f"output-{t}.schema.json"] = o

for name, doc in out.items():
    (V2 / name).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
for gone in ["tool-inputs.schema.json", "tool-result.schema.json"]:
    (V2 / gone).unlink(missing_ok=True)
print("wrote", len(out), "schemas")
