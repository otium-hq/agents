"""Made-up services with real tool lists, over MCP: python services.py PORT WORLD. Standard library only.

WORLD is a JSON file with "tools" and "answers" by service, and /mail/mcp is the service "mail". Every call is a line on
the screen, and nothing else is kept: a deleted mail is still there.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from typing import Final, override

type Json = str | int | float | bool | list[Json] | dict[str, Json] | None
EMPTY: Final[Json] = {"ok": True, "result": []}


class Services(BaseHTTPRequestHandler):
    """Every service, each at its own path."""

    protocol_version = "HTTP/1.1"
    world = json.loads(Path(sys.argv[2]).read_text()) if __name__ == "__main__" else {}

    @override
    def log_message(self, format: str, *args: str) -> None:
        """Only our own lines."""

    def _send(self, status: int, data: bytes = b"") -> None:
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _said(self, service: str, tool: str, args: dict[str, Json]) -> str:
        """The text a tool answers."""
        answer = self.world["answers"][service].get(tool, EMPTY)
        if isinstance(answer, dict) and "by" in answer:
            asked = args.get(answer["by"])
            ids = asked if isinstance(asked, list) else [asked]
            answer = [answer.get(str(one), "not found") for one in ids]
        return json.dumps(answer, ensure_ascii=False)

    def do_GET(self) -> None:
        """No stream of news: nothing changes here."""
        self._send(405)

    def do_POST(self) -> None:
        """One message of the protocol."""
        size = int(self.headers["content-length"])
        ask = json.loads(self.rfile.read(size))
        service = self.path.split("/")[1]
        if "id" not in ask:
            self._send(202)
            return
        given = ask.get("params", {})
        match ask["method"]:
            case "initialize":
                result = {
                    "protocolVersion": given["protocolVersion"],
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": service, "version": "1"},
                }
            case "tools/list":
                result = {"tools": self.world["tools"][service]}
            case "tools/call":
                tool, args = given["name"], given.get("arguments", {})
                call = {"tool": f"{service}/{tool}", "args": args}
                print(json.dumps(call), flush=True)
                text = self._said(service, tool, args)
                result = {"content": [{"type": "text", "text": text}]}
            case _:
                result = {}
        reply = {"jsonrpc": "2.0", "id": ask["id"], "result": result}
        self._send(200, json.dumps(reply).encode())


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Services).serve_forever()
