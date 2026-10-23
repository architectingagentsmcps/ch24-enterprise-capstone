"""Make the first reader-authenticated HTTPS request without printing any token."""

import argparse
import json
import os
from pathlib import Path
import tempfile

from learner_support import private_directory, reader_session, verified_client


def identity(private, session_file, refresh=False):
    private = private_directory(private)
    session_file, tokens = reader_session(private, session_file)
    with verified_client(private) as client:
        if refresh:
            if not isinstance(tokens.get("refresh_token"), str) or not tokens["refresh_token"]:
                raise ValueError("No refresh token; log in again using a new session filename")
            response = client.post(
                "https://localhost:19444/realms/coach/protocol/openid-connect/token",
                data={"client_id": "coach-reader", "grant_type": "refresh_token",
                      "refresh_token": tokens["refresh_token"]})
            response.raise_for_status()
            replacement = response.json()
            if (not isinstance(replacement, dict)
                    or not isinstance(replacement.get("access_token"), str)
                    or not replacement["access_token"]
                    or not isinstance(replacement.get("refresh_token"), str)
                    or not replacement["refresh_token"]
                    or str(replacement.get("token_type", "")).lower() != "bearer"):
                raise ValueError("Reader refresh returned an invalid session; original file was retained")
            with tempfile.NamedTemporaryFile(mode="w", dir=private,
                                             prefix=".reader-session-", delete=False) as stream:
                temporary = Path(stream.name)
                try:
                    json.dump(replacement, stream)
                    stream.flush()
                    os.fsync(stream.fileno())
                    os.replace(temporary, session_file)
                finally:
                    temporary.unlink(missing_ok=True)
            tokens = replacement
        response = client.get("https://localhost:19443/identity",
                              headers={"Authorization": "Bearer " + tokens["access_token"]})
        if response.status_code == 401:
            raise ValueError("Reader token expired or rejected. Retry with --refresh; "
                             "if that fails, log in again using a new session filename")
        response.raise_for_status()
        principal = response.json()
        if (not isinstance(principal, dict)
                or any(not isinstance(principal.get(key), str) or not principal[key]
                       for key in ("subject", "tenant", "role"))):
            raise ValueError("The identity endpoint did not return a valid principal")
        return {key: principal[key] for key in ("subject", "tenant", "role")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_directory", type=Path)
    parser.add_argument("reader_session", type=Path)
    parser.add_argument("--refresh", action="store_true",
                        help="Refresh the reader session explicitly before the request")
    args = parser.parse_args()
    print(json.dumps(identity(args.private_directory, args.reader_session, args.refresh), indent=2))
