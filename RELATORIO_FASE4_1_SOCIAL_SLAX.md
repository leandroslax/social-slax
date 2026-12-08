# Social SLAX — Fase 4.1

**07/11/2026 · America/Sao_Paulo · desenvolvimento local; produção intocada**
**Produção: 0.3.1 / schema 005_editorial. Candidato: 0.4.0-dev / schema 013_social40_connections.**
**Parecer: fluxo editorial integrado e auditável em leitura, com filtros nacionais e métricas honestas; passos 13–17 ainda sem vínculo persistido.**

## 1. Objetivo

Integrar os componentes já existentes (radar, verificação, roteiro, render, aprovações, fila e publicação simulada) em um fluxo operacional visível, sem recriar o que as fases anteriores entregaram.

## 2. Funcionalidades implementadas

| Recurso | Comportamento |
|---|---|
| Pipeline de 17 passos | `GET /api/editorial41/pipeline/{run}` lê Run37, roteiro, render, decisões e publicação |
| Estados honestos | `done`, `current`, `pending`, `blocked`, `unavailable` |
| Gate de publicação | `GET .../gate` explica bloqueios e aprovações; `published: false` sempre |
| Visão geral | contagens de execuções do dia, pendências de roteiro/vídeo/bloqueios e publicações |
| Radar nacional | filtros `region`, `state`, `city`, `source_id`, `days`, `min_score`, `category`, `viral` |
| Potencial viral | **não classificado**: `viral_potential: null` + motivo explícito |
| Métricas | somente `platform_metric_snapshots`; sem dados → `available: false` e totais `null` |
| UI do radar | filtros de período e relevância mínima; aviso de viral indisponível |

## 3. Arquivos modificados

**Novos (5):** `backend/app/flow41/{__init__,service,router}.py`, `backend/tests/test_flow41.py`, `docs/phase41/{ARCHITECTURE.md,README.md}`.

**Alterados (3):** `backend/app/main.py` (router), `backend/app/intelligence/router.py` (filtros), `frontend/src/Radar.tsx` (período/relevância).

## 4. Alterações no banco

**Nenhuma.** A fase é de agregação sobre dados existentes; migration permanece em 013. Nenhum dado é reescrito.

## 5. APIs implementadas

| Método | Rota | Papel |
|---|---|---|
| GET | `/api/editorial41/overview` | autenticado |
| GET | `/api/editorial41/pipeline/{run_id}` | admin/editor |
| GET | `/api/editorial41/pipeline/{run_id}/gate` | admin/editor |
| GET | `/api/editorial41/metrics` | admin/editor |

`/api/radar/trends` ganhou `state`, `city`, `source_id`, `days`, `min_score` e `viral`, mantendo compatibilidade com `region`, `category`, `diversify` e `national`.

## 6. Testes executados

- `backend/tests/test_flow41.py` — **8 testes**.
- Regressão completa: **355 aprovados, 2 skips (`ffmpeg` ausente), 0 falhas**, 52,13 s.
- Playwright completo: 7 fluxos (radar, estúdio, automação, redes sociais).

## 7. Resultados reais

| Execução | Resultado |
|---|---|
| Pytest | 355 passed · 2 skipped · 0 failed · 52,13 s |
| Playwright | 7/7 · 47,6 s |
| Build | 1.641 módulos · JS 371,14 kB / gzip 107,69 kB |
| Migration | nenhuma (schema 013 preservado) |
| Custo | US$ 0 |

## 8. Evidências

- `private/phase41/pytest-full.log`, `private/phase41/playwright.log`
- `docs/phase41/ARCHITECTURE.md` (tabela dos 17 passos e fontes)
- Testes: `backend/tests/test_flow41.py`

## 9. Recursos consumidos

- Execução local; nenhum container/produção, nenhum modelo carregado.
- pytest ~52 s; Playwright ~1 min.

## 10. Custos externos

- 0 chamadas pagas, 0 inferências Qwen, 0 publicações. **US$ 0**.

## 11. Problemas encontrados

1. `approve_video` aparecia como concluído sem decisão humana, porque o vínculo técnico (`video_binding`) era confundido com aprovação. Corrigido: agora exige `Decision37` de vídeo com `action=approve` e binding atual.
2. `job.output` podia ser nulo em execuções recém-criadas; leitura passou a usar fallback seguro.
3. A UI do radar não expunha período/relevância; adicionados sem quebrar o filtro de região existente.
4. Corrida de `scene_count` reapareceu sob carga: o plano era criado com 6 cenas em vez de 8. Corrigido lendo o valor do `select` de estilo no DOM no momento do clique e forçando 8 para o estilo dinâmico.

## 12. Correções realizadas

- Separação explícita entre **direitos/integridade** (passo 10) e **aprovação de vídeo** (passo 12).
- Fallback de `output` e remoção de import não utilizado.
- `SceneWorkshop` passou a derivar `style`/`scene_count` do DOM no clique, eliminando a corrida de estado do React.
- Filtros novos no radar com validação de faixa (`days` 0–365, `min_score` 0–100).

## 13. Pendências

- **Passos 13–17 sem vínculo persistido:** não há FK entre `Run37`, redes selecionadas e recibo de publicação; a fase mostra o estado real, sem inventar ligação.
- **Métricas reais por rede:** dependem de APIs oficiais autorizadas.
- **Fila inteligente unificada:** a fila existe no módulo platform; a integração visual completa fica para a 4.2.
- **Upload manual → pipeline:** o upload existe, mas não cria `Run37`; integração pendente.

## 14. Riscos

- Agregação pode mascarar divergência entre módulos se os vínculos forem criados de forma inconsistente no futuro.
- Filtro por `region` textual depende da taxonomia cadastrada; cidades fora da lista não aparecem.
- Potencial viral continuar indisponível é correto, mas limita decisões editoriais baseadas em engajamento.

## 15. Critérios de aceite

| Critério | Situação |
|---|---|
| Fluxo editorial integrado | **PASS (leitura)** — 17 passos |
| Aprovações funcionando | **PASS** — roteiro e vídeo independentes |
| Upload manual validado | **PASS** — módulo platform (fases anteriores) |
| Agendamento simulado | **PASS** — `social_publications` |
| Auditoria completa | **PASS** — eventos existentes + gate |
| Testes de ponta a ponta | **PASS** — 7 fluxos Playwright; pipeline sem UI dedicada (API) |

## 16. Próximos passos (Fase 4.2)

1. Homologação técnica completa e matriz de evidências.
2. Segurança: revisão de RBAC, CSRF, upload e permissões mínimas.
3. Backup/restore em ambiente isolado e compatibilidade 0.3.1↔013.
4. Release candidate com imagens imutáveis, digests e inventário.
5. Plano de rollback e checklist operacional — sem deploy.
