# Social SLAX — Fase 3.6, etapa 2
# Homologação isolada de banco, filas e recuperação

**Data:** 06/11/2026, America/Sao_Paulo. **Candidato:** 0.3.5-dev /009_production35. **Produção preservada:** 0.3.1 /005_editorial.

## 1. Resumo executivo e parecer

A homologação foi executada na mesma EC2, em **ambientes Docker novos e exclusivos**, usando PostgreSQL e Redis reais, dois workers Celery e dados sintéticos. O conjunto final passou em **46 verificações automatizadas**:5 de migrations/integridade,38 de integração e3 de indisponibilidade/retorno do Redis. Também passaram os ensaios de backup/restauração de banco e mídia, lock de render entre containers e migração complementar com dados legados preenchidos.

A cadeia **005→006→007→008→009** preservou as colunas e os registros anteriores. No ensaio complementar, **17 tabelas legadas preenchidas** conservaram os dados, incluindo planos, execuções, reservas financeiras simuladas e versões de lease. Não foi utilizado dump de produção como massa de teste.

Concorrência/idempotência foram exercitadas com transações PostgreSQL e dois workers reais. O máximo observado na etapa de mídia controlada foi **um render**. Falhas de processo, cancelamento e timeout foram simulados; a recuperação produziu **dois MP4s sintéticos reais de15s**, com prévia autenticada e estado `awaiting_review`, sem aprovação humana automática.

**Nenhum deploy, migration produtiva, uso de Redis produtivo para testes, inferência Qwen ou chamada paga.** Os196 arquivos do candidato permaneceram inalterados; três helpers de validação foram acrescentados. Os47 containers originais conservaram IDs, inícios, estados e reinícios; os29 originalmente ativos continuam em execução. Os **sete containers novos de teste estão parados**, com dados, backups e artefatos preservados.

**Parecer:** homologação isolada aprovada no escopo testado. Isso resolve o bloqueio de validação PostgreSQL/filas do candidato em dados sintéticos, mas **não equivale a implantação, homologação de provedores reais ou aprovação para publicar**. Nenhuma próxima etapa foi iniciada.

## 2. Capacidade e isolamento

Perfil AWS existente `slaxai` válido; instância `i-0dce308878f46f79d`, região `us-east-1`. Referência: [auditoria da etapa1](INFRA_AUDIT.md).

Antes de criar os serviços: **12,85GiB de RAM disponível**, aproximadamente133,15GiB livres em disco e load1/5/15 de0,90/0,77/0,62. A imagem de desenvolvimento existente foi sondada em container temporário sem rede; continha Python, SQLAlchemy2.0.40, psycopg3.2.9, Redis client5.2.1, Celery5.5.2, FastAPI0.162.0, httpx0.28.1, pytest9.2.0, FFmpeg/FFprobe e eSpeak-NG. Não houve instalação global ou build/download de modelos.

Namespace principal: **`slax-social-hom36-c4b856bb`**.

| Componente novo | Limite RAM | Limite CPU | Uso |
|---|---:|---:|---|
| db |384MiB |0,50 |PostgreSQL17, banco `slax_phase36_synthetic` |
| redis |128MiB |0,25 |Redis7.4, broker/backend exclusivamente sintético |
| tools |512MiB |0,50 |Migrations, API/TestClient, concorrência e inspeções |
| worker-a |384MiB |0,50 |Celery prefork, concorrência1, prefetch1 |
| worker-b |384MiB |0,50 |Segundo worker para testar admissão global |
| **Total máximo configurado** |**1792MiB** |**2,25** |Limites máximos, não consumo reservado |

O ensaio complementar usou dois containers adicionais, após parar os cinco principais: PostgreSQL256MiB/0,25CPU e tools384MiB/0,50CPU, total640MiB/0,75CPU.

Controles efetivos:

- Redes Docker **internas**, sem portas publicadas e sem montagem de socket Qwen. Não foi adicionada rede/porta a serviço existente.
- Bancos exclusivos `slax_phase36_synthetic`, `slax_phase36_restore_1c6a3d78` e `slax_phase36_legacy`. Todos pertencem a clusters de teste novos; não são bancos do container produtivo.
- Broker/backend `redis://redis:6379/0` resolve para **o Redis novo da rede de teste**. As filas `phase36-render` e `slax-video` usadas pela recuperação existem somente nesse broker. O nome `slax-video` também é utilizado pela aplicação produtiva, mas nenhum cliente de teste se conectou ao servidor Redis produtivo.
- Volumes novos, identificados pelo label exclusivo do ensaio. Nenhum volume de banco/mídia/Redis produtivo foi montado nos containers de teste.
- Snapshot de código em `/opt/slax-social/private/development/slax-social-hom36-c4b856bb/workspace`, montado somente para leitura nos containers. Bibliotecas adicionais já disponíveis no workspace3.4 foram reutilizadas em mount somente leitura; `PYTHONDONTWRITEBYTECODE=1` evita gravações nesse local.
- Ferramentas/workers com UID10001, filesystem somente leitura, capabilities removidas, limites de PIDs, CPU/RAM e tmpfs. PostgreSQL/Redis escrevem somente seus diretórios e volumes novos.
- PostgreSQL de teste usa autenticação trust **apenas na rede interna exclusiva e com dados fictícios**, sem credenciais produtivas. Não é uma configuração indicada para produção.
- Guardas impedem execução dos helpers fora de `ENVIRONMENT=test`, do marcador de isolamento e dos nomes/hosts de bancos sintéticos previstos.
- Monitor principal com interrupção restrita aos containers desse label se RAM disponível<8GiB, load1>6 ou disco livre<20GiB; lançamento exigiu RAM>8GiB, load1<4 e disco>40GiB. Nenhuma guarda precisou interromper o ensaio.

## 3. Migrations e preservação de dados

**Banco sintético principal:**

1. Criado schema005 em PostgreSQL real e inseridas fixtures de usuários, pauta, configuração e auditoria.
2. Registradas contagens e hashes dos valores de **todas as colunas originais nas21 tabelas de aplicação** da versão005, inclusive tabelas vazias.
3. Aplicadas migrations até009; as colunas novas não foram confundidas com mudanças em dados antigos.
4. Comparação antes/depois idêntica; Alembic check sem drift.
5. Confirmadas46 tabelas com `alembic_version`, migration009 e todas as chaves estrangeiras validadas. Inserção com autor inexistente foi rejeitada pelo PostgreSQL e revertida somente no banco sintético.

**Ensaio complementar de dados legados:**

Banco separado `slax_phase36_legacy`, com19 registros em17 tabelas preenchidas: usuários/pauta, radar/artigo, produção/roteiro/job/decisão, plano/execução, uso de provedor mock, orçamento diário, reserva, revisão e auditoria/configuração. Conteúdos são sintéticos; nenhum pedido editorial ou financeiro real.

A migração005→009 preservou todos os valores das colunas anteriores e suas relações. Uma reserva de700.000 unidades monetárias **simuladas** permaneceu reservada, com consumed0; a coluna nova `month` permaneceu NULL, conforme compatibilidade nullable da migration006. O lease legado2 foi preservado. Chaves estrangeiras validadas e nenhum drift de metadata. Nenhum downgrade executado.

Evidência complementar: [LEGACY_MIGRATION_AND_FINAL.json](stage2/LEGACY_MIGRATION_AND_FINAL.json). Esse ensaio demonstra preservação de dados representativos, não cobre todas as combinações possíveis do banco real.

## 4. Transações, concorrência e filas

| Teste | Resultado observado |
|---|---|
| Quatro pedidos simultâneos com a mesma chave |Um único job persistido, mesmo ID devolvido |
| Chave repetida com conteúdo incompatível |Conflito rejeitado |
| Dois claims simultâneos em PostgreSQL |Somente um admitido, usando lock do singleton |
| Dois workers e entrega duplicada |Uma execução por job; tentativas mantidas em1 nos casos controlados |
| Contador compartilhado da mídia controlada |Máximo observado1, liberado ao terminar/cancelar |
| Lock de filesystem |Lock do volume de teste mantido pelo host bloqueou novo render no worker com `renderer_busy`, antes de gerar mídia |
| Cancelamento antes de executar |Job não foi admitido |
| Cancelamento durante execução |Checkpoint detectou alteração; job permaneceu cancelado, sem conclusão indevida |
| Falha do processamento controlado |Erro persistido e job recuperável |
| Recuperação administrativa via API |Mensagem real no Redis, novo processamento e MP4 sintético real em revisão |
| Morte de filho prefork |Job durável preservado; worker substituiu o processo perdido |
| Expiração e recuperação do job perdido |Heartbeat da fixture envelhecido; manutenção reenfileirou no broker real, com segunda tentativa concluída |
| Fencing de lease antigo |Tentativa de conclusão com lease anterior afetou zero registros |
| Soft/hard timeout |Task sintética ignorou o soft timeout; hard timeout de2s encerrou somente o filho de teste |
| Disponibilidade após timeout |Nova task `slax.health` respondeu pelo Celery real |

As provas de concorrência utilizam a função de admissão/checkpoints real e uma **etapa de mídia simulada explicitamente identificada**, para manter a janela de sobreposição controlada. Separadamente, as duas recuperações passaram pelo FFmpeg/TTS/validação de vídeo reais. Não foi confundido metadado simulado com MP4 produzido.

O máximo1 foi comprovado entre workers do pipeline `production35` conectados ao mesmo banco e diretório de mídia desse ensaio. **Não coordena renderizadores legados, outros projetos ou chamadas Qwen externas ao pipeline.** Essa coexistência exige planejamento antes de habilitar múltiplos motores simultaneamente.

A expiração de lease e de sessão foi acelerada alterando timestamps **somente nas fixtures sintéticas**; não se aguardaram4min de lease/12h de sessão nem se apresentou esse tempo como latência medida de recuperação. Não houve Celery Beat, coleta RSS ou dispatch produtivo.

## 5. Autenticação, permissões, CSRF e auditoria

API FastAPI/TestClient acessou PostgreSQL e Redis reais exclusivos do teste. Foram aprovadas verificações de:

- Acesso anônimo negado, login administrativo e login dos papéis editor/leitor.
- Leitor impedido de produzir/recuperar; editor impedido de executar recuperação administrativa.
- Origem externa e marcador CSRF inválido rejeitados.
- Sessão expirada negada, reautenticação e logout/revogação.
- Presença de eventos de login e do pipeline na auditoria persistente.
- Flags/status de providers pagos e publicação mantidos bloqueados.
- Arquivo real conferido por integridade e servido em prévia autenticada.
- Nenhum job aprovado automaticamente e nenhum job ativo deixado ao encerrar o conjunto.

Os vídeos reais de teste permaneceram `awaiting_review`; o ensaio **não aprovou conteúdo nem simulou aceite humano para publicação**. A verificação de auditoria comprova eventos esperados, não armazenamento WORM ou resistência completa à adulteração.

## 6. Falha e retorno do Redis exclusivo

Depois de concluir os jobs, foi parado temporariamente **somente** `slax-social-hom36-c4b856bb-redis`, mediante validação do label e nome exclusivo. Readiness retornou503 e autenticação falhou de forma fechada com503. O container de teste foi iniciado novamente; PONG e sentinela sintética confirmaram persistência AOF. Os logs/artefatos foram preservados.

Essa prova ocorreu **sem job ativo**. Não testa todas as combinações de perda de broker durante geração, partição de rede ou janela de mensagens unacked. O Redis produtivo não foi parado, reiniciado ou utilizado para fixtures.

## 7. Backup e restauração

Dump custom do banco sintético criado, índice validado e restauração executada em **outro banco vazio exclusivo**, sem restaurar sobre origem ou produção:

| Item | Resultado |
|---|---|
| Dump |125.384bytes |
| SHA-256 |`24a69fd13a892e2c382011d2128186ac4440c1ded556c574aecdd4a255be4433` |
| Destino |`slax_phase36_restore_1c6a3d78` no cluster descartável |
| Tabelas |45 de aplicação comparadas;46 incluindo Alembic |
| Registros de aplicação |94, com contagens e hashes iguais em todas as tabelas |
| Schema/FKs |009_production35; chaves estrangeiras validadas |
| Mídia |39 arquivos restaurados em diretório novo; todos os hashes iguais |
| Arquivo de mídia |2.339.817bytes |
| Duração conjunta |4,00s para dump, restore, mídia e prova do lock |

Diretório privado preservado:

`/opt/slax-social/private/development/slax-social-hom36-c4b856bb/backup-0455147f`

Os94 registros incluem fixtures esperadas de cancelamento/falha e os resultados das tentativas de teste; não são registros produtivos. O dump e a senha/sessões sintéticas não foram incluídos nos relatórios públicos. Esse ensaio valida o procedimento com banco sintético; **não substitui backup fresco e restauração de uma cópia produtiva antes de implantação futura**.

## 8. Recursos e duração

Janela principal de monitoramento: **11:51:06–12:00:16 de Brasília**,137 amostras, aproximadamente554s incluindo preparação, espera e encerramento. O intervalo efetivo inclui custo de coleta Docker; não é amostragem contínua de cada processo.

| Métrica | Observado |
|---|---|
| Pico CPU do host nessa janela |28,96% dos8vCPU, incluindo outros projetos |
| Pico CPU somada dos containers de teste |79,76% de um núcleo lógico, em amostra Docker |
| RAM disponível mínima do host |12,24GiB |
| Pico da soma da memória Docker dos testes |508,31MiB, versus limite conjunto1792MiB |
| Pico tools |134,1MiB |
| Pico db / Redis |51,55 /5,57MiB |
| Pico worker-a /worker-b |256,2 /244,7MiB; picos individuais não simultâneos |
| Guardas de capacidade |Zero interrupções |
| OOM em containers novos |Nenhum indicado no estado final |
| Primeiro ensaio migrations |8,88s do validador |
| Integração final |62,17s do validador |
| Complemento legado |7,69s do validador; limite640MiB/0,75CPU |
| RAM disponível mínima no complemento |12,74GiB nas amostras curtas |
| Disco alocado final dos diretórios/volumes próprios |Aproximadamente138,75MiB, incluindo dados, cópias restauradas, fonte e evidências |

Os picos principais não incluem a janela posterior do complemento legado; esse ensaio tem amostras/limites próprios na evidência complementar. Não foi atribuído ao teste todo o consumo do host. Os valores de memória vêm de Docker stats, **não são RSS total de todas as árvores de processos**; não medem todos os picos subsegundo. O disco é alocação final medida com du, não pico transitório completo ou tamanho de imagens já existentes.

Não houve download de imagens, instalação global, novo modelo ou API paga de geração. **Chamadas reais de providers de IA:0; tokens externos de inferência: não aplicável; custo de API de geração:US$0.** Custos preexistentes de EC2/EBS e eventual contabilização AWS/SSM não foram apurados nem declarados gratuitos.

## 9. Falhas encontradas e correções

1. **Fixture de login com domínio `.test`:** o contrato de e-mail rejeitou a massa sintética, e a primeira execução parou na asserção de login. Foram preservados os12 checks anteriores aprovados e a asserção falha. Correção somente da fixture para domínio example.com; repetição completa com chaves `retry2-` evitou reutilizar jobs cancelados. As38 verificações finais passaram; registros da primeira tentativa não foram apagados.
2. **Helper do complemento com parâmetro `name`:** colidiu com o campo `name` do usuário e gerou TypeError antes de inserir usuários da fixture. O argumento foi renomeado `table_name`; verificou-se que não havia usuários inseridos antes de repetir. A tentativa, código e log foram preservados; não foi necessário apagar/recriar dados. O ensaio complementar passou.
3. **Diagnóstico secundário do host:** após a exceção da fixture, o hook Ubuntu apport não conseguiu localizar o script stdin do SSM. O stderr original foi preservado; não houve alteração do serviço ou instalação para contornar o erro.

WorkerLostError/TimeLimitExceeded e a falha sintética de processamento foram **injeções deliberadas**, não erros ocultados ou ignorados. O sucesso dependeu das asserções de estado/recuperação e da conclusão posterior. Nenhuma validação de segurança, fonte, direitos ou idempotência do candidato foi enfraquecida; os196 arquivos originais permanecem iguais.

Detalhes: [FIXTURE_ISSUES.json](stage2/FIXTURE_ISSUES.json).

## 10. Preservação e encerramento

Conferência final em **12:15:16 de Brasília**:

- Os47 containers originais mantiveram IDs, StartedAt, estados e contadores de reinícios; os29 originalmente ativos continuam em execução.
- Social live/readiness HTTPS200; API0.3.1. Consulta PostgreSQL produtiva **somente leitura** confirmou005_editorial.
- Qwen e OpenJarvis HTTP200; Nginx/Qwen/OpenJarvis conservaram PID, início e estado em relação à auditoria anterior. Hashes das configurações Nginx iguais.
- Sete containers próprios de testes encerrados: cinco principais e dois complementares. Rede/volumes/dumps/mídias e logs mantidos para inspeção; nenhum prune, exclusão ou downgrade.
- Redis de teste e os dois containers complementares foram reiniciados deliberadamente durante os respectivos ensaios. **Nenhum container/serviço produtivo foi parado ou reiniciado.**
- Nenhuma migration produtiva, fila Redis produtiva, volume compartilhado de dados, deploy, inferência ou publicação.

Comprovação: [PRESERVATION_AFTER_COMPLEMENT.json](stage2/PRESERVATION_AFTER_COMPLEMENT.json). Endpoints e identidades preservadas não comprovam ausência de todo microimpacto de CPU/latência em host compartilhado; não foi executado monitor de SLA completo de cada projeto.

## 11. Código, evidências e reprodução

Criados apenas helpers de homologação e documentação:

- `scripts/validate-phase36-integration.py`: migrations, transações, API, fila, falhas e Redis; recusa o banco produtivo.
- `scripts/phase36_tasks.py`: tasks sintéticas de execução controlada, timeout e queda de filho; **não importado pelo worker produtivo**.
- `scripts/validate-phase36-legacy-migration.py`: preservação de relações/dados005 preenchidos em outro PostgreSQL sintético.
- Este relatório e evidências em `docs/phase36/stage2/`; README/ROADMAP atualizados.

Ruff e compilação dos três scripts passaram. Os196 arquivos do candidato3.5 continuam inalterados; inicialmente foram transferidos198 arquivos (candidato+dois helpers), e o complemento acrescentou o terceiro helper: **199 arquivos locais/remotos correspondentes ao final**. A correção do helper de autenticação foi registrada, sem mudar a aplicação ou o workspace3.4 de origem. Não houve sincronização para a pasta produtiva.

Evidências:

- [Resumo de testes](stage2/TEST_SUMMARY.json) e [verificações/medições completas](stage2/VALIDATION_EVIDENCE.json).
- [Dados legados e estado final](stage2/LEGACY_MIGRATION_AND_FINAL.json).
- [Preservação final](stage2/PRESERVATION_AFTER_COMPLEMENT.json) e [integridade da fonte](stage2/SOURCE_INTEGRITY.json).
- [Índice de hashes e evidências](stage2/EVIDENCE_INDEX.json).

Logs completos, dumps e monitor bruto permanecem no diretório privado remoto do namespace; o monitor bruto principal tem SHA-256 `de702046b0c5792dd0ba332af9dcafd8ddeb061077f7c8b03de763c73fdb10f4`. Dados sensíveis de autenticação sintética ficaram fora dos exports. Coletores e transportes locais estão em `private/phase36-stage2/`.

Reprodução exige **novo ambiente sintético autorizado**, com rede/volumes próprios, limites e os guards dos helpers; não executar os scripts apontando a bancos/filas existentes. O ambiente foi parado ao terminar. Os272 testes backend/cinco Playwright da3.5 são históricos e não foram contabilizados novamente nesta etapa; o foco aqui foram integrações reais de banco/fila e recuperação.

## 12. Limitações e recomendações

- Não houve homologação da imagem final de release: foi reutilizada a imagem de desenvolvimento existente com snapshot do código e dependências adicionais montadas somente leitura. Build reprodutível da release continua sendo gate futuro.
- O banco inicial é sintético. Migrations/restauração com cópia produtiva sanitizada, volume/tempo representativos e plano de rollback atualizado ainda precisam de etapa específica antes de deploy.
- Redis foi interrompido sem jobs ativos; faltam partições prolongadas, falha do host inteiro, perda de disco e todos os cenários de entrega/reentrega sob outage. Não foi realizado teste de alta disponibilidade.
- Beat/manutenção periódica de longa duração não foi ativado; manutenção foi chamada explicitamente para o caso de recovery. Filas distintas/legadas e renderizadores de outros projetos não compartilham automaticamente o lock3.5.
- Direitos, fontes e veracidade não são homologados por conteúdo sintético. Meta real, Qwen real, produção profissional e revisão humana continuam pendentes; nenhuma inferência foi necessária a esta prova.
- A auditoria de segurança ampla, regra10051/IAM e serviços systemd previamente em falha permanecem fora desta etapa e não foram alterados.
- As observações de recursos são amostras curtas e não garantem operação em pico. Manter concorrência1, limites e guardas antes de qualquer benchmark futuro.

**Recomendação:** seguir apenas mediante autorização para a próxima etapa, priorizando build/candidato de release, homologação com dados representativos, backup/restauração fresca e compatibilidade com schema aditivo. Manter providers pagos, publicação e inferência real desabilitados. Esta entrega não implanta nem autoriza ativação do motor em produção.
