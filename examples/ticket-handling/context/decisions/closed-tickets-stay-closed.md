---
apiVersion: processkit.projectious.work/v1
kind: DecisionRecord
metadata:
  name: closed-tickets-stay-closed
  labels:
    process: ticket-handling
spec:
  title: Closed tickets stay closed
  status: accepted
  date: "2026-11-12"
  deciders:
    - Support lead
    - Engineering lead
  summary: >-
    A closed ticket is final. A resolved ticket may be reopened; a problem
    that returns after closure gets a new ticket that links the closed one.
  triggers:
    - reopen ticket
    - closed ticket
  context: >-
    Tickets that were reopened weeks after closure mixed two pieces of
    work in one history. Time-to-close figures became meaningless, and
    reviewers could not tell which pull request fixed which problem.
  decision: >-
    The state `closed` of the ticket-handling process is terminal. The
    reporter can reopen a ticket while it is `resolved`. After closure, a
    new ticket is opened and links the closed ticket.
  consequences: >-
    Every ticket has one unit of work and one review. Reporters must check
    a resolved ticket before it closes; a triager may close it after ten
    working days without an answer.
  alternatives:
    - title: Allow reopening a closed ticket
      reason: >-
        Rejected. It keeps one history but hides repeated work and makes
        the gate outcomes of the first round ambiguous.
---

The rule `TKT-004` of `Standard/ticket-ground-rules` and the terminal
state `closed` of `ProcessSpecification/ticket-handling` follow from
this decision.
