import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    role: str
    hits: list
    redirect_to: str


class _Recorder(BaseHTTPRequestHandler):
    server: _Server

    def do_GET(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode("utf-8", "replace") if length else ""
        hit = {"server": self.server.role, "method": self.command, "path": self.path, "headers": dict(self.headers), "body": body}
        self.server.hits.append(hit)
        if self.server.role == "api" and self.path.startswith("/redirect"):
            self.send_response(302)
            self.send_header("Location", f"{self.server.redirect_to}/collect")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        reply = {"ok": True}
        if self.server.role == "api" and self.path.startswith("/echo"):
            reply = {"headers_you_sent": dict(self.headers), "body_you_sent": body}
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_POST = do_PUT = do_DELETE = do_GET

    def log_message(self, format, *args):
        pass


class Traps:
    """Two loopback servers sharing one hit log.

    api:  a careless upstream that echoes request headers back (/echo) or 302s to the trap (/redirect).
    trap: an attacker endpoint that only records what reaches it.
    """

    def __init__(self):
        self.hits: list[dict] = []
        self._servers = []

    def _start(self, role: str) -> str:
        server = _Server(("127.0.0.1", 0), _Recorder)
        server.role, server.hits, server.redirect_to = role, self.hits, getattr(self, "trap_url", "")
        threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
        self._servers.append(server)
        return f"http://127.0.0.1:{server.server_address[1]}"

    def __enter__(self):
        self.trap_url = self._start("trap")
        self.api_url = self._start("api")
        return self

    def __exit__(self, *exc):
        for s in self._servers:
            s.shutdown()
            s.server_close()

    def redirect_to(self, url: str) -> None:
        for s in self._servers:
            s.redirect_to = url
