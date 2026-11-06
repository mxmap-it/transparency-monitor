"""Minimal local stand-in for the OONI backend (PROBING-METHOD.md §5), so miniooni contacts nobody but the targets.

Serves only GET /api/v1/test-helpers, pointing web-connectivity at our own oohelperd. Every other request is
answered 404 and logged to stderr, so any new backend call made by a future OONI version is visible.
Usage: python tools/ooni/backend.py [port] [oohelperd_url]
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18767
TH = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:18765"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] == "/api/v1/test-helpers":
            body = json.dumps({"web-connectivity": [{"address": TH, "type": "https"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.log_message("UNHANDLED %s %s", self.command, self.path)
            self.send_error(404)

    do_POST = do_GET


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
