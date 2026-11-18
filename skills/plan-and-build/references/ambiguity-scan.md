# Ambiguity scan

Read this from `plan-and-build` §2 when the goal is clear but the specification still has unknowns worth a question.

Run this scan once, after the goal is clear and before the specification hardens, to decide
which unknowns are worth a question.

Score each category **Clear / Partial / Missing**. Keep the map to yourself; show it only when
you end up asking nothing.

| # | Category | Covers |
|---|---|---|
| 1 | Scope and non-goals | What is explicitly out; which user roles differ |
| 2 | Data and state | Entities, relationships, identity, **lifecycle** (retention, expiry, deletion), state transitions, migration, rollback, old/new coexistence |
| 3 | Interface contract | Request/response shape, error format, the boundary between callers, version compatibility, deployment order |
| 4 | Auth, permission, and trust boundary | Who may call it, what input is trusted, **and what the response exposes** |
| 5 | Failure and edges | Errors, empty and loading states, concurrency, timeout, retry, idempotency, recovery |
| 6 | Measurable completion | Whether each acceptance criterion can actually be checked; performance limits when relevant |
| 7 | Unresolved markers | TODOs, placeholders, and vague adjectives used without a number |

Check these only when the trigger fits: user-facing UI → accessibility · an existing localized
surface → i18n · async work or an external integration → observability (who notices the failure).

**Compliance is not a standing scan category here.** Ordinary data lifecycle — retention,
expiry, deletion — always belongs to category 2 above. What is excluded is the separate
compliance layer: *legally or contractually mandated* retention periods, deletion requests,
consent, data residency, and audit trails. When a task does carry a
stated legal or contractual obligation, record it in `Current context` as an external constraint
and turn it into an acceptance criterion — do not assume the auth and permission category covers
it, because it does not.

Then:

1. Rank the Partial and Missing categories by **impact × uncertainty** and carry **at most five
   questions** forward. Set aside anything that would not change implementation or verification,
   and anything that can safely wait for the plan itself — set aside means recorded under
   `## Deferred`, not silently dropped.
2. **Ask dependent questions one at a time; group independent ones two or three together.** Lead
   each with a recommendation and the reason for it, so the user can accept rather than compose.
3. Recompute after each round. **Stop as soon as the deciding uncertainty is resolved** — the
   limit of five is a ceiling, not a quota.
4. Whatever remains unasked goes under `## Deferred` with what it blocks. Not asking is not the
   same as being clear, and only the written record keeps those apart.
5. Record answers under `## Clarifications` as `- Q: … → A: …`, then fold each into the
   requirement it affects. Where an answer contradicts an earlier line, **replace that line**
   rather than adding a second one.

Use a structured question tool when the environment has one; otherwise ask in plain text. The
contract is the shape — a recommendation with each question, at most five, dependent questions
sequential, early exit, and the leftovers written down — not any particular tool.

This scan runs *inside* the workflow. The scope gate in `SKILL.md` §1 comes first: a small localized edit
with an obvious answer leaves the workflow entirely and never reaches this table.
