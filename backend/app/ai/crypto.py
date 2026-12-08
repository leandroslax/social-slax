"""Encrypted storage for user-provided AI keys. Key never lives in the database."""
import os
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken


class AIKeyError(Exception):
    pass


def _cipher():
    path = Path(os.environ.get("AI_VAULT_KEY_FILE", "/run/secrets/ai_vault_key"))
    try:
        raw = path.read_bytes().strip()
    except OSError:
        raise AIKeyError("ai_vault_key_missing") from None
    if len(raw) != 44:
        raise AIKeyError("ai_vault_key_invalid")
    return Fernet(raw)


def seal(value: str) -> str:
    return _cipher().encrypt(value.encode()).decode()


def open_sealed(value: str) -> str:
    try:
        return _cipher().decrypt(value.encode()).decode()
    except InvalidToken:
        raise AIKeyError("ai_key_unreadable") from None
