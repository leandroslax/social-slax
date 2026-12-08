# Social SLAX — produção na EC2 kali-ohio

**Publicado em https://social.slax.com.br: versão 0.5.3, schema 020/80 tabelas, sete serviços saudáveis.** Instalação nova na EC2 `i-0da0c10d608a75241`, perfil `kali-ohio`, região `us-east-2`. Dados e contas da EC2 antiga não recuperados. Primeiro acesso para criar o administrador; código em arquivo local privado.

Qwen/OpenCode, APIs pagas e publicação social permanecem desativados. Ambientes privados/compartilhados antigos não foram reprovisionados (`ACCOUNTS_ENABLED=false`); criar usuários em Equipe não cria ambientes independentes. Backups e restauração do banco novo, HTTPS e navegador desktop/mobile validados. Login autenticado depende do primeiro acesso pelo usuário.

[Relatório da implantação e pendências](RELATORIO_IMPLANTACAO_KALI_OHIO_2026-12-02.md) · [Evidências](docs/deploy-ohio/PRODUCTION_EVIDENCE.json).

As seções abaixo preservam histórico de versões anteriores; não usar seus comandos como configuração canônica da instalação Ohio, cujo arquivo é `/opt/slax-social/compose.ohio.json`.

---

# Social SLAX / R4DAR

Plataforma editorial para descobrir notícias, registrar fontes, preparar pautas e vídeos, revisar direitos e organizar o trabalho de uma equipe.

**Consolidação: 20/11/2026 — fuso `America/Sao_Paulo`.** API e interface produtivas em **0.5.1**, com **Editor de conteúdo** para conversar sobre pautas e textos. O Qwen existente foi iniciado de forma controlada, autorizado pelo usuário, e validado pelo domínio público. Histórico, comparação e aplicação explícita como rascunho estão disponíveis. Publicação e APIs pagas permanecem desabilitadas.

**Nova entrega:** [relatório 0.5.1](RELATORIO_EDITOR_CONVERSACIONAL_0_5_1.md) · [como conversar e aplicar ajustes, com prints](docs/editorchat/COMO_USAR.md).

**Acesso:** [social.slax.com.br](https://social.slax.com.br).

## 1. Estado atual

| Item | Último estado validado |
|---|---|
| API produtiva | `0.5.1` |
| Imagem web | `slax-social-web:0.5.1` |
| Migration produtiva | `020_editor_conversations`, nos três bancos editoriais; 80 tabelas em cada |
| Release implantado | `0.5.1`; publicação e chamadas pagas desabilitadas |
| Banco original | 80 tabelas; um usuário de negócio e uma pauta aprovada preservados; 707 artigos no backup de 20/11 |
| Identidades e ambientes | Duas identidades; dois ambientes privados e um compartilhado |
| Conta Raphael | `raphasou.vieira@gmail.com`, ambiente privado e senha preservada |
| Site e API | Site, `live` e `ready` com HTTP 200 na última validação |
| Publicação externa | Desabilitada; fluxos de redes permanecem simulados/preparados |
| Provedores pagos | Não ativados nesta entrega |
| Qwen | Ativo, HTTP 200; conversa pública testada em 16,027 s; limites temporários 20 GiB/2 CPUs |
| Infraestrutura nesta evolução | Somente API/web recriados na 0.5.1; 107/109 containers originais preservados; oito serviços históricos healthy |

A autenticação, o isolamento e a administração compartilhada estão implantados. Isso não equivale à homologação de conexão ou publicação real no Instagram, YouTube ou nas demais redes.

O [README anterior](README_HISTORICO_ATE_2026-11-18.md) foi preservado integralmente. Declarações antigas como “produção 0.3.1”, “Fase 4 não iniciada” ou “não implantado” devem ser lidas no contexto das respectivas datas. Para operação atual, utilizar esta consolidação e as evidências mais recentes.

## 2. Funcionalidades e alcance

| Área | Implementação existente | Alcance da validação |
|---|---|---|
| Fundação | Dashboard, sessões, perfis, configurações, equipe, pautas e auditoria | Implantada; regressões locais e validação autenticada em produção |
| Editor de conteúdo | Conversas por ambiente, Qwen/local, comparação, versões e confirmação para aplicar | 477 testes backend e 14 Playwright; Qwen e interface validados em produção. Texto/pauta, sem edição direta de MP4 |
| Radar de notícias | RSS, coleta periódica, deduplicação, recorrência, prioridade editorial e filtros | Coleta real em fases anteriores; dados preservados na implantação atual |
| Evidências | Fonte, URL, data, comparação e registro de verificação humana | APIs e regras testadas; classificação automática não garante veracidade |
| Roteiros | Versões, tons editoriais, fontes, separação de afirmações e revisão | Contratos/providers e fluxos simulados testados; Qwen real depende de autorização e disponibilidade |
| Estúdio | Planejamento de cenas, templates, versões, TTS preparado, legendas, prévia e revisão | Demonstrações reais/sintéticas históricas e testes documentados; qualidade profissional e fornecedores reais têm pendências |
| Composição audiovisual | FFmpeg, vídeo vertical, H.264/AAC e legendas SRT/ASS | Artefatos sintéticos reais em homologações anteriores; não houve novo render na entrega de contas |
| Fila editorial | Agendamento, estados, pausa, cancelamento, idempotência e recuperação | Testes locais e ensaios PostgreSQL/Redis/Celery isolados |
| Upload e direitos | MP4/MOV, origem, titularidade, evidências, prazo, plataformas e revisão | Regras e contratos testados; limites específicos do proxy ajustados; uploads grandes e staging ainda exigem homologação |
| Recompartilhamento | Adaptação 9:16, marca R4DAR, créditos, prévia, aprovação e exportação | Código implantado na 4.8; exportar não publica |
| Radar viral | Cadastro manual/mock, métricas disponíveis, análise heurística e recomendações | Sem varredura ao vivo de redes nem scraping não autorizado |
| Instagram e demais redes | Adaptadores, estados, OAuth/contratos simulados, permissões, recibos e reconciliação | Integração oficial real e publicação continuam pendentes |
| Custos | Estimativas, limites, autorização e registro de execução | Zero chamadas pagas na última entrega; valores estimados não são despesas efetivas |
| Contas e equipes | Ambientes privados, espaço compartilhado, convites, perfis e revogação | Implantado; isolamento físico e três colaboradores com conexão sintética testados |

Recursos presentes no código podem estar bloqueados por configuração, direitos, ausência de credenciais ou aprovação. A interface deve distinguir esses estados de uma operação real concluída.

## 3. Contas privadas e compartilhamento

### Login atual

Raphael Vieira entra com **`raphasou.vieira@gmail.com`**. A alteração substituiu `raphasou@gmail.com`, preservando o hash da senha, a identidade, o ambiente e as permissões. O login novo respondeu HTTP 200 com a mesma senha; o antigo respondeu HTTP 401. Nenhuma senha deve ser incluída na documentação.

O proprietário original conserva sua conta e seu ambiente privado. Não houve cópia dos conteúdos privados entre as pessoas.

### Como administrar uma única rede com duas ou mais pessoas

1. O proprietário entra com seu próprio login e seleciona **Redes compartilhadas** no menu lateral.
2. Em **Equipe e acessos**, informa o e-mail de uma pessoa previamente cadastrada e escolhe o perfil.
3. A pessoa acessa sua conta, abre o convite e aceita.
4. Ela seleciona **Redes compartilhadas** para trabalhar no mesmo espaço.
5. O proprietário pode alterar o perfil ou revogar o acesso sem remover a conta ou o ambiente privado do colaborador.

Os convites aparecem no aplicativo, expiram em sete dias e não disparam e-mail. Conceder acesso ao espaço compartilha seus conteúdos, arquivos e conexões com os integrantes autorizados. Os ambientes privados continuam separados.

| Perfil | Responsabilidade |
|---|---|
| Proprietário | Concede e revoga acessos no espaço compartilhado |
| Administrador | Exerce os poderes editoriais e de administração de conexões existentes, sujeitos aos bloqueios de integração |
| Editor | Prepara conteúdos conforme as permissões do módulo |
| Leitor | Consulta os recursos permitidos |

O espaço compartilhado foi criado inicialmente apenas com o proprietário, sem inclusão automática do Raphael. Esse é o estado registrado na implantação; convites e alterações posteriores devem ser consultados no painel.

O mecanismo admite múltiplos integrantes; não há compartilhamento de senha. Criar uma nova conta privada ainda requer provisionamento operacional. Convite não cria uma identidade nem um banco novo. Nenhuma conexão privada existente foi transferida automaticamente para o espaço compartilhado.

A colaboração de três pessoas foi validada sobre **um registro sintético de conexão Instagram**. Conectar uma conta real depende da configuração e homologação oficial da plataforma.

## 4. Radar, fontes e verificação

As fontes iniciais documentadas são:

| Fonte | RSS | Cobertura editorial |
|---|---|---|
| Notícias da UFSC | <https://noticias.ufsc.br/feed/> | Santa Catarina, com prioridade para menções a Florianópolis |
| Governo de Santa Catarina | <https://noticias.sc.gov.br/feed/> | Santa Catarina |
| Agência Brasil / EBC | <https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml> | Brasil |

Essa lista descreve o cadastro inicial, não uma garantia de disponibilidade atual dos feeds. As fontes ativas de cada ambiente devem ser consultadas no painel. Os ambientes novos estavam sem artigos no último levantamento.

A coleta utiliza RSS público, trechos curtos, URLs e datas; respeita limites, intervalos e controles de acesso. Existe deduplicação por URL/conteúdo e agrupamento aproximado de assuntos. O ranking pode manter o top 1 editorial e diversificar os temas seguintes, sem ocultar política por padrão nem inventar notícias de outras categorias. A seleção diversificada também foi preparada para o estúdio.

O **ranking de notícias** indica prioridade editorial por região, atualidade e recorrência. Não mede audiência ou popularidade. O **Viral Score** é uma análise heurística de dados cadastrados/mock; não representa medição universal das redes. Métricas ausentes devem permanecer indisponíveis.

Estados de verificação: **Confirmada por evidências**, **Parcialmente confirmada**, **Não verificada** e **Contraditória**. Convergência automática e divergência numérica são indícios para revisão. A confirmação exige evidências e registro humano conforme as regras do módulo. Sugestões da IA devem permanecer identificadas.

Para usar: abrir **Radar de tendências**, conferir fontes e intervalos, solicitar/aguardar coleta, filtrar região e categoria, abrir evidências e transformar o assunto em pauta. Análise Qwen só deve ser solicitada quando a integração estiver disponível e autorizada.

## 5. Fluxo editorial, vídeos e direitos

Fluxo de referência:

**Descoberto → Verificado → Roteirizado → Em produção → Pronto para revisão → Aprovado → Agendado**, com rejeição, ajustes, cancelamento e falha.

O trabalho parte de uma notícia rastreável ou mídia própria/autorizada. O roteiro e suas versões passam por revisão; a mídia é composta ou enviada; a prévia recebe avaliação humana. Aprovação de roteiro, confirmação de direitos e autorização de publicação são decisões distintas. Alterações de conteúdo/versão podem invalidar aprovações anteriores.

O motor modular prepara cenas, imagens/vídeo, voz, legendas, identidade visual e composição FFmpeg. Existem adaptadores para Qwen local, TTS e provedores externos opcionais. Demonstrações anteriores validaram MP4 vertical 1080×1920, H.264/AAC e diferentes durações; isso não certifica a qualidade de uma futura API de voz/imagem/vídeo.

O módulo de recompartilhamento permite upload local, classificação de origem, templates, corte/zoom, créditos, marca R4DAR, prévia e exportação após aprovação. Importação por URL continua bloqueada. Sugestões locais de títulos/cortes não equivalem a transcrição ou compreensão semântica do áudio.

Conteúdo de terceiros continua identificado como de terceiros após autorização. Republicação exige autorizante, evidência verificável, data, plataformas, escopo e prazo quando aplicável. Palavra-chave isolada não comprova direitos. Ausência, expiração, revogação ou incompatibilidade bloqueiam o uso. RSS e crédito de autoria não concedem licença automática.

**Publicação real e publicação por ausência de resposta humana não estão habilitadas.** Concluir uma exportação ou registrar um agendamento não significa enviar conteúdo a uma rede.

## 6. Arquitetura e organização do código

Stack: **Python 3.12, FastAPI, SQLAlchemy/Alembic, PostgreSQL 17, Redis 7.4, Celery, React 19, TypeScript, Vite e FFmpeg na imagem Studio**. O frontend usa Node 24 no fluxo de build documentado.

```text
Navegador → HTTPS/Nginx existente → Web → API FastAPI
                                           │
                                  Identidade e sessão centrais
                                           │
                           Associação autorizada ao ambiente
                             ┌─────────────┼─────────────┐
                        Privado antigo  Privado Raphael  Compartilhado
                           DB/Redis/      DB/Redis/        DB/Redis/
                         mídia próprios  mídia próprios  mídia próprios
                                           │
                              Workers e fila do ambiente
```

A API e o domínio são comuns. O servidor resolve o ambiente a partir da sessão e de uma associação válida. `X-Slax-Workspace` detecta contexto desatualizado e não concede permissão. Senhas usam Argon2; sessões, CSRF, autorização e auditoria são preservados.

O banco original mantém os dados antigos e o registro central. Os bancos `accounts18_raphael_live` e `accounts18_shared_live` têm papéis PostgreSQL próprios, Redis autenticado, volumes e cofres separados. Os workers novos têm escopo estático; a API encaminha tarefas para o broker apropriado. Administradores da infraestrutura conservam seus privilégios operacionais.

| Caminho | Responsabilidade |
|---|---|
| `backend/app/main.py`, `security.py`, `config.py`, `db.py` | API, autenticação, configuração e sessões de dados |
| `backend/app/accounts18/` | Identidades, ambientes, associações, convites, sessões e dispatch |
| `backend/app/intelligence/` | RSS, evidências, deduplicação e integração Qwen |
| `backend/app/studio/`, `audiovisual/`, `professional/`, `production35/` | Estúdio, planejamento e produção audiovisual |
| `backend/app/editorial/`, `platform/`, `automation37/`, `flow41/` | Fila, direitos, painel, automação e fluxo editorial |
| `backend/app/videoapi/` | Contratos, jobs, limites e adaptadores de geração |
| `backend/app/instagram/`, `social/`, `youtube/` | Conexões e contratos de redes |
| `backend/app/viral47/`, `reshare48/` | Radar viral e recompartilhamento |
| `backend/migrations/versions/` | Histórico aditivo de migrations 001–018 |
| `frontend/src/` | Painel React e seletor/gestão de ambientes |
| `backend/tests/`, `frontend/tests/` | Testes de backend e Playwright |
| `scripts/`, `deploy/` | Ferramentas e configuração operacional de referência |
| `docs/`, `RELATORIO_*.md` | Relatórios, hashes, capturas e evidências |
| `private/`, `secrets/` | Artefatos protegidos; ignorados pelo Git |

### Segurança e controles

Sessões usam cookies protegidos e associação validada no servidor. Autenticação, autorização, CSRF, limites de requisições, arquivos privados e auditoria são verificados nas suites. A coleta externa inclui validação de URLs/IPs e proteção contra SSRF; conteúdo de fontes não deve ser executado. Credenciais e chaves ficam em arquivos protegidos, fora do código e dos relatórios. Aprovação editorial, direitos e autorização de gasto/publicação são controles separados.

Os ensaios registrados não equivalem a uma auditoria de segurança contínua de todos os projetos hospedados na EC2.

## 7. APIs e banco de dados

Principais grupos: autenticação, `/api/briefs`, `/api/settings`, `/api/users`, `/api/audit`, radar, estúdio, `/api/production35`, `/api/editorial35`, `/api/platform`, `/api/instagram`, `/api/social`, `/api/youtube`, `/api/editorial41`, `/api/viral47`, `/api/reshare48` e `/api/workspaces`. Disponibilidade e ações permitidas dependem da autenticação, papel e configuração.

| API de ambientes | Operação |
|---|---|
| `GET /api/workspaces` | Listar ambientes autorizados e convites recebidos |
| `POST /api/workspaces/switch` | Alternar ambiente e renovar sessão |
| `GET /api/workspaces/members` | Consultar integrantes do ambiente ativo |
| `GET/POST /api/workspaces/invitations` | Consultar/enviar convites no espaço compartilhado |
| `POST /api/workspaces/invitations/{id}/accept` | Aceitar como destinatário |
| `POST /api/workspaces/invitations/{id}/revoke` | Revogar convite pendente |
| `POST /api/workspaces/members/{id}/role` | Alterar perfil permitido |
| `POST /api/workspaces/members/{id}/revoke` | Revogar associação e sessões desse espaço |
| `GET /api/workspaces/events` | Consultar eventos autorizados |

A migration `018_accounts_workspaces` acrescenta `account18_identities`, `account18_workspaces`, `account18_memberships`, `account18_sessions`, `account18_invitations` e `account18_events`. O ambiente antigo permaneceu com um usuário na tabela de negócio; Raphael tem identidade central e usuário local no próprio ambiente. O antigo cadastro global de usuários fica bloqueado no modo de isolamento.

As migrations históricas incluem fundação/inteligência/estúdio (001–003), planejamento/editorial/geração (004–006), plataforma/Instagram/motor (007–009), automação/estabilidade (010–011), geração por API/social/custos (012–014), YouTube (015), radar viral (016), recompartilhamento (017) e ambientes (018).

## 8. AWS e limites operacionais

| Item | Configuração registrada |
|---|---|
| Instância | `i-0dce308878f46f79d`, `us-east-1` |
| Perfil AWS | `slaxai`; validade da sessão deve ser conferida a cada operação |
| Projeto no servidor | `/opt/slax-social` |
| Entrada web | `127.0.0.1:18120`, atrás do Nginx/HTTPS existente |
| Serviços históricos | api, web, worker, video-worker, scheduler, db, redis e qwen-bridge |
| Serviços novos ativos | Um PostgreSQL e, para cada um dos dois ambientes novos, Redis/worker/video-worker/scheduler: nove containers |
| Inventário de 18/11 | 93 containers registrados, 39 em execução; inclui outros projetos e artefatos de homologação |

A entrega de ambientes recriou somente API e web entre os 74 containers anteriores. Os outros 72 mantiveram identidade e horário de início. Nginx, DNS, certificados e unidades systemd não foram alterados. OpenJarvis respondeu HTTP 200. O health check do Qwen já retornava erro antes e permaneceu assim; não houve reinício nem inferência nessa entrega.

Limites novos: PostgreSQL 512 MiB/0,50 CPU; Redis 128 MiB/0,10 CPU por ambiente; worker 256 MiB/0,25 CPU; video worker 512 MiB/0,50 CPU e concorrência 1; scheduler 128 MiB/0,10 CPU. A concorrência agregada deve ser reavaliada ao ampliar ambientes.

Amostra de 18/11 às **19:12, horário de São Paulo**: 24,168 GiB de RAM disponível, 13,676 GiB de swap livre e 120,087 GiB de disco livre; load 1/5/15 min 0,706/0,672/0,481. Os nove serviços novos somavam aproximadamente 841 MiB de memória no snapshot. Esses valores são observações históricas, não picos medidos nem garantia de capacidade atual.

**Configuração importante:** o `compose.yaml` local é um template histórico. Não aplicá-lo diretamente sobre a EC2. A configuração resolvida de produção está no servidor; os workers novos foram provisionados separadamente. Os 137 arquivos Python da API e quatro arquivos web ativos conferiram com o workspace, o que não significa sincronização integral do checkout histórico no servidor.

Para conferir o acesso AWS e iniciar uma sessão de manutenção, os comandos de referência são:

```sh
aws sts get-caller-identity --profile slaxai
aws ssm start-session --profile slaxai --region us-east-1 --target i-0dce308878f46f79d
```

Sessões expiradas exigem renovação pelo fluxo de login configurado. Esses comandos não foram executados nesta revisão documental; manutenção deve respeitar os demais projetos da instância.

## 9. Testes e evidências mais recentes

| Verificação | Resultado registrado em 18/11/2026 |
|---|---|
| Backend completo | 428 aprovados, 2 ignorados; 79,37 s |
| Suite final de isolamento | 7 aprovados; inclui dois testes acrescentados depois da suite completa |
| Playwright completo | 11 aprovados; 50,2 s |
| Revalidação dos fluxos afetados pelo menu móvel | 2 aprovados |
| TypeScript/Vite | Build aprovado |
| PostgreSQL/Redis/mídia na homologação EC2 | 35 verificações aprovadas |
| API pública autenticada | 12 verificações aprovadas |
| Navegador real produtivo | Login, ambiente privado, equipe, desktop, celular e logout aprovados |
| Filas privadas | Duas tarefas `slax.health` concluídas nos respectivos brokers |
| Integridade | 137 arquivos Python e quatro arquivos web ativos conferidos |
| Alteração do e-mail | Novo login 200, antigo 401, mesma senha validada, logout 204 |
| Recuperação | Backup restaurado isoladamente e rollback API/web exercitado |

Não somar suites direcionadas como se todos os testes fossem distintos. Os dois skips da suite completa exigiam FFmpeg ausente no PATH local. A renderização real tem evidências históricas próprias, sem nova certificação audiovisual na entrega de contas. Testes de OAuth/publicação mock não comprovam funcionamento de uma API oficial real.

[Índice de integridade](docs/accounts18/INTEGRITY.json) · [JUnit backend](docs/accounts18/backend-junit.xml) · [Isolamento](docs/accounts18/isolation-junit.xml) · [Homologação EC2](docs/accounts18/ISOLATED_VALIDATION.json) · [API produtiva](docs/accounts18/PRODUCTION_API.json) · [Navegador produtivo](docs/accounts18/PRODUCTION_BROWSER.json) · [Troca de login](docs/accounts18/LOGIN_EMAIL_CHANGE.json) · [Hashes web](docs/accounts18/WEB_INTEGRITY.json).

Capturas: [Raphael desktop](docs/accounts18/production-raphael-desktop.png), [Raphael celular](docs/accounts18/production-raphael-mobile.png), [compartilhamento desktop](docs/accounts18/shared-desktop.png) e [celular](docs/accounts18/shared-mobile.png). As capturas de compartilhamento usam contratos simulados; as do Raphael são de produção.

**Custos da entrega de contas:** zero chamadas pagas de IA, zero inferências Qwen e zero publicações externas. Não houve compra de créditos, nova EC2 ou contratação de serviço pago. O custo-base da infraestrutura AWS existente não foi recalculado; despesas futuras de providers devem ser estimadas separadamente e aprovadas antes da execução.

## 10. Backup, implantação e rollback

Na implantação de contas foram preservados banco, mídia, configurações e segredos necessários à recuperação em diretório protegido da EC2:

```text
/opt/slax-social/private/accounts18-20261118/backup/
```

Foram restaurados em bancos isolados o dump anterior e, ao final, os dumps de controle, Raphael e compartilhado, todos com a migration 018 e 68 tabelas. As chaves novas foram incluídas no backup. Os bancos de restauração tiveram conexão pública revogada. A troca posterior do e-mail teve backups próprios antes da alteração.

[Backups e hashes](docs/accounts18/DEPLOYMENT_EVIDENCE.json) · [Restauração final dos três bancos](docs/accounts18/FINAL_BACKUP_RESTORE.json).

O rollback ensaiado retorna API/web para 0.4.3-rc2 usando a configuração anterior preservada e recriação **somente desses serviços, com `--no-deps`**. A migration 018 é aditiva e permanece; não há downgrade automático nem restauração sobre dados ativos. Dados novos precisam ser preservados antes de qualquer recuperação. Na versão antiga Raphael não autentica, pois não está no cadastro legado global; o proprietário pode precisar entrar novamente.

O script `scripts/backup.sh` atende ao banco histórico; não deve ser tratado como backup completo dos ambientes novos. Incluir controle, bancos, volumes e chaves novos na rotina periódica, com cópia externa e testes de restauração, continua pendente. Uma cópia apenas no mesmo EBS não cobre a perda da instância/volume.

Não executar prune global, `docker compose down -v`, exclusão de volumes compartilhados ou restauração destrutiva. Cada implantação exige configuração correta, backup restaurável, escopo de serviços definido e validação posterior. Consultar o relatório de contas para o procedimento específico já exercitado.

## 11. Desenvolvimento local

Pré-requisitos documentados: Python 3.12, Node 24 e Chrome/Chromium para Playwright. FFmpeg/ffprobe são necessários para as validações audiovisuais reais; a ausência pode resultar em simulação ou skips explicitamente identificados.

Na raiz do projeto, preparar o ambiente, se necessário:

```sh
uv venv --python python3.12 .venv
uv pip install --python .venv/bin/python -r backend/requirements.lock -r backend/requirements-dev.txt
```

Backend e isolamento:

```sh
.venv/bin/python -m pytest backend/tests -q -ra
.venv/bin/python -m pytest backend/tests/test_accounts18.py -q
```

Frontend:

```sh
cd frontend
npm ci
npm run build
npx playwright test
```

O Playwright inicia os servidores locais de teste em `127.0.0.1:18120` e `127.0.0.1:5173`. Por padrão usa o Chrome do macOS; `PLAYWRIGHT_CHROMIUM_EXECUTABLE` permite informar outro executável. Esses testes usam conteúdo sintético e mocks; validações de produção são separadas e não fazem parte da execução padrão.

As suites locais não autorizam migrations produtivas, inferências, chamadas pagas ou publicação. Não versionar `.env`, `private/`, `secrets/`, senhas, cookies, tokens ou dumps. O manifest [SOURCE_MANIFEST.json](docs/accounts18/SOURCE_MANIFEST.json) registra hashes dos arquivos da entrega de contas; mudanças posteriores devem ter evidências próprias.

## 12. Histórico e relatórios

| Etapa | Principais entregas e registros |
|---|---|
| Fundação e Fase 2 | Dashboard, autenticação, pautas, RSS, fontes, evidências e Qwen histórico — [projeto](docs/RELATORIO_PROJETO.md), [Fase 2](docs/RELATORIO_FASE2.md) |
| Fase 3 | Estúdio, áudio PT-BR, legendas e MP4; revisão humana registrada separadamente — [validação](docs/RELATORIO_FINAL_FASE3.md) |
| 3.1 e 3.1.1 | Arquitetura modular, cenas, versões, ranking diversificado, orquestração e simulação — [3.1](docs/RELATORIO_FASE3_1.md), [3.1.1](docs/RELATORIO_FASE3_1_1.md) |
| Deploy 0.3.1 | Implantação histórica de 05/11 — [relatório](docs/RELATORIO_IMPLANTACAO_0_3_1.md) |
| 3.2 e 3.3 | Providers, storyboard, pilotos e preparação profissional — [3.2](docs/RELATORIO_FASE3_2.md), [3.3](docs/RELATORIO_FASE3_3_SOCIAL_SLAX.md) |
| 3.4 | Instagram preparado, fila, upload e direitos, com mocks — [relatório](docs/RELATORIO_FASE3_4_SOCIAL_SLAX.md) |
| 3.5 | Motor audiovisual, painel e direitos — [relatório](docs/RELATORIO_FASE3_5_SOCIAL_SLAX.md) |
| 3.6 | Auditoria, banco, filas e homologação isolada — [consolidação](RELATORIO_FASE3_6_SOCIAL_SLAX.md) |
| 3.7 | Automação editorial versionada — [relatório](RELATORIO_FASE3_7_SOCIAL_SLAX.md) |
| 3.8 | Estabilidade, leases e aceite explícito — [relatório](RELATORIO_FASE3_8_SOCIAL_SLAX.md) |
| 3.9 | Camada de geração por API e limites — [relatório](RELATORIO_FASE3_9_SOCIAL_SLAX.md) |
| 4.0 | Conexões e publicação social simuladas — [relatório](RELATORIO_FASE4_0_SOCIAL_SLAX.md) |
| 4.1 e 4.2 | Fluxo editorial integrado e candidato homologado no escopo documentado — [4.1](RELATORIO_FASE4_1_SOCIAL_SLAX.md), [4.2](RELATORIO_FASE4_2_SOCIAL_SLAX.md) |
| 4.3 e 4.4 | Diagnóstico, preparação de piloto e imagens/restore isolados — [4.3](RELATORIO_FASE4_3_SOCIAL_SLAX_R4DAR.md), [4.4](RELATORIO_FASE4_4_SOCIAL_SLAX_R4DAR.md) |
| 4.5 e 4.6 | Demonstrações locais e YouTube simulado — [4.5](RELATORIO_FASE4_5_SOCIAL_SLAX_R4DAR.md), [4.6](RELATORIO_FASE4_6_SOCIAL_SLAX_R4DAR.md) |
| 4.7 | Radar viral manual/mock e direitos — [relatório](RELATORIO_FASE4_7_SOCIAL_SLAX_R4DAR.md) |
| 4.8 | Recompartilhamento, render e implantação 0.4.3-rc2/schema 017 — [relatório](RELATORIO_FASE4_8_SOCIAL_SLAX_R4DAR.md), [deploy](docs/deploy/2026-11-08_FASE4_8.md) |
| Contas, 18/11 | Privacidade, compartilhamento e implantação 0.4.4-rc1/schema 018; novo login do Raphael — [relatório completo](RELATORIO_CONTAS_COMPARTILHAMENTO_2026-11-18.md) |

A existência de uma entrega técnica não significa encerramento integral da respectiva fase comercial/editorial. Pareceres, pendências de qualidade humana e restrições devem ser lidos nos relatórios de cada data.

Documentos de referência: [ARCHITECTURE](ARCHITECTURE.md), [DEPLOYMENT](DEPLOYMENT.md) e [ROADMAP](ROADMAP.md). Esses arquivos também contêm registros históricos; esta consolidação e o relatório de contas orientam a leitura do estado mais recente.

## 13. Pendências e próximos passos

1. Configurar Meta App ID/App Secret, tokens e permissões quando disponíveis; revisar a documentação oficial vigente e homologar OAuth/conexão/publicação com autorização específica.
2. Escolher e configurar providers de roteiro, voz, imagem e vídeo; separar autorização, orçamento e teste real. Nenhuma API paga está implicitamente autorizada.
3. Diagnosticar o Qwen em janela própria; não assumir disponibilidade com base em testes antigos nem instalar modelos adicionais automaticamente.
4. Revisar o staging de upload e concorrência: os endpoints específicos tiveram seus limites de proxy ajustados, mas o tmpfs da API permanece em 32 MiB. O teto do backend não comprova suporte a arquivos máximos.
5. Automatizar backups completos dos ambientes novos e sua recuperação, incluindo chaves e armazenamento, com retenção/cópia externa definida.
6. Preparar onboarding operacional de novas contas privadas; os convites atuais exigem identidade previamente provisionada.
7. Homologar uma conexão social real compartilhada, mantendo consentimento, permissões e auditoria, antes de prometer operação externa.
8. Validar qualidade humana, áudio, sincronização, direitos e custos com os providers definitivos. Demonstração sintética não substitui esse aceite.
9. Reavaliar capacidade e concorrência agregada antes de ampliar ambientes ou carga audiovisual; registrar novas medições e evidências.

Nenhuma próxima fase, publicação, inferência real ou despesa deve ser iniciada apenas por constar como recomendação neste README.

## 14. Regra de manutenção

Ao concluir uma alteração, atualizar o resumo de estado, versão/schema, escopo implantado, testes/evidências, pendências e relatório associado. Registrar a data da observação; separar código implementado, execução simulada e validação real. Preservar o histórico e omitir segredos.

Esta evolução altera código e documentação locais e foi testada em infraestrutura descartável isolada. Não houve deploy, migration produtiva, publicação ou reinício dos serviços existentes.


## 15. Evolução profissional — homologação anterior à implantação

**Implementado e testado em isolamento:** assuntos configuráveis, pesquisa RSS sobre fontes existentes, contratos oficiais de leitura YouTube com gates, scores explicáveis, transcrição manual/SRT vinculada ao hash da mídia, propostas de cortes, marca versionada/logo PNG, render FFmpeg e revisão/exportação protegidas. Integrado ao radar e estúdio existentes, com dados por ambiente. A interface foi posteriormente implantada na versão 0.5.0; detalhes na seção 16.

**Evidências:** 462 testes backend aprovados e dois skips; 12 Playwright aprovados, com repetição do fluxo afetado após ajustes; TypeScript/Vite aprovados; 34 verificações reais no laboratório PostgreSQL/Redis/Celery/FFmpeg. Migration 018→019 validada em banco descartável, de 68 para 78 tabelas. Três MP4s sintéticos reais de 15/30/60 s, 1080×1920 H.264/AAC, com decode e reprodução conferidos; revisão humana pendente.

**Parcial ou bloqueado:** YouTube upstream não consultado; ASR offline apenas preparado, sem modelo instalado; sem análise semântica multimodal ou rastreamento automático; políticas automatizam somente pesquisa RSS. Campos preparados de marca não equivalem a todos os efeitos implementados. Fases A–E parcialmente homologadas; F bloqueada. Zero chamadas pagas, inferências Qwen ou publicações nesta evolução.

Produção preservada em 0.4.4-rc1/018, incluindo contas e dados. Qwen permanece indisponível no endpoint observado. Upload produtivo continua condicionado ao proxy de 128 KiB e ao armazenamento original somente leitura. No Mac, aproximadamente 1,3 GiB livres impedem render pesado pelo guard existente; não apagar arquivos para contorná-lo.

- [Relatório completo](RELATORIO_EVOLUCAO_PROFISSIONAL_SOCIAL_SLAX.md)
- [Galeria local das amostras sintéticas](private/pro-evolution/gallery.html)
- [Índice de evidências](docs/pro-evolution/README.md)
- [Plano futuro de implantação e rollback](docs/pro-evolution/DEPLOYMENT_PLAN.md)

O candidato foi promovido com gate produtivo específico e autorização do usuário, sem alterar ENVIRONMENT para contornar a proteção. Providers/publicações continuam sujeitos a autorizações próprias.


## 16. Implantação 0.5.0 e novo login — estado vigente

**Publicado em social.slax.com.br:** novo radar de assuntos, direção de cortes/Brand Studio e arte original no login, responsiva em desktop e celular. API/web/workers/schedulers próprios atualizados; schema019 aplicada aos três ambientes. Contas e senha preservadas; GTA6 game play permanece aprovada somente no ambiente original. Cadastrar um assunto no novo radar é uma ação distinta de aprovar uma pauta.

**Validação desta implantação:** 463 backend aprovados/2 skips; 13 Playwright; TypeScript/Vite e nginx -t; canário real com 17 verificações; APIs públicas autenticadas dos três ambientes; 147 hashes da API iguais ao workspace. Backups frescos restaurados em isolamento. PostgreSQL/Redis produtivos, Qwen e OpenJarvis preservados. Nenhuma chamada paga, inferência Qwen ou publicação real.

Proxy e mount original de mídia foram ajustados, mas uploads grandes continuam condicionados à homologação do staging temporário e concorrência. ASR, YouTube real, qualidade editorial e capacidades avançadas continuam parciais/bloqueados; a implantação não conclui essas integrações.

[Relatório de implantação](RELATORIO_IMPLANTACAO_0_5_0_SOCIAL_SLAX.md) · [Evidências](docs/deploy050/FINAL_EVIDENCE.json) · [Rollback](docs/deploy050/ROLLBACK.md) · [Login desktop](docs/deploy050/production-login-desktop.png) · [Login mobile](docs/deploy050/production-login-mobile.png).


## 17. Guia ilustrado de uso — 19/11/2026

Manual da versão 0.5.0 com 24 capítulos e prints: acesso, ambientes, pautas, aprovação, radar, cadastro de GTA VI, fontes, Brand Studio, importação de mídia, SRT, cortes, revisão/exportação, direitos, fila, redes, agendamentos, custos, colaboração e uso móvel.

- [Guia em PDF](output/pdf/GUIA_DE_USO_SOCIAL_SLAX_0_5_0.pdf)
- [Guia HTML com índice e ampliação dos prints](docs/guia-usuario/GUIA_DE_USO_SOCIAL_SLAX.html)
- [Fonte Markdown](docs/guia-usuario/GUIA_DE_USO_SOCIAL_SLAX.md)
- [Origem das capturas e limites de validação](docs/guia-usuario/VERIFICACAO.md)

Login capturado no domínio público; telas internas demonstradas localmente com dados fictícios da mesma versão. A sessão AWS estava expirada, sem nova sessão interna ou alteração editorial produtiva. Os exemplos de tarefa e compartilhamento estão identificados; não significam geração por IA, aprovação, convite ou publicação reais. A documentação e os arquivos do guia foram criados no workspace, sem nova implantação.

## Atualização 0.5.1 — conversas editoriais

No menu **Editor de conteúdo**, selecione uma pauta ou cole um texto, abra a conversa e escolha **Qwen local** para pedidos livres. O modo inicial **Local assistido, sem IA** aceita comandos explícitos e edição manual. Uma proposta só altera o rascunho depois da sua confirmação; pauta alterada exige nova aprovação. Não há publicação ou renderização automática.

Validação em 20/11: 477 testes backend aprovados/2 skips, 14 Playwright, TypeScript/Vite e canário PostgreSQL/Redis com 13 verificações. Os 199 arquivos de código comparados coincidem entre workspace e EC2. Backup dos três bancos e mídias restaurado em ambiente isolado. Relatório e guia acima contêm evidências, rollback e limitações. O Qwen usa limites temporários que expiram no reboot; não foi alterada a configuração de habilitação no boot.

## Ajustes em desenvolvimento — 01/12/2026

Seleção de links por APIs permitidas, upload de material autorizado e modo somente marca Social SLAX: [estado e pendências](docs/videochat/REPUBLICACAO_AUTORIZADA_STATUS.md). Esse ajuste ainda não foi implantado ou homologado com arquivo real. O último deploy comprovado neste histórico é 0.5.1; isso não é uma consulta atual da produção.

## Preparação da nova EC2 — 02/12/2026

Implantação na conta `kali-ohio` em preparação. Nenhum corte de DNS confirmado. O usuário autorizou migrar todos os dados atuais. Código, imagens e HTTPS estão preparados; o domínio está em manutenção. Falta renovar o perfil `slaxai` para trazer os bancos e arquivos da conta antiga. [Estado e bloqueios](docs/deploy-ohio/STATUS.md).
