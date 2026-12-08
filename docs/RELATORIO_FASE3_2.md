# Social SLAX — relatório técnico da Fase 3.2

**Implementada e validada tecnicamente em ambiente isolado na EC2. Não implantada em produção.** Data: 05/11/2026. Candidato **0.3.2-dev / 006_generation**. Conferência de infraestrutura: **05/11/2026 às 13:10:13 de Brasília**.

## Resumo executivo

A entrega evolui o Estúdio existente com storyboard, orçamento de referência, consentimento humano exclusivo de teste, pipeline por cenas com cache/reutilização, adaptadores HTTP exercitados por mocks e compositor FFmpeg capaz de produzir MP4s sintéticos locais de **15/30/45/60 segundos**.

**124 testes Python/API passaram**, além de build, Ruff, navegador desktop/mobile, integração com PostgreSQL/Redis/Celery reais do desenvolvimento e testes de migração/rollback. Um MP4 sintético de 15 s foi produzido pelo worker da fila isolada, com download autenticado; nenhuma API externa de geração foi usada.

A produção permanece **0.3.1 / 005_editorial**, com **oito serviços saudáveis**. Os **29 containers originais**, incluindo os demais projetos, mantiveram IDs, horários de início e estado de saúde. Qwen, Nginx e OpenJarvis preservaram seus processos. Nenhuma porta pública, DNS ou Nginx foi modificada. Serviços e monitor temporários desta fase foram encerrados, mantendo volumes, imagens, dados e evidências.

**Custo real de APIs audiovisuais: US$ 0,00. Inferências Qwen nesta fase: zero. Publicações: zero.** O uso da EC2/disco existente não foi convertido em custo monetário.

## Classificação das entregas

| Estado | O que inclui |
|---|---|
| **Implementado e testado** | Storyboard, contratos 15/30/45/60 s, editor/painéis, consentimento de teste, idempotência, cache por cena, cancelamento/recuperação, ledger mensal simulado, registro de mídia gerenciada, compositor local, prévia autenticada, observabilidade e migração isolada |
| **Implementado e testado somente com mocks** | Codecs HTTP OpenAI imagem/voz, Runway image-to-video/poll/cancel e ElevenLabs voz com timestamps; timeout, erros, backoff e circuit breaker |
| **Executado com arquivos locais** | Padrões geométricos próprios, vídeo testsrc2, eSpeak PT-BR, trilha/sinais sintéticos e MP4s H.264/AAC; nenhuma notícia real gerada |
| **APIs reais não testadas** | Geração externa, autenticação de contas, ingestão dos resultados externos, faturamento, qualidade/naturalidade e latência dos provedores |
| **Pendente / fora da execução autorizada** | Implantação, transporte real de provedores, piloto pago, inferência Qwen, revisão de licenças reais e publicação |
| **Avaliados, não implementados** | Luma Agents e Kling direto; contratos/preços/acesso precisam de validação adicional |

Esta conclusão é de preparação técnica no escopo autorizado, não homologação de geração profissional com IA externa.

## Auditoria e reutilização

Código e produção 0.3.1 foram inspecionados. Foram reutilizados FastAPI/React, PostgreSQL/Redis/Celery, sessões/RBAC/origem, auditoria, radar/fontes/fingerprints, produções/roteiros/planos, templates, retenção e triagem jornalística, leases, cancelamento e orçamento simulado. Não foi criado segundo editor ou novo modelo.

Lacunas encontradas na 0.3.1: provedores externos eram descritores; composição nova era declarativa; faltavam storyboard/cotação por cena, consentimento específico de teste, cache persistente por cena, duração de 15 s e ledger mensal. A implementação acrescenta essas capacidades mantendo os endpoints e fluxos anteriores.

Desenvolvimento em `/opt/slax-social/private/development/phase32/workspace`, projeto Docker **slax-social-dev32**, rede interna sem portas publicadas, banco `slax_development`, Redis e worker próprios. A imagem de ferramentas reutiliza a anterior e acrescenta FFmpeg/eSpeak somente no ambiente de testes. Não foram instalados pacotes no host, SDKs novos de provedores ou dependências npm adicionais.

Antes do trabalho foram confirmados os backups e a restauração da implantação anterior, e preservada uma cópia do código 0.3.1 em `private/development/phase32/source-031-before.tar.gz`. Não foi necessário restaurar ou escrever dados de produção nesta fase. O backup anterior não é apresentado como um backup novo da produção atual; o plano de implantação exige um backup fresco antes de qualquer troca futura.

## Funcionalidades

- Storyboard ordenado com narração, prompt, fonte, provedor, duração, estimativa e hash da cotação.
- Perfis econômico/híbrido/premium preservados como configurações/cenários; escolha de mídia/provedor por cena é explícita. Não foi homologada uma política automática que garanta melhor qualidade por perfil.
- Custos desconhecidos ficam como não estimados; clipes Runway usam referência e arredondamento por cena. Cotação visual não é apresentada como total com voz/impostos incluídos.
- Consentimento de administrador vinculado ao plano, cotação e modo de teste; não aprova vídeo, libera dinheiro ou publica.
- Execução por cena, cache persistente e recuperação de checkpoint. Alterar uma cena reaproveita as demais; compor novamente o MP4 final pode ser tecnicamente necessário.
- Composição local com imagem/vídeo, movimento, cortes/fades curtos, narração, legendas/destaques, identidade de teste, tom de fundo e sinais nas mudanças de cena.
- Registro gerenciado com ID, hash, formato e atestação de direitos; sem aceitar caminho/URL arbitrário como arquivo pronto para renderização.
- Editor existente com ajustes de duração, ordem, narração, descrição visual, texto de legenda, voz, velocidade, trilha, sinais e provedor. Storyboard textual não é confundido com imagem já gerada.
- Painel de provedores distingue mock, documentação, disponibilidade de conta não verificada e opção retirada. Observabilidade mostra fila, estados, tempo/tamanho, cache e custos fictícios/zero real.

## APIs e banco

Prefixo autenticado `/api/audiovisual`:

| Método e caminho novo | Função |
|---|---|
| `GET /generation/providers` | Catálogo e estado real de implementação/verificação |
| `GET /plans/{id}/storyboard` | Storyboard e cotação com hash |
| `POST /plans/{id}/generation-consent` | Consentimento humano exclusivo de teste, administrador |
| `POST /plans/{id}/generation` | Enfileirar mock ou fixture local autorizada, com idempotência |
| `GET /runs/{id}/preview` | MP4 sintético autenticado, disponível somente em ambiente de teste |

APIs de planos/edição/regeneração/cancelamento anteriores foram reutilizadas; capabilities e observabilidade foram ampliadas. O motor legado mantém seus formatos anteriores; 15 s foi acrescentado ao planejamento/pipeline 3.2.

Migração **006_generation**, somente no banco isolado:

- `av_simulation_budget_months`: reserva/consumo mensal fictício.
- `av_generation_consents`: parecer/autorização do teste e hash correspondente.
- `av_scene_artifacts`: cache imutável por cena e parâmetros.
- Coluna nullable `month` em `av_simulation_reservations`, preservando registros 005.

Nenhuma migração 006 em produção e nenhum dado real removido. Downgrade destrutivo permanece bloqueado.

## Controles financeiros e de segurança

Orçamento pago padrão **zero**. O caminho de rede dos codecs aceita apenas MockTransport nesta release; variável de ambiente, seleção de provedor ou consentimento de teste não habilitam chamadas reais. Não há carregamento de chaves reais nem publicação.

Reservas fictícias por vídeo/dia/mês são transacionais; reconciliação/liberação é idempotente. No PostgreSQL, oito concorrentes com reserva 30 e limite mensal 100 produziram três aceitos, 90 reservados e 30 reconciliados fictícios. Os limites do processo isolado foram ajustados para essa prova sem autorizar gasto real.

POST com timeout é tratado como submissão incerta, sem retry automático capaz de duplicar uma cobrança. GET tem backoff limitado. Respostas inválidas são saneadas e circuit breaker limita insistência. O fluxo de cobrança/reconciliação real de provedores continua pendente de ativação/implementação controlada; a prova com mocks não o homologa.

O MP4 local exige ambiente `test` e flag explícita; em produção continua bloqueado mesmo com a flag ligada. Subprocessos usam argumentos fixos, sem shell, sem download de URLs e com protocolos/formatos/tempo/tamanho limitados. O cancelamento sinaliza somente o processo filho próprio. Direitos de mídia não são aprovados por envio de metadados no formulário.

## Testes e resultados

Detalhes e evidências: [RELATORIO_TESTES_FASE3_2.md](RELATORIO_TESTES_FASE3_2.md) e [EVIDENCIAS_FASE3_2.json](EVIDENCIAS_FASE3_2.json).

- **124 testes** passaram em 24,67 s; build em 5,98 s; navegador em 30,3 s no total.
- MP4s locais passaram na decodificação e checagem de H.264/AAC, 1080×1920, duração e limites das legendas.
- Os perfis locais masculino/feminino foram exercitados. O primeiro clipe da amostra teve movimento confirmado por frames com hashes distintos.
- A troca de uma cena reutilizou dois dos três clipes. A interrupção após checkpoint reaproveitou a cena concluída na próxima execução.
- Worker Celery real do desenvolvimento produziu MP4 de 15,016 s em aproximadamente 13,1 s. Range autenticado HTTP 206; anônimo 401; repetição idempotente reutilizou o job.
- Migrações PostgreSQL e SQLite preservaram fixtures, com Alembic sem diferenças.
- Nenhum conteúdo real recebeu aprovação. A revisão positiva de teste é de fixture isolada, não decisão editorial em produção.

## Problemas e correções

| Achado | Tratamento |
|---|---|
| Fixture pytest importada foi removida como import não usado | Registro explícito da fixture, regressão refeita |
| Consumo mensal fictício da prova financeira bloqueou o teste de API com limite zero | Fixture isolada com limites simulados explícitos; linhas preservadas e rede paga bloqueada |
| Respostas HTTP malformadas podiam escapar com erro de parsing | Erro fixo saneado, teste com conteúdo sensível fictício |
| Sinal sonoro inicial era somente um placeholder | Implementados pulsos próprios de teste nas trocas; teste FFmpeg final refeito |
| Rollback literal da 0.3.1 rejeita planos 3.2 | Artefato mínimo 0.3.1 com contrato tipado compatível; 12/12 documentos lidos no ensaio |
| Documentação antiga ainda descrevia Sora | Catálogo marca indisponibilidade conforme retirada oficial, sem presumir API ativa |

Não houve falha ou troca de serviços em produção causada por esta fase.

## Recursos observados

974 amostras, cerca de 2 s entre amostras, em duas janelas com uma lacuna superior a 10 s. O intervalo entre primeira e última foi de 8796 s; **a coleta não foi contínua durante todo esse intervalo**. Picos são amostrados, sem garantia de máximos instantâneos.

| Medida | Observação |
|---|---|
| CPU conjunta máxima isolada | 104.12% — 100% equivale a um núcleo lógico |
| RAM conjunta máxima isolada | 1042.0 MiB |
| Ferramentas: memória máxima | 1000.5 MiB |
| Worker: memória máxima | 129.1 MiB |
| RAM disponível mínima do host | 9788.1 MiB |
| Load de 1 minuto máximo do host | 3.18 |
| Disco livre inicial / mínimo observado | 134,37 GiB / 133.53 GiB |

Limites: ferramentas 1 CPU/1.536 MiB, worker 1 CPU/1.024 MiB e concorrência 1, banco 0,25 CPU/256 MiB e Redis 0,15 CPU/96 MiB. Build e suites foram sequenciais. Pequena ultrapassagem de 100% em amostra decorre das janelas de quota/amostragem. A diferença de disco inclui imagem de testes, dependências, caches e MP4s; não é faturamento de API. Não se mediu latência funcional de todos os outros sistemas, mas seus processos/containers/health status foram preservados.

## Arquivos

Classificação comparada ao manifesto da implantação 0.3.1; o repositório local não possuía commits anteriores, portanto não se usa um `git diff` vazio como evidência de ausência de alterações.

**Criados (14 arquivos de código/teste/infra):**

- `backend/Dockerfile.dev32`
- `backend/Dockerfile.rollback32`
- `backend/app/audiovisual/adapters.py`
- `backend/app/audiovisual/compositor.py`
- `backend/app/audiovisual/generation.py`
- `backend/app/audiovisual/storyboard.py`
- `backend/migrations/versions/006_generation_generation.py`
- `backend/tests/test_generation32.py`
- `deploy/phase32-dev.compose.yaml`
- `frontend/src/GenerationPanel.tsx`
- `scripts/monitor-phase32.py`
- `scripts/verify-phase32-media.py`
- `scripts/verify-phase32-pg.py`
- `scripts/verify-phase32-rollback.py`

**Modificados (16 arquivos de código/configuração/teste):**

- `backend/app/audiovisual/budget.py`
- `backend/app/audiovisual/contracts.py`
- `backend/app/audiovisual/models.py`
- `backend/app/audiovisual/retention.py`
- `backend/app/audiovisual/router.py`
- `backend/app/audiovisual/tasks.py`
- `backend/app/config.py`
- `backend/app/main.py`
- `backend/app/worker.py`
- `frontend/package-lock.json`
- `frontend/package.json`
- `frontend/src/SceneWorkshop.tsx`
- `frontend/src/styles.css`
- `frontend/tests/editorial.spec.ts`
- `scripts/verify-db.py`
- `scripts/verify-phase31-migration.py`

Também criados os sete documentos desta entrega e o manifesto de fontes; README, relatório geral e roadmap atualizados. Capturas, amostra e logs ficam nos artefatos de teste. Produção não recebeu esses arquivos; a documentação está no workspace local e na cópia isolada da EC2.

## Limitações e pendências

1. Adaptadores externos foram exercitados apenas com mocks; qualidade, estabilidade, autenticação, créditos, licenças e faturamento reais não estão homologados.
2. Transporte real, carregamento protegido de chaves, ingestão de arquivos externos e journal de submissão/cobrança real precisam de etapa autorizada; não basta colocar uma chave em `.env`.
3. Busca automática em bancos de mídia não foi integrada. Arquivos previamente licenciados podem ser preparados no registro gerenciado, mas os testes usaram somente padrões próprios.
4. Legendas locais usam estimativa por duração de fala, não alinhamento forçado. Não houve homologação subjetiva de naturalidade/voz/mixagem ou vídeo profissional com notícia real.
5. Dissolvência sobreposta não está implementada; o compositor usa cortes e fades curtos. O storyboard antes da geração é textual, não uma coleção de imagens já geradas.
6. Luma/Kling direto ficam avaliados, sem adaptadores entregues; OpenAI vídeo foi marcado indisponível. Não há contratação automática.
7. A quota local de teste é 512 MiB; múltiplas reexecuções retidas podem atingi-la e interromper novos renders. Artefatos/volumes não foram removidos.
8. Rollback exige o contrato compatível para ler planos novos; a imagem 0.3.1 original sozinha não é fallback suficiente após novas gravações.
9. Revisão humana do vídeo real das fases anteriores continua pendente. Esta entrega não aprova nem publica esse conteúdo.

## Implantação, rollback e próximos passos

Aguardar aprovação explícita conforme o pedido do usuário. [Plano de implantação](PLANO_IMPLANTACAO_FASE3_2.md) e [rollback compatível](PLANO_ROLLBACK_FASE3_2.md) apresentam o escopo, backups frescos, migração, troca somente dos componentes Social e validação posterior.

A próxima validação real recomendada é um piloto pequeno com mídia licenciada, provedor/conta/preço confirmados, teto financeiro explícito e revisão humana. A [matriz de provedores](MATRIZ_PROVEDORES_FASE3_2.md) distingue preços documentados e não verificados. Nenhuma etapa futura foi iniciada automaticamente.

## Como revisar a entrega

1. Ler a arquitetura, matriz e relatório de testes abaixo. Os novos controles ainda não aparecem no domínio público.
2. Rever a [amostra sintética de 15 s](../private/phase32-examples/social-slax-synthetic-15s.mp4) na pasta privada de exemplos da entrega; ela demonstra o compositor, não qualidade jornalística final.
3. No ambiente isolado, o fluxo de navegador validou storyboard → consentimento de teste → simulação → histórico/observabilidade. Os serviços isolados foram parados ao encerrar e podem ser retomados de forma controlada para nova revisão.
4. Decidir separadamente sobre implantação da preparação e sobre eventual piloto real com IA/orçamento. O padrão permanece zero.

## Entregáveis

- [Arquitetura audiovisual](ARQUITETURA_AUDIOVISUAL_FASE3_2.md)
- [Matriz de provedores e preços](MATRIZ_PROVEDORES_FASE3_2.md)
- [Relatório de testes](RELATORIO_TESTES_FASE3_2.md)
- [Plano de implantação](PLANO_IMPLANTACAO_FASE3_2.md)
- [Plano de rollback](PLANO_ROLLBACK_FASE3_2.md)
- [Evidências estruturadas](EVIDENCIAS_FASE3_2.json)
- [Manifesto de fontes](MANIFESTO_CODIGO_FASE3_2.json)
