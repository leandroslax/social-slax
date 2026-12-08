# Fase 4.3 — Construção de imagens na EC2 (não executada)

Este projeto **não usa Docker local**. As imagens do candidato devem ser construídas na própria EC2, em diretório e namespace isolados, sem substituir containers de produção.

## Pré-condições

- Autorização explícita para consumir CPU/disco do host compartilhado.
- Espaço livre ≥ 40 GiB (medido: ~133 GiB) e RAM disponível ≥ 10 GiB (medido: ~12,6 GiB).
- Janela fora de pico; nenhum build concorrente de outro projeto.
- Nenhum `docker system prune`, nenhum restart de serviço existente.
- Nenhuma tag de produção sobrescrita (`0.3.1` permanece intacta).

## Procedimento proposto

1. Criar `/opt/slax-social/private/development/phase43-build/` (root, 0700).
2. Copiar o candidato `0.4.0-rc1` para `src/` e conferir o inventário (187 arquivos, sha256 `d2d356bc…`).
3. Construir com limites e sem cache compartilhado:

```bash
cd /opt/slax-social/private/development/phase43-build/src
DOCKER_BUILDKIT=1 docker build \
  --platform linux/amd64 \
  --label org.slax.release=0.4.0-rc1 \
  -t slax-social-api:0.4.0-rc1 -f backend/Dockerfile backend
DOCKER_BUILDKIT=1 docker build \
  --platform linux/amd64 \
  --build-arg API_BASE_IMAGE=slax-social-api:0.4.0-rc1 \
  --label org.slax.release=0.4.0-rc1 \
  -t slax-social-studio:0.4.0-rc1 -f backend/Dockerfile.studio backend
DOCKER_BUILDKIT=1 docker build \
  --platform linux/amd64 \
  --label org.slax.release=0.4.0-rc1 \
  -t slax-social-web:0.4.0-rc1 -f frontend/Dockerfile frontend
```

4. Registrar `docker image inspect` (ID, digests, tamanho, created) em `docs/phase43/RELEASE_IMAGES.json`.
5. Sanidade: rodar o container da API em rede isolada, sem portas públicas, apontando para banco descartável; executar `pytest` da imagem ou `/api/health/live`.
6. Não substituir `slax-social-api-1`/`web`/`video-worker`; nenhum `compose up`.

## Estado atual

**Não executado.** Aguardando autorização para consumir recursos do host. Nenhuma imagem `0.4.0-rc1` existe na EC2 (verificado em 07/11).
