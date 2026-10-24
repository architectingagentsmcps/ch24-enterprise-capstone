# From a local capstone to a production rehearsal

Maya's study pack is useful only if the boundaries survive something going wrong.
This opt-in path replaces fictional login capabilities with a real local identity
provider, then exercises deployment, rollback and coordinated recovery. It does
not turn the learning Compose file into a production deployment.

The capstone also has an [evidence-backed study coach](study-coach.md).
LangChain Core selects exact support from a completed scoped pack; LangGraph
routes lesson, subnet or practice help through a final evidence check. Temporal
still owns durable execution and recovery, and the graph cannot approve or
change grades. Follow that guide's UI exercise or private-token HTTPS example.
This is a deterministic, inspectable learning path, not a live-LLM tutor.

## Keep the two stacks separate

Leave `compose.yaml`, its project name and its database alone. The new
`compose.production.yaml` uses a generated `aiaprod-...` project, private
configuration outside the checkout/cloud-sync folder, different loopback ports,
independent images and independent PostgreSQL volumes. It needs Docker Desktop,
OpenSSL and the repository's locked **Python 3.12** dependencies.

```bash
python3.12 -m venv .venv-production
source .venv-production/bin/activate
python -m pip install -r requirements.lock
python scripts/production_setup.py \
  "$HOME/.local/share/aia-production/my-capstone"
ENV="$HOME/.local/share/aia-production/my-capstone/rehearsal.env"
python scripts/production_deploy.py "$ENV" 1
```

Choose a new directory for each clean rehearsal. Setup refuses existing
directories, occupied ports and overlapping Docker subnets. It never changes an
existing stack or silently substitutes another port. A stopped/unresponsive
Docker engine is a setup failure, not an application result.

The private directory is mode `0700`. Synthetic passwords, OIDC client secrets,
the imported realm and TLS material stay there. Individual mounted files are
readable by the differing container UIDs; the enclosing directory is not public.
Only the leaf key/certificate and CA certificate are mounted into applications.
The **CA private key is never mounted**. Certificates expire after seven days.
Never put this directory or its database dumps into Git, a learner packet or a
shared cloud folder. These synthetic credentials are not suitable for real users.

API: `https://localhost:19443`; identity provider:
`https://localhost:19444`; native MCP: `https://localhost:19445/mcp`.
The PKCE callback reserves `http://127.0.0.1:19446/callback`.

## Walk through real identity, not a role selector

The realm provides Maya and Jamal as blue learners, Lee as a green learner, and a
blue instructor. Tenant and role come from trusted provider attributes, never
from an API request body. The reader client uses Authorization Code + PKCE.

### 1. Trust only your rehearsal CA, in a separate browser profile

Do this **before** starting the two-minute login callback timer.
The profile-scoped walkthrough uses Firefox; have an approved Firefox installation
available. A separate Chrome or Safari window on macOS does not isolate the
operating system's certificate trust.

```bash
PRIVATE="$(dirname "$ENV")"
openssl x509 -in "$PRIVATE/ca.crt" -noout -sha256 -fingerprint -dates
```

1. In Firefox, open `about:profiles`. Create a profile named `aia-rehearsal`,
   then choose **Launch profile in new browser**.
2. In that new profile, open `about:preferences#privacy`. Under
   **Certificates**, choose **View Certificates**, then **Authorities**,
   **Import**. Select this rehearsal's `ca.crt`, not `ca.key` or `server.key`.
3. Compare its SHA-256 fingerprint with the command above. Trust this CA to
   identify websites **in this rehearsal profile only**. Do not import it into
   the macOS System keychain or an organization-wide trust store.
4. In the same profile, open
   <https://localhost:19444/realms/coach/.well-known/openid-configuration>.
   You should see JSON whose `issuer` is
   `https://localhost:19444/realms/coach`, without a certificate warning.
   Also open <https://localhost:19443/ready> and check that it reports readiness.

If trust fails, stop: check the selected profile, CA fingerprint, certificate
dates, and running rehearsal. Do not click through a warning, use `curl -k`,
or disable certificate verification. Browser trust does not configure Python
or curl: the examples below separately use this exact CA file.
When finished with the rehearsal, remove the imported CA through this profile's
Authorities panel; do not reuse it for another project.

### 2. Choose a synthetic user and complete browser login

The login names are `maya`, `jamal`, `lee`, and `instructor`. Each generated
password is in the correspondingly named file inside `PRIVATE`. Start with
`maya`; the expected role is `learner` and tenant is `blue`. These are local
synthetic users, not your GitHub account or a real employee account.

On macOS, copy Maya's generated password to your local clipboard without printing
it to the terminal:

```bash
pbcopy < "$PRIVATE/maya"
SESSION="$PRIVATE/reader-session-$(date +%Y%m%d-%H%M%S).json"
python scripts/production_login.py "$PRIVATE" "$SESSION"
```

On another OS, open that private password file locally or use your local
clipboard tool. Do not paste its contents into chat, a report, a command argument,
or a shared terminal log.

The helper prints an authorization URL and may open your default browser.
**Copy that URL into the trusted `aia-rehearsal` Firefox profile**, rather than
proceeding past a warning in the default browser. Enter username `maya`, paste
the password, and sign in. Complete the callback within 120 seconds. The loopback
tab should say `Login received. You can close this tab.` The terminal should
say `Login saved privately; no token has been printed.`

The reader-session file is mode `0600`. Use a new filename for a new login;
the login helper deliberately refuses to overwrite an existing session.
On macOS, clear the synthetic password from your clipboard afterward:

```bash
printf '' | pbcopy
```

### 3. Make the first authenticated API request

From this repository root, with its locked Python environment activated:

```bash
python scripts/learner_api.py "$PRIVATE" "$SESSION"
```

The [copy-and-run helper](../scripts/learner_api.py) reads the saved token privately,
uses this rehearsal's CA and no environment proxy, and sends
`GET https://localhost:19443/identity`. For Maya, expect:

```json
{"subject": "<provider-issued identifier>", "tenant": "blue", "role": "learner"}
```

The subject is assigned by the provider; do not expect the literal string `maya`.
No bearer token appears in stdout or a shell argument. To see the separate
missing-token boundary:

```bash
curl --cacert "$PRIVATE/ca.crt" --noproxy '*' --silent --show-error \
  --output /dev/null --write-out 'HTTP %{http_code}\n' \
  https://localhost:19443/identity
```

Expect `HTTP 401`, not a successful identity. Reader access tokens last 60 seconds.
If your saved access token expires, explicitly refresh it and repeat the request:

```bash
python scripts/learner_api.py "$PRIVATE" "$SESSION" --refresh
```

Refresh replaces the private session file atomically, without printing tokens.
If the session has expired or been revoked, perform browser login again using a
new session filename. Neither helper falls back to the learning stack's issued
capabilities. The login helper validates callback state and PKCE. These steps
describe the reader path; they do not claim independent human completion.

The API introspects each bearer token over verified HTTPS. It checks activity,
issuer, audience, issuing client, time bounds, subject, tenant and role. Logout
revokes the session; expired/revoked credentials do not fall back to fictional
issued capabilities. Provider failures return `503`; missing or rejected
credentials return `401`. Existing tenant/owner/role checks still govern access.

Workers get client-credentials tokens with the MCP audience. They cannot reuse
those tokens against the API. Keycloak 26.8.1 also requires the confidential
introspection client in the token audience; the realm config explicitly adds it.
MCP SDK 1.9.0 trusts the mounted CA through `SSL_CERT_FILE`; the rehearsal rejects
proxy environment variables rather than risk routing bearer credentials elsewhere.

Shared comparison/history/ingest routes from the single-user learning application
are deliberately absent from this production path. Authenticating a shared
history endpoint would not make its records tenant-scoped. Use the scoped
jobs/attempts/approvals/audit endpoints demonstrated here.

## Run a native MCP client, not an HTTP imitation

Keep this isolated stack running and the locked Python environment activated.
The service-identity example is separate from the human reader's API session:

```bash
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
  -u http_proxy -u https_proxy -u all_proxy \
  python scripts/learner_mcp.py "$PRIVATE"
```

The [complete client](../scripts/learner_mcp.py) uses the runtime's service-token
helper, the private `worker` secret and verified HTTPS. It sets `SSL_CERT_FILE`
only in its own Python process for MCP SDK 1.9.0. Proxy variables are rejected,
not silently used to send a bearer token through a different server.
You do not need to export or paste a service token.

Follow these actual SDK operations in the source: `ClientSession`,
`initialize`, `list_tools`, and `call_tool`. The client checks:

1. Initialization returns a negotiated protocol version.
2. Discovery advertises `calculate_ipv4` (and prints the discovered tool names).
3. `192.0.2.70/26` returns network `192.0.2.64/26`, broadcast
   `192.0.2.127`, and 62 usable hosts.
4. `999.0.0.1/24` returns `status: denied` with
   `reason_code: INVALID_IPV4_CIDR`, not a transport error or invented answer.

Expect a JSON report ending in `"checks": "passed"`. A mismatch, failed TLS check,
missing tool, authentication failure, or transport error fails the command.
The deliberate invalid-input denial is an expected test outcome. The service
token's MCP audience does not grant access to the reader API.

## Gather normal and adverse evidence

```bash
python scripts/production_verify.py "$ENV" \
  docs/evidence/production-path-local.json
python scripts/production_migrations.py "$ENV" \
  docs/evidence/production-migrations-local.json
```

The verifier uses a separate **synthetic-test-only password-grant client** for
repeatable role checks, and separately executes the reader's authorization-code
PKCE flow. Password grant is not the recommended human login path; remove this
acceptance client and its synthetic users before designing any real deployment.

Expect successful bounded work, peer/tenant/role denials, exact-digest instructor
approval, one grade revision after replay, authenticated MCP, two admissions and
two `429`s for four concurrent pause jobs, terminal cancellation, access-token
expiry, online revocation and identity-outage failure/readiness. The outage test
stops only this rehearsal's identity service, restarts it and waits for readiness.
The expiry case waits for the actual short-lived token to expire.

Migration tests create a uniquely named disposable database within this project's
PostgreSQL service. Two concurrent initializers must serialize. Additive upgrade
and backward-compatible reads must work; changed checksums, future revisions,
history gaps and invalid targets must fail. Only that newly created test database
is dropped. The application database is not used for mutation tests.

## Deploy a real candidate and roll back the application

```bash
python scripts/production_operations.py "$ENV" \
  docs/evidence/production-path-local.json \
  docs/evidence/production-operations-local.json
```

Run this once on a fresh rehearsal, after normal/adverse verification. It performs
the deployment and recovery steps; do not run it against someone else's stack.

Release one has no operations-checkpoint route. Release two copies a different
route implementation into a separately built image and applies schema revision
two. Its instructor-only checkpoint writes a real database row. The drill then
rolls back to the **exact original image ID**, not a renamed tag or changed label.
The old image must work on the additive schema while retaining the new row.
This is an expand-and-compatible-rollback example, not proof that arbitrary
destructive migrations can be rolled back.

The migration owner can create schema objects. The runtime role receives DML and
sequence privileges, not schema-creation permission. The migration-owner secret
is mounted only into the migrator, not the API, MCP, worker or evaluator. `/ready` checks corpus,
migration versions/checksums and the configured identity issuer. Compose separately
checks worker, MCP, evaluator and Temporal startup. Readiness is not an SLO.

## Recover the whole local consistency boundary

The drill starts a real paused workflow and records its execution/history. It
quiesces API, worker, evaluator, MCP, identity and Temporal writers before dumping
**application, identity, Temporal and Temporal-visibility** databases.

It restores into a second PostgreSQL service/volume. It compares every application
table's sorted-row fingerprint and sequence positions in all four databases
**before recovered writers start**, then repoints only this rehearsal. The original
volume is retained. Existing identity sessions must refresh; the same workflow
execution/history must continue; the applied approval and grade revision must
survive.

The declared local target is zero changed/lost snapshot rows and recovery within
300 seconds after quiescence. The report records measured duration. These are
small-fixture, stopped-writer observations, **not** continuous-production RPO/RTO
guarantees, sustained-load measurements or regional disaster recovery. A failed
restore raises an error; do not improvise by overwriting the original database.
Keep the private snapshots for diagnosis, and use a new project for a clean retry.

## Return after stopping a recovered rehearsal

Do **not** rerun setup, deploy a new release, or repeat
`production_operations.py` just to resume. The recovery drill is one-time; it
correctly rejects a second run against the recovered database.

Use the **same private environment file** you retained. In a fresh shell, activate
the existing locked Python environment, return to this repository, and set:

```bash
ENV="$HOME/.local/share/aia-production/my-capstone/rehearsal.env"
PRIVATE="$(dirname "$ENV")"
python - "$ENV" <<'PY'
from pathlib import Path
import sys
config = dict(line.split("=", 1) for line in Path(sys.argv[1]).read_text().splitlines() if line)
if config.get("DATABASE_SERVICE") != "recovery-postgres":
    raise SystemExit("This is not a recovered environment; use the original-stack resume command.")
print("Resuming", config["REHEARSAL_PROJECT"], "with", config["DATABASE_SERVICE"])
PY
```

Replace `my-capstone` with your original directory, not a new directory.
Only if that check succeeds, resume the retained images and recovery profile:

```bash
docker compose --env-file "$ENV" -f compose.production.yaml \
  --profile recovery up -d --no-build --wait --wait-timeout 360
docker compose --env-file "$ENV" -f compose.production.yaml \
  --profile recovery ps -a
curl --cacert "$PRIVATE/ca.crt" --noproxy '*' --fail --silent --show-error \
  https://localhost:19443/ready
```

Expect the retained build identifier, a ready status, and schema versions
`[1, 2]` after the completed recovery drill. `--no-build` preserves the retained
application image; this command does not restore a dump or replace either
database volume. An environment that has **not** undergone recovery instead
uses `up -d --no-build --wait --wait-timeout 360` without `--profile recovery`.

A short-lived reader session may no longer be valid. Repeat the browser login
with a new session filename, then run `learner_api.py` and `learner_mcp.py` above.
The original workflow, approval, and grade records should still be present; do
not recreate them merely because your login expired. If the seven-day certificate
has expired, stop and preserve the private environment and data; do not bypass
TLS, overwrite the retained keys, or present a new rehearsal as recovered data.

## Review the evidence, then stop

Reports under `docs/evidence/production-*-current.json` are author observations
bound to their recorded source/image identities; reader runs use `*-local.json`.
Earlier chapter reports remain historical. Do not combine pass counts across
Workbench, Study Coach, unit, browser and runtime suites.

The source-bound `docs/evidence/learner-usability-current.json` records the
first-request follow-up separately. It distinguishes actual PKCE/callback, API,
native MCP, recovery-resume and CLI execution from the documented Firefox
certificate-import UI, which has not been interactively executed. Earlier
production acceptance reports are retained under `docs/evidence/archive/`;
the original learner-persona baseline is not rewritten as a new success report.

The instructor's release gate remains **blocked**. Open gates include live-model
quality/cost/safety qualification, sustained-load SLOs and alert/retention exercises,
identity administration and credential rotation, internal database/Temporal TLS,
cloud IAM/rollout, continuous backups/regional failover, reviewed curriculum, and
independent technical and fresh-reader acceptance. No paid calls, cloud resources,
human completion rates or production certification are inferred from this lab.

Retain your safe report, observed main-branch revision, source/image identifiers,
one failed observation and an ADR. Never retain tokens in that packet.

```bash
docker compose --env-file "$ENV" -f compose.production.yaml \
  --profile recovery stop
```

Stopping retains both database volumes and the private recovery environment.
Never use global prune commands to clean up this exercise.
