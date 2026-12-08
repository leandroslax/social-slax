# Social SLAX — relatório da Fase 3.1

Atualizado em **05/11/2026**, fuso America/Sao_Paulo. Execução iniciada em 04/11/2026.

**Situação: preparação estrutural concluída e testada no workspace local. Não implantada na EC2. Fase 3.2 não iniciada.**

Esta entrega prepara módulos, contratos, persistência, interface e simulações. Não produz um novo vídeo profissional nem conecta provedores externos. Nenhum vídeo real foi gerado nesta etapa, nenhuma credencial existente foi alterada, nenhum crédito de API do Social foi consumido e nada foi publicado. A aplicação implantada permanece na release 0.3.0/schema 003; a nova migração 004 foi testada apenas em banco descartável.

## 1. Diagnóstico da Fase 3

A base existente é FastAPI/Pydantic/SQLAlchemy, React/TypeScript/Vite, PostgreSQL, Redis/Celery, Alembic, Qwen local por ponte Unix e FFmpeg/eSpeak em worker próprio. O radar coleta RSS e oferece evidências e aprovação humana. O histórico de produção usa roteiros e arquivos imutáveis.

O visual estático era consequência direta de `studio/render.py`: o FFmpeg recebe um fundo de cor uniforme e desenha caixas, título, fonte, marca e trechos de legenda. Não recebe fotografias, clipes, cenas narrativas, enquadramentos ou uma linha do tempo visual. Há fades, mas não seleção de tomadas, movimento de câmera ou montagem de mídia. Esse caminho foi escolhido na Fase 3 para baixo consumo e gráficos próprios, sem licenciamento externo.

A voz eSpeak foi esticada para a duração e sincronizada por trechos; isso atende requisitos técnicos de arquivo, mas não garante naturalidade. O roteiro era um bloco de narração com metadados, sem decomposição audiovisual. Não havia abstração de provedores para imagem/vídeo/voz nem pré-checagem de cobertura visual.

Portanto, a validação de MP4, resolução e autenticação da Fase 3 não equivale a aceite de qualidade profissional. O usuário considerou o resultado visual insuficiente e autorizou esta reestruturação. O exemplo anterior continua sem aprovação editorial real; seu histórico e arquivos não foram alterados.

## 2. Arquitetura implementada

```mermaid
flowchart TD
  A[Radar e evidências existentes] --> B[Seleção editorial diversificada]
  B --> C[Roteiro versionado existente]
  C --> D[Script Engine: planejamento]
  D --> E[Plano imutável de cenas]
  E --> F[Visual Engine: descritores simulados]
  E --> G[Voice Engine: voz e transcrição simuladas]
  F --> H[Video Engine: especificação de montagem]
  G --> H
  H --> I[Quality Control: pré-checagem]
  I --> J[Resultado de simulação e histórico]
  J --> K[Integração e mídia reais pendentes da Fase 3.2]
  K --> L[Revisão humana obrigatória]
  L --> M[Publicação bloqueada]
```

| Módulo | IMPLEMENTADO nesta etapa | Limite |
|---|---|---|
| News Intelligence | Reutiliza radar, evidências, fingerprint e estado de verificação | Não cria fatos nem consulta novas fontes durante a simulação |
| AI Script Engine | Contrato de roteiro reutilizado e planejamento determinístico de seis cenas, gancho inicial de até 3 s e encerramento | Geração jornalística nova por API é PLANEJADA; não houve inferência real |
| AI Visual Engine | Interface de pesquisa/imagem/vídeo, descritores por cena, procedência, licença, autorização e identificação sintética | Somente referências `mock://`; sem imagens ou clipes reais |
| AI Voice Engine | Interface intercambiável de voz/transcrição, seleção preparada de voz e velocidade no plano | Sem áudio novo, provedor ou sincronização real executada |
| Video Engine | Especificação declarativa para FFmpeg, 9:16/1080×1920, cortes, transições, movimentos, legendas, mixagem e marca | Execução desse novo compositor é PLANEJADA; não são filtros reais já renderizados |
| Quality Control | Regras de pré-checagem: fontes, referências, cobertura visual, direitos, densidade de fala e medições | Não analisa frames/áudio nem comprova pertinência sem revisão humana |

O renderizador anterior foi preservado. A nova especificação não é apresentada como um renderizador profissional concluído. A simulação passa estruturalmente enquanto a pré-checagem permanece **bloqueada**, pois mídia/licenças/medidas ainda são simuladas.

## 3. Ajuste solicitado durante a execução: top 1 e diversidade

Foi incorporada a orientação adicional do usuário:

1. Ordenar pelo ranking editorial existente.
2. Preservar o primeiro lugar, inclusive se o assunto for política.
3. Nas posições seguintes, escolher o melhor assunto de cada tema ainda não usado naquela rodada.
4. Repetir rodadas até incluir todas as notícias disponíveis. Nenhum assunto é ocultado ou recebe penalidade de pontuação.

Exemplo de teste: política com 99 pontos, política com 98, futebol com 96 e skate com 90 resulta em **política 99 → futebol 96 → skate 90 → política 98**. Os valores desse exemplo são fixtures, não notícias nem métricas reais de audiência.

Dashboard, radar e seleção do estúdio solicitam a mesma ordenação diversificada. O radar permite desativá-la e consultar a ordem original. As categorias passaram a distinguir Política, Futebol, Skate, Esportes e Ciência, além das anteriores. A classificação considera título e trechos disponíveis, sem listas de preferência por candidato ou partido.

**“Top” significa prioridade editorial calculada por região, atualidade e recorrência; não popularidade, tendência de rede ou potencial comprovado de viralização.** Categorias são heurísticas. Se faltarem temas diferentes nas fontes, o sistema reutiliza a ordem disponível; não inventa notícias de futebol/skate. O planejamento dos vídeos recebe essa mesma seleção, sem geração automática. A lista do estúdio exibe posição e categoria, e novas pautas usam a mesma classificação; pautas e rótulos históricos não são reescritos.

A classificação de apresentação é recalculada sem reescrever artigos ou apagar histórico. Filtro e ordenação atuam na janela de até 600 assuntos recentes por região, antes da paginação; o total não representa todo o arquivo histórico.

## 4. Componentes reutilizados

- Autenticação por sessão segura, RBAC, Origin/cabeçalho próprio e limites Redis.
- Produções e roteiros existentes, fontes RSS, fingerprint e verificação humana.
- PostgreSQL/SQLAlchemy/Alembic, auditoria e chaves de relacionamento.
- Celery/Redis e a fila `slax-social`, sem novo serviço, porta ou modelo.
- Estúdio React, navegação, edição, players, downloads e decisões anteriores.
- FFmpeg/eSpeak existentes como opções futuras; não executados pelo novo pipeline.
- Retenção anterior de temporários e armazenamento protegido, sem tocar artefatos aprovados.

A nova camada não modifica a aprovação do roteiro/vídeo anterior nem atribui aprovação a um planejamento. O novo plano é um registro independente e imutável.

## 5. Estrutura e arquivos

```text
backend/app/audiovisual/
  __init__.py
  contracts.py       contratos Pydantic, cenas, mídia, direitos e requisições
  providers.py       protocolos, descritores bloqueados, mocks, retries e fallback
  engines.py         News/Script/Visual/Voice/Video/Quality
  planning.py        linha do tempo e especificação declarativa de composição
  quality.py         pré-checagem que não aprova automaticamente
  costs.py           cálculo paramétrico dos três cenários
  models.py          três tabelas novas
  pipeline.py        orquestração somente simulada
  router.py          endpoints autenticados
  tasks.py           execução, auditoria e expiração de jobs órfãos
backend/migrations/versions/004_audiovisual_audiovisual_preparation.py
backend/tests/test_audiovisual.py
backend/tests/test_editorial_selection.py
frontend/src/SceneWorkshop.tsx
deploy/audiovisual.env.example
scripts/verify-phase31-migration.py
docs/RELATORIO_FASE3_1.md
docs/audiovisual-preparation-desktop.png
docs/audiovisual-preparation-mobile.png
```

Modificados: `backend/app/main.py`, `config.py`, `worker.py`, `migrations/env.py`; `intelligence/feeds.py`, `service.py`, `router.py`; `frontend/src/Studio.tsx`, `Radar.tsx`, `styles.css`, `frontend/tests/editorial.spec.ts`; `scripts/serve-test.py`, `scripts/verify-db.py`; README, roadmap, arquitetura, implantação e relatório do projeto.

**Dependências novas: nenhuma.** Não foi instalado SDK de API, modelo, banco, pacote de mídia ou serviço novo.

## 6. Banco e estados

Migração aditiva `004_audiovisual`, após `003_studio`:

- `av_scene_plans`: plano, revisão, versão anterior, produção/roteiro, autor, cenas e fingerprint.
- `av_simulation_runs`: idempotência, estado, tentativas, heartbeat, erros e saída simulada.
- `av_provider_usage`: descritores de consumo/eventos por execução, com cobrança real zero.

Revisões não sobrescrevem planos. Uma alteração de cena cria nova revisão ligada à anterior. Edição do roteiro ou mudança de evidências torna o planejamento antigo desatualizado e bloqueia nova simulação. Locks de produção e constraints preservam sequência/idempotência no desenho PostgreSQL.

Estados: `queued → running → simulated`, ou `failed`. `simulated` significa contrato exercitado, nunca vídeo aprovado. Nova execução exige chave de idempotência; repetir a mesma chave reutiliza o registro. Falha de fila é registrada sem alterar o estado da produção antiga.

Jobs interrompidos têm retries limitados. A manutenção marca execuções órfãs como falhas após 5 minutos em execução ou 15 na fila; não apaga planos, mídias ou histórico. A rotina está preparada para o Beat existente a cada 5 minutos; não foi ativada na EC2.

## 7. APIs preparadas

Todas usam autenticação existente. Leitores consultam; administradores e editores planejam e simulam.

| Método | Rota | Resultado |
|---|---|---|
| GET | `/api/audiovisual/capabilities` | Estado explícito de simulação, interfaces, vozes e cenários |
| GET | `/api/audiovisual/productions/{id}/plans` | Até 20 revisões com estado, pré-checagem e histórico de runs |
| POST | mesma rota | Preparar cenas a partir do roteiro atual |
| PUT | `/api/audiovisual/plans/{id}` | Nova revisão imutável |
| POST | `/api/audiovisual/plans/{id}/scenes/{scene_id}/regenerate` | Preparar ajuste de uma cena; sem geração de imagem/vídeo |
| POST | `/api/audiovisual/plans/{id}/simulate` | Enfileirar simulação idempotente |
| GET | `/api/radar/trends?diversify=true` | Ranking editorial com top 1 preservado e diversidade |

Não foram criados endpoints de chamada paga, download de mídia externa, aprovação automática ou publicação.

## 8. Provedores, segurança e configuração

Há protocolos para LLM, imagem, vídeo, voz, transcrição e pesquisa de mídia. `MockProvider` é executável; `PreparedProvider` é apenas descritor e recusa execução real. Configurar um nome externo não habilita API: o roteador registra o bloqueio e usa o mock permitido. Até dois attempts por provedor simulado e fallback foram testados.

Variáveis preparadas, com exemplo em `deploy/audiovisual.env.example`:

- `AV_LLM_PROVIDER`, `AV_VISUAL_PROVIDER`, `AV_VOICE_PROVIDER`.
- `AV_PER_VIDEO_BUDGET_MICRO_USD`, `AV_DAILY_BUDGET_MICRO_USD`.
- Tarifas manuais opcionais: `AV_SCRIPT_MICRO_USD`, `AV_IMAGE_MICRO_USD`, `AV_VIDEO_SECOND_MICRO_USD`, `AV_VOICE_MINUTE_MICRO_USD`.

Valores monetários são inteiros em milionésimos de dólar; negativos são recusados. Valores desconhecidos não viram preço zero. Nenhuma chave real é solicitada, lida ou gravada pelo novo motor. Os adapters de autenticação/SDK ficam para a Fase 3.2 e deverão reutilizar secrets protegidos no backend; o navegador não receberá credenciais.

A política recusa resultados com cobrança não nula, indicação de execução real ou modalidade inesperada. Exceções não expõem payload do provedor. Consumo registrado é **simulado**; unidades não são apresentadas como tokens reais de inferência. O guard de orçamento foi testado, mas a reserva financeira atômica diária entre chamadas pagas concorrentes continua PENDENTE antes de habilitar qualquer gasto real.

Referências de mídia aceitam identificadores gerenciados ou HTTPS sem credenciais; arquivos locais, IPs privados e referências de metadados EC2 são recusados. **Nenhuma referência é baixada nesta fase.** O resolver de mídia da próxima fase deverá reutilizar validação DNS/IP e proteção SSRF do coletor existente, além de validar conteúdo, tamanho e redirecionamentos.

Enviar JSON com uma pessoa atribuída como verificadora de direitos ou com pertinência visual “revisada” é recusado; a verificação de mídia exige fluxo específico futuro. Licença e origem são metadados declarados, não comprovação jurídica automática. Conteúdo sintético exige sinalização na especificação de composição.

## 9. Qualidade e interface

A pré-checagem sinaliza fontes não verificadas, evidências desconhecidas, falta de imagens/clipes, slides apenas textuais, licenças/autorizações pendentes, pertinência visual sem revisão, narração excessiva para o tempo e ausência de medições reais. A função também contém verificações de resolução, duração e áudio/legendas para quando receber medidas; não faz análise perceptual por conta própria.

O painel acrescenta preparação de cenas, modalidade, duração, seleção de voz, solicitação de ajustes, revisão de plano, preparação de regeneração de uma cena, simulação, histórico e cenários de custos. As simulações dizem explicitamente que não há vídeo novo nem consumo de APIs. Os players e decisões da Fase 3 continuam disponíveis para arquivos antigos.

Cortes, zoom, movimentos, legendas animadas, ducking e sinalização sintética estão representados no plano de montagem. **Sua renderização real e qualidade profissional ainda não foram testadas nem entregues.** O gancho usa o começo do roteiro existente; um gancho jornalístico reescrito por LLM e seu encerramento criativo serão avaliados depois, sem inventar fatos.

## 10. Testes e correções

| Validação | Resultado / ambiente |
|---|---|
| Suíte Python/API | **82 passaram**: 57 anteriores + 16 audiovisual + 9 seleção editorial |
| Contratos e timeline | 30/45/60 s; gancho e continuidade; voz inválida recusada |
| Mocks das seis modalidades | Passaram; zero cobrança e nenhum arquivo real |
| Falhas, retries, fallback e sanitização | Passaram |
| Ambiente tentando habilitar provedor externo | Chamada bloqueada e fallback mock comprovado |
| Orçamento | Limites e custo desconhecido exercitados; sem cobrança real |
| Autenticação/RBAC/CSRF | Passaram localmente |
| Versões, idempotência, tarefa interrompida e órfã | Passaram sem alterar produção anterior |
| Direitos e referências inválidas | Recusados nos testes |
| Diversidade | Top 1 preservado, política não ocultada, notas inalteradas, futebol/skate distintos e fallback sem inventar notícia |
| Navegador | Fluxo Fases 1/2/3/3.1 passou, desktop/móvel, incluindo ajustes e ordenação; 18,3 s no último run |
| TypeScript/Vite e Ruff | Passaram |
| Alembic 003 → 004 | SQLite descartável: usuário/pauta preservados, três tabelas aditivas e `alembic check` sem diferenças |
| PostgreSQL/Celery real da nova etapa | **Não executados**; ficam pendentes da implantação controlada |
| APIs externas e vídeo profissional | **Não executados por escopo** |

Correções encontradas durante a implementação:

- Colisão de chave React entre formulário antigo e painel novo podia duplicar o editor. Chave do painel passou a ter prefixo; teste exige um único formulário e captura avisos de chaves duplicadas.
- Retry de tarefa interrompida poderia deixar estado pendente; expiração e recuperação foram implementadas e testadas.
- Erro de fixture de RSS usava domínio diferente do feed e era corretamente rejeitado. A fixture foi corrigida, preservando a proteção do parser.
- Categorias antigas não distinguiam política/esportes e tratavam concerto da UFSC como educação; classificação temática foi ampliada, sem editar registros históricos.

Permanece aviso preexistente de depreciação Starlette/httpx. Uma tentativa de medição com `time -l` teve a parte de métricas do sistema recusada pelo sandbox do Mac; os testes passaram. Não se apresenta pico de RAM/CPU não medido como resultado.

## 11. Infraestrutura e desempenho

Não houve comando de implantação, migração ou reinício na EC2 nesta etapa. Nenhum serviço compartilhado foi alterado; nenhum novo modelo foi carregado. O inventário e os limites anteriores foram reutilizados como referência histórica, sem alegar nova medição de saúde em produção.

Simulações usam a fila existente e não precisam de GPU. Task preparada com timeout soft de 20 s/hard de 30 s, concorrência do worker existente, polling de 3 s somente enquanto há run pendente e limites de pedidos. Não criam intermediários reais; a limpeza de mídia anterior permanece intacta. O custo de persistência é crescimento de planos, eventos e auditoria; não há remoção automática desses dados.

A última suíte local levou cerca de 6,7 s. O bundle JavaScript passou de aproximadamente 267,5 kB para 274,88 kB (gzip 82,65 kB), medição de build local; não é medição de RAM ou latência da EC2. Carga máxima com APIs e render profissional não foi testada. A futura composição deverá conservar worker isolado, limites e controle de concorrência antes de habilitar arquivos reais.

## 12. Estimativas de custo por vídeo

**Custo real de APIs desta etapa: US$ 0,00.** Não inclui assinatura do ambiente de desenvolvimento nem custo já existente de EC2/EBS. “Local” não significa que a infraestrutura não tenha custo.

Os três modos estão preparados no cálculo; tarifas não configuradas aparecem como **não estimadas**, não como gratuitas. Para um vídeo de 45 s:

| Modo | Hipótese | Fórmula de API |
|---|---|---|
| Econômico | Qwen/TTS local e mídia própria/licenciada gratuita; montagem local | US$ 0 marginal de API; infraestrutura/licenças fora do cálculo |
| Híbrido | Um roteiro, seis imagens e 0,75 min de locução | `R + 6 × I + 0,75 × V` |
| Premium | Um roteiro, 45 s de clipes e 0,75 min de locução | `R + 45 × C + 0,75 × V` |

`R` = preço de um roteiro; `I` = preço de uma imagem; `V` = preço por minuto de voz; `C` = preço por segundo de vídeo.

**Exemplo puramente aritmético, sem cotação de fornecedor:** supondo `R=US$ 0,02`, `I=US$ 0,04`, `V=US$ 0,10/min` e `C=US$ 0,10/s`, o híbrido seria **US$ 0,335 (~US$ 0,34)** e o premium **US$ 4,595 (~US$ 4,60)** por 45 s. Esses números são hipóteses não verificadas, não preços de OpenAI ou outro provedor. Não incluem tentativas extras, pesquisa, transcrição, armazenamento, tráfego, impostos, câmbio ou mídia paga.

Antes da Fase 3.2, definir modelos, resolução, qualidade, quantidade/duração dos clipes e limite de regenerações, consultar a [tabela oficial de preços](https://developers.openai.com/api/docs/pricing) e aprovar orçamento. A documentação consultada não foi usada como garantia de preço final ou acesso da conta.

## 13. APIs recomendadas para avaliação posterior

Conforme orientação do usuário, a decisão do provedor ficou para depois. Nenhum adapter específico está integrado. A documentação oficial da OpenAI foi consultada apenas para recomendações:

- **Roteiro:** avaliar respostas estruturadas que respeitem o contrato e as evidências; [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs). Ainda é necessário conferir fatos e tempo verbal.
- **Imagem:** avaliar geração/edição apenas como ilustração identificada, com [Image generation](https://developers.openai.com/api/docs/guides/image-generation). Dar preferência a mídia real licenciada quando houver risco de representar um fato inexistente.
- **Voz:** avaliar [Text to speech](https://developers.openai.com/api/docs/guides/text-to-speech). Português é suportado, mas a documentação informa otimização das vozes para inglês; qualidade jornalística em PT-BR precisa de audição comparativa e autorização de uso.
- **Vídeo:** avaliar geração de clipes e montagem local, conforme [Video generation](https://developers.openai.com/api/docs/guides/video-generation). O guia descreve trabalho assíncrono e limitações, inclusive sobre pessoas reais; não presumir adequação a qualquer notícia, elegibilidade da conta ou duração final em uma única chamada.
- **Pesquisa/licenciamento:** escolher bancos ou acervos com termos e autorização verificáveis; busca de imagens por si só não comprova direito de uso. Nenhum serviço foi cadastrado ou contratado.

A mesma camada pode receber outro fornecedor ou modelo local sem trocar a estrutura editorial. Modelos, SDK, autenticação real, custos e políticas deverão ser definidos na próxima fase; não são integrações concluídas nesta entrega.

## 14. Status por critério e pendências

| Critério da Fase 3.1 | Situação |
|---|---|
| Arquitetura modular preparada | IMPLEMENTADO |
| Seis módulos estruturais | IMPLEMENTADO |
| Interfaces independentes de APIs | IMPLEMENTADO |
| Pipeline testado com mocks | TESTADO |
| Compatibilidade anterior | TESTADA localmente; produção não modificada |
| Relatório técnico | CONCLUÍDO |

**Conclusão: a Fase 3.1 está concluída no escopo de preparação local e simulação. Não está implantada nem constitui entrega de vídeo profissional.**

PLANEJADO/PENDENTE para a Fase 3.2, somente após autorização:

1. Escolher fornecedores, modelos, vozes, orçamento e forma protegida de credenciais.
2. Implementar autenticação/SDK, timeouts por chamada, idempotência do fornecedor, reserva financeira diária atômica e reconciliação de consumo real.
3. Validar disponibilidade/termos, licenciamento e fluxo humano de direitos/pertinência.
4. Implementar aquisição segura de mídia, compositor executável, efeitos e alinhamento real de legendas.
5. Aplicar a migração com backup e testar PostgreSQL/Celery na implantação controlada.
6. Medir recursos e qualidade audiovisual com APIs reais autorizadas, sem publicação.
7. Produzir o primeiro vídeo profissional e submetê-lo à revisão humana. Não prometer viralização a partir do ranking editorial.

O aceite do exemplo antigo da Fase 3 permanece separado; não é exigido novo aceite para declarar a preparação estrutural concluída. Nenhuma decisão de aprovação foi criada no banco de produção.

## 15. Como validar e onde visualizar

As capturas `audiovisual-preparation-desktop.png` e `audiovisual-preparation-mobile.png` mostram fixtures claramente sintéticas; não são notícias ou vídeos prontos. A interface nova está no workspace, **não no domínio público ainda**.

Com as dependências de desenvolvimento existentes:

```sh
cd backend
../.venv/bin/python -m pytest -q
cd ../frontend
npm run build
npx playwright test
cd ..
.venv/bin/python scripts/verify-phase31-migration.py
```

Playwright inicia backend/frontend locais descartáveis e encerra ao terminar. `scripts/serve-test.py` é exclusivamente para simulação local; nunca executá-lo na EC2. Migração de produção e novas chamadas reais exigem o procedimento controlado da próxima etapa. README, arquitetura, implantação e relatório geral foram atualizados para distinguir workspace e EC2.
