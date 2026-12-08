# Social SLAX — relatório da Fase 3.3

Atualização: **05/11/2026**. Execução autorizada de desenvolvimento; orçamento externo autorizado **US$ 0,00**.

**Situação: Fase 3.3 parcialmente implementada.** A base financeira, os clientes HTTP reais, a composição, upload, direitos e fluxos editoriais avançaram em desenvolvimento isolado. O piloto jornalístico profissional não foi gerado nem homologado. OAuth, coleta automática de vídeos sociais e envio efetivo às redes ainda precisam de implementação e dependências externas. Nenhuma implantação ou publicação foi realizada.

## 1. Resumo executivo

- Produção permanece **0.3.1 / 005_editorial**, acessível em `https://social.slax.com.br`.
- Candidato isolado: **0.3.3-dev / 007_platform**, partindo de 0.3.2-dev/schema006.
- **179 testes Python/API aprovados**, build aprovado e **dois fluxos Playwright** com desktop/móvel aprovados.
- Integração real PostgreSQL validou a migração aditiva e concorrência de reserva: uma admissão e três bloqueios simultâneos. Sem chamadas a provedores.
- FFmpeg produziu fixture técnica de **15,0 s, 1080×1920, H.264/AAC** com transições e legendas. Upload HTTP 201, download autenticado parcial HTTP 206 e acesso anônimo HTTP 401. Fixture não demonstra naturalidade profissional nem qualidade jornalística.
- Feed nacional da Câmara: **20 notícias reais**, 20 duplicatas reconhecidas na repetição. Fonte permanece sem coleta agendada no desenvolvimento.
- Pauta Mundo SENAI: duas páginas oficiais reconsultadas e plano de 45 s persistido, sem confirmação humana nem financeira.
- **29 containers originais preservados**, oito serviços Social saudáveis e processos compartilhados sem reinício. Desenvolvimento temporário encerrado, dados/artefatos mantidos.
- **US$ 0,00 em chamadas pagas**, zero inferência Qwen e zero publicação executados nesta fase.

## 2. Estado inicial confirmado

Auditoria SSM confirmou produção 0.3.1/schema005, 29 containers e oito serviços Social saudáveis: API, web, worker, scheduler, video-worker, qwen-bridge, PostgreSQL e Redis. Filas `slax-social`/`slax-video` estavam vazias. Readiness HTTPS respondeu `ok`.

Load1 inicial 0,60; memória disponível 11.226.120 KiB; disco livre 133,50 GiB. Swap livre 7.929.276 KiB de 16.777.208 KiB. Qwen/OpenJarvis e outros projetos compartilhavam a EC2; nenhum processo de inferência foi duplicado.

Não foram detectadas chaves OpenAI, ElevenLabs ou Runway nas variáveis dos containers Social. A inspeção não procurou segredos nos outros projetos e não atesta saldo/licença de contas externas.

## 3. Implementação de vídeo e controle financeiro — fases A/B

Foram preservados os adaptadores antigos de simulação. Os novos clientes em `app/professional` têm caminho HTTP real para OpenAI Responses (rascunho/revisão), ElevenLabs TTS com timestamps e Runway imagem/vídeo, consulta e cancelamento. **Não houve chamada autenticada real a esses provedores**; seus contratos foram exercitados com MockTransport.

O transporte real usa hosts fixos, TLS, sem proxies de ambiente nem redirects automáticos; timeouts, corpo limitado, erros sanitizados, contexto limitado e nenhuma repetição automática de POST. GET tem até três tentativas; polling tem até 30 rodadas numa janela de dez minutos. Cancelamento remoto não promete estorno.

Credenciais vêm de arquivos privados, sem symlinks nem permissões de grupo/outros. Há configuração de voz PT-BR e registro obrigatório de comprovação comercial por provedor. O registro documenta a conferência humana; não substitui a análise dos termos da conta.

O financeiro é separado do orçamento fictício anterior:

- Grant específico vinculado a hash do plano e fingerprint das fontes, provedores, teto, chamadas e validade.
- Proposta financeira começa `pending`; aprovação editorial não autoriza gasto.
- Gate do servidor `PRO_PAID_ENABLED=false`, conta global desligada e limites diário/mensal iniciais zero.
- Reserva persistida antes da rede; lock global PostgreSQL serializa admissão, com uma operação remota em andamento por vez.
- Chave de idempotência vinculada ao payload/configuração. Payload diferente é rejeitado.
- Estado incerto mantém reserva e bloqueia nova submissão automática. ID remoto, polling, cancelamento e reconciliação são registrados.
- Estimado, reservado e efetivo são campos separados. Efetivo desconhecido permanece nulo. Reconciliação exige referência de faturamento; sobrecusto desliga novas admissões.
- Narração/revisão editorial devem usar o roteiro do plano; pedidos visuais devem corresponder a uma descrição de cena autorizada.
- Mudança de roteiro/fontes e ausência de revisão humana bloqueiam a execução.

Esses limites controlam admissão com preços estimados; não garantem que o provedor jamais fature acima da estimativa. Cobrança real, saldo, erros específicos da conta e estornos continuam sem validação upstream.

## 4. Composição, versões e revisão

Novo compositor recebe narração e mídia privada verificada; não sintetiza voz rudimentar como fallback. Consome legendas derivadas do alinhamento de caracteres, valida texto/tempos, limites de duração e integridade dos arquivos. Exporta 1080×1920/H.264/AAC/24 fps, aplica movimento, transições xfade, identidade e crédito de fontes. Música não foi adicionada por ausência de licença comprovada.

Até seis cenas por composição, execução limitada e interrupção por cancelamento/timeout/pressão de recursos. Arquivos são privados e imutáveis; não se sobrescrevem versões existentes. Revisão registra usuário, notas, versão e SHA-256, com rejeição/solicitação de correção/aprovação. Correções exigem nova versão. A tarefa Celery preparada usa a fila `slax-video`; recuperação de tarefa parada exige revisão e chave nova, sem repetição automática.

O ensaio de mídia usou apenas imagens identificadas como **TESTE TÉCNICO SINTÉTICO**, voz local e tempos sintéticos. Não houve teste real de ElevenLabs, alinhamento de áudio natural ou vídeo jornalístico de 45 s neste motor. Precisão de sincronização, qualidade visual e naturalidade ainda precisam do piloto e da revisão humana.

## 5. Piloto Mundo SENAI — fase C

[Comunicado FIESC](https://www.fiesc.com.br/pt-br/imprensa/devido-chuvas-no-estado-mundo-senai-tem-nova-data-de-12-14-de-novembro) e [página do evento](https://mundosenai.sc.senai.br/) responderam HTTP 200 na reconsulta. URLs, datas de consulta e hashes estão nas evidências. Duas páginas do mesmo grupo **não são fontes independentes**.

Roteiro manual de 81 palavras/516 caracteres, seis cenas e alvo 45 s foram reaproveitados. A coleta anterior foi curada manualmente; não se afirmou geração Qwen/OpenAI. Produção e plano foram persistidos somente no banco isolado. Situação: `unverified`, sem revisor, sem aprovação de vídeo e sem autorização financeira. Revalidar atualidade antes da execução, pois trata-se de informação datada.

Não foram reutilizadas fotos/filmagens das páginas. O plano usa cartelas autorais e permite futura ilustração IA identificada. O piloto ainda depende de evidências aceitas pelo fluxo existente, credenciais, voz/créditos/licenças e autorização específica do lote. Homologação profissional depende do MP4 real e da avaliação humana.

## 6. Radar nacional e fila — fase D

Criadas taxonomia nacional e opções regionais com Brasil, 27 UFs e Florianópolis; filtros locais preservados. Classificação acrescenta economia, segurança e entretenimento e mantém categorias anteriores. Cobertura nacional significa possibilidade de monitorar fontes de todo o Brasil, **não cobertura garantida de todos os estados/municípios**.

Pontuação nacional explicável combina escopo, atualidade, recorrência e sinal textual de urgência. Sinal textual não comprova emergência, popularidade nem veracidade. Métricas de engajamento não observadas ficam indisponíveis. Diversificação mantém o top 1 e alterna temas sem ocultar política. Alterações de trechos de notícias passam a registrar hash/título/trecho anterior e novo na auditoria.

A Câmara teve RSS permitido/coletado: 20 registros, repetição com zero criação/20 duplicatas. O IBGE retornou HTTP 403 e não foi integrado nem contornado. Agência Brasil, Governo SC e UFSC continuam como integrações anteriores; não se alegou nova validação ao vivo de todas elas nesta fase.

Fila editorial permite adicionar tendência, sugestão de prioridade por pontuação, reordenação manual, pausa, cancelamento, modo manual/assistido e limites de planejamento. Custos não estimados e engajamento ausente não viram indicadores fabricados. **Despacho inteligente automático, cotas efetivas de vídeos por dia e capacidade dinâmica da fila ainda não foram implementados**; o endpoint explicita `execution_enabled=false`. O compositor possui sua própria guarda de recursos.

## 7. Terceiros, direitos, upload e redes — fases E–I

### Radar social e identidade

Cadastro de links oficiais e perfis, métricas manuais com procedência e snapshots, crescimento de visualizações por hora somente com duas observações válidas. Campos ausentes são nulos; origem manual fica visível. Classificação automática de viralização e coleta por APIs sociais **não estão implementadas**. Não houve scraping, download de terceiros ou consultas pagas.

Conteúdo externo recebe “VÍDEO EXISTENTE — CONTEÚDO DE TERCEIROS”; conteúdo enviado manualmente e produção IA mantêm origens distintas. Há link para o original. Incorporação nativa depende das permissões da plataforma e não foi implementada.

### Direitos

Formulário registra titular, concedente, data/validade, redes/escopo, referência, observações e comprovante privado PNG/JPEG/PDF. Palavra-chave não valida autorização por si só. Estados registrados: pendente/registrada/em revisão/validada/rejeitada/revogada, com expiração calculada na elegibilidade. Decisões administrativas auditadas; direitos vencidos/revogados ou incompatíveis bloqueiam uso/publicação local. Aprovação editorial não substitui direitos.

### Upload

Botão ENVIAR VÍDEO, progresso real de envio, origem declarada, validação por assinatura e FFprobe, duração/resolução, quota, controle de acesso, limpeza dos próprios temporários em falha e prévia/download privados. MP4/H.264 foi testado com arquivo real sintético. MOV/HEVC está previsto pelo inspetor, mas **não foi testado com amostra real de MOV** e sua reprodução depende do navegador.

Título, descrição, legenda e hashtags podem ser editados manualmente. Sugestões por IA, miniatura e adaptação automática por plataforma continuam pendentes. Upload não publica nem valida direitos.

### Redes e publicação

Painel mostra cinco redes desconectadas e dependências explícitas. Não armazena senhas nem tokens; **OAuth real não foi implementado**, além de depender de apps/credenciais/permissões externas. Logotipos oficiais ainda não foram integrados; os nomes das redes aparecem em texto.

Rascunhos locais por rede possuem revisão, versões, créditos/fontes, aprovação individual, agendamento editorial e cancelamento. Aprovação exige direitos compatíveis e, para vídeo IA, versão aprovada e fontes atuais. **Não existem conectores de envio, worker de publicação, renovação de tokens, execução de calendário ou idempotência de entrega remota.** Estados de entrega real não são simulados. Agendamento é identificado como registro sem envio.

## 8. Painel disponível no candidato

Além das áreas anteriores: Vídeos gerados por IA, Radar de vídeos virais, Fila de produção, Vídeos de terceiros, Upload de vídeos, Revisão e aprovação, Redes sociais, Publicações e agendamentos e Custos de IA. Interface responsiva, fontes/roteiro/cenas no dossiê, seletores de mídia licenciada, proposta financeira, documentação de licença e estados honestos de bloqueio.

Capturas do candidato com dados fictícios identificados: [desktop](platform33-desktop.png) e [móvel](platform33-mobile.png).

Essas telas **não estão publicadas no domínio produtivo**. Testadas no servidor descartável do navegador e preparadas no workspace isolado. O desenvolvimento foi parado após a validação; screenshots e documentação preservam o resultado. Não há URL pública nova.

## 9. Arquivos e migração

Inventário com SHA-256: `phase33/ARQUIVOS_E_HASHES.json`. Em relação à Fase 3.2 e seu piloto: **24 arquivos de código/configuração criados e 15 modificados**, além da documentação/evidências.

Grupos principais criados:

- `backend/app/professional/`: modelos, financeiro, clientes, execução, armazenamento, compositor, rotas e tarefa.
- `backend/app/platform/`: ativos, direitos, métricas, fila e publicações editoriais.
- `backend/migrations/versions/007_platform.py`, `backend/Dockerfile.professional`.
- `backend/tests/test_professional33.py`, `test_platform33.py`.
- `frontend/src/PlatformHub.tsx`, `frontend/tests/platform.spec.ts`.
- `scripts/prepare-pilot33.py`, `ingest-national33.py`, `verify-phase33-pg.py`, `verify-phase33-media.py`.
- `deploy/phase33-production.proposed.yaml` e documentação desta fase.

Modificados: configuração/main/worker, registro de migrações, feeds/serviços/rotas de radar; navegação/Radar/CSS e versões frontend; Compose isolado, servidor de teste e verificação de migração. README, relatório geral e ROADMAP atualizados.

Schema007 adiciona 15 tabelas para conta/períodos/grants/operações/licenças/versões/revisões/render jobs, ativos/direitos/métricas/perfis/fila/publicações. Migração exclusivamente no PostgreSQL isolado, defaults de conta/limites desligados; nenhum downgrade destrutivo. Alembic check sem diferenças. Confirmar nomes/quantidade no arquivo de migração e nas evidências; produção permanece schema005.

## 10. APIs principais

Todas sob autenticação existente, origem protegida e papéis admin/editor/viewer; operações administrativas restritas.

- `/api/professional/status`, `/dossiers`, `/dossiers/{id}`.
- `/api/professional/account/limits`, `/grants`, `/grants/{id}/authorize|revoke|operations`.
- `/api/professional/licenses`, `/operations`, `/operations/{id}/poll|cancel|reconcile`.
- `/api/professional/render`, `/renders`, `/renders/{id}/cancel|recover`.
- `/api/professional/versions`, `/versions/{id}/preview|review`.
- `/api/platform/assets`, `/assets/external`, `/assets/upload`, `/assets/{id}/file|metadata|metrics|rights`.
- `/api/platform/rights/{id}/decision`, `/profiles`, `/queue`, `/queue/control`, `/queue/{id}`.
- `/api/platform/connections` e operações que informam bloqueio real de OAuth.
- `/api/platform/publications`, `/publications/{id}/action`.
- `/api/radar/taxonomy/regions`; ranking nacional por parâmetro `national=true`.

Rotas existentes foram preservadas. Nenhum endpoint de publicação externa foi habilitado.

## 11. Testes e correções

| Verificação | Resultado / alcance |
|---|---|
| Python/API/regressão na EC2 | **179 passaram**, 37,71 s; um aviso preexistente Starlette/httpx |
| Financeiro PostgreSQL | Uma admissão e três bloqueios concorrentes; reserva/idempotência/reconciliação de fixture sem rede |
| Migração 006→007 | Tabelas anteriores preservadas; Alembic check sem diferenças |
| TypeScript/Vite | Passou, 5,99 s; JS 319,19 kB, gzip 94,30 kB |
| Playwright | Dois fluxos passaram, 36,0 s total; desktop e móvel, sem overflow na checagem móvel |
| Cliente externo | Contratos OpenAI/ElevenLabs/Runway e falhas testados com HTTP mocks; sem atestar conta real |
| Upload/segurança | Tipo, arquivo vazio/inválido, origem, autorização, integridade, comprovante restrito e temporários |
| Direitos/editorial | Estados, prova, validade/revogação, rede compatível, versões, pedidos de alteração, publicação local bloqueada |
| Composição real local | Fixture 15,0 s/1080×1920/H.264/AAC; upload201, range206, anônimo401 |
| Ruff | Passou nos módulos, migração, scripts e testes novos |
| Propostas Compose | Sintaxe validada com `config --quiet`; sem build ou ativação dos profiles novos |
| Provedores pagos / piloto natural45s | **Não executados** |
| OAuth/entrega social real/MOV real | **Não testados; recursos incompletos ou dependentes** |

Problemas identificados/corrigidos:

1. Xfade rejeitava frame rate `1/0` após filtros. Normalização de FPS no fim das cadeias de cenas/transições corrigiu; exportação nativa passou.
2. Nome do YouTube e rótulos acessíveis de selects impediram o teste de navegador. Nome e aria-labels corrigidos; fluxo passou. A inspeção visual também encontrou botões longos cortados no celular; a grade foi corrigida e o teste passou a conferir o limite de cada controle.
3. SDK oficial Runway exige referências no Gen-4 Image Turbo. Selecionado Gen-4 Image para criar bases do zero; orçamento atualizado, sem chamada paga.
4. Configuração produtiva atual não oferece FFprobe na API nem volume profissional gravável; preparada proposta separada de imagem/volume, sem alterar produção.
5. Teste adicional garante que o render seja despachado uma única vez para `slax-video`, preservando o worker de coleta.
6. IBGE respondeu403; fonte ficou pendente. Acesso não foi contornado.

Aviso de depreciação de dependência não foi tratado com atualização ampla fora do escopo.

## 12. Recursos e saúde final

**29/29 containers originais ativos, com início de execução inalterado. Oito serviços Social saudáveis.** Nginx/Qwen/OpenJarvis mantiveram processos principais. Qwen e OpenJarvis `/health`: HTTP200. Readiness público: `ok`. Nenhum container temporário de desenvolvimento ficou ativo. Outros 21 containers foram conferidos por estado/início de execução; não houve validação funcional completa de cada aplicação de terceiros.

50 amostras em duas janelas, não monitoramento contínuo de toda a fase:

- Pico agregado observado do desenvolvimento: **114,09% de um núcleo** (soma de ferramentas/PG/Redis e contabilização por janela).
- Memória agregada de desenvolvimento: **858,97 MiB**.
- Menor memória disponível amostrada no host: **10.266,07 MiB**.
- Menor disco livre: **133,41 GiB**.
- Menor swap livre na janela com coleta de swap: **7.857.352 KiB**.
- Memória disponível final: **12.137.992 KiB**; swap livre final **7.857.424 KiB**.

Ferramentas limitadas a 1 CPU/1,5 GiB; processamento pesado sequencial. Os valores são picos amostrados, não máximos absolutos nem medidas de inferência/geração externa. Não há benchmark de tempo/custo do vídeo profissional real.

## 13. Custos reais e futura estimativa

**Custo de chamadas externas desta execução: US$0,00.** EC2 existente continuou com seus custos normais; nenhuma instância, assinatura ou compra de créditos foi criada.

Estimativa opcional do primeiro vídeo, consultada em 05/11/2026:

| Operação | Chamadas geradoras | Unidade | Estimativa USD |
|---|---:|---:|---:|
| Runway Gen-4 Image, bases720p | 3 | 15 créditos | 0,15000 |
| Runway Gen-4 Turbo, clipes5s | 3 | 75 créditos | 0,75000 |
| ElevenLabs Multilingual v2 | 1 | 516 caracteres | 0,04128 |
| OpenAI opcional editorial | 0 no plano recomendado | 0 tokens | 0,00000 |
| **Total variável** | **7** | **90 créditos Runway + voz** | **0,94128** |

Polling/download/upload são operações HTTP adicionais; sete não é o total HTTP. Créditos/compra mínima, assinatura, impostos e novas tentativas não incluídos. Não se confirmou saldo, plano, voz ou licença na conta. Preços: [Runway](https://docs.dev.runwayml.com/guides/pricing/) e [ElevenLabs](https://elevenlabs.io/pricing/api). [Contrato oficial Runway](https://raw.githubusercontent.com/runwayml/sdk-python/main/src/runwayml/types/text_to_image_create_params.py) fundamenta a troca do modelo de imagem.

Proposta futura: teto de admissão **US$2,00**, um lote, sem renovação/repetição/compra automática. **Não autorizado.** Alternativa com cartelas autorais e somente TTS: consumo estimado US$0,04128, ainda sujeito a plano/licença. Alternativa inteiramente local não foi considerada prova de voz profissional. OpenAI editorial é opcional e requer nova inclusão explícita no lote se utilizado.

## 14. Backups, restauração e rollback

Backups privados em `/opt/slax-social/private/development/phase33`:

- Código anterior `pre-change-source.tar.gz`.
- `development-before007.dump`, restaurado em outro banco com schema006.
- `development-final007.dump`, restaurado em outro banco com **40 tabelas e 159 registros**, contagens iguais às da origem.

Nenhuma restauração sobrescreveu dados atuais; bancos de ensaio e artefatos foram preservados. A comparação final verificou estrutura e contagens, não uma prova criptográfica de igualdade célula por célula. Produção não foi restaurada, migrada ou substituída.

Rollback produtivo não é necessário nesta execução. Para futura implantação, preparar novo backup produtivo/restauração e ensaio de imagens/volumes antes de autorizar. Schema007 é aditivo: não executar downgrade destrutivo. Código antigo precisa migrador compatível ou inicialização controlada sem rodar o migrador antigo; a 0.3.1 literal também continua incompatível com contratos da Fase3.2. Não assumir rollback homologado desta nova implantação.

## 15. Dependências, implantação e riscos

Pendentes: chaves restritas dos provedores, voz natural selecionada, créditos e termos comerciais, evidências aceitas, autorização financeira do lote e teste upstream. A geração só pode ocorrer depois desses gates; ativação financeira não autoriza implantação ou publicação.

Proposta produtiva de imagem/volume e profiles desligados são arquivos preparados, **não implantação pronta/homologada**. A imagem nova não foi construída. Upload exige revisar limite Nginx; API atual monta mídia antiga como leitura e não possui FFprobe. Proposta usa volume profissional separado; acesso de rede aos provedores exige revisão. O profile isolado `pilot` tem saída de rede prevista, sem portas, mas não foi iniciado e mantém gastos desligados.

Riscos: preços e cobrança upstream, respostas/hosts CDN ainda não vistos, narração/legendas não homologadas, memória com múltiplas cenas, dependência de direitos humanos, cobertura limitada de fontes, ausência de OAuth/coleta social/publicador, formatos MOV variáveis e ausência de antivírus/CDR. Não foram criadas garantias automáticas de veracidade ou de direito de republicação.

## 16. Matriz final de funcionalidades

| Funcionalidade | Estado |
|---|---|
| Migração aditiva e preservação do banco isolado | IMPLEMENTADO E VALIDADO |
| Reserva/idempotência/limites persistentes no PostgreSQL | IMPLEMENTADO E VALIDADO, sem faturamento upstream |
| Clientes HTTP OpenAI/ElevenLabs/Runway | IMPLEMENTADO, AGUARDANDO INTEGRAÇÃO REAL |
| Geração paga do lote proposto | IMPLEMENTADO, AGUARDANDO AUTORIZAÇÃO e dependências |
| Voz natural e qualidade do MP445s | BLOQUEADO POR DEPENDÊNCIA EXTERNA; homologação humana pendente |
| Composição local / download protegido | IMPLEMENTADO E VALIDADO tecnicamente com fixture15s |
| Dossiê, versões, revisão e auditoria | IMPLEMENTADO E VALIDADO em API/mock e navegador |
| Taxonomia/filtros/ranking nacional e RSS Câmara | IMPLEMENTADO E VALIDADO; cobertura nacional extensiva parcial |
| Fila editorial / reordenação / limites de planejamento | PARCIALMENTE IMPLEMENTADO; despacho automático ausente |
| Radar viral automático nas cinco redes | NÃO IMPLEMENTADO; depende também de APIs/contas |
| Links/perfis e snapshots manuais / crescimento observado | IMPLEMENTADO E VALIDADO por API; UI de perfis/métricas incompleta |
| Direitos/comprovantes/revogação/revisão | IMPLEMENTADO E VALIDADO; validade do direito é revisão humana |
| UploadMP4 e metadados manuais | IMPLEMENTADO E VALIDADO com MP4 sintético |
| MOV real, sugestões IA e adaptação de upload | PARCIALMENTE IMPLEMENTADO / PENDENTE |
| Painel de redes desconectadas | IMPLEMENTADO E VALIDADO |
| OAuth/tokens/renovação/logotipos oficiais | NÃO IMPLEMENTADO; apps e permissões externas pendentes |
| Rascunhos/aprovação/agendamento editorial por rede | IMPLEMENTADO E VALIDADO localmente |
| Publicador/agendador efetivo/idempotência remota | NÃO IMPLEMENTADO |
| Implantação em produção | PENDENTE DE AUTORIZAÇÃO e ensaio de release/rollback |

## 17. Próximos passos e validação pelo usuário

1. Ler este relatório e `phase33/OPERACAO_E_LIMITES.md`; conferir screenshots do candidato. As telas novas não estão no domínio atual.
2. Revisar a pauta/roteiro/fontes sem marcar confirmação independente inexistente. Revalidar datas antes de executar.
3. Configurar credenciais/licenças por mecanismo privado, sem colá-las no chat. Confirmar conta/voz/créditos e preços.
4. Se desejar executar o lote, conceder autorização expressa para aquela geração e teto. Depois ativar apenas o piloto isolado, revalidar gates e gerar MP4 para revisão humana. Nenhum gasto está autorizado agora.
5. Completar OAuth/coletores oficiais e, em seguida, conectores de distribuição/idempotência/agendamento real. Permissões e custos dependem de cada plataforma.
6. Só propor implantação após builds, backup/restore, verificação de rede/volumes/Nginx, ensaio de rollback e autorização específica.

**Não se declara a Fase3.3 concluída integralmente nem o piloto profissional homologado.** Há implementação concreta e validação técnica, com lacunas explícitas. Nenhuma fase seguinte, publicação ou implantação foi iniciada automaticamente.
