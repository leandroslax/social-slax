from ..db import SessionLocal
from .service import render_all


def render(video_id: str):
    with SessionLocal() as db:
        render_all(db, video_id)
    return {"video": video_id}
