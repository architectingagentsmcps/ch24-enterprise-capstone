import importlib.util
from pathlib import Path


path = Path(__file__).resolve().parents[1] / "scripts/production_setup.py"
spec = importlib.util.spec_from_file_location("production_setup", path)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


def configured_realm():
    return setup.realm({name: "synthetic-test-only" for name in (
        "worker", "introspection", "maya", "jamal", "lee", "instructor")})


def test_human_profiles_require_no_first_login_setup():
    realm = configured_realm()
    users = [user for user in realm["users"] if "serviceAccountClientId" not in user]
    assert len(users) == 4
    assert all(user["firstName"] and user["lastName"] and user["emailVerified"] for user in users)
    assert {user["username"]: user["attributes"]["tenant_id"] for user in users} == {
        "maya": ["blue"], "jamal": ["blue"], "lee": ["green"], "instructor": ["blue"]}


def test_introspection_audience_and_service_api_separation():
    clients = {client["clientId"]: client for client in configured_realm()["clients"]}
    for name, audience in (
            ("coach-reader", "coach-api"), ("coach-acceptance", "coach-api"),
            ("coach-worker", "coach-mcp")):
        values = {mapper["config"].get("included.custom.audience")
                  for mapper in clients[name]["protocolMappers"]
                  if mapper["protocolMapper"] == "oidc-audience-mapper"}
        assert values == {audience, "coach-introspection"}
    assert all(client["fullScopeAllowed"] is False for client in clients.values())
    assert clients["coach-reader"]["directAccessGrantsEnabled"] is False
    assert clients["coach-reader"]["attributes"]["pkce.code.challenge.method"] == "S256"
    assert clients["coach-acceptance"]["standardFlowEnabled"] is False


def test_source_manifest_binds_runtime_without_private_files():
    manifest = setup.source_manifest()
    assert {"Dockerfile", "requirements.lock", "chapter.json", "compose.production.yaml"} <= manifest.keys()
    assert "production/release-1.py" in manifest and "production/release-2.py" in manifest
    assert all(not Path(name).is_absolute() for name in manifest)
    assert all(not name.endswith((".key", ".dump", ".env")) for name in manifest)
    assert len(setup.source_hash()) == 64
