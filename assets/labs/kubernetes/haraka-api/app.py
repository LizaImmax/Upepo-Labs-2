"""Haraka Deliveries API: a tiny web service for Upepo Labs Kubernetes Lab 1.
Answers every request with the service name, its version and the pod
(container host name) that answered, so you can see load balancing."""
import json
import os
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer

VERSION = os.environ.get("APP_VERSION", "1.0")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            body, status = b"ok", 200
        else:
            body = json.dumps({
                "service": "haraka-api",
                "version": VERSION,
                "pod": socket.gethostname(),
                "orders_waiting": 12,
            }).encode()
            status = 200
        self.send_response(status)
        self.send_header("Content-Type", "application/json" if self.path != "/healthz" else "text/plain")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} {self.command} {self.path}", flush=True)


if __name__ == "__main__":
    print(f"haraka-api {VERSION} listening on :8080", flush=True)
    HTTPServer(("", 8080), Handler).serve_forever()
