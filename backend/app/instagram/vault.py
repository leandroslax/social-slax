"""Authenticated encryption with account/generation binding. No key in code/database."""

import json
import base64
import os
import stat
from pathlib import Path
from cryptography.fernet import Fernet, MultiFernet, InvalidToken
from .provider import InstagramError


class TokenVault:
    def __init__(self, keys):
        self.cipher = MultiFernet([Fernet(k) for k in keys])

    @classmethod
    def from_file(cls, name):
        path = Path(name)
        try:
            if path.is_symlink() or path.parent.is_symlink():
                raise ValueError()
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(fd, "rb") as f:
                info = os.fstat(f.fileno())
                if (
                    not stat.S_ISREG(info.st_mode)
                    or info.st_mode & 0o077
                    or not 1 <= info.st_size <= 512
                ):
                    raise ValueError()
                keys = f.read().splitlines()
                if not 1 <= len(keys) <= 8:
                    raise ValueError()
                return cls(keys)
        except (OSError, ValueError):
            raise InstagramError("vault_key_missing_or_insecure") from None

    def seal(self, token, account_id, generation):
        return self.cipher.encrypt(
            json.dumps([account_id, generation, token]).encode()
        ).decode()

    def open(self, ciphertext, account_id, generation):
        try:
            raw = base64.b64decode(ciphertext.encode(), altchars=b"-_", validate=True)
            if base64.urlsafe_b64encode(raw).decode() != ciphertext:
                raise ValueError()
            value = json.loads(self.cipher.decrypt(ciphertext.encode()))
            if value[:2] != [account_id, generation] or len(value) != 3:
                raise ValueError()
            return value[2]
        except (ValueError, TypeError, InvalidToken):
            raise InstagramError("credential_integrity_failed") from None

    def rotate(self, ciphertext):
        try:
            return self.cipher.rotate(ciphertext.encode()).decode()
        except InvalidToken:
            raise InstagramError("credential_integrity_failed") from None
