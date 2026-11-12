---
name: triage-ticket
description: Assess one new ticket - reproduce, classify, set severity and priority, write the triage note, and accept or reject it. Use when a ticket is in state new and you act as triager.
---

# Triage a ticket

Use this skill for one ticket in state `new` of the process
`ticket-handling`. You need the triager Role. The rules are in
`Standard/ticket-triage`; this skill is the procedure.

1. Read the ticket from the issue tracker (`MCPServer/issue-tracker`).
   Do not copy it into the repository.
2. Search the tracker for a duplicate. If you find one, go to step 7 and
   reject the ticket with a link to the original.
3. Reproduce the problem. Record what you did and what happened. If you
   cannot reproduce it, ask the reporter once for the missing
   information.
4. Set one severity: `critical`, `major`, or `minor`.
5. Set one priority with the priority matrix (section `priority-matrix`
   of `Standard/ticket-triage`).
6. Write the triage note as a comment on the ticket. The file
   `references/triage-note.md` shows the form.
7. Take one transition in the tracker:
   - **Accept** (to `triaged`): assign the ticket. The gate
     `triage-complete` asks for the link to the triage note.
   - **Reject** (to `rejected`): state the reason on the ticket.

Stop after step 7. The assignee starts the work.
