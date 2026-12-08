# Fase 4.2 — Release candidate 0.4.0-rc1

**Não implantado.** Este documento descreve o candidato e o procedimento; nenhum deploy, migration produtiva, publicação ou gasto foi executado.

## Identificação

| Item | Valor |
|---|---|
| Versão | **0.4.0-rc1** (`/api/health/live`) |
| Schema | **013_social40_connections** |
| Tabelas | 52 de aplicação + Alembic = **53** |
| Migrations novas desde a produção | **006 → 013** (8 arquivos) |
| Python | 3.12 |
| Node | 24.21 (build local) |

## Inventário de origem

- **187 arquivos** versionáveis (backend/app, migrations, frontend/src, scripts, compose, requirements, Dockerfiles).
- SHA-256 agregado: `d2d356bc91786a105d246989e70f7cb37be1c71861952db9c7351f89414fee3e`.
- Dependências fixadas em `backend/requirements.txt` (`fastapi==0.162.0`, `SQLAlchemy==2.0.40`, `celery==5.5.2`, `cryptography==46.0.3`, entre outras) e `frontend/package-lock.json`.

## Imagens a construir (não construídas)

| Imagem | Dockerfile | Base |
|---|---|---|
| `slax-social-api:0.4.0-rc1` | `backend/Dockerfile` | Python 3.12 |
| `slax-social-web:0.4.0-rc1` | `backend/Dockerfile` (estágio web) | Node build + Nginx |
| `slax-social-studio:0.4.0-rc1` | `backend/Dockerfile.studio` | FFmpeg/TTS |

Comandos previstos (exigem daemon Docker; **não executados** nesta máquina):

```bash
docker build -f backend/Dockerfile -t slax-social-api:0.4.0-rc1 backend
docker build -f backend/Dockerfile -t slax-social-web:0.4.0-rc1 backend
docker build -f backend/Dockerfile.studio -t slax-social-studio:0.4.0-rc1 backend
docker image inspect --format '{{index .RepoDigests 0}}' slax-social-api:0.4.0-rc1
```

## Migrations

`006_generation` → `007_platform` → `008_instagram_editorial` → `009_production35` → `010_automation37` → `011_stability38` → `012_videoapi39` → `013_social40_connections`.

Todas aditivas; `downgrade` bloqueado. Ensaio 005→013 com preservação de dados: `docs/phase42/RELEASE_VALIDATION.json`.

## Procedimento de implantação (não executado)

1. Backup consistente + manifesto de mídias; validar restore em ambiente isolado.
2. Congelar admissões Social; drenar jobs próprios.
3. Aplicar migrations uma vez com role de aplicação e timeout.
4. Subir api/worker/scheduler/qwen-bridge/video-worker/web com a nova tag; **não** tocar PostgreSQL/Redis/Nginx.
5. Validar `/api/health/live` (0.4.0-rc1), `/ready`, login, leitura e ausência de jobs órfãos.
6. Manter `ENVIRONMENT=production`, publicação, Qwen real e provedores pagos desabilitados.

## Rollback

- **Antes de dados:** manter/restaurar imagens e compose 0.3.1.
- **Depois de schema aditivo:** voltar código apenas se a compatibilidade 0.3.1↔013 for comprovada; nunca rodar o migrator antigo.
- **Sem compatibilidade:** congelar, preservar evidências e decidir roll-forward/restore com autorização.
- Restore produtivo nunca automático; avaliar perda posterior ao backup e RPO.

## Checklist de release

- [x] Regressão backend 362/2 skips
- [x] Playwright 7/7
- [x] Build Vite + TypeScript
- [x] Migração 005→013 em SQLite descartável
- [x] Backup/restore sintético (53 tabelas)
- [x] Revisão de segurança documentada
- [ ] Imagens Docker construídas e tagueadas (daemon indisponível)
- [ ] Restore PostgreSQL representativo
- [ ] Compatibilidade 0.3.1↔013 executada
- [ ] Autorização de mudança e janela
