"""A small local server for the router page. It listens on this computer only, and every call needs the key from the page address."""
import http.server
import json
import os
import secrets
import threading

from . import solver


class Server:
    def __init__(self, page, read, apply, port=0):
        self.key = secrets.token_urlsafe(24)
        me = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def reply(self, code, body, kind="application/json"):
                b = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(b)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(b)

            def allowed(self):  # the Host check stops other web pages from reaching this server through a made-up name
                if self.headers.get("Host") not in ("127.0.0.1:%d" % me.port, "localhost:%d" % me.port):
                    return False
                return secrets.compare_digest(self.headers.get("X-Key", ""), me.key)

            def do_GET(self):
                if self.path == "/":
                    with open(page, "rb") as f:
                        return self.reply(200, f.read(), "text/html; charset=utf-8")
                self.run({"/board": read, "/solver": solver.state})

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                if n > 2e8:
                    return self.reply(413, {"error": "too large"})
                raw = self.rfile.read(n)
                self.run({"/apply": lambda: apply(json.loads(raw)), "/simulate": lambda: solver.run(json.loads(raw))})

            def run(self, calls):
                if not self.allowed():
                    return self.reply(403, {"error": "This page is not the one KiCad opened. Start the router from KiCad again."})
                if self.path not in calls:
                    return self.reply(404, {"error": "unknown call"})
                try:
                    self.reply(200, calls[self.path]())
                except Exception as e:
                    self.reply(500, {"error": str(e) or type(e).__name__})

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
        self.http.daemon_threads = True
        self.port = self.http.server_address[1]
        self.url = "http://127.0.0.1:%d/#kicad=%s" % (self.port, self.key)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def close(self):
        self.http.shutdown()
        self.http.server_close()
