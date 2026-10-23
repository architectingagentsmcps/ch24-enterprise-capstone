import asyncio
from copy import deepcopy
from unittest.mock import patch

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from pilot import production_identity as identity
from pilot.authorization import authenticate


@pytest.fixture
def claims(monkeypatch):
    monkeypatch.setenv("OIDC_ISSUER", "https://localhost:19444/realms/coach")
    return {"active": True, "iss": "https://localhost:19444/realms/coach",
            "aud": ["coach-api"], "client_id": "coach-reader", "sub": "maya-id",
            "tenant_id": "blue", "coach_role": "learner", "iat": 90, "exp": 110}


@pytest.mark.parametrize("key,value", [
    ("active", False), ("active", "true"), ("iss", "https://other.example"),
    ("aud", ["coach-mcp"]), ("aud", {"coach-api": True}), ("client_id", "untrusted"),
    ("sub", ""), ("sub", 42), ("tenant_id", ""), ("coach_role", "admin"),
    ("exp", 100), ("exp", True), ("exp", float("nan")), ("exp", float("inf")),
    ("iat", 101), ("iat", -1), ("nbf", 101), ("nbf", float("nan")),
])
def test_rejects_untrusted_claims(claims, key, value):
    claims[key] = value
    with pytest.raises(ValueError, match="OIDC_CLAIMS_REJECTED"):
        identity.claims_principal(claims, "coach-api", ("coach-reader",), now=100)


def test_valid_claims_and_string_audience(claims):
    claims["aud"] = "coach-api"
    principal = identity.claims_principal(claims, "coach-api", ("coach-reader",), now=100)
    assert (principal.subject, principal.tenant, principal.role) == ("maya-id", "blue", "learner")


def test_secret_configuration_is_explicit(monkeypatch, tmp_path):
    monkeypatch.delenv("EXAMPLE_PRIVATE", raising=False)
    monkeypatch.delenv("EXAMPLE_PRIVATE_FILE", raising=False)
    with pytest.raises(ValueError, match="exactly one"):
        identity.secret("EXAMPLE_PRIVATE")
    filename = tmp_path / "secret"
    filename.write_text("private-value\n")
    monkeypatch.setenv("EXAMPLE_PRIVATE_FILE", str(filename))
    assert identity.secret("EXAMPLE_PRIVATE") == "private-value"
    monkeypatch.setenv("EXAMPLE_PRIVATE", "conflicting")
    with pytest.raises(ValueError, match="exactly one"):
        identity.secret("EXAMPLE_PRIVATE")
    monkeypatch.delenv("EXAMPLE_PRIVATE")
    filename.write_text("")
    with pytest.raises(ValueError, match="Empty secret"):
        identity.secret("EXAMPLE_PRIVATE")


@pytest.fixture
def guard(monkeypatch, claims):
    from time import time
    claims.update(iat=time() - 1, exp=time() + 60)
    monkeypatch.setenv("CAPSTONE_AUTH_MODE", "oidc")
    monkeypatch.setenv("OIDC_INTROSPECTION_URL", "https://identity/introspect")
    monkeypatch.setenv("OIDC_INTROSPECTION_SECRET", "synthetic-test-only")
    monkeypatch.delenv("OIDC_INTROSPECTION_SECRET_FILE", raising=False)
    monkeypatch.setattr(identity, "tls", lambda: True)
    app = FastAPI()

    @app.get("/identity")
    async def who():
        await asyncio.sleep(0)
        return authenticate(None, None).model_dump()

    @app.get("/health")
    def health():
        return {"status": "ready"}

    app.add_middleware(identity.OIDCGuard)
    return app, claims


def mocked_client(handler):
    original = httpx.AsyncClient
    return lambda **kwargs: original(transport=httpx.MockTransport(handler))


def test_guard_errors_and_context_reset(guard):
    app, claims = guard
    reply = lambda request: httpx.Response(200, json=claims)
    with patch.object(identity.httpx, "AsyncClient", mocked_client(reply)):
        with TestClient(app) as client:
            assert client.get("/health").status_code == 200
            assert client.get("/identity").status_code == 401
            assert client.get("/identity", headers={"Authorization": "Bearer "}).status_code == 401
            assert client.get("/identity", headers={"Authorization": "Bearer token space"}).status_code == 401
            assert client.get("/comparisons", headers={"Authorization": "Bearer valid"}).status_code == 404
            result = client.get("/identity", headers={"Authorization": "Bearer valid"})
            assert result.json() == {"subject": "maya-id", "tenant": "blue", "role": "learner"}
            claims["active"] = False
            assert client.get("/identity", headers={"Authorization": "Bearer revoked"}).status_code == 401
    assert identity.actor.get() is None
    with pytest.raises(HTTPException) as error:
        authenticate(None, "Bearer old-issued-token")
    assert error.value.status_code == 401


@pytest.mark.parametrize("failure", ["unavailable", "bad-json", "bad-shape", "unauthorized"])
def test_provider_failure_never_falls_back(guard, failure):
    app, _ = guard

    def handler(request):
        if failure == "unavailable":
            raise httpx.ConnectError("synthetic provider outage", request=request)
        if failure == "unauthorized":
            return httpx.Response(401)
        return httpx.Response(200, content=b"invalid-json" if failure == "bad-json" else b"[]")

    with patch.object(identity.httpx, "AsyncClient", mocked_client(handler)):
        with TestClient(app) as client:
            assert client.get("/identity", headers={"Authorization": "Bearer valid"}).status_code == 503
    assert identity.actor.get() is None


def test_concurrent_requests_do_not_share_identity(guard):
    app, claims = guard
    original = httpx.AsyncClient

    def handler(request):
        value = deepcopy(claims)
        value["sub"] = request.content.decode().removeprefix("token=")
        return httpx.Response(200, json=value)

    async def run():
        with patch.object(identity.httpx, "AsyncClient", mocked_client(handler)):
            async with original(transport=httpx.ASGITransport(app=app), base_url="https://test") as client:
                results = await asyncio.gather(*[
                    client.get("/identity", headers={"Authorization": "Bearer " + name})
                    for name in ("maya", "jamal", "lee")])
        return [result.json()["subject"] for result in results]

    assert asyncio.run(run()) == ["maya", "jamal", "lee"]
    assert identity.actor.get() is None
