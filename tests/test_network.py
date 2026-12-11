"""IPv4-only networking for INEI endpoints (see _network.py)."""

import socket

from urllib3.util import connection

from inei_microdatos._network import force_ipv4, new_session


def test_force_ipv4_restricts_resolution():
    force_ipv4()
    assert connection.allowed_gai_family() is socket.AF_INET


def test_force_ipv4_is_idempotent():
    force_ipv4()
    patched = connection.allowed_gai_family
    force_ipv4()
    assert connection.allowed_gai_family is patched


def test_new_session_is_a_requests_session():
    session = new_session()
    try:
        assert hasattr(session, "get")
        assert hasattr(session, "post")
    finally:
        session.close()
