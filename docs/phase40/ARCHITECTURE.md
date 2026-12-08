# Fase 4.0 — Integração com redes sociais (mock)

Painel de conexões, OAuth simulado com cofre, adaptadores de publicação por rede e reconciliação. **Nenhuma credencial real, nenhuma chamada oficial e nenhuma publicação externa.**

## Redes e limites contratuais

| Rede | Texto máx. | Título máx. | Mídia | Escopos declarados |
|---|---:|---:|---|---|
| Instagram | 2.200 | 100 | vídeo | `instagram_business_basic`, `instagram_business_content_publish` |
| Facebook | 63.206 | 200 | texto ou vídeo | `pages_manage_posts`, `pages_read_engagement` |
| TikTok | 2.200 | 150 | vídeo | `video.publish`, `video.upload` |
| YouTube Shorts | 5.000 | 100 | vídeo | `.../auth/youtube.upload` |
| X | 280 | 280 | texto ou vídeo | `tweet.write`, `tweet.read` |

Todas as entradas têm `official: false` e motivo `official_api_documentation_credentials_and_homologation_pending`. Os nomes de escopo descrevem o contrato **do mock**, não uma recomendação de versão vigente.

## Estados de conexão

`not_configured` · `awaiting_authorization` · `connected` · `insufficient_permission` · `expired` · `error` · `unavailable`

`expired` é calculado em leitura a partir de `expires_at`; não depende de job.

## OAuth simulado

```mermaid
sequenceDiagram
  participant Admin
  participant API
  participant DB
  Admin->>API: POST /connections/{rede}/begin
  API->>DB: social_oauth_attempts (state_hash, expira em 10 min)
  API-->>Admin: authorize_url mock + state
  Admin->>API: POST /connections/{rede}/callback (state, code, conta)
  API->>DB: valida state (não consumido, não expirado, mesmo ator)
  API->>DB: token mock selado no cofre + status connected
  API-->>Admin: conexão (modo mock)
```

- `state` é aleatório (32 bytes), guardado apenas como SHA-256, de uso único e com expiração.
- Token é um valor **mock**, cifrado com `TokenVault` (Fernet/MultiFernet) vinculado a `connection_id + generation`.
- Desconectar incrementa `generation` e apaga o ciphertext; token antigo deixa de abrir.
- Nenhum token aparece em log, resposta ou relatório.

## Publicação

```mermaid
stateDiagram-v2
  [*] --> ready
  [*] --> scheduled
  scheduled --> simulated_published: tick/dispatch quando vence
  ready --> simulated_published: dispatch
  ready --> cancelled
  scheduled --> cancelled
  simulated_published --> [*]
  cancelled --> [*]
```

Validações antes de aceitar:

1. conexão `connected` e não expirada;
2. escopos da rede presentes;
3. direitos: `third_party` bloqueado; `licensed` exige evidência;
4. limites de título/legenda da rede;
5. vídeo exige `.mp4`/`.mov` nas redes de vídeo;
6. agendamento futuro;
7. chave idempotente por ator.

`dispatch` grava recibo `mock-<hash>` com `real: false`, `published: false`. `reconcile` devolve `confirmed_mock` e **nunca** permite reenvio automático.

## Painel

`frontend/src/SocialConnections.tsx`, renderizado na seção **Redes sociais**. Mostra por plataforma: rótulo, status, conta, permissões, expiração, limites, limitações e histórico de erro; botões Conectar (simulado) e Desconectar para admin. Inclui formulário de publicação simulada e tabela de recibos.

## Endpoints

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

## Segurança

- CSRF/Origin herdados do middleware global (`X-Slax-Request` + `Origin`).
- RBAC: escrita só para admin (publicação permite editor), leitura para admin/editor.
- Cofre exige arquivo com permissão `0600`, sem symlink, 1–8 chaves.
- Nenhum transporte HTTP real é instanciado: não existe cliente de rede neste módulo.
- Auditoria: conexão iniciada, conectada, desconectada, publicação criada, despachada e cancelada.

## Como habilitar (somente isolado)

```bash
ENVIRONMENT=development
SOCIAL_ENABLED=true
SOCIAL_VAULT_KEY_FILE=/run/secrets/social_vault_keys
SOCIAL_OAUTH_MINUTES=10
SOCIAL_TOKEN_DAYS=30
```

`production` mantém a camada desligada por construção, mesmo com a flag ligada.

## Limitações

- Não há API oficial homologada, AppID/Secret, permissões reais nem revisão de app.
- `official: false` em todas as redes; nomes de escopo não foram reconfirmados.
- Sem upload real de mídia, sem processamento remoto, sem métricas reais.
- Recibo é mock; `unknown` continua incerto e não autoriza reenvio.
- Direitos de conteúdo de terceiros exigem base legal e autorização específica.
