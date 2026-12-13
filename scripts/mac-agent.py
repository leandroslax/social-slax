#!/usr/bin/env python3
"""Agente local: baixa links no Mac e envia para a EC2 processar/publicar."""
import json, os, subprocess, tempfile, pathlib, time, urllib.request

BASE = "https://social.slax.com.br"
TOKEN = pathlib.Path.home().joinpath(".slax-import-token").read_text().strip()
ROOT = pathlib.Path(__file__).resolve().parent.parent
YTDLP = ROOT / ".venv/bin/yt-dlp"
HEADERS = {"X-Import-Token": TOKEN, "Origin": BASE, "X-Slax-Request": "1"}


def post(path, payload):
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(),
                                 headers={**HEADERS, "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read())


def main():
    print("Agente iniciado. Ctrl+C para parar.")
    while True:
        try:
            job = post("/api/local-jobs/claim", {}).get("job")
        except Exception as exc:
            print("API indisponível, tentando de novo:", str(exc)[:120])
            time.sleep(15)
            continue
        if not job:
            time.sleep(10)
            continue
        print("Baixando", job["url"])
        folder = pathlib.Path(tempfile.mkdtemp())
        target = folder / "video.mp4"
        platform_cookies = pathlib.Path.home() / (".slax-instagram-cookies.txt" if "instagram.com" in job["url"] else ".slax-cookies.txt")
        extra = []
        if platform_cookies.is_file():
            extra = ["--cookies", str(platform_cookies)]
        elif os.environ.get("SLAX_BROWSER"):
            extra = ["--cookies-from-browser", os.environ["SLAX_BROWSER"]]
        try:
            command = [str(YTDLP), "--no-playlist", "--no-warnings", *extra,
                       "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]", "--merge-output-format", "mp4",
                       "-o", str(target), job["url"]]
            down = subprocess.run(command, capture_output=True, text=True)
            if down.returncode != 0:
                raise RuntimeError((down.stderr or "yt-dlp falhou")[-400:])
            upload = [ "curl", "-sS", "--fail-with-body",
                "-F", f"file=@{target}", "-F", f"title={job.get('title') or ''}",
                "-H", f"X-Import-Token: {TOKEN}", "-H", f"Origin: {BASE}", "-H", "X-Slax-Request: 1",
                f"{BASE}/api/local-jobs/{job['id']}/upload"]
            up = subprocess.run(upload, capture_output=True, text=True)
            if up.returncode != 0:
                raise RuntimeError("upload: " + (up.stderr or up.stdout or "falhou")[:300])
            print("Enviado", job["id"])
        except Exception as exc:
            print("Falhou", job["id"], str(exc)[:160])
            try:
                post(f"/api/local-jobs/{job['id']}/fail", {"error": str(exc).replace(TOKEN, "***")[:400]})
            except Exception:
                pass
        time.sleep(2)


if __name__ == "__main__":
    main()
