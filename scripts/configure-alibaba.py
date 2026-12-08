"""Interactive local secret intake. Never calls an API or prints a credential."""

import getpass
import json
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re


def main():
    root = Path(__file__).resolve().parent.parent
    directory = root / "secrets"
    private = root / "private" / "alibaba"
    if directory.is_symlink() or private.is_symlink():
        raise SystemExit("Diretório inválido; nenhum segredo salvo.")
    directory.mkdir(mode=0o700, exist_ok=True)
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = directory / "alibaba_api_key"
    config = private / "configuration.json"
    if target.exists() or target.is_symlink():
        raise SystemExit("Já existe uma chave nesse destino; nada foi sobrescrito.")
    if config.exists() or config.is_symlink():
        raise SystemExit("Já existe uma configuração nesse destino; nada foi sobrescrito.")
    print("Configuração local Alibaba Cloud. Nenhuma chamada será realizada.")
    print("Use uma chave substituta para a que apareceu no chat/print.")
    key = getpass.getpass("Cole a chave aqui (entrada oculta): ").strip()
    if not re.fullmatch(r"sk-[A-Za-z0-9._-]{20,500}", key):
        raise SystemExit("Formato não reconhecido; nada salvo.")
    model = input("ID do modelo na API Alibaba (Enter se ainda não souber): ").strip()
    if model and not re.fullmatch(r"[A-Za-z0-9_.-]{1,150}", model):
        raise SystemExit("Use o ID da API Alibaba; tags Ollama como qwen3:0.6b não servem aqui.")
    raw = input("Teto total autorizado para testes em US$ (Enter = 0, sem inferência): ").strip() or "0"
    try:
        amount = Decimal(raw.replace(",", "."))
        if not amount.is_finite() or not Decimal("0") <= amount <= Decimal("5"):
            raise ValueError()
    except (InvalidOperation, ValueError):
        raise SystemExit("Informe um valor entre 0 e 5. Nada salvo.") from None
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(key + "\n")
    key = ""
    settings = {
        "base_url": "https://ws-v6xcv5jppmdyen20.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1",
        "model": model or None,
        "key_file": str(target),
        "test_budget_usd": str(amount),
        "authorization_source": "interactive_user_entry",
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "inference_enabled": False,
        "note": "Validar modelo, preço e limites antes de habilitar chamadas; não alterar automaticamente outros provedores.",
    }
    with os.fdopen(os.open(config, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as handle:
        json.dump(settings, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("Chave salva com permissão 600, fora do código. Nenhuma inferência iniciada.")
    print("Avise no chat apenas: chave salva. Não envie a chave.")


if __name__ == "__main__":
    main()
