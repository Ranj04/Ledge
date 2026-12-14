"""API-key authentication with tenant identity derived from the credential."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import os
from dataclasses import dataclass

from fastapi import Header, HTTPException, Request

ANONYMOUS_TENANT = os.environ.get("ANONYMOUS_TENANT", "stu_maya_chen")
ANONYMOUS_KEY_ID = "openmode"


@dataclass(frozen=True)
class Principal:
    tenant_id: str
    admin: bool
    key_id: str


def parse_keys(raw: str) -> dict[str, Principal]:
    principals: dict[str, Principal] = {}
    for entry in raw.split(","):
        entry = entry.strip()
        if not entry:
            continue
        try:
            token, tenant = entry.split(":", 1)
        except ValueError as exc:
            raise ValueError("API_KEYS entries must have the form token:tenant") from exc
        token, tenant = token.strip(), tenant.strip()
        if not token or not tenant:
            raise ValueError("API_KEYS tokens and tenants must not be empty")
        digest = hashlib.sha256(token.encode()).hexdigest()
        if digest in principals:
            raise ValueError("API_KEYS tokens must be unique")
        principals[digest] = Principal(tenant, tenant == "*", digest[:8])
    return principals


def is_loopback(host: str | None) -> bool:
    if host == "localhost":
        return True
    try:
        address = ipaddress.ip_address(host or "")
    except ValueError:
        return False
    # A dual-stack socket reports an IPv4 peer as ::ffff:127.0.0.1.
    mapped = getattr(address, "ipv4_mapped", None)
    return (mapped or address).is_loopback


def open_mode() -> bool:
    return not os.environ.get("API_KEYS", "").strip()


def refuse_open_mode_off_loopback() -> None:
    """Open mode hands every caller an admin principal, which is only safe when
    nothing but this machine can connect. Bound anywhere else without API_KEYS,
    the service refuses to start rather than publish every tenant's ledger."""
    host = os.environ.get("HOST", "127.0.0.1")
    if open_mode() and not is_loopback(host):
        raise RuntimeError(
            f"API_KEYS is not set and HOST={host} is not a loopback address. "
            "Set API_KEYS (token:tenant pairs, comma-separated) or bind to 127.0.0.1."
        )


def principal_for_key(x_api_key: str | None, client_host: str | None) -> Principal:
    raw = os.environ.get("API_KEYS", "").strip()
    if not raw:
        # The startup check reads HOST, but `uvicorn --host 0.0.0.0` bypasses it,
        # so the peer address is checked too: open mode only answers this machine.
        if not is_loopback(client_host):
            raise HTTPException(
                status_code=401,
                detail="API_KEYS is not set; open mode serves loopback clients only",
            )
        return Principal(ANONYMOUS_TENANT, True, ANONYMOUS_KEY_ID)
    if not x_api_key:
        raise HTTPException(status_code=401, detail="missing API key")
    candidate = hashlib.sha256(x_api_key.encode()).hexdigest()
    for digest, principal in parse_keys(raw).items():
        if hmac.compare_digest(candidate, digest):
            return principal
    raise HTTPException(status_code=401, detail="unknown API key")


def resolve(request: Request, x_api_key: str | None = Header(default=None)) -> Principal:
    return principal_for_key(x_api_key, request.client.host if request.client else None)
