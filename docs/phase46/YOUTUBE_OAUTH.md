# Fase 4.6 — YouTube: configuração futura (Google Cloud)

**Nada foi conectado.** O módulo `backend/app/youtube/` opera apenas em modo mock, sem endpoint oficial, sem token real e sem upload.

## Passos no Google Cloud Console (a executar quando autorizado)

1. Criar/selecionar um projeto no Google Cloud Console.
2. Ativar **YouTube Data API v3**.
3. Configurar a **tela de consentimento OAuth** (tipo externo, domínio verificado, política de privacidade).
4. Criar credencial **OAuth 2.0 Client ID** (Web application).
5. Escopos mínimos: `https://www.googleapis.com/auth/youtube.upload` (canal/conta). Para leitura de canal, avaliar `youtube.readonly` separadamente.
6. Redirect URI exato (HTTPS) da release, ex.: `https://social.slax.com.br/api/youtube/connections/callback`.
7. Conectar o canal **R4DAR (@r4darbrasil)** em conta de teste/gerenciada.
8. Confirmar quotas vigentes: padrão **10.000 unidades/dia**; upload custa **1.600 unidades** (≈6 uploads/dia) — reconfirmar na documentação oficial.
9. Verificar restrições para projetos **não auditados**: uploads tendem a ficar **privados** até a auditoria do projeto; confirmar antes de prometer publicação pública.

## O que já existe no código

- `GET /api/youtube/status` — estado, canal esperado, quota e modo mock.
- `POST /connections/begin` + `/callback` — OAuth simulado com `state` de uso único e token cifrado no cofre.
- `POST /uploads` — valida título (≤100), descrição (≤5000), tags (≤30) e quota.
- `POST /uploads/{id}/dispatch` — envio **simulado**, recibo `mock-yt-…`, `visibility: private`.
- Auditoria de conexão, preparo, envio e cancelamento.

## O que falta para o real

- Credenciais OAuth e refresh token reais no cofre.
- Transporte HTTP oficial (hoje inexistente por construção).
- Upload resumível de mídia, retomada e tratamento de erros/quota reais.
- Webhook/polling de processamento e verificação de status do vídeo.
- Auditoria do projeto Google para publicação pública.
