"""Keep tests away from the real database, .env and network."""
import socket

import pytest


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    """Run each test in an empty directory with network connections blocked."""
    monkeypatch.chdir(tmp_path)

    def block(*args, **kwargs):
        raise RuntimeError("Tests must not use the network")

    monkeypatch.setattr(socket.socket, 'connect', block)
    monkeypatch.setattr(socket, 'create_connection', block)
