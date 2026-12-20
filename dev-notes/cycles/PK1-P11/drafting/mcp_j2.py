PAIRS = [
("""- In step 3 every result has `isError` true and `data` null and its
  diagnostic codes are `mcp-context-serving.invalid-argument` (twice),
  `mcp-context-serving.item-not-found` (twice), the validation codes of
  the draft (with `data.outcome` `invalid`, so `data` is not null for
  `validate`), and `ontology.unknown-concept`.""",
"""- In step 3 every result has `isError` true. `data` is null, except for
  `validate`, whose `data.outcome` is `invalid`. The error codes are, in
  call order, `mcp-context-serving.invalid-argument` (twice),
  `mcp-context-serving.item-not-found` (twice), the draft's validation
  codes, and `ontology.unknown-concept`."""),
("""- 5: the shared server applies no selection: there is no `Pinned
  profiles:` line, `doc-style` appears in the index and, with reason
  `profile`, nowhere (it has a `trigger` basis `ticket` and no filter
  applies, so it is an entry), and the result has no `excluded.pinned`.""",
"""- 5: the shared server applies no selection: the briefing has no
  `Pinned profiles:` line and indexes `doc-style`; `doc-style` is an entry
  of the result (basis `trigger` `ticket`, no profile filter applies); the
  result has neither `excluded.pinned` nor `excluded.selection`."""),
]
