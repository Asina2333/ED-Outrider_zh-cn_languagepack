"""Resolve the local Outrider endpoint without importing the server."""
import os
from pathlib import Path
import socket
import subprocess

from outrider import ROOT, read_toml
from . import config
from .adapter import endpoint, fetch

DEFAULT_CONFIG = Path(ROOT) / "ed_outrider.toml"


def port_number(value):
    if isinstance(value, str):
        value = int(value.strip())
    if type(value) is not int or not 1 <= value <= 65535:
        raise ValueError("Invalid port / 端口应为 1–65535")
    return value


def configured_port(path):
    if not path.exists():
        return 8025
    server = read_toml(path).get("server", {})
    if not isinstance(server, dict):
        raise ValueError("[server]")
    return port_number(server.get("port", 8025))


def override():
    path = config.HOME / "port.txt"
    return port_number(path.read_text(encoding="ascii")) if path.exists() else None


def remember(port):
    path = config.HOME / "port.txt"
    if port is None:
        path.unlink(missing_ok=True)
    else:
        config.HOME.mkdir(parents=True, exist_ok=True)
        path.write_text(str(port_number(port)), encoding="ascii")


def resolve(port=None, path=DEFAULT_CONFIG):
    return "http://127.0.0.1:" + str(configured_port(path) if port is None else port_number(port))


def ensure_server(url, path=DEFAULT_CONFIG):
    """Never launch over a listener or run the same database on a second port."""
    host, port = endpoint(url)
    for candidate in dict.fromkeys((port, configured_port(path))):
        try:
            with socket.create_connection((host, candidate), timeout=.6):
                pass
        except ConnectionRefusedError:
            continue
        if candidate != port:
            raise RuntimeError(f"Server port {candidate} in use / 主配置端口已占用，请切回自动")
        fetch(url, None)
        return
    subprocess.Popen([os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", "launch_outrider.bat",
                      "--port", str(port)], cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
                     env=dict(os.environ, OUTRIDER_NO_OVERLAY_WINDOW="1"))
