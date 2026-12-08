# Contratos Meta — Fase 3.4 técnica

## Evidência consultada e limites

Consulta nesta execução: coleção oficial da Meta [Instagram API no Postman](https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api). Ela distingue Instagram Login de Facebook Login e documenta os escopos `instagram_business_basic` e `instagram_business_content_publish`. Não solicitamos mensagens/comentários, permissões de Pages, descoberta irrestrita nem insights não confirmados.

A página oficial de [Business Login](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/business-login/) retornou HTTP429; a página de [Content Publishing](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing/) não ficou acessível. Não houve tentativa de contornar bloqueio. **Não foi possível reconfirmar integralmente OAuth/renovação/permissões/revogação e todos os endpoints de publicação do fluxo Instagram Login na documentação vigente.** A seção de Reels da coleção consultada usa Facebook Login; ela não é prova suficiente para trocar o host e habilitar execução real.

Por isso o código implementa contratos candidatos **exclusivamente com `httpx.MockTransport`**. Nenhuma versão atual da Graph API foi declarada homologada. `v25.0` é fixture explícita dos testes, não recomendação de versão vigente.

## Contratos candidatos cobertos pelos mocks

| Operação | Contrato candidato | Estado |
|---|---|---|
| Consentimento | `https://www.instagram.com/oauth/authorize` | Builder testado; runtime usa authorize local simulado |
| Troca de código | POST `https://api.instagram.com/oauth/access_token` | Mock apenas; revalidar contrato/resposta antes de real |
| Long-lived | GET `https://graph.instagram.com/access_token`, `ig_exchange_token` | Mock apenas; revalidar |
| Renovação | GET `https://graph.instagram.com/refresh_access_token`, `ig_refresh_token` | Mock apenas; revalidar regras/lifetime |
| Conta | GET `/me`, campos `user_id,username` | Mock apenas; revalidar ID e campos |
| Escopos | GET `/me/permissions` | Mock apenas; revalidar suporte exato/retorno |
| Revogação | DELETE `/me/permissions` | Mock apenas; revalidar; desconexão local purga token mesmo com falha |
| Mídias próprias | GET `/me/media` | Mock apenas; sem scraping, descoberta de terceiros ou métricas inventadas |
| Contêiner Reel | POST `/{account}/media`, `media_type=REELS` | Contrato candidato; só URL `media.invalid` no simulador |
| Processamento | GET `/{container}?fields=status_code` | Mock dos estados; sem polling real |
| Finalização | POST `/{account}/media_publish`, `creation_id` | Mock e aprovação explícita; nunca publicado real |

IDs e tokens retornados pelo simulador são sintéticos. O transporte real não é configurável por flags ou credenciais. `INSTAGRAM_MODE=mock` só funciona em `test/development`; `production` bloqueia inclusive mocks. Não há armazenamento de App ID/Secret reais nesta fase.

## Revalidação obrigatória para homologação real

Confirmar no produto Instagram Login liberado: URLs, métodos, versão suportada, campos/IDs, escopos concedidos e efetivos, formatos de respostas, regras de token, revogação e limites de publicação. Substituir os contratos candidatos somente após essa conferência e testes. Implementar adaptador de rede explicitamente autorizado com allowlist, sem redirects/proxy/retry de POST, logs redigidos, mídia temporária segura e reconciliação de resultado incerto.

Referência do cofre: [documentação oficial Fernet/MultiFernet](https://cryptography.io/en/latest/fernet/). A chave é externa; ciphertext vincula conta e geração. Rotação por MultiFernet está testada em unidade; operação administrativa de rotação de todo o banco ainda depende de runbook/implementação posterior.
