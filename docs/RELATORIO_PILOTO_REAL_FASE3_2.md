# Social SLAX — piloto real controlado da Fase 3.2

Data: 05/11/2026. **Preparação editorial executada; geração profissional real pendente.** Produção preservada em 0.3.1/schema005. Desenvolvimento 0.3.2-dev/schema006, sem implantação. Nenhuma aprovação de conteúdo foi concedida.

## 1. Auditoria e infraestrutura

Auditoria por AWS SSM no perfil autorizado, sem reinícios compartilhados. Baseline: 29 containers, oito serviços Social saudáveis (API, web, worker, scheduler, video-worker, qwen-bridge, PostgreSQL e Redis). Filas Social vazias. HTTPS readiness respondeu `ok`. Memória disponível inicial: 10.926,02 MiB; disco livre 133,50 GiB; load1 0,57. Swap livre 7,69 GiB de 16 GiB: a memória do host é compartilhada e exige monitoramento.

Nenhuma nova porta, instância, modelo, assinatura ou API foi habilitada. Qwen e OpenJarvis permanecem serviços compartilhados existentes. A configuração de inferência real permaneceu desligada. As verificações de saúde não fazem inferência.

## 2. Reaproveitamento e alterações

Reutilizados: cliente HTTPS com DNS público fixado/TLS/limites/robots, ingestão e deduplicação do radar, agrupamento de editoras, contratos ScenePlan, PostgreSQL de desenvolvimento, Docker Compose isolado, testes e componentes de revisão existentes.

Criados:

- `docs/piloto32/PLANO_PILOTO.json`: fontes, hashes, roteiro, seis cenas/45 s, proposta de custo e orçamento autorizado zero.
- `docs/piloto32/REVISAO_EDITORIAL.md`: material legível de revisão, limitações e direção audiovisual.
- `scripts/prepare-pilot32.py`: validação do plano e ingestão idempotente exclusivamente no PostgreSQL isolado; proíbe banco produtivo e exige schema006.
- Este relatório e evidências privadas em `private/pilot32/`.

Atualizados README e relatório geral. Não houve mudança de código da aplicação, endpoints, migrações, imagens produtivas ou Nginx. A ingestão usou título/trecho curto curados manualmente a partir da coleta HTML; não se trata de um novo parser RSS nem de extração editorial automática. Banco de desenvolvimento recebeu duas fontes desativadas e dois registros do mesmo assunto; nenhuma coleta periódica nova. Nenhum registro produtivo foi alterado.

## 3. Pauta e verificação

Pauta de educação/serviço sobre a nova data do Mundo SENAI em Santa Catarina. Comunicado oficial de 04/11/2026 e página do evento consultados em 05/11, ambos HTTP 200. Links, horários e SHA-256 estão no plano. [Comunicado FIESC](https://www.fiesc.com.br/pt-br/imprensa/devido-chuvas-no-estado-mundo-senai-tem-nova-data-de-12-14-de-novembro) e [página do evento](https://mundosenai.sc.senai.br/).

São duas páginas do **mesmo grupo institucional**, não duas fontes independentes. O sistema mantém **Não verificada**, sem revisor humano. Isso não significa que a notícia seja falsa: indica ausência do aceite de evidências exigido pelo fluxo. Datas e horários devem ser reconsultados antes da geração. A página do evento não informa data de publicação; nenhuma foi inventada para ela.

O roteiro foi preparado manualmente com atribuição às fontes. Não houve geração Qwen ou OpenAI. Não foram reutilizadas fotografias, vídeos ou textos integrais de terceiros. A prévia disponível é o storyboard textual; não existe prévia audiovisual desta notícia.

## 4. Provedores e configuração

| Provedor | Disponível neste código | Estado real / configuração pendente |
|---|---|---|
| OpenAI | Contratos HTTP de imagem/voz testados com mocks | Revisão editorial via API ainda não implementada neste módulo; opcional e fora do orçamento recomendado. Sem chave detectada no Social |
| ElevenLabs | Resposta de TTS com timestamps validada em mock | Cliente real, segredo restrito, voice_id PT-BR, direitos comerciais, créditos e teste de pronúncia pendentes; `fixture-voice` não é voz de produção |
| Runway | Submissão/poll/cancel de vídeo em mock | Cliente real, segredo, créditos/licença e ingestão segura pendentes. Geração de imagem inicial é proposta, não adaptador entregue |
| Qwen local | Integração anterior preservada; controles desligados | Nenhum novo modelo/processo. Sem inferência nesta preparação; revisão assistida pode ser ativada futuramente com limites |

Não foram encontradas variáveis de chave desses três provedores nos containers Social. A inspeção não procurou credenciais em outros projetos e não comprova ausência de contas externas. Saldos, vozes e direitos não foram consultados autenticadamente. Configurar segredos por arquivo restrito/mecanismo de secrets da aplicação, nunca pelo chat, frontend ou relatório.

## 5. Proposta financeira — nenhuma autorização concedida

Preços consultados em 05/11/2026: [Runway API](https://docs.dev.runwayml.com/guides/pricing/) e [ElevenLabs API](https://elevenlabs.io/pricing/api). Estimativas de consumo, não cotação ou garantia de qualidade. Não equivalem ao desembolso mínimo necessário para abrir contas ou comprar créditos.

| Provedor / operação opcional | Chamadas geradoras | Unidades | USD estimado |
|---|---:|---:|---:|
| Runway gen4_image_turbo — três bases ilustrativas | 3 | 6 créditos | 0,06000 |
| Runway gen4_turbo — três clipes de 5 s | 3 | 75 créditos | 0,75000 |
| ElevenLabs Multilingual v2 — roteiro de 516 caracteres | 1 | 516 caracteres | 0,04128 |
| OpenAI editorial | 0 | 0 tokens | 0,00000 |
| Qwen | 0 nesta preparação | Sem cobrança externa; usa recursos EC2 | 0,00000 externo |
| **Total variável proposto** | **7** | **81 créditos Runway + TTS** | **0,85128** |

Runway: US$0,01 por crédito, vídeo 5 créditos/s e imagem turbo 2 créditos. ElevenLabs: referência US$0,08/1000 caracteres. Confirmar preço do plano e licença da voz antes de autorizar. Polling, download e eventuais uploads são operações adicionais a dimensionar; sete é o número de chamadas geradoras, não total HTTP. Não haverá repetição automática de POST incerto.

Alternativa: cartelas/calendários autorais e apenas TTS, consumo estimado US$0,04128, com a mesma pendência de conta/licença/qualidade. Roteiro manual, cartelas locais e eSpeak evitam API paga, mas a voz robótica e as fixtures não atendem à homologação profissional pedida. Não se declarou o objetivo atendido por essa alternativa. Música fica ausente para evitar direitos não comprovados.

**Limite efetivo atual: US$0,00.** O código rejeita transporte real (`live_transport_blocked`), geração aceita somente mock/local_fixture e a rede de ferramentas é interna. A reserva financeira atual é fictícia; não deve ser reutilizada como proteção de cobrança real. Não existe permissão financeira escondida no consentimento de teste.

Proposta para eventual autorização: teto de consumo de US$2,00, uma execução por vez, até sete chamadas geradoras planejadas e nenhuma compra/assinatura automática. Antes de habilitar a execução, implementar reserva real persistente por operação, reconciliação/ID remoto, expiração da autorização, limite de polling/tempo e parada por cancelamento, fonte alterada, orçamento insuficiente ou estado incerto. Cancelar tarefa remota pode não estornar cobrança. Estes controles de consumo real ainda são pendências, não testes concluídos.

## 6. Fluxo de revisão e audiovisual

Preparados título, roteiro de 81 palavras, seis cenas contíguas, legendas em texto e direção de identidade visual, movimento, encerramento e ilustração. Duração-alvo 45 s; a duração final e a sincronização dependem de áudio real. Pretendida saída 1080×1920/H.264/AAC. Três clipes de cinco segundos seriam intercalados com cartelas autorais; não são 45 segundos de filmagem exclusiva. Não representar imagens geradas como registro do evento; identificar ilustração IA.

O painel existente possui notícias/fontes, planos, versões, sugestões de alteração do planejamento, storyboard, simulação e prévia/download de fixture autenticados. O fluxo legado possui aprovação/rejeição humana, bloqueada pelas evidências. **O consentimento de simulação não aprova conteúdo.**

Pendências antes do piloto real no painel: integrar a notícia/roteiro/cenas ao mesmo registro de execução real; adaptar player/download protegido ao MP4 real; exibir custos reservados/faturados; registrar pedidos de alteração, rejeição e aprovação do vídeo/versionamento com auditoria. Não basta liberar o endpoint de fixture em produção. O usuário poderá revisar o material textual no arquivo de revisão; não há URL pública de desenvolvimento nem vídeo para aprovar nesta etapa.

## 7. Testes desta preparação

- **124 testes Python/API passaram em 25,46 s**, incluindo autenticação, perfis, orçamento fictício, cancelamento, recuperação, contratos externos e regressão. Um aviso preexistente de depreciação Starlette/httpx; sem falhas.
- **Build TypeScript/Vite passou em 5,85 s**; bundle JS 291,37 kB, gzip 87,32 kB.
- **Playwright: um fluxo passou em 23,6 s (30,2 s total)**, incluindo interface desktop e móvel e fluxos existentes com mocks. A notícia real nova foi testada pelo preparador/DB, não por um novo fluxo audiovisual no navegador.
- **Coleta real: duas páginas HTTP 200** com robots, limite de corpo e SHA-256. Não houve chamadas de geração externa.
- **Integração real PostgreSQL isolado:** dois artigos, um assunto e um grupo editorial. Segunda ingestão de cada URL retornou uma duplicata e zero criação; verificação permaneceu `unverified`, sem revisor. Contrato de seis cenas/45 s validado.
- **Ruff do script novo passou**. Executado sob guarda de banco exclusivamente `db/slax_development`, schema006. Nenhuma migração aplicada.
- Evidências: `private/pilot32/tests-ssm.json`, `collection-ssm.json`, `resources-ssm.json` e plano com hashes; logs completos também no desenvolvimento EC2.
- Não executados: APIs pagas, áudio natural real, alinhamento ElevenLabs real, geração Runway, reprodução/download do MP4 desta notícia e homologação humana. Não há MP4 desta notícia a testar.

Testes de mídia históricos da Fase 3.2 permanecem documentados em `RELATORIO_TESTES_FASE3_2.md`: fixtures locais 15/30/45/60 s, codecs/duração, legendas proporcionais e download autenticado. Esses resultados não validam o áudio ElevenLabs, sincronização real, transições profissionais, reprodução humana ou conteúdo visual desta notícia. Não foram repetidas renderizações pesadas sem mudança no compositor.

## 8. Infraestrutura final e recursos

Comparação final: **29/29 containers originais ativos, sem alteração do início de execução**; oito serviços Social saudáveis; processos principais Nginx, Qwen e OpenJarvis iguais à baseline. Qwen `/health` e OpenJarvis `/health`: HTTP 200. HTTPS público readiness: `ok`. Nenhum container temporário de desenvolvimento ficou ativo; volumes e artefatos foram mantidos.

Amostragem de 20 pontos durante parte dos testes (intervalos de aproximadamente 2 s mais o tempo de `docker stats`): pico agregado observado do desenvolvimento **108,67% de um núcleo**, memória **813,28 MiB**; memória disponível mínima do host **9.903,09 MiB**, disco livre mínimo **133,50 GiB**. São picos amostrados, não máximos contínuos ou medições de geração externa. Não se mediu tempo/consumo de vídeo real, pois ele não foi gerado. O limite de ferramentas permaneceu 1 CPU/1,5 GiB e execução sequencial.

O script de consolidação inicialmente falhou ao interpretar `786.2MiB` sem espaço. Foi corrigido para aceitar unidades compactas e a auditoria foi repetida com sucesso; não houve falha ou mudança nos serviços. Não foram encontradas falhas nos testes da aplicação. Há somente o aviso de depreciação descrito acima.

## 9. Rollback e riscos

Produção não foi modificada: nenhum rollback é necessário para esta preparação. O backup da implantação anterior foi localizado; não se repetiu restauração nem se declarou novo ensaio nesta etapa. O ensaio histórico consta nos relatórios anteriores. Dados/artefatos do desenvolvimento foram preservados.

Permanece a incompatibilidade conhecida da 0.3.1 literal com novos campos de ScenePlan; o artefato rollback031-compatible32 foi testado anteriormente em isolamento e não foi implantado. Nenhuma alteração nova do contrato foi feita aqui. Antes de futura implantação: backup atualizado restaurado isoladamente, aprovação específica e ensaio de rollback com jobs drenados, sem downgrade destrutivo de banco.

Riscos: preços/planos variáveis, custo de tentativa malsucedida, notícia envelhecida, ausência de evidência independente, direitos comerciais não comprovados, voz ou ilustrações inadequadas, saída Runway 720:1280 precisando composição/upscale para 1080×1920 e recursos compartilhados da EC2. Upscale não cria detalhe nativo; qualidade depende de inspeção humana.

## 10. Situação e próximos passos

| Estado | Resultado |
|---|---|
| Preparado | Pauta, fontes, roteiro/storyboard, direção audiovisual, custo e proposta de ativação |
| Testado com mock | Contratos externos, segurança, falhas, autorização, orçamento fictício e fluxo existentes |
| Testado com serviço real | Coleta HTTPS oficial; PostgreSQL isolado e saúde produtiva; sem geração externa |
| Pendente de autorização | Qualquer chamada paga e eventual implantação em produção, separadamente |
| Pendente de implementação/configuração | Clientes reais, segredos/licenças/voz/créditos, financeiro real, ingestão segura e revisão específica de vídeo real |
| Pendente de validação humana | Evidências e roteiro; depois, vídeo real completo, áudio, legendas e download |

**O Social SLAX ainda não está pronto para executar o piloto profissional apenas cadastrando chaves.** A preparação forneceu material revisável e identificou as integrações que precisam ser concluídas. Zero chamadas pagas, zero vídeo real novo, zero inferência Qwen e zero publicação nesta etapa. Não se declara o piloto homologado nem se inicia a próxima fase.

Para prosseguir: escolher cartelas+TTS ou a opção Runway, confirmar teto e contas/licenças disponíveis; concluir os bloqueios técnicos indicados mantendo chamadas desativadas; só então executar o lote expressamente autorizado no desenvolvimento isolado e encaminhar à revisão humana. Autorizar custos não autoriza implantação nem aprovação automática de conteúdo.
