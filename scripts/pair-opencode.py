#!/usr/bin/env python3
"""Manual, local service pairing. Never reads OpenCode's authentication files.

The user generates a fresh `opencode pair` link and pastes it into a hidden
terminal prompt. Only the NEW service session is stored, never ChatGPT tokens.
"""

import base64
import getpass
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def local_pairing_url(value):
    p = urlsplit(value.strip())
    if (
        p.scheme != "http"
        or p.hostname not in ("127.0.0.1", "localhost")
        or p.port != 49374
        or p.username
        or p.password
        or p.query
        or p.fragment
        or not re.fullmatch(r"/auth/connect/[A-Za-z0-9_-]{8,256}", p.path)
    ):
        raise ValueError(
            "Use o link local gerado por opencode pair nesta EC2, sem --remote."
        )
    return "http://127.0.0.1:49374" + p.path


def request_json(opener, url, headers):
    with opener.open(Request(url, headers=headers), timeout=8) as response:
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError("Resposta excede o limite.")
        return json.loads(raw)


def save_new_session(folder, token):
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError("Diretório privado não pode ser um link simbólico.")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.stat().st_mode & 0o077:
        raise ValueError("O diretório dedicado precisa de permissão 700.")
    target = folder / "session.secret"
    fd = os.open(
        target,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
    with os.fdopen(fd, "w") as f:
        f.write(token)
    return target


def main():
    root = Path(__file__).resolve().parent.parent
    folder = root / "private" / "opencode-integration"
    if (folder / "session.secret").exists():
        print("Já existe uma sessão de serviço. Nenhum arquivo foi sobrescrito.")
        return 1
    link = getpass.getpass(
        "Cole aqui, somente neste terminal, o link local recém-gerado pelo opencode pair (entrada oculta): "
    )
    try:
        url = local_pairing_url(link)
        opener = build_opener(ProxyHandler({}), NoRedirect())
        data = request_json(opener, url, {"Accept": "application/json"})
        token = data.get("token")
        if (
            not isinstance(token, str)
            or not 16 <= len(token) <= 8192
            or "\n" in token
            or "\r" in token
        ):
            raise ValueError("Resposta de pareamento incompatível.")
        basic = base64.b64encode(("opencode:" + token).encode()).decode()
        request_json(
            opener,
            "http://127.0.0.1:49374/api/info",
            {"Accept": "application/json", "Authorization": "Basic " + basic},
        )
        save_new_session(folder, token)
        (folder / "status.json").write_text(
            json.dumps(
                {
                    "paired": True,
                    "authenticated_info_checked": True,
                    "inference_started": False,
                    "openai_tokens_copied": False,
                }
            )
            + "\n"
        )
        print(
            "Pareamento local salvo com proteção 600. Conexão autenticada; nenhuma inferência iniciada. Avise apenas: pareamento concluído."
        )
        return 0
    except Exception:
        print(
            "Pareamento não concluído. O link pode ter expirado ou o servidor usa outro contrato. Nenhuma credencial foi exibida; gere um novo link local se necessário.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
