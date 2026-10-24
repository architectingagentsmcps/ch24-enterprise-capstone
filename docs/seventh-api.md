# Current API and architecture contracts

All routes below follow `/api`. `/docs` serves self-hosted Swagger and
`/openapi.json` supplies the UI inventory. Bodies reject unknown fields/invalid
bounds with 422. Explicit HTTP failures are not successful empty outputs.

## Chapter 22

`GET /evaluation-dataset`, `POST /evaluations`, `GET /evaluations/{uuid}`.
POST accepts `candidate` (reference, wrong-fact, unsafe-proposal) and explicit
`allow_draft_preview`. Exactly twelve original retained cases: four facts,
four subnet boundaries, two structural pedagogy checks and two refusals.
The separate evaluation agent actually invokes native MCP; ten calls per
candidate, zero protected writes. It never receives a permission to grade.

```mermaid
flowchart LR
  Maya[Maya chooses a candidate] --> API --> Agent[Evaluation agent]
  Agent --> MCP[Native course MCP]
  MCP --> PG[Original PostgreSQL sources]
  Agent --> Oracle[Independent source/arithmetic contracts]
  Oracle --> Report[Versioned rows including failures]
  Report --> Gate[Critical gate and pending human review]
```

Reports bind dataset/corpus hashes and persist all rows. Eleven out of twelve
does not pass if the failed row is critical. The reference automated pass
does not complete independent pedagogy/coverage gates. Holdouts never enter
the ingested course. Mutants are controlled regressions, not model benchmarks.

## Chapter 23

`POST /jobs`, `GET /jobs/{uuid}`, `GET /jobs/{uuid}/events`,
`GET /jobs/{uuid}/trace`, `POST /jobs/{uuid}/cancel`,
`POST /telemetry/purge`.

Job input: UUID `request_id`, fixed lesson ID/IPv4 `cidr`, explicit draft
preview, `max_tasks` 0–3 and fixture base/reply-lost/pause. Less than three
tasks denies without dispatch. The pause fixture records a fifteen-second
durable timer. Two PostgreSQL slots are claimed atomically; further active
work rejects 429. Uncertain starts retain capacity until reconciled; no
lease timeout guesses that work has stopped. Identical keys reconcile the
same engine run; changed payload conflicts 409.
The engine execution deadline is five minutes; each cancellation RPC is bounded
to five seconds. An engine timeout is an explicit failed terminal outcome.

```mermaid
flowchart LR
  Maya --> API[API and two durable slots]
  API --> Intent[PostgreSQL intent]
  Intent --> Temporal[Actual Temporal engine]
  Temporal --> Worker[Separate recovery worker]
  Worker -->|W3C traceparent| MCP[Actual native MCP]
  MCP --> Source[Source lookup]
  API --> Trace[Safe SQL spans]
  Worker --> Trace
  MCP --> Trace
  Source --> Trace
```

Trace fields are allowlisted IDs, component/operation, status, measured
duration, attempt and timestamp. No raw prompt, arbitrary attributes,
credentials or HTTP headers. API and worker spans correlate across durable
execution by trace/workflow ID; this is not a claimed continuous OpenTelemetry
parent chain across engine replay. MCP transport propagates actual traceparent.
Cancellation means requested until the engine reaches cancelled. A completed
job cannot be relabelled cancelled by a late request.

Purge accepts `{"confirm":true,"older_than_seconds":86400}` (60–2592000);
it deletes only operational spans. Durable intent, audit and engine retention
are different policies and remain production gates.

## Chapter 24

Issued bearer tokens map to server-side fictional principals. Personal jobs:
`POST /coach/jobs`; `GET /coach/jobs/{uuid}`, `/events`, `/trace`;
`POST /coach/jobs/{uuid}/cancel`. Owner/tenant checks happen before engine,
trace or cancellation access. There is no public `/jobs` bypass.

`POST /coach/jobs/{uuid}/brief` accepts only `focus` = lesson/subnet/practice.
The actual pack must be completed; otherwise 409. LangChain Core selects exact
verified evidence and LangGraph runs `prepare -> focus -> verify`. The response
contains the explanation, next study step, source/tool provenance, actual graph
path and explicit deterministic qualification. Scope is checked before engine
access. Invalid request fields return 422; changed/unsupported evidence fails
explicitly with 503. No new native tool calls, grade writes or durable graph
checkpoints occur. See the [worked coach guide](study-coach.md).

`GET /identity`; `POST /attempts`; `GET /attempts/{uuid}`;
`POST /approvals`; `GET /approvals/{uuid}`;
`POST /approvals/{uuid}/decision`, `/apply`;
`POST /release-evaluations`; `GET /release-gates/{uuid}`; `GET /audit`.

```mermaid
flowchart LR
  Token[Private fictional capability] --> PEP[Server action / tenant / owner boundary]
  PEP --> Jobs[Scoped durable study pack]
  Jobs --> Documents[LangChain exact evidence]
  Documents --> Graph[LangGraph focus and verification]
  Graph --> Brief[Cited read-only coaching brief]
  PEP --> Attempt[Owned original practice]
  Attempt --> Request[Exact action digest and expiry]
  Request --> Instructor[Scoped instructor approves or rejects]
  Instructor --> Commit[Atomic grade and approval commit]
  Jobs --> Safe[Scoped traces and audit]
  Commit --> Safe
  Evaluation[Versioned evaluation] --> Release[Blocked until real review / coverage / production gates]
```

Approval creation accepts attempt UUID, score 0/1, expected attempt revision,
expiry 1–300 seconds. Decision accepts approved/rejected plus expected approval
revision. Apply accepts only the exact action digest; learner writes, changed
digest, stale revision, rejection or expiry cannot grade. Duplicate apply
returns the already applied approval without a second grade. No direct
`/attempts/{uuid}/grade` endpoint is registered.

Learners see only their own records/audit; instructors see their tenant.
Services cannot access personal records. This is local issued-capability
authorization, not real-user authentication. The common original-data baseline
is public. Release evaluation is instructor-only; its local success does not
qualify full certification coverage or production release.
