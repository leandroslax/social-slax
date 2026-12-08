# Incidente — deploy 4.8 (08/11/2026)

## Resumo

A primeira troca para **0.4.3-rc1** derrubou a API porque a imagem não continha `python-multipart`.
O site ficou indisponível por cerca de **13 minutos** até a contenção em 0.4.2-rc1.

## Linha do tempo (UTC)

| Hora | Evento |
|---|---|
| 17:58 | `compose.yaml` trocado para 0.4.3-rc1; migration 017 aplicada |
| 17:59 | API unhealthy; `live`/`ready` sem resposta; web e worker sem subir |
| 18:00 | rollback para 0.4.2 iniciado |
| 18:05 | rollback falha: `migrate` 0.4.2 não localiza a revisão `017_reshare48_pipeline` |
| 18:10 | contenção: `docker compose up -d --no-deps api worker scheduler web` em 0.4.2 |
| 18:11 | site 200 novamente (`version 0.4.2-rc1`) |
| 18:5x | imagens 0.4.3-rc2 (lock corrigido) e troca definitiva |
| 20:04 | render FFmpeg real validado no worker |

## Causa raiz

O `backend/Dockerfile` instala **`requirements.lock`**. A dependência `python-multipart` foi adicionada
apenas a `requirements.txt`, então a imagem rc1 não a tinha. Ao importar o router da Fase 4.8, o FastAPI
falhou com `RuntimeError: Form data requires "python-multipart" to be installed`.

## Falha do rollback

O Alembic da imagem 0.4.2 não conhece a revisão 017 (mais nova que o código), então `alembic upgrade head`
saiu com código 255 e o `docker compose up` abortou. O banco permaneceu em 017 e o código 0.4.2 voltou a
funcionar porque as migrações são aditivas.

## Correção

- `python-multipart==0.0.20` adicionado a `requirements.lock`.
- Imagens **0.4.3-rc2** (api/studio/web) reconstruídas.
- Troca com rollback automático (`compose.yaml.good48`) e verificação de `live` antes de concluir.
- Render real conferido: 1080×1920, 15,01 s.

## Prevenção

1. Smoke de build deve **subir a API** e chamar `/api/health/ready` (import isolado não bastou).
2. Checar `import multipart` e `app.main` dentro da imagem antes de trocar tags.
3. Rollback deve usar `--no-deps` para não depender do `migrate` antigo.
4. Manter `compose.yaml` anterior e um `.good` da versão em execução.
5. Janela de deploy fora de pico e monitoramento nos primeiros 10 minutos.
