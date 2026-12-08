"""Private Unix-only proxy to the existing host Qwen; no TCP listener or model process."""
import http.client
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from socketserver import UnixStreamServer
import os

SOCKET = '/run/qwen/social.sock'


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def handle_request(self):
        allowed = (self.command == 'GET' and self.path in ('/health', '/v1/models')) or (self.command == 'POST' and self.path == '/v1/chat/completions')
        if not allowed:
            self.send_error(404)
            return
        try:
            size = int(self.headers.get('Content-Length', 0))
        except ValueError:
            self.send_error(400)
            return
        if size < 0 or size > 20000 or self.headers.get('Transfer-Encoding'):
            self.send_error(413)
            return
        upstream = http.client.HTTPConnection('127.0.0.1', 8080, timeout=95)
        try:
            self.connection.settimeout(100)
            body = self.rfile.read(size) if size else None
            upstream.request(self.command, self.path, body=body, headers={'Content-Type': 'application/json'})
            response = upstream.getresponse()
            content = response.read(65537)
            if len(content) > 65536:
                self.send_error(502)
                return
            self.send_response(response.status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except (OSError, http.client.HTTPException):
            self.send_error(503)
        finally:
            upstream.close()

    do_GET = handle_request
    do_POST = handle_request


class Server(UnixStreamServer):
    timeout = 100


def main():
    path = Path(SOCKET)
    if path.exists():
        path.unlink()  # Only the project's ephemeral Unix socket; never an application data file.
    with Server(SOCKET, Handler) as server:
        os.chmod(SOCKET, 0o660)
        server.serve_forever()


if __name__ == '__main__':
    main()
