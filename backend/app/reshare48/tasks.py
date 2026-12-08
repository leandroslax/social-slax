from ..db import SessionLocal
from .service import render_job


def render(job_id: str):
    with SessionLocal() as db:
        render_job(db, job_id)
    return {"job": job_id}
