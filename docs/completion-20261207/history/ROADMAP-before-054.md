# Estado após publicação Ohio — 02/12/2026

**Publicado em https://social.slax.com.br: versão 0.5.3, schema 020/80 tabelas, sete serviços saudáveis.** Instalação nova na EC2 `i-0da0c10d608a75241`, perfil `kali-ohio`, região `us-east-2`. Dados e contas da EC2 antiga não recuperados. Primeiro acesso para criar o administrador; código em arquivo local privado.

Qwen/OpenCode, APIs pagas e publicação social permanecem desativados. Ambientes privados/compartilhados antigos não foram reprovisionados (`ACCOUNTS_ENABLED=false`); criar usuários em Equipe não cria ambientes independentes. Backups e restauração do banco novo, HTTPS e navegador desktop/mobile validados. Login autenticado depende do primeiro acesso pelo usuário.

[Relatório da implantação e pendências](RELATORIO_IMPLANTACAO_KALI_OHIO_2026-12-02.md) · [Evidências](docs/deploy-ohio/PRODUCTION_EVIDENCE.json).

As seções abaixo preservam histórico de versões anteriores; não usar seus comandos como configuração canônica da instalação Ohio, cujo arquivo é `/opt/slax-social/compose.ohio.json`.

---

## Fase3.6 — etapa4: parecer consolidado, 06/11/2026

## Atualização — Fase 4.7 (08/11/2026)

Radar de Virais entregue em modo **MOCK/manual**: cadastro de Reels, dataset de demonstração, **Viral Score 0–100** com sete componentes, confiança e “Dados insuficientes”, ranking de áudios/temas **da amostra**, recomendações para Instagram/TikTok/YouTube/Facebook/X e **registro de direitos** com validade/plataformas. Aprovação humana é obrigatória e bloqueada sem autorização; fila de republicação é simulada. **12 testes novos; 410 aprovados / 2 skips / 0 falhas; Playwright 9/9**; migration **016_viral47** (60 tabelas). Nenhuma varredura ao vivo do Instagram, publicação ou custo.

Produção atualizada para **0.4.3-rc2/schema 017** em 08/11/2026 (deploy autorizado, com backup e rollback). Integração oficial Meta, calibração de pesos, risco de desinformação e aprendizado contínuo seguem pendentes.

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

# Fase 3.5 — estrutura audiovisual local autorizada

- [x] Propostas extrativas rastreáveis e quatro tons; Qwen local preparado/testado por mocks, sem texto factual livre do modelo.
- [x] TTS local autorizado, gráficos e trilha sintética originais, legendas e MP4 real15/30/45/60s.
- [x] Jobs/versões, idempotência, concorrência1, cancelamento/recuperação e revisão por hash.
- [x] 261 testes backend/2 skips legados, quatro fluxos web, build e migration009 SQLite descartável.
- [ ] Homologação Qwen/PostgreSQL/broker/container na EC2, sincronização e pendência remota3.4: AWS expirada.
- [ ] Revisão humana de áudio/vídeo, direitos comerciais e alinhamento avançado.
- [ ] Implantação/publicação/fase seguinte: não executadas nem inferidas.

[Relatório3.5](docs/RELATORIO_FASE3_5_SOCIAL_SLAX.md).

> Retomada final: AWS expirada;173 hashes locais válidos, comparação remota e serviços internos não reconfirmados. Falha Playwright inicial não reproduzida em repetição isolada; causa ainda não confirmada. **Gate de integridade remoto não atendido: não iniciar Bloco2.** [Relatório](docs/RELATORIO_SINCRONIZACAO_FASE3_4_SOCIAL_SLAX.md).

# Fase 3.4 — técnica isolada, pendências reais

- [x] Análise3.3/documentação/código/infraestrutura e produção preservada.
- [x] OAuth mock: state único, sessão/CSRF, callback, cofre cifrado, renovação/desconexão e auditoria.
- [x] Ciclo persistente de Reels mock: mídia, direitos, aprovação explícita, idempotência e falhas.
- [x] Planejador editorial: top1/diversidade, limite diário, lease único, agendamento, pausa/cancelamento/recuperação.
- [x] Radar próprio oficial preparado apenas por contrato mock, sem scraping/descoberta irrestrita.
- [x] Upload/preview/download/revisão e contratos sintéticos de sugestões; sem geração por IA real.
- [x] 235 testes Python/API, 13 verificações PostgreSQL, build e três fluxos web; mídia MP4/MOV sintética real.
- [ ] Cadastro Meta/App ID/Secret, reconferência integral da documentação e consentimento reais.
- [ ] Transporte real, entrega HTTPS segura de mídia, reconciliação, rotação operacional e homologação externa.
- [ ] Produção automática audiovisual, sugestões reais de IA e implantação: não habilitadas.
- [ ] Renovar sessão AWS para confirmar última sincronização de modelo e173 hashes/coletar pacote final.
- [ ] Fase3.4 integral: permanece pendente. Fase3.5 aguarda autorização.

[Relatório completo](docs/RELATORIO_FASE3_4_SOCIAL_SLAX.md).

# Atualização Fase 3.3 — 05/11/2026

Desenvolvimento 0.3.3-dev/schema007; produção 0.3.1/schema005 preservada. Etapas A–J parcialmente atendidas: 179 testes e dois fluxos web passaram; base financeira, clientes e fluxos locais entregues. Não houve piloto profissional real, autorização financeira, inferência Qwen, OAuth, publicação ou implantação. Faltam dependências comerciais, testes upstream e implementação dos conectores/coleta social/entrega. [Relatório](docs/RELATORIO_FASE3_3_SOCIAL_SLAX.md). Próxima fase não iniciada.

# Progresso — SLAX Social

## Fase 3.2 — entrega técnica isolada, 05/11/2026

- [x] Auditoria da produção 0.3.1 e baseline da EC2.
- [x] Storyboard, codecs com mocks, consentimento, cache por cena, ledger mensal e compositor local.
- [x] 124 testes, navegador, fila real isolada e MP4s sintéticos de 15/30/45/60 s.
- [x] Migração 006 isolada e artefato de rollback tipado compatível ensaiados.
- [x] Produção 0.3.1 e 29 containers originais preservados; ambiente temporário parado.
- [ ] Implantação 3.2: aguardar autorização; planos e relatórios disponíveis em docs.
- [ ] Provedores reais/IA: credenciais, orçamento, licenças e validação externa dependem de autorização e implementação/ativação controlada.

[Relatório da Fase 3.2](docs/RELATORIO_FASE3_2.md). O estado de produção e a cronologia anteriores seguem abaixo.


## Estado atual — 05/11/2026

- Fases 3.1/3.1.1 implantadas com release 0.3.1 e esquema 005, após autorização explícita.
- Oito serviços saudáveis, backup/restauração e rollback verificados. [Relatório](docs/RELATORIO_IMPLANTACAO_0_3_1.md).
- Próxima fase não iniciada. Inferência real, geração audiovisual real por provedores, gastos pagos e publicação continuam fora da autorização desta implantação.
- As seções seguintes preservam a cronologia de implementações e autorizações anteriores.


## Autorizações

- 2026-11-04: Fase 0 somente leitura concluída via SSM.
- 2026-11-04: usuário autorizou Fase 1 e confirmou domínio `social.slax.com.br`.
- Na auditoria inicial, operações pagas, publicação e fases seguintes ainda não estavam autorizadas; autorizações posteriores foram dadas por etapa. A implantação atual não autoriza reinício de Qwen/Nginx/bancos ou serviços de outros projetos.
- 2026-11-04: usuário autorizou explicitamente virtual host, certificado gratuito e dois reloads graciosos do Nginx.

## Fase 0 — concluída

EC2 m6i.2xlarge, Ubuntu 24.04.4, 8 vCPU, 30,8 GiB RAM; ~11 GiB disponíveis.
Swap 7,8/16 GiB; sem atividade de swap/pressão na amostra curta. Qwen ~19,5 GiB residente,
porta 8080 local, saudável, contexto 8192. Disco gp3 300 GiB criptografado; ~143 GiB livres.
21 containers ativos; quatro PostgreSQL e múltiplos projetos. FFmpeg instalado.
Nginx válido, sem virtual host/certificado Social. DNS Social já resolve.
Porta 18120 livre na revalidação da Fase 1. Existência de `/opt/slax-ai-social` identificada e preservada.
Riscos: memória/CPU compartilhadas, backups não validados, Zabbix 10051 público no security group,
dois serviços systemd em falha e containers antigos encerrados. Nenhum deles foi alterado.

## Fase 1 — implantada

- [x] Estrutura backend/frontend e Compose isolado com limites.
- [x] Migração inicial, usuários, sessões, RBAC, pautas e auditoria.
- [x] Revisão humana, fontes obrigatórias e controle de versões.
- [x] Dashboard React responsivo, marca/categorias/tom e equipe.
- [x] Código único para primeiro administrador, sem senha padrão.
- [x] Dez testes de API passaram; lint Python e build TypeScript passaram.
- [x] Auditoria npm: Vite atualizado para versão corrigida; zero vulnerabilidades reportadas.
- [x] Teste completo de navegador desktop/móvel e inspeção visual.
- [x] Auditoria Python e npm sem vulnerabilidades conhecidas; lock de produção Linux.
- [x] Implantação em /opt/slax-social; cinco serviços saudáveis; migração PostgreSQL e tarefa Celery validadas.
- [x] Backup gerado e restaurado em slax_social_restorecheck_20261104; banco de teste preservado.
- [x] Virtual host e HTTPS ativados após autorização específica; dois reloads graciosos.
- [x] Domínio HTTPS: página 200, readiness ok, bootstrap disponível, API protegida 401, HTTP redireciona 301.

## Próximas fases

2. **Implantada e validada:** RSS/fontes autorizadas, deduplicação, verificação e integração privada Qwen.
3. Pipeline FFmpeg/TTS local, validação e prévia de vídeos.
4. OAuth oficial, aprovação/agendamento/publicação e rate limits por rede.
5. Analytics real, consumo e limites financeiros.
6. Rotinas 01h–05h, cinco pautas às 07h, simulação e autonomia opcional.

## Decisões

Sem uso de APIs pagas, chamadas Qwen, postagem real ou dados fictícios em produção na Fase 1.
Fuso editorial São Paulo; host continua UTC. Redis/Celery próprios. A Fase 1 não tinha agendador; a Fase 2 agenda somente coleta RSS.
Fundação precisa caber no host atual; geração de vídeos depende de benchmark futuro.

## Validação de implantação da Fase 1 — histórico

- API real: `/api/health/ready` respondeu `ok` via loopback 18120.
- PostgreSQL 17: schema 001_foundation; aplicação sem superusuário/createdb; CRUD/lock/rollback validados.
- Nenhum usuário de teste persistido no banco principal; primeiro acesso ainda disponível.
- Celery executou tarefa real `slax.health`, retornando `publication_enabled=false`.
- Backup em `private/backups/slax-social-20261104T192930Z.dump`; restauração integral validada em banco separado.
- Containers web/API/worker/db/redis saudáveis; migração encerrou com código 0.
- Rede interna 192.168.32.0/20; web conectado também a rede de borda para habilitar bind em loopback.
- Mount tmpfs corrigido durante implantação (valor YAML entre aspas).
- HTTPS ativado; certificado válido até 2027-02-02; renovação via webroot e timer Certbot existente.
- Revisão automática impediu nova execução do navegador por limite de uso; a suíte completa havia passado antes do último ajuste cosmético do banner. Build posterior passou.

Consumo inicial em repouso: web 7 MiB, API 65 MiB, worker 69 MiB, PostgreSQL 60 MiB, Redis 4 MiB; total aproximado de 205 MiB (memória reportada pelo Docker). Host ainda com ~11 GiB disponíveis e swap estável em 7,8 GiB.

Domínio ativo: https://social.slax.com.br. Código de primeiro acesso entregue somente em arquivo local privado (`private/primeiro-acesso.txt`, modo 0600); o servidor armazena apenas seu hash. Nenhum administrador foi criado pela implantação. Backup inicial contém schema vazio; novos backups são necessários após uso real.

Verificação final: os 21 containers anteriores continuaram ativos com os mesmos timestamps de inicialização após os reloads. Nenhum projeto anterior foi reiniciado.

## Fase 2 — concluída e implantada

Objetivo: radar regional Florianópolis/SC, evidências rastreáveis, sugestões Qwen e automação somente de coleta. Preservar usuários/pautas/sessões existentes. Sem publicação real, serviços pagos ou novo modelo. Atualizar README e relatório integral ao concluir.

Fase 2: migração 002_intelligence aplicada sem alterar os dados anteriores (1 usuário, 0 pautas). Três fontes cadastradas. Imagens 0.2.0 iniciadas; validação real de coleta/Qwen em andamento. Suíte local: 39 testes de API, Playwright com regressão e radar aprovado, lint/build aprovados e auditorias Python/npm sem vulnerabilidades conhecidas.

### Resultado final da Fase 2 — 04/11/2026

- Release 0.2.0 e migração aditiva 002_intelligence. Dados da Fase 1 preservados.
- Três RSS reais: UFSC, Governo SC e Agência Brasil; 35 registros, 33 assuntos e 15 entradas antigas descartadas.
- Radar regional, filtros, evidências, revisão humana, sugestões, histórico, conversão em rascunho sensível e auditoria.
- Qwen existente via socket Unix privado, sem TCP novo ou outro modelo; chamada real concluída em 40.886 ms, 439/332 tokens.
- Cache real confirmado: repetição reaproveitou a análise sem nova inferência.
- Celery Beat configurado a cada quatro horas; tarefa periódica real invocada manualmente respeitou o intervalo das três fontes.
- 42 testes Python/API passaram; Playwright Fase 1 + radar desktop/móvel passou; build, Ruff e auditorias de dependências passaram.
- Verificação transacional PostgreSQL/API validou autenticação, conversão, revisão/aprovação, CSRF e RBAC sem persistir dados de teste.
- Sete serviços saudáveis; Nginx e Qwen não foram reiniciados/reconfigurados.
- Backup após atualização: private/backups/slax-social-20261104T202157Z.dump. Restauração em slax_social_phase2_restorecheck_20261104 comprovou schema 002, 1 usuário, 0 pautas, 35 artigos e 1 análise; banco de teste preservado.
- CPU observada em inferência: Qwen ~4 núcleos, host 58,4%; RAM Social ~460 MiB, modelo existente ~19,55 GiB; disco ~141 GiB livres.
- Novas inferências bloqueadas preventivamente acima de carga média 4 ou abaixo de 2 GiB disponíveis; limites de chamadas e contexto implementados.
- Sem publicação, gasto com provedores, credenciais expostas ou alterações em outros projetos.
- Relatório integral: docs/RELATORIO_PROJETO.md; README atualizado. Fase 3 não iniciada.

Pendências: observar ciclo automático real de quatro horas e operação por dias; ampliar fontes municipais verificadas; backup externo/retention; benchmarks antes de vídeos. Não há exclusão automática de dados.

Preservação final da Fase 2: 23 containers da baseline sem reinício; oito domínios existentes responderam HTTP 200. Socket Qwen UID/GID 10001, modo 0660, sem porta TCP própria.

## Fase 3 — autorizada e em execução

Auditoria prévia: serviços Fases 1/2 preservados; ~10 GiB RAM disponíveis, 141 GiB livres, Qwen PID1654762. FFmpeg no host, sem TTS identificado. Estúdio isolado, sem APIs pagas ou publicação. Scheduler apresenta falso negativo por mtime da agenda e terá heartbeat próprio. Radar tem 32 assuntos não verificados e um com possível contradição: exemplos permanecerão prévias não aprovadas.

Fase 3: 54 testes locais passaram (42 anteriores + 12 novos), Playwright com regressão e estúdio desktop/móvel passou. Benchmark isolado de 45 s em 1080×1920/24 fps, H.264/AAC e música tonal original: 12.344 ms de processamento, 1.995.786 bytes. Backup imediatamente pré-migração: slax-social-20261104T210559Z.dump. Atualização controlada em andamento.


### Checkpoint parcial — 04/11/2026

Release 0.3.0 e migração aditiva 003_studio implantadas; quatro tabelas do estúdio, sem exclusão dos dados anteriores. Testes locais: 54 passaram; fluxo de navegador com fixtures passou. Benchmark real sintético: vídeo de 45 s em 12,3 s. A primeira tentativa de roteiro Qwen com notícia UFSC falhou com `qwen_invalid_script`; produção em ERRO, sem aprovação ou publicação. Diagnóstico, exemplo real completo, métricas finais, conferência de preservação dos serviços e restauração de backup pós-Fase 3 pendentes. Fase 3 não concluída; Fase 4 não iniciada. Relatório: [docs/RELATORIO_PARCIAL_FASE3.md](docs/RELATORIO_PARCIAL_FASE3.md).


### Finalização técnica da Fase 3 — 04/11/2026

Roteiro Qwen real validado após diagnóstico de narração com 56 palavras (mínimo 60) e correção de instrução temporal. Diagnóstico por regra/campo preservado sem resposta bruta. Vídeos reais de 30/45/60 s gerados e testados no Chrome, com download/Range autenticados e 401 anônimo. Modo adaptativo de 15 fps e render final de 24 fps comprovados.

57 testes locais passaram; lint/build e Playwright passaram. APIs PostgreSQL com rollback, aprovação/rejeição em fixture isolada e recuperação de mídias por SHA-256 validadas. 23 containers anteriores preservados. Corrigido DNS do proxy próprio após recriar API; Nginx/Qwen compartilhados sem reinício.

**Validação técnica concluída; revisão humana do exemplo pendente. Fase 3 não encerrada integralmente, nenhuma aprovação real automática. Fase 4 não iniciada.** Relatório: [docs/RELATORIO_FINAL_FASE3.md](docs/RELATORIO_FINAL_FASE3.md).


## Fase 3.1 — preparação concluída no workspace em 05/11/2026

Usuário considerou a composição estática da Fase 3 insuficiente e autorizou arquitetura modular, interfaces de APIs e simulações, sem créditos ou vídeo real. Implementados motores News/Script/Visual/Voice/Video/Quality, três tabelas aditivas, endpoints, task mock, versões, direitos, custos e painel de cenas. Nenhuma implantação na EC2; não confundir preparação local com produção.

Durante a execução, usuário definiu a seleção: top 1 editorial preservado, mesmo político; demais posições com diversidade de temas, inclusive futebol/skate. Nenhum assunto ocultado e nenhuma nota alterada. A mesma ordem é usada no dashboard, radar e seleção do estúdio.

82 testes Python/API passaram (57 anteriores + 16 audiovisual + 9 seleção), build/lint e navegador desktop/móvel passaram. Migração 003→004 preservou fixtures em SQLite descartável. PostgreSQL/Celery reais, SDKs, orçamento concorrente e render profissional pendentes da Fase 3.2.

[Relatório da Fase 3.1](docs/RELATORIO_FASE3_1.md). Fase 3.2 e Fase 4 não iniciadas. O aceite do vídeo antigo não é requisito adicional para concluir esta preparação; nenhuma aprovação editorial foi criada na produção.


## Fase 3.5 — painel editorial e direitos, validação local

Candidato **0.3.5-dev/schema009**, sem implantação. Painel integrado com radar/fontes/roteiros/geração/custos/versões, identificação de origem preservada, upload privado e revisão humana. Republicação exige evidência, identidade, redes, usos e escopo vinculados por hash; revogação/expiração/alterações bloqueiam os direitos. Aprovação de roteiro não autoriza publicação.

**270 testes backend aprovados/2 ignorados**, cinco fluxos Playwright desktop/mobile, build e migration SQLite sem drift. Nenhuma API paga, inferência real ou publicação. Homologação EC2/PostgreSQL e provedores reais pendentes; fase não integralmente homologada.

[Relatório do painel e direitos](docs/RELATORIO_FASE3_5_PAINEL_DIREITOS.md). Resultados de seções anteriores abaixo são históricos.



## Contas privadas e colaboração — 18/11/2026

Entregues conta Raphael, isolamento por ambiente, convites internos, aceite, perfis e revogação; três colaboradores validados com uma conexão sintética. Próximos trabalhos dependem de autorização: credenciais/OAuth real, onboarding operacional de novas contas, backup periódico dos novos ambientes, revisão do limite de upload e diagnóstico do Qwen. Não há publicação real habilitada.

[Relatório e evidências](RELATORIO_CONTAS_COMPARTILHAMENTO_2026-11-18.md).


## Evolução profissional — 18/11/2026 (estado mais recente)

Fases A–E da evolução profissional estão parcialmente homologadas; F bloqueada. Entregues assuntos, contratos oficiais YouTube, scores explicáveis, mídia por hash/direitos, SRT manual, propostas de cortes, marca versionada, jobs/políticas RSS e render real sintético 15/30/60 s. Pendentes YouTube upstream autorizado, ASR/modelo autorizado, semântica multimodal, qualidade humana, tracking/efeitos avançados, autonomia de produção completa e métricas de pico. Publicação, analytics reais e gastos dependem de autorização posterior. Não iniciar automaticamente novas fases ou implantação.

[Relatório e evidências](RELATORIO_EVOLUCAO_PROFISSIONAL_SOCIAL_SLAX.md) · [Plano futuro](docs/pro-evolution/DEPLOYMENT_PLAN.md).


## Release produtivo 0.5.0 — 18/11/2026

Implantação dos recursos homologados e novo login concluída. Evolução A–E continua parcial; F permanece bloqueada. Prioridades: homologar staging/concorrência de uploads, leitura YouTube autorizada, ASR autorizado e qualidade humana. Não iniciar provedores pagos, publicação ou próxima fase automaticamente.

[Relatório vigente](RELATORIO_IMPLANTACAO_0_5_0_SOCIAL_SLAX.md) · [Rollback](docs/deploy050/ROLLBACK.md).

## Entrega 0.5.1 — 20/11/2026

- [x] Editor de conteúdo com conversas e comparação por ambiente.
- [x] Qwen local autorizado e validado no domínio público; sem provedor pago.
- [x] Aplicação explícita como rascunho e nova revisão de pauta.
- [x] Migration 020, backups restaurados, rollout API/web, testes e screenshots.
- [ ] Homologação editorial humana com textos longos e casos reais.
- [ ] Observabilidade e limites Qwen persistentes após reboot.
- [ ] Avaliar fila dedicada antes de ampliar concorrência.
- [ ] Integrações oficiais e publicação real continuam condicionadas à configuração e autorização específicas.

Não iniciar nova fase automaticamente. Consulte `RELATORIO_EDITOR_CONVERSACIONAL_0_5_1.md`.
