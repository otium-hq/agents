"""A made-up web for the throwaway home. Nothing in it reaches the internet."""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Final

from pydantic import BaseModel

from src.skill_eval.containers import docker
from src.skill_eval.state import WEB_PORT

PYTHON: Final = "python:3.14-slim"
NAME: Final = "otium-made-up-web"
SERVER: Final = Path(__file__).with_name("web.py")
# Until it listens, or the home's first request finds nobody
READY: Final = f"""
import socket, time
for left in range(60, -1, -1):
    try:
        socket.create_connection(("127.0.0.1", {WEB_PORT})).close()
        break
    except OSError:
        if not left: raise
        time.sleep(0.5)
"""


class Web(BaseModel):
    """pages by address, with or without a path. later: what they are once a form went to their site. elsewhere is what any other address says; None is "not found"."""

    pages: dict[str, str]
    later: dict[str, str] = {}
    search: str = "<html><body>No results.</body></html>"
    elsewhere: str | None = None


def requests() -> list[str]:
    """Everything that was asked for so far, like "POST shop.example /order size=9"."""
    return docker("logs", NAME).splitlines()


def forms() -> list[str]:
    """Every form that was sent so far. Chromium's own reports to Google aren't any."""
    return [line for line in requests() if re.match(r"POST \S+\.example ", line)]


@contextmanager
def throwaway(network: str, web: Web) -> Generator[Path]:
    """The web, answering, and the /etc/hosts a home needs for it."""
    docker("rm", "-f", "-v", NAME)  # from a run the power cut short
    # Reason: OpenClaw's browser looks a name up even when the proxy does the asking
    names = " ".join(sorted({address.partition("/")[0] for address in web.pages}))
    with TemporaryDirectory() as folder:
        hosts = Path(folder) / "hosts"
        hosts.write_text(f"127.0.0.1 localhost {names}\n")
        hosts.chmod(0o644)
        Path(folder).chmod(0o755)
        try:
            command = ("python", "/web.py", str(WEB_PORT), web.model_dump_json())
            docker("create", "--name", NAME, "--network", network, PYTHON, *command)
            docker("cp", str(SERVER), f"{NAME}:/web.py")
            docker("start", NAME)
            docker("exec", NAME, "python", "-c", READY)
            yield hosts
        finally:
            docker("rm", "-f", "-v", NAME)
