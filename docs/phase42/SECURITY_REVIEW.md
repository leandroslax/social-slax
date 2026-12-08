# Fase 4.2 — Revisão de segurança

Escopo: código local e configuração do repositório. **Nenhum teste ofensivo contra produção**, nenhuma credencial real, nenhuma alteração na EC2.

## Controles verificados

| Controle | Implementação | Evidência |
|---|---|---|
| Autenticação | Sessão opaca + hash; expiração; `current_user` | `tests/test_foundation.py`, `test_security42.py` (401 anônimo) |
| RBAC | `roles('admin'/'editor'/'viewer')` nos endpoints novos | `test_security42.py` (viewer 403 em 4 rotas) |
| CSRF/Origem | Middleware exige `Origin` exato + `X-Slax-Request: 1` | `test_security42.py` |
| Content-Type | Métodos não-GET exigem JSON (exceto upload binário) | `test_security42.py` (415) |
| Credenciais | Cofre Fernet com binding conta+geração; nenhum token em resposta | `test_social40.py`, `test_security42.py` |
| Upload | Tamanho, tipo, leitura privada, nome gerado | `tests/test_platform33.py`, `test_professional33.py` |
| Rate limit | `limited()` em login/rotas sensíveis | `tests/test_foundation.py` |
| Auditoria | `audit_events` para ações sensíveis | `test_security42.py` |
| Cabeçalhos | `no-store`, `nosniff`, `referrer-policy` | middleware em `app/main.py` |
| Isolamento de containers | rede interna, sem porta pública, limites de memória/CPU | `docs/phase38/ISOLATED_VALIDATION.json` |
| Menor privilégio no runtime | rootfs `read_only`, `cap_drop: ALL`, `no-new-privileges`, secrets Docker | `compose.yaml` (produção) |

## Superfícies novas (3.9–4.1)

| Superfície | Risco | Mitigação |
|---|---|---|
| `/api/videoapi/*` | gasto/custo | desligado por padrão; `production` bloqueia; provedor billable exige orçamento |
| `/api/social/*` | credencial/publicação | OAuth mock, token mock cifrado, `published: false`, sem transporte HTTP real |
| `/api/editorial41/*` | vazamento de estado | apenas leitura; admin/editor; sem dados sensíveis |
| Filtros do radar | injeção | parâmetros tipados, `Query` com faixa e `max_length` |
| Upload | path traversal | nome gerado, storage privado, sem symlink |

## Riscos known não corrigidos nesta fase

1. **SG 10051 aberto para `0.0.0.0/0`** (Zabbix trapper) — fora do escopo Social; exige decisão do responsável.
2. **IAM root** em uso — recomendação de menor privilégio permanece.
3. **Dois serviços systemd em falha** fora do Social (`slax-quant-smoke`, `systemd-networkd-wait-online`).
4. **Swap alto** na EC2 (9,5 GiB) — monitorar, não alterado.
5. Backup produtivo do Social limitado a dumps de 04/11 + snapshot de 09/09.

## Parecer

Controles do Social SLAX no escopo testado: **aprovados**. Os riscos 1–5 são de infraestrutura compartilhada e **não** foram alterados por esta fase.
