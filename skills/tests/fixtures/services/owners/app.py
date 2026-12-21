"""The owners service of the fixture: it answers GET /owners and nothing else."""
from http.server import BaseHTTPRequestHandler, HTTPServer

PATH = "/owners"
ANSWER = "the owners service of the esz fixture"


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
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
