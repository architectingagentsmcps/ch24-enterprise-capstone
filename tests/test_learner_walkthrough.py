import asyncio
from contextlib import asynccontextmanager
import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest


@pytest.fixture
def learner(monkeypatch, tmp_path):
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    api = importlib.import_module("learner_api")
    mcp = importlib.import_module("learner_mcp")
    support = importlib.import_module("learner_support")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    private = tmp_path / ".local/share/aia-production/test-walkthrough"
    private.mkdir(parents=True, mode=0o700)
    (private / "rehearsal.env").write_text(
        f"REHEARSAL_PROJECT=aiaprod-1234abcd\nREHEARSAL_PRIVATE={private}\n"
        "DATABASE_SERVICE=recovery-postgres\n")
    (private / "ca.crt").write_text("synthetic unit-test CA placeholder")
    session = private / "reader-session.json"
    session.write_text(json.dumps({
        "access_token": "synthetic-access", "refresh_token": "synthetic-refresh",
        "token_type": "Bearer"}))
    session.chmod(0o600)
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(key, raising=False)
    for key in ("SSL_CERT_FILE", "PRODUCTION_CA_FILE", "OIDC_TOKEN_URL", "OIDC_SERVICE_SECRET_FILE"):
        monkeypatch.setenv(key, mcp.os.environ.get(key, ""))
    return SimpleNamespace(api=api, mcp=mcp, support=support, private=private, session=session)


def mock_api(learner, monkeypatch, handler):
    monkeypatch.setattr(
        learner.api, "verified_client",
        lambda private: httpx.Client(transport=httpx.MockTransport(handler), trust_env=False))


def test_private_rehearsal_and_session_are_required(learner):
    assert learner.support.private_directory(learner.private) == learner.private
    assert learner.support.reader_session(learner.private, learner.session)[0] == learner.session
    learner.private.chmod(0o755)
    with pytest.raises(ValueError, match="0700"):
        learner.support.private_directory(learner.private)


def test_wrong_rehearsal_cannot_supply_a_session(learner, tmp_path):
    with pytest.raises(ValueError, match="private directory"):
        learner.support.reader_session(learner.private, tmp_path / "elsewhere.json")
    learner.session.chmod(0o644)
    with pytest.raises(ValueError, match="0600"):
        learner.support.reader_session(learner.private, learner.session)


def test_environment_must_match_the_private_directory(learner):
    (learner.private / "rehearsal.env").write_text(
        "REHEARSAL_PROJECT=ccna-ch24\nREHEARSAL_PRIVATE=/other\n")
    with pytest.raises(ValueError, match="does not match"):
        learner.support.private_directory(learner.private)


@pytest.mark.parametrize("value", [
    [], {}, {"access_token": "", "token_type": "Bearer"},
    {"access_token": "token", "token_type": "Basic"},
])
def test_invalid_reader_sessions_fail_explicitly(learner, value):
    learner.session.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="bearer access token"):
        learner.support.reader_session(learner.private, learner.session)


def test_host_http_client_uses_the_explicit_ca_and_no_proxy(learner, monkeypatch):
    context = object()
    captured = {}
    def ca_context(**kwargs):
        captured.update(kwargs)
        return context
    def client(**kwargs):
        captured.update(kwargs)
        return "client"
    monkeypatch.setattr(learner.support.ssl, "create_default_context", ca_context)
    monkeypatch.setattr(learner.support.httpx, "Client", client)
    assert learner.support.verified_client(learner.private) == "client"
    assert captured["cafile"] == learner.private / "ca.crt"
    assert captured["verify"] is context
    assert captured["trust_env"] is False


def test_first_request_uses_saved_reader_token_and_prints_no_credentials(learner, monkeypatch, capsys):
    requests = []
    def handler(request):
        requests.append(request)
        assert request.headers["Authorization"] == "Bearer synthetic-access"
        return httpx.Response(200, json={"subject": "provider-id", "tenant": "blue", "role": "learner"})
    mock_api(learner, monkeypatch, handler)
    assert learner.api.identity(learner.private, learner.session) == {
        "subject": "provider-id", "tenant": "blue", "role": "learner"}
    assert len(requests) == 1
    assert str(requests[0].url) == "https://localhost:19443/identity"
    captured = capsys.readouterr()
    assert "synthetic-access" not in captured.out + captured.err


def test_expiry_has_an_explicit_refresh_instruction_not_a_fallback(learner, monkeypatch):
    requests = []
    def handler(request):
        requests.append(request)
        return httpx.Response(401)
    mock_api(learner, monkeypatch, handler)
    with pytest.raises(ValueError, match="--refresh"):
        learner.api.identity(learner.private, learner.session)
    assert len(requests) == 1


def test_provider_outage_is_not_reported_as_authenticated_success(learner, monkeypatch):
    mock_api(learner, monkeypatch, lambda request: httpx.Response(503))
    with pytest.raises(httpx.HTTPStatusError):
        learner.api.identity(learner.private, learner.session)


def test_explicit_refresh_rotates_private_session_before_api_request(learner, monkeypatch):
    requests = []
    def handler(request):
        requests.append(request)
        if request.method == "POST":
            assert "grant_type=refresh_token" in request.content.decode()
            assert "client_id=coach-reader" in request.content.decode()
            return httpx.Response(200, json={
                "access_token": "rotated-access", "refresh_token": "rotated-refresh",
                "token_type": "Bearer"})
        assert request.headers["Authorization"] == "Bearer rotated-access"
        return httpx.Response(200, json={"subject": "provider-id", "tenant": "blue", "role": "learner"})
    mock_api(learner, monkeypatch, handler)
    learner.api.identity(learner.private, learner.session, refresh=True)
    assert [request.method for request in requests] == ["POST", "GET"]
    assert json.loads(learner.session.read_text())["access_token"] == "rotated-access"
    assert learner.session.stat().st_mode & 0o777 == 0o600
    assert not list(learner.private.glob(".reader-session-*"))


@pytest.mark.parametrize("status,value", [
    (400, {"error": "invalid_grant"}),
    (200, {"access_token": "missing-refresh-token", "token_type": "Bearer"}),
])
def test_failed_refresh_keeps_original_session_and_does_not_call_api(
        learner, monkeypatch, status, value):
    original = learner.session.read_bytes()
    requests = []
    def handler(request):
        requests.append(request)
        return httpx.Response(status, json=value)
    mock_api(learner, monkeypatch, handler)
    with pytest.raises((ValueError, httpx.HTTPStatusError)):
        learner.api.identity(learner.private, learner.session, refresh=True)
    assert len(requests) == 1 and requests[0].method == "POST"
    assert learner.session.read_bytes() == original


@pytest.mark.parametrize("reply", [
    SimpleNamespace(isError=True, content=[]),
    SimpleNamespace(isError=False, content=[]),
    SimpleNamespace(isError=False, content=[SimpleNamespace(type="text", text="not JSON")]),
    SimpleNamespace(isError=False, content=[SimpleNamespace(type="text", text="[]")]),
])
def test_mcp_transport_and_malformed_results_are_not_expected_denials(learner, reply):
    with pytest.raises(ValueError):
        learner.mcp.payload(reply)


def test_mcp_typed_denial_remains_a_typed_denial(learner):
    value = {"status": "denied", "reason_code": "INVALID_IPV4_CIDR"}
    reply = SimpleNamespace(isError=False, content=[
        SimpleNamespace(type="text", text=json.dumps(value))])
    assert learner.mcp.payload(reply) == value


def test_mcp_refuses_proxy_environment_before_requesting_a_token(learner, monkeypatch):
    service = AsyncMock()
    monkeypatch.setattr(learner.mcp, "service_headers", service)
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid")
    with pytest.raises(ValueError, match="without proxy"):
        asyncio.run(learner.mcp.example(learner.private))
    service.assert_not_awaited()


def test_native_client_initializes_discovers_and_checks_both_calls(learner, monkeypatch):
    calls = []
    @asynccontextmanager
    async def transport(url, **kwargs):
        assert url == "https://localhost:19445/mcp"
        assert kwargs["headers"] == {"Authorization": "Bearer synthetic-service"}
        yield "read", "write", None
    class Session:
        def __init__(self, read, write):
            assert (read, write) == ("read", "write")
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            return False
        async def initialize(self):
            calls.append("initialize")
            return SimpleNamespace(protocolVersion="2025-03-26")
        async def list_tools(self):
            calls.append("list_tools")
            return SimpleNamespace(tools=[SimpleNamespace(name="calculate_ipv4")])
        async def call_tool(self, name, arguments):
            calls.append((name, arguments["cidr"]))
            value = ({"status": "completed", "result": {
                "network": "192.0.2.64/26", "broadcast": "192.0.2.127", "usable_hosts": 62}}
                if arguments["cidr"] == "192.0.2.70/26" else
                {"status": "denied", "reason_code": "INVALID_IPV4_CIDR"})
            return SimpleNamespace(isError=False, content=[
                SimpleNamespace(type="text", text=json.dumps(value))])
    monkeypatch.setattr(learner.mcp, "streamablehttp_client", transport)
    monkeypatch.setattr(learner.mcp, "ClientSession", Session)
    monkeypatch.setattr(learner.mcp, "service_headers",
                        AsyncMock(return_value={"Authorization": "Bearer synthetic-service"}))
    result = asyncio.run(learner.mcp.example(learner.private))
    assert result["checks"] == "passed"
    assert calls == ["initialize", "list_tools", ("calculate_ipv4", "192.0.2.70/26"),
                     ("calculate_ipv4", "999.0.0.1/24")]
    assert learner.mcp.os.environ["SSL_CERT_FILE"] == str(learner.private / "ca.crt")
