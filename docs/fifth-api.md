# Supervision, shared board and measured selection APIs

Use `/api/docs` for local Swagger and `/api/openapi.json` for actual schemas.
The UI inventory is derived from that schema. Existing baseline APIs remain.
Invalid fields/types/bounds reject with 422; dependency/evidence failures use
503 with an explicit `detail` code. Terminal task denials use typed 200 envelopes.

| Chapter | Method | Path after /api | Contract |
|---|---|---|---|
| 16 | POST | /supervision/run | Admitted delegation or explicit denied/abstained/failed result |
| 17 | POST | /boards | Preview-approved board plus one-time local board bearer token |
| 17 | GET | /boards/{identity} | Current revision and original evidence; bearer required |
| 17 | POST | /boards/{identity}/contributions | Scoped specialist contribution with atomic expected revision |
| 18 | POST | /patterns/compare | All 24 measured policy/case rows, eligibility, selection and ADR |

## Supervision

```json
{"goal":"pack","allow_draft_preview":true,"max_calls":3,"fixture":"base"}
```

Goals are explanation, practice, calculation, pack and unsupported. `document_id`
is one of six bundled lesson IDs; `cidr` defaults to `192.0.2.70/26`.
The complete task is admitted before any child call. Each actual child validates
its fixed role/tool, delegated resource, preview approval and one-call allowance.
`wrong-scope` actually sends the task to a different child, which rejects it.
`second-wrong-scope` preserves the first verified explanation and then receives
an actual scope denial on the second delegation; it is not a complete pack.
The supervisor and API independently verify operations and source/arithmetic.
Prior verified results remain on failure. `calls` counts confirmed calls;
`calls_uncertain` explicitly flags transport/invalid-envelope uncertainty.

## Board

Create with `{"allow_draft_preview":true}`. Retain the returned ID/token privately;
read/contribute with `Authorization: Bearer <token>`. Missing credentials reject
401; invalid/cross-board capabilities reject 403. Tokens never appear in read
responses, contribution responses, evidence reports or screenshots.

```json
{"role":"explanation","expected_revision":0}
```

Roles are explanation and practice only. This retained board addresses the
original VLAN/encryption misconception. The API selects the exact lesson/tool
and role-owned field; arbitrary client evidence/text is not accepted.
`UPDATE ... WHERE revision=expected` must affect exactly one row. Stale or
concurrent losing writes return 409 `BOARD_REVISION_CONFLICT`; reload and
explicitly retry. Contributions are exact current source evidence, not model
judgments. At most two role fields and twenty accepted revisions are retained.
No silent retry, TTL deletion or production identity is claimed.

## Pattern selection

An empty POST runs eight retained requests per policy: explanation, practice,
calculation, pack, unsupported task, zero calls, bad prefix and unapproved draft.
Every policy gets identical inputs, source/output checks and tool allowances.
Order rotates by case. Each row records actual elapsed time, known tool calls,
delegations and deterministic provider usage. All failed/adverse rows remain.
Eligibility requires all eight expected status/reason contracts; explicit
complexity order is workflow, router, supervisor. If none qualify, `selected`
is null. Download the full ADR/rows from the UI. These are author-machine
measurements, not a held-out learner evaluation or total-cost analysis.
