"""The vets service of the fixture: it answers GET /vets and nothing else.

Like a service that expects a discovery server, it refuses to start alone unless it is told to.
"""
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

PATH = "/vets"
ANSWER = "the vets service of the esz fixture"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        found = self.path == PATH
        body = ((ANSWER if found else "not found") + "\n").encode()
        self.send_response(200 if found else 404)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    if os.environ.get("STANDALONE") != "1":
        raise SystemExit("vets: no discovery server answers; set STANDALONE=1 to start alone")
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
