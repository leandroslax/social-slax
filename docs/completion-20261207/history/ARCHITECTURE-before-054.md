# Arquitetura publicada na EC2 Ohio — 02/12/2026

**Publicado em https://social.slax.com.br: versão 0.5.3, schema 020/80 tabelas, sete serviços saudáveis.** Instalação nova na EC2 `i-0da0c10d608a75241`, perfil `kali-ohio`, região `us-east-2`. Dados e contas da EC2 antiga não recuperados. Primeiro acesso para criar o administrador; código em arquivo local privado.

Qwen/OpenCode, APIs pagas e publicação social permanecem desativados. Ambientes privados/compartilhados antigos não foram reprovisionados (`ACCOUNTS_ENABLED=false`); criar usuários em Equipe não cria ambientes independentes. Backups e restauração do banco novo, HTTPS e navegador desktop/mobile validados. Login autenticado depende do primeiro acesso pelo usuário.

[Relatório da implantação e pendências](RELATORIO_IMPLANTACAO_KALI_OHIO_2026-12-02.md) · [Evidências](docs/deploy-ohio/PRODUCTION_EVIDENCE.json).

As seções abaixo preservam histórico de versões anteriores; não usar seus comandos como configuração canônica da instalação Ohio, cujo arquivo é `/opt/slax-social/compose.ohio.json`.

---

# Estado consolidado da arquitetura — Fase3.6, etapa4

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


Candidato0.3.5-dev/schema009 testado, sem implantação; produção0.3.1/schema005. **NO-GO para ativação integral.** Dados/filas/restauração sintéticos homologados; revisão independente pré-render, gate editorial, pacing, reconciliação Meta e integrações reais pendentes. O motorAV35 continua bloqueado em production; não contornar o guard mudando ENVIRONMENT.

[Relatório e matriz de aceite](RELATORIO_FASE3_6_SOCIAL_SLAX.md). Diagramas/estados históricos abaixo não substituem o parecer atual.

## Fase 3.5 — validação e entrega consolidada, 06/11/2026

**Validação local aprovada; homologação integral pendente.** Backend: **272 aprovados, zero ignorados**, incluindo MP4/MOV sintéticos reais; cinco fluxos Playwright desktop/mobile, build e Ruff aprovados. Nova demo15 renderizada e deixada em revisão; demos15/30/45/60 verificadas por hash e decode integral. SQLite descartável008→009 preservou dados e não apresentou drift.

AWS `slaxai` expirada; Docker local inativo e servidor PostgreSQL indisponível. **PostgreSQL descartável, containers/recursos internos da EC2 e sincronização remota não validados nesta rodada.** Domínio/live/ready HTTP200, versão pública **0.3.1**. Candidato continua **0.3.5-dev/schema009**, sem implantação. Nenhuma publicação, chamada paga ou inferência real. Fase3.6 não iniciada.

[Relatório consolidado3.5](docs/RELATORIO_FASE3_5_SOCIAL_SLAX.md) · [Resultados/evidências](docs/phase35-final/TEST_RESULTS.json). As seções abaixo preservam resultados históricos, que não substituem esta validação.

# Atualização Fase 3.5 — pipeline local

Candidato0.3.5-dev/schema009. Novo módulo `production35` isola propostas extrativas, provider Qwen por socket, TTS local, renderização FFmpeg e fila durável, com APIs/RBAC/auditoria e revisão privada. Dois modelos novos armazenam versões e jobs;45 modelos/46 tabelas com Alembic. Nenhum publisher ou fallback pago.

Pipeline validado localmente com mídia sintética original; Qwen real e infraestrutura alvo não homologados por expiração AWS. Modelo de container sem rede/portas e quotas preparado, não iniciado. [Relatório](docs/RELATORIO_FASE3_5_SOCIAL_SLAX.md).

# Estado da arquitetura — Fase 3.4 técnica

Produção0.3.1/schema005; candidato isolado0.3.4-dev/schema008. `app/instagram` contém OAuth seguro e cofre de token, contratos HTTP exclusivamente MockTransport e operações persistentes de Reels simulados. `app/editorial` usa singleton transacional, lease e quota diária para planejamento local sem IA/custos. Nenhum transporte Meta real existe e nenhuma tarefa social publica.

Quatro tabelas novas e agendamento foram validados em PostgreSQL descartável, sem migration produtiva. Interface distingue mocks e bloqueios; APIs mantêm RBAC/CSRF/auditoria. Biblioteca gratuita Fernet/MultiFernet cifra tokens com chave externa. O histórico abaixo é preservado.

[Contratos e limitações Meta](docs/phase34/META_CONTRACTS.md) · [Relatório técnico](docs/RELATORIO_FASE3_4_SOCIAL_SLAX.md).

# Arquitetura

Monólito modular: `backend/app` reúne configuração, persistência, modelos, contratos, segurança,
API e worker; `frontend/src` fornece a aplicação React. Migrações versionadas no Alembic.

## Fluxo

Navegador HTTPS → Nginx existente no host → `127.0.0.1:18120` → web → API.
API e worker acessam apenas o PostgreSQL e Redis exclusivos do projeto na rede Docker privada.
O web também participa de uma rede de borda própria para a publicação da porta em loopback;
API, banco e Redis permanecem exclusivamente na rede interna.
Nenhum banco ou Redis tem porta publicada. A rede é interna; a Fase 1 não acessa APIs externas.

Projeto Compose `slax-social`, volumes e secrets próprios. O Qwen existente é reutilizado por socket Unix privado, sem reiniciar seu processo. A concorrência é controlada para chamadas do Social; outros projetos não são coordenados por ele.

## Segurança

- Sem cadastro público: código aleatório de primeiro acesso, invalidado logicamente após criação do administrador.
- Bootstrap serializado por lock de linha no PostgreSQL; sem usuário/senha padrão.
- Role da aplicação PostgreSQL sem superusuário, criação de bancos ou roles; administrador separado.
- Bootstrap armazenado no servidor somente por SHA-256.
- Hash Argon2 e tokens de sessão de 384 bits, armazenados apenas por SHA-256.
- Sessões de 12 horas, revogação ao sair e ao trocar senha; cookie seguro em produção.
- Escritas exigem Origin exato e cabeçalho próprio; nenhum CORS público.
- Rate limit de acesso por IP e conta em Redis; falha do Redis bloqueia novas autenticações.
- Nginx do host sobrescreve os cabeçalhos de proxy; API não é exposta no host.
- RBAC no servidor: leitor consulta; editor cria/edita/encaminha; administrador decide e gerencia equipe.
- Fontes aceitam somente HTTP(S); URLs são armazenadas, não consultadas pelo servidor nesta fase.
- Aprovação com fontes e atestado humano; conteúdo sensível exige a mesma decisão explícita de administrador.
- Edições invalidam a verificação; versão e lock de linha impedem decisões com estado desatualizado.
- Auditoria transacional, sem senhas, tokens ou conteúdo completo. Não é armazenamento WORM.
- Containers da aplicação sem root, filesystem somente leitura, limites de CPU/RAM/PIDs e logs rotacionados.

## Limites e escopo

Limites somados dos serviços permanentes na Fase 3: aproximadamente 2,88 GiB de RAM e 4,15 vCPU;
migração temporária limitada a 256 MiB. Uso real deve ser medido após implantação.
Builds também precisam de controle de concorrência, pois o host é compartilhado.

Sem agendamentos de publicação, OAuth social, analytics externos ou operações pagas. Renderização local adicionada na Fase 3.
Celery Beat agenda coleta RSS e manutenção limitada dos temporários do estúdio. Worker executa diagnóstico, coleta e análise Qwen; não existem tarefas de publicação nesta versão.
`autonomous=false` e provedores pagos bloqueados no contrato público.

Armazenamento atual: volume local de mídia, API somente leitura e worker de vídeo com escrita; não há bucket contratado.
Redis usa AOF e `noeviction` para não remover contadores de segurança silenciosamente.
Backups PostgreSQL devem ser exportados para destino independente na implantação operacional futura.

## Fase 2 — inteligência

`app/intelligence/` separa modelos, fetch HTTPS, parser RSS/Atom, agrupamento, verificação,
cliente Qwen, tarefas e rotas. Migração `002_intelligence` é aditiva: seis novas tabelas,
sem alteração ou remoção das tabelas da Fase 1. As fontes iniciais são cadastradas pela migração;
nenhuma notícia sintética é inserida por ela.

Coleta: Celery Beat → Redis → worker (concorrência 1) → RSS HTTPS públicos.
Somente o worker recebe rede de saída `research`; API/banco/Redis continuam na rede privada.
O fetch fixa o IP público validado na conexão TLS e mantém SNI/validação de certificado.
Não usa proxy do ambiente, não segue redirecionamento entre hosts e bloqueia endereços
privados, loopback, link-local e o serviço de metadados EC2. XML usa defusedxml.

Qwen: worker → volume de socket Unix somente leitura → `qwen-bridge` → serviço existente
em `127.0.0.1:8080`. A ponte roda sem root, sem capabilities e com filesystem somente leitura.
Usa `network_mode: host` somente para alcançar o loopback do host; não abre TCP e só aceita
GET health/models e POST chat/completions no socket privado. Banco/secrets não são montados na ponte.
O modelo permanece no mesmo processo; seu consumo não é limitado pelo cgroup do worker.

Locks Redis impedem coleta e inferência Social concorrentes. Limites por hora/dia, contexto,
saída, timeout, cache de análise e guarda de carga/memória limitam novos trabalhos. Estes
controles não coordenam chamadas ao Qwen feitas por outros projetos.

Evidências são trechos RSS com hash, URLs, grupo editorial e datas. Não há download automático
dos artigos completos. Títulos semelhantes são agrupados; cópias exatas não contam duas vezes
como grupos independentes. Pontuação editorial explicável não representa popularidade.
A verificação automática nunca produz o estado confirmado. Revisão humana registra IDs e hash
do conjunto; novas evidências invalidam a revisão atual, preservando seu histórico.
A saída Qwen é validada como JSON e seus IDs devem pertencer aos trechos enviados; isso não
prova correção semântica. Não há ferramentas ou ações concedidas ao modelo.

Conversão gera rascunho de risco sensível na estrutura existente de pautas. Nem a verificação
humana do radar nem o resultado de IA atribuem aprovação à pauta. O fluxo da Fase 1 permanece obrigatório.

## Fase 3 — estúdio

`app/studio/` contém contratos, modelos, serviços, Qwen, render e rotas. A migração 003 adiciona quatro tabelas sem substituir as anteriores. Roteiros e artefatos são versionados; aprovação pertence à versão atual e é invalidada por edição.

Qwen gera somente dados validados; referência temporal e trechos RSS não confiáveis entram no prompt. Diagnóstico de erro preserva apenas regras e métricas, sem resposta bruta. Roteiro estruturalmente válido continua sujeito a erro factual e revisão.

API enfileira roteiro em `slax-social` e mídia em `slax-video`. `video-worker` usa concorrência 1, CPU 1, RAM 1 GiB, FFmpeg/eSpeak/fontes locais; composição original 1080×1920 e trilha tonal própria opcional. Lock Redis compartilhado impede sobreposição entre inferência e render do Social.

Volume `media_data`: API somente leitura; worker de vídeo leitura/escrita. `artifacts/` contém arquivos protegidos; `tmp/` recebe intermediários. Quota 2 GiB e temporários inativos após 72 h; artefatos aprovados não são removidos. Downloads exigem autenticação e suportam Range. Nenhuma publicação é implementada.

Nginx do container web usa resolver Docker dinâmico (127.0.0.11) para não manter IP antigo da API após recriação. Não exige alteração do Nginx compartilhado. Scheduler usa heartbeat de tick próprio.

Validação técnica real concluída; exemplo aguardando revisão humana. Detalhes e limitações: `docs/RELATORIO_FINAL_FASE3.md`.

## Fase 3.1 — preparação local, não implantada

`app/audiovisual/` acrescenta NewsIntelligence, ScriptEngine, VisualEngine, VoiceEngine, VideoEngine e QualityControl. Reutiliza radar/roteiro/fontes e separa planejamento da execução de mídia. Provedores compartilham contratos Pydantic; descritores externos são bloqueados e apenas mocks executam. Nenhuma credencial é lida pelo novo motor.

Planos imutáveis, runs e eventos de consumo usam três tabelas da migração aditiva 004. A task simulada reutiliza `slax-social`; tem idempotência, erros sanitizados, retries limitados e expiração de órfãos sem excluir registros. Saída é JSON de planejamento, não arquivo audiovisual.

O novo painel de cenas se integra ao estúdio preservando players e revisão existentes. O compositor é especificação declarativa para FFmpeg: execução de cortes/movimentos/legendas e integrações reais ficam para a Fase 3.2. A pré-checagem bloqueia falta de mídia pertinente, direitos e medidas reais; não concede aprovação.

Seleção: manter o primeiro lugar do ranking editorial e alternar categorias nas posições seguintes, sem suprimir política nem mudar a nota. Dashboard/radar/estúdio solicitam a mesma ordenação. Categorias automáticas são recalculadas a partir dos trechos dentro da janela de 600 assuntos recentes da região, sem reescrever histórico. Não são métricas de viralização.

A EC2 permanece na versão anterior. Mais detalhes: `docs/RELATORIO_FASE3_1.md`.

## Consolidação técnica3.5 — painel e evidência

`platform.editorial` agrega radar, roteiro, jobs legados/profissionais/3.5, direitos e custos. `platform.rights` vincula revisão humana à identidade da mídia, prova física, redes e usos; alterações, expiração e revogação invalidam a autorização. A origem permanece independente da licença. Estado do arquivo usa JSON existente; decisões usam Audit. Não há migration adicional do painel. Tabelas009 continuam `av35_script_versions` e `av35_demo_jobs`. Contratos OAuth/Reels e broker são simulados quando indicado; não representam produção. Ver inventários OpenAPI/tabelas e limites no relatório consolidado.


## Contas e ambientes — 18/11/2026

Autenticação central e associações em seis tabelas account18; roteamento server-side por sessão para bancos, Redis, armazenamento e cofres próprios. Espaços privados sem convites; espaços compartilhados com proprietário, administrador, editor e leitor. API/domínio comuns, workers estáticos por ambiente e dispatcher Celery por broker. Consulte o relatório de contas para decisões, testes e limitações.

[Relatório e evidências](RELATORIO_CONTAS_COMPARTILHAMENTO_2026-11-18.md).


## Evolução profissional — 18/11/2026 (estado mais recente)

O candidato local 0.5.0-dev adiciona o domínio editorialpro ao mesmo backend, radar e estúdio. Dez tabelas aditivas em 019; sessão accounts18 determina banco/cache/mídia/segredos por ambiente. Jobs usam Celery existente, leases, idempotência de banco e locks Redis/arquivo por módulo e ambiente; isso não garante concorrência global de todos os motores. Cliente YouTube somente de leitura, gate de métricas derivadas, ASR offline preparado e direitos por hash/plataforma/validade. Políticas automatizam apenas pesquisa RSS. Código bloqueado em produção. Não há novo aplicativo independente.

[Relatório e evidências](RELATORIO_EVOLUCAO_PROFISSIONAL_SOCIAL_SLAX.md) · [Plano futuro](docs/pro-evolution/DEPLOYMENT_PLAN.md).


## Release produtivo 0.5.0 — 18/11/2026

Release 0.5.0 em produção; schema019 nos três bancos. Gate PRO_PRODUCTION_AUTHORIZED exige liberação específica além da feature, preservando ENVIRONMENT=production. Contexto accounts18, direitos e autorizações externas permanecem independentes. Arte do ecossistema é asset local do login, não integração com plataformas.

[Relatório vigente](RELATORIO_IMPLANTACAO_0_5_0_SOCIAL_SLAX.md) · [Rollback](docs/deploy050/ROLLBACK.md).

## Editor conversacional — 0.5.1 (20/11/2026)

`app.editorchat` é uma API síncrona autenticada, com duas tabelas por banco de ambiente: `editor_conversations` e `editor_turns` (migration 020). Sessões/workspaces existentes selecionam a base; permissões e auditoria foram reutilizadas. Propostas são separadas do conteúdo salvo; confirmação explícita, controle de versão e fingerprint da pauta impedem sobrescrita silenciosa. Aplicação à pauta volta a rascunho e exige revisão.

Qwen opcional via bridge/socket existente; autorização `EDITOR_CHAT_QWEN_AUTHORIZED`, lock no Redis raiz comum aos ambientes, guard de recursos, timeout 75 s, contexto limitado e JSON com campos alterados. O Redis global não recebe textos/históricos. Modo local não generativo e edição manual disponíveis. Não existe ligação que publique ou renderize automaticamente. Veja `RELATORIO_EDITOR_CONVERSACIONAL_0_5_1.md`.
