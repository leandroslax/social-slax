from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field

from ..audiovisual.contracts import Contract
from ..models import User
from ..security import roles
from . import service

router = APIRouter(prefix="/api/instagram", tags=["instagram-graph"])


class ThemeIn(Contract):
    theme: str = Field(min_length=2, max_length=80)


@router.get("/status")
def status(user: User = Depends(roles("admin", "editor"))):
    return service.status()


@router.post("/discover")
def discover(data: ThemeIn, user: User = Depends(roles("admin"))):
    try:
        return {"items": service.hashtag_search(data.theme)}
    except RuntimeError as exc:
        raise HTTPException(409, str(exc)) from None
