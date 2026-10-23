"""Online OIDC introspection for the optional isolated production-path rehearsal."""

from contextvars import ContextVar
import logging
import math
import os
from pathlib import Path
import ssl
from time import time

import httpx
from starlette.responses import JSONResponse

from .authorization import Principal


logger = logging.getLogger(__name__)
actor = ContextVar("production_actor", default=None)


def secret(name):
    filename = os.environ.get(name + "_FILE")
    value = os.environ.get(name)
    if bool(filename) == bool(value):
        raise ValueError(f"Set exactly one of {name} and {name}_FILE")
    result = Path(filename).read_text().strip() if filename else value
    if not result:
        raise ValueError(f"Empty secret configuration: {name}")
    return result


def tls():
    return ssl.create_default_context(cafile=os.environ["PRODUCTION_CA_FILE"])


def claims_principal(claims, audience, clients, now=None):
    now = time() if now is None else now
    audiences = claims.get("aud", [])
    if isinstance(audiences, str):
        audiences = [audiences]
    expiry = claims.get("exp")
    issued = claims.get("iat")
    not_before = claims.get("nbf", 0)
    if (claims.get("active") is not True
            or claims.get("iss") != os.environ["OIDC_ISSUER"]
            or not isinstance(audiences, list) or audience not in audiences
            or claims.get("client_id") not in clients
            or type(expiry) not in (int, float) or not math.isfinite(expiry) or expiry <= now
            or type(issued) not in (int, float) or not math.isfinite(issued) or not 0 <= issued <= now
            or type(not_before) not in (int, float) or not math.isfinite(not_before)
            or not 0 <= not_before <= now
            or not isinstance(claims.get("sub"), str) or not 1 <= len(claims["sub"]) <= 256
            or not isinstance(claims.get("tenant_id"), str)
            or not claims["tenant_id"] or len(claims["tenant_id"]) > 80
            or claims.get("coach_role") not in ("learner", "instructor", "service")):
        raise ValueError("OIDC_CLAIMS_REJECTED")
    return Principal(subject=claims["sub"], tenant=claims["tenant_id"], role=claims["coach_role"])


class OIDCGuard:
    def __init__(self, app, audience="coach-api", clients=("coach-reader", "coach-acceptance")):
        self.app, self.audience, self.clients = app, audience, clients
        self.endpoint = os.environ["OIDC_INTROSPECTION_URL"]
        if not self.endpoint.startswith("https://") or not os.environ["OIDC_ISSUER"].startswith("https://"):
            raise ValueError("OIDC requires HTTPS with an explicitly trusted CA")
        self.auth = httpx.BasicAuth("coach-introspection", secret("OIDC_INTROSPECTION_SECRET"))
        self.context = tls()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] in ("/health", "/ready"):
            return await self.app(scope, receive, send)
        values = [value for key, value in scope["headers"] if key == b"authorization"]
        if len(values) != 1 or not values[0].startswith(b"Bearer ") or len(values[0]) > 16384:
            return await JSONResponse({"detail": "OIDC_BEARER_REQUIRED"}, status_code=401)(scope, receive, send)
        try:
            token = values[0][7:].decode("ascii")
        except UnicodeDecodeError:
            return await JSONResponse({"detail": "OIDC_TOKEN_REJECTED"}, status_code=401)(scope, receive, send)
        if not token or any(ord(char) <= 32 or ord(char) >= 127 for char in token):
            return await JSONResponse({"detail": "OIDC_TOKEN_REJECTED"}, status_code=401)(scope, receive, send)
        if self.audience == "coach-api":
            admitted = ("/identity", "/coach/jobs", "/attempts", "/approvals",
                        "/release-evaluations", "/release-gates", "/audit", "/ops/checkpoints")
            if not any(scope["path"] == path or scope["path"].startswith(path + "/")
                       for path in admitted):
                return await JSONResponse(
                    {"detail": "OUTSIDE_PRODUCTION_PATH"}, status_code=404)(scope, receive, send)
        try:
            async with httpx.AsyncClient(verify=self.context, timeout=3, trust_env=False) as client:
                reply = await client.post(self.endpoint, auth=self.auth, data={"token": token})
                reply.raise_for_status()
        except httpx.HTTPError as error:
            logger.error("OIDC introspection unavailable (%s)", type(error).__name__)
            return await JSONResponse({"detail": "IDENTITY_PROVIDER_UNAVAILABLE"}, status_code=503)(scope, receive, send)
        try:
            claims = reply.json()
            if not isinstance(claims, dict):
                raise ValueError("Invalid identity response")
        except ValueError:
            logger.error("OIDC introspection returned invalid JSON")
            return await JSONResponse({"detail": "IDENTITY_RESPONSE_INVALID"}, status_code=503)(scope, receive, send)
        try:
            principal = claims_principal(claims, self.audience, self.clients)
        except ValueError:
            return await JSONResponse({"detail": "OIDC_TOKEN_REJECTED"}, status_code=401)(scope, receive, send)
        marker = actor.set(principal)
        try:
            await self.app(scope, receive, send)
        finally:
            actor.reset(marker)


async def service_headers():
    endpoint = os.environ["OIDC_TOKEN_URL"]
    if not endpoint.startswith("https://"):
        raise ValueError("Service token endpoint requires HTTPS")
    async with httpx.AsyncClient(verify=tls(), timeout=3, trust_env=False) as client:
        reply = await client.post(endpoint, auth=httpx.BasicAuth(
            "coach-worker", secret("OIDC_SERVICE_SECRET")), data={"grant_type": "client_credentials"})
        reply.raise_for_status()
    value = reply.json()
    if (not isinstance(value, dict)
            or not isinstance(value.get("token_type"), str)
            or value["token_type"].lower() != "bearer"
            or not isinstance(value.get("access_token"), str) or not value["access_token"]):
        raise ValueError("OIDC service token response invalid")
    return {"Authorization": "Bearer " + value["access_token"]}
