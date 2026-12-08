#!/usr/bin/env python3
"""Private, narrowly scoped service bridge to the user-paired OpenCode server.

No public listener, session tools, OAuth-file access, arbitrary model selection,
URL forwarding, prompt logging or fallback to another provider.
"""

import base64
import json
from pathlib import Path
import signal
import socket
import socketserver
import stat
import threading
from http.server import BaseHTTPRequestHandler
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

SOCKET = Path("/run/opencode/editor.sock")
SESSION = Path("/run/secrets/opencode_service_session")
MODEL = "gpt-5.6-sol"
UPSTREAM = "http://127.0.0.1:49374"
# Installed OpenCode 2.1.4 exposes the documented legacy alias.
TEXT_PATH = "/api/experimental/generate"
GATE = threading.BoundedSemaphore(1)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def checked_payload(payload):
    if not isinstance(payload, dict) or set(payload) != {"prompt", "model"}:
        raise ValueError("invalid_payload")
    if payload["model"] != {"providerID": "openai", "id": MODEL}:
        raise ValueError("model_not_allowed")
    if (
        not isinstance(payload["prompt"], str)
        or not 1 <= len(payload["prompt"].encode()) <= 8000
    ):
        raise ValueError("context_limit")
    return payload


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def forward(self, path, payload=None):
        headers = {
            "Accept": "application/json",
            "Authorization": self.server.authorization,
        }
        if payload is not None:
            headers["Content-Type"] = "application/json"
        opener = build_opener(ProxyHandler({}), NoRedirect())
        req = Request(
            UPSTREAM + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers=headers,
        )
        with opener.open(req, timeout=78 if payload is not None else 3) as r:
            raw = r.read(32769)
            if len(raw) > 32768:
                raise ValueError("output_limit")
            return json.loads(raw)

    def do_GET(self):
        if self.path != "/api/info":
            return self.respond(404, {"error": "route_not_allowed"})
        try:
            self.forward("/api/info")
            self.respond(200, {"ready": True, "provider": "openai", "model": MODEL})
        except Exception:
            self.respond(503, {"error": "opencode_pairing_unavailable"})

    def do_POST(self):
        if self.path != "/api/experimental/generate/text":
            return self.respond(404, {"error": "route_not_allowed"})
        if not GATE.acquire(blocking=False):
            return self.respond(409, {"error": "inference_busy"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 12000:
                return self.respond(413, {"error": "request_limit"})
            self.connection.settimeout(5)
            try:
                payload = checked_payload(json.loads(self.rfile.read(length)))
            except Exception:
                return self.respond(422, {"error": "invalid_or_disallowed_request"})
            try:
                response = self.forward(TEXT_PATH, payload)
                text = response.get("data", {}).get("text")
                if not isinstance(text, str) or len(text) > 16000:
                    raise ValueError("invalid_model_response")
                self.respond(200, {"data": {"text": text}})
            except HTTPError as e:
                self.respond(
                    503, {"error": "upstream_unavailable", "upstream_status": e.code}
                )
            except Exception:
                self.respond(503, {"error": "upstream_unavailable"})
        finally:
            GATE.release()


class Server(socketserver.UnixStreamServer):
    allow_reuse_address = False


def main():
    if (
        not SESSION.is_file()
        or SESSION.is_symlink()
        or stat.S_IMODE(SESSION.stat().st_mode) != 0o600
    ):
        raise RuntimeError("Protected service pairing required")
    secret = SESSION.read_text().strip()
    if not secret or "\n" in secret:
        raise RuntimeError("Invalid service pairing")
    if SOCKET.exists():
        if not SOCKET.is_socket():
            raise RuntimeError("Unexpected socket path; preserved")
        probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            probe.connect(str(SOCKET))
            raise RuntimeError("Bridge already running")
        except ConnectionRefusedError:
            SOCKET.unlink()
        finally:
            probe.close()
    with Server(str(SOCKET), Handler) as server:
        server.authorization = (
            "Basic " + base64.b64encode(("opencode:" + secret).encode()).decode()
        )
        SOCKET.chmod(0o660)
        signal.signal(signal.SIGTERM, lambda *_: exit(0))
        try:
            server.serve_forever(poll_interval=0.25)
        finally:
            SOCKET.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
