# Social SLAX — Fase 4.0

**07/11/2026 · America/Sao_Paulo · desenvolvimento local; produção intocada**
**Produção: 0.3.1 / schema 005_editorial. Candidato: 0.4.0-dev / schema 013_social40_connections.**
**Parecer: integração social entregue em modo simulado, com cofre, RBAC e reconciliação; conexão real bloqueada por credenciais e documentação oficial.**

## 1. Objetivo

Preparar a plataforma para conectar contas e gerenciar publicações em Instagram, Facebook, TikTok, YouTube Shorts e X, usando apenas APIs oficiais quando existirem — **sem** credencial real, chamada externa ou publicação nesta fase.

## 2. Funcionalidades implementadas

| Recurso | Comportamento |
|---|---|
| Painel de conexões | 5 redes com rótulo, status, conta, permissões, expiração, limites, limitações e erro |
| OAuth mock | `begin` gera `state` de uso único (SHA-256, 10 min) e URL `mock.invalid`; `callback` valida e conecta |
| Cofre | Token **mock** cifrado com `TokenVault` (Fernet/MultiFernet), vinculado a conexão + geração |
| Desconexão | Incrementa geração, apaga ciphertext e zera escopos |
| Status | `not_configured`, `awaiting_authorization`, `connected`, `insufficient_permission`, `expired`, `error`, `unavailable` |
| Publicação | Valida conexão, escopo, direitos, limites de texto e mídia; agenda ou deixa pronta |
| Despacho | Executa adaptador **mock**, grava recibo `mock-<hash>` com `published=false`, `real=false` |
| Cancelamento | Permitido antes do despacho; terminal não reabre |
| Reconciliação | Retorna `confirmed_mock`; **nunca** permite reenvio automático |
| Fila | `slax.social.tick` a cada 60 s (só em test/development com flag) |
| Auditoria | Conexão iniciada/conectada/desconectada, publicação criada/despachada/cancelada |
| Interface | `SocialConnections.tsx` na seção Redes sociais, com capturas desktop e mobile |

## 3. Arquivos modificados

**Novos (15):** `backend/app/social/{__init__,contracts,errors,models,providers,service,router}.py`, `backend/migrations/versions/013_social40_connections.py`, `backend/tests/test_social40.py`, `frontend/src/SocialConnections.tsx`, `frontend/tests/zzz_social40.spec.ts`, `docs/phase40/{ARCHITECTURE.md,README.md,social-desktop.png,social-mobile.png}`.

**Alterados (7):** `backend/app/{config,main,worker}.py`, `backend/migrations/env.py`, `frontend/src/PlatformHub.tsx`, `frontend/tests/platform.spec.ts`, `scripts/serve-test.py`.

## 4. Alterações no banco

Migration **013_social40_connections** (aditiva, anterior 012):

- `social_connections` — plataforma única, conta, status, escopos, token cifrado, geração, expiração, erro.
- `social_oauth_attempts` — `state_hash` (PK), ator, plataforma, consumido, expiração.
- `social_publications` — ator, conexão, plataforma, título, legenda, mídia, direitos, estado, agendamento, tentativas, recibo, erro; unicidade `(actor_id, key)`.

Candidato passa a **52 tabelas de aplicação + Alembic = 53**. `downgrade` bloqueado. `alembic upgrade head` e `check` sem drift.

## 5. APIs implementadas

| Método | Rota | Papel |
|---|---|---|
| GET | `/api/social/status` | autenticado |
| GET | `/api/social/connections` | autenticado |
| POST | `/api/social/connections/{platform}/begin` | admin |
| POST | `/api/social/connections/{platform}/callback` | admin |
| POST | `/api/social/connections/{platform}/disconnect` | admin |
| POST | `/api/social/publications` | admin/editor |
| GET | `/api/social/publications` | admin/editor |
| GET | `/api/social/publications/{id}` | admin/editor |
| POST | `/api/social/publications/{id}/dispatch` | admin |
| POST | `/api/social/publications/{id}/cancel` | admin |
| POST | `/api/social/publications/{id}/reconcile` | admin |

Toda resposta de publicação carrega `published: false`, `real: false`, `paid_calls: 0` e `human_approval_required: true`.

## 6. Testes executados

- `backend/tests/test_social40.py` — **15 testes**.
- Playwright `frontend/tests/zzz_social40.spec.ts` — **1 teste** (conexão, publicação mock, desconexão, capturas).
- Regressão completa: **347 aprovados, 2 skips (`ffmpeg` ausente), 0 falhas**, 43,83 s.
- Migração 013: aplicada e sem drift.

## 7. Resultados reais

| Execução | Resultado |
|---|---|
| Pytest | 347 passed · 2 skipped · 0 failed · 43,83 s |
| Playwright (7 arquivos) | 7 aprovados após ajuste do spec de plataforma |
| Build | 1.641 módulos · JS 370,45 kB / gzip 107,44 kB |
| Tabelas | 53 (52 app + Alembic) |
| Custo | US$ 0 |

## 8. Evidências

- [Captura desktop](docs/phase40/social-desktop.png) · [mobile](docs/phase40/social-mobile.png)
- `private/phase40/pytest-full.log` · `private/phase40/playwright.log`
- `docs/phase40/ARCHITECTURE.md` (matriz de redes, máquina de estados, endpoints)

## 9. Recursos consumidos

- Execução local; nenhum container de produção, namespace EC2 ou modelo carregado.
- pytest ~44 s; Playwright ~1 min em máquina carregada.

## 10. Custos externos

- APIs oficiais: **0 chamadas**. Tokens reais: **0**. Publicações: **0**. **US$ 0**.

## 11. Problemas encontrados

1. `platform.spec.ts` ainda procurava o bloco antigo “Outras redes” removido pelo novo painel — teste desatualizado, não regressão de produto.
2. `rights35.spec.ts` falhou em cascata porque o teste anterior não criava o ativo esperado.
3. Sob carga alta (muitos processos Chrome residuais), a suíte chegou a 2,6 min; após limpeza, 7/7 em ~1 min.

## 12. Correções realizadas

- Spec de plataforma atualizado para o painel novo (5 redes, 5 botões, status “Não configurado”).
- Servidores de teste órfãos encerrados antes da execução.
- `SocialConnections` passou a ser carregado apenas na seção Redes sociais (sem custo nas demais telas).

## 13. Pendências

- **Credenciais e apps oficiais** por rede; revisão de permissões e do app Meta/Google/TikTok/X.
- **Endpoints oficiais**: nenhum foi implementado; nomes de escopo são contrato de mock.
- **Upload de mídia real**, processamento remoto, rate limits e webhooks.
- **Métricas reais** por rede (dependem de API autorizada).
- **Publicação real** continua desabilitada; exige fase própria com autorização.
- **Histórico de erros por conexão:** hoje há o último erro + eventos de auditoria; histórico dedicado por tentativa entra na 4.1.
- **Logotipos oficiais:** o painel usa apenas rótulos textuais, para não usar marca de terceiro sem autorização.

## 14. Riscos

- Contrato de cada rede pode divergir do mock (limites, formatos, revisão de app).
- Token mock não exercita expiração/renovação reais.
- Direitos de terceiros e likeness continuam exigindo base legal.
- Painel pode dar falsa sensação de “conectado” — rótulos dizem explicitamente “simulado”.

## 15. Critérios de aceite

| Critério | Situação |
|---|---|
| Painel de conexões funcional | **PASS** — UI + API |
| Contratos de integração documentados | **PASS** — matriz e estados |
| Adaptadores testados | **PASS** — 5 redes, mock |
| Fluxo de publicação simulado | **PASS** — ready/scheduled/dispatch |
| Nenhuma publicação externa | **PASS** — `real: false` |
| Nenhuma credencial real exposta | **PASS** — token mock cifrado |

## 16. Próximos passos (Fase 4.1)

1. Radar nacional com filtros por estado, cidade, categoria, fonte e período.
2. Classificação de tendências sem métricas inventadas.
3. Geração assistida com Qwen local **somente** sob autorização.
4. Fluxo editorial completo com duas aprovações e invalidação.
5. Upload manual, direitos, fila, agendamento e métricas declaradas.
