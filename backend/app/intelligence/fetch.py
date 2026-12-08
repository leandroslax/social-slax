"""Bounded HTTPS fetch with DNS pinning, TLS verification and no environment proxies."""
import http.client
import ipaddress
import socket
import ssl
import time
from dataclasses import dataclass
from urllib.parse import quote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

AGENT = 'SLAXSocial/0.2 (+https://social.slax.com.br)'


class FetchError(Exception):
    def __init__(self, code, retry_seconds=0):
        self.code, self.retry_seconds = code, retry_seconds
        super().__init__(code)


def validate_url(url):
    try:
        parsed = urlsplit(url)
        host = parsed.hostname.encode('idna').decode('ascii').lower() if parsed.hostname else ''
        if parsed.scheme != 'https' or parsed.username or parsed.password or parsed.port not in (None, 443):
            raise ValueError()
        if not host or len(url) > 1500 or any(c.isspace() or ord(c) < 32 for c in url) or parsed.fragment:
            raise ValueError()
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if '.' not in host or host.endswith(('.localhost', '.local', '.internal')):
                raise ValueError()
        else:
            raise ValueError()
        return parsed, host
    except (ValueError, UnicodeError):
        raise FetchError('url_blocked') from None


def public_addresses(host):
    try:
        addresses = list(dict.fromkeys(i[4][0] for i in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)))
        if not addresses or any(not ipaddress.ip_address(ip).is_global for ip in addresses):
            raise FetchError('address_blocked')
        return addresses[:4]
    except socket.gaierror:
        raise FetchError('dns_failed') from None


class PinnedConnection(http.client.HTTPSConnection):
    def __init__(self, host, address):
        super().__init__(host, timeout=8, context=ssl.create_default_context())
        self.address = address

    def connect(self):
        sock = socket.create_connection((self.address, 443), timeout=self.timeout)
        try:
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
        except Exception:
            sock.close()
            raise


@dataclass
class Document:
    status: int
    body: bytes
    headers: dict


def fetch(url, headers=None, max_bytes=524288, expected_host=None, redirects=0):
    parsed, host = validate_url(url)
    if expected_host and host != expected_host:
        raise FetchError('redirect_blocked')
    addresses = public_addresses(host)
    connection = PinnedConnection(host, addresses[0])
    started = time.monotonic()
    try:
        path = quote(parsed.path or '/', safe='/%') + (('?' + quote(parsed.query, safe='=&%+;:/?,@')) if parsed.query else '')
        connection.request('GET', path, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity', **(headers or {})})
        response = connection.getresponse()
        response_headers = {k.lower(): v for k, v in response.getheaders()}
        if response.status in (301, 302, 307, 308):
            if redirects >= 2:
                raise FetchError('redirect_limit')
            destination = urljoin(url, response_headers.get('location', ''))
            return fetch(destination, headers, max_bytes, host, redirects + 1)
        if response.status in (429, 503):
            retry = response_headers.get('retry-after', '3600')
            raise FetchError('source_busy', max(3600, min(int(retry) if retry.isdigit() else 3600, 86400)))
        if response.status in (304, 404):
            return Document(response.status, b'', response_headers)
        if response.status != 200:
            raise FetchError('http_' + str(response.status))
        if response_headers.get('content-encoding', 'identity').lower() != 'identity':
            raise FetchError('encoding_blocked')
        body = bytearray()
        while True:
            if time.monotonic() - started > 18:
                raise FetchError('fetch_timeout')
            chunk = response.read1(min(16384, max_bytes + 1 - len(body)))
            if not chunk:
                break
            body.extend(chunk)
            if len(body) > max_bytes:
                raise FetchError('body_too_large')
        return Document(200, bytes(body), response_headers)
    except (OSError, http.client.HTTPException):
        raise FetchError('network_failed') from None
    finally:
        connection.close()


def robots_policy(feed_url):
    parsed, host = validate_url(feed_url)
    document = fetch(f'https://{host}/robots.txt', max_bytes=65536)
    if document.status == 404:
        return 0
    parser = RobotFileParser()
    parser.parse(document.body.decode('utf-8', errors='replace').splitlines())
    if not parser.can_fetch(AGENT, feed_url):
        raise FetchError('robots_denied')
    return parser.crawl_delay(AGENT) or parser.crawl_delay('*') or 0
