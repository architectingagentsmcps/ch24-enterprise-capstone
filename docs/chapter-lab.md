# Distinct chapter labs

For this Chapter 10–12 project, use [the current workshop](third-workshop.md).
The earlier Chapter 2–6 table below is retained historical teaching context;
those feature endpoints are not registered in this standalone application.

Your repository's `chapter.json` pins its identity, seven formative questions and
learning objectives. Only its own feature endpoints are registered. All chapters
also retain the same bounded VLAN-evidence comparison baseline.

| Chapter | Lab | What to observe | Adverse exercise |
|---|---|---|---|
| 2 | Runtime ledger | Actual emitted proposal/admission/dispatch/observation events | One read: the next read is denied with no dispatch |
| 3 | Native MCP subnet tool | Input validation, real tool call, verified arithmetic | IPv6 or /33 rejects before API dispatch; /31 and /32 have explicit assumptions |
| 4 | Durable practice | Revision, status, cursor, score and atomic command journal | Pause, stale revision, identical retry and changed-payload key conflict |
| 5 | Architecture comparison | Same workload/allowances, measured alternatives and ADR | One proposal leaves no eligible candidate |
| 6 | Adversarial harness | Fourteen retained checks plus one explicitly blocked identity gate | A wrong result blocks the local gate, regardless of average success |

## Chapter 4 retry contract

`POST /sessions` accepts `{}` and returns a session ID and revision zero.
`GET /sessions/{id}` restores durable state.
`POST /sessions/{id}/actions` accepts:

```json
{
  "kind": "answer",
  "answer": 0,
  "expected_revision": 0,
  "idempotency_key": "a-fresh-command-key"
}
```

Use a new key for a new logical command. Retry an uncertain acknowledgement with
the **same key and identical payload**, including its original revision.
The journal is checked before stale-revision rejection. An identical retry
returns the original snapshot marked `replayed`; fetch the current session
afterward because that snapshot may no longer be latest.

The UI saves a pending command in tab-scoped `sessionStorage` **before** dispatch.
Storage/restore errors are shown explicitly. A tab refresh can recover that retry;
closing the browser tab is not guaranteed to retain it. Save the session ID.
PostgreSQL holds the actual session and command journal. They survive API restarts.
There is no TTL or compaction in this teaching journal.

Pause/resume are legal only from active/paused respectively. Complete sessions
reject further answers. Scores increment at most once per admitted command.
Question-set hashes pin grading rules; incompatible rule changes conflict rather
than silently regrading. The corpus hash records the session's original source.
Session IDs are not secrets or authenticated learner identities.

## Honest gates

Runtime events are request-local, not a durable event store. Arithmetic cases use
separate ordinary-subnet, point-to-point and host-route rules. Architecture
selection does not establish LLM superiority: the simpler reference-following
workflow is explicitly an unmeasured alternative. The evaluation labels real
agent/MCP cases separately from controlled local evidence attacks.
No local pass closes independent review, identity isolation, live-Azure or
production qualification gates.
# Current chapter workshop

For Chapters 16–18 use [supervision, shared board and selection](fifth-workshop.md).
Older chapter tables below are historical, not current deployed endpoints.
# Current workshops

For Chapters 22–24 use [final checkpoints](seventh-workshop.md) and
[honest capstone traceability](seventh-traceability.md).

For Chapters 19–21 use [authorization, threat boundary and resilience](sixth-workshop.md).
Earlier chapter-specific material below is historical.
