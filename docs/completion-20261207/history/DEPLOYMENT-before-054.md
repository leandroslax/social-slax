# Produção Ohio — instalação nova publicada em 02/12/2026

**Publicado em https://social.slax.com.br: versão 0.5.3, schema 020/80 tabelas, sete serviços saudáveis.** Instalação nova na EC2 `i-0da0c10d608a75241`, perfil `kali-ohio`, região `us-east-2`. Dados e contas da EC2 antiga não recuperados. Primeiro acesso para criar o administrador; código em arquivo local privado.

Qwen/OpenCode, APIs pagas e publicação social permanecem desativados. Ambientes privados/compartilhados antigos não foram reprovisionados (`ACCOUNTS_ENABLED=false`); criar usuários em Equipe não cria ambientes independentes. Backups e restauração do banco novo, HTTPS e navegador desktop/mobile validados. Login autenticado depende do primeiro acesso pelo usuário.

[Relatório da implantação e pendências](RELATORIO_IMPLANTACAO_KALI_OHIO_2026-12-02.md) · [Evidências](docs/deploy-ohio/PRODUCTION_EVIDENCE.json).

As seções abaixo preservam histórico de versões anteriores; não usar seus comandos como configuração canônica da instalação Ohio, cujo arquivo é `/opt/slax-social/compose.ohio.json`.

---

# Implantação na nova EC2 Ohio — 02/12/2026

Preparação autorizada no perfil `kali-ohio`, EC2 `i-0da0c10d608a75241`, IP observado `18.191.27.52`. Fonte local candidata `0.5.3` copiada com 281 hashes verificados; imagens API, Studio e Web construídas na EC2. Não aplicar o Compose histórico abaixo diretamente: ele referencia imagens 0.3.1 e não reproduz os ambientes privados atuais.

A migração completa está autorizada. DNS já aponta para a nova EC2 e HTTPS está validado, com 503 de manutenção. A liberação aguarda renovação de `slaxai` para trazer as contas e dados atuais. Sem credenciais copiadas, inferência, publicação ou mudança no monitoramento existente. [Estado da preparação](docs/deploy-ohio/STATUS.md).

---

# Fase3.6, etapa4 — NO-GO; plano futuro, não executar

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


Nenhuma implantação autorizada/executada nesta etapa. Produção0.3.1/005 preservada. A regressão e os ensaios sintéticos não homologam a imagem final, o rollback0.3.1↔009 ou as integrações reais. **Não executar os comandos históricos abaixo como parte desta entrega.**

[Plano vigente de backup, restauração, deploy, interrupção e rollback](RELATORIO_FASE3_6_SOCIAL_SLAX.md). Antes de eventual mudança: fechar gates, fixar imagens/revisão-alvo, provar restore/compatibilidade em isolamento e obter autorização específica. Não contornar guards por ENVIRONMENT=test/development. Não rodar migrator antigo contra009, downgrade, prune ou restore automático sobre produção. Nginx/Qwen/OpenJarvis e projetos terceiros permanecem fora da troca.

## Fase 3.5 — validação e entrega consolidada, 06/11/2026

**Validação local aprovada; homologação integral pendente.** Backend: **272 aprovados, zero ignorados**, incluindo MP4/MOV sintéticos reais; cinco fluxos Playwright desktop/mobile, build e Ruff aprovados. Nova demo15 renderizada e deixada em revisão; demos15/30/45/60 verificadas por hash e decode integral. SQLite descartável008→009 preservou dados e não apresentou drift.

AWS `slaxai` expirada; Docker local inativo e servidor PostgreSQL indisponível. **PostgreSQL descartável, containers/recursos internos da EC2 e sincronização remota não validados nesta rodada.** Domínio/live/ready HTTP200, versão pública **0.3.1**. Candidato continua **0.3.5-dev/schema009**, sem implantação. Nenhuma publicação, chamada paga ou inferência real. Fase3.6 não iniciada.

[Relatório consolidado3.5](docs/RELATORIO_FASE3_5_SOCIAL_SLAX.md) · [Resultados/evidências](docs/phase35-final/TEST_RESULTS.json). As seções abaixo preservam resultados históricos, que não substituem esta validação.

# Fase 3.5 — candidato exclusivamente local

Não implantar agora.0.3.5-dev/schema009 foi validado em SQLite privado/descartável e demos locais. Produção permanece0.3.1. `deploy/phase35-isolated.compose.yaml` é uma proposta de runner sem rede/portas,1CPU/1536MiB, não um serviço a adicionar ao compose produtivo. Apenas validação de configuração executada.

Mantenha `AV35_ENABLED=false` no ambiente publicado; o módulo bloqueia execução em `ENVIRONMENT=production`. Sem autoativação de Qwen, APIs pagas ou publicação. FFprobe educativo baixado no Mac não deve ser levado à produção; reutilizar ferramentas Linux existentes após verificação. Migration009 e broker precisam de ensaio PostgreSQL isolado, backup/restauração e autorização específica antes de qualquer implantação.

[Relatório e comandos de demonstração](docs/RELATORIO_FASE3_5_SOCIAL_SLAX.md).

# Fase 3.4 — nenhuma implantação produtiva

Somente workspace `/opt/slax-social/private/development/phase34/workspace`. Ferramentas temporárias sem rede/portas em `deploy/phase34-analysis.compose.yaml`, com1CPU/1536MiB. PostgreSQL descartável sem rede/volume persistente,0,25CPU/256MiB, serviu apenas para migrations/concorrrência sintéticas. Nenhum banco ou serviço existente foi reiniciado.

Candidato0.3.4-dev/schema008; produção permanece0.3.1/schema005. Mantenha `INSTAGRAM_MODE=disabled` e `EDITORIAL_PLANNER_ENABLED=false` em produção; o código também bloqueia mocks em `ENVIRONMENT=production`. Não existe flag para transporte real. Mídia HTTPS, contratos vigentes e homologação externa continuam pendentes.

Não executar os exemplos históricos abaixo para esta etapa. [Relatório técnico, plano de implantação/rollback e gates](docs/RELATORIO_FASE3_4_SOCIAL_SLAX.md). Fase3.5 aguarda autorização.

# Implantação — social.slax.com.br

## Release atual — 0.3.1

Implantada em 05/11/2026; schema `005_editorial`, oito serviços saudáveis. [Relatório e rollback](docs/RELATORIO_IMPLANTACAO_0_3_1.md). `compose.yaml` é a configuração canônica e aponta para imagens 0.3.1; flags editoriais Qwen explicitamente desativadas. Segredos, volumes, Nginx e portas existentes foram preservados.

Os passos de inicialização abaixo destinam-se a instalações novas. A manutenção do ambiente existente utiliza o Compose e os segredos atuais, com backup fresco antes de alterações.


Destino autorizado: EC2 `i-0dce308878f46f79d`, região `us-east-1`, diretório exclusivo `/opt/slax-social`.
Não reutilizar `/opt/slax-ai-social`: contém assets de outro serviço.

## Pré-condições

Confirmar disponibilidade de RAM, disco, porta 18120 e ausência de conflito no domínio/rede Docker.
Não parar containers de outros projetos. Docker local não está em execução no Mac;
validação de containers ocorrerá na EC2. Usar perfil AWS `slaxai` via SSM, sem copiar credenciais.

## Serviços isolados

```sh
cd /opt/slax-social
python3 scripts/init-secrets.py
# A pasta permanece restrita ao proprietário. Os arquivos precisam ser legíveis pelo UID 10001 no container.
chmod 700 secrets
chmod 444 secrets/postgres_password secrets/app_password secrets/bootstrap_token
docker compose config --quiet
DOCKER_BUILDKIT=0 docker build --memory 768m --cpu-quota 100000 --cpu-period 100000 -t slax-social-api:0.2.0 backend
DOCKER_BUILDKIT=0 docker build --memory 768m --cpu-quota 100000 --cpu-period 100000 -t slax-social-web:0.2.0 frontend
docker compose up -d
docker compose ps -a
curl --fail http://127.0.0.1:18120/api/health/ready
```

Compose V2/BuildKit pode não respeitar `--memory`; para host compartilhado, preferir build clássico
com `DOCKER_BUILDKIT=0` e limites explícitos de memória/CPU. Nunca rodar `docker system prune`,
`docker compose down -v` ou migrações em bancos existentes.

Secrets são arquivos fora do Git, não variáveis retornadas por `docker inspect`. O diretório 0700
protege no host os arquivos 0444 necessários aos mounts dos containers não root. Não imprimir seu conteúdo.
O código inicial deve ser entregue ao usuário por arquivo privado; somente seu hash SHA-256 vai para a EC2; a senha será escolhida na interface.

## Domínio e HTTPS — alteração sensível

O arquivo revisável `deploy/social.slax.com.br.conf` usa o Nginx existente e a porta 18120.
Antes de instalá-lo: obter autorização específica para adicionar o virtual host e recarregar
o Nginx compartilhado, conforme regra do projeto. Reload é gracioso; não executar restart.

Procedimento preparado: instalar primeiro `deploy/social.slax.com.br.http.conf`, validar e
recarregar o Nginx. Emitir certificado gratuito usando o webroot `/var/www/slax-social-acme`
e a conta ACME já existente. Instalar a configuração HTTPS final, validar e recarregar novamente.
Preservar os hooks de renovação existentes. Não parar Nginx para usar modo standalone.

Antes de cada reload: `nginx -t`; após: conferir domínios existentes e saúde dos containers.
Não alterar certificados, virtual hosts, portas ou upstreams dos outros serviços.

## Verificação e backup

Verificar PostgreSQL/Alembic, Redis, execução real de `slax.health`, cookies, primeiro acesso e
saúde antes/depois. A suíte local usa SQLite: não substitui a validação PostgreSQL na EC2.

`sh scripts/backup.sh` cria dump PostgreSQL com índice legível. Para testar restauração,
criar banco temporário no PostgreSQL exclusivo do Social e usar `pg_restore --exit-on-error`.
A restauração inicial foi validada em `slax_social_restorecheck_20261104`, preservado.
Só remover esse banco de teste com autorização; não apagar bancos automaticamente.
Backup local não protege contra perda da EC2/EBS. Cópia externa/retention e automação requerem etapa posterior.

## Recuperação

Conservar release e configuração anteriores antes de uma atualização. Em caso de falha,
reverter apenas a imagem/configuração deste projeto; não executar downgrade destrutivo.
Antes de migrações futuras, gerar backup e validar restauração em ambiente separado.

## Estado em 2026-11-04

Implantação concluída em HTTPS, certificado válido até 2027-02-02. Cinco serviços saudáveis,
migração 001_foundation concluída. Primeiro acesso pendente do usuário; código privado no Mac
em `private/primeiro-acesso.txt`. Não há senha padrão ou conta de demonstração em produção.
O usuário autorizou explicitamente os dois reloads graciosos do Nginx. Backup inicial e teste
de restauração executados; a cópia externa e a rotina automática de backup permanecem futuras.

## Atualização Fase 2

Tags: `slax-social-api:0.2.0` e `slax-social-web:0.2.0`. Conservar imagens 0.1.0 e o archive
de código `private/releases/before-phase2-20261104.tar.gz` para recuperação. Backup anterior:
`private/backups/slax-social-20261104T200126Z.dump`.

Aplicar migração com `docker compose run --rm --no-deps migrate`; ela só adiciona tabelas.
Atualizar somente API, worker, web e novos serviços qwen-bridge/scheduler. Não recriar db/redis.
Nginx, certificados e processo Qwen não precisam de alteração ou reload nesta fase.

A ponte usa o volume `qwen_socket`, inicializado com diretório UID 10001 pelo Dockerfile.
Não montar este socket em outros projetos. Não publicar sua ponte em TCP e não instalar outro modelo.
O scheduler agenda apenas coleta RSS, a cada 14400 segundos; não existe tarefa de publicação.
Uma reinicialização do scheduler reinicia esse intervalo, pois seu arquivo de agenda é temporário.

Verificar `python - < scripts/verify-phase2.py` dentro do container API: usa transação PostgreSQL
externa com savepoints e rollback final. Não persiste sessões/pautas/aprovações de teste nem envia jobs.
Não executar `scripts/serve-test.py` em produção: ele contém fixtures explicitamente sintéticas.
Gerar novo backup após migração/coleta e validar em outro banco antes de considerar a cópia operacional.
Backup externo e política de retenção continuam pendentes; não há exclusão automática de registros.


## Fase 3 — operação atual

Tags 0.3.0: API, web e studio. A imagem studio acrescenta FFmpeg/eSpeak/fontes dentro do container; não instala ferramentas/modelos no host. Migração 003_studio aditiva; manter schema e dados ao reverter código. Não executar downgrade nem remover volumes.

Construir imagens sequencialmente com CPU/memória limitadas; atualizar apenas serviços próprios do Social. Não recriar PostgreSQL/Redis, Nginx do host ou Qwen existente. O web resolve dinamicamente o nome da API no DNS Docker; não é necessário reload do Nginx compartilhado após recriar API.

`scripts/backup-verify-phase3.sh` cria dump e arquivo das mídias e os restaura em novos banco/volume isolados. `scripts/verify-phase3-recovery.py` confere APIs com rollback e todos os hashes das mídias. Bancos e volumes do teste são preservados; o script não apaga dados e não substitui produção. Execute apenas em janela controlada e acompanhe recursos.

`scripts/verify-phase3-infra.py` compara IDs, nomes e início dos 23 containers da baseline; nunca imprime ambientes de containers. `scripts/verify-real-media.py`, executado dentro do video-worker com IDs de jobs, confere codecs, áudio, legendas e integridade sem nova inferência.

Scripts de navegador em `frontend/validate-*.mjs` exigem sessão temporária privada em `private/phase3-browser-session.json`; não registrar seu conteúdo ou usar credenciais em argumentos/logs. Não há senha de teste fixa em produção. A sessão de validação expira; sessões do usuário não são alteradas.

Capturas e exemplos privados permanecem no Mac; código e documentação textual são conferidos por SHA-256 na EC2. Backups e volume de mídia permanecem na EC2 e não são servidos publicamente. Cópia externa de backup segue pendente.

Consultar `docs/RELATORIO_FINAL_FASE3.md` e `docs/EVIDENCIAS_FASE3.json` para os backups, resultados e status de revisão atuais.

## Fase 3.1 — preparada no workspace, sem implantação

O código local inclui a migração 004_audiovisual; ela ainda não foi aplicada na EC2. Nenhuma imagem/serviço do host foi atualizado nesta etapa. Não copiar fixtures nem `serve-test.py` para execução em produção.

Antes de implantar futuramente: backup de banco/mídias e rollback de código, teste PostgreSQL, migração aditiva 004 e atualização apenas dos serviços próprios. O novo frontend usa `/api/audiovisual`; não atualizar frontend antes de API/schema compatíveis. Manter banco, Redis, Nginx do host, modelo Qwen e outros projetos preservados.

`deploy/audiovisual.env.example` contém descritores e limites, sem credenciais. Preços de exemplo estão comentados e não são cotações. Nenhuma variável desse arquivo habilita chamadas reais na Fase 3.1. A Fase 3.2 deverá implementar SDK/auth, reserva de orçamento concorrente e ingestão segura antes de permitir consumo.

Validação da migração local: `.venv/bin/python scripts/verify-phase31-migration.py`. O script cria SQLite descartável, preserva fixtures e não toca a EC2. `scripts/verify-db.py` aceita schema 003 ou 004 e exige as três tabelas adicionais quando 004 estiver aplicado; validação PostgreSQL da nova etapa está pendente.

Relatório e critérios: `docs/RELATORIO_FASE3_1.md`. A migração de produção e a integração real serão tratadas na etapa autorizada seguinte.

## Gate de entrega3.5 e rollback

Entrega atual exclusivamente local. Antes de implantação: autenticação AWS, inventário somente de leitura, comparação de hashes, PostgreSQL descartável/concorrência, backup fresco e teste de restauração isolado. Nenhuma dessas pendências remotas foi considerada resolvida. Manter `PRO_PAID_ENABLED=false`, Qwen real desautorizado, Instagram/publicação desabilitados e motor3.5 bloqueado em produção. O código exige ambiente isolado; não transformar a demo em serviço produtivo por alteração de flag.

Rollback futuro deve usar imagens/configuração previamente registradas, preservar mídias e tabelas aditivas e não executar downgrade destrutivo. A versão anterior não aplica todos os vínculos de direitos novos: manter publicação bloqueada durante qualquer retorno. Plano completo no relatório consolidado; rollback/restauração atuais não foram executados nesta rodada.


## Deploy de contas — 18/11/2026

Produção 0.4.4-rc1, migration aditiva 018 e web 0.4.4-rc1-accounts4. Backups e configuração operacional estão em /opt/slax-social/private/accounts18-20261118. Somente API/web originais foram recriados; nove serviços novos definitivos atendem dois ambientes adicionais. Rollback para API/web 0.4.3-rc2 foi exercitado. Não aplicar o compose.yaml local histórico sobre a EC2. Incluir bancos/volumes novos na política de backup periódico.

[Relatório e evidências](RELATORIO_CONTAS_COMPARTILHAMENTO_2026-11-18.md).


## Evolução profissional — 18/11/2026 (estado mais recente)

Produção observada continua em 0.4.4-rc1/schema018. O candidato 0.5.0-dev/schema019 não foi implantado. A auditoria preservou IDs/início dos 93 containers anteriores, Nginx e fonte ativa. Sete containers adicionais isolados foram parados ao final, com artefatos preservados. Migration e restore foram executados somente em bancos sintéticos. Antes de qualquer deploy, resolver storage/proxy, homologar imagem final e backup de todos os ambientes; não usar o Compose histórico nem contornar gates de ambiente.

[Relatório e evidências](RELATORIO_EVOLUCAO_PROFISSIONAL_SOCIAL_SLAX.md) · [Plano futuro](docs/pro-evolution/DEPLOYMENT_PLAN.md).


## Release produtivo 0.5.0 — 18/11/2026

Release 0.5.0 implantado após backups restaurados e canário. Cinco componentes originais e seis workers/schedulers de ambientes adicionais atualizados; dependências preservadas. Mount de mídia original passou a escrita; somente rotas específicas de upload receberam limites maiores nos Nginx. Staging da API de 32 MiB ainda limita uploads grandes. Rollback preserva schema019 e exige drenagem de novas tarefas.

[Relatório vigente](RELATORIO_IMPLANTACAO_0_5_0_SOCIAL_SLAX.md) · [Rollback](docs/deploy050/ROLLBACK.md).

## Release 0.5.1 — implantado em 20/11/2026

Somente API e web foram recriados; workers/schedulers seguem 0.5.0 e o bridge existente 0.4.3-rc2. Migration aditiva 020 nos três bancos após restauração de clones. Compose produtivo derivado da configuração resolvida existente; não aplicar o compose histórico local. Nova montagem readonly do socket Qwen na API e flag `EDITOR_CHAT_QWEN_AUTHORIZED=true`. Timeout ampliado apenas para a rota de mensagens do editor no web e virtual host Social, com nginx -t/reload gracioso.

Backups e compose anterior em `/opt/slax-social/private/editorchat-20261120/backup`. Rollback mantém schema 020, restaura compose/virtual host e recria somente API/web em 0.5.0. Não executar downgrade nem restaurar backup sobre novos dados sem análise/autorização. Restauração de banco e mídias testada; rollback produtivo não precisou ser disparado.

Qwen iniciado com override temporário em `/run/systemd/system/qwen-server.service.d/90-social-editorchat.conf`: 20 GiB, 2 CPUs, 2 threads, paralelo 1, sem warmup, modelo existente. Isso expira no reboot. Planejar configuração persistente somente após avaliação do uso compartilhado. Relatório 0.5.1 e `docs/editorchat/` documentam evidências e limitações.
