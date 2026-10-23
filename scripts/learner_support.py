"""Private host-side configuration shared by the learner's first-request examples."""

import json
from pathlib import Path
import re
import ssl

import httpx


def private_directory(path):
    private = path.expanduser().resolve()
    root = (Path.home() / ".local/share/aia-production").resolve()
    if (private == root or not private.is_relative_to(root)
            or not private.is_dir() or private.stat().st_mode & 0o077):
        raise ValueError("Select your rehearsal's private directory with mode 0700")
    config = dict(line.split("=", 1) for line in (private / "rehearsal.env").read_text().splitlines()
                  if line)
    if (not re.fullmatch(r"aiaprod-[a-f0-9]{8}", config.get("REHEARSAL_PROJECT", ""))
            or config.get("REHEARSAL_PRIVATE") != str(private)):
        raise ValueError("Private directory does not match its isolated rehearsal environment")
    if not (private / "ca.crt").is_file():
        raise ValueError("The rehearsal CA certificate is missing")
    return private


def reader_session(private, path):
    path = path.expanduser().resolve()
    if (not path.is_relative_to(private) or not path.is_file()
            or path.stat().st_mode & 0o077):
        raise ValueError("Select a reader session file inside the private directory with mode 0600")
    tokens = json.loads(path.read_text())
    if (not isinstance(tokens, dict) or not isinstance(tokens.get("access_token"), str)
            or not tokens["access_token"]
            or not isinstance(tokens.get("token_type"), str)
            or tokens["token_type"].lower() != "bearer"):
        raise ValueError("Reader session does not contain a bearer access token")
    return path, tokens


def verified_client(private):
    return httpx.Client(
        verify=ssl.create_default_context(cafile=private / "ca.crt"),
        timeout=10, trust_env=False)
