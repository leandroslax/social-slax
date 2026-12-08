# Relatório de implantação Social SLAX 0.5.0 e novo login

**Data local:** 18/11/2026, America/Sao_Paulo; operações finais em 19/11 UTC. **Autorização:** “pode implantar tudo”, seguida do pedido de adaptar a arte fornecida à tela de login.

## Resultado executivo

**Implantação realizada e validada, com limitações funcionais explícitas.** Produção passou de **0.4.4-rc1 / 018** para **0.5.0 / 019_professional_editorial**. O novo login e o módulo profissional estão disponíveis em [social.slax.com.br](https://social.slax.com.br). A evolução profissional integral continua parcialmente homologada: esta implantação não transforma APIs bloqueadas, ASR preparado ou sugestões heurísticas em integrações reais concluídas.

## Alterações implantadas

- Radar: aba **Assuntos e YouTube**, assuntos configuráveis, RSS existente, pesos/scores explicáveis e estados de bloqueio oficiais do YouTube.
- Estúdio: **Direção de cortes e Brand Studio**, marcas versionadas, logo PNG, SRT manual, mídia própria/autorizada por hash/direitos, ajustes de intervalos, jobs, prévia, revisão e exportação autenticada.
- Políticas revogáveis de pesquisa RSS, concorrência e idempotência do módulo por ambiente. Não há autonomia completa de produção ou publicação.
- Gate produtivo explícito `PRO_PRODUCTION_AUTHORIZED`, separado de `PRO_EVOLUTION_ENABLED`, mantendo `ENVIRONMENT=production`. Teste novo comprova que habilitar apenas a feature não autoriza produção. Leitura YouTube, ASR, Qwen real e provedores pagos mantêm gates independentes e desativados.
- Arte original fornecida pelo usuário aplicada ao painel esquerdo do login, sem recorte, com texto alternativo, layout responsivo e formulário preservado. Asset local Vite com hash; nenhuma API de imagem foi chamada. PNG original de aproximadamente 2,67 MB, sem otimização destrutiva.
- Volume de mídia da API original corrigido para escrita, preservando os volumes privados e permissões. Removido do código o fallback legado para pasta temporária global.
- Nginx: somente o virtual host Social recebeu regras específicas de upload: 201 MiB no endpoint multipart de mídia, 65 MiB no endpoint de asset e 2 MiB no endpoint de logo. Mesmas regras na imagem web; demais rotas mantêm 128 KiB. O backend continua aplicando seus limites menores e regras de conteúdo. DNS/certificados e virtual hosts de outros projetos não foram alterados; um reload gracioso aplicou a configuração do host.

**Limitação de upload:** limites do proxy são tetos de requisição, não prova de suporte a arquivos máximos sob concorrência. O tmpfs temporário da API mantém o limite operacional anterior de 32 MiB; uploads grandes próximos do teto do backend não estão homologados e podem falhar por espaço temporário. Dimensionar esse staging e validar carga antes de prometer ingestão de 200 MiB em produção.

## Imagens e serviços

Imagens `slax-social-api:0.5.0`, `slax-social-studio:0.5.0` e `slax-social-web:0.5.0` foram construídas sobre imagens existentes, sem instalar dependências ou baixar modelos. API/Studio reutilizam a base Studio com FFmpeg já disponível. Digests na evidência final; a imagem web final difere da primeira imagem canário porque recebeu a arte solicitada durante a execução e foi novamente validada.

Atualizados cinco serviços históricos: **api, web, worker, video-worker, scheduler**. Os seis workers/schedulers dos ambientes Raphael e compartilhado também foram atualizados. Os serviços históricos **PostgreSQL, Redis e qwen-bridge** foram preservados. Os seis containers antigos dos ambientes adicionais foram mantidos parados com sufixo `-pre050`.

Os **89 containers da baseline de 100 que não eram alvo da atualização** mantiveram IDs e horários de início. A checagem de ativação contabilizou 92 porque incluiu três containers novos de homologação. Qwen e OpenJarvis não foram reiniciados. PostgreSQL/Redis de produção não foram substituídos. Os três containers novos de verificação ficaram parados ao final, com dados preservados; o túnel SSM e o receptor temporário em loopback foram encerrados. Nenhuma nova porta pública.

## Banco, preservação e backups

Migration **aditiva 019** aplicada aos três bancos editoriais: original, Raphael e compartilhado; cada um passou de **68 para 78 tabelas**. As tabelas novas são pro_topics, pro_discoveries, pro_observations, pro_jobs, pro_brands, pro_brand_versions, pro_transcripts, pro_clips, pro_policies e pro_decisions. Nenhuma tabela ou volume antigo foi removido.

Foram feitos dumps e restaurações isoladas dos três bancos, cópias de configurações/chaves/roles e backup/restauração dos arquivos dos três volumes. Dumps frescos imediatamente anteriores à ativação também foram restaurados em bancos novos. Usuários e pautas foram comparados por digest de linhas ordenadas; identidades, ambientes e associações centrais também permaneceram iguais. Senhas não foram alteradas. A pauta **GTA6 game play continua aprovada apenas no ambiente original**; nenhum assunto GTA foi cadastrado automaticamente no novo radar.

Local remoto dos backups/evidências protegidos: `/opt/slax-social/private/deploy050-20261119`. Não copiar seu conteúdo privado para documentação pública. **Não houve restauração sobre banco produtivo nem downgrade.**

## Testes e evidências

| Verificação | Resultado |
|---|---|
| Backend completo, incluindo gate produtivo | **463 aprovados, 2 skips, zero falhas**, 111,62 s |
| Playwright final com novo login | **13 aprovados**, 51,9 s |
| TypeScript/Vite final | Aprovado, 1,63 s |
| Ruff do escopo backend alterado | Aprovado |
| Restore e migrations em cópias dos três bancos | Aprovados; Alembic check sem drift |
| Leitura da imagem anterior sobre schema019 isolada | Aprovada nos três bancos; não equivale a regressão completa da versão antiga |
| Canário com a imagem API final e ENVIRONMENT=production | **17 verificações aprovadas**, incluindo upload/probe, marca/logo, roteiro manual, cortes, render real, prévia autenticada, CSRF e exportação bloqueada |
| APIs pelo domínio público autenticadas | Aprovadas nos três ambientes; sessões temporárias revogadas e eventos de auditoria registrados |
| Isolamento | Pauta original ausente nas outras contas; query não muda workspace; demais regressões de isolamento na suite local |
| Site/live/ready | HTTP 200; API 0.5.0 |
| Login publicado desktop/mobile | Imagem carregada, sem overflow ou erro de página |
| Workers | Dois respondendo por broker, nos três ambientes |
| Logs dos 11 componentes atualizados | Sem traceback ou tarefa Celery não registrada na janela verificada |
| Código ativo da API | **147 hashes iguais ao workspace** |

Os dois skips continuam sendo testes específicos dependentes de FFmpeg no PATH local do Mac; o render real foi validado na EC2 isolada. O canário produziu 15 s, **1080×1920 H.264/AAC**, 2.015.835 bytes, execução FFmpeg **9,134 s**. Permaneceu pendente de revisão humana. As amostras 15/30/60 da entrega anterior também permanecem na galeria; não foram gerados vídeos em banco produtivo nesta implantação.

Evidências: [FINAL_EVIDENCE.json](docs/deploy050/FINAL_EVIDENCE.json), [auditoria anterior](docs/deploy050/BEFORE.json), [auditoria final](docs/deploy050/AFTER.json), [JUnit](docs/deploy050/BACKEND_JUNIT.xml), [navegador público](docs/deploy050/PUBLIC_BROWSER.json), [hashes](docs/deploy050/SOURCE_MANIFEST.json).

Capturas publicadas: [desktop](docs/deploy050/production-login-desktop.png) e [mobile](docs/deploy050/production-login-mobile.png). Logs finais de testes estão em docs/deploy050.

## Recursos e custos

No canário, sete amostras Docker registraram máximo observado de **333,9 MiB** e **76,19% de uma CPU** sob limite de 0,75 CPU. São máximos amostrados desse ensaio, não picos absolutos nem dimensionamento de todos os workloads. A imagem web contém o PNG original; a transferência foi por SSM, sem serviço externo de mídia.

Snapshot da EC2 após validações: cerca de **24,02 GiB de RAM disponível**, **119,60 GiB livres** e load **0,827/0,528/0,443**. Os 11 componentes atualizados estavam majoritariamente em repouso, com os limites existentes preservados. Valores detalhados e auditoria final estão nas evidências; variações do host não são custo exclusivo da aplicação.

**Zero chamadas pagas, zero inferências Qwen, zero chamadas reais YouTube, zero publicações e zero downloads de modelos nesta implantação.** AWS existente mantém seu custo habitual; CPU/armazenamento/transferência não foram convertidos em valor financeiro nem apresentados como gratuitos.

## Problemas identificados e correções

1. Nova regex de logo no Nginx inicialmente sem aspas: a imagem canário falhou em nginx -t antes da produção. Corrigida e novamente validada.
2. Import PNG sem declaração Vite no TypeScript: adicionado vite-env.d.ts, build e regressões aprovados.
3. Primeira tentativa Playwright impedida pelo sandbox de abrir loopback: repetida com a permissão de execução adequada.
4. Smoke autenticado inicialmente sem X-Slax-Workspace recebeu **409** da proteção de contexto antes do CSRF. Teste corrigido para enviar o cabeçalho obrigatório; CSRF passou com **403**. Nenhuma regra de segurança foi relaxada e nenhum assunto de teste foi criado em produção.

## Pendências e parecer

**Implantação concluída; homologação funcional integral permanece condicional.** YouTube real exige credencial e revisão de políticas; ASR exige mecanismo/modelo autorizado; Qwen continua indisponível no endpoint observado, sem reinício ou inferência. Publicação e analytics reais dependem de credenciais, direitos e autorização separada. Qualidade editorial humana, voz definitiva, multimodalidade, tracking e editor avançado continuam pendentes conforme a matriz anterior. Homologar upload grande e concorrência agregada antes de ampliar carga.

Rollback preparado em [ROLLBACK.md](docs/deploy050/ROLLBACK.md), sem downgrade. Não foi exercitado retorno produtivo desnecessariamente. A aplicação antiga foi conferida em bancos restaurados com schema019; novas tarefas devem ser drenadas por workers compatíveis antes de reverter imagens.

## Como validar

1. Abrir social.slax.com.br e atualizar com Cmd+Shift+R se houver cache. A arte aparece à esquerda no computador e acima do formulário no celular.
2. Entrar com o login habitual e conferir o ambiente ativo.
3. Em **Radar de tendências → Assuntos e YouTube**, cadastrar GTA VI e suas palavras-chave para acompanhar esse assunto. A pauta aprovada antiga não se converte automaticamente em monitoramento.
4. Em **Estúdio de vídeos**, conferir **Direção de cortes e Brand Studio**. Usar mídia própria/autorizada e SRT; revisar antes de exportar. YouTube e ASR devem mostrar os bloqueios reais.
5. Conferir que GTA6 game play continua na aba Aprovada da conta original e não aparece nos ambientes privados alheios.

Nenhuma próxima fase, gasto, inferência ou publicação foi iniciada automaticamente.
