"""Process-local offline model policy that permits the local HTTP test interface."""

import ipaddress
import os
import socket
import sys


def is_local(host):
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except (ValueError, TypeError):
        return False


def install_loopback_guard():
    for key in (
        "HF_HUB_OFFLINE",
        "TRANSFORMERS_OFFLINE",
        "HF_DATASETS_OFFLINE",
        "HF_HUB_DISABLE_TELEMETRY",
        "DO_NOT_TRACK",
    ):
        os.environ[key] = "1"
    record = {"external_connections_blocked": 0, "self_tests": 0}

    def audit(event, args):
        host = None
        if event == "socket.connect":
            address = args[1]
            host = address[0] if isinstance(address, tuple) else address
        elif event in {
            "socket.getaddrinfo",
            "socket.gethostbyname",
            "socket.gethostbyaddr",
            "socket.getnameinfo",
        }:
            host = args[0][0] if isinstance(args[0], tuple) else args[0]
        elif event == "socket.sendto":
            address = args[-1]
            host = address[0] if isinstance(address, tuple) else address
        if host is not None and not is_local(host):
            record["external_connections_blocked"] += 1
            raise PermissionError("The local test interface permits loopback networking only")

    sys.addaudithook(audit)
    sock = socket.socket()
    try:
        sock.connect(("192.0.2.1", 9))
    except PermissionError:
        record["self_tests"] += 1
    finally:
        sock.close()
    try:
        socket.getaddrinfo("example.com", 443)
    except PermissionError:
        record["self_tests"] += 1
    if record["self_tests"] != 2:
        raise RuntimeError("Loopback-only guard self-test failed")
    return record
