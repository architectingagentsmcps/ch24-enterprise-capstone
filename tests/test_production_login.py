import importlib.util
import io
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest


path = Path(__file__).resolve().parents[1] / "scripts/production_login.py"
spec = importlib.util.spec_from_file_location("production_login", path)
login = importlib.util.module_from_spec(spec)
spec.loader.exec_module(login)


def test_pkce_standard_vector():
    assert login.challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk") == (
        "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM")


def test_callback_requires_exact_single_state_and_code():
    assert login.callback("state=expected&code=one-use-code", "expected") == "one-use-code"


@pytest.mark.parametrize("query", [
    "state=wrong&code=code", "state=expected&state=expected&code=code",
    "state=expected&code=one&code=two", "state=expected&error=access_denied",
    "state=expected&code=code&error=access_denied", "state=expected&code=",
    "code=code", "state=expected",
])
def test_callback_rejects_state_confusion_and_denials(query):
    with pytest.raises(ValueError):
        login.callback(query, "expected")


@pytest.mark.parametrize("existing", [False, True])
def test_complete_login_saves_exclusively_with_private_permissions(
        monkeypatch, tmp_path, capsys, existing):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    private = tmp_path / ".local/share/aia-production/test-login"
    private.mkdir(parents=True, mode=0o700)
    output = private / "reader-session.json"
    if existing:
        output.write_text("retain existing session")
    request = {}

    def browser(url):
        request.update(parse_qs(urlsplit(url).query))
        return True

    class Server:
        def __init__(self, address, handler):
            assert address == ("127.0.0.1", 19446)
            self.handler = handler
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def handle_request(self):
            handler = object.__new__(self.handler)
            handler.path = "/callback?state=" + request["state"][0] + "&code=one-use-code"
            handler.send_response = lambda status: request.update(callback_status=status)
            handler.end_headers = lambda: None
            handler.wfile = io.BytesIO()
            handler.do_GET()
            assert request["callback_status"] == 200

    class Client:
        def __init__(self, **kwargs):
            assert kwargs["trust_env"] is False
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def post(self, url, data):
            assert url.startswith("https://localhost:19444/")
            assert data["grant_type"] == "authorization_code"
            assert data["code"] == "one-use-code"
            assert data["client_id"] == "coach-reader"
            assert login.challenge(data["code_verifier"]) == request["code_challenge"][0]
            return type("Response", (), {
                "raise_for_status": lambda self: None,
                "json": lambda self: {"access_token": "synthetic-test-access",
                                      "refresh_token": "synthetic-test-refresh",
                                      "token_type": "Bearer"}})()

    monkeypatch.setattr(login, "HTTPServer", Server)
    monkeypatch.setattr(login.webbrowser, "open", browser)
    monkeypatch.setattr(login.ssl, "create_default_context", lambda **kwargs: object())
    monkeypatch.setattr(login.httpx, "Client", Client)
    if existing:
        with pytest.raises(FileExistsError):
            login.login(private, output)
        assert output.read_text() == "retain existing session"
    else:
        login.login(private, output)
        assert json.loads(output.read_text())["access_token"] == "synthetic-test-access"
        assert output.stat().st_mode & 0o777 == 0o600
        captured = capsys.readouterr()
        assert "synthetic-test-access" not in captured.out + captured.err
        assert "Login saved privately" in captured.out
