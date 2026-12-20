PAIRS = [
("""  and `status` in the shape of ontology@v1 `schemas/status.schema.json`
  `$defs/listStatus`. Entries shall not carry the full `status` of
  single-item results.
  <!-- agent proposal: OPEN-mcp-context-serving-01 -->""",
"""  and `status` in the shape of ontology@v1 `schemas/status.schema.json`
  `$defs/listStatus`, with `status.provenance` in the shape of
  inheritance@v2 `schemas/provenance.schema.json`. Entries shall not carry
  the full `status` of single-item results.
  <!-- agent proposal: OPEN-mcp-context-serving-01; changed in v2:
       provenance of inheritance@v2 (member visibility) -->"""),
("""- **PK-MCP-073:** The MCP server shall report an item that the profile
  filter of `get_context` leaves out with the reason `profile`, and an item
  that only the pin leaves out with the reason `pinned-profile`. When `list`
  is called with `excluded` true, the MCP server shall page the
  pin-excluded entries together with the items in one order, and each
  shall count against `limit`.
  <!-- agent proposal: OPEN-mcp-context-serving-08 -->""",
"""- **PK-MCP-073:** Unless an applied exclusion of the selection names the
  item (PK-MCP-098), the MCP server shall report an item that the profile
  filter of `get_context` leaves out with the reason `profile`, and an item
  that only the pin leaves out with the reason `pinned-profile`. When `list`
  is called with `excluded` true, the MCP server shall page the
  pin-excluded and selection-excluded entries together with the items in
  one order, and each shall count against `limit`.
  <!-- agent proposal: OPEN-mcp-context-serving-08; changed in v2: #220
       part 2 (selection exclusions take precedence) -->"""),
]
