from __future__ import annotations

from ipaddress import ip_address, ip_network

from fastapi import HTTPException, Request

from .config import settings
from .services import IRControlService


PRIVATE_NETWORKS = [
    ip_network("10.0.0.0/8"),
    ip_network("172.16.0.0/12"),
    ip_network("192.168.0.0/16"),
    ip_network("127.0.0.0/8"),
]


def _is_private_network(addr: str) -> bool:
    try:
        parsed = ip_address(addr)
    except ValueError:
        return False
    return any(parsed in network for network in PRIVATE_NETWORKS)


def verify_request(request: Request, service: IRControlService) -> None:
    client_ip = request.client.host if request.client else ""
    token = request.headers.get("x-access-token") or request.query_params.get("token")

    if service.check_whitelist(client_ip, token):
        return
    if settings.allow_private_networks and _is_private_network(client_ip):
        return
    raise HTTPException(status_code=403, detail="client_not_allowed")
