# Social SLAX — Fase 3.4: análise e preparação do Instagram

**Escopo executado: análise e preparação independente de credenciais. Integração real Instagram não concluída nem ativada.** Produção preservada em **0.3.1/schema005**. Candidato isolado **0.3.4-dev**, mantendo schema007 sem migração nova.

## 1. Leitura e método

Revisados integralmente o relatório da Fase3.3 e ROADMAP, arquitetura, implantação, operação/limites da Fase3.3 e planos de implantação/rollback anteriores. O inventário estático leu **142 arquivos / 21.206 linhas** de código/configuração/testes/scripts, com parsing AST de Python: **98 declarações de rotas, 39 modelos de tabela e zero erros de sintaxe**. Módulos de configuração, banco, plataforma, integração, segurança, frontend e workers foram revisados em seu contexto. Inventário automatizado não é certificação de segurança nem teste semântico de cada linha.

Os documentos antigos contêm estados históricos: o ROADMAP antigo diz que OAuth é futuro, enquanto o relatório3.3 descreve somente painel e rascunhos locais. Não se confundiu preparação no workspace com produção. A falta de integração real documentada na3.3 foi confirmada no código.

Evidências: [inventário completo](phase34/SOURCE_INVENTORY.json), [arquivos e hashes](phase34/CHANGESET.json), [infraestrutura/testes](phase34/EVIDENCIAS.json).

## 2. Estado atual confirmado na EC2

Auditoria somente leitura via SSM, sem ambientes/valores de segredos:

- **29 containers ativos**, oito serviços Social saudáveis; outros21 preservados por ID/início de execução.
- PostgreSQL produtivo: **schema005_editorial / 22 tabelas**, confirmado por consulta em transação `READ ONLY`. Nenhuma migration, criação de tabela ou escrita de dados.
- API produtiva **0.3.1**. Filas Redis `slax-social` e `slax-video` vazias na inspeção; readiness HTTPS `ok`.
- Nginx, Qwen e OpenJarvis ativos, processos principais iguais ao começo; Qwen/OpenJarvis `/health` HTTP200. Sem inferência ou reinício.
- Host: **8 CPUs lógicas**, memória disponível inicial **11.877,88 MiB**, disco livre **133,37 GiB**.
- Banco de desenvolvimento007 e seus dados/backups são os preservados da3.3; não foram iniciados/reiniciados para esta análise. Os testes desta fase usaram SQLite temporário e fakeredis. Não se declarou nova homologação PostgreSQL do candidato.

### Recursos reais dos serviços Social

| Serviço | Imagem | RAM máxima MiB | CPU configurada |
|---|---|---:|---:|
| API | slax-social-api:0.3.1 | 512 | 1,00 |
| Worker | slax-social-api:0.3.1 | 384 | 0,50 |
| Video-worker | slax-social-studio:0.3.1 | 1024 | 1,00 |
| Scheduler | slax-social-api:0.3.1 | 192 | 0,15 |
| Qwen-bridge | slax-social-api:0.3.1 | 64 | 0,25 |
| Web | slax-social-web:0.3.1 | 96 | 0,25 |
| PostgreSQL | postgres:17-alpine | 512 | 0,75 |
| Redis | redis:7.4-alpine | 160 | 0,25 |

Os seis componentes próprios de aplicação têm root filesystem somente leitura. A ponte Qwen usa rede host existente para alcançar o serviço local e socket Unix privado; isso não constitui porta TCP nova. A web continua publicada somente no loopback18120 atrás do Nginx compartilhado. Banco/Redis permanecem sem novas portas. Redes/mounts/dependências foram inspecionados sem alteração.

## 3. Arquitetura e funcionalidades

Monólito modular Python/FastAPI/SQLAlchemy, PostgreSQL/Alembic, React/TypeScript/Vite, Redis e Celery. Workers `slax-social` e `slax-video` com funções distintas; Beat agenda RSS/manutenção, não publicação. Qwen reutilizado por ponte/socket, sem segundo modelo. Nginx compartilhado continua sendo a entrada HTTPS.

O candidato007 tem39 tabelas de modelos (40 contando Alembic), incluindo os15 acréscimos da3.3; isso é diferente das22 tabelas produtivas005. Não promover modelos novos ao banco produtivo nesta fase.

| Recurso | Estado encontrado |
|---|---|
| Autenticação/perfis/equipe/pautas/auditoria | Implementado; preservado e coberto pela regressão |
| Radar RSS, fontes, deduplicação, evidências e Qwen existente | Implementado anteriormente; novas inferências não executadas nesta fase |
| Taxonomia/ranking nacional e RSS Câmara | Implementado no candidato; cobertura de fontes parcial |
| Upload privado, direitos e revisão/versionamento | Implementado no candidato; MP4 técnico validado na3.3; MOV/qualidade profissional ainda pendentes |
| Financeiro persistente e clientes OpenAI/ElevenLabs/Runway | Implementados, upstream real e credenciais/licenças pendentes; gastos bloqueados |
| Piloto profissional45s | Pendente; não gerado/homologado. Pauta anterior não revalidada nesta fase |
| Fila inteligente | Planejamento manual/assistido parcial; sem despacho automático |
| Radar viral social | Links/perfis/métricas manuais parciais; coleta social automática ausente |
| Redes sociais | Painel de estados; sem OAuth/cofre/tokens reais |
| Publicações | Rascunhos/aprovação/agendamento local; sem publicador/agendador externo efetivo |
| Instagram nesta fase | Preparação e pré-checagem local implementadas/testadas; conexão real bloqueada |

## 4. Contexto Instagram e decisão

A conta Radar foi informada pelo proprietário como **Empresa**, categoria **Empresa de mídia/notícias**. Isso permanece `reported_by_owner_not_verified_by_api`. Não se inventou username, IG User ID, app, token, permissão ou métrica.

O cadastro Meta for Developers está temporariamente bloqueado por segurança, conforme contexto do proprietário. App ID, App Secret e token estão indisponíveis. Não se tentou novo cadastro, login, conexão ou contorno do bloqueio.

A proposta inicial é **Instagram API com Instagram Login**, com menor privilégio e confirmação posterior no app real. A coleção oficial Meta distingue esse caminho de Facebook Login; não se presumiu Página Facebook vinculada. Leitura inicial proposta: `instagram_business_basic`. Publicação futura, separadamente autorizada: `instagram_business_content_publish`, além de basic. Permissões reais continuam vazias; mensagens/comentários não foram solicitados. Insights/descoberta exigem validação específica futura.

Referência: [coleção oficial Meta no Postman](https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api), seção Instagram Login. A [documentação direta Meta](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/) retornou429; não houve tentativa de contornar o limite. A coleção foi lida como documentação, sem executar requisições dos exemplos. Não foi fixada uma versão Graph API por suposição.

A conta Empresa/categoria de notícias não concede acesso irrestrito a vídeos públicos, métricas ou republicação de terceiros. A primeira integração deve validar a conta profissional autorizada e as permissões realmente concedidas.

## 5. Alterações realizadas sem credenciais

### Backend

Novo módulo `app/instagram`:

- Contexto reportado, dependências e capacidades sempre desligadas; sem HTTP, leitura de segredo ou flag que habilite conexão nesta fase.
- `GET /api/instagram/preparation`: diagnóstico autenticado; conexão/permissões/métricas ausentes e callback inativo.
- `GET /api/instagram/publications/{id}/preflight`: admin/editor, limite de acesso e análise local de aprovação atual, direitos para Instagram, perfil de mídia e revisão de vídeo IA. Nenhuma escrita SQL, concessão de aprovação, fila ou chamada remota. O limitador existente pode atualizar contador Redis quando o endpoint for usado.
- `eligible_for_external_execution=false` mesmo com aprovação e direitos locais. Metadados desconhecidos não viram dados válidos; integridade dos bytes, áudio e frame rate são sinalizados para inspeção final.
- Fingerprint de proposta vincula rascunho ao hash **registrado** da mídia; não garante idempotência remota ou identidade da conta, que ainda inexiste.
- Callback proposto continua inexistente/404. Interface `FutureTokenVault` é somente contrato de arquitetura, não implementação de cofre.

`/platform/connections` mantém cinco entradas por compatibilidade, mas marca só Instagram no escopo inicial; demais redes fora desta integração. Registros editoriais antigos não foram excluídos.

### Frontend

Tela Redes sociais prioriza Instagram com conta Empresa/categoria **informadas**, lista de dependências, permissões e métricas indisponíveis, botões conectar/reconectar desabilitados e bloqueio explícito de coleta/publicação. Outras redes ficam recolhidas e desligadas. Não há campo para senha, App Secret ou token.

Capturas com servidor descartável de testes: [Instagram desktop](phase34/instagram-desktop.png) e [Instagram móvel](phase34/instagram-mobile.png). **Não são telas implantadas no domínio produtivo.**

### Isolamento e documentação

Novo workspace `/opt/slax-social/private/development/phase34/workspace`, separado da3.3. Reutilizada imagem de ferramentas já existente, sem instalação de modelo/dependência, EC2 ou serviço pago. Container temporário com `network_mode:none`, sem portas, root read-only, 1CPU/1536MiB, tmpfs256MiB, PIDs limitados. Nenhum banco/Redis/worker residente foi criado ou reiniciado.

Preparada arquitetura de OAuth/cofre/contas/operações remotas e entrega de mídia: [INSTAGRAM_ARCHITECTURE.md](phase34/INSTAGRAM_ARCHITECTURE.md). Nenhuma migration nova, OAuth, cofre concreto, token, endpoint público de mídia, agendamento ou tarefa Instagram ativada.

## 6. Arquivos

Criados:

- `backend/app/instagram/__init__.py`, `preparation.py`, `router.py`.
- `backend/tests/test_instagram34.py`.
- `frontend/src/InstagramPreparation.tsx`.
- `deploy/phase34-analysis.compose.yaml`.
- `scripts/analyze-phase34.py`.
- Relatório, arquitetura, inventário, mudanças, evidências e capturas desta fase.

Modificados: `backend/app/main.py`, `backend/app/platform/router.py`, `frontend/src/PlatformHub.tsx`, `frontend/tests/platform.spec.ts`, versões em `frontend/package.json`/lock; README, ROADMAP, relatório geral, arquitetura e implantação. Candidato0.3.4-dev; Compose produtivo e migrações existentes preservados.

Hashes e lista exata: [CHANGESET.json](phase34/CHANGESET.json). As capturas/relatórios históricos da3.3 permanecem preservados; código da3.4 está em diretório próprio na EC2.

## 7. Testes e limites de evidência

| Verificação | Resultado |
|---|---|
| Regressão local | 191 testes passaram |
| Regressão EC2 sem rede | **191 passaram**, 40,33s; um aviso preexistente Starlette/httpx |
| Casos novos Instagram | **12 passaram**: contexto não verificado, gates imutáveis, ausência de rede, escopo, direitos/expiração, aprovação stale, perfil local, fingerprint e autenticação/callback404 |
| Build EC2 | Passou, 5,93s; JS321,75kB, gzip95,05kB |
| Navegador regressão | Dois fluxos passaram, 36,2s, desktop/móvel |
| Capturas específicas Instagram | Fluxo passou, 13,5s, conta desconectada e botões bloqueados |
| Ruff / análise estática | Passaram; sem erro de sintaxe no inventário |
| PostgreSQL produtivo | Somente consulta READ ONLY:005/22 tabelas |
| Migrações / restart de serviços | Nenhum |
| Instagram/OAuth/Meta reais | **Não executados** |
| Publicação, token, geração paga ou Qwen | **Nenhum executado** |

Houve duas correções de instrumentação: caminho temporário Mac usado por engano no script Linux (corrigido antes dos testes) e teste de ausência de rede interceptando o próprio TestClient (corrigido para interceptar transporte HTTP real). Não houve falha ou alteração de serviço produtivo. Os resultados acima correspondem às rodadas corrigidas.

Os testes usam dados explicitamente sintéticos e não atestam conta Meta, licença, permissões, publicação ou disponibilidade upstream. Não foi repetida renderização pesada/benchmark de vídeo, pois o compositor não foi alterado.

## 8. Saúde e recursos

Comparação final: **29/29 containers originais com mesmos IDs e horários de início; oito Social saudáveis; Nginx/Qwen/OpenJarvis com processos iguais. Nenhum container da análise permaneceu ativo.** Não se afirma teste funcional de todas as21 aplicações/containers de terceiros, somente preservação de estado e início.

50 amostras do host: menor memória disponível **11.335,37MiB**, menor swap livre **7.674,07MiB** e disco mínimo **133,23GiB**; nenhuma interrupção por pressão. As janelas não capturaram container de ferramentas ativo, portanto **pico real de CPU/RAM das ferramentas não foi medido**. Limites Docker foram configurados em1CPU/1536MiB; não se confundem com consumo observado. A cópia de dependências já existentes e arquivos do workspace explica parte do disco usado; não houve instalação no host.

Qwen foi apenas consultado por health, sem inferência. PostgreSQL/Redis produtivos e de desenvolvimento não foram reiniciados. Nenhuma porta/Nginx/certificado/DNS foi alterado. Custos de APIs externas: **US$0,00**; custos normais da EC2 existente continuam.

## 9. Pendências e arquitetura de retomada

| Item | Situação |
|---|---|
| Análise/preparação local desta fase | Implementada e testada |
| Conta Empresa/categoria | Informada pelo proprietário; sem confirmação API |
| Cadastro Meta | Bloqueio externo informado; aguardar procedimento oficial |
| App ID/Secret/token | Indisponíveis; não solicitar pelo chat/formulário editorial |
| OAuth/state/callback seguro | Arquitetura preparada; implementação futura |
| Cofre/criptografia/rotação/revogação | Contrato/desenho preparado; não implementados |
| Conta e escopos reais | Dependem do app, consentimento, validação e eventual revisão |
| Entrega de mídia ao provedor | Desenho pendente de implementação/validação; arquivo privado atual não deve ser aberto indiscriminadamente |
| Operações remotas persistentes/idempotência/reconciliação | Desenho preparado; publicador não implementado |
| Radar/insights de Instagram | Nenhuma coleta real; disponibilidade depende de permissões/endpoints |
| Publicação real | Bloqueada; exigirá autorização explícita e homologação |
| Implantação em produção | Não autorizada nem executada |

**Credenciais disponíveis não bastarão para concluir a integração**: ainda será necessário implementar OAuth/cofre, persistência remota e mídia segura, testar cancelamento/timeouts/replay, confirmar versão/permissões e validar em isolamento. O plano detalha state com TTL/consumo único/sessão, segredo fora do banco, tokens nunca no frontend/log, aprovação por conta/versão/hash e proibição de repetir publicação incerta automaticamente.

Não transformar Instagram Login em promessa de radar irrestrito de terceiros. Não confundir dados manuais anteriores com métricas da API. Aprovação editorial, autorização financeira e autorização para publicar/implantar são decisões distintas.

## 10. Preservação e próximos passos

Não houve mudança de dados/schema, portanto não foi necessário restaurar ou substituir banco. Backups anteriores da3.3 preservados; não se declarou nova restauração nesta fase. Reversão do candidato significa voltar o código isolado, sem tocar produção e sem downgrade de banco.

Quando o cadastro Meta for liberado: confirmar fluxo/escopos/versão oficial, implementar OAuth/cofre, validar leitura da conta autorizada e só depois preparar publicação/mídia sob autorização específica. Nenhuma ação externa será iniciada automaticamente ao inserir credenciais. Aguardar o procedimento normal da Meta, sem contornar seu bloqueio de segurança.

**Análise e preparação independente de credenciais concluídas no escopo desta fase. Instagram real permanece desconectado e publicação desativada.**
