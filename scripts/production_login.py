"""Loopback Authorization Code + PKCE login; tokens are written privately, never printed."""

import argparse
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import secrets
import ssl
from urllib.parse import parse_qs, urlencode, urlsplit
import webbrowser

import httpx


def challenge(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode()


def callback(query, expected_state):
    values = parse_qs(query, strict_parsing=True)
    if (values.get("state") != [expected_state] or len(values.get("code", [])) != 1
            or not values["code"][0] or "error" in values):
        raise ValueError("OIDC callback state or authorization code rejected")
    return values["code"][0]


def login(private, output):
    private = private.expanduser().resolve()
    if (not private.is_relative_to((Path.home() / ".local/share/aia-production").resolve())
            or private.stat().st_mode & 0o077):
        raise ValueError("Select a private rehearsal directory with mode 0700")
    output = output.expanduser().resolve()
    if not output.is_relative_to(private):
        raise ValueError("Write tokens only inside the private rehearsal directory")
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    issuer = "https://localhost:19444/realms/coach"
    redirect = "http://127.0.0.1:19446/callback"
    received = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            parsed = urlsplit(self.path)
            if parsed.path != "/callback":
                self.send_error(404)
                return
            try:
                code = callback(parsed.query, state)
            except ValueError:
                self.send_error(400, "Login callback rejected; no token was saved")
                return
            received.append(code)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Login received. You can close this tab.")

    with HTTPServer(("127.0.0.1", 19446), Handler) as server:
        server.timeout = 120
        url = issuer + "/protocol/openid-connect/auth?" + urlencode({
            "client_id": "coach-reader", "response_type": "code", "scope": "openid",
            "redirect_uri": redirect, "state": state, "code_challenge": challenge(verifier),
            "code_challenge_method": "S256"})
        print("Open this URL in a rehearsal browser that trusts the local CA:\n" + url)
        webbrowser.open(url)
        server.handle_request()
    if len(received) != 1:
        raise TimeoutError("No valid login callback arrived within 120 seconds")
    with httpx.Client(verify=ssl.create_default_context(cafile=private / "ca.crt"),
                      timeout=10, trust_env=False) as client:
        response = client.post(issuer + "/protocol/openid-connect/token", data={
            "client_id": "coach-reader", "grant_type": "authorization_code",
            "redirect_uri": redirect, "code": received[0], "code_verifier": verifier})
        response.raise_for_status()
    result = response.json()
    if not isinstance(result.get("access_token"), str) or not result["access_token"]:
        raise ValueError("Identity provider returned no access token")
    with open(output, "x", opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
        json.dump(result, stream)
    print("Login saved privately; no token has been printed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    login(args.private_directory, args.output)
