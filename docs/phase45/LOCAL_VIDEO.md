# Fase 4.5 — Modelos locais de vídeo

Três modelos operam sobre o renderizador FFmpeg existente (`news38-v1`), sem API externa.

| Modelo | Uso | Cartão máx. | Durações |
|---|---|---:|---|
| `fast_news` | Notícia rápida, fato central e fonte | 2,5 s | 15/20/30 s |
| `curiosity` | Curiosidade informativa com ressalva | 3,5 s | 15/20/30 s |
| `trend_summary` | O que cresce, por que importa e o que falta saber | 4,0 s | 15/20/30 s |

Cada plano entrega: 1080×1920 (9:16), hook/desenvolvimento/fechamento, segundos somando a duração exata, `human_approval_required: true` e `publish_enabled: false`.

Catálogo exposto em `GET /api/videoapi/local-templates`.

## Limites

- O **plano** é testado (15 casos). A renderização MP4 dos três modelos novos ainda não foi executada nesta fase; o renderizador em si foi validado em 3.8 com quatro amostras 15/30/45/60 s.
- FFmpeg não está instalado no Mac local; a renderização exigiria a imagem `slax-social-studio` em ambiente isolado.
- Nenhuma mídia de terceiros é usada; grafismos e trilha são originais/sintéticos.
