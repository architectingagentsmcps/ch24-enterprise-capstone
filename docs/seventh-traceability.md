# Capstone traceability and qualification

This is a functional **local reference capstone**, not a declaration that every
enterprise PRD/release requirement is production-qualified.

## Original learning-profile baseline

The following matrix records the issued-capability learning profile. The separate
opt-in extension below adds local production-path evidence without rewriting
those historical reports or replacing the default Compose stack.

| Requirement | Local implementation / proof | Remaining boundary |
|---|---|---|
| CH24-FR-01 interfaces | Typed evaluation, job, approval APIs; OpenAPI/browser inventory | Contract migration and production compatibility policy |
| FR-02 identity/scope | Issued server-mapped principals; role/owner/tenant negative tests | Real login, expiry/revocation, SSO and tenant provisioning |
| FR-03 protected action | Atomic grade/approval transaction; wrong-role/digest/stale denial | Independent production policy review |
| FR-04 evidence | Native MCP, exact original source/arithmetic checks | Complete reviewed exam-objective content and retrieval ACLs for future private documents |
| FR-05 MCP boundary | Fixed capabilities; validated native results | Production transport/TLS and independent adversarial review |
| FR-06 budgets | Two durable jobs, three activities, three attempts each | Per-tenant fairness and production capacity/cost SLOs |
| FR-07 human approval | Exact digest, reject/expiry, idempotent apply; durable job cancellation | Real approver identity; richer approval revocation/change workflows |
| FR-08 uncertainty | Actual same-ID durable reconciliation; explicit nonterminal/error states | General exactly-once external writes are excluded |
| FR-09 telemetry/audit | W3C correlation, safe-field store, scope-filtered audit | Collector deployment, production access/retention governance |
| FR-10 release gate | Versioned retained evaluation; critical mutants block; missing coverage/review blocks | Independent security/technical review and real model qualification |
| FR-11 operations | Actual API restart and isolated application database restore | Cloud rollout/rollback ownership and full Temporal/application DR |
| FR-12 traceability | This matrix, current API diagrams, runtime/unit/browser reports | Independent manuscript/reader review and approved release evidence |

The release API intentionally cannot turn these pending gates green via client
fields. Six domain introductions are not a complete official leaf-objective
inventory. Fictional instructor rehearsal is not independent human approval.
Original source, dependency locks, image IDs and per-file inventories bind the
local evidence; no new manuscript/EPUB publication is implied.

## 2026-10-23: opt-in production-path extension

Follow [the worked rehearsal](production-path.md) and retain the
[baseline/interventions/persona observations](evidence/production-learner-baseline.md).
This is synthetic software acceptance on the author machine, not recruited
human learners, cloud deployment or independent review.

| Boundary | Added executable path | Evidence | Still not established |
|---|---|---|---|
| Identity and scoped authority | Real local Keycloak; PKCE reader login; online introspection; tenant/owner/role checks; expiry, logout/revocation and outage denial | [HTTPS/identity acceptance](evidence/production-path-current.json) | Organizational tenant provisioning, credential rotation, MFA/SSO administration and independent policy review |
| Native MCP transport | Verified HTTPS, service-client audience, trusted CA and no proxy environment | Same source-bound acceptance | Remote-host/network policy, workload identity and independent adversarial review |
| Schema evolution | Locked, checksummed PostgreSQL migrations; concurrent initialization; explicit invalid/future/gap rejection | [Migration acceptance](evidence/production-migrations-current.json) | Arbitrary destructive migrations and multi-region schema rollout |
| Deployment and rollback | Distinct release route files and image IDs; persisted candidate feature; exact-image rollback over additive schema | [Operations acceptance](evidence/production-operations-current.json) | Cloud traffic shifting, signed promotion pipeline and organization-owned rollback |
| Coordinated recovery | Quiesced application/identity/Temporal/visibility dumps; separate restore target; row/sequence fingerprints; original workflow/session/approval/grade checks | Same operations report | Continuous-backup RPO/RTO, live concurrent writes, regional failover and on-call drills |
| Capacity and telemetry | Actual four-request/two-slot admission and terminal cancellation; existing safe SQL traces | Identity/operations reports | Sustained-load SLOs, fairness, collector/alert deployment and retention enforcement |

Runtime database credentials cannot create schema objects, and migration-owner
credentials are not mounted into runtime services. Database/Temporal internal
network TLS and further least-privilege topology qualification remain open.
The reader-facing release gate is still **blocked**. No local pass replaces
reviewed curriculum, live-model quality/cost/safety evidence or independent
technical/fresh-reader acceptance.

## Evidence-backed coaching integration

The [worked coach](study-coach.md) adds a scoped typed brief endpoint and
desktop/mobile UI without changing the durable job contract or database schema.
LangChain Core `Document` and runnable composition select exact source evidence;
a compiled conditional LangGraph verifies one lesson/subnet/practice branch.
Temporal still owns recovery; approval still owns grades. The graph has no
provider, native tool or write capability and external tracing is disabled.
`tests/test_study_coach.py` covers the six lessons, all focuses, exact provenance,
unsupported evidence, special subnet bounds, limits, scope and no-network behavior.
HTTPS acceptance and coordinated recovery also execute the new graph. These
controls extend FR-01, FR-04, FR-06 and FR-12; they do not remove the open gates
above or establish live-model teaching quality.
