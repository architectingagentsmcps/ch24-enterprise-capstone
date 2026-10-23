# Production-path baseline and learner observations

## Method and limits

This is an author-executed local software rehearsal and a simulated documentation
walkthrough, not a recruited learner study. Maya, Jamal, Lee and the instructor
are synthetic provider identities. Their successful HTTP actions do not establish
human comprehension, independent completion or teaching quality. No paid model
calls, cloud deployment or independent sign-off were performed.

## Before the extension

- The default Chapter 24 regression baseline was **43 passed, 4 skipped**.
  The four skips concern other chapters; they are not passes.
- The learning stack used privately issued fictional capability tokens, not
  a real login provider.
- Existing dump/restore evidence concerned the application database. It did
  not establish a coordinated identity/Temporal recovery.
- No demonstrated distinct-artifact application rollback, migration-failure
  controls or real OIDC lifecycle acceptance existed in this path.
- The release gate was blocked. It remains blocked.

## Interventions retained, not hidden

The first author attempts were not a clean first-time success:

1. Docker Desktop hung/returned EOF. An explicitly approved restart restored
   the engine; other projects were not reconfigured.
2. Concurrent Compose builds raced while exporting one shared image tag.
   Only the migration service now owns the shared image build definition.
3. PostgreSQL's default `trim` did not remove the secret files' trailing
   newlines. Initialization now strips the same explicit whitespace as the
   application's secret reader. Corrected initialization was retested with
   fresh volumes, not only repaired in place.
4. Imported synthetic users lacked required profile names. Fresh realm
   fixtures now include complete synthetic profiles.
5. Keycloak 26.8.1 rejected introspection by a client outside the token
   audience. Both API and MCP tokens now explicitly include the confidential
   introspection audience without confusing the API/MCP resource audiences.
6. Temporal's wrapper initially omitted its `autosetup` argument. The profile
   now preserves the image's actual entrypoint contract.

Failed bootstrap projects were stopped with their volumes retained; no legacy
learning or Workbench volumes were replaced. Final verification uses a new
project and fresh volumes on the same author machine, **not** a claim of
independent clean-machine acceptance.

## Persona-oriented observations

### New engineer: finding a first useful result

The original short project callout did not explain a production login or how to
keep production experiments away from learning data. The new runbook starts with
Python 3.12, locked dependencies, private setup and one source-bound deployment.
It names exact loopback ports and the seven-day CA limitation.

The scripted PKCE round trip verifies protocol behavior. A new engineer's browser
trust setup and unaided completion still need an independent reader trial.

### Implementer: changing a boundary without losing it

Actual synthetic identities exercise the same attempt/approval/job endpoints.
Jamal cannot read Maya's record; Lee cannot cross tenants; a learner cannot
approve; changed action digests fail; replay does not advance the grade twice.
Unit tests cover malformed/expired claims, provider failures and concurrent
request-context isolation.

The implementation keeps learning mode as the default and scopes the opt-in
surface rather than exposing shared comparison history behind a login.

### Architect/operator: stating what recovered

The release drill introduces a persisted feature in a different image, rolls
back to the exact first image and retains the additive schema/data. The recovery
drill stops all relevant writers, restores four databases into another target,
compares sorted rows/sequences before writers restart, and checks the original
workflow execution, identity session and approval/grade state afterward.

These are bounded local results. Continuous writes, real traffic, regional loss,
identity administration/rotation and on-call response remain separate exercises.

## Read the actual results

The final source-bound author run recorded **82 unit tests passed, 4 skipped**,
**38 runtime checks passed**, and **7 PostgreSQL migration cases passed**. The
exact-image rollback succeeded. Recovery compared **155 tables across four
databases**, including sequence positions, before writers restarted: fingerprints
matched, snapshot row loss was zero, and measured quiesced recovery was
**87.225 seconds** against the predeclared **300-second** local target.
These are separate measurements, not a combined test count or a human completion
rate. The rehearsal services were stopped afterward with data retained.

- `production-path-current.json`: real HTTPS/OIDC/PKCE/MCP, role/tenant/owner
  denials, approval, admission/cancellation, expiry, revocation and provider outage.
- `production-migrations-current.json`: actual PostgreSQL concurrency,
  additive upgrade, backward compatibility and rejected invalid migration states.
- `production-operations-current.json`: exact release identities, per-database
  row/sequence fingerprints, measured local quiesced recovery and preserved state.

The JSON reports bind the runtime source files and application images.
The local recovery target was declared as zero changed/lost snapshot rows and
at most 300 seconds after quiescence. Use the report's observed duration, not an
invented human task-completion time. Do not sum these checks with unit-test counts.
