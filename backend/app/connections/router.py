import subprocess
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from ..models import User
from ..security import roles

router = APIRouter(prefix="/api/connections", tags=["connections"])
ROOT = Path("/connections")
FILES = {"x": "x_cookies.txt", "instagram": "instagram_cookies.txt"}


def _status(name):
    path = ROOT / name
    return {"connected": path.is_file() and path.stat().st_size > 20,
            "bytes": path.stat().st_size if path.is_file() else 0}


@router.get("/status")
def status(user: User = Depends(roles("admin"))):
    return {
        "x": _status("x_cookies.txt"),
        "instagram": _status("instagram_cookies.txt"),
        "x_api": (Path("/run/secrets/x_client_id").is_file() and Path("/run/secrets/x_client_secret").is_file()),
        "google": (ROOT / "google_key").is_file() and (ROOT / "google_cx").is_file(),
    }


@router.post("/cookies/{platform}")
async def upload(platform: str, file: UploadFile = File(...), user: User = Depends(roles("admin"))):
    if platform not in FILES:
        raise HTTPException(404, "Plataforma inválida.")
    data = await file.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024:
        raise HTTPException(413, "Arquivo muito grande.")
    text = data.decode("utf-8", "ignore")
    if "# Netscape HTTP Cookie File" not in text and ".x.com" not in text and ".instagram.com" not in text:
        raise HTTPException(422, "Formato inválido: exporte cookies.txt (Netscape).")
    ROOT.mkdir(parents=True, exist_ok=True)
    target = ROOT / FILES[platform]
    target.write_text(text, encoding="utf8")
    target.chmod(0o600)
    return {"connected": True, "bytes": len(data)}


@router.delete("/cookies/{platform}")
def remove(platform: str, user: User = Depends(roles("admin"))):
    if platform not in FILES:
        raise HTTPException(404, "Plataforma inválida.")
    path = ROOT / FILES[platform]
    if path.exists():
        path.unlink()
    return {"connected": False}


@router.post("/test/{platform}")
def test(platform: str, user: User = Depends(roles("admin"))):
    if platform not in FILES:
        raise HTTPException(404, "Plataforma inválida.")
    path = ROOT / FILES[platform]
    if not path.is_file():
        raise HTTPException(422, "Cookies não enviados.")
    url = "https://x.com/Ercio_Santos/status/2131576193015042499/video/1" if platform == "x" else "https://www.instagram.com/reel/C8xYz12345/"
    try:
        proc = subprocess.run(["yt-dlp", "--simulate", "--no-warnings", "--cookies", str(path),
                               "--print", "%(title)s", url], capture_output=True, text=True, timeout=40)
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Teste excedeu o tempo.") from None
    if proc.returncode != 0:
        raise HTTPException(422, ("Falha: " + (proc.stderr or "").strip()[-180:]) or "Falha no teste.")
    return {"ok": True, "title": (proc.stdout or "").strip()[:160]}


@router.post("/google")
def save_google(data: dict, user: User = Depends(roles("admin"))):
    key = str(data.get("key", "")).strip()
    cx = str(data.get("cx", "")).strip()
    if len(key) < 20 or len(cx) < 10:
        raise HTTPException(422, "Chave ou CX inválidos.")
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "google_key").write_text(key); (ROOT / "google_key").chmod(0o600)
    (ROOT / "google_cx").write_text(cx); (ROOT / "google_cx").chmod(0o600)
    return {"saved": True}
