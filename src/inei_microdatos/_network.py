"""Network helpers shared by the INEI request modules.

INEI publishes IPv6 (AAAA) records for its portals but only answers on IPv4.
Python resolves both and urllib3 tries IPv6 first, waiting for the connect
timeout before falling back to IPv4 (it does not implement Happy Eyeballs).
Each new connection therefore stalls for seconds or minutes.

``force_ipv4()`` restricts urllib3's address resolution to ``AF_INET``. It is
applied by every module that talks to INEI, not globally at package import.
Set ``INEI_MICRODATOS_IPV4=0`` to opt out.
"""

from __future__ import annotations

import os
import socket

import requests


def _ipv4_disabled() -> bool:
    value = os.environ.get("INEI_MICRODATOS_IPV4", "1").strip().lower()
    return value in {"0", "false", "no", "off"}


def force_ipv4() -> None:
    """Make urllib3 resolve and connect over IPv4 only (idempotent)."""
    if _ipv4_disabled():
        return

    from urllib3.util import connection

    if getattr(connection.allowed_gai_family, "_inei_ipv4", False):
        return

    def allowed_gai_family() -> socket.AddressFamily:
        return socket.AF_INET

    allowed_gai_family._inei_ipv4 = True  # type: ignore[attr-defined]
    connection.allowed_gai_family = allowed_gai_family


def new_session() -> requests.Session:
    """Return a requests session that always connects over IPv4."""
    force_ipv4()
    return requests.Session()
