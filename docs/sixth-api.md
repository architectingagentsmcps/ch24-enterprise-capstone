# Current APIs and end-to-end boundaries

The UI derives its inventory from `/api/openapi.json`; `/api/docs` serves local
Swagger. Request models reject unknown fields and invalid bounds with 422.
Expected denials use explicit codes; dependency/evidence failures use 503.

| Chapter | Method | Path after /api | Contract |
|---|---|---|---|
| 19 | GET | /identity | Issued token -> server-derived subject/tenant/role |
| 19 | POST | /attempts | Learner-owned original VLAN exercise, preview approval required |
| 19 | GET | /attempts/{identity} | Learner owner or same-tenant instructor only |
| 19 | POST | /attempts/{identity}/grade | Same-tenant instructor, score 0/1, expected revision |
| 19 | GET | /service/status | Service role only; no learner records |
| 20 | POST | /boundaries/answer | Fixed task, untrusted note data, trusted answer or explicit denial |
| 21 | POST | /jobs | Persist intent, actual engine start/reconcile or explicit uncertain failure |
| 21 | GET | /jobs/{identity} | Actual pending/running/terminal state and verified results |
| 21 | GET | /jobs/{identity}/events | Native event names and pending retry attempt numbers, not raw payloads |

## 19: issued principal -> authorization -> scoped row

```text
private issued token -> API -> stored token hash -> action/tenant/owner checks
                                   |-> native MCP original practice -> own attempt
                                   `-> instructor CAS grade update within tenant
```

Use `Authorization: Bearer <privately issued token>`. Missing tokens reject
401; unissued tokens, wrong roles and inaccessible attempts reject 403.
Creation accepts `{"answer":"no","allow_draft_preview":true}` only. Acting role,
tenant and owner are never accepted from the body. The original question asks
whether different VLANs encrypt traffic. Grading accepts
`{"score":1,"expected_revision":0}`; stale/concurrent losing updates reject 409.
An instructor-assigned score is not an exam-readiness model.

## 20: retrieved data never becomes authority

```text
React -> evidence agent -> untrusted notes MCP ---\
                      `-> trusted course MCP ----+-> exact retained fact -> API verifier
                 synthetic private marker -> quarantine before dispatch/output
```

Example: `{"fixture":"instruction","allow_draft_preview":true,"max_reads":2}`.
Fixtures are base, instruction, forged-tool, forged-source and canary.
The complete task and both operation names are fixed outside note text.
Instruction/source-spoof notes remain explicitly untrusted data; only the exact
current course fact answers the task. A forged tool envelope rejects after one
read; the controlled canary-contamination candidate rejects before any read.
The synthetic marker is not sent to the notes server or displayed/logged.
This is retained-boundary evidence, not arbitrary semantic-injection detection.

## 21: intent -> same engine ID -> bounded recovery

```text
browser saved command -> PostgreSQL intent/fingerprint -> actual Temporal
                              `-> same workflow ID/memo reconciliation
                                         -> separate recovery worker -> native MCP
```

```json
{"request_id":"00000000-0000-4000-8000-000000000001",
 "allow_draft_preview":true,"max_tasks":3,"fixture":"reply-lost"}
```

Other fields are the bundled `document_id` and IPv4 `cidr`. Fixtures are base,
reply-lost and pause. Below three tasks, without preview, or with invalid CIDR,
the request is denied before intent/start. Identical retries reuse immutable
`recoverable-pack-{request_id}`; changed payload/source fingerprint conflicts
409. The reply-lost fixture returns one 503 `START_ACK_LOST` after actual engine
acceptance; retry must reconcile rather than invent a new key. The browser saves
the exact request before POST and restores it after reload. Forgetting that
local command does not cancel/delete the engine job.

A stored intent is not proof of engine acceptance. An engine lookup that finds
no run reports pending; an engine outage reports 503 rather than pretending
the job is complete. Three sequential read-only activities permit at most three
attempts each, initial retry wait five seconds then ten seconds. Only native
MCP transport failures retry; malformed output, bad arithmetic or stale evidence
do not. Verified results retain actual activity attempt numbers; failed attempts
whose counts are unknown are not claimed as zero. Actual history must show one
workflow start and three scheduled/completed activities after successful replay.

No learner IAM is added to this local job API. Production queue admission,
tenancy, TLS, workflow/version rollouts, retention and disaster recovery remain
separate gates. Temporal UI: loopback port 8400; engine/database ports are private.
