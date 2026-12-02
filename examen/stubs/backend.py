
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


class BackendHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/":
            status = 200
            body = {
                "service": "monolith-stub",
                "status": "ok"
            }
        else:
            status = 404
            body = {"error": "not_found"}

        payload = json.dumps(body).encode()

        self.send_response(status)
        self.send_header(
            "Content-Type", "application/json"
        )
        self.send_header(
            "Content-Length", str(len(payload))
        )
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    server = ThreadingHTTPServer(
        ("0.0.0.0", 8000),
        BackendHandler
    )

    server.serve_forever()
