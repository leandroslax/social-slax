# Meta e provedores futuros — checklist, sem ativação

## Estado nesta fase

Facebook/Meta for Developers ainda indisponível ao usuário. Nenhum AppID, AppSecret ou token real foi solicitado, lido ou utilizado. Transporte continua exclusivamente `httpx.MockTransport`; nem flags nem a inclusão de credenciais habilitam transporte real. A versão `v25.0` do mock é fixture histórica, não uma recomendação de versão vigente.

Nesta rodada foram tentadas leituras oficiais de:

- [Business Login](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/business-login/): retornou429 à ferramenta.
- [Content Publishing](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing/): conteúdo inacessível pela ferramenta.

Não se contornou o bloqueio. A documentação oficial não foi integralmente reconfirmada. Os nomes `instagram_business_basic` e `instagram_business_content_publish` descrevem o contrato existente do código/mock; precisam de reconfirmação para o produto e versão escolhidos. Não se misturam contratos Instagram Login e Facebook Login nem se inventam permissões/endpoints para resolver o bloqueio.

## Quando o app estiver disponível e o usuário autorizar

1. Confirmar produto/fluxo oficial escolhido e versão Graph suportada, conta profissional e identidade do titular. Conferir requisitos de acesso/revisão do app na documentação oficial acessível.
2. Rever permissões mínimas efetivamente necessárias. Não solicitar mensagens/comentários por conveniência. Não usar token pessoal improvisado.
3. Definir callback HTTPS exato para a release futura, ambientes separados e state de uso único vinculado à sessão. Homologar erro, replay, expiração, CSRF e desconexão.
4. Provisionar AppID/Secret/chave do cofre fora de código, logs, manifests e relatórios. Definir rotação, revogação, proteção de backups e menor privilégio. Nenhum segredo deve ser colado no chat ou README.
5. Reconfirmar contratos de troca/renovação/reautorização de token e conferir permissões concedidas. Conexão mock não equivale a conexão real.
6. Projetar mídia HTTPS temporária segura, compatibilidade Reels, direitos documentais, atribuição e vinculação entre Run37, versão do vídeo, Asset/direitos e ReelOperation. Não publicar para testar disponibilidade do domínio.
7. Homologar processamento, falha, rate limits, expiração e resultado incerto. Recibo precisa correlacionar operação, conta, geração, container e mídia; não adivinhar correspondência por título ou primeiro item.
8. O domínio `reconciliation.invalid/mock-only` é somente protocolo de fixture; **não é endpoint Meta**. O transporte oficial correspondente ainda deve ser implementado e homologado. Resultado unknown/not_found não permite reenviar um POST incerto.
9. Toda entrega exige decisão humana atual. **A Fase3.8 desabilita liberação por silêncio mesmo para autorizações antigas das07:00.** Rejeição, correção, pausa, mudança de fonte/direitos/arquivo bloqueiam avanço.
10. Qualquer publicação externa, implantação, migração produtiva ou custo exige autorização específica e um plano concreto. App disponível não equivale a autorização automática.

## APIs de roteiro, voz, imagem e vídeo

Conforme orientação do usuário, ficam para configuração posterior. Não houve escolha/ativação de provedor pago nesta fase. Preservar interfaces independentes, limites por tarefa/dia/mês, consentimento, timeout, concorrência1, rastreabilidade, versões e aprovação antes do render editorial. Recursos gerados por APIs futuras precisarão de nova validação técnica/perceptual e direitos compatíveis.

Qwen local continua preservado e sem inferência desta fase. Não carregar outro modelo para substituir a ausência de APIs. Adaptador preparado ou mock aprovado não comprova qualidade de provedor real.
