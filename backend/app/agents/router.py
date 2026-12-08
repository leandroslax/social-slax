from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.orm import Session

from ..audiovisual.contracts import Contract
from ..db import database
from ..models import User
from ..security import roles
from .service import ROLES, history, run, serialize

router = APIRouter(prefix="/api/agents", tags=["agents"])


class RunIn(Contract):
    role: str = Field(min_length=3, max_length=30)
    task: str = Field(min_length=3, max_length=4000)
    context: str = Field(default="", max_length=6000)


@router.get("/roles")
def role_list(user: User = Depends(roles("admin", "editor"))):
    return {"roles": [{"id": key, "label": value["label"]} for key, value in ROLES.items()]}


@router.get("/runs")
def runs(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    return {"runs": [serialize(row) for row in history(db)]}


@router.post("/run", status_code=201)
def execute(data: RunIn, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    return serialize(run(db, user, data.role, data.task, data.context))
