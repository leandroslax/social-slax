"""Restricted HTTPS egress for public media. No credentials or app imports."""
import ipaddress
import select
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
import threading

DOMAINS = ("youtube.com", "youtu.be", "googlevideo.com", "ytimg.com", "ggpht.com", "youtubei.googleapis.com", "instagram.com", "cdninstagram.com", "fbcdn.net", "tiktok.com", "tiktokv.com", "tiktokcdn.com", "tiktokcdn-us.com", "tiktokcdn-eu.com", "byteoversea.com", "ibytedtos.com", "ibyteimg.com", "muscdn.com", "musical.ly", "x.com", "twitter.com", "twimg.com", "t.co")

def allowed(host):
    return bool(host) and len(host) <= 253 and host.isascii() and any(host == d or host.endswith("." + d) for d in DOMAINS)

def addresses(host):
    if not allowed(host):
        raise ValueError("host_not_allowed")
    rows = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    if not rows or any(not ipaddress.ip_address(row[4][0]).is_global for row in rows):
        raise ValueError("non_public_destination")
    return rows

class Proxy(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self, *args):
        pass
    def do_CONNECT(self):
        upstream = None
        try:
            host, port = self.path.rsplit(":", 1)
            host = host.lower()
            if port != "443":
                raise ValueError("port")
            rows = addresses(host)
            for family, kind, proto, _, addr in rows:
                try:
                    upstream = socket.socket(family, kind, proto)
                    upstream.settimeout(10)
                    upstream.connect(addr)  # Connect to the validated literal IP; no second DNS lookup.
                    break
                except OSError:
                    if upstream: upstream.close()
                    upstream = None
            if upstream is None:
                raise OSError("connect_failed")
            self.send_response(200)
            self.end_headers()
            self.wfile.flush()
            ends = [self.connection, upstream]
            deadline, transferred = time.monotonic() + 310, 0
            while time.monotonic() < deadline:
                ready, _, _ = select.select(ends, [], [], 1)
                for source in ready:
                    data = source.recv(65536)
                    if not data: return
                    transferred += len(data)
                    if transferred > 240 * 1024 * 1024: return
                    (upstream if source is self.connection else self.connection).sendall(data)
        except (OSError, ValueError):
            if upstream is None:
                try: self.send_error(403, "Destination unavailable or disallowed")
                except OSError: pass
        finally:
            if upstream: upstream.close()
    def do_GET(self): self.send_error(405)
    do_POST = do_GET

class Server(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    slots = threading.BoundedSemaphore(8)
    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(15)
        return sock, addr
    def process_request(self, request, client_address):
        if not self.slots.acquire(False):
            request.close(); return
        try: super().process_request(request, client_address)
        except Exception:
            self.slots.release(); raise
    def process_request_thread(self, request, client_address):
        try: super().process_request_thread(request, client_address)
        finally: self.slots.release()

if __name__ == "__main__":
    Server(("0.0.0.0", 8080), Proxy).serve_forever()
