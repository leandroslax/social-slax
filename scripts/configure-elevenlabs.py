"""Save local narration configuration only. Never makes provider calls or enables spending."""

import getpass
import json
import os
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent.parent
    if root != Path("/opt/slax-social"):
        raise SystemExit("Execute este auxiliar na EC2: sudo python3 /opt/slax-social/scripts/configure-elevenlabs.py")
    secret_dir = root / "secrets"
    private_dir = root / "private" / "elevenlabs"
    if any(p.is_symlink() for p in [secret_dir, root / "private", private_dir]):
        raise SystemExit("Diretório inválido; nada salvo.")
    secret_dir.mkdir(mode=0o700, exist_ok=True)
    private_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    target, config = (
        secret_dir / "elevenlabs_api_key",
        private_dir / "configuration.json",
    )
    if any(p.exists() or p.is_symlink() for p in [target, config]):
        raise SystemExit("Configuração existente; nada sobrescrito.")
    print("Configuração ElevenLabs na EC2. Não ativa geração, clonagem ou publicação.")
    key = getpass.getpass("Chave ElevenLabs (entrada oculta): ").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{20,500}", key):
        raise SystemExit("Formato inválido; nada salvo.")
    voice = input("Voice ID PT-BR escolhido no painel ElevenLabs: ").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", voice):
        raise SystemExit("Voice ID inválido; nada salvo.")
    raw = (
        input("Teto autorizado para testes de voz em US$ (Enter = 0): ").strip() or "0"
    )
    try:
        amount = Decimal(raw.replace(",", "."))
        if not amount.is_finite() or not 0 <= amount <= 5:
            raise ValueError()
    except (ValueError, InvalidOperation):
        raise SystemExit("Valor inválido; nada salvo.") from None
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(key + "\n")
    with os.fdopen(
        os.open(config, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600),
        "w",
    ) as f:
        json.dump(
            {
                "provider": "elevenlabs",
                "model": "eleven_multilingual_v2",
                "voice_id": voice,
                "test_budget_usd": str(amount),
                "paid_execution_enabled": False,
                "commercial_license_review_required": True,
                "cloning_authorized": False,
            },
            f,
            indent=2,
        )
    print(
        "Chave salva na EC2 com permissão 600. Nenhuma chamada realizada ou serviço alterado."
    )
    print("Avise apenas: configuração de voz salva. Não envie chave ou tokens.")


if __name__ == "__main__":
    main()
