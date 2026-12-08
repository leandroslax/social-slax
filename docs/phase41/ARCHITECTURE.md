# Fase 4.1 — Automação editorial integrada

Camada **somente leitura** que agrega o fluxo editorial já existente (radar → pauta → roteiro → render → aprovações → publicação simulada) e expõe os 17 passos com estado honesto, bloqueios, aprovações e métricas apenas quando existem.

## Por que agregar e não recriar

As fases 3.5–4.0 já entregaram radar, verificação, roteiro, render, duas aprovações, fila e publicação mock. A 4.1 **não cria um segundo workflow**: lê `automation37_runs`, `av35_script_versions`, `av35_demo_jobs`, `automation37_decisions`, `social_publications` e `platform_metric_snapshots`.

## Os 17 passos

| # | Passo | Fonte |
|---:|---|---|
| 1 | Coletar tendências | `research_jobs.state` |
| 2 | Verificar fontes | `video_productions` + verificação humana |
| 3 | Classificar relevância | score editorial existente |
| 4 | Selecionar pauta | `production_id` |
| 5 | Gerar roteiro | `script_id` + revisão |
| 6 | Apresentar roteiro | versão disponível |
| 7 | Aprovar roteiro | decisão versionada válida |
| 8 | Preparar vídeo | `job_id` |
| 9 | Gerar mídia | `real_video_file_created` |
| 10 | Validar direitos/integridade | `video_binding` |
| 11 | Apresentar prévia | vínculo válido |
| 12 | Aprovar vídeo | decisão humana atual |
| 13 | Selecionar redes | ainda não vinculado |
| 14 | Agendar | `social_publications.scheduled_at` |
| 15 | Publicar | apenas `simulated_published` |
| 16 | Consultar resultados | **indisponível** sem API oficial |
| 17 | Registrar métricas | **indisponível** sem métricas reais |

Estados: `done`, `current` (próximo passo), `pending`, `blocked`, `unavailable`.

## Regras preservadas

- Duas decisões independentes: roteiro e vídeo.
- Aprovação antiga/invalidada não libera render nem publicação.
- Silêncio nunca é autorização; `publish` só aparece com decisão humana e recibo mock.
- Publicação real continua desabilitada por construção.

## Radar nacional

`GET /api/radar/trends` aceita `region`, `state`, `city`, `source_id`, `days`, `min_score`, `category`, `viral`, `diversify`, `national`.
- `state`/`city` casam com `radar_trends.region` (taxonomia existente).
- `source_id` filtra por artigo daquela fonte.
- `days` usa `last_seen`; `min_score` usa a pontuação editorial.
- `viral` **não classifica**: retorna `viral_potential: null` e `metrics_availability` explicando que não há métricas oficiais.

UI: filtros de região, categoria, período e relevância mínima; o texto informa que potencial viral está indisponível.

## Métricas

`GET /api/editorial41/metrics` devolve contagens de publicações por estado e, para métricas, **somente** `platform_metric_snapshots` (registro manual do administrador). Sem snapshots: `available: false`, totais `null` e motivo explícito.

## Endpoints

| Método | Rota | Papel |
|---|---|---|
| GET | `/api/editorial41/overview` | autenticado |
| GET | `/api/editorial41/pipeline/{run_id}` | admin/editor |
| GET | `/api/editorial41/pipeline/{run_id}/gate` | admin/editor |
| GET | `/api/editorial41/metrics` | admin/editor |

## Limitações

- Passos 13–17 não têm vínculo persistido entre `Run37`, redes e recibo; a 4.1 mostra o estado real, sem inventar ligação.
- Métricas por rede dependem de API oficial; hoje só existe registro manual.
- Nenhuma migration nesta fase: não houve necessidade de novo dado.
