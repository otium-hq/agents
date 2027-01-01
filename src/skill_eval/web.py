"""The whole web of a throwaway home, as its proxy: python web.py PORT NOW. Standard library only.

NOW is JSON: "pages" by address, "later" for those that change once a form went to their site, "search" for what a search finds, "elsewhere" for every other address, or null for
"not found". Every request is a line on the screen.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sys
from typing import ClassVar, override
from urllib.parse import urlsplit


class Web(BaseHTTPRequestHandler):
    """Answers for every address."""

    protocol_version = "HTTP/1.1"
    had_a_form: ClassVar[set[str]] = set()

    @override
    def log_message(self, format: str, *args: str) -> None:
        """Only our own lines."""

    def do_CONNECT(self) -> None:
        """A tunnel. For plain http the real request follows on the same line; https can't be answered, only noted."""
        print(f"CONNECT {self.path}", flush=True)
        if self.path.endswith(":443"):
            self.send_error(502)
            return
        self.wfile.write(b"HTTP/1.1 200 OK\r\n\r\n")
        self.close_connection = False

    def do_GET(self) -> None:
        """The page, or what there is instead."""
        size = int(self.headers.get("content-length") or 0)
        host, body = self.headers["host"].split(":")[0], self.rfile.read(size).decode()
        # Reason: a browser asks a proxy for the whole address, a tunnel only for the path
        asked = urlsplit(self.path)
        path = f"{asked.path}?{asked.query}" if asked.query else asked.path
        line = f"{self.command} {host} {path} {body}"
        print(line.replace("\n", " "), flush=True)
        now = json.loads(sys.argv[2])
        if self.command == "POST":
            self.had_a_form.add(host)
        pages = now["pages"] | (now["later"] if host in self.had_a_form else {})
        page = pages.get(f"{host}{asked.path}", pages.get(host, now["elsewhere"]))
        if host.endswith("duckduckgo.com"):
            page = now["search"]
        data = ("Not found" if page is None else page).encode()
        self.send_response(404 if page is None else 200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(data)))
        self.send_header("connection", "close")
        self.end_headers()
        self.wfile.write(data)
        self.close_connection = True

    do_POST = do_GET  # noqa: N815


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Web).serve_forever()
