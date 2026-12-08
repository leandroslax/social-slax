# Seletor de IA e correção do Chat de publicação — 08/12/2026

## Objetivo

Permitir escolher o motor de IA na barra superior (pago já configurado, local ou API própria),
com edição de chave, e fazer o Chat de publicação usar esse motor para gerar título, descrição
e hashtags antes de publicar.

## Diagnóstico

| Sintoma | Causa |
|---|---|
| Botão “Enviar e publicar” travado | `aiReady` falso: `alibaba_available=False` |
| IA “sem orçamento” | leitura do Redis falhava; o ledger real tinha **66 micro-US$** |
| Redis errado | dentro da API, `redis` resolvia para **172.26.0.6** (Redis do `accounts18`), não para o Social (172.24.0.2) |

O Redis do Social não usa senha; o do `accounts18` usa. Como a API estava ligada à rede do perfil,
o hostname `redis` apontava para o banco errado e o `except` do status zerava a IA.

## Correções

1. **REDIS_URL explícito** para `slax-social-ohio-redis-1` nos 6 serviços do Compose, com backup
   `compose.ohio.json.bak-*` e recriação de api/worker/scheduler/video-worker/publisher.
2. **Módulo `app/ai`**:
   - `ai_settings` (migração **022**) com motor escolhido e chave custom criptografada (Fernet,
     chave em `/run/secrets/ai_vault_key`, nunca no banco em claro);
   - `GET/PUT /api/ai/settings` e `POST /api/ai/test`;
   - provedores: **Alibaba Qwen Flash** (pago, com orçamento), **custom** (OpenAI compatível) e
     **Qwen local** (marcado indisponível enquanto não houver serviço local autorizado).
3. **Workflow editorial** passou a usar o motor selecionado (`app.ai.service.generate`).
   - **Ollama dedicado** `slax-social-ohio-ollama-1` (rede interna, 8 GB de teto, volume próprio) com `qwen2.5:1.5b`;
   - provedor local via `/api/chat`, custo zero, timeout de 300 s.
4. **Barra superior**: componente `AiSelector` com seletor + botão **Editar** (Base URL, modelo,
   chave). A chave não volta para o navegador.
5. Mensagem de link bloqueado agora **pergunta** se o usuário pode enviar o arquivo.

## Deploy

- Imagens `slax-social-api:0.5.10-ai2` e `slax-social-web:0.5.10-ai1`.
- Schema **022_ai_settings**; `download-proxy` e `publisher` mantidos nas versões anteriores.
- 8/8 serviços Social healthy; site 200.

## Testes executados na EC2

| Teste | Resultado |
|---|---|
| Migração 021 → 022 em banco isolado | ok |
| Chave custom criptografada e não legível no banco | ok |
| Troca custom → alibaba preservando chave | ok |
| Geração editorial real (Alibaba) | título, descrição e 6 hashtags; custo ~66 micro-US$ |
| Status final | `engine=alibaba`, IA disponível, orçamento **US$ 0,4998** |

## Limitações

- **Download por link continua bloqueado** por YouTube/Instagram (“Sign in to confirm you’re not a bot”).
  Sem cookies autorizados do proprietário, o caminho é enviar o arquivo.
- Qwen local roda em CPU (sem GPU): respostas curtas em ~3 s; descrição editorial pode levar 10–20 s e ocasionalmente retorna JSON inválido (o chat pede para tentar de novo).
- A API própria foi validada apenas no armazenamento; falta testar contra um endpoint real.
- O chat executa um pipeline fixo e seguro (download → direitos → marca → texto → publicação);
  ainda não é um agente com tool-calling livre.
- Apenas YouTube Shorts está conectado; Instagram/Facebook/TikTok aparecem como pendentes.

## Próximos passos

1. Cookies do YouTube (do proprietário) para baixar links do próprio canal, com segredo na EC2.
2. Agente com plano + ferramentas permitidas e perguntas de esclarecimento.
3. Conexões Instagram/Facebook/TikTok com OAuth real.
4. Teste da API própria com endpoint real do usuário.
