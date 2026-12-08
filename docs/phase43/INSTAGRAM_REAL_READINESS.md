# Fase 4.3 — Prontidão para o Instagram real

**Estado atual:** apenas `MockTransport`, `official: false`. Nenhum AppID, token ou chamada real.

## O que já existe no código

| Peça | Situação |
|---|---|
| `state` OAuth de uso único (hash, 10 min) | implementado e testado |
| Cofre Fernet com binding conta+geração | implementado e testado |
| Validação de escopos e expiração | implementado |
| Publicação idempotente e recibo mock | implementado |
| Reconciliação sem reenvio | implementado (mock) |
| Auditoria de conexão/publicação | implementado |

## O que falta para conectar de verdade

1. **App Meta** aprovado (Business), produto *Instagram Login* habilitado.
2. **Permissões** `instagram_business_basic` e `instagram_business_content_publish` **reconfirmadas** na documentação vigente (a página oficial foi lida apenas parcialmente pela ferramenta em 07/11).
3. **Redirect HTTPS** de produção registrado no app (ex.: `https://social.slax.com.br/api/instagram/oauth/callback`).
4. **Transporte real** (hoje inexistente por construção): fábrica `httpx.Client` habilitada só com `INSTAGRAM_MODE=live` + credenciais em cofre + flag de autorização.
5. **Troca/renovação de token** oficial e tratamento de expiração.
6. **Mídia**: hospedagem HTTPS temporária acessível pela Meta; para Reels, container + polling + publish.
7. **Rate limits, códigos de erro e webhooks** oficiais.
8. **Reconciliação remota** de recibo (hoje só mock) e bloqueio de reenvio incerto.
9. **Direitos**: para conteúdo de terceiros, autorização documental antes de publicar.
10. **Teste em conta de teste** aprovada pela Meta, sem publicar no perfil principal.

## O que **não** será feito sem autorização

- Criar app, contratar, publicar, usar token pessoal, contornar revisão ou usar API não oficial.
- Chamar endpoint real sem `INSTAGRAM_MODE=live` explícito e credencial em cofre.

## Comandos/arquivos que precisarão mudar

- `backend/app/instagram/provider.py` — fábrica de transporte real (inexistente hoje).
- `backend/app/social/service.py` — usar transporte real quando habilitado.
- `backend/app/social/providers.py` — marcar `official: true` somente após homologação.
- `compose.yaml` — montar segredo do app e variáveis de modo live.
