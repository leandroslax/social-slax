# Social SLAX — Fase 3.6, etapa 1: auditoria de infraestrutura

**Data:** 06/11/2026. Evidências principais coletadas entre **11:25 e11:29, America/Sao_Paulo** (14:25–14:29UTC). **Escopo:** exclusivamente leitura; nenhuma implantação.

## 1. Resultado executivo

**Auditoria executada com acesso AWS válido.** Instância confirmada: `i-0dce308878f46f79d`, `us-east-1`, projeto em `/opt/slax-social`. Os **oito serviços permanentes Social SLAX estão running/healthy**, com os mesmos IDs e imagens registrados na implantação0.3.1. API pública e loopback informam **0.3.1**; PostgreSQL confirma **005_editorial**. O candidato local continua **0.3.5-dev/009_production35**, sem implantação.

Foram encontrados **47 containers:29 ativos e18 encerrados**,49 entradas de imagem/tag,17 volumes e24 redes. Nenhum container ativo apresenta healthcheck unhealthy;20 têm healthcheck healthy e9 não possuem healthcheck. Qwen, OpenJarvis e Nginx estão ativos; Qwen/OpenJarvis e Social respondem HTTP200. Isso não constitui validação funcional aprofundada dos outros projetos.

A comparação resolveu a antiga dúvida de sincronização3.4: **173/173 arquivos do workspace remoto3.4 correspondem ao manifesto daquela fase**, inclusive `backend/app/editorial/models.py`. Não correspondem integralmente ao candidato3.5: há17 arquivos diferentes e23 ausentes no workspace remoto3.4 em relação aos196 arquivos locais. **Nenhum arquivo foi sobrescrito.** A produção confere integralmente com o manifesto de implantação0.3.1: **113/113 hashes iguais**.

Os indicadores não mostram saturação na amostra curta, mas a EC2 é compartilhada, mantém cerca de9,74GiB em swap e o Qwen ocupa aproximadamente17,3GiB de RSS. Há uma regra de ingresso10051/TCP aberta a `0.0.0.0/0` e dois serviços systemd em falha. Esses itens foram apenas documentados.

**Parecer:** etapa de auditoria concluída com limites explícitos. Há evidência suficiente para planejar homologação isolada; **não é autorização nem comprovação de prontidão para implantar009 em produção**. PostgreSQL descartável, restauração atual, testes remotos e compatibilidade da nova release continuam pendentes. Nenhuma etapa posterior iniciada.

## 2. Documentos, método e autenticação

Foram consultados README, ROADMAP, ARCHITECTURE, DEPLOYMENT, relatórios de entrega3.5/motor/painel, sincronização3.4, relatório/manifesto/evidências da implantação0.3.1 e configurações/migrations pertinentes. Resultados antigos são históricos; os dados deste diretório registram esta auditoria.

- Perfil existente: `slaxai`; STS confirmou conta esperada `878833277726`. Sessão válida nesta execução, após renovação pelo usuário.
- Identidade retornada: principal **root** da conta. Não foram lidos arquivos de credenciais nem solicitados/expostos tokens. Recomendação: usar futuramente identidade de menor privilégio para operação recorrente; não foi alterada autenticação/IAM.
- EC2: `running`, tipo **m6i.2xlarge**,8 vCPU, zona `us-east-1a`, Ubuntu24.04, kernel `7.0.0-1014-aws`.
- SSM: **Online**, agente `3.3.4793.0`. Consultas AWS: STS, describe-instances, describe-instance-information, security groups e volume EBS.
- Comandos remotos via SSM: metadados Docker, `ss`, `/proc`, `df`, `vmstat`, `ps` sem argumentos de processos, propriedades systemd selecionadas, hashes de código/configuração, HTTP GET e leituras de banco/Redis.
- PostgreSQL: sessão `psql -X`, **BEGIN READ ONLY**, timeout de5s, SELECT de versão/migration/tabelas/tamanho e COMMIT de transação somente leitura. Nenhum CRUD, DDL ou Alembic executado no servidor.
- Redis: PING, INFO e LLEN. Não houve consumo de fila, dispatch Celery, inferência, render ou publicação.
- Configurações e ambientes completos não foram publicados; apenas flags não sensíveis explicitamente permitidas. Não houve leitura de conteúdo de secrets, certificados privados, senhas ou tokens.
- O limite de stdout SSM24KB truncou as primeiras respostas. Elas não foram tratadas como evidência completa. A coleta final foi dividida em blocos e todas as respostas utilizadas foram decodificadas e validadas integralmente.

Evidências: [identidade EC2](EC2_IDENTITY.json), [SSM](SSM_STATUS.json), [host](HOST_SNAPSHOT.json), [Docker](DOCKER_SNAPSHOT.json), [amostra final](FINAL_SNAPSHOT.json). Os detalhes brutos de transporte e coletores permanecem em `private/phase36/` no Mac; não foram instalados no servidor.

## 3. Recursos observados

| Métrica | Observação atual |
|---|---|
| CPU |8 vCPU; amostra inicial2s:5,40% ocupada,0,06% iowait |
| Amostra adicional |6 intervalos de2s; CPU entre4,08% e14,63%;12s de observação, não pico diário |
| Load1/5/15 inicial |0,324 /0,407 /0,443 |
| RAM total |30,81GiB |
| RAM disponível inicial |12,13GiB; mínimo da amostra adicional11,98GiB |
| RAM livre inicial |0,71GiB; não confundir MemFree com MemAvailable/cache recuperável |
| Swap |16GiB totais;9,74GiB usados,6,26GiB livres |
| Atividade de swap |si/so zero nos dois intervalos recentes de vmstat; primeira linha é média desde boot, não medida instantânea |
| Filesystem raiz |289,56GiB totais;156,41GiB usados;133,13GiB livres |
| EBS |300GiB gp3, criptografado;3000IOPS,125MiB/s provisionados |
| Social SLAX |Soma aproximada466,75MiB em Docker stats e0,82% CPU agregada na amostra desse comando |
| Limites Social configurados |Soma2944MiB/4,15CPU dos oito serviços; limites máximos, não reservas nem consumo atual |
| Qwen |RSS de processo aproximadamente17,31GiB; MemoryCurrent do serviço aproximadamente17,45GiB |
| Uptime do host |Aproximadamente11,14dias |

As amostras de `/proc`, vmstat, ps e Docker não são simultâneas. `%CPU` de ps é média histórica do processo, não deve ser comparado diretamente com um intervalo2s. Limites Docker do Social não limitam o Qwen compartilhado. Não foi executado benchmark/carga ou inferência; não há estimativa de capacidade para múltiplos renders. Não foram medidos picos de longo prazo, custo AWS ou uso de disco por cada volume com varredura pesada.

A diferença entre300GiB provisionados e289,56GiB do filesystem é de camadas/tamanhos observados; não foi alterada partição ou filesystem. [EBS](EBS.json) e snapshots contêm os valores originais em bytes.

## 4. Oito serviços históricos Social SLAX

Projeto Docker identificado pelos labels: `slax-social`, diretório `/opt/slax-social`. Docker atual:29.8.2. Imagens e IDs iguais aos da evidência de implantação0.3.1.

| Serviço | Imagem | Container ID curto | Saúde | RAM observada / limite |
|---|---|---|---|---|
| api |slax-social-api:0.3.1 |ff0359c480f1 |healthy |85,3/512MiB |
| worker |slax-social-api:0.3.1 |f5190eb7b747 |healthy |105,2/384MiB |
| scheduler |slax-social-api:0.3.1 |9cb12b96afca |healthy |82,38/192MiB |
| qwen-bridge |slax-social-api:0.3.1 |17d245f28db7 |healthy |13,41/64MiB |
| video-worker |slax-social-studio:0.3.1 |c35b31dfeb08 |healthy |105,9/1024MiB |
| web |slax-social-web:0.3.1 |dc66a4a39cd9 |healthy |7,66/96MiB |
| db |postgres:17-alpine |8eac4f64100e |healthy |62,43/512MiB |
| redis |redis:7.4-alpine |8d741d993963 |healthy |4,47/160MiB |

Todos apresentam contador de reinício0 no inventário. `slax-social-migrate-1` está encerrado com exit0: é tarefa pontual, **não um nono serviço permanente**. Não foi executado nesta auditoria. O Compose contém `alembic upgrade head` nesse serviço; um futuro `compose up` sobre imagens novas pode disparar migration, por isso não foi utilizado.

Dependências: banco privado e Redis sustentam API/worker/scheduler; web depende da API; worker recebe ponte Qwen por socket; video-worker possui escrita no volume de mídia e API somente leitura. O worker normal participa da rede de pesquisa; o worker de vídeo não publica portas. Não houve envio de tarefas para verificar workers, pois essa etapa é somente leitura; o estado healthy reflete os healthchecks já configurados.

## 5. PostgreSQL, Redis e migrations

**PostgreSQL17.11**, banco `slax_social`, migration atual **005_editorial**, tamanho aproximado9,28MiB,22 tabelas incluindo `alembic_version`. Versão e tabelas foram lidas diretamente, sem modificar dados.

**Redis7.4.12**, PONG, AOF habilitado, últimos estados AOF/RDB `ok`. Filas `slax-social` e `slax-video`: LLEN0 no momento da consulta. Isso mede somente essas listas; não comprova ausência de tarefas ativas/reservadas, mensagens atrasadas ou chaves de outro tipo. Nenhuma fila foi drenada.

Local: schema009 e196 arquivos do manifesto3.5 com integridade confirmada. A diferença de banco é **005→006_generation→007_platform→008_instagram_editorial→009_production35**. A migration009 adiciona `av35_script_versions` e `av35_demo_jobs`; o conjunto local possui46 tabelas com Alembic. **Nenhuma migration foi executada nem simulada contra a produção.** PostgreSQL descartável e testes de compatibilidade dessa cadeia permanecem fora desta etapa de leitura.

Não foram examinados dados pessoais das tabelas, credenciais ou conteúdo de sessões. Não houve teste de gravação com rollback, criação de banco/role ou restauração.

## 6. Nginx, Qwen e OpenJarvis

| Serviço compartilhado | Resultado |
|---|---|
| Nginx1.24.0 Ubuntu |active/running, MainPID2383149, NRestarts0; HTTPS público200 com TLS validado |
| Qwen / qwen-server |active/running, MainPID1654762, NRestarts0; `/health`200; `/v1/models`200, um modelo informado |
| OpenJarvis |active/running, MainPID1280, NRestarts0; GET local8000 retornou200 |

Qwen escuta apenas em `127.0.0.1:8080`; OpenJarvis em `127.0.0.1:8000`. A ponte Social usa rede host para alcançar o loopback, mas oferece socket Unix privado, sem nova porta TCP própria. O healthcheck da ponte também estava healthy. Não foi executada inferência ou instalada outra instância/modelo.

Flags explicitamente presentes em API/worker/video-worker: `ENVIRONMENT=production`, `AV_QWEN_ENABLED=false`, `AV_QWEN_REAL_AUTHORIZED=false`. Outras flags novas ausentes não foram tratadas como prova de configuração do candidato: as imagens produtivas continuam0.3.1.

Foram calculados hashes de `/etc/nginx/nginx.conf` e 9 virtual hosts habilitados, preservados entre as duas coletas. Nginx não foi recarregado, reiniciado ou reconfigurado. Não foi executado dump integral de configuração, para evitar exposição de dados. Resposta HTTP não comprova funcionalidade completa de todos os domínios ou autenticação OpenJarvis.

## 7. Containers, imagens, volumes, redes e portas

Inventário legível completo: [DOCKER_INVENTORY.md](DOCKER_INVENTORY.md). JSON inclui imagens efetivas, IDs, labels de projeto/serviço, health, datas, reinícios, limites, mounts, redes e bindings. Foram encontrados29 containers running e18 exited. Estados unhealthy em containers **encerrados** de desenvolvimento/projetos antigos são históricos; não equivalem a unhealthy nos oito serviços Social ativos. Não foram limpos ou reiniciados.

Os21 containers ativos de outros projetos incluem operações/dashboard, pesquisa, analytics/Airflow, trading, Robin/Ollama, Gitea, Vaultwarden, acesso remoto e Zabbix. Há9 containers ativos sem healthcheck: running indica processo ativo, não saúde funcional atestada. Consultas aprofundadas em bancos desses outros projetos não foram realizadas.

Volumes Social: `slax-social_postgres_data`, `slax-social_redis_data`, `slax-social_media_data` e `slax-social_qwen_socket`. Os demais volumes, inclusive restaurações/desenvolvimento, estão listados no inventário e foram preservados. Nomes/caminhos de mounts não são conteúdos de secrets.

Redes Social: `slax-social_internal` (interna), `slax-social_research` e `slax-social_edge`; ponte Qwen em host.17 volumes e24 redes globais foram inventariados, sem exclusão, criação ou conexão/desconexão.

**Bindings principais:**

- Social web: `127.0.0.1:18120`→8080 do container; API8000, PostgreSQL5432 e Redis6379 sem publicação no host.
- Host: Nginx80/443 em interfaces IPv4/IPv6; SSH22 escutando no host. Security group observado não contém regra de ingresso22.
- Qwen8080, OpenJarvis8000, Ollama11434, PostgreSQL de outro projeto5432 e vários painéis18000/18081–18090 permanecem em loopback;18087 aparece associado a bridge Docker. Bindings completos em HOST_SNAPSHOT/DOCKER_SNAPSHOT.
- Zabbix10051 escuta no IP privado da instância, e o security group contém regra10051/TCP para `0.0.0.0/0`, além de fontes específicas. Isso é exposição ampla **permitida pelo SG**, não uma prova de alcance externo ponta a ponta; firewall/NACL e teste remoto dessa porta não foram aprofundados.
- SG permite80/443 IPv4 publicamente e egress IPv4 amplo. Nenhuma regra foi modificada; não foi executada varredura de portas externa.

Evidências: [security groups](SECURITY_GROUPS.json), [Docker](DOCKER_SNAPSHOT.json), [listeners](HOST_SNAPSHOT.json).

## 8. Comparação local, produção e desenvolvimento

[Comparação individual de hashes](HASH_COMPARISON.json).

| Alvo | Base comparada | Iguais | Diferentes | Ausentes no alvo |
|---|---|---:|---:|---:|
| Workspace local |Manifesto atual3.5,196 arquivos |196 |0 |0 |
| Produção `/opt/slax-social` |Manifesto de implantação0.3.1,113 arquivos |113 |0 |0 |
| Produção `/opt/slax-social` |Candidato local3.5,196 arquivos |83 |26 |87 |
| Desenvolvimento `/opt/slax-social/private/development/phase34/workspace` |Manifesto3.4,173 arquivos |173 |0 |0 |
| Mesmo workspace3.4 |Candidato local3.5,196 arquivos |156 |17 |23 |

Os caminhos convencionados de workspace `phase33/workspace` e `phase35/workspace` consultados não existem. Isso não prova ausência de qualquer outro diretório de desenvolvimento em todo o host; não foi feita varredura indiscriminada de outros projetos.

**Arquivo destacado:** `backend/app/editorial/models.py` local/remoto3.4/manifesto3.4:

```text
a32da5b7143c2321a92bc0dcbdadc16ecdc570d0248cb77fcf7fca2f5c413ecb
```

A dúvida anterior sobre o estado desse arquivo está resolvida por nova leitura. Não se afirma que o antigo comando de sincronização foi responsável; o que se comprova é o estado atual igual. Isso **não** declara sincronização3.5 concluída.

Diferenças3.4↔3.5 concentram-se em configuração/main/worker, env de migrations, módulos de direitos/plataforma, testes, frontend/Studio/PlatformHub e dependências de build. Os23 ausentes incluem arquivos introduzidos no motor3.5/painel. Produção não contém diversos módulos das fases posteriores, como esperado da release0.3.1. Os113 hashes confirmam o código em disco contra a release publicada; IDs das imagens em execução também coincidem com a evidência0.3.1. Não foi exportado o filesystem das imagens para uma comparação interna completa.

Não há evidência de alteração inesperada nos arquivos comparados da release0.3.1 ou do snapshot3.4. Isso não é perícia integral do host nem prova de ausência de alterações fora das listas. Não foram enviados arquivos, rsync, builds, patches ou correções ao servidor.

## 9. Preservação comprovada nesta auditoria

- 47/47 containers conservaram ID, StartedAt, estado e contador de reinícios entre as coletas inicial/final válidas;29 continuaram ativos e18 encerrados.
- Os oito serviços Social mantêm IDs e imageIDs iguais aos registrados na implantação0.3.1.
- Os nomes dos23 containers então classificados como preservados (21 outros projetos mais db/redis Social) estão presentes e running. Essa comparação histórica por nome não certifica por si só os IDs antigos dos21 outros projetos.
- Nginx, Qwen e OpenJarvis mantiveram MainPID, ActiveState, ActiveEnterTimestamp e NRestarts durante a auditoria.
- Hashes do Nginx iguais entre início/fim; nenhuma porta, rede, volume ou serviço foi alterado por nossos comandos.

[Evidência de preservação](PRESERVATION.json). As propriedades do SO e Docker não constituem prova de ausência de qualquer evento externo instantâneo; confirmam o estado observado e não houve comando nosso de mutação de infraestrutura.

## 10. Riscos, divergências e bloqueios

| Prioridade | Achado | Consequência / dependência |
|---|---|---|
|Alta |Produção005 versus candidato009; código3.5 ausente do servidor |Exige homologação isolada da cadeia de migrations, imagens e frontend; não executar compose produtivo para “sincronizar” |
|Alta |SG10051 aberto a qualquer IPv4 |Revisar necessidade e fontes com responsável pelo Zabbix; qualquer alteração fica fora desta auditoria |
|Alta |Qwen ocupa parte expressiva da RAM; swap9,74GiB usada |Amostra sem swapping recente não garante capacidade sob render/inferência; manter concorrência1 e medir em homologação controlada |
|Média |Principal AWS root |Planejar identidade de menor privilégio sem mudar credenciais nesta etapa |
|Média |`slax-quant-smoke.service` e `systemd-networkd-wait-online.service` failed |Falhas de outros componentes identificadas; não corrigidas ou reiniciadas sem escopo próprio |
|Média |9 containers ativos sem healthcheck |Running não certifica função; inventário não substitui validação de cada projeto |
|Média |18 containers encerrados, redes/volumes/imagens de desenvolvimento e rollback |Não remover automaticamente; podem sustentar restauração e trabalho legítimo |
|Média |Backups locais existentes, sem nova restauração |Metadados não certificam integridade/recuperabilidade ou cópia externa; backup fresco/restauração isolada são gates futuros |
|Média |Snapshot remoto3.4 não contém candidato3.5 |As diferenças são esperadas, mas qualquer sincronização futura exige revisão e autorização de escrita |
|Média |Meta/Qwen real e broker/candidato não homologados |Saúde dos processos não valida providers, contratos oficiais, permissões ou qualidade de inferência |

**Bloqueios anteriores resolvidos:** autenticação AWS, inspeção interna, versão/schema produtivos e comparação dos173 hashes3.4, incluindo o modelo editorial. **Pendentes:** PostgreSQL descartável005→009, concorrência/worker reais do candidato, restauração atual, comparação funcional da release nova, credenciais/permissões e homologação Meta, revisão humana de vídeos. Essas atividades não foram iniciadas nesta etapa somente leitura.

## 11. Backups e dependências para eventual implantação

Foram lidos somente nomes, tamanhos e mtimes de arquivos em diretórios privados de backups/release; conteúdos e arquivos de credenciais não foram abertos. Exemplo observado: dump `slax-social-20261105T111130Z.dump`,73.627bytes. O diretório `/opt/slax-social/private/releases/deploy-031-20261105` e volumes de restauração ainda existem. Metadados completos estão em FINAL_SNAPSHOT.json; inventário de metadados é limitado aos12 arquivos mais recentes com extensões permitidas em cada diretório, não catálogo integral.

Antes de eventual implantação, em etapa autorizada separada:

1. Definir ambiente isolado com quotas e sem dependência de serviços de outros projetos; revisar espaço/carga antes de iniciar.
2. Validar migrations005→009 e preservação/concorrência em PostgreSQL descartável; não usar o banco produtivo para fixtures.
3. Revisar diferenças e sincronizar apenas em desenvolvimento autorizado, preservando alterações legítimas; não substituir a pasta produtiva pelo candidato.
4. Construir imagens controladas, testar API/frontend/filas e gates de publicação/provedores, com custos e inferência real desabilitados.
5. Preparar backup fresco, restauração isolada e rollback compatível com schema aditivo. Backups antigos não substituem esse gate.
6. Submeter plano de implantação específico; manter Nginx/Qwen/OpenJarvis e bancos de outros projetos fora do escopo.

O Compose local continua fixado nas imagens0.3.1; isso preserva a configuração canônica atual e **não** é configuração de implantação pronta do candidato3.5. Nenhuma alteração nesse Compose foi feita.

## 12. Limites e evidências finais

Não houve testes de aplicação com escrita, criação de dados/bancos, migrations, restart/reload, instalação global, ativação de providers, inferência, geração de vídeos, publicação ou limpeza. Os272 testes backend/cinco Playwright são resultado da Fase3.5, **não foram repetidos na produção durante esta auditoria**. Nenhuma despesa de geração foi realizada; custos preexistentes de EC2/SSM não foram consultados ou estimados como zero.

Amostras de recursos são curtas; não validam períodos de pico. Não foram verificados integralmente IAM, NACL, firewall, pacotes/CVEs, todos os certificados/domínios, credenciais Meta, integridade/restauração atual dos backups ou saúde funcional de cada aplicação de terceiro. O relatório não se apresenta como auditoria de segurança completa de todos os projetos.

Evidências principais:

- [Inventário Docker legível](DOCKER_INVENTORY.md), [Docker bruto sanitizado](DOCKER_SNAPSHOT.json), [imagens](IMAGES_SNAPSHOT.json).
- [Host](HOST_SNAPSHOT.json), [amostra final/versões/metadados](FINAL_SNAPSHOT.json), [HTTPS público](PUBLIC_HEALTH.json).
- [Hashes produção](PRODUCTION_HASHES.json), [hashes desenvolvimento3.4](DEVELOPMENT34_HASHES.json), [comparação](HASH_COMPARISON.json).
- [Preservação](PRESERVATION.json), [EC2](EC2_IDENTITY.json), [SSM](SSM_STATUS.json), [EBS](EBS.json), [SG](SECURITY_GROUPS.json).
- [Índice de integridade e documentos consultados](AUDIT_EVIDENCE.json).

**Entrega:** auditoria de leitura documentada; produção permanece0.3.1/005_editorial e candidato local0.3.5-dev/009_production35. Aguardar definição/autorização da etapa seguinte. Nenhuma implantação realizada.
