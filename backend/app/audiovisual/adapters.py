"""Documented HTTP codecs exercised exclusively through httpx.MockTransport.

This release intentionally has no live credential loader or live transport path.
Timeout after submission is ambiguous: never replay a possibly billed POST.
"""

import base64
import re
import time
from dataclasses import dataclass
from typing import Literal
import httpx
from pydantic import Field
from .contracts import Contract
from .providers import ProviderError


class GenerationRequest(Contract):
    task: Literal["image", "video", "voice"]
    prompt: str = Field(min_length=3, max_length=4000)
    key: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9:_-]+$")
    seconds: int = Field(default=5, ge=1, le=60)
    voice: Literal["coral", "onyx"] = "coral"
    speed: float = Field(default=1, ge=0.8, le=1.2)
    source_image: str | None = Field(
        default=None, pattern=r"^https://[A-Za-z0-9.-]+/[A-Za-z0-9/_-]+\.(png|jpg)$"
    )


@dataclass
class ExternalResult:
    status: str
    remote_id: str | None = None
    reference: str | None = None
    data: bytes | None = None
    alignment: dict | None = None
    simulated: bool = True
    actual_billed_micro_usd: int = 0


class DocumentedAdapter:
    def __init__(self, provider, transport=None, timeout=20, sleep=time.sleep):
        self.provider, self.transport = provider, transport
        self.timeout, self.sleep = min(30, max(1, timeout)), sleep
        self.events = []
        self.failures = 0

    def call(self, method, path, body=None):
        if not isinstance(self.transport, httpx.MockTransport):
            raise ProviderError("live_transport_blocked")
        if self.failures >= 3:
            raise ProviderError("circuit_open")
        roots = {
            "openai-image": "https://api.openai.com",
            "openai-voice": "https://api.openai.com",
            "runway-video": "https://api.dev.runwayml.com",
            "elevenlabs-voice": "https://api.elevenlabs.io",
        }
        if self.provider not in roots or not path.startswith("/v1/"):
            raise ProviderError("unsupported_provider")
        # Credentials are fake and confined to the mock transport. Never read env keys.
        headers = {"Authorization": "Bearer fixture-not-a-real-key"}
        if self.provider == "runway-video":
            headers["X-Runway-Version"] = "2024-11-06"
        if self.provider == "elevenlabs-voice":
            headers = {"xi-api-key": "fixture-not-a-real-key"}
        try:
            with httpx.Client(
                base_url=roots[self.provider],
                transport=self.transport,
                timeout=self.timeout,
                follow_redirects=False,
                trust_env=False,
            ) as client:
                for attempt in range(3 if method == "GET" else 1):
                    response = client.request(method, path, json=body, headers=headers)
                    if (
                        method == "GET"
                        and response.status_code in (429, 500, 502, 503)
                        and attempt < 2
                    ):
                        self.sleep(min(2**attempt, 0.5))
                        continue
                    if response.status_code >= 300:
                        raise ProviderError(
                            "provider_failed", response.status_code in (429, 503)
                        )
                    if len(response.content) > 20_000_000:
                        raise ProviderError("response_too_large")
                    self.events.append(
                        {
                            "provider": self.provider,
                            "method": method,
                            "status": response.status_code,
                            "mock": True,
                            "billed_micro_usd": 0,
                        }
                    )
                    self.failures = 0
                    return response
        except (httpx.TimeoutException, httpx.NetworkError):
            self.failures += 1
            raise ProviderError(
                "submission_uncertain" if method == "POST" else "provider_timeout"
            ) from None
        except Exception:
            self.failures += 1
            raise ProviderError("provider_failed") from None

    def submit(self, request: GenerationRequest):
        try:
            return self._submit(request)
        except ProviderError:
            raise
        except Exception:
            raise ProviderError("invalid_provider_response") from None

    def _submit(self, request: GenerationRequest):
        if self.provider == "openai-image" and request.task == "image":
            r = self.call(
                "POST",
                "/v1/images/generations",
                {
                    "model": "gpt-image-2",
                    "prompt": request.prompt,
                    "size": "1024x1536",
                    "n": 1,
                    "quality": "low",
                },
            ).json()
            return ExternalResult(
                "completed",
                data=base64.b64decode(r["data"][0]["b64_json"], validate=True),
            )
        if self.provider == "openai-voice" and request.task == "voice":
            r = self.call(
                "POST",
                "/v1/audio/speech",
                {
                    "model": "gpt-4o-mini-tts",
                    "voice": request.voice,
                    "input": request.prompt,
                    "speed": request.speed,
                    "response_format": "wav",
                    "instructions": "Fale em português brasileiro, com clareza e pausas naturais.",
                },
            )
            return ExternalResult("completed", data=r.content)
        if self.provider == "runway-video" and request.task == "video":
            if request.seconds not in (5, 10) or not request.source_image:
                raise ProviderError("unsupported_video_parameters")
            r = self.call(
                "POST",
                "/v1/image_to_video",
                {
                    "model": "gen4_turbo",
                    "promptImage": request.source_image,
                    "promptText": request.prompt,
                    "duration": request.seconds,
                    "ratio": "720:1280",
                },
            ).json()
            identifier = r["id"]
            if not re.fullmatch(r"[A-Za-z0-9-]{1,100}", identifier):
                raise ProviderError("invalid_remote_id")
            return ExternalResult("pending", remote_id=identifier)
        if self.provider == "elevenlabs-voice" and request.task == "voice":
            r = self.call(
                "POST",
                "/v1/text-to-speech/fixture-voice/with-timestamps",
                {
                    "model_id": "eleven_multilingual_v2",
                    "text": request.prompt,
                    "voice_settings": {"speed": request.speed},
                },
            ).json()
            a = r.get("alignment")
            if a:
                starts = a["character_start_times_seconds"]
                ends = a["character_end_times_seconds"]
                chars = a["characters"]
                if (
                    len(starts) != len(ends)
                    or len(chars) != len(starts)
                    or len(chars) > 6000
                    or any(not 0 <= s <= e <= 120 for s, e in zip(starts, ends))
                    or starts != sorted(starts)
                ):
                    raise ProviderError("invalid_alignment")
            return ExternalResult(
                "completed",
                data=base64.b64decode(r["audio_base64"], validate=True),
                alignment=a,
            )
        raise ProviderError("unsupported_capability")

    def poll(self, remote_id):
        try:
            return self._poll(remote_id)
        except ProviderError:
            raise
        except Exception:
            raise ProviderError("invalid_provider_response") from None

    def _poll(self, remote_id):
        if self.provider != "runway-video" or not re.fullmatch(
            r"[A-Za-z0-9-]{1,100}", remote_id
        ):
            raise ProviderError("invalid_remote_id")
        r = self.call("GET", "/v1/tasks/" + remote_id).json()
        state = r.get("status")
        if state == "SUCCEEDED":
            url = r["output"][0]
            # URL remains untrusted metadata: never downloaded by this adapter.
            from .contracts import MediaAsset, Rights

            MediaAsset(
                id="response",
                kind="video",
                reference=url,
                evidence_ids=["fixture"],
                rights=Rights(origin="Provider mock", license="pending"),
            )
            return ExternalResult("completed", remote_id=remote_id, reference=url)
        if state in ("FAILED", "CANCELED"):
            return ExternalResult("failed", remote_id=remote_id)
        if state not in ("PENDING", "RUNNING", "THROTTLED"):
            raise ProviderError("invalid_provider_state")
        return ExternalResult("pending", remote_id=remote_id)

    def cancel(self, remote_id):
        if self.provider != "runway-video" or not re.fullmatch(
            r"[A-Za-z0-9-]{1,100}", remote_id
        ):
            raise ProviderError("invalid_remote_id")
        self.call("DELETE", "/v1/tasks/" + remote_id)
        return ExternalResult("cancelled", remote_id=remote_id)
