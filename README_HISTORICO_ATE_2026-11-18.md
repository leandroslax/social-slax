# Social SLAX

## Atualização — contas privadas e equipes (18/11/2026)

**Login atual do Raphael: `raphasou.vieira@gmail.com`**. E-mail alterado a pedido em 18/11/2026, mantendo senha, identidade, ambiente e permissões. Novo login validado por HTTPS; e-mail antigo recusado.

Produção em **0.4.4-rc1 / schema 018_accounts_workspaces**. Conta Raphael Vieira criada com login por e-mail; ambientes privados separados por banco, Redis, arquivos e chaves. O espaço **Redes compartilhadas** permite convites, aceite, perfis e revogação, preservando os ambientes privados. Compartilhamento de uma conexão sintética validado com três pessoas; integrações reais e publicações não foram ativadas.

Validação: backend completo **428 aprovados / 2 skips**, suite final de isolamento **7 aprovados**, Playwright **11 aprovados**, **35 verificações isoladas na EC2**, **12 verificações HTTPS** e navegador real desktop/mobile. API e web foram atualizados; os outros **72 containers originais**, Nginx e unidades systemd foram preservados. Qwen já apresentava falha no health check e não foi reiniciado. Backup restaurado em ambiente isolado e rollback exercitado.

[Relatório da entrega](RELATORIO_CONTAS_COMPARTILHAMENTO_2026-11-18.md) · [Evidências e hashes](docs/accounts18/INTEGRITY.json). A configuração Compose operacional está na EC2; não aplicar o template local histórico sobre a produção.

## Atualização — Fase 4.7 (08/11/2026)

Radar de Virais entregue em modo **MOCK/manual**: cadastro de Reels, dataset de demonstração, **Viral Score 0–100** com sete componentes, confiança e “Dados insuficientes”, ranking de áudios/temas **da amostra**, recomendações para Instagram/TikTok/YouTube/Facebook/X e **registro de direitos** com validade/plataformas. Aprovação humana é obrigatória e bloqueada sem autorização; fila de republicação é simulada. **12 testes novos; 410 aprovados / 2 skips / 0 falhas; Playwright 9/9**; migration **016_viral47** (60 tabelas). Nenhuma varredura ao vivo do Instagram, publicação ou custo.

Deploy autorizado em 08/11/2026: produção em **0.4.3-rc2/schema 017**, com backup, validação isolada e rollback documentado ([evidências](docs/deploy/2026-11-08_FASE4_7.md)). Integração oficial Meta, calibração de pesos, risco de desinformação e aprendizado contínuo seguem pendentes.

[Relatório 4.7](RELATORIO_FASE4_7_SOCIAL_SLAX_R4DAR.md) · [Arquitetura](docs/phase47/ARCHITECTURE.md) · [Painel desktop](docs/phase47/viral-desktop.png) · [mobile](docs/phase47/viral-mobile.png).

## Atualização — Fase 4.6 (07/11/2026)

**Três vídeos MP4 reais** renderizados na imagem Studio isolada (sem rede): 15/20/30 s, 1080×1920, H.264/AAC, decode integral e **0 telas pretas**. Módulo **YouTube** simulado (OAuth mock, cofre, quota 10.000/1.600, upload privado mock e auditoria) + painel “R4DAR / YouTube” com conexão, preparo e envio simulados. Guia Google Cloud/OAuth documentado. Bug real corrigido: selects usavam `onChange` e o evento era perdido sob automação; migrados para `onInput`. **398 testes aprovados (2 skips), Playwright 8/8**, custo **US$ 0**.

Produção intacta em0.3.1/schema005. Upload real, conexão real e deploy seguem pendentes de credenciais/autorização.

[Relatório 4.6](RELATORIO_FASE4_6_SOCIAL_SLAX_R4DAR.md) · [Render/QC](docs/phase46/RENDER_AND_QC.md) · [YouTube OAuth](docs/phase46/YOUTUBE_OAUTH.md) · [Painel](docs/phase46/youtube-desktop.png).

## Atualização — Fase 4.5 (07/11/2026)

Operação sem APIs externas validada: **backup atual da produção** (schema 005, 152.289 bytes, sha256 `49a8fe93…`) restaurado em PostgreSQL 17 isolado com **ownership preservada**, migrado até **014** (22→53 tabelas, contagens idênticas, `alembic check` limpo); auditoria de segurança somente leitura; **3 modelos locais de vídeo** (notícia rápida, curiosidade, resumo de tendência) e **simulador de provedores** com progresso/falha/timeout/retry. Bug real corrigido: o planejamento enviava estado React defasado (6 em vez de 8 cenas). **389 testes aprovados (2 skips), Playwright 7/7**, custo **US$ 0**.

Produção intacta em0.3.1/schema005. Render MP4 dos 3 modelos novos, Instagram real e deploy seguem pendentes.

[Relatório 4.5](RELATORIO_FASE4_5_SOCIAL_SLAX_R4DAR.md) · [Backup/restore](docs/phase45/BACKUP_RESTORE.md) · [Segurança](docs/phase45/SECURITY_AUDIT.md) · [Vídeo local](docs/phase45/LOCAL_VIDEO.md).

## Atualização — Fase 4.4 (07/11/2026)

Piloto real controlado preparado: **imagens 0.4.1-rc1 construídas na EC2** (API 322 MB, Studio 990 MB, Web 82 MB) em diretório isolado, e **restore do dump real (schema 003) em PostgreSQL 17 isolado migrado até 014** — 53 tabelas, contagens idênticas, `alembic check` limpo. No código: teto de **US$ 5 por geração**, registro de custo efetivo, aprovação humana, armazenamento de metadados e correção dos cartões que cortavam frases. **374 testes aprovados (2 skips), Playwright 7/7**, custo **US$ 0**.

Produção intacta em0.3.1/schema005. Deploy continua não autorizado; faltam backup atual (005), credenciais e aceite humano.

[Relatório 4.4](RELATORIO_FASE4_4_SOCIAL_SLAX_R4DAR.md) · [Imagens](docs/phase44/RELEASE_IMAGES.json) · [Restore isolado](docs/phase44/ISOLATED_RESTORE.json) · [Build](docs/phase44/BUILD_AND_IMAGES.md).

## Atualização — Fase 4.3 (07/11/2026)

Preparação para produção e piloto real, sem executar nada em produção: nova auditoria EC2 somente leitura, proposta de correções (SG 10051, IAM root, swap, backups, snapshot, prune), comparação de custos de provedores de vídeo com fonte oficial (US$ 0,75–24 por vídeo conforme modelo/duração), checklist do Instagram real e **teste ponta a ponta** do fluxo editorial em modo simulado. **364 testes aprovados (2 skips), Playwright 7/7**.

**Imagens `0.4.0-rc1` não foram construídas** (exigem autorização para build na EC2) e o restore PostgreSQL representativo segue pendente. Parecer: pronto para **piloto controlado**, não para deploy.

[Relatório 4.3](RELATORIO_FASE4_3_SOCIAL_SLAX_R4DAR.md) · [Auditoria](docs/phase43/INFRA_SECURITY_AUDIT.md) · [Custos](docs/phase43/PROVIDER_COMPARISON.md) · [Instagram](docs/phase43/INSTAGRAM_REAL_READINESS.md).

## Atualização — Fase 4.2 e release candidate (07/11/2026)

Homologação final do candidato **0.4.0-rc1 / schema 013**: **362 testes aprovados (2 skips), Playwright 7/7**, migração 005→013 sem perda de dados, backup/restore sintético de 53 tabelas com hash idêntico, 16 checks de release, 7 testes de segurança e inventário de 187 arquivos. **Nenhuma imagem Docker construída** (daemon indisponível) e nenhum deploy.

Parecer: **GO CONDICIONAL para homologação; NO-GO para lançamento público** até credenciais oficiais, imagens, restore representativo e aceite humano.

[Relatório 4.2](RELATORIO_FASE4_2_SOCIAL_SLAX.md) · [Relatório final R4DAR](RELATORIO_FINAL_SOCIAL_SLAX_R4DAR.md) · [Release candidate](docs/phase42/RELEASE_CANDIDATE.md) · [Gates](docs/phase42/ACCEPTANCE_MATRIX.json).

## Atualização — Fase 4.1 (07/11/2026)

Fluxo editorial integrado em leitura: pipeline de **17 passos** com estado, bloqueios e aprovações lidos de Run37/roteiro/render/decisões/publicação; radar nacional com filtros de estado/cidade/fonte/período/relevância; métricas apenas quando existem (registro manual), com `available: false` explícito. **8 testes novos; 355 aprovados / 2 skips / 0 falhas; Playwright 7/7**. Nenhuma migration nesta fase.

Produção preservada0.3.1/schema005; candidato **0.4.0-dev/schema013**.

[Relatório da Fase4.1](RELATORIO_FASE4_1_SOCIAL_SLAX.md) · [Arquitetura](docs/phase41/ARCHITECTURE.md).

## Atualização — Fase 4.0 (07/11/2026)

Integração social em modo simulado: painel de conexões para Instagram, Facebook, TikTok, YouTube Shorts e X, OAuth mock com `state` de uso único, token mock selado no cofre, status/expiração, publicação com validação de formato/permissão/direitos, agendamento, recibo `mock` e reconciliação sem reenvio. **15 testes novos; 347 aprovados / 2 skips / 0 falhas; Playwright 7/7**; migration **013_social40** aditiva. Nenhuma credencial real, chamada oficial ou publicação externa.

Produção preservada0.3.1/schema005; candidato **0.4.0-dev/schema013**. Integração real segue bloqueada por apps, credenciais e documentação oficial.

[Relatório da Fase4.0](RELATORIO_FASE4_0_SOCIAL_SLAX.md) · [Arquitetura](docs/phase40/ARCHITECTURE.md) · [Painel desktop](docs/phase40/social-desktop.png) · [mobile](docs/phase40/social-mobile.png).

## Atualização — Fase 3.9 (07/11/2026)

Camada abstrata de geração de vídeos por API, independente de provedor: contratos, registro, adaptadores simulados, ciclo assíncrono, cancelamento, retentativa, cotas, orçamento estimado e histórico auditado. **15 testes novos; 332 aprovados / 2 skips / 0 falhas**; migration **012_videoapi39** aditiva e sem drift. Nenhum provedor real, credencial, chamada paga ou publicação.

**Integração real bloqueada** por documentação oficial, credenciais, orçamento e homologação. Produção preservada em 0.3.1/schema005; candidato **0.4.0-dev/schema012**.

[Relatório da Fase3.9](RELATORIO_FASE3_9_SOCIAL_SLAX.md) · [Arquitetura](docs/phase39/ARCHITECTURE.md).

## Atualização — Fase 3.8 (07/11/2026)

Contrato editorial endurecido: o prazo das 07:00 **não publica mais por silêncio**, aprovação e negativa usam vínculos distintos, e o coordenador ganhou lease/fencing com recuperação de coleta limitada por tentativas. Novo layout audiovisual `news38-v1`. **317 pytest aprovados (2 skips por `ffmpeg` ausente), 0 falhas; 6 Playwright; TypeScript/Vite**. Ensaio isolado de 06/11:50 checks, backup/restore de49 tabelas,131 mídias e4 amostras15/30/45/60s.

**GO CONDICIONAL para homologação isolada; NO-GO para implantação integral.** Produção preservada0.3.1/schema005; candidato **0.3.8-rc1/schema011**. Nenhum deploy, migration produtiva, publicação externa ou inferência Qwen; provedores pagos desabilitados.

[Relatório da Fase3.8](RELATORIO_FASE3_8_SOCIAL_SLAX.md) · [Evidências](docs/phase38/README.md) · [Operação e rollback](docs/phase38/OPERATION_AND_ROLLBACK.md).

## Atualização — Fase 3.7 (06/11/2026)

Automação editorial desenvolvida e testada em ambiente isolado: agendamento America/Sao_Paulo, Criar agora, aprovação versionada de roteiro, regeneração, pausa e política **simulada** das07:00. **300pytest e6Playwright aprovados**, TypeScript/Vite, PostgreSQL010/Redis/Celery sintéticos, backup/restore e amostras15/30/45/60s validados tecnicamente. Qualidade humana, Meta/Qwen reais, release/rollback representativos e recuperação prolongada continuam pendentes.

**GO CONDICIONAL para homologação isolada; NO-GO para implantação integral.** Produção preservada0.3.1/schema005; candidato nominal0.3.5-dev/schema010. Nenhum deploy, migration produtiva, publicação externa ou inferência Qwen; providers pagos desabilitados.

[Relatório atual](RELATORIO_FASE3_7_SOCIAL_SLAX.md) · [Operação e rollback](docs/phase37/OPERATION_AND_ROLLBACK.md). A Fase3.7 não está integralmente homologada; nenhuma próxima fase inicia automaticamente. Registros abaixo são históricos.


## Fase3.6 — etapa4: parecer consolidado, 06/11/2026

**NO-GO para implantação/ativação integral do candidato0.3.5-dev/schema009.** Rodada atual:272pytest e5Playwright aprovados, sem falhas/skips; TypeScript/Vite aprovados; sete MP4s sintéticos existentes conferidos por hash/decode. Produção segue **0.3.1/005_editorial**, oito serviços saudáveis e54 containers cadastrados preservados (29ativos).

Bloqueios: aprovação independente de roteiro/gate editorial, ritmo/aceite humano, Meta real/reconciliação, autorização/homologação Qwen, imagens finais e backup/restauração/rollback representativos. Nenhum deploy, migration produtiva, restart compartilhado, publicação ou chamada paga. Fase3.7 não iniciada.

[Relatório completo e plano futuro](RELATORIO_FASE3_6_SOCIAL_SLAX.md) · [Evidências atuais](docs/phase36/stage4/EVIDENCE_INDEX.json). As seções abaixo são históricas.


## Fase3.6 — etapa3: integrações e fluxo editorial, 06/11/2026

**Verificação técnica executada; homologação integral pendente.**272 testes backend e34 verificações do fluxo sintético passaram. Roteiros em quatro tons, rastreabilidade, atribuição de afirmações, MP4 real45s, SRT/ASS e reprodução Chrome validados. Qwen existente inspecionado por GET/leitura, sem inferência; teste controlado somente preparado. Instagram permanece mock, sem publicação ou escrita externa.

Pendências explícitas: aprovação independente do roteiro antes do render, ritmo do vídeo (24,06s fala/20,94s padding), reconciliação de resultado Instagram incerto, qualidade humana e contratos/provedores reais.54 containers cadastrados preservados,29 ativos; produção segue0.3.1. Nenhum deploy ou chamada paga.

[Relatório da etapa3](docs/phase36/INTEGRATION_EDITORIAL_VALIDATION.md). As seções abaixo preservam o histórico.


## Fase3.6 — etapa2: banco, filas e recuperação, 06/11/2026

**Homologação isolada aprovada no escopo testado:**46 verificações finais (5 migrations,38 integração,3 Redis), além de backup/restauração e lock. PostgreSQL real005→009 preservou dados; ensaio complementar conservou19 registros em17 tabelas legadas preenchidas. Dois workers validaram admissão global de um render, idempotência, cancelamento, timeout e recuperação; dois MP4s sintéticos reais permaneceram em revisão.

Dump sintético restaurado com94 registros de aplicação/45 tabelas comparadas e39 mídias com hashes iguais. Pico de RAM Docker conjunto508,31MiB; sete containers de teste parados, dados/backups mantidos. Os47 containers originais foram preservados; produção continua **0.3.1/005_editorial**, sem deploy, inferência ou API paga. Duas falhas de fixtures foram corrigidas e documentadas, sem alterar os196 arquivos do candidato. Build final de release, dados produtivos representativos e integrações reais permanecem gates futuros.

[Relatório e evidências da etapa2](docs/phase36/DATABASE_QUEUE_VALIDATION.md). As seções abaixo preservam o histórico.


## Fase3.6 — etapa1: auditoria de leitura, 06/11/2026

AWS renovada e EC2 confirmada. **Oito serviços Social healthy; produção0.3.1/schema005**. Qwen, OpenJarvis e Nginx ativos.29 containers running/18 exited;113/113 hashes da release0.3.1 e173/173 do workspace remoto3.4 correspondem aos respectivos manifestos. Inclui `backend/app/editorial/models.py`. Candidato3.5 continua local, sem sincronização/implantação.

RAM disponível ~12GiB, disco livre ~133GiB; swap usada ~9,74GiB. SG10051 aberto a qualquer IPv4 e dois serviços systemd em falha documentados, sem correção. Nenhum restart, migration, escrita produtiva, inferência ou publicação. **Auditoria concluída; homologação PostgreSQL009, restauração e implantação continuam pendentes.**

[Auditoria e evidências](docs/phase36/INFRA_AUDIT.md). Resultados abaixo são históricos.


## Fase 3.5 — validação e entrega consolidada, 06/11/2026

**Validação local aprovada; homologação integral pendente.** Backend: **272 aprovados, zero ignorados**, incluindo MP4/MOV sintéticos reais; cinco fluxos Playwright desktop/mobile, build e Ruff aprovados. Nova demo15 renderizada e deixada em revisão; demos15/30/45/60 verificadas por hash e decode integral. SQLite descartável008→009 preservou dados e não apresentou drift.

AWS `slaxai` expirada; Docker local inativo e servidor PostgreSQL indisponível. **PostgreSQL descartável, containers/recursos internos da EC2 e sincronização remota não validados nesta rodada.** Domínio/live/ready HTTP200, versão pública **0.3.1**. Candidato continua **0.3.5-dev/schema009**, sem implantação. Nenhuma publicação, chamada paga ou inferência real. Fase3.6 não iniciada.

[Relatório consolidado3.5](docs/RELATORIO_FASE3_5_SOCIAL_SLAX.md) · [Resultados/evidências](docs/phase35-final/TEST_RESULTS.json). As seções abaixo preservam resultados históricos, que não substituem esta validação.


## Fase 3.5 — painel editorial e direitos, validação local

Candidato **0.3.5-dev/schema009**, sem implantação. Painel integrado com radar/fontes/roteiros/geração/custos/versões, identificação de origem preservada, upload privado e revisão humana. Republicação exige evidência, identidade, redes, usos e escopo vinculados por hash; revogação/expiração/alterações bloqueiam os direitos. Aprovação de roteiro não autoriza publicação.

**270 testes backend aprovados/2 ignorados**, cinco fluxos Playwright desktop/mobile, build e migration SQLite sem drift. Nenhuma API paga, inferência real ou publicação. Homologação EC2/PostgreSQL e provedores reais pendentes; fase não integralmente homologada.

[Relatório do painel e direitos](docs/RELATORIO_FASE3_5_PAINEL_DIREITOS.md). Resultados de seções anteriores abaixo são históricos.


## Fase 3.5 — motor audiovisual isolado, homologação EC2 pendente

Candidato **0.3.5-dev/schema009**, sem implantação. Pipeline local funcional: propostas rastreáveis com quatro tons, Qwen preparado para ordenar trechos via socket existente, TTS local autorizado, gráficos originais, ASS/SRT e MP4 vertical. **Demos reais15/30/45/60s** geradas em1080×1920/H264/AAC, decodificadas integralmente e deixadas em revisão humana.

**261 testes backend aprovados/2 pulados**,28 casos novos, quatro fluxos Playwright, build e migration SQLite descartável validados. Providers pagos/publicação bloqueados; nenhum vídeo de terceiro usado. Sessão AWS expirada: Qwen real, PostgreSQL/broker/container na EC2 e sincronização continuam sem homologação. A pendência remota da3.4 não foi considerada resolvida.

[Relatório3.5](docs/RELATORIO_FASE3_5_SOCIAL_SLAX.md) · [Evidências das demos](docs/phase35/DEMO_EVIDENCE.json). Nenhuma fase seguinte iniciada.


## Retomada de finalização técnica — bloqueio AWS

Sessão `slaxai` expirada. **173/173 hashes locais válidos; sincronização remota não confirmada.** Backend local:233 aprovados/2 pulados (FFmpeg); migration SQLite descartável e build passaram. Playwright:2 passaram/1 falhou na rodada completa; o fluxo editorial passou na repetição isolada, com causa da falha inicial ainda não confirmada. Domínio/live/readiness HTTP200, produção0.3.1. Containers e PostgreSQL EC2 não reinspecionados nesta retomada. Nenhum código ou arquivo remoto sobrescrito. **Bloco2/Fase3.5 não iniciados.**

[Relatório de sincronização e pendências](docs/RELATORIO_SINCRONIZACAO_FASE3_4_SOCIAL_SLAX.md).

Os resultados das seções anteriores preservadas abaixo são históricos e não substituem esta retomada.


## Fase 3.4 — implementação técnica isolada; homologação real pendente

Candidato **0.3.4-dev/schema008**, exclusivamente isolado; produção preservada **0.3.1/schema005**. OAuth/state/CSRF, cofre criptografado, expiração/desconexão, ciclo persistente de Reels e fila automática **de planejamento local** implementados e testados com mocks. Transporte real ausente; conta, permissões e envios simulados claramente separados dos reais. Nenhuma chamada paga, inferência Qwen ou publicação.

**235 testes Python/API**, 13 verificações PostgreSQL de migration/preservação/concorrência e três fluxos web passaram; build e desktop/mobile validados. MP4/MOV sintéticos inspecionados na EC2. Meta App ID/Secret indisponíveis, cadastro bloqueado e reconferência integral do contrato oficial pendente por HTTP429. Mídia HTTPS para a Meta, reconciliação remota e homologação reais pendentes. **Fase3.4 não integralmente concluída; Fase3.5 não iniciada.**

Sessão AWS expirou ao encerrar: conferência final dos hashes e transferência das evidências brutas EC2 pendentes; alinhamento solicitado de um modelo formatado ainda sem confirmação. Evidências anteriores preservadas.

[Relatório da Fase3.4](docs/RELATORIO_FASE3_4_SOCIAL_SLAX.md).

## Fase 3.3 — 05/11/2026

**Parcialmente implementada, em desenvolvimento isolado 0.3.3-dev/schema007. Produção permanece 0.3.1/schema005.** Clientes reais protegidos e financeiro persistente, composição com transições/legendas, upload privado, direitos, versões/revisão, radar nacional e registros editoriais por rede. 179 testes Python/API, build e dois fluxos desktop/móvel passaram. Fixture técnica de 15 s em 1080×1920/H.264/AAC e download protegido validados.

Piloto jornalístico profissional ainda não gerado/homologado. OAuth, coleta social automática e publicadores efetivos não implementados. Zero chamadas pagas, inferência Qwen, publicação ou implantação. 29 containers preservados; oito serviços Social saudáveis. Backup final restaurado em banco separado com 40 tabelas/159 registros e contagens iguais. Desenvolvimento desligado, dados mantidos.

[Relatório completo da Fase 3.3](docs/RELATORIO_FASE3_3_SOCIAL_SLAX.md) com estados reais, fontes, custos (lote variável estimado US$0,94128, não autorizado), riscos e próximos passos.

## Piloto controlado — 05/11/2026

Pauta real de educação/SC coletada, deduplicada e preparada em desenvolvimento isolado, com roteiro/storyboard de 45 s. Regressão: 124 testes Python/API e fluxo desktop/móvel passaram novamente. Produção permanece 0.3.1/schema005. **Sem vídeo profissional novo, inferência Qwen, chamadas pagas ou publicação.**

Estimativa opcional: US$0,85128 de consumo variável (Runway + ElevenLabs), sem planos/créditos mínimos/impostos. Orçamento autorizado zero. Clientes reais, configuração comercial, financeiro de cobrança e revisão do vídeo real continuam pendentes; mocks não homologam esses itens. [Relatório do piloto](docs/RELATORIO_PILOTO_REAL_FASE3_2.md) com fontes, custos, evidências e bloqueios.

Plataforma editorial em **https://social.slax.com.br**. Projeto interno `slax-social`.
Marca pública configurável. Fuso editorial: `America/Sao_Paulo`.

## Produção — versão 0.3.1 implantada

Atualizado em **05/11/2026**. [Relatório da implantação](docs/RELATORIO_IMPLANTACAO_0_3_1.md) · [Relatório geral](docs/RELATORIO_PROJETO.md) · [Evidências](docs/EVIDENCIAS_IMPLANTACAO_0_3_1.json).

**0.3.1 / esquema 005_editorial** publicada em [social.slax.com.br](https://social.slax.com.br). Oito serviços saudáveis; migrações aditivas 004/005 aplicadas. PostgreSQL/Redis preservados, assim como os 21 containers de outros projetos e os processos Nginx, Qwen e OpenJarvis. Backup e restauração isolada validados; imagens anteriores e rollback disponíveis.

Fases 3.1/3.1.1 disponíveis: editor versionado/timeline, 27 presets, orquestração, memória editorial, retenção heurística, triagem de evidências e orçamento simulado. O radar/estúdio mantém o top 1 editorial e diversifica os demais temas. HTTPS e APIs autenticadas passaram; simulação em produção terminou com dez etapas e cobrança zero.

**Sem geração real de mídia, inferência Qwen, APIs pagas ou publicação nesta implantação.** Adaptador editorial desativado. O candidato passou anteriormente em 99 testes Python/API e regressão de navegador desktop/mobile na EC2 isolada; a implantação tem validações próprias no relatório. Revisão humana do vídeo anterior permanece pendente. A preparação 3.2 está documentada abaixo; sua implantação e um piloto real aguardam autorização.

## Fase 3.2 — preparada e validada na EC2 isolada

[Relatório técnico](docs/RELATORIO_FASE3_2.md) · [Arquitetura](docs/ARQUITETURA_AUDIOVISUAL_FASE3_2.md) · [Provedores e preços](docs/MATRIZ_PROVEDORES_FASE3_2.md) · [Testes](docs/RELATORIO_TESTES_FASE3_2.md).

Candidato **0.3.2-dev / 006_generation**, **não implantado**. Storyboard, consentimento humano de teste, cache por cena, limite mensal simulado, codecs HTTP com mocks, editor/painéis e composição local. **124 testes**, build, navegador desktop/mobile, PostgreSQL/Redis/Celery e MP4s sintéticos de **15/30/45/60 s** passaram. Rollback compatível com planos novos foi ensaiado.

Nenhuma chamada paga, inferência Qwen ou publicação. A produção continua 0.3.1/schema005 e os 29 containers originais foram preservados. Serviços isolados parados; artefatos retidos. Integrações externas, naturalidade profissional e alinhamento palavra a palavra **não estão homologados**.

[Plano de implantação](docs/PLANO_IMPLANTACAO_FASE3_2.md) · [Rollback](docs/PLANO_ROLLBACK_FASE3_2.md) · [Evidências](docs/EVIDENCIAS_FASE3_2.json). Aguardar aprovação explícita; nenhuma fase seguinte iniciada.

## Estado do projeto

| Fase | Situação | Entrega |
|---|---|---|
| 0 — Auditoria | Concluída | Inventário da EC2 e riscos de coexistência |
| 1 — Fundação | Implantada | Dashboard, autenticação, RBAC, equipe, pautas, aprovação e auditoria |
| 2 — Inteligência | Implantada e validada | RSS regional, evidências, Qwen local e coleta periódica |
| 3 — Estúdio | Validação técnica concluída; revisão humana pendente | Roteiros, TTS pt-BR, legendas, MP4 e revisão humana |
| 3.1 — Preparação audiovisual | Implantada com 0.3.1 | Módulos, cenas, provedores, pré-checagem e seleção diversificada |
| 3.1.1 — Inteligência audiovisual | Implantada e validada em produção; somente simulação | Orquestração, templates, memória, retenção, orçamento simulado e editor versionado |
| 3.2 — Motores de geração | Implementada/testada na EC2 isolada; não implantada | Codecs mock, storyboard, cache por cena, ledger mensal e MP4s locais sintéticos |
| 4 — Publicação | Não iniciada | Conectores oficiais e agendamento |
| 5 — Analytics | Não iniciada | Métricas das redes e orçamento financeiro |
| 6 — Autonomia | Não iniciada | Simulação e automação editorial controlada |

**Publicação automática, provedores pagos e modo autônomo permanecem desativados.**
Nenhum novo modelo de IA foi instalado. Nenhuma conta de demonstração é criada em produção.

## Fase 3 — validação atual em 04/11/2026

[Relatório final de validação](docs/RELATORIO_FINAL_FASE3.md) e [relatório atualizado do projeto](docs/RELATORIO_PROJETO.md).
Release 0.3.0 implantada: **57 testes Python/API passaram**, navegador local e Chrome real passaram.
Notícia real gerou áudio PT-BR, legendas e MP4 de 30/45/60 s; modos 15/24 fps validados.
O erro Qwen foi reproduzido como narração curta; contrato e diagnóstico corrigidos mantendo a validação.
Backup/restauração e preservação dos 23 containers conferidos.

**Revisão humana do exemplo pendente: Fase 3 ainda não encerrada integralmente.**
Acesse o domínio, entre com sua conta e abra **Estúdio de vídeos**. A prévia está em revisão e não foi aprovada.
Nenhuma publicação foi habilitada; a Fase 4 não foi iniciada.

## O que está disponível

- Login por sessão segura, senhas Argon2 e perfis administrador/editor/leitor.
- Pautas: rascunho → revisão humana → aprovação/rejeição. Editar invalida aprovação anterior.
- Fontes e registro de verificação obrigatórios para aprovação; auditoria transacional.
- Radar com prioridade editorial para Florianópolis e Santa Catarina, expansível por cadastro de RSS.
- URLs, fonte, grupo editorial, publicação informada e momento da consulta rastreáveis.
- Deduplicação por URL e conteúdo; agrupamento aproximado de títulos e sinalização de possíveis divergências.
- Filtros por região/categoria, fontes, evidências, histórico de coletas e análises no painel.
- Qwen local: resumos, sugestões de títulos/categoria/palavras-chave e comparação dos trechos.
- Conversão de tendência ou sugestão em **rascunho sensível**, sempre sujeito à revisão da Fase 1.
- Coleta RSS automática a cada quatro horas; IA somente quando solicitada pelo usuário.
- Estúdio: roteiros versionados, edição, TTS PT-BR, legendas, MP4 vertical, players e downloads autenticados.
- Revisão administrativa de vídeo; conteúdo não verificado não pode ser aprovado.

## Como usar a Fase 2

1. Entre com seu usuário já cadastrado e abra **Radar de tendências**.
2. Confira **Fontes**: estado, última coleta, intervalo mínimo e permissões de uso.
3. Solicite **Coletar fontes** ou aguarde a rotina de quatro horas. O botão não ignora o intervalo das fontes.
4. Filtre por **Santa Catarina** (inclui Florianópolis), **Florianópolis**, **Brasil** ou outra região cadastrada.
5. Abra **Ver evidências**. O sistema consulta RSS e guarda apenas título e trecho curto; confira o artigo original.
6. Use **Analisar com Qwen** para obter uma sugestão identificada como IA. Acompanhe em **Histórico de análises**.
7. Crie uma pauta das fontes ou da sugestão. Abra **Pautas e aprovação**, edite e encaminhe para revisão humana.
8. Administradores podem registrar a verificação de evidências e cadastrar/pausar fontes. Editores não confirmam evidências.

### Interpretação correta

- Pontuação 0–100 é **prioridade editorial**, calculada por região, atualidade e recorrência em RSS. Não mede popularidade, audiência ou engajamento.
- Região indica cobertura editorial da fonte, ajustada por menção a Florianópolis; não é geolocalização comprovada.
- “Parcialmente confirmada” automática significa convergência de trechos em grupos distintos, sujeita a conferência.
- “Contraditória” automática sinaliza possível divergência numérica em títulos semelhantes; atualizações podem explicar a diferença.
- “Confirmada por evidências” exige registro humano e ao menos dois grupos editoriais distintos sem cópias idênticas.
- Nenhuma classificação garante veracidade. A IA não muda o estado de verificação e não publica.
- A aprovação de uma tendência não aprova automaticamente a pauta gerada.

## Preparação do novo motor audiovisual

No código local, o estúdio inclui **Planejamento audiovisual · preparação**: cenas, ajustes, histórico, vozes preparadas e simulação sem APIs. A simulação nunca cria vídeo ou aprovação e informa os bloqueios de qualidade. Esta interface ainda não está no domínio público.

O radar local mantém o assunto de maior prioridade em primeiro lugar e alterna os demais temas. O controle **Diversificar temas mantendo o top 1 editorial** permite retornar à ordem original. Futebol e skate têm categorias distintas; sem fontes para um tema, não são inventadas notícias. O mesmo critério chega à seleção do estúdio.

## Como usar o Estúdio

1. Abra **Estúdio de vídeos**, selecione uma notícia rastreável do radar e crie/reutilize a produção.
2. Solicite roteiro Qwen; revise fontes, tempo verbal, fatos e referências antes de gerar mídia.
3. Edite e salve uma versão; escolha 30, 45 ou 60 segundos e escute a prévia de narração.
4. Gere o vídeo e acompanhe a fila. A geração mantém o conteúdo sujeito à revisão humana.
5. Assista, confira as legendas e baixe MP4/SRT/metadados. Administrador registra decisão explícita.
6. Fontes não verificadas exigem prévia sinalizada e bloqueiam aprovação. Edição invalida aprovação anterior.

## Fontes iniciais

| Fonte | RSS | Cobertura editorial |
|---|---|---|
| Notícias da UFSC | https://noticias.ufsc.br/feed/ | Santa Catarina, com prioridade para menções a Florianópolis |
| Governo de SC | https://noticias.sc.gov.br/feed/ | Santa Catarina |
| Agência Brasil — EBC | https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml | Brasil |

O cadastro registra condições de uso e grupo editorial. Consultar RSS não concede licença automática
para republicar textos integrais, imagens ou material de terceiros. Não há scraping de artigos completos.
Defesa Civil e Prefeitura de Florianópolis não integram a configuração inicial: não foi validado um RSS adequado.

## Limites operacionais

- Até 20 fontes cadastradas; até seis fontes por rodada, em rotação por última tentativa.
- Intervalo mínimo de fonte: 60 minutos; inicial 240 minutos. A rotina geral roda a cada quatro horas.
- Até 30 entradas por feed, 512 KiB por resposta e janela de sete dias para novas notícias com data conhecida.
- Índice de ranking limitado às 600 tendências mais recentemente observadas por filtro.
- Respeito a `robots.txt`, Crawl-delay até 30 s, Retry-After, ETag e Last-Modified.
- HTTPS com IP público validado e fixado na conexão, sem proxies de ambiente ou redirecionamentos para outro host.
- Qwen: uma inferência Social por vez; até cinco trechos de 450 caracteres, saída padrão até 512 tokens, timeout de 90 s.
- Até oito novas análises por janela horária e 32 por dia no fuso de São Paulo; cache por conjunto de evidências evita novas inferências.
- Novas inferências são recusadas quando a carga média do host ultrapassa 4 ou a memória disponível fica abaixo de 2 GiB.
- As chamadas de outros projetos ao Qwen continuam fora do controle do Social.

## Arquitetura e operação

FastAPI + React/TypeScript + PostgreSQL 17 + Redis + Celery. Compose exclusivo em `/opt/slax-social`.
PostgreSQL/Redis privados; frontend publicado apenas em `127.0.0.1:18120`, atrás do Nginx/HTTPS existente.
Worker com saída HTTPS para RSS. Ponte Qwen em socket Unix compartilhado somente com o worker;
nenhuma porta TCP nova e nenhum segundo processo de inferência. Não há dependência de APIs pagas.

Antes de atualizar, gere backup com `sh scripts/backup.sh`. O dump é local ao EBS: não substitui cópia externa.
Não use `docker compose down -v`, prune global, downgrade destrutivo ou alterações em outros projetos.

## Desenvolvimento e testes

Python 3.12+, Node 24 e Chrome local para Playwright.

```sh
uv venv --python python3.12 .venv
uv pip install --python .venv/bin/python -r backend/requirements.lock -r backend/requirements-dev.txt
cd backend
../.venv/bin/python -m pytest -q
../.venv/bin/ruff check app tests migrations ../scripts
cd ../frontend
npm ci
npm run build
npx playwright test
```

A suíte local usa SQLite, Redis simulado e conteúdo **explicitamente sintético**. O teste de navegador
não acessa produção nem executa inferência real. A validação na EC2 é registrada separadamente no relatório.

Resultado histórico da Fase 2 em 04/11/2026: **42 testes Python/API passaram**, fluxo Playwright desktop/móvel passou,
três fontes coletadas na EC2 (35 registros/33 assuntos), análise Qwen real concluída e cache validado.
Backup posterior: `slax-social-20261104T202157Z.dump`, restaurado em banco separado.
O ciclo de quatro horas ainda requer observação prolongada; sua tarefa foi executada manualmente
e preservou os três intervalos de coleta. Nenhuma publicação foi habilitada.
O lock de produção Linux está em `backend/requirements.lock`. Ajuste o caminho do Chrome no Playwright em outros sistemas.

## Documentação mantida

- [Relatório da Fase 3.1](docs/RELATORIO_FASE3_1.md): preparação local concluída, simulações, custos e pendências da integração real.
- [Relatório final de validação da Fase 3](docs/RELATORIO_FINAL_FASE3.md): evidências reais, métricas e revisão humana pendente.
- [Relatório parcial da Fase 3](docs/RELATORIO_PARCIAL_FASE3.md): checkpoint histórico anterior.
- [Relatório atualizado do projeto](docs/RELATORIO_PROJETO.md) e [histórico da Fase 2](docs/RELATORIO_FASE2.md).
- [ROADMAP](ROADMAP.md): autorizações, decisões e progresso.
- [ARCHITECTURE](ARCHITECTURE.md): desenho e segurança.
- [DEPLOYMENT](DEPLOYMENT.md): implantação, backup e recuperação.

Atualizar estes registros ao concluir cada mudança. Fase 3 com validação técnica real concluída e revisão humana pendente; Fase 4 não iniciada.
