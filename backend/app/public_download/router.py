from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import select

from ..db import SessionLocal
from ..longcuts.models import LongClip
from ..reshare48.models import ReshareJob
from ..security import limited
from ..signing import verify

router = APIRouter(prefix="/api/public-download", tags=["public-download"])


@router.get("/{token}")
def download(token: str, request: Request):
    limited('public-download:' + (request.client.host if request.client else 'unknown'), 60, 60)
    payload = verify(token)
    if not payload:
        raise HTTPException(403, "Link inválido ou expirado.")
    with SessionLocal() as db:
        if payload["k"] == "reshare":
            row = db.get(ReshareJob, payload["id"])
            path = row.output_path if row else ""
            name = "r4dar-video.mp4"
        elif payload["k"] == "longcut":
            row = db.get(LongClip, payload["id"])
            path = row.path if row else ""
            name = "r4dar-corte.mp4"
        else:
            path = ""
            name = "arquivo.mp4"
    if not path:
        raise HTTPException(404, "Arquivo indisponível.")
    return FileResponse(path, media_type="video/mp4", filename=name)
