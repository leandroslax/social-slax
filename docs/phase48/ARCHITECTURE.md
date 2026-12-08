# Fase 4.8 — Arquitetura do Recompartilhamento

## Fluxo

```mermaid
flowchart LR
  A[Upload local] --> B[Classificação de direitos]
  B --> C[Job de adaptação]
  C --> D[Render FFmpeg 9:16]
  D --> E[Prévia]
  E --> F[Direitos confirmados?]
  F -->|não| G[Bloqueio de aprovação]
  F -->|sim| H[Aprovação humana]
  H --> I[Exportação local]
```

## Direitos

| Classe | Aprovação |
|---|---|
| `own` | liberada (conteúdo próprio) |
| `licensed` | exige status `confirmed` + evidência |
| `authorized` | exige status `confirmed` + evidência |
| `third_party_unauthorized` | sempre bloqueada |

Importação por URL responde **409 `url_import_not_permitted`** até haver autorização técnica e de direitos.

## Render

- Saída **1080×1920**, `scale` + `crop` (sem distorcer), SAR 1.
- Zoom opcional 1.0–2.0 com crop central.
- Cabeçalho/rodapé com barras e textos por template.
- Marca R4DAR (PNG transparente) com posição, tamanho e transparência configuráveis.
- Legenda queimada opcional, crédito à fonte no rodapé.
- Áudio preservado (`aac 160k`); vídeo `libx264`, CRF 20.
- Prévia de 6 s em 540×960, CRF 27.
- Em produção o job vai para a fila **slax-video** (imagem studio com FFmpeg). Sem FFmpeg, o render é **simulado e identificado** (`engine: simulated-no-ffmpeg`).

## Templates

| Template | Rodapé padrão |
|---|---|
| reels | Instagram · @r4dar.com.br |
| shorts | YouTube · @r4darbrasil |
| tiktok | TikTok · em breve |
| facebook | Facebook · R4DAR |

## IA editorial

Heurística local (`engine: local-heuristic`): título, descrição com fonte, hashtags por template/tema, sugestão de 3 cortes quando duração ≥ 20 s e avisos de verificação. Nenhuma chamada paga.

## API

| Método | Rota |
|---|---|
| GET/POST | `/api/reshare48/sources` (POST multipart) |
| POST | `/api/reshare48/sources/url` (bloqueado) |
| PATCH | `/api/reshare48/sources/{id}/rights` |
| POST | `/api/reshare48/sources/{id}/jobs` |
| GET | `/api/reshare48/jobs` · `/jobs/{id}` |
| POST | `/api/reshare48/jobs/{id}/analyze` · `/render` · `/approve` · `/export` |
| GET | `/api/reshare48/jobs/{id}/preview` |
