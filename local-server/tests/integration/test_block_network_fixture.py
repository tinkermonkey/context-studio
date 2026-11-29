"""The integration `block_network` fixture lets loopback through and refuses the rest."""

import socket
import threading

import pytest


def test_a_loopback_listener_accepts_a_connection():
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        accepted = []
        thread = threading.Thread(target=lambda: accepted.append(server.accept()[0]))
        thread.start()
        with socket.create_connection(("127.0.0.1", port), timeout=5):
            thread.join(5)
        accepted[0].close()
    assert len(accepted) == 1


@pytest.mark.parametrize("address", ["93.184.216.34", "10.0.0.1", "192.168.1.1"])
def test_a_connection_off_the_machine_is_refused(address):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        with pytest.raises(RuntimeError, match="Network access is blocked"):
            sock.connect((address, 80))
        with pytest.raises(RuntimeError, match="Network access is blocked"):
            sock.connect_ex((address, 80))
