# Social SLAX — Fase 3.4: implementação técnica e validação

> **Retomada de finalização:** [relatório de sincronização](RELATORIO_SINCRONIZACAO_FASE3_4_SOCIAL_SLAX.md). AWS continua expirada;173 hashes locais válidos, remoto não confirmado. Testes locais repetidos com falha visual inicial e sucesso isolado posterior; Bloco2 bloqueado. As evidências abaixo pertencem à execução técnica anterior.

**Situação: implementação e validação isoladas concluídas no escopo sem credenciais; Fase 3.4 NÃO integralmente concluída.** Instagram real, entrega de mídia à Meta e homologação externa continuam pendentes. **Não implantado.** Produção preservada em **0.3.1 / schema005_editorial**; candidato **0.3.4-dev / schema008_instagram_editorial** somente em isolamento.

A análise anterior foi preservada em [RELATORIO_ANALISE_PREPARACAO.md](phase34/RELATORIO_ANALISE_PREPARACAO.md). Este relatório registra a continuação técnica autorizada, não substitui os fatos históricos das fases anteriores.

## 1. Resumo executivo

Foram implementados OAuth com state de uso único e vínculo à sessão, cofre de tokens com criptografia autenticada, renovação/desconexão, verificação simulada de identidade/permissões, fluxo persistente de Reels e automação local da fila editorial. O painel distingue conta sintética, bloqueios e estados editoriais. Uploads e direitos existentes foram reutilizados e a inspeção de mídia foi ampliada.

**O adaptador HTTP aceita exclusivamente `httpx.MockTransport`. Não há transporte real configurável nesta versão.** Nenhuma flag, App ID, segredo ou token fornecido ao ambiente permite publicar. `INSTAGRAM_MODE=mock` só funciona em `test/development`; em `production`, inclusive esse modo é bloqueado. Publicação real, inferência e chamadas pagas não foram executadas.

O cadastro Meta continua bloqueado conforme informado pelo proprietário. Conta Empresa/categoria são informações do proprietário, não confirmação da API. Os resultados de mocks não validam a conta Radar nem permissões, licença, quota ou disponibilidade reais da Meta.

## 2. Documentação oficial e limitação de contrato

Foi consultada a [coleção oficial Instagram da Meta no Postman](https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api), que distingue Instagram Login de Facebook Login e lista permissões do produto profissional. Foram mantidos apenas `instagram_business_basic` e `instagram_business_content_publish` no contrato proposto; nenhuma permissão de mensagens, comentários ou Pages foi adicionada.

A página oficial de [Business Login](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/business-login/) retornou **HTTP429**, e a página específica de Content Publishing não ficou acessível. Não houve tentativa de contornar o bloqueio. A seção Reels da coleção consultada usa Facebook Login e não foi tratada como confirmação suficiente do mesmo contrato no host Instagram Login.

Consequentemente, **a reconferência integral da documentação vigente não foi concluída**. Troca/renovação, identidade, permissões/revogação e publicação são contratos candidatos testados com mocks, não endpoints reais homologados. A versão `v25.0` é fixture de teste, não afirmação de versão vigente. Isso permanece bloqueador da homologação externa. Detalhes: [META_CONTRACTS.md](phase34/META_CONTRACTS.md).

## 3. Funcionalidades implementadas e testadas

### Instagram e segurança

- Início de OAuth restrito a administrador, com proteção Origin/header existente e limite de requisições.
- State aleatório de 256 bits, armazenado somente como SHA256, prazo de 10 minutos e consumo atômico de uso único.
- Cookie de vínculo HttpOnly/SameSite=Lax, Secure fora de `test`, restrito a `/api/instagram`; vínculo com a sessão server-side original.
- Callback com validação de state, cookie, sessão vigente, usuário ativo/perfil e reconferência da sessão após a resposta do provedor.
- Novo início invalida tentativas anteriores do usuário; desconexão invalida todas as tentativas. Desconectar durante a troca impede reconexão tardia.
- Redirecionamento de resultado fixo, sem refletir code/token/erro bruto. Referrer-Policy `no-referrer` nas rotas OAuth.
- Cofre Fernet/MultiFernet, chave externa em arquivo restrito e sem symlinks; ciphertext vincula token à conta e à geração. Troca indevida de ciphertext entre contas é rejeitada.
- Validação da codificação, integridade, expiração, permissões e identidade. Rotação criptográfica testada em unidade.
- Renovação simulada somente após 24h; token expirado requer reautorização. Falha de autenticação/permissões invalida credencial local.
- Desconexão purga ciphertext e permissões mesmo diante de falha de revogação. Revogação remota real nunca é declarada confirmada.
- Conta sintética explicitamente identificada; `connected=false` para conexão real, `simulated_connected` separado.
- Auditoria com códigos controlados, sem token, App Secret, state ou corpo bruto de erro.

### Reels

- Seleção de versão editorial aprovada, hash vigente da aprovação e direitos Instagram validados/vigentes.
- Verificação dos bytes e SHA256 do vídeo, arquivo gerenciado, comprovante de direitos e seu hash.
- Inspeção real com ffprobe: perfil local conservador 1080×1920, 3–60s, H264/HEVC, AAC48kHz, 23–60fps, bitrate de vídeo até25Mbps e áudio até128kbps. Não representa todo o limite oficial da Meta; validação final dependerá da documentação reconfirmada.
- Legenda/hashtags/créditos vinculados à revisão, até2200 caracteres no texto final e até30 hashtags.
- Vídeos de origem IA também exigem versão aprovada, hash correspondente e plano/fontes atuais.
- Operação persistente vinculada a publicação, arquivo, direitos, conta e geração. Fingerprint único impede duplicação da mesma proposta.
- Estados de preparação, criação de contêiner, processamento, pronto, envio simulado, falha, cancelamento e resultado incerto.
- Intenção persistida antes de POST simulado; `creating/submitting/uncertain` não são reenviados automaticamente após interrupção.
- Aprovação explícita por administrador para a última etapa simulada. Direitos/identidade/permissões são reconferidos antes de avançar; agendamento futuro bloqueia antecipação.
- Histórico e auditoria. `published=false` em todas as respostas; sucesso é `simulated_published`.
- Sem endpoint de mídia pública. A URL `media.invalid` existe apenas no mock e nunca é baixada.

### Fila editorial

- Priorização pelos indicadores editoriais existentes, sem inventar engajamento. Top1 preservado; diversidade temática nas posições seguintes, sem ocultar política.
- Seleção automática idempotente por tendência já selecionada. Reordenação manual e agendamento com timezone preservados.
- Worker local `slax.editorial.plan`; registro periódico apenas com configuração explícita em ambiente isolado. Modo assistido seleciona tendências e planeja tarefas, sem inferência.
- Singleton bloqueado em transação PostgreSQL, concorrência máxima1, reserva persistente e chave de lease por execução.
- Limite diário conta reservas de **planejamento** no fuso America/Sao_Paulo, não vídeos produzidos. Cancelar não devolve reserva para contornar o limite.
- Lease de60s, recuperação de reserva expirada e rejeição de worker antigo. Pausa e cancelamento invalidam lease.
- Histórico e auditoria. Resultado contém `production_completed=false`, `paid_calls=0`, revisão humana obrigatória.
- **Não há despacho de produção audiovisual nem autorização implícita de gasto.** A fila automatizada desta fase produz somente planos locais.

### Radar, upload e painel

- Conector candidato de mídias próprias, sem scraping ou descoberta irrestrita de terceiros; bloqueado sem conexão simulada habilitada.
- Origem própria simulada separada de terceiros cadastrados manualmente; autor/link preservados e métricas não disponíveis ficam nulas.
- Direitos/republicação continuam sujeitos a comprovante, revisão humana, rede e validade; cadastrar link não concede autorização.
- Upload privado MP4/MOV, tamanho/duração limitados, preview/download autenticados, metadados e fluxo de aprovação reaproveitados.
- Inspeção de upload ampliada para registrar áudio, sample rate, bitrates e FPS.
- Contrato de sugestões de título/descrição/hashtags somente sob autorização explícita de **simulação**; não chama IA, não cobra, não modifica o texto editorial. Sugestão real por IA permanece pendente de autorização/integração específica.
- Painel consolidado com Instagram, Reels simulados, fila/histórico, uploads, direitos, agendamentos, revisão e custos; botões reais continuam desabilitados.

## 4. Banco e migrations

Nova migration **008_instagram_editorial**, dependente de007:

| Alteração | Finalidade |
|---|---|
| `instagram_accounts` | Conta sintética, estado, scopes, geração, expiração e ciphertext |
| `instagram_oauth_attempts` | Hashes de state/vínculo/sessão, ator, expiração e consumo/invalidação |
| `instagram_reel_operations` | Proposta única, aprovação vinculada, estado e resultado simulado |
| `editorial_dispatches` | Reserva única por item, lease, dia e resultado de planejamento |
| `platform_queue_items.scheduled_at` | Agendamento editorial |

Schema isolado final: **43 tabelas de modelo + alembic_version =44**. Dados anteriores de usuário e configurações sintéticos foram preservados na transição007→008. Cadeia de migrations executada apenas em bancos descartáveis; Alembic check não encontrou drift.

**Produção permanece005/22 tabelas.** Não foi executada migration produtiva, clonagem/restauração nova de dados produtivos ou alteração do banco de desenvolvimento preexistente. Downgrade destrutivo da008 está bloqueado em código; restauração exige backup validado e autorização.

## 5. APIs acrescentadas

Todas as rotas de equipe exigem sessão/perfil; callback usa o vínculo OAuth/sessão server-side. Escritas mantêm proteção CSRF existente e contratos estritos.

| Método/rota | Uso e bloqueio |
|---|---|
| GET `/api/instagram/connection` | Estado real separado de simulação, sem token |
| POST `/api/instagram/oauth/start` | Início somente mock/administrador |
| GET `/api/instagram/mock/authorize` | Consentimento sintético local |
| GET `/api/instagram/oauth/callback` | Callback com state/session binding; real bloqueado |
| POST `/api/instagram/refresh` | Renovação mock |
| POST `/api/instagram/disconnect` | Purga local/invalidação |
| GET `/api/instagram/radar` | Contrato de mídia própria; sem scraping |
| GET/POST `/api/instagram/reels` | Histórico/preparação mock |
| POST `/api/instagram/reels/{id}/action` | create/poll/publish/cancel simulados |
| POST `/api/instagram/assets/{id}/suggestions` | Sugestões sintéticas autorizadas; sem IA real |
| GET `/api/editorial/status` | Estado/histórico do planejador |
| POST `/api/editorial/prioritize` | Seleção editorial top3 |
| POST `/api/editorial/tick` | Um planejamento local, limitado e isolado |

As APIs anteriores e os registros de outras redes foram preservados. Nenhum endpoint novo publica de fato.

## 6. Arquivos criados e modificados

Lista e SHA256 completos: [TECHNICAL_CHANGESET.json](phase34/TECHNICAL_CHANGESET.json). Inventário atualizado: [SOURCE_INVENTORY.json](phase34/SOURCE_INVENTORY.json), **160 arquivos/24.200 linhas**,112 declarações de rota,43 modelos e zero erros de sintaxe; não é certificação de segurança.

**18 arquivos de código criados:**

- `backend/app/instagram/{api,models,provider,reels,service,vault}.py`.
- `backend/app/editorial/{__init__,models,router,service,tasks}.py`.
- `backend/migrations/versions/008_instagram_editorial_instagram_editorial_mock_only.py`.
- `backend/tests/test_instagram_technical34.py`, `backend/tests/test_editorial34.py`.
- `frontend/src/InstagramTechnical.tsx`, `frontend/tests/instagram34.spec.ts`.
- `scripts/validate-phase34-environment.py`, `scripts/validate-phase34-postgres.py`.

**15 arquivos de código/configuração modificados:**

- `backend/app/{config,main,worker}.py`.
- `backend/app/instagram/preparation.py`.
- `backend/app/platform/{models,router}.py`.
- `backend/app/professional/storage.py`, `backend/migrations/env.py`.
- `backend/requirements.txt`, `backend/requirements.lock`, `backend/tests/test_instagram34.py`.
- `deploy/phase34-analysis.compose.yaml`.
- `frontend/src/{InstagramPreparation,PlatformHub}.tsx`, `scripts/serve-test.py`.

**Sincronização final: parcialmente confirmada.** A comparação remota detectou diferença em `backend/app/editorial/models.py` após formatação local. O envio de alinhamento foi solicitado (comando de extração `fa0b1590-48fa-46c9-8f6e-3e04a3a1de21`), mas a sessão AWS expirou antes de confirmar seu término e repetir os173 hashes. Uma comparação AST inicial entre versões diferentes de Python falhou e não foi usada como evidência de equivalência. Não se declara correspondência final integral Mac/EC2. As notas finais sobre a sessão expirada em README, ROADMAP, relatório geral, este relatório e TECHNICAL_EVIDENCE.json existem localmente e ainda não foram reenviadas à EC2. A última solicitação de novo teste/empacotamento não chegou a ser enviada por expiração da sessão. Os testes235/13PG/3web e health checks anteriores foram concluídos e registrados. Capturas atuais geradas e fluxo visual final repetido localmente com sucesso; coleta das capturas/logs brutos finais da EC2 permanece pendente.

Documentação atualizada: este relatório, README, ROADMAP, ARCHITECTURE, DEPLOYMENT, relatório geral, contratos Meta, evidências, hashes/inventário e capturas. A análise inicial foi arquivada. A dependência gratuita `cryptography==46.0.3` foi instalada somente em virtualenv/workspace de testes; nenhum pacote de host produtivo foi alterado.

## 7. Testes e correções

| Validação | Resultado |
|---|---|
| Suíte completa backend final, EC2 | **235 passed**,50,42s, um aviso preexistente |
| PostgreSQL17 descartável | **13 verificações passaram**; migration/preservação/4 concorrentes/lease/limite/cancelamento/drift |
| Três fluxos Playwright completos | **3 passaram**,41,9s: editorial legado, Instagram/fila e plataforma/direitos/custos |
| Build frontend final | Passou,5,74s; JS329,38kB/gzip97,01kB; CSS36,43kB/gzip8,80kB |
| Repetição do fluxo visual afetado | **1 passou**,12,5s total na EC2; repetido localmente ao gerar capturas atuais após correção de rótulos/campo ausente |
| MP4/MOV reais sintéticos | Ambos passaram na EC2; ffprobe, preview autenticado e preparação de Reel mock |
| Suíte local anterior |232 passaram/2 pulados por ausência de FFmpeg; último reforço OAuth:36 passaram/2 pulados no módulo afetado |
| SQLite descartável/Alembic check | Upgrade008 e metadata sem drift |
| Ruff nos módulos/testes/validadores novos | Passou |
| Inventário AST |160 arquivos, zero erros de sintaxe |
| Instagram/IA/publicação reais | **Não executados** |

Cobertura: autenticação/perfis/CSRF, state expirado/replay/cookie/sessão/perfil revogado durante callback, negação de consentimento, formatos inválidos de token, erros401/403/429/503, ausência de retry de POST, cifra adulterada/trocada/rotacionada, chave insegura, expiração/renovação/desconexão, direitos expirados/revogados, comprovante/arquivo alterado, aprovação obsoleta, troca de conta, limites de legenda/áudio, idempotência e resposta incerta.

Fila: limite diário, reserva única, quatro concorrentes PostgreSQL, reagendamento/prioridade, pausa/retomada/cancelamento, recuperação, fencing de worker antigo e bloqueio de gasto. Testes de mídia reais usam somente arquivos sintéticos pretos/silenciosos de3s, sem material editorial/publicação.

Correções desta execução:

1. A validação criptográfica passou a rejeitar codificação não canônica; um sufixo Base64 ignorado pelo decodificador não deve ser aceito como registro íntegro.
2. Invalidação de tentativas OAuth durante desconexão/novo início e reconferência de perfil/sessão após resposta do provedor.
3. Identidade/permissões são reconferidas antes de usar a credencial; revogação invalida ciphertext local.
4. Fixture PostgreSQL corrigido para reutilizar singleton criado pela007. Primeira rodada falhou no fixture, não em produção; a repetição passou.
5. Dois testes de mídia são explicitamente pulados no Mac sem FFmpeg; foram executados de verdade no container EC2, sem instalar FFmpeg no host.
6. Interface corrigida para exibir “indisponível” em vez de `undefined` e distinguir planejamento concluído de produção. Fluxo afetado repetido.
7. Conferência final de hashes detectou um modelo formatado localmente. Envio solicitado; confirmação/novo pacote bloqueados pela expiração da sessão AWS. Comparação AST com versões distintas de Python não foi tratada como prova.
8. Instrumentação local do navegador exigiu permissão de bind no loopback do sandbox; executada em servidor temporário, nunca na aplicação publicada.

Permanece um aviso preexistente de depreciação Starlette/httpx no TestClient. Nenhuma falha de aplicação produtiva foi identificada nesta execução.

## 8. Evidências e interface

- [Instagram: desktop](phase34/technical-instagram-desktop.png).
- [Fila: mobile](phase34/technical-queue-mobile.png).
- [Evidência técnica consolidada](phase34/TECHNICAL_EVIDENCE.json).
- [Recursos da primeira rodada](phase34/TECHNICAL_RESOURCES_ATTEMPT1.json).
- Logs completos e amostras detalhadas preservados em diretório privado de evidências, sem chaves/tokens reais.

As capturas atuais são geradas pelo teste local do mesmo código frontend; a transferência das capturas finais da EC2 ficou bloqueada pela expiração AWS. Mostram dados de fixture e estado de simulação, não conta Instagram real. O cabeçalho visual legado “Produção · Fase03” é um rótulo estático do frontend, não prova de implantação; os painéis novos explicitam o ambiente simulado.

## 9. Recursos e preservação da EC2

Isolamento: workspace `/opt/slax-social/private/development/phase34/workspace`; ferramentas com **1CPU/1536MiB**, root readonly, sem rede, sem portas, tmpfs256MiB, pids512. PostgreSQL descartável **0,25CPU/256MiB**, rede desativada, sem portas/volume persistente; acesso somente pelo socket do workspace sintético. O container foi encerrado/removido por seu ID novo. Não foi usado o PostgreSQL/Redis existente de desenvolvimento para as migrations.

Primeira rodada completa: **119,95s**,313 amostras; testes/backend+PostgreSQL corrigidos: **63,97s**,168 amostras. Monitoramento via cgroup `cpu.stat`/`memory.peak` e `/proc/meminfo`, aproximadamente0,3s entre amostras mais overhead.

| Medida observada | Resultado |
|---|---:|
| Ferramentas, pico de memória com navegador | 1029,10MiB |
| Ferramentas, pico de CPU amostrado | 120,79% de um núcleo |
| PostgreSQL temporário, pico de memória | 83,72MiB |
| PostgreSQL temporário, pico de CPU amostrado | 29,93% de um núcleo |
| Menor memória disponível do host | 10619,04MiB |
| Menor disco livre observado | 133,193GiB |
| Interrupções por pressão/erros do monitor | Nenhuma |

Percentual de CPU usa **um núcleo como100%**, não o host de8CPUs. Janelas curtas podem mostrar burst/variação acima da quota média de1CPU; isso não altera a quota configurada. Picos individuais não foram somados como se fossem simultâneos. Medições são desta carga de teste, não previsão de produção/renderização.

**Conferência final: 29/29 containers originais, IDs e horários de início inalterados; oito serviços Social saudáveis.** Nginx, Qwen e OpenJarvis mantiveram processos/horários. Qwen e OpenJarvis retornaram HTTP200 no health; readiness de `social.slax.com.br` continuou `ok`. API produtiva0.3.1, schema005/22 tabelas e filas Redis vazias. Nenhuma ferramenta temporária permaneceu ativa.

Disco livre final: **133.19GiB**; memória disponível final: **11805.41MiB**. Containers PostgreSQL/Redis e serviços de outros projetos não foram reiniciados. Nginx/DNS/certificado/portas e volumes existentes não foram modificados.

Não foi afirmado teste funcional completo de cada aplicação de terceiros, somente preservação de estado/IDs/início e health checks descritos.

## 10. Custos efetivos

**Nenhuma chamada paga, compra de crédito, geração paga ou publicação foi realizada. Custo de operações pagas executadas: US$0,00.** Não houve inferência Qwen. Download de biblioteca gratuita e uso dos recursos já existentes da EC2 não significam infraestrutura gratuita; cobrança normal AWS/rede/armazenamento não foi consultada nem quantificada.

## 11. Pendências e riscos

| Funcionalidade | Estado |
|---|---|
| OAuth/state/cofre/expiração/desconexão | Implementados e testados com mocks |
| Contratos oficiais vigentes completos | **Parcial: reconferência bloqueada por acesso429/documentação indisponível** |
| Conexão/permissões/conta Instagram reais | **Bloqueadas: cadastro, App ID/Secret e consentimento indisponíveis** |
| Adaptador HTTP real/armazenamento de App Secret | **Não implementado/ativado**; só adaptador mock e cofre de token |
| Reels persistentes e proteção de duplicação | Implementados e testados com mocks e mídia sintética real |
| Entrega HTTPS segura de mídia à Meta | **Pendente**, sem expor arquivo privado existente |
| Reconciliação remota de resultado incerto | **Pendente**; reenvio automático bloqueado |
| Fila automática de planejamento local | Implementada/testada, incluindo PostgreSQL concorrente |
| Beat/Celery do planejador | Registro implementado e condicionado; serviço/rotas/leases validados. Não executado com broker real nesta fase |
| Produção automática de vídeos a partir da fila | **Não implementada**; necessita aprovação/controle financeiro próprios |
| Radar oficial de mídias próprias | Contrato mock; coleta real não homologada |
| Descoberta irrestrita de terceiros | Não suportada/prometida; sem scraping |
| Upload/revisão/direitos/preview/download | Implementados e testados, inclusive MP4/MOV reais sintéticos |
| Sugestões reais por IA | **Pendentes de autorização/configuração**; contrato sintético não é geração por IA |
| Rotação administrativa de todas as credenciais | Primitiva criptográfica testada; operação/runbook completo pendente |
| Conferência final dos173 hashes e pacote bruto EC2 | **Bloqueada pela sessão AWS expirada**; alinhamento de um arquivo de modelo ainda sem confirmação remota |
| Implantação e restauração de backup produtivo | **Não executadas** |

Mock não comprova aprovação do aplicativo, validade de licença, quota, número de conta, token, disponibilidade upstream ou conteúdo real. Direitos são registros humanos, não decisão jurídica automatizada. O cofre exige guarda/restauração da chave separada do banco; perda da chave exige reautorizar. Retenção/limpeza de tentativas OAuth e reconciliação operacional devem ser definidas antes de exposição real.

Não habilitar logs de query string no callback em Nginx/servidor durante futura homologação: eles podem conter code/state. O aplicativo registra apenas path e retorna erros controlados, mas a configuração de logs do proxy/servidor real também precisa de validação. Nenhuma configuração compartilhada foi alterada agora.

## 12. Configuração de Meta App ID/App Secret — quando liberado

1. Concluir o procedimento normal de segurança da Meta, sem contornar o bloqueio. Confirmar conta profissional e produto **Instagram API com Instagram Login**, sem misturar Facebook Login/Page tokens.
2. No aplicativo/produto liberado, conferir os identificadores e segredo correspondentes ao fluxo Instagram Login. Não presumir que campos de outros produtos são intercambiáveis.
3. Registrar a redirect URI HTTPS exata planejada: `https://social.slax.com.br/api/instagram/oauth/callback`. Essa URI **não está ativa/registrada na Meta por esta execução**, e o código novo não foi implantado.
4. Reconferir URLs/métodos/versão/escopos e contratos em documentação oficial acessível. Solicitar somente permissões necessárias; concluir consentimento/revisão conforme o caso.
5. Implementar/revisar o adaptador real e sua configuração por arquivos de segredo restritos, fora do repositório e frontend. **Não existe configuração de App ID/Secret capaz de ativar esta versão mock.** Não inserir credenciais nos formulários editoriais, chat, logs ou `.env` versionado.
6. Provisionar chave Fernet aleatória fora do banco. O cofre já lê `INSTAGRAM_VAULT_KEY_FILE`, arquivo restrito sem symlinks; suportam-se até8 chaves em linhas, atual primeiro para futura rotação. Guardar backup protegido separado. Não reutilizar chaves sintéticas dos testes.
7. Manter `INSTAGRAM_MODE=disabled` e `EDITORIAL_PLANNER_ENABLED=false` no ambiente publicado. Nenhuma alteração de configuração equivale a autorização para gastar/publicar.

## 13. Procedimento de homologação real — ainda não executado

- Revalidar todos os contratos oficiais e implementar transporte real sob autorização específica, com timeout, allowlist, sem redirects/proxy e sem retry automático de POST.
- Usar staging isolado com conta autorizada de teste; testar consentimento negado, expiração, reautorização, revogação, state replay, perda de sessão e troca de conta antes de publicar.
- Confirmar identidade/scopes por resposta do provedor; inicialmente somente leitura de mídias próprias. Registrar evidências redigidas e métricas realmente disponíveis.
- Implementar mídia HTTPS de acesso temporário restrito à versão/hash, prazo, Range e limite de acesso. Não abrir indiscriminadamente `/assets/{id}/file` nem criar porta pública de serviço interno.
- Revalidar arquivo, direitos, créditos, aprovação por versão/conta, horários, quota e limite de publicação atuais. Implementar reconciliação antes de liberar repetição de operação incerta.
- **Publicação real exige autorização explícita nova** para um caso identificado. Este relatório não autoriza publicação. Registrar ID remoto/URL somente após confirmação real; nunca preencher dados fictícios.

## 14. Plano de implantação e rollback — somente proposta

Não executar agora. Antes de implantação: aprovação do proprietário, revisão do candidato/hash, backup atualizado de banco/configurações/mídia, restauração em ambiente isolado e ensaio da cadeia005→006→007→008 com cópia protegida. O teste atual prova migrations em fixtures, não restauração de dados produtivos atuais.

Construir imagens imutáveis do candidato e conferir capacidade/limites dos oito serviços Social. Atualizar somente componentes Social necessários, preservando volumes, portas, Qwen/OpenJarvis/Nginx e outros projetos. Não habilitar adaptador real, APIs pagas, coleta Meta ou publicação junto da implantação.

Após aprovação, aplicar mudanças em janela controlada com health checks, smoke APIs/autenticação, domínio e navegador. Registrar baseline de todos os serviços e abortar diante de risco. Nenhum comando de restart/migration produtivo foi executado nesta fase.

Rollback preferencial: manter alterações de schema aditivas e retornar imagens/configurações anteriores se a compatibilidade tiver sido demonstrada no ensaio. Não tentar downgrade destrutivo008. Caso seja indispensável restaurar banco, interromper escritas Social sob autorização, preservar dados posteriores, restaurar backup validado e conferir referências de mídia/chaves antes de retomar. **Rollback produtivo completo não foi ensaiado nesta execução**, pois não houve implantação nem mudança produtiva.

## 15. Critérios de aceite e Fase 3.5

- Integração preparada/testada com mocks: **atendido tecnicamente**, com contrato oficial completo e homologação real pendentes.
- Fila automatizada validada: **atendido para planejamento local**, não produção audiovisual.
- Publicação real desabilitada: **atendido**.
- Nenhuma despesa externa paga não autorizada: **nenhuma chamada paga/compra executada**; custo ordinário AWS não apurado.
- Produção preservada: **verificação final registrada**.
- Pendências explícitas: **registradas acima**.

**Não declarar a Fase3.4 integralmente concluída.** A base técnica isolada está disponível para revisão, mas não está homologada para conexão/publicação real ou implantação.

Recomendações para a próxima etapa: liberar cadastro Meta; reconferir contratos; implementar transporte/cofre de App Secret/mídia temporária/reconciliação; definir retenção e rotação operacional; ensaiar backup/restauração e implantação em staging; validar acessibilidade/interface e aprovações com o proprietário. Só então propor homologação externa limitada e expressamente autorizada.

**Fase3.5 não iniciada. Aguardar análise e autorização do proprietário.**
