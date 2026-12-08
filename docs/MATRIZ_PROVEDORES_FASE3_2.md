# Social SLAX — matriz de provedores, Fase 3.2

Consulta documental: **05/11/2026**. Nenhuma conta, chave, assinatura ou geração externa foi utilizada. Preço publicado não confirma acesso, qualidade, latência ou preço contratual para a conta SLAX. Nenhuma recomendação constitui contratação.

| Opção | Capacidades e integração nesta entrega | Preço observado / situação | Qualidade, latência e disponibilidade reais | Direitos comerciais |
|---|---|---|---|---|
| Qwen existente | Inteligência editorial; adaptador anterior reutilizado e desativado | Sem API paga adicional; CPU/RAM existentes não são gratuitas | Servidor compartilhado preservado; nenhuma inferência desta fase | Dados/fontes e uso editorial continuam sujeitos a revisão |
| OpenAI imagem | Codec HTTP de imagem com `gpt-image-2`; teste com MockTransport | Por tokens e parâmetros; **cotação por imagem/vídeo não homologada** | Sem chamada real; conta, quotas e qualidade não verificados | Termos aplicáveis e direitos dos insumos não verificados para a conta |
| OpenAI voz | Codec `/v1/audio/speech`, voz e velocidade; respostas WAV simuladas | **Tarifa aplicada não verificada**; não inferida do preço de outro modelo | PT-BR solicitado por instrução; naturalidade e timbre não testados | Divulgação de voz sintética e termos precisam de revisão |
| OpenAI vídeo/Sora | **Indisponível no catálogo**, nenhum adaptador ativo | Não estimado | API retirada em 24/09/2026 segundo documentação oficial | Não aplicável nesta entrega |
| Runway `gen4_turbo` | Image-to-video assíncrono, consulta/cancelamento; codec com mocks | **5 créditos/s × US$ 0,01 = US$ 0,05/s**, referência publicada | Modelo/conta não verificados ao vivo; sem avaliação visual ou SLA medido | Licença do material de entrada e termos da conta pendentes |
| Luma | Avaliação documental; adaptador **não implementado** nesta entrega | Agents/Ray 3.2: 720p, 5 s = **100 créditos**; 1080p, 5 s = **400 créditos**. Conversão contratual para USD **não verificada** | Documentação atual difere da API Dream Machine legada; exige nova validação de esquema | Não verificados |
| Kling direto | Avaliação; adaptador **não implementado** | Preços/modelos **não verificados**; página pública não forneceu esquema legível suficiente | Acesso e autenticação não testados; versões via terceiros não equivalem à API direta | Não verificados |
| ElevenLabs | Codec TTS com timestamps de caracteres; áudios/alinhamentos simulados | Página API: Multilingual v2 **US$ 0,08/1.000 caracteres**, referência. Tarifa exata de conta, formato e endpoint não homologada | Sem voz real ou qualidade PT-BR avaliada; disponibilidade da conta não verificada | Dependem do plano, voz e termos; não homologados nesta entrega |
| Arquivo local licenciado | Registro gerenciado, hash, formato e atestação de direitos; imagens e MP4 | Custo de API zero para arquivos já disponíveis; licença e infraestrutura podem ter custos | Compositor testado com padrões próprios, não com acervo externo real | Verificação por arquivo obrigatória; formulário não concede licença |
| eSpeak local | Dois perfis sintéticos PT-BR e velocidade; usado somente em testes isolados | API zero; CPU/disco da EC2 observados separadamente | Funciona tecnicamente; naturalidade profissional **não validada** | Fixtures próprias autorizadas para teste, sem publicação |

As capacidades de imagem são documentadas na [API OpenAI](https://developers.openai.com/api/docs/guides/image-generation); voz e instruções na [documentação TTS](https://developers.openai.com/api/docs/guides/text-to-speech). A retirada de vídeos consta em [Deprecations](https://developers.openai.com/api/docs/deprecations). A existência de páginas antigas de Sora não foi tratada como disponibilidade atual.

A referência Runway é o [preço oficial da API](https://docs.dev.runwayml.com/guides/pricing/) e seu [contrato HTTP](https://docs.dev.runwayml.com/api/). O codec preparado usa clipes de 5/10 s e razão 720:1280; o compositor produz 1080×1920, mas redimensionar não acrescenta detalhe à origem. Outros modelos, resoluções, tentativas e imagens iniciais podem ter custos diferentes.

A Luma documenta os créditos por duração/resolução e a dependência da conversão em USD na [tabela Agents](https://docs.agents.lumalabs.ai/guides/pricing/); o [guia legado](https://docs.lumalabs.ai/docs/video-generation) aponta para a plataforma nova. Não foi entregue um adaptador legado presumindo compatibilidade com Ray 3.2.

ElevenLabs: [preços publicados](https://elevenlabs.io/pricing/api) e [TTS com alinhamento](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps). A documentação de [faturamento](https://elevenlabs.io/docs/overview/administration/billing) associa uso comercial aos planos pagos e restringe o plano gratuito a uso não comercial com atribuição. A conta SLAX e as vozes não foram homologadas; nada foi contratado. Kling: [portal oficial consultado](https://kling.ai/document-api/guides/get-started/quick-start); a avaliação não confirmou preços nem contrato técnico completo.

## Estimativas e escolha posterior

- **Econômico:** arquivos próprios/licenciados + composição local; API marginal zero no teste. Busca automática em bancos de mídia não foi integrada; o registro gerenciado recebe arquivos previamente autorizados.
- **Híbrido recomendado para o primeiro piloto autorizado:** imagens + pequenos clipes Runway + TTS, mantendo composição local. É recomendação técnica para testar, não resultado de comparação visual real.
- **Premium:** mais cenas geradas; qualidade superior não foi comprovada, e cada cena continua condicionada a preço, licença e revisão.

Somente como referência aritmética, cobrir 15/30/45/60 segundos a US$ 0,05/s corresponderia a US$ 0,75/1,50/2,25/3,00 de vídeo. Isso exclui arredondamento por cena, imagens iniciais, narração, impostos, falhas e novas tentativas. Por exemplo, três cenas de 3/6/6 s podem exigir clipes de 5/10/10 s: **25 segundos faturáveis, US$ 1,25**, antes dos demais insumos. O storyboard considera esse arredondamento e mantém estimativa total incompleta quando faltam tarifas.

O orçamento pago autorizado permanece **US$ 0,00**. Qualquer validação real requer autorização específica, acesso à conta, preços atualizados e direitos dos insumos. Nenhum custo simulado é registrado como cobrança real.
