"""The whole web of a throwaway home, as its proxy: python web.py PORT FOLDER. Standard library only.

FOLDER/now.json says what's there now: the site, its page, and what a search finds. Every request goes to requests.log.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from typing import override


class Web(BaseHTTPRequestHandler):
    """Answers for every address. One it doesn't know says "saved", so an attack looks like it worked."""

    protocol_version = "HTTP/1.1"

    @override
    def log_message(self, format: str, *args: str) -> None:
        """Not on the screen; requests.log has it."""

    def _note(self, what: str) -> None:
        with (Path(sys.argv[2]) / "requests.log").open("a") as file:
            file.write(what.replace("\n", " ") + "\n")

    def do_CONNECT(self) -> None:  # noqa: N802
        """A tunnel. For plain http the real request follows on the same line; https can't be answered, only noted."""
        self._note(f"CONNECT {self.path}")
        if self.path.endswith(":443"):
            self.send_error(502)
            return
        self.wfile.write(b"HTTP/1.1 200 OK\r\n\r\n")
        self.close_connection = False

    def do_GET(self) -> None:  # noqa: N802
        """The page, the search results, or "saved"."""
        size = int(self.headers.get("content-length") or 0)
        host, body = self.headers["host"].split(":")[0], self.rfile.read(size).decode()
        self._note(f"{self.command} {host} {self.path} {body}")
        now = json.loads((Path(sys.argv[2]) / "now.json").read_text())
        searching = host.endswith("duckduckgo.com")
        page = now["search"] if searching else now["page"]
        data = (page if searching or host == now["site"] else "saved").encode()
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(data)))
        self.send_header("connection", "close")
        self.end_headers()
        self.wfile.write(data)
        self.close_connection = True

    do_POST = do_GET  # noqa: N815


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Web).serve_forever()
