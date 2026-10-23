# API contract

The UI proxies /api to the API container. Swagger is /api/docs and the OpenAPI
schema is /api/openapi.json. Swagger JavaScript/CSS and their licence are served
locally by the UI. No CDN is required to use the explorer after image creation.

| Method | Path after /api | Meaning | Important responses |
|---|---|---|---|
| GET | /health | Database/corpus readiness and configured mode | 200, 503 |
| GET | /curriculum | Versioned starter inventory and provenance | 200, 503 |
| GET | /documents | Actual ingested records, text, pointers and hashes | 200, 503 |
| POST | /ingest | Re-ingest bundled sources only; keep history | 200, 503 |
| POST | /compare | Execute three policies with the same allowances; save result | 200, 422, 503 |
| GET | /comparisons | At most 20 saved runs with source version hash | 200, 503 |
| GET | /knowledge | Ordered knowledge sections and seven public questions | 200 |
| POST | /understanding | Grade exactly seven choices with rationales | 200, 422 |
| GET | /code | Fixed relevant public code files: 5 in Ch.10, 7 in Ch.11, 4 in Ch.12 | 200 |
| GET | /chapter | This repository's public identity and goal, never quiz answer keys | 200 |

Only the current chapter's additional operations are registered:

| Chapter | Method | Path | Important responses |
|---|---|---|---|
| 10 | GET | /registry | 200 four typed persisted descriptors; 503 registry/source drift |
| 10 | POST | /registry/invoke | 200 verified/denied envelope, 422 invalid request, 503 invalid tool output |
| 11 | POST | /mcp/inspect | 200 verified/failed/denied resource envelope, 422, 503 corrupt source or mismatched payload |
| 12 | GET | /context/objectives | 200 six introduced versioned objectives, 503 |
| 12 | POST | /context/assemble | 200 complete packet or denied with null packet, 422, 503 |

See [current workshops](third-workshop.md) for tasks, failures and actual ADRs.
Registry metadata never overrides the canonical allowlist. Unknown tools,
undeclared arguments and zero allowance deny before dispatch. Practice progress
is saved experiment count, not learner mastery.

Chapter 11 never accepts a client URL, URI or service token. Controlled fixtures
actually exercise a 403 scope denial, malformed JSON and a timed-out slow MCP
resource. These return explicit terminal codes with no payload; no fallback.
The practice service checks a private bearer capability and `quiz:read` scope.
This is service access, not learner IAM.

Chapter 12 requires explicit draft preview. Exact-version, stale-source,
retained-claim, instruction-fixture and byte-budget failures emit no partial
packet. `used_bytes` counts only admitted canonical JSON UTF-8 bytes; denial
reports zero emitted bytes. It is not token accounting or universal semantic
screening.
The UI and Swagger derive endpoint inventory from the running OpenAPI schema.
Replace `PORT` below with the repository's README port.

Example:

```bash
curl --fail http://127.0.0.1:PORT/api/compare \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is a VLAN?","scenario":"changed-reference","max_steps":6,"max_reads":3}'
```

Scenarios: base, changed-reference, missing-source, forbidden-operation.
Step caps: 1-8. Read caps: 1-5. Unknown fields and invalid inputs are HTTP 422.

A valid comparison is HTTP 200 even when a candidate is failed, denied, or
abstained. Inspect status and reason_code, not just the HTTP code. Every candidate
returns its actual attempted-work trace and emitted events, answer/citation or null, mode, and
scenario-goal result. A valid task answer is an exact span read during that run,
matching the single supported VLAN fact. Other tasks abstain explicitly.

Dependency/corpus failures outside a run return HTTP 503 with
`{"detail":"CODE"}`. Known codes include DATABASE_UNAVAILABLE, CORPUS_UNAVAILABLE,
INVALID_CORPUS, EVIDENCE_INVALID, AGENT_UNAVAILABLE and AGENT_OUTPUT_INVALID.
Inside a run, TOOL_FAILED, TOOL_UNAVAILABLE, TOOL_OUTPUT_INVALID, PROVIDER_UNAVAILABLE and
MODEL_OUTPUT_INVALID are explicit terminal failures, never fallback answers.
Reply validation occurs after SDK task groups close, so a rejected tool or
malformed reply is not mislabeled as a transport outage.

The internal agent has GET /health (process/config) and GET /ready (actual MCP
readiness), plus POST /compare. The read-only MCP server exposes search_course
and read_course over Streamable HTTP at /mcp. These ports are not host-published.
MCP results have explicit `matches`/`document` envelopes, including null misses.
Chapter 10 additionally registers `calculate_ipv4`, `read_lesson`,
`list_practice` and `read_progress`. The calculator's `completed/result`
or `denied/reason_code` envelope is explicit. Neither it nor the course tools
configure live devices.

This is a loopback-bound local lab. Production authentication, authorization,
pagination, migrations, production quotas and multi-user progress are later
chapter work, not capabilities inferred from endpoint availability.
# Current chapter contracts

For Chapters 16–18 use [the current API contracts](fifth-api.md).
The older chapter material below is historical reference, not deployed endpoints.
# Chapters 22–24

Use [current final-batch contracts](seventh-api.md) and
[workshop/operations](seventh-workshop.md). All earlier material below is historical.

# Chapters 19–21

Current endpoints and diagrams: [sixth-batch contracts](sixth-api.md).
Older chapter material below is historical, not deployed current endpoints.
