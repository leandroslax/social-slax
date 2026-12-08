# Relatório completo — Social SLAX


Data: 04/11/2026, fuso America/Sao_Paulo. Release da aplicação: 0.2.0.
Domínio: https://social.slax.com.br. Projeto interno: slax-social.

## 1. Resumo executivo e estado do projeto

A Fase 0 auditou a EC2 compartilhada. A Fase 1 implantou a central editorial com autenticação,
equipe, RBAC, pautas, aprovação humana e auditoria. A Fase 2 acrescentou coleta RSS regional,
agrupamento de assuntos, evidências rastreáveis, sugestões pelo Qwen existente e automação
exclusivamente da coleta. Não foram instalados modelos nem contratados serviços pagos.
Publicação, vídeos e autonomia editorial não foram iniciados.

A migração 002_intelligence foi aplicada sem apagar ou alterar os registros anteriores da Fase 1.
Um administrador existente foi preservado. No início da atualização havia zero pautas;
verificações transacionais de conversão e aprovação foram integralmente revertidas ao terminar.

## 2. Funcionalidades implementadas

| Recurso | Implementação | Validação |
|---|---|---|
| Autenticação, RBAC e fluxo da Fase 1 | Preservados | Testes de regressão e integração PostgreSQL |
| Radar regional | Florianópolis/SC, filtros por região/categoria e prévia no dashboard | API, navegador e coleta real |
| Coleta assíncrona | Celery/Redis, scheduler de quatro horas e acionamento manual | Tarefa real e configuração de periodicidade |
| Deduplicação | URL canônica, remoção de rastreadores, hash de título/trecho por fonte | Testes locais de repetição e atualização |
| Recorrência | Agrupamento aproximado de títulos em janela de 72 horas | Testes locais; 35 registros reais agrupados em 33 assuntos |
| Pontuação editorial | Região + atualidade + recorrência, com componentes explícitos | Testes de limites, datas e ausência de popularidade inventada |
| Evidências | Feed consultado, link de referência, trecho, grupo, datas e hash | API/local e integração real |
| Verificação | Quatro estados, alertas heurísticos e registro humano versionado | Testes de independência, cópias e mudança de evidências |
| Qwen local | Resumo, títulos, comparação, categoria e palavras-chave | Contrato/falhas simulados e uma análise real concluída |
| Conversão em pauta | Rascunho sensível, sem aprovação herdada | Navegador local e PostgreSQL com rollback |
| Histórico e auditoria | Coletas, análises, erros e decisões humanas | API, navegador e registros reais |
| Proteções | SSRF, XML, limites, contexto, concorrência, timeout e guarda CPU/RAM | Testes automatizados e inspeção de implantação |

Os testes de navegador usam notícias e IA explicitamente sintéticas em banco descartável.
Essas fixtures não foram executadas na EC2 nem inseridas no banco principal.

## 3. Arquivos criados e modificados

Criados:

- `backend/app/intelligence/__init__.py`: pacote da inteligência.
- `models.py`: persistência de fontes, artigos, tendências, jobs, análises e revisões.
- `fetch.py`: HTTPS limitado, validação de DNS/IP, conexão fixada e robots.txt.
- `feeds.py`: RSS/Atom/RDF, saneamento, URL canônica, datas e classificação editorial inicial.
- `service.py`: agrupamento, pontuação, evidências, revisão e conversão.
- `qwen.py`: cliente privado, contrato JSON, métricas e guarda de recursos.
- `tasks.py`: coleta, análise, cache, locks e tarefa periódica.
- `router.py`: endpoints autenticados e permissões.
- `bridge.py`: ponte por socket Unix para o Qwen existente.
- `backend/migrations/versions/002_intelligence_intelligence.py`: migração aditiva e cadastro inicial de fontes.
- `backend/migrations/script.py.mako`: template de novas migrações, com downgrade destrutivo bloqueado.
- `backend/tests/test_intelligence.py`: testes da Fase 2.
- `frontend/src/Radar.tsx`: radar, fontes, evidências, sugestões, revisões e histórico.
- `scripts/verify-phase2.py`: integração PostgreSQL/API com rollback integral.
- `docs/radar-desktop.png`, `docs/radar-mobile.png`: inspeção de layout com fixtures locais.
- Este relatório.

Modificados:

- Backend: `app/main.py`, `app/config.py`, `app/worker.py`, `Dockerfile`, `requirements.txt`, `requirements.lock`, `migrations/env.py`.
- Frontend: `src/main.tsx`, `src/styles.css`, `package.json`, `package-lock.json`, `playwright.config.ts`, `tests/editorial.spec.ts`.
- Operação: `compose.yaml`, `scripts/serve-test.py`, `scripts/verify-db.py`.
- Documentação: `README.md`, `ARCHITECTURE.md`, `DEPLOYMENT.md`, `ROADMAP.md`.

Não foram alterados os virtual hosts, certificados, configurações ou código dos outros projetos.

## 4. Banco de dados

Migração: `001_foundation` → `002_intelligence`.

| Nova tabela | Finalidade |
|---|---|
| `radar_sources` | Cadastro, cobertura, grupo editorial, condições de uso, intervalos e estado de coleta |
| `radar_trends` | Assunto agrupado, categoria, região, verificação, alertas e vínculo com pauta |
| `radar_articles` | URL única, fonte, trecho, publicação informada, consulta e hash |
| `research_jobs` | Solicitação, estado, falhas e resultado operacional de coleta/análise |
| `radar_analyses` | Resultado Qwen, IDs de evidência, modelo, duração e tokens informados pelo provedor |
| `radar_verification_reviews` | Histórico de revisão humana com evidências e fingerprint |

Índices cobrem região/última observação, vínculos fonte/tendência e estado de jobs.
URLs de artigos e feeds têm unicidade. As tabelas anteriores não sofreram alteração estrutural.
A aplicação continua usando role PostgreSQL sem superusuário ou permissão de criar bancos.

Backup anterior: `private/backups/slax-social-20261104T200126Z.dump` na EC2.
Release anterior preservada em `private/releases/before-phase2-20261104.tar.gz` e imagens 0.1.0.
Backup posterior: `private/backups/slax-social-20261104T202157Z.dump`, restaurado com sucesso em
`slax_social_phase2_restorecheck_20261104`, mantido separado do banco principal.

## 5. APIs implementadas

Todas as rotas abaixo exigem sessão da Fase 1. Escritas exigem Origin exato e cabeçalho de proteção.

| Método e rota | Permissão | Finalidade |
|---|---|---|
| GET `/api/radar/sources` | Leitor/editor/admin | Consultar fontes e estado de coleta |
| POST `/api/radar/sources` | Admin | Adicionar fonte e região |
| PATCH `/api/radar/sources/{id}` | Admin | Pausar ou retomar fonte |
| POST `/api/radar/collect` | Editor/admin | Enfileirar coleta, respeitando cooldown |
| GET `/api/radar/trends` | Todos autenticados | Filtrar, priorizar e paginar tendências |
| GET `/api/radar/trends/{id}` | Todos autenticados | Evidências, sugestões e revisões |
| POST `/api/radar/trends/{id}/analyze` | Editor/admin | Enfileirar análise Qwen |
| POST `/api/radar/trends/{id}/verification` | Admin | Registrar revisão humana |
| POST `/api/radar/trends/{id}/convert` | Editor/admin | Criar rascunho ligado à tendência |
| GET `/api/radar/jobs` | Todos autenticados | Últimas operações |
| GET `/api/radar/jobs/{id}` | Todos autenticados | Estado de operação |
| GET `/api/radar/analyses` | Todos autenticados | Histórico paginado de análises |

As APIs da Fase 1 permanecem disponíveis. O dashboard informa fase 2 e mantém publicação desabilitada.

## 6. Fontes de notícias

| Fonte | Feed integrado | Grupo editorial |
|---|---|---|
| Notícias da UFSC | https://noticias.ufsc.br/feed/ | Universidade Federal de Santa Catarina |
| Governo de SC | https://noticias.sc.gov.br/feed/ | Governo de Santa Catarina |
| Agência Brasil | https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml | Empresa Brasil de Comunicação |

As três responderam na EC2 e foram processadas pelo coletor real. Governo de SC e UFSC dão cobertura
editorial catarinense; menções a Florianópolis recebem prioridade adicional. Agência Brasil amplia a
comparação nacional. Não há estimativa inventada de popularidade ou engajamento.

A primeira coleta real registrou: **35 entradas novas, 33 assuntos, 15 entradas antigas descartadas,
três fontes bem-sucedidas e nenhuma fonte com falha**. A triagem inicial não confirmou fatos automaticamente.
Os vínculos entre grupos editoriais são configurados; independência real e eventual republicação de releases
precisam de análise humana. Hashes idênticos nunca contam duas vezes como corroboradores independentes.

`robots.txt`: Governo de SC permitiu o feed; UFSC retornou 404 (sem política publicada nesse caminho);
Agência Brasil informou Crawl-delay de dez segundos, respeitado antes da leitura do RSS.
ETag/Last-Modified são enviados quando disponíveis; 429/503 respeitam espera com limite conservador.

O endereço testado de RSS da Defesa Civil falhou no diagnóstico; não foi integrado. Não foi validado feed
adequado da Prefeitura de Florianópolis. Não houve scraping desses portais nem contorno de bloqueios.
Ler RSS não concede licença para republicar artigos completos, imagens ou conteúdo de terceiros.

## 7. Integração Qwen

Modelo existente: `Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf`, via llama.cpp local.
O processo existente foi reutilizado; nenhum segundo modelo foi carregado.

Caminho: worker → socket Unix privado `/run/qwen/social.sock` → ponte do projeto → loopback do host.
A ponte não expõe TCP, não recebe secrets de banco e só permite health/models/chat-completions.
O uso de rede do host fica restrito a esse pequeno processo de encaminhamento; o worker não usa rede do host.

Parâmetros:

- Timeout de leitura Qwen: 90 segundos; conexão local: três segundos.
- Uma análise Social por vez, worker com concorrência 1 e lock Redis.
- Até cinco trechos, 450 caracteres por trecho e títulos limitados; contexto muito abaixo dos 8192 tokens disponíveis.
- Saída padrão até 512 tokens; teto de código 640; temperatura 0,2; sem streaming.
- Até oito novas tentativas por janela horária e 32 por dia em America/Sao_Paulo.
- Análises bem-sucedidas são reaproveitadas enquanto o fingerprint das evidências for igual.
- Antes de nova inferência: recusar carga média do host acima de 4 ou memória disponível abaixo de 2 GiB.
- JSON validado por schema; IDs não fornecidos na entrada invalidam a resposta.
- Fontes são dados não confiáveis. O modelo não recebe ferramentas, credenciais ou autorização de publicação.

Análise real concluída: **40.886 ms**, **439 tokens de entrada**, **332 tokens de saída**,
uma evidência registrada e todos os campos esperados recebidos. Os valores de tokens vieram da API;
não foram estimados. O sucesso técnico do contrato não valida a verdade de todas as afirmações da IA.

## 8. CPU, memória e disco observados

Instância: m6i.2xlarge, oito vCPU, aproximadamente 30,8 GiB de RAM, EBS gp3 criptografado de 300 GiB.

Amostra de cinco segundos durante análise real: processo Qwen em **399,8% de um núcleo**
(aproximadamente quatro núcleos), CPU global do host **58,4%**. RAM residente do Qwen:
20.499.784 KiB, aproximadamente **19,55 GiB**. O processo já existia; não representa um segundo modelo.

Após coleta/análise, Docker reportou aproximadamente:

| Serviço | Memória observada | Limite configurado |
|---|---:|---:|
| Web | 7,48 MiB | 96 MiB |
| API | 70,14 MiB | 512 MiB |
| Worker | 123,1 MiB | 384 MiB |
| Ponte Qwen | 13,42 MiB | 64 MiB |
| Scheduler | 78,47 MiB | 192 MiB |
| PostgreSQL Social | 62,72 MiB | 512 MiB |
| Redis Social | 4,23 MiB | 160 MiB |

Total aproximado: **460 MiB**, com teto somado de **1,88 GiB** para os serviços permanentes do Social.
Migração/builds são temporários; builds limitados a uma CPU e 768 MiB.
O host continuou com aproximadamente 10 GiB disponíveis, swap em 7,8 GiB e 141 GiB livres em disco.
São amostras curtas; não equivalem a teste prolongado de capacidade ou carga concorrente de todos os projetos.
O limite CPU do worker não limita a inferência no processo Qwen externo; a guarda de carga é preventiva.

## 9. Testes e verificações

| Verificação | Resultado e alcance |
|---|---|
| Testes Python/API | 42 testes passaram: os dez anteriores e 32 casos da inteligência, incluindo parametrizações |
| SSRF | IPs privados/metadata/loopback, DNS privado, pinning de IP e redirecionamento entre hosts bloqueados |
| Parser | RSS/Atom, HTML removido, XML externo rejeitado, tamanho/datas inválidas controlados |
| Deduplicação | Mesma URL/hash, repetição, atualização, agrupamento e cópia entre grupos testados localmente |
| Verificação | Confirmação insuficiente recusada; revisão humana e invalidação por evidências novas testadas |
| Qwen simulado | Contrato, IDs inventados, timeout, cache e métricas testados |
| Qwen real | Health no socket e análise de 40,9 s concluídos na EC2 |
| Regressão PostgreSQL/API | Login/sessão, dashboard, fontes, radar, conversão, revisão, aprovação, CSRF e RBAC passaram em transação revertida |
| Navegador | Fluxo completo da Fase 1 + radar, filtro regional, evidências, IA simulada, conversão, fontes/histórico e mobile passaram |
| Build e lint | TypeScript/Vite e Ruff aprovados |
| Segurança de dependências | Auditorias pip/npm sem vulnerabilidades conhecidas reportadas |
| Dados sintéticos | Restritos aos testes locais; verificação transacional real não persistiu sessões/pautas/aprovações |
| Migração | Testada em SQLite com Alembic check e aplicada em PostgreSQL sem perda de dados anteriores |

As simulações testam tratamento de falhas sem causar indisponibilidade deliberada no serviço Qwen ou nas fontes.
A suíte emite aviso de depreciação Starlette/httpx no TestClient; não houve falha por esse aviso.
Não foi feito teste destrutivo, de invasão amplo ou benchmark de centenas de usuários.

## 10. Erros encontrados e correções

- Faltava o template do Alembic para autogeração: acrescentado template e conferida migração aditiva.
- Crawl-delay EBC de dez segundos excedia o orçamento inicial de cinco: orçamento ampliado para até 30 s,
  respeitando limite total da rodada e o timeout da tarefa; fontes com espera maior são recusadas.
- Pacote excedeu o limite de 97 KB do SSM: transferência dividida em duas partes, sem bucket ou serviço pago.
- Dois seletores do teste de navegador estavam inadequados para desktop/combobox: corrigidos e suíte passou.
- Datas SQLite de fixtures perdiam timezone: respostas da inteligência normalizadas em UTC e renderizadas em Brasília.
- Respostas concorrentes de filtros podiam chegar fora de ordem: sequenciamento evita sobrescrever resultados novos.
- Jobs antigos podiam bloquear nova tentativa: solicitações com mais de 15 minutos são encerradas antes de repetir.
- Risco de nova inferência em host ocupado: adicionada guarda de carga e memória, com testes próprios.

## 11. Pendências e itens não testados em longa duração

Implementado e testado: radar, coleta real de três fontes, integração Qwen real, evidências,
permissões, conversão, aprovação humana, fluxo web e limites com falhas simuladas.

Implementado, mas ainda sem observação de longa duração: repetição automática após quatro horas reais,
operação contínua por dias, recuperação após queda da EC2, alterações futuras nos feeds e carga concorrente
intensa de outros projetos. A tarefa/configuração periódica é validada sem esperar quatro horas no chat.

Pendentes: fontes municipais adicionais verificadas, comparação semântica mais profunda com acesso
licenciado a artigos completos, busca ativa de fontes externas por afirmação, retenção/purga aprovada,
backup automático externo, relatórios financeiros e interface para editar todos os limites técnicos.
Essas pendências não autorizam scraping, exclusão de dados ou contratação automática.

## 12. Riscos e limitações

- RSS pode estar incompleto, atrasado ou mudar de formato; todos os fatos não são confirmados por trechos.
- Semelhança de título pode juntar assuntos distintos; divergência numérica pode ser uma atualização legítima.
- Mesmo grupos distintos podem reproduzir o mesmo release com paráfrases; a heurística não comprova independência.
- O estado confirmado depende do registro responsável de um administrador, não de uma garantia do software.
- IA pode alucinar ou sofrer influência do texto da fonte; saída validada e IDs corretos não provam correção semântica.
- Qwen é compartilhado com outros projetos; locks do Social não governam seus outros clientes.
- Scheduler único usa arquivo temporário; ao reiniciar, o intervalo de quatro horas começa de novo.
- Até seis fontes por rodada; expansão a 20 implica rotação e pode aumentar a demora de cobertura.
- Listagem de ranking considera as 600 tendências mais recentemente observadas por filtro; histórico permanece no banco.
- Não há purga automática de artigos/auditoria, nem backup fora do EBS nesta entrega.
- Riscos preexistentes da auditoria (Zabbix público e serviços de outros projetos em falha) permanecem fora do escopo.

## 13. Recomendações para a Fase 3

Antes de escalar vídeos, medir renderização FFmpeg/TTS com um vídeo de 30–60 s e limitar concorrência a um.
Evitar renderização pesada junto de inferência Qwen. Reutilizar a revisão humana e os vínculos de evidência
na passagem de pauta para roteiro. Guardar licenças de mídia/narração e impedir assets sem autorização.
Validar armazenamento, retenção e restauração antes de acumular vídeos. Não contratar TTS ou mídia paga
por padrão. Incluir validação de duração, orientação 9:16, áudio, legendas e prévia antes de qualquer publicação.
A Fase 3 não foi iniciada e depende de nova instrução.

## 14. Validação pelo usuário

1. Abra https://social.slax.com.br e entre com o usuário da Fase 1; não há senha nova.
2. Confira a prévia de assuntos catarinenses no dashboard e abra Radar de tendências.
3. Alterne Santa Catarina e Florianópolis; veja categoria e componentes da pontuação.
4. Abra evidências: confirme atribuição, trecho, data, feed consultado e link da matéria.
5. Em Fontes, confira as três integrações. Coletar fontes respeita o intervalo e pode apenas registrar fontes em espera.
6. Solicite Analisar com Qwen. O resultado disponível pode vir do cache; veja duração, tokens, modelo e limites.
7. Gere rascunho, abra Pautas e aprovação e confira que continua sem verificação/aprovação herdada.
8. Como administrador, selecione evidências e registre uma revisão humana; uma única fonte não permite estado confirmado.
9. Veja Histórico de análises e Registro de atividades. Com perfil leitor, confirme que as ações de escrita estão bloqueadas.
10. Não aprove conteúdo apenas pela pontuação ou sugestão da IA. Esta versão não publica em redes sociais.

## Registro final de implantação

- Release 0.2.0 implantada em https://social.slax.com.br; schema 002_intelligence.
- Três fontes reais, 35 entradas RSS e 33 assuntos; nenhuma notícia sintética em produção.
- Uma análise Qwen real concluída; nova solicitação do mesmo conjunto reutilizou o resultado
  (`cached=true`), mantendo apenas uma análise persistida e sem nova inferência.
- A tarefa periódica foi invocada manualmente pelo Celery: concluiu e pulou as três fontes
  em intervalo de espera, sem refazer requisições precoces.
- Verificação real PostgreSQL/API passou e comprovou rollback de todas as sessões/pautas/aprovações de teste.
- Backup posterior restaurado com schema 002, um usuário, zero pautas, 35 artigos e uma análise.
- Os 23 containers da baseline foram preservados com o mesmo timestamp de inicialização: 21 de outros projetos e PostgreSQL/Redis do Social.
- Oito domínios existentes responderam HTTP 200. Socket Qwen restrito a UID/GID 10001 e modo 0660.
- Sete serviços permanentes do Social estão saudáveis; a versão pública é 0.2.0 e o radar sem sessão responde 401.
- Não foi necessário alterar/recarregar Nginx ou reiniciar o Qwen nesta fase; PID Qwen permaneceu 1654762.
- Fase 3 não iniciada. Backup externo, observação prolongada e novas fontes municipais permanecem pendentes.
- README, arquitetura, implantação e ROADMAP atualizados junto deste relatório.
