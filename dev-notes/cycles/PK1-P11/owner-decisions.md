# PK1-P11 to PK1-P15 — decisions of the product owner

Answers to the questions of `spec-architecture.md` section 5.1. The
owner's words are quoted. This file governs where the architecture
differs.

## 2026-11-14

| Item | Owner's words | Decision as recorded |
|---|---|---|
| Marker metadata | "Marker blocks can contain a bit of meta information, such as the sources and the versions the following automatically inserted block is coming from." | The generated block names its source, the version (ref), and the commit it was generated from. Exact placement (in the BEGIN marker line or a header line inside the block) is fixed by `repository-generation@v1` |
| Q1 | "ok as proposed" | The standards repository ships the spec-layout check as a script of the generated skill `standard-spec-driven-development`; processkit copies it and never runs it |
| Q2 | "ok as proposed" | Tag-triggered automation only for public sources; a private source's release is delivered by an operator on a trusted host |
| Q3 | Asks whether to make the categories explicit (public, internally public, private, or comparable) | Open: proposal pending |
| Q4 | Asks to step back: push (a source knows its targets) or pull (a target knows its sources) | Open: assessment pending. Delivery design (`pull-request-delivery@v1`) is not drafted until answered |
| Q5 | "beta waits for real pilot" | PK1-P9 depends on PK1-P15. The beta needs real deliveries into the pilot repositories |
