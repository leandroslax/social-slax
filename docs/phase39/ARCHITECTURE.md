# Fase 3.9 — Arquitetura de geração de vídeos por API

Camada abstrata, independente de provedor, para solicitar vídeos a APIs externas **sem** integrar, contratar ou chamar nenhum provedor real nesta fase.

## O que existe

| Componente | Arquivo | Função |
|---|---|---|
| Contrato de entrada | `backend/app/videoapi/contracts.py` | Prompt, duração, aspecto, direitos, idempotência |
| Erros | `backend/app/videoapi/errors.py` | `VideoAPIError` traduzido para HTTP 409 |
| Provedores | `backend/app/videoapi/providers.py` | Registro + adaptadores simulados determinísticos |
| Persistência | `backend/app/videoapi/models.py` | `videoapi_generations` (durável, auditável) |
| Ciclo de vida | `backend/app/videoapi/service.py` | Criar, submeter, consultar, cancelar, retentar, tick |
| API HTTP | `backend/app/videoapi/router.py` | 8 endpoints sob `/api/videoapi` |
| Migração | `backend/migrations/versions/012_videoapi39_generations.py` | Tabela aditiva |
| Tarefa | `backend/app/worker.py` | `slax.videoapi.tick` (a cada 60 s, só em test/development com flag) |
| Testes | `backend/tests/test_videoapi39.py` | 15 testes, sem rede e sem credencial |

## Catálogo de provedores

| Nome | Estado | Uso |
|---|---|---|
| `simulated-generic` | disponível | Fluxo completo, sem custo |
| `simulated-veo` | disponível | Limite de 30 s, sem retentativa |
| `simulated-runway` | disponível | Limite de 20 s, aspectos 9:16 e 1:1 |
| `simulated-costly` | disponível | Exercita orçamento estimado (sem cobrança) |
| `veo` | **indisponível** | Documentação/credenciais/orçamento pendentes |
| `runway` | **indisponível** | Documentação/credenciais/orçamento pendentes |

Nenhum endpoint, escopo ou contrato real foi inventado. Provedores reais só entram com documentação oficial, adaptador revisado e autorização.

## Máquina de estados

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> submitted
  submitted --> processing
  processing --> ready
  submitted --> failed
  processing --> failed
  queued --> cancelled
  submitted --> cancelled
  processing --> cancelled
  failed --> submitted: retry (até 3)
  ready --> [*]
  failed --> [*]
  cancelled --> [*]
```

`ready` significa **apenas** que a mídia simulada está disponível para validação técnica e prévia. Nunca publica e nunca aprova.

## Limites e custos

- Cota diária global (`VIDEOAPI_DAILY_LIMIT`, padrão 3).
- Orçamento mensal estimado em micro-USD (`VIDEOAPI_MONTHLY_BUDGET_MICRO_USD`, padrão 0).
- Provedor billable com orçamento 0 → `provider_budget_not_authorized`; acima do teto → `monthly_budget_exceeded`.
- Estimativa gravada por geração; **nenhuma cobrança** é feita nesta fase.
- Tentativas limitadas (`VIDEOAPI_MAX_ATTEMPTS`, padrão 3).

## Direitos

`own`, `licensed`, `synthetic` são aceitos; `licensed` exige `rights_evidence`; `third_party` é **bloqueado** nesta fase (sem autorização/base legal comprovada).

## Como habilitar (somente ambiente isolado)

```bash
ENVIRONMENT=development
VIDEOAPI_ENABLED=true
VIDEOAPI_DAILY_LIMIT=3
VIDEOAPI_MONTHLY_BUDGET_MICRO_USD=0
```

Em `production` a camada permanece desligada por construção, mesmo com a flag ligada.

## Endpoints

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

## Como adicionar um provedor real (fase futura)

1. Ler a documentação oficial e registrar versão, escopos, limites e política de uso.
2. Criar adaptador que implemente o mesmo contrato (`submit`, `poll`, `cancel`), com transporte injetável e `MockTransport` nos testes.
3. Manter `available=False` até haver credencial em cofre, orçamento aprovado e homologação.
4. Nunca logar token; nunca publicar automaticamente; nunca aceitar `unknown/not_found` como sucesso.
5. Repetir testes de idempotência, timeout, retentativa e cancelamento.

## Limites da prova

- Adaptadores simulados: **não** comprovam latência, qualidade, formato ou custo de provedores reais.
- Sem credencial real, sem chamada paga, sem download de mídia externa.
- Substituição do renderizador local por API externa continua decisão de fase futura.
