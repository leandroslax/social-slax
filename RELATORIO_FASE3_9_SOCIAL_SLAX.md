# Social SLAX — Fase 3.9

**07/11/2026 · America/Sao_Paulo · desenvolvimento local; produção intocada**
**Produção: 0.3.1 / schema 005_editorial. Candidato: 0.4.0-dev / schema 012_videoapi39.**
**Parecer: arquitetura entregue e testada com adaptadores simulados; integração real com provedores permanece bloqueada por documentação, credenciais e orçamento.**

## 1. Objetivo

Preparar a plataforma para gerar vídeos por APIs externas sem contratar, configurar ou chamar nenhum provedor real nesta fase, mantendo o renderizador local como alternativa de testes e o fluxo editorial intacto.

## 2. Funcionalidades implementadas

| Recurso | Comportamento |
|---|---|
| Camada abstrata | `submit` / `poll` / `cancel` padronizados, independentes de provedor |
| Registro de provedores | Catálogo com disponibilidade, limites, aspectos, custo estimado e motivo de indisponibilidade |
| Configuração | 4 chaves (`VIDEOAPI_ENABLED`, cota diária, orçamento mensal, tentativas); desligada por padrão |
| Validação | Prompt texto puro, duração, aspecto, direitos e evidência de licença |
| Tarefas assíncronas | Estados duráveis + `slax.videoapi.tick` a cada 60 s (só em test/development) |
| Status | `queued → submitted → processing → ready/failed/cancelled` |
| Erros | 409 com código de domínio; sem vazamento de detalhe interno |
| Retentativas | Até 3, somente a partir de `failed`, com contador auditado |
| Cancelamento | Suportado por provedor; bloqueia polling posterior |
| Custos estimados | Estimativa em micro-USD gravada por geração; nenhuma cobrança |
| Limites | Cota diária global e teto mensal estimado |
| Histórico | Lista, detalhe e auditoria por geração |
| Direitos | `own`/`licensed`/`synthetic` aceitos; `third_party` bloqueado; licença exige evidência |

## 3. Arquivos modificados

Novos:

- `backend/app/videoapi/{__init__,contracts,errors,models,providers,service,router}.py`
- `backend/migrations/versions/012_videoapi39_generations.py`
- `backend/tests/test_videoapi39.py`
- `docs/phase39/{ARCHITECTURE.md,README.md}`

Alterados:

- `backend/app/config.py` (4 chaves novas)
- `backend/app/main.py` (router, handler e versão `0.4.0-dev`)
- `backend/app/worker.py` (task `slax.videoapi.tick` e beat condicional)
- `backend/migrations/env.py` (import do modelo)
- `frontend/package.json` (versão `0.4.0-dev`)

Nenhum arquivo das fases 3.7/3.8 foi refeito ou removido.

## 4. Alterações no banco

Migration **012_videoapi39**, aditiva, anterior 011:

- Tabela `videoapi_generations` com: provedor, chave idempotente, dia, estado, prompt, duração, aspecto, direitos, evidência, vínculo opcional de roteiro, request/result JSON, custo estimado, id externo, tentativas, polls, erro e timestamps.
- Unicidade `(actor_id, key)`; índices em ator, provedor, dia e estado.
- `downgrade()` bloqueado por segurança.
- Candidato passa a **49 tabelas de aplicação + Alembic = 50**.
- `alembic upgrade head` e `alembic check` sem drift em SQLite descartável.

## 5. APIs implementadas

| Método | Rota | Papel |
|---|---|---|
| GET | `/api/videoapi/status` | autenticado |
| GET | `/api/videoapi/providers` | autenticado |
| POST | `/api/videoapi/generations` | admin |
| GET | `/api/videoapi/generations` | admin/editor |
| GET | `/api/videoapi/generations/{id}` | admin/editor |
| POST | `/api/videoapi/generations/{id}/poll` | admin |
| POST | `/api/videoapi/generations/{id}/cancel` | admin |
| POST | `/api/videoapi/generations/{id}/retry` | admin |

Toda resposta carrega `paid_calls: 0`, `publish_enabled: false` e `human_approval_required: true`.

## 6. Testes executados

```bash
cd backend
../.venv/bin/python -m pytest -q
```

- Novos: `tests/test_videoapi39.py` — **15 testes**.
- Regressão completa: **332 aprovados, 2 skips (`ffmpeg` ausente), 0 falhas**, 40,57 s.
- Migração: `alembic upgrade head` + `alembic check` — sem drift.

Cobertura dos testes novos: desligado por padrão, bloqueio em produção, catálogo sem provedor real, criação sem publicação, polling até `ready`, idempotência, cota diária, provedor desconhecido/indisponível, duração/aspecto, direitos, orçamento, cancelamento, retentativa com limite, histórico/detalhe, RBAC e tick.

## 7. Resultados reais

| Execução | Resultado |
|---|---|
| Pytest completo | **332 passed · 2 skipped · 0 failed** · 40,57 s |
| Testes 3.9 | 15/15 |
| Migração 012 | aplicada e sem drift |
| Produção | não tocada |

## 8. Evidências

- `private/phase39/pytest-full.log`
- `private/phase39/alembic-check.log`
- `backend/tests/test_videoapi39.py`
- `docs/phase39/ARCHITECTURE.md`

## 9. Recursos consumidos

- Execução local no Mac; nenhum container, namespace ou serviço da EC2 foi usado.
- pytest: ~40,6 s de parede.
- Nenhum modelo carregado, nenhuma inferência, nenhum download.

## 10. Custos externos

- Provedores pagos: **0 chamadas**.
- Qwen: **0 inferências**.
- Publicações: **0**.
- **US$ 0** de consumo externo.

## 11. Problemas encontrados

1. Endpoints sem corpo retornavam **415** porque o middleware exige `Content-Type: application/json` em métodos não-GET — comportamento existente, resolvido nos testes enviando `{}`.
2. `third_party` não existia no contrato e retornava **422** em vez do bloqueio de domínio **409** — literal ampliado e bloqueio movido para o serviço.
3. Erro de provedor desconhecido escapava como **500** — unificado em `VideoAPIError` com handler global.

## 12. Correções realizadas

- `errors.py` centraliza `VideoAPIError`; `providers` e `service` usam o mesmo tipo.
- Contrato de direitos inclui `third_party` apenas para responder bloqueio explícito.
- Testes de polling/cancelamento/retentativa enviam corpo vazio JSON conforme o middleware.
- Chaves de teste normalizadas para o mínimo de 8 caracteres.

## 13. Pendências

- **Provedores reais:** documentação oficial, versão de API, escopos, limites, política de uso e credenciais.
- **Orçamento real:** tabela de preços vigente e autorização de gasto por tarefa/dia/mês.
- **Mídia externa:** download seguro, validação técnica, armazenamento, retenção e direitos.
- **Callbacks/webhooks:** contrato oficial, assinatura e reconciliação de resultado incerto.
- **UI de seleção de provedor:** a camada é API-only nesta fase; entra na 4.1/4.2.
- **Homologação:** nenhum provedor real foi testado; simulados não provam latência, qualidade ou custo.

## 14. Riscos

- Adaptador simulado pode mascarar exigências reais (rate limit, formato, duração máxima, moderação).
- Estimativa de custo é declarativa; sem tarifa oficial não há previsão confiável.
- Provedor pode mudar contrato sem aviso; exige versão fixada e teste de contrato.
- Conteúdo gerado por terceiros traz risco autoral e de likeness; direitos precisam de revisão.

## 15. Critérios de aceite

| Critério | Situação |
|---|---|
| Arquitetura extensível | **PASS** — contrato único + registro |
| Adaptadores simulados funcionando | **PASS** — 4 disponíveis |
| Nenhuma chamada paga | **PASS** — 0 |
| Nenhuma credencial real | **PASS** — 0 |
| Testes automatizados aprovados | **PASS** — 15 novos, 332 totais |
| Documentação completa | **PASS** — arquitetura + README + este relatório |

## 16. Próximos passos (Fase 4.0)

1. Camada de conexões sociais com OAuth mock e cofre.
2. Painel de conexões com sete estados e auditoria.
3. Adaptadores de publicação por rede com validação de formato/permissão/direitos.
4. Reconciliação de recibo remoto e bloqueio de reenvio incerto.
5. Nenhuma publicação real, nenhuma credencial real.
