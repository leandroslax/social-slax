"""EC2-only OAuth client intake. No external calls, login or publication."""
import base64
import getpass
import json
import os
from pathlib import Path
import re


def main():
    root = Path(__file__).resolve().parent.parent
    if root != Path('/opt/slax-social'):
        raise SystemExit('Execute na EC2: sudo python3 /opt/slax-social/scripts/configure-youtube-oauth.py')
    if os.geteuid() != 0:
        raise SystemExit('Execute com sudo para proteger os arquivos.')
    secret_dir = root / 'secrets'
    private_dir = root / 'private'
    if any(p.is_symlink() for p in (root, secret_dir, private_dir)):
        raise SystemExit('Diretório inválido. Nada salvo.')
    secret_dir.mkdir(mode=0o700, exist_ok=True)
    private_dir.mkdir(mode=0o700, exist_ok=True)
    client_file = secret_dir / 'youtube_oauth_client.json'
    vault_file = secret_dir / 'youtube_vault_keys'
    config_file = private_dir / 'youtube-oauth.json'
    if any(p.exists() or p.is_symlink() for p in (client_file, vault_file, config_file)):
        raise SystemExit('Já existe configuração OAuth ou chave de cofre. Nada sobrescrito; solicitar revisão.')
    print('Cadastro OAuth YouTube. Não inicia login, upload ou publicação.')
    client_id = input('ID do cliente OAuth (termina em .apps.googleusercontent.com): ').strip()
    if not re.fullmatch(r'[0-9]+-[A-Za-z0-9_-]+\.apps\.googleusercontent\.com', client_id):
        raise SystemExit('ID inválido; nada salvo.')
    client_secret = getpass.getpass('Novo segredo do cliente (entrada oculta): ').strip()
    if not re.fullmatch(r'GOCSPX-[A-Za-z0-9_-]{20,200}', client_secret):
        raise SystemExit('Formato do segredo inválido; nada salvo.')
    client = {'client_id': client_id, 'client_secret': client_secret}
    config = {'configured': True, 'live_enabled': False, 'publish_enabled': False,
              'expected_channel_id': 'UCimnPyxiCCxl3i0HTYRtVWw',
              'credential_file': '/run/secrets/youtube_oauth_client.json',
              'vault_key_file': '/run/secrets/youtube_vault_keys',
              'callback_status': 'implementation_pending_validation'}
    created = []
    try:
        for path, data, mode, uid in (
            (client_file, json.dumps(client).encode(), 0o400, 10001),
            (vault_file, base64.urlsafe_b64encode(os.urandom(32)) + b'\n', 0o400, 10001),
            (config_file, json.dumps(config, indent=2).encode(), 0o600, 0),
        ):
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
            created.append(path)
            with os.fdopen(fd, 'wb') as f:
                os.fchown(f.fileno(), uid, uid)
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise SystemExit('Falha ao salvar; arquivos desta tentativa removidos. Não envie o segredo no chat.') from None
    print('OAuth salvo na EC2 de forma protegida. Nenhuma chamada ou publicação realizada.')
    print('Avise apenas: OAuth salvo. Não envie segredo, códigos ou tokens.')


if __name__ == '__main__':
    main()
