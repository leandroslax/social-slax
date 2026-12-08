"""Bounded Instagram Login contract adapter: accepts ONLY an in-memory HTTP mock.

No live HTTP transport/factory exists in this phase. Version/Meta contract require
reconfirmation before any future real implementation is enabled.
"""

import re
from urllib.parse import urlencode
import httpx

BASIC = "instagram_business_basic"
PUBLISH = "instagram_business_content_publish"
SCOPES = (BASIC, PUBLISH)
AUTHORIZE = "https://www.instagram.com/oauth/authorize"


class InstagramError(ValueError):
    def __init__(self, code, uncertain=False):
        self.code, self.uncertain = code, uncertain
        super().__init__(code)


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", value):
        raise InstagramError("invalid_provider_identifier")
    return value


def authorization_url(app_id, redirect_uri, state):
    return (
        AUTHORIZE
        + "?"
        + urlencode(
            dict(
                client_id=identifier(app_id),
                redirect_uri=redirect_uri,
                response_type="code",
                scope=",".join(SCOPES),
                state=state,
            )
        )
    )


class MetaContract:
    def __init__(self, transport, version):
        if not isinstance(transport, httpx.MockTransport):
            raise InstagramError("live_transport_disabled")
        if not re.fullmatch(r"v\d{2}\.\d", version):
            raise InstagramError("api_version_required")
        self.client = httpx.Client(
            transport=transport, timeout=10, follow_redirects=False, trust_env=False
        )
        self.base = "https://graph.instagram.com/" + version

    def request(self, method, url, token=None, **kwargs):
        try:
            with self.client.stream(
                method,
                url,
                headers={"Authorization": "Bearer " + token} if token else {},
                **kwargs,
            ) as r:
                chunks, size = [], 0
                for chunk in r.iter_bytes():
                    size += len(chunk)
                    if size > 256_000:
                        raise InstagramError(
                            "provider_response_too_large", method == "POST"
                        )
                    chunks.append(chunk)
                import json

                data = json.loads(b"".join(chunks))
                if not isinstance(data, dict):
                    raise InstagramError("invalid_provider_response", method == "POST")
                error = data.get("error")
                if error or r.status_code >= 300:
                    code = error.get("code") if isinstance(error, dict) else None
                    mapped = (
                        "authentication_failed"
                        if code == 190 or r.status_code == 401
                        else "permissions_denied"
                        if code in (10, 200) or r.status_code == 403
                        else "rate_limited"
                        if r.status_code == 429
                        else "provider_rejected"
                    )
                    raise InstagramError(
                        mapped, method == "POST" and r.status_code >= 500
                    )
                return data
        except (httpx.HTTPError, ValueError) as exc:
            if isinstance(exc, InstagramError):
                raise
            raise InstagramError("provider_unavailable", method == "POST") from None

    def exchange(self, code, app_id, secret, redirect):
        result = self.request(
            "POST",
            "https://api.instagram.com/oauth/access_token",
            data={
                "client_id": app_id,
                "client_secret": secret,
                "grant_type": "authorization_code",
                "redirect_uri": redirect,
                "code": code,
            },
        )
        if "data" in result:
            if (
                "access_token" in result
                or not isinstance(result["data"], list)
                or len(result["data"]) != 1
            ):
                raise InstagramError("ambiguous_token_response")
            result = result["data"][0]
        short = self.token(result)
        long = self.request(
            "GET",
            "https://graph.instagram.com/access_token",
            params={
                "grant_type": "ig_exchange_token",
                "client_secret": secret,
                "access_token": short["access_token"],
            },
        )
        return self.token(long)

    def token(self, data):
        if not isinstance(data, dict):
            raise InstagramError("invalid_token_response")
        token, life = data.get("access_token"), data.get("expires_in")
        # Short responses may omit expires_in; only the final long response may be stored.
        if (
            not isinstance(token, str)
            or not 8 <= len(token) <= 4096
            or any(c.isspace() for c in token)
        ):
            raise InstagramError("invalid_token_response")
        if life is not None and (type(life) is not int or not 0 < life <= 60 * 86400):
            raise InstagramError("invalid_token_expiry")
        return data

    def refresh(self, token):
        return self.token(
            self.request(
                "GET",
                "https://graph.instagram.com/refresh_access_token",
                params={"grant_type": "ig_refresh_token", "access_token": token},
            )
        )

    def identity(self, token):
        data = self.request(
            "GET", self.base + "/me", token, params={"fields": "user_id,username"}
        )
        return {
            "id": identifier(data.get("user_id")),
            "username": identifier(data.get("username")),
        }

    def permissions(self, token):
        data = self.request("GET", self.base + "/me/permissions", token)
        rows = data.get("data")
        if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
            raise InstagramError("invalid_permissions_response")
        return sorted(
            {
                r.get("permission")
                for r in rows
                if r.get("permission") in SCOPES and r.get("status") == "granted"
            }
        )

    def revoke(self, token):
        self.request("DELETE", self.base + "/me/permissions", token)

    def own_media(self, token):
        data = self.request(
            "GET",
            self.base + "/me/media",
            token,
            params={
                "fields": "id,caption,media_type,permalink,timestamp,username",
                "limit": 25,
            },
        )
        if not isinstance(data.get("data"), list):
            raise InstagramError("invalid_media_response")
        return data["data"][:25]

    def create_reel(self, account_id, token, url, caption):
        return identifier(
            self.request(
                "POST",
                self.base + "/" + identifier(account_id) + "/media",
                token,
                data={
                    "media_type": "REELS",
                    "video_url": url,
                    "caption": caption,
                    "share_to_feed": "false",
                },
            ).get("id")
        )

    def processing(self, container, token):
        status = self.request(
            "GET",
            self.base + "/" + identifier(container),
            token,
            params={"fields": "status_code"},
        ).get("status_code")
        if status not in ("IN_PROGRESS", "FINISHED", "ERROR", "EXPIRED", "PUBLISHED"):
            raise InstagramError("invalid_processing_status")
        return status

    def publish(self, account_id, container, token):
        return identifier(
            self.request(
                "POST",
                self.base + "/" + identifier(account_id) + "/media_publish",
                token,
                data={"creation_id": identifier(container)},
            ).get("id")
        )


def mock_provider():
    # Deliberately synthetic: zero sockets, no secret or real account consulted.
    def handle(request):
        path = request.url.path
        if "access_token" in path:
            return httpx.Response(
                200,
                json={
                    "access_token": "mock-only-token-not-valid-at-meta",
                    "expires_in": 60 * 86400,
                },
            )
        if path.endswith("/permissions"):
            return httpx.Response(
                200,
                json={"success": True}
                if request.method == "DELETE"
                else {"data": [{"permission": s, "status": "granted"} for s in SCOPES]},
            )
        if path.endswith("/me/media"):
            return httpx.Response(200, json={"data": []})
        if path.endswith("/me"):
            return httpx.Response(
                200, json={"user_id": "mock_ig_account", "username": "SIMULACAO_SLAX"}
            )
        if path.endswith("/media_publish"):
            return httpx.Response(200, json={"id": "mock_published_media"})
        if path.endswith("/media"):
            return httpx.Response(200, json={"id": "mock_container"})
        return httpx.Response(200, json={"status_code": "FINISHED"})

    return MetaContract(httpx.MockTransport(handle), "v25.0")
