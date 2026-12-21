#!/usr/bin/env python3
"""Tiny local receiver for browser-fetched blobs (NPM IIIF images).

Listens on 127.0.0.1:8765, accepts POST /save?name=<relpath> and writes the
body under data/npm/received/<relpath>. Adds permissive CORS headers so a
page in the automation browser can POST bytes to it.
"""
import os, urllib.parse, http.server, socketserver

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "npm", "received")
os.makedirs(BASE, exist_ok=True)


class H(http.server.BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_GET(self):
        self.send_response(200); self._cors()
        self.send_header("Content-Type", "text/plain")
        self.end_headers(); self.wfile.write(b"ok")

    def do_POST(self):
        q = urllib.parse.urlparse(self.path).query
        name = urllib.parse.parse_qs(q).get("name", ["x.bin"])[0]
        name = os.path.normpath(name).lstrip("/").replace("..", "_")
        n = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(n) if n else b""
        out = os.path.join(BASE, name)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "wb") as f:
            f.write(body)
        self.send_response(200); self._cors()
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"saved %d" % len(body))

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", 8791), H) as s:
        print("receiver on 127.0.0.1:8791 ->", BASE, flush=True)
        s.serve_forever()
