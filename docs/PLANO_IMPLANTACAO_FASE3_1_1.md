# Social SLAX — plano de implantação e rollback da Fase 3.1.1

Data: 05/11/2026. **PLANO APROVADO E EXECUTADO.** Resultado: [relatório de implantação 0.3.1](RELATORIO_IMPLANTACAO_0_3_1.md).

Os comandos abaixo foram a referência aprovada. Na execução, as imagens candidatas foram promovidas para tags 0.3.1 e o Compose principal foi atualizado, sem dependência obrigatória de overlay. Backups frescos, restauração isolada e ensaio do código anterior sobre esquema 005 passaram. Regras de autorização abaixo permanecem relevantes para novas operações, sem invalidar a autorização já concedida para esta implantação.

## Escopo concreto para aprovação

Implantar a preparação audiovisual das Fases 3.1 e 3.1.1 na aplicação existente, aplicar as migrações aditivas **004_audiovisual e 005_editorial**, e atualizar somente API, worker, scheduler, ponte própria Qwen, worker de vídeo e frontend do Social.

Não atualizar/recriar PostgreSQL ou Redis de produção; não reiniciar/reconfigurar Nginx do host ou o servidor Qwen; não alterar outros projetos, DNS, portas, credenciais ou contas sociais. Não executar inferência real, geração de mídia, APIs pagas ou publicação. O adaptador editorial Qwen ficará desativado por padrão.

## Estado e caminhos confirmados

- Projeto implantado: `/opt/slax-social`, identificado pelos labels Docker.
- Produção anterior: imagens 0.3.0 e migração 003_studio.
- Desenvolvimento isolado: `/opt/slax-social/private/development/phase311/workspace`.
- Projeto Compose de testes: `slax-social-dev311`, rede interna, sem portas publicadas, banco/Redis próprios e dados sintéticos.
- Backup pré-desenvolvimento: `/opt/slax-social/private/backups/slax-social-20261105T111130Z.dump`.
- Código anterior preservado: `/opt/slax-social/private/releases/before-phase311-source-20261105.tar.gz`.
- Baseline pré-desenvolvimento: 29 containers em execução; arquivo privado em `private/development/phase311/baseline.json`.

Os valores acima foram inspecionados nesta execução, mas devem ser conferidos novamente antes da implantação. O backup feito antes do desenvolvimento não substitui backup fresco após eventuais alterações de usuários.

## 1. Pré-condições

1. Obter aprovação explícita para o escopo acima, conforme item 13 do pedido do usuário.
2. Conferir relatório final, hashes do candidato e testes na EC2 isolada.
3. Conferir CPU, RAM, disco, saúde e filas atuais. Aguardar os jobs próprios em andamento; não purgar filas globais.
4. Preservar nova baseline dos containers e processos Qwen/Nginx. Verificar as imagens anteriores e acesso ao rollback.
5. Gerar backup atualizado do banco e arquivo de mídias em modo de leitura; validar o índice dos arquivos e guardar checksums. Restaurar a cópia em ambiente isolado antes de depender dela operacionalmente.
6. Confirmar que não há alterações do usuário que seriam sobrescritas na sincronização. Não copiar `private`, `secrets`, `.env`, caches, dependências ou fixtures para execução em produção.

## 2. Construir candidatos exclusivos

Com recursos limitados e sequencialmente, a partir da cópia revisada de desenvolvimento:

```sh
cd /opt/slax-social/private/development/phase311/workspace
DOCKER_BUILDKIT=0 docker build --memory 768m --cpu-quota 100000 --cpu-period 100000 \
  -t slax-social-api:phase311-candidate-20261105 backend
DOCKER_BUILDKIT=0 docker build --memory 768m --cpu-quota 100000 --cpu-period 100000 \
  --build-arg API_BASE_IMAGE=slax-social-api:phase311-candidate-20261105 \
  -f backend/Dockerfile.studio -t slax-social-studio:phase311-candidate-20261105 backend
DOCKER_BUILDKIT=0 docker build --memory 768m --cpu-quota 100000 --cpu-period 100000 \
  -t slax-social-web:phase311-candidate-20261105 frontend
```

Esses comandos são parte do plano, não prova de imagens construídas. Não reutilizar a tag 0.3.0 como destino. O `ARG API_BASE_IMAGE` impede que o worker de mídia candidato herde acidentalmente o backend antigo. O browser/Node e as dependências extras da imagem `Dockerfile.dev311` são exclusivos de testes e não entram na imagem runtime da API.

## 3. Preparar release e migrar

Depois do backup e da aprovação, sincronizar somente os arquivos revisados para o diretório do Social, preservando configurações privadas e guardando a versão anterior. Não usar exclusão global ou `rsync --delete` sem revisão.

Copiar o overlay revisado `deploy/phase311-release.overlay.yaml`. Validar a configuração sem imprimir credenciais:

```sh
cd /opt/slax-social
docker compose -f compose.yaml -f deploy/phase311-release.overlay.yaml config --quiet
```

A migração 004 cria os planos, execuções e eventos da preparação 3.1. A 005 acrescenta três tabelas de orçamento/revisão e o campo `lease_version`, com default no servidor para preservar execuções antigas. Não remove dados ou altera tabelas da fundação.

**Somente após aprovação**:

```sh
docker compose -f compose.yaml -f deploy/phase311-release.overlay.yaml run --rm --no-deps migrate
docker compose -f compose.yaml -f deploy/phase311-release.overlay.yaml up -d --no-deps \
  api worker scheduler qwen-bridge video-worker web
```

Não executar `down -v`, prune global, downgrade ou restart de serviços compartilhados. A ponte é um serviço próprio do Social; sua atualização não reinicia o modelo. O proxy web usa DNS Docker dinâmico e não exige reload do Nginx do host. Haverá breve troca dos containers próprios: não prometer interrupção zero sem mecanismo de troca redundante.

## 4. Validação pós-implantação

- Readiness, autenticação, RBAC, CSRF, sessão existente, radar, pautas, auditoria e configurações.
- Schema 005, tabelas adicionais, privilégios da role da aplicação e acesso protegido aos arquivos antigos.
- Catálogo de 27 templates, edição/timeline/revisões, análise de retenção, memória e pré-checagem jornalística.
- Simulação com saída explícita de mídia inexistente e cobrança real zero; nunca chamar endpoints de geração real como smoke test.
- Qwen editorial novo desativado; não testar inferência sem autorização separada.
- Tarefas, heartbeat, filas, cancelamento, orçamento simulado e observabilidade, sem apagar registros.
- Frontend autenticado desktop/móvel. Testes de escrita devem usar transação revertida ou dados reais autorizados; não inserir notícias fictícias na base principal.
- Os 21 containers de outros projetos mais PostgreSQL/Redis do Social devem preservar IDs e horários de início. Os seis serviços próprios aprovados terão atualização esperada.
- Processos Nginx/Qwen do host preservados. Observar CPU, RAM, swap, disco e saúde por uma janela operacional após a troca.

Registrar o resultado separadamente como implantação. Código ou teste em desenvolvimento não equivalem a publicação da nova versão.

## 5. Rollback

Critérios: migração falha, endpoints/regressões indisponíveis, filas bloqueadas ou impacto de recursos não controlado.

1. Suspender novas simulações próprias e aguardar/cancelar suas execuções de forma auditada. Não purgar Redis nem interromper jobs de outros projetos.
2. Reaplicar somente as referências de imagens anteriores 0.3.0 para os serviços próprios do Social e a configuração anterior guardada. Não recriar db/redis nem host Nginx/Qwen.
3. **Manter o schema aditivo 004/005**: o backend anterior ignora as tabelas extras, e o default de `lease_version` permite compatibilidade de inserção. Não remover tabelas ou decisões novas para reverter código.
4. Revalidar autenticação, pautas, radar, arquivos, filas e saúde. Conservar logs e dados do incidente.
5. Se for necessário restaurar dados, restaurar primeiro o backup em banco/volume separados. Substituir o banco principal ou descartar registros exige autorização específica; nunca restaurar por cima automaticamente.

A preparação de rollback é operacional; o retorno de código foi desenhado, mas não será ensaiado trocando produção sem autorização. Não prometer reversibilidade de dados por meio de downgrade.

## 6. Encerramento do ambiente de testes

Parar apenas worker, banco e Redis do projeto `slax-social-dev311` quando os testes terminarem. Preservar workspace, logs, volumes de testes e backups para auditoria; não remover dados ou artefatos aprovados. Nenhum novo serviço de monitoramento permanente é instalado.

A aprovação de implantação não autoriza a Fase 3.2, APIs pagas, inferência real ou publicação. Essas decisões continuam separadas.
