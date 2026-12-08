# Social SLAX — implantação controlada 0.3.1

**05/11/2026 — implantação concluída e validada em produção.** Domínio: [social.slax.com.br](https://social.slax.com.br). Autorização explícita: pedido de implantação controlada do usuário nesta conversa.

## Resultado executivo

Produção atualizada de **0.3.0 / 003_studio** para **0.3.1 / 005_editorial**, incluindo as migrações aditivas 004 e 005. Os **oito serviços Social estão saudáveis**. Foram atualizados somente seis containers próprios de aplicação. PostgreSQL e Redis permaneceram nos mesmos containers/volumes, sem reinício.

Os **21 containers de outros projetos**, além dos dois serviços de dados Social, mantiveram IDs, horários de início e estado de saúde. Nginx, Qwen e OpenJarvis mantiveram processos e horários de início; OpenJarvis respondeu HTTP 200. Nenhuma porta pública foi acrescentada e as configurações do Nginx do host mantiveram os hashes anteriores.

**Nenhum vídeo, áudio ou imagem real gerado nesta implantação. Nenhuma inferência real Qwen, API paga ou publicação social executada.** A única execução audiovisual nova foi uma simulação explicitamente identificada, sobre roteiro real já existente, sem arquivos e sem aprovação humana.

A infraestrutura está **pronta para o planejamento da próxima fase**. A próxima fase não foi iniciada; ativação de inferência/provedores e geração real continuam dependendo de autorização e validação próprias.

## Arquitetura e análise inicial

- Mesma EC2 `i-0dce308878f46f79d`, `us-east-1`; nenhuma nova instância ou serviço pago contratado.
- Projeto confirmado pelos labels Docker em `/opt/slax-social`.
- FastAPI, React/Vite, PostgreSQL 17, Redis 7.4, Celery, worker de vídeo existente e ponte de socket para o Qwen compartilhado.
- Entrada web mantida em **127.0.0.1:18120**, acessível publicamente somente pelo HTTPS/Nginx já configurado. Banco/Redis/API continuam privados.
- Versão inicial confirmada no backend e no banco: `0.3.0 / 003_studio`; oito serviços saudáveis, filas `slax-social` e `slax-video` vazias, sem tarefas ativas ou reservadas no momento da troca.
- Inventário inicial: 29 containers em execução; aproximadamente 10,6 GiB de RAM disponível e 135,45 GiB livres em disco. Load de 1 minuto: 0,47.
- Candidato da Fase 3.1.1 conferido contra o manifesto SHA-256 antes da construção. Não foram substituídos serviços de outros projetos.

## Backups, restauração e rollback

Diretório privado da operação na EC2:

`/opt/slax-social/private/releases/deploy-031-20261105`

Backups foram criados antes da migração e da troca de containers. Configurações e credenciais foram arquivadas privadamente, com permissões restritas; seus conteúdos não constam neste relatório.

| Artefato | Conteúdo / validação |
|---|---|
| `database.dump` | Dump PostgreSQL, 73.774 bytes; índice verificado e restauração isolada concluída |
| `media.tar.gz` | Arquivos existentes de mídia, 54.593.682 bytes; 239 arquivos restaurados e SHA-256 conferidos |
| `previous-source-config.tar.gz` | Código anterior, Compose, configurações e arquivos privados necessários; 150.220 bytes |
| `compose.previous.yaml` | Configuração anterior integral para rollback |
| `nginx-config.tar.gz` | Cópia privada somente para recuperação; Nginx não foi alterado |
| `baseline.json` e arquivos `*-baseline.txt` | IDs, imagens, horários de início e processos antes da operação |
| `rollback-code.sh` | Procedimento executável de retorno das imagens, preservando banco e dados |

O primeiro empacotamento pressupôs um `.env` inexistente e terminou com erro. A preparação foi interrompida antes de qualquer troca; a lista foi corrigida para arquivar somente arquivos existentes, preservando também a primeira tentativa. O backup completo e sua verificação foram refeitos.

Restauração executada em container **sem rede**, memória 256 MiB e CPU 0,25, com volumes exclusivos:

- Container/volume de banco: `slax-social-restore031-db-20261105`.
- Volume de mídia: `slax-social-restore031-media-20261105`.
- **16 tabelas**, com todas as quantidades de registros iguais às da origem no momento do backup.
- **239 arquivos de mídia**, com todos os hashes iguais aos originais.
- Container de restauração parado ao concluir; volumes, backups e evidências preservados.

Na cópia restaurada, as migrações **003 → 004 → 005** e `alembic check` passaram. A imagem anterior **0.3.0** foi executada contra o esquema aditivo 005: leitura de dados e CRUD transacional com rollback passaram. Esse ensaio não trocou a produção de volta.

As imagens anteriores foram preservadas com tags `rollback-030-20261105`, além das tags originais 0.3.0. O rollback de código está disponível:

```sh
sudo sh /opt/slax-social/private/releases/deploy-031-20261105/rollback-code.sh
```

O script restaura o Compose anterior e reaplica somente os seis serviços próprios. **Mantém o esquema aditivo e todos os dados.** Não faz downgrade, purge, exclusão de volumes ou restauração sobre o banco principal. Restauração destrutiva de dados exigiria avaliação e autorização específicas.

O rollback não precisou ser acionado. Foi preparado também um acionamento automático para falha de readiness durante a troca; a prontidão passou normalmente.

## Alterações implantadas

- Código das Fases 3.1 e 3.1.1, antes ausente na release pública 0.3.0.
- Orquestração com estados, leases, idempotência, retentativas limitadas, cancelamento e recuperação.
- 27 presets de tema/estilo, memória editorial relacional, análise estrutural de retenção e triagem jornalística com evidências.
- Reservas/reconciliação financeiras **fictícias**, seleção de provedores preparada e observabilidade.
- Editor existente com templates, timeline, cenas, ajustes e versões imutáveis/comparação.
- Radar e seleção do estúdio preservam o top 1 editorial e diversificam os próximos temas, sem ocultar política ou mudar notas.
- Adaptador editorial Qwen preparado e explicitamente desativado.
- Migração 004: planos, execuções e eventos de provedores. Migração 005: orçamento diário, reservas, pareceres de planejamento e `lease_version`. Nenhuma tabela anterior removida.

As imagens foram construídas sequencialmente com limite de 1 CPU e 768 MiB por build, inicialmente com tags candidatas e promovidas para **0.3.1**. O Compose principal foi atualizado para essas tags, sem depender de overlay oculto. O overlay opcional e o default de build do worker de vídeo foram alinhados à release, para evitar reconstruções futuras sobre a API antiga.

A cópia de código foi seletiva, sem `--delete`, preservando `secrets`, dados privados, configurações e volumes. Documentação e configuração canônica foram sincronizadas com o workspace.

## Serviços e health checks

| Serviço | Imagem | Container atual | Resultado |
|---|---|---|---|
| api | `slax-social-api:0.3.1` | `ff0359c480f1` | healthy; 0 reinícios automáticos |
| worker | `slax-social-api:0.3.1` | `f5190eb7b747` | healthy; 0 reinícios automáticos |
| scheduler | `slax-social-api:0.3.1` | `9cb12b96afca` | healthy; 0 reinícios automáticos |
| qwen-bridge | `slax-social-api:0.3.1` | `17d245f28db7` | healthy; 0 reinícios automáticos |
| video-worker | `slax-social-studio:0.3.1` | `c35b31dfeb08` | healthy; 0 reinícios automáticos |
| web | `slax-social-web:0.3.1` | `dc66a4a39cd9` | healthy; 0 reinícios automáticos |
| db | `postgres:17-alpine` | `8eac4f64100e` | healthy; 0 reinícios automáticos |
| redis | `redis:7.4-alpine` | `8d741d993963` | healthy; 0 reinícios automáticos |

A migração foi executada como tarefa pontual e não acrescenta um nono serviço permanente. Os seis containers de aplicação foram substituídos como parte da atualização autorizada; os dois containers de dados foram preservados.

Foi observado **HTTP 502 transitório durante a troca**. A página voltou normalmente após a subida do novo web/backend. O verificador confirmou oito serviços saudáveis e HTTPS pronto 30,9 s após iniciar sua etapa de espera; esse valor não mede a indisponibilidade total. Não foi prometida troca sem interrupção, pois a implantação existente não tem réplica redundante.

## Validação em produção

| Verificação | Resultado |
|---|---|
| HTTPS/TLS público | Certificado validado normalmente; página, JS e CSS HTTP 200 |
| Health público | `/api/health/live` e `/api/health/ready`: HTTP 200 |
| Autenticação pelo domínio público | `/api/auth/me`, templates e observabilidade HTTP 200 com sessão temporária auditada |
| Acesso anônimo | Endpoints protegidos de templates, observabilidade e produções retornaram 401 |
| Proteção de origem | Escrita sem cabeçalhos autorizados retornou 403 |
| APIs anteriores | Dashboard, pautas, configurações, radar/fontes, produções e auditoria retornaram 200 autenticado |
| Templates | 27 presets publicados, catálogo validado |
| Memória/retencão/jornalismo | Memória consultada; plano retornou análises e referências às evidências existentes |
| Planejamento | Novo plano de 45 s, oito cenas dinâmicas, sobre roteiro existente, criado com HTTP 201 |
| Orçamento | Reserva fictícia positiva bloqueada com 422 pelos limites zero; nenhuma cobrança |
| Idempotência | Repetir a mesma chave reutilizou a mesma execução |
| Celery/Redis | Simulação consumida pelo worker e concluída com dez etapas |
| Revisão humana | Saída `awaiting_human_review`, `human_approval=false`; nenhum parecer positivo automático |
| Mídia | `files=[]`, `real_video_created=false`; quantidade de jobs de vídeo permaneceu igual durante a validação |
| Banco | Esquema 005, Alembic sem diferenças; privilégios, lock, CRUD e rollback transacional passaram |
| Logs | Nenhum `Traceback`, `ERROR` ou `CRITICAL` nos logs examinados dos oito serviços |

A validação deixou um plano e uma simulação auditados, sem alterar o roteiro existente, decisões humanas, notícias ou arquivos de mídia. Na conferência final, os 239 arquivos em produção continuaram com os mesmos hashes do backup; usuários, pautas, produções, roteiros, jobs e decisões mantiveram as contagens anteriores. Ambas as filas terminaram vazias. Identificadores:

- Produção existente: `8c3d70fa-602e-4e86-8dde-94078bcdb65d`.
- Plano: `5300b4d5-4e7f-42d0-ac94-775199cb7248`, revisão 1.
- Simulação: `1cd882ff-e7e6-4713-ba0e-d593d36ee178`, estado `simulated`, dez etapas, espera observada de 1.05 s e cobrança zero.

Sessões técnicas de curta duração foram criadas exclusivamente para os testes autorizados, auditadas e expiradas ao terminar. Nenhuma senha foi redefinida e nenhum token aparece nos relatórios.

O teste inicial a partir do container API tentou resolver o domínio externo e falhou por causa do isolamento de rede existente. Esse isolamento foi preservado: os testes funcionais usaram o proxy web interno; testes HTTPS autenticados separados partiram do host, sem abrir portas ou liberar saída da API.

### Interface e responsividade

A página pública de produção foi inspecionada no navegador em desktop e em **390×844**. A largura do documento no móvel foi **390 px**, sem overflow horizontal. Formulário e elementos visuais renderizaram corretamente.

O editor autenticado completo em desktop/mobile já havia passado na regressão isolada da Fase 3.1.1, com os mesmos arquivos JS/CSS agora publicados. **Nesta implantação não foi repetido o fluxo autenticado completo no navegador de produção**; as funcionalidades novas foram exercitadas por APIs reais autenticadas. Essa diferença fica registrada e recomenda-se a conferência visual final pelo usuário com sua conta habitual.

Os **99 testes Python/API**, build, lint e regressão autenticada de navegador da Fase 3.1.1 constituem a evidência anterior de regressão do candidato; não foram apresentados como uma nova execução de 99 testes sobre o banco de produção.

## Preservação dos demais projetos e do Qwen

- **23 containers preservados**: 21 de outros projetos e PostgreSQL/Redis Social. Mesmos IDs, horários de início e health status da baseline.
- Serviços sem healthcheck permaneceram ativos; não foram classificados como saudáveis por inferência.
- Airflow/analytics, operações, observador, SmartPMS, trading, Robin, Gitea, Vaultwarden, acesso remoto e Zabbix mantiveram seus containers. Não se executaram operações funcionais invasivas nesses sistemas.
- **OpenJarvis**: serviço systemd ativo, mesmo processo/horário de início e HTTP **200** em sua porta local 8000.
- **Qwen**: mesmo processo e horário de início; consulta somente de metadados `/v1/models` retornou 200 e um modelo. Nenhum prompt enviado, nenhum modelo instalado e nenhum processo de inferência duplicado.
- **Nginx do host**: ativo, mesmo processo/horário de início; todos os hashes de configuração inspecionados iguais. Nenhum restart ou reload executado.
- Exposição web mantida em loopback 18120; sem novas portas públicas. A porta local 8000 do OpenJarvis não foi utilizada pelo Social nem modificada.

O novo adaptador tem `AV_QWEN_ENABLED=false` e `AV_QWEN_REAL_AUTHORIZED=false` explicitamente no Compose. A integração legada existente foi preservada e não foi exercitada com inferência nesta operação. Provedores audiovisuais continuam mock/simulação, limites financeiros reais não foram habilitados e a cobrança do pipeline foi zero.

## Recursos observados

Amostragem temporária de 5 em 5 segundos, com **118 amostras em 9 min 52 s**, cobrindo implantação/estabilização. Os valores são picos amostrados nessa janela, incluindo atividades do host compartilhado; não são máximos instantâneos garantidos nem medição exclusiva de custo Social. A coleta não cobre integralmente o início dos backups/builds.

| Medida | Observação |
|---|---|
| CPU máxima do host | 27,65% da capacidade total do host, agregada |
| Load de 1 minuto máximo | 1,36 |
| RAM disponível mínima | 10.644,5 MiB |
| RAM agregada máxima dos containers Social | 646,2 MiB |
| RAM disponível ao final da amostra | 10.815,0 MiB de 31.552,2 MiB |
| Swap utilizada ao final | Aproximadamente 8.670,9 MiB; já havia uso significativo antes |
| Disco livre inicial / mínimo observado | 135,45 GiB / 134,45 GiB |
| Disco livre ao final | 134,46 GiB |

A diferença de disco inclui novas imagens, backups e a cópia restaurada, além de atividade compartilhada; não indica geração de novos vídeos. O monitor temporário foi encerrado ao concluir, sem instalar serviço permanente. Limites de memória/CPU dos serviços de produção foram mantidos.

## Pendências e recomendações

1. Conferir com a conta habitual o Estúdio → Planejamento audiovisual: templates, fontes, timeline, histórico e simulação. Aprovação humana do vídeo real da fase anterior segue pendente.
2. Priorizar para a próxima fase a seleção de provedores, direitos de mídia e critérios de qualidade audiovisual, com autorização própria antes de qualquer chamada ou geração real.
3. Manter o adaptador Qwen desativado até teste real autorizado com orçamento de RAM/CPU, timeout e revisão das respostas.
4. Revisar futuramente redundância/estratégia de troca para reduzir a breve indisponibilidade observada, sem contratar infraestrutura nesta etapa.
5. Reter backups, imagens 0.3.0 e volumes de restauração até decisão de retenção. Nenhum deles foi removido.
6. Manter as limitações heurísticas de memória, retenção e verificação jornalística descritas no relatório técnico: não garantem verdade nem viralização.

**Pronto para a próxima fase quanto à infraestrutura e à preparação implantada. Não significa aprovação editorial de vídeos nem autorização para IA real, APIs pagas, publicação ou início automático da próxima fase.**

## Evidências e documentação

- [Evidências estruturadas da implantação](EVIDENCIAS_IMPLANTACAO_0_3_1.json).
- [Manifesto de código e imagens implantadas](MANIFESTO_IMPLANTACAO_0_3_1.json).
- [Implementação e testes da Fase 3.1.1](RELATORIO_FASE3_1_1.md).
- [Plano aprovado de implantação e rollback](PLANO_IMPLANTACAO_FASE3_1_1.md).
- [Relatório geral do projeto](RELATORIO_PROJETO.md).

Logs, backups, ensaio e verificação de restauração preservados no diretório privado da operação. Imagens de produção: API `12a3b2c308d4`, studio `0af9d12b973a`, web `26df7dff7bf2` (prefixos dos IDs SHA-256). Os arquivos de evidência registram os IDs completos.
