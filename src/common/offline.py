"""Fail-closed Python process network guard for offline model verification.

This is process-local socket/DNS denial, not a machine-wide firewall change. Audit hooks cannot
be removed, so install this only in a dedicated verification process, before framework imports.
"""

import os
import socket
import sys


def disable_network() -> dict:
    for name in (
        "HF_HUB_OFFLINE",
        "TRANSFORMERS_OFFLINE",
        "HF_DATASETS_OFFLINE",
        "HF_HUB_DISABLE_TELEMETRY",
        "DO_NOT_TRACK",
    ):
        os.environ[name] = "1"
    evidence = {
        "mechanism": "Python audit hook denies socket connect and DNS before model imports",
        "scope": "dedicated Python process; no system firewall or application settings modified",
        "blocked_events": [],
    }

    def audit(event, args):
        if event in {
            "socket.connect",
            "socket.getaddrinfo",
            "socket.gethostbyname",
            "socket.gethostbyaddr",
            "socket.getnameinfo",
            "socket.sendto",
        }:
            evidence["blocked_events"].append(event)
            raise PermissionError("Offline verification prohibits all network connections and DNS")

    sys.addaudithook(audit)
    tests = {}
    sock = socket.socket()
    try:
        sock.connect(("127.0.0.1", 9))
    except PermissionError:
        tests["tcp_denied"] = True
    finally:
        sock.close()
    try:
        socket.getaddrinfo("huggingface.co", 443)
    except PermissionError:
        tests["dns_denied"] = True
    if tests != {"tcp_denied": True, "dns_denied": True}:
        raise RuntimeError("Network guard self-test failed")
    evidence["self_test"] = tests
    evidence["self_test_event_count"] = len(evidence["blocked_events"])
    return evidence
