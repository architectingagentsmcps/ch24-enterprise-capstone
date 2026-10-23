"""Create an isolated, synthetic-identity rehearsal; never write secrets to the repository."""

import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def source_manifest():
    files = [ROOT / "Dockerfile", ROOT / "requirements.lock", ROOT / "chapter.json",
             ROOT / "compose.production.yaml"]
    files += sorted((ROOT / "pilot").glob("*.py"))
    files += sorted((ROOT / "production").glob("*"))
    files += sorted((ROOT / "data").rglob("*.json"))
    files += sorted((ROOT / "scripts").glob("production_*.py"))
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in files}


def source_hash():
    return hashlib.sha256(json.dumps(source_manifest(), sort_keys=True).encode()).hexdigest()


def mapper(name, kind, **config):
    return {"name": name, "protocol": "openid-connect", "protocolMapper": kind, "config": config}


def realm(credentials):
    attributes = [
        mapper(name, "oidc-usermodel-attribute-mapper", **{
            "user.attribute": name, "claim.name": name, "jsonType.label": "String",
            "access.token.claim": "true", "introspection.token.claim": "true"})
        for name in ("tenant_id", "coach_role")
    ]
    audience = lambda value: mapper(value, "oidc-audience-mapper", **{
        "included.custom.audience": value, "access.token.claim": "true",
        "introspection.token.claim": "true"})
    reader = {"clientId": "coach-reader", "protocol": "openid-connect", "publicClient": True,
              "standardFlowEnabled": True, "directAccessGrantsEnabled": False,
              "redirectUris": ["http://127.0.0.1:19446/callback"],
              "attributes": {"pkce.code.challenge.method": "S256"},
              "protocolMappers": attributes + [audience("coach-api"), audience("coach-introspection")]}
    acceptance = {
        "clientId": "coach-acceptance", "protocol": "openid-connect", "publicClient": True,
        "standardFlowEnabled": False, "directAccessGrantsEnabled": True,
        "protocolMappers": attributes + [audience("coach-api"), audience("coach-introspection")]}
    worker = {"clientId": "coach-worker", "protocol": "openid-connect",
              "secret": credentials["worker"], "serviceAccountsEnabled": True,
              "standardFlowEnabled": False, "directAccessGrantsEnabled": False,
              "protocolMappers": attributes + [audience("coach-mcp"), audience("coach-introspection")]}
    introspection = {"clientId": "coach-introspection", "protocol": "openid-connect",
                     "secret": credentials["introspection"], "standardFlowEnabled": False,
                     "directAccessGrantsEnabled": False}
    for client in (reader, acceptance, worker, introspection):
        client["fullScopeAllowed"] = False
    users = []
    for name, tenant, role in (
            ("maya", "blue", "learner"), ("jamal", "blue", "learner"),
            ("lee", "green", "learner"), ("instructor", "blue", "instructor")):
        users.append({"username": name, "enabled": True,
                      "firstName": name.title(), "lastName": "Synthetic",
                      "email": name + "@coach.example", "emailVerified": True,
                      "attributes": {"tenant_id": [tenant], "coach_role": [role]},
                      "credentials": [{"type": "password", "value": credentials[name],
                                       "temporary": False}]})
    users.append({"username": "service-account-coach-worker", "enabled": True,
                  "serviceAccountClientId": "coach-worker",
                  "attributes": {"tenant_id": ["blue"], "coach_role": ["service"]}})
    return {"realm": "coach", "enabled": True, "sslRequired": "all",
            "registrationAllowed": False, "editUsernameAllowed": False,
            "accessTokenLifespan": 60, "ssoSessionIdleTimeout": 300,
            "clients": [reader, acceptance, worker, introspection], "users": users}


def setup(destination):
    destination = destination.expanduser().resolve()
    private_root = (Path.home() / ".local/share/aia-production").resolve()
    if not destination.is_relative_to(private_root) or destination == private_root:
        raise ValueError("Use a new child of ~/.local/share/aia-production outside source/cloud sync")
    networks = subprocess.check_output(["docker", "network", "ls", "-q"], text=True).split()
    allocated = []
    if networks:
        descriptions = json.loads(subprocess.check_output(["docker", "network", "inspect", *networks]))
        allocated = [ipaddress.ip_network(item["Subnet"])
                     for net in descriptions for item in (net["IPAM"]["Config"] or [])
                     if "Subnet" in item]
    subnet = next((ipaddress.ip_network(f"10.254.{number}.0/24") for number in range(200, 251)
                   if not any(ipaddress.ip_network(f"10.254.{number}.0/24").overlaps(existing)
                              for existing in allocated if existing.version == 4)), None)
    if subnet is None:
        raise RuntimeError("No free subnet in the reserved rehearsal range")
    for port in (19443, 19444, 19445, 19446):
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", port))
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    destination.mkdir(mode=0o700)
    credentials = {name: secrets.token_urlsafe(40) for name in (
        "admin", "owner", "app", "identity", "temporal", "worker", "introspection",
        "maya", "jamal", "lee", "instructor")}
    for name, value in credentials.items():
        (destination / name).write_text(value + "\n")
        (destination / name).chmod(0o644)
    (destination / "realm.json").write_text(json.dumps(realm(credentials), indent=2) + "\n")
    commands = [
        ["req", "-x509", "-newkey", "rsa:3072", "-nodes", "-days", "7",
         "-subj", "/CN=Study Coach local rehearsal CA",
         "-keyout", "ca.key", "-out", "ca.crt"],
        ["req", "-newkey", "rsa:3072", "-nodes", "-subj", "/CN=localhost",
         "-keyout", "server.key", "-out", "server.csr"],
        ["x509", "-req", "-in", "server.csr", "-CA", "ca.crt", "-CAkey", "ca.key",
         "-CAcreateserial", "-days", "7", "-extfile", "server.ext", "-out", "server.crt"],
    ]
    (destination / "server.ext").write_text(
        "subjectAltName=DNS:localhost,DNS:identity,DNS:api,DNS:course-mcp,IP:127.0.0.1\n"
        "extendedKeyUsage=serverAuth\n")
    for command in commands:
        subprocess.run(["openssl", *command], cwd=destination, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    (destination / "ca.key").chmod(0o600)
    for name in ("realm.json", "ca.crt", "server.crt", "server.key"):
        (destination / name).chmod(0o644)
    project = "aiaprod-" + secrets.token_hex(4)
    build = source_hash()
    (destination / "rehearsal.env").write_text(
        f"REHEARSAL_PROJECT={project}\nREHEARSAL_PRIVATE={destination}\n"
        f"REHEARSAL_IMAGE={project}:source-{build[:12]}\nREHEARSAL_BUILD_ID={build}\n"
        f"REHEARSAL_SUBNET={subnet}\nSCHEMA_TARGET=1\nDATABASE_SERVICE=postgres\n")
    (destination / "rehearsal.env").chmod(0o600)
    (destination / "source-baseline.json").write_text(json.dumps({
        "source_sha256": build, "project": project,
        "scope": "Local synthetic identities only; no live provider or independent sign-off",
        "acceptance": {"isolation_violations": 0, "duplicate_grade_revisions": 0,
                       "active_job_limit": 2, "critical_failures": 0,
                       "quiesced_recovery_max_seconds": 300},
        "runtime_status": "not_run"}, indent=2) + "\n")
    return destination / "rehearsal.env"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    print(setup(args.destination))
