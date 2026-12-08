# Fase 4.4 — Build das imagens na EC2 (isolado)

**Executado em 07/11/2026, na própria EC2**, em `/opt/slax-social/private/development/phase44-v2/`, com `nice -n 15`. Nenhum container de produção foi substituído.

## Impacto medido antes do build

| Métrica | Valor | Avaliação |
|---|---|---|
| load1 | 0,38 | baixo |
| RAM disponível | 12,9 GiB | folga |
| Disco livre | 133 GB | folga |
| Bases | `python:3.12-slim`, `node:24-alpine` presentes | sem pull grande |
| buildx | v0.37.1 | disponível |
| Disco Docker | 29 GB usados | margem ampla |

Conclusão: risco baixo para os demais projetos; build autorizado pelo prompt, executado com prioridade reduzida.

## Fonte transferida

- `phase44-src.tar.gz`: **347896 bytes**, sha256 `0c8cd933c1740e9faeeada74a33e042d0c35a1b629665d7f6787e6f5dee8d207`.
- Transferência por SSM em 20 partes base64, conferida por SHA-256 no destino.

## Imagens construídas

| Tag | ID | Tamanho | Criada (UTC) |
|---|---|---:|---|
| `slax-social-api:0.4.1-rc1` | `sha256:c464d7f5…` | 322.058.355 B | 19:36:50 |
| `slax-social-studio:0.4.1-rc1` | `sha256:fe76248a…` | 989.886.222 B | 19:37:25 |
| `slax-social-web:0.4.1-rc1` | `sha256:4900b6ad…` | 81.988.353 B | 19:12:39 |

Sanidade: `python -c "from app.main import app; print(app.version)"` dentro da imagem → **0.4.1-rc1**.

## Problema real encontrado e corrigido

O `tar` do macOS incluiu arquivos **AppleDouble** (`._*.py`) com bytes nulos. O Alembic tentou carregá-los como migrations e falhou com `SyntaxError: source code string cannot contain null bytes`. Corrigido removendo `._*` do contexto e recompilando; a validação seguinte passou.

## Verificação final

- 8 serviços de produção seguem em **0.3.1**, healthy; API 0.3.1; schema **005**; 163 artigos.
- Containers/rede do ensaio isolado removidos (0 resíduos).
- Disco: 129 GB livres (≈4 GB consumidos pelo build).
