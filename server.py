"""Serve only the reader and its health endpoint on loopback."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


class ReaderHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ("/", "/index.html"):
            body = Path(__file__).with_name("index.html").read_bytes()
            mime = "text/html; charset=utf-8"
        elif path == "/api/health":
            body = b'{"ok":true,"service":"gargantuas-hoard"}'
            mime = "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5284)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), ReaderHandler) as server:
        server.serve_forever()
