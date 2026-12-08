from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class WorkspaceContext:
    id: str
    name: str
    kind: str
    identity_id: str
    role: str
    config: object


current_workspace = ContextVar("slax_workspace", default=None)
