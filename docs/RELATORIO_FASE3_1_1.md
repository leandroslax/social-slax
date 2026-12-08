# Social SLAX — Fase 3.1.1

> **Atualização posterior — 05/11/2026:** a versão 0.3.1 e as migrações 004/005 foram autorizadas, implantadas e validadas em produção. Consulte [o relatório da implantação](RELATORIO_IMPLANTACAO_0_3_1.md). O conteúdo abaixo registra o encerramento anterior do desenvolvimento isolado, antes dessa autorização; suas menções a “não implantada” são históricas.

Data: 05/11/2026. Candidato: **0.3.1**, migração **005_editorial**.

## Situação da entrega

Implementação preparada no workspace e no desenvolvimento **isolado na EC2**. A aplicação pública permanece na versão **0.3.0 / 003_studio**. As migrações 004 e 005 não foram aplicadas em produção.

**Fase 3.1.1 concluída tecnicamente no escopo de desenvolvimento e simulação. Não implantada. Produção aguarda aprovação explícita.**

Esta fase prepara a produção futura: não gerou vídeos, imagens ou áudio reais, não realizou inferência real no Qwen, não chamou APIs pagas e não publicou conteúdo. Os provedores de mídia e valores financeiros utilizados nos testes são simulados. A revisão humana do vídeo real da fase anterior continua pendente.

## Arquitetura e reutilização

Reutilizados FastAPI, autenticação por sessão, RBAC, auditoria, PostgreSQL, Redis, Celery, radar/evidências/fingerprints, produções e versões de roteiro, seis motores e editor React da Fase 3.1. A coleta e classificação temática existentes alimentam o planejamento; esta fase não cria um coletor paralelo.

```mermaid
flowchart TD
  A[Radar e classificação existentes] --> B[Produção e snapshot de evidências]
  B --> C[Memória editorial e seleção]
  C --> D[Template e roteiro versionado]
  D --> E[Cenas e timeline no editor existente]
  E --> F[Retenção heurística e validação jornalística]
  F --> G[Reserva fictícia atômica]
  G --> H[Celery: pipeline de provedores mock]
  H --> I[Qualidade, rastreamento e reconciliação]
  I --> J[Revisão humana do planejamento]
  J --> K[Preparação para produção futura]
  Q[Adaptador Qwen desativado] -. teste com transporte mock .-> F
```

Não há ligação desta preparação com publicação social. A revisão positiva de planejamento não aprova vídeo nem habilita geração.

## Funcionalidades implementadas

| Área | Comportamento | Natureza da validação |
|---|---|---|
| Orquestração | Estados persistentes, idempotência, retentativas limitadas, recuperação, lease para impedir sobrescrita após cancelamento, rastreamento por etapa e auditoria | Testes de backend; PostgreSQL/Redis/Celery isolados |
| Templates | Nove temas × três estilos; gancho, estrutura, duração, cenas, ritmo, visual, movimento, legenda, voz e encerramento | 27 combinações e preservação da narração testadas |
| Retenção | Dez sinais explicados e score estrutural 0–100; estimativa de fala a 150 palavras/min | Heurística funcional; não mede retenção real nem prevê viralização |
| Memória | Hash do roteiro, similaridade lexical, fontes e fingerprints; repetição, assunto relacionado e possível atualização | Fixtures e consultas relacionais; sem banco vetorial |
| Jornalismo | Associação de afirmações a evidências, números sem apoio, possível opinião, informação antiga/futura e possíveis conflitos numéricos | Heurísticas e fixtures; revisão humana obrigatória |
| Provedores | Ordenação por disponibilidade, capacidade, tarefa, custo, latência e qualidade observada; circuit breaker e fallback | Observações e respostas simuladas; sem calibração externa real |
| Orçamento | Reserva atômica por vídeo/dia, idempotência, reconciliação e liberação ao cancelar/falhar | Concorrência real em PostgreSQL com unidades fictícias |
| Editor | Temas/estilos/plataforma, cenas, ordem, duração, descrição, tipo de mídia, efeitos, legendas, fontes, timeline e comparação de revisões imutáveis | Build e regressão Chromium desktop/mobile passaram |
| Observabilidade | Estados, tentativas, filas, espera, etapas, falhas, eventos de provedor, tokens estimados e orçamento simulado | Backend testado; sem novo serviço de monitoramento |
| Desempenho futuro | Contratos de visualizações, retenção, tempo assistido, compartilhamentos, comentários, curtidas e conclusão, vinculados às versões | Contratos testados; sem integração social ou importação de métricas |

O radar e a seleção do estúdio preservam o primeiro colocado editorial e diversificam os temas seguintes, sem ocultar política ou alterar notas. Essa lógica da Fase 3.1 integra o candidato; a produção ainda não recebeu a atualização.

## Qwen e segurança

O servidor Qwen existente foi inspecionado e preservado. O novo adaptador editorial usa o cliente local e o lock Redis existentes; não instala modelo ou outro processo de inferência.

- `AV_QWEN_ENABLED=false` e `AV_QWEN_REAL_AUTHORIZED=false` por padrão.
- Contexto limitado a 4.000 caracteres por padrão, máximo 6.000; resposta padrão de 512 tokens, máximo 640; timeout padrão de 30 s, máximo 90 s.
- Entrada tratada como dados não confiáveis, instruções separadas, resposta estruturada validada e IDs de evidência limitados aos fornecidos.
- Circuit breaker, concorrência limitada, tratamento de falhas e fallback mock; respostas inválidas não viram fatos confirmados.
- Nenhum teste de inferência real executado. Prompt injection foi exercitado com mocks; essa defesa não constitui garantia absoluta contra todas as entradas adversariais.
- Autenticação/perfis, validação de contratos, permissões de edição e revisão, auditoria, bloqueios de mídia e de gastos reais preservados.

Não foram registrados segredos neste relatório. O desenvolvimento não monta o socket Qwen nem os segredos ou volumes da produção.

## Banco de dados

Migração aditiva `005_editorial`, dependente de `004_audiovisual`:

1. `av_simulation_budget_days`: reserva e consumo diário em inteiros, valores fictícios.
2. `av_simulation_reservations`: vínculo entre execução, produção, dia e chave idempotente; reserva/reconciliação/liberação.
3. `av_editorial_plan_reviews`: parecer humano do planejamento, autor e histórico.
4. `av_simulation_runs.lease_version`: controle concorrente com default de servidor `0`, preservando linhas anteriores.

Downgrade destrutivo não faz parte do rollback. Migração testada somente em bancos descartáveis; nenhuma linha de produção foi removida ou alterada.

## APIs

Prefixo autenticado `/api/audiovisual`:

| Método e caminho | Finalidade |
|---|---|
| `GET /capabilities` | Capacidades e bloqueios explícitos |
| `GET /templates` | Temas, estilos e presets |
| `GET/POST /productions/{id}/plans` | Histórico e criação de plano |
| `PUT /plans/{id}` | Criar revisão imutável |
| `POST /plans/{id}/simulate` | Enfileirar simulação e reservar unidades fictícias |
| `POST /plans/{id}/scenes/{scene_id}/regenerate` | Preparar revisão de uma cena, sem gerar mídia |
| `GET /productions/{id}/memory` | Relações editoriais e possível repetição |
| `POST /runs/{id}/cancel` | Cancelamento seguro, editor/administrador |
| `POST /runs/{id}/review` | Parecer de planejamento, administrador; não aprova vídeo |
| `GET /observability` | Painel técnico restrito a administrador |

## Ambiente EC2 e operações realizadas

Caminho de produção confirmado pelos labels Docker: `/opt/slax-social`. Desenvolvimento: `/opt/slax-social/private/development/phase311/workspace`, projeto Compose `slax-social-dev311`, rede interna sem portas publicadas e PostgreSQL/Redis próprios. Dados de testes exclusivamente sintéticos.

Antes do desenvolvimento: 29 containers em execução, incluindo oito do Social; Nginx e Qwen compartilhados ativos. Memória disponível aproximada: 10.825 MiB de 31.552 MiB; swap já utilizada: 8.605 MiB; disco livre aproximado: 138 GiB; load de 1 minuto: 0,52. Esses valores são observações pontuais, não capacidade garantida.

Backup gerado pelo script existente: `/opt/slax-social/private/backups/slax-social-20261105T111130Z.dump`. Código anterior preservado em `/opt/slax-social/private/releases/before-phase311-source-20261105.tar.gz`. Não restaurado sobre dados atuais; antes da futura implantação é exigido backup fresco e teste isolado de restauração conforme plano.

Foi criada apenas uma imagem de ferramentas de desenvolvimento com Chromium, Node e dependências de testes. Não foram instalados pacotes no host ou novos modelos. Limites: ferramentas 1 CPU/1.536 MiB, worker 0,5 CPU/384 MiB e concorrência 1; PostgreSQL 0,25 CPU/256 MiB; Redis 0,15 CPU/96 MiB. Limite de processos das ferramentas ajustado a 512 para Chromium e Argon2 coexistirem.

## Testes e correções

- Ruff passou e **99 testes Python/API passaram** na EC2 isolada, em 19,67 s na execução final de backend. Incluem regressão das fases anteriores, autenticação/perfis, estados, idempotência, cancelamento concorrente, recuperação, revisões, templates, orçamento, memória, jornalismo, contratos, respostas inválidas e prompt injection mock. O único aviso Python foi uma depreciação preexistente de Starlette/httpx; não impediu os testes e a atualização de dependências fica fora desta mudança.
- Navegador Chromium passou duas vezes após a correção de seletores: fluxo completo com primeiro acesso, radar, estúdio, templates, oito cenas dinâmicas, reordenação, duração, revisões 2/3, comparação, simulação, rejeição, configurações e sessão. Layouts desktop/mobile sem overflow e sem erros JavaScript monitorados. Backend audiovisual dos testes usa mocks; não houve renderização real.
- Migração SQLite **003 → 005** e `alembic check` passaram com usuários/pautas preservados.
- Migração PostgreSQL preservou fixture anterior e execução criada antes da coluna `lease_version`; Alembic verificou o modelo.
- Dez competidores de reserva diária de 30 unidades com limite 100: exatamente três aceitos (90 reservadas), depois liberadas.
- Seis competidores para o mesmo vídeo, reserva 30 e limite 100: exatamente três aceitos; reconciliação de 20 por reserva resultou em 60 unidades fictícias, sem cobrança real.
- Worker Celery real e Redis do desenvolvimento executaram planejamento simulado com dez etapas; cancelamento concorrente permaneceu terminal e a aprovação de planejamento foi bloqueada para fontes não confirmadas.
- Aprovação positiva de planejamento exercitada somente com evidências sintéticas confirmadas no teste; nenhum conteúdo real aprovado.

Problemas corrigidos durante esta execução: default de migração para registros antigos; corrida entre conclusão e cancelamento; preservação do rastreamento em falhas; proteção do orçamento e vínculo da reserva ao plano; cache Vite em filesystem gravável; caminho Python portátil; diretórios Chromium graváveis; limite de threads do ambiente de testes. A regressão de navegador também exigiu seletores de combobox por papel/nome acessível.

## Compatibilidade com as fases anteriores

| Fase | Verificação nesta entrega | Limite |
|---|---|---|
| 1 — Fundação | Regressão de API e navegador: primeiro acesso, sessão, pautas, aprovação/rejeição, configurações e permissões | Fixtures isoladas; nenhum usuário real modificado |
| 2 — Inteligência | Radar, filtros, evidências, pausa de fonte, sugestão de pauta e histórico; ordenação editorial preservada | Qwen/RSS mock; sem nova coleta real nesta fase |
| 3 — Estúdio | Criação de produção/roteiro, versões, prévia de teste, rejeição, bloqueio de aprovação e histórico | Artefatos simulados; os vídeos reais de 30/45/60 s da fase anterior não foram regenerados |
| 3.1 — Preparação | Contratos antigos com defaults, presets econômicos/híbridos/premium, simulação, qualidade e regeneração preparada | Nenhuma geração real habilitada |
| Dados 003/004 | Fixtures preservadas ao migrar; coluna de lease recebe 0 para execução antiga | Bancos descartáveis; produção permanece 003 |

Compatibilidade observada no conjunto de testes, não garantia de ausência de qualquer regressão futura. O rollout público ainda precisa dos checks previstos no plano aprovado.

## Consumo observado e conferência final

Foram coletadas **632 amostras**, aproximadamente a cada 2 segundos, em duas janelas dentro de um intervalo de 41 min 36 s. Houve intervalo sem coleta entre as janelas; os valores são picos amostrados, não máximos instantâneos garantidos. A janela final inclui o fluxo de navegador aprovado.

| Medida | Observação |
|---|---|
| Memória conjunta máxima dos containers isolados | 950,6 MiB |
| CPU conjunta máxima isolada | 104,56%; 100% representa um núcleo lógico |
| Ferramentas: memória / CPU máxima | 761,2 MiB / 103,74% |
| Worker: memória / CPU máxima | 114,2 MiB / 50,48% |
| PostgreSQL de teste: memória máxima | 90,4 MiB |
| Redis de teste: memória máxima | 10,7 MiB |
| Memória disponível mínima do host | 9.835,9 MiB |
| Load de 1 minuto máximo do host | 1,70 |
| Disco livre mínimo observado | 135,45 GiB |
| Workspace de desenvolvimento, incluindo dependências | Aproximadamente 125,7 MiB |
| Backup do banco antes do desenvolvimento | 73.627 bytes |
| Build frontend | 5,37 s; JS 282,09 kB, gzip 84,71 kB |
| Navegador final com medição | Teste 21,1 s; total 27,5 s |

CPU por amostra pode ultrapassar ligeiramente o limite nominal por janelas de quota/amostragem. Os máximos de cada serviço ocorreram em instantes diferentes. O disco livre caiu cerca de 2,5 GiB entre inventário e término, incluindo imagem de ferramentas/caches e atividades compartilhadas; não é medição exclusiva da aplicação. Nenhum custo pago de API foi gerado; uso normal de disco/CPU da EC2 existente continua sujeito à sua infraestrutura AWS.

Conferência final às **12:17:17 UTC / 09:17:17 de Brasília**:

- **29/29 containers originais preservados**, mesmos IDs e horários de início. Containers sem healthcheck não foram classificados artificialmente como saudáveis.
- **8/8 serviços Social saudáveis**, PostgreSQL em `003_studio`, Redis respondeu `PONG` e imagens próprias continuam 0.3.0.
- Nginx e Qwen (`llama-server`) mantiveram os PIDs observados inicialmente.
- Worker, PostgreSQL e Redis **somente do desenvolvimento** foram parados ao encerrar; volumes, fixtures, fontes e logs preservados. Monitor temporário próprio encerrado.
- Não foi observado reinício ou mudança de saúde nos serviços monitorados. Não houve teste de carga das aplicações dos demais projetos, portanto não se afirma impacto zero absoluto de latência.

Evidências estruturadas: [EVIDENCIAS_FASE3_1_1.json](EVIDENCIAS_FASE3_1_1.json). Capturas da execução EC2 inspecionadas visualmente: [desktop](audiovisual-phase311-desktop.png) e [mobile](audiovisual-phase311-mobile.png). Logs completos preservados no diretório privado de desenvolvimento e cópias locais em `private/phase311-evidence`.

Código do workspace e candidato isolado têm manifesto SHA-256 em [MANIFESTO_CODIGO_FASE3_1_1.json](MANIFESTO_CODIGO_FASE3_1_1.json). A cópia de produção permanece deliberadamente diferente: 0.3.0/schema003, sem migrações 004/005 nem novos controles do editor. Não houve publicação de release ou commit Git nesta etapa.

## Arquivos relevantes

Novos módulos: `backend/app/audiovisual/{templates,retention,journalism,memory,budget,manager,qwen_adapter,orchestrator,performance}.py`.

Modificados: contratos, motores, planejamento, provedores, tarefas, modelos e router de `backend/app/audiovisual/`; `backend/app/config.py`, `backend/app/main.py`; editor `frontend/src/SceneWorkshop.tsx`, `Studio.tsx` e estilos; configuração Playwright, teste editorial e metadados frontend.

Outros arquivos: migração `backend/migrations/versions/005_editorial_editorial_orchestration_and_simulated_.py`; `backend/tests/test_editorial_engines.py`; `backend/Dockerfile.dev311`, `backend/Dockerfile.studio`, dockerignores; `deploy/phase311-dev.compose.yaml`, `deploy/phase311-release.overlay.yaml`; `scripts/verify-phase311-pg.py`, `scripts/verify-phase31-migration.py`, `scripts/verify-db.py`, `scripts/monitor-phase311.py`; README, relatório do projeto e documentos desta fase. A entrega inclui também os arquivos da Fase 3.1, ausentes na produção 0.3.0.

## Classificação final das entregas

- **Implementado e testado:** orquestração, templates, memória relacional, heurísticas, finanças fictícias concorrentes, editor/versionamento, permissões/auditoria, cancelamento, observabilidade, migrações isoladas e contratos de desempenho.
- **Implementado e testado somente com mocks:** adaptador Qwen, seleção/fallback de provedores externos e pipeline audiovisual preparado.
- **Implementado, sem teste real correspondente:** inferência editorial no Qwen, geração/qualidade real por provedores, faturamento e ingestão de métricas sociais. Permanecem desativados ou apenas contratos.
- **Pendente de autorização:** implantação pública e migrações 004/005. Integrações reais e Fase 3.2 fora desta entrega.

## Limitações, pendências e autorização

- Memória limitada aos 200 roteiros recentes por padrão, máximo 300. Usa versões de `Script`; alterações apenas no plano não constituem um novo roteiro nessa memória. Similaridade lexical pode produzir falsos positivos/negativos e não prova atualização relevante.
- Associação lexical de afirmações e comparação numérica são triagem; fontes correlacionadas ou incompletas podem induzir erro. Nenhum score garante veracidade.
- Tokens são estimados por caracteres; não representam faturamento ou medição do tokenizador Qwen. Observabilidade detalhada usa janela das 100 execuções mais recentes.
- Qualidade audiovisual profissional, licenças de mídia, sincronização real, TTS e desempenho de provedores não foram validados nesta fase, pois geração real é proibida neste escopo.
- Contratos de desempenho não incluem conexão/importação de redes sociais. Campos não observados permanecem ausentes ou `null`.
- Persistem pendentes a revisão humana do vídeo anterior e a escolha/validação posterior dos provedores reais.
- Implantação e migrações em produção **pendentes de autorização explícita**. Inferência real exige autorização separada. Fase 3.2 não iniciada.

## Implantação e rollback

Procedimento concreto, comandos, backup, escopo e rollback: [PLANO_IMPLANTACAO_FASE3_1_1.md](PLANO_IMPLANTACAO_FASE3_1_1.md).

A aprovação solicitada futuramente abrangerá migrações aditivas 004/005 e atualização somente dos seis serviços próprios de aplicação do Social. PostgreSQL, Redis, Nginx do host, Qwen e outros projetos permanecem preservados. Rollback de imagens para 0.3.0, mantendo esquema aditivo e dados; nenhuma restauração destrutiva automática.

## Como validar após a implantação autorizada

1. Acessar `https://social.slax.com.br` com a conta habitual e abrir Radar/Estúdio; conferir o top 1 e diversidade dos próximos temas.
2. Abrir uma produção com roteiro, acessar Planejamento audiovisual e escolher tema/estilo/plataforma.
3. Preparar plano, inspecionar fontes e avisos, reordenar cenas, ajustar duração e salvar nova revisão; comparar com a anterior.
4. Executar **Simular pipeline sem APIs**: deve informar simulação, ausência de mídia real e necessidade de revisão humana.
5. Administrador pode solicitar ajustes do planejamento; nenhuma dessas ações publica ou aprova vídeo automaticamente.

Esses novos controles não estão disponíveis no domínio público antes da implantação autorizada.
