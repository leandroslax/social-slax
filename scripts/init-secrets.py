"""Create only new secrets, never overwrite existing credentials or print them."""
import os
import hashlib
from pathlib import Path
import secrets

directory = Path(__file__).resolve().parent.parent / 'secrets'
directory.mkdir(mode=0o700, exist_ok=True)
for name in ('postgres_password', 'app_password', 'bootstrap_token'):
    try:
        fd = os.open(directory / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        continue
    with os.fdopen(fd, 'w') as handle:
        value = secrets.token_urlsafe(48)
        if name == 'bootstrap_token':
            # Only its hash goes to the server; retain the original in a private delivery file.
            private = directory.parent / 'private'
            private.mkdir(mode=0o700, exist_ok=True)
            code_file = private / 'primeiro-acesso.txt'
            code_fd = os.open(code_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(code_fd, 'w') as code:
                code.write('SLAX Social — primeiro acesso\nhttps://social.slax.com.br\n\nCódigo de uso único:\n' + value + '\n\nDefina seu e-mail e uma senha de pelo menos 12 caracteres na interface.\n')
            value = hashlib.sha256(value.encode()).hexdigest()
        handle.write(value + '\n')
print('Secrets preparados sem sobrescrever arquivos existentes.')
