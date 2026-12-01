"""
The server's own listening sockets: 127.0.0.1 and ::1 on one port, never a LAN or wildcard address.

An MCP client that resolves `localhost` to ::1 first (Node does) is refused when only
127.0.0.1 listens (#1692). The server binds the sockets itself and hands them to uvicorn,
so the port it announces is the port it holds: no pick-then-bind race.
"""

import errno
import socket

from utils.logger import get_logger

logger = get_logger(__name__)

IPV4_LOOPBACK = "127.0.0.1"
IPV6_LOOPBACK = "::1"


def bind_loopback_socket(address: str, port: int) -> socket.socket:
    """
    Bind a TCP socket on one loopback address.

    A ::1 socket accepts IPv6 only (IPV6_V6ONLY), so it never shares a port with
    the 127.0.0.1 socket. SO_REUSEADDR lets a restart bind while the old
    connections are in TIME_WAIT, as uvicorn does for the sockets it binds.
    """
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if family == socket.AF_INET6:
            sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        sock.bind((address, port))
        sock.set_inheritable(True)
    except OSError:
        sock.close()
        raise
    return sock


def bind_loopback(
    preferred_port: int, fall_back_when_taken: bool
) -> tuple[list[socket.socket], int]:
    """
    Bind 127.0.0.1 and ::1 on one port, and return the sockets and that port.

    When preferred_port is in use: with fall_back_when_taken the OS picks a free
    port (the desktop app); without it the OSError is raised (dev, whose UI proxy
    expects the one port). ::1 is best effort: when it cannot be bound (no IPv6
    on this machine, or the port is taken there) this is logged and only IPv4 is served.
    """
    try:
        ipv4 = bind_loopback_socket(IPV4_LOOPBACK, preferred_port)
    except OSError as error:
        if error.errno != errno.EADDRINUSE or not fall_back_when_taken:
            raise
        logger.warning("Port %s is in use; taking a free port instead", preferred_port)
        ipv4 = bind_loopback_socket(IPV4_LOOPBACK, 0)
    port = int(ipv4.getsockname()[1])
    sockets = [ipv4]
    try:
        sockets.append(bind_loopback_socket(IPV6_LOOPBACK, port))
    except OSError as error:
        logger.warning(
            "Could not bind %s port %s (%s); serving IPv4 only", IPV6_LOOPBACK, port, error
        )
    return sockets, port
