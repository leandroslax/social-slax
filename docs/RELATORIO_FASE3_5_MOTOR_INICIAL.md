# Social SLAX — Fase 3.5: motor de produção audiovisual

**Entrega técnica local: pipeline funcional com demonstrações reais. Homologação na EC2/Qwen real pendente. Não implantado nem liberado para publicação.** Candidato0.3.5-dev/schema009; produção pública permanece0.3.1.

Esta fase foi expressamente solicitada após o relatório3.4. A pendência de integridade/sincronização remota da3.4 continua aberta; não foi considerada resolvida para executar mudanças na EC2. Todo o trabalho novo ocorreu no workspace local e em bancos descartáveis/privados.

## 1. Resultado

- Motor modular de propostas de roteiro com abertura, desenvolvimento, conclusão, título, legenda, hashtags e quatro tons editoriais.
- Adaptador para o **Qwen local existente por Unix socket**, com limites e contrato HTTP testado por mocks; **nenhuma inferência real executada** nesta fase.
- Pipeline real de gráficos originais, voz PT-BR local, legendas e exportação MP4 vertical1080×1920.
- **Demonstrações15/30/45/60s renderizadas e decodificadas integralmente**, aguardando revisão humana, sem aprovação automática.
- Jobs duráveis, idempotência, concorrência1, cancelamento, recuperação limitada, revisão por hash e preview/download autenticados.
- **261 testes backend aprovados/2 pulados**, quatro fluxos Playwright aprovados, build e migration SQLite descartável validados.
- Publicação e provedores pagos permanecem bloqueados. Nenhum serviço compartilhado foi alterado/reiniciado.

## 2. Arquitetura implementada

```mermaid
flowchart TD
  A[Notícia com fontes atuais revisadas] --> B[Trechos exatos classificados pelo editor]
  B --> C[Qwen opcional: ordenação de IDs de trechos]
  B --> D[Templates editoriais e proposta versionada]
  C --> D
  E[Fixture sintética original] --> D
  D --> F[Fila durável e autorização de voz local]
  F --> G[TTS local e gráficos originais]
  G --> H[FFmpeg: composição 9:16, legendas e fades]
  H --> I[Probe, decode completo e SHA256]
  I --> J[Prévia privada e revisão humana]
  J --> K[Somente demonstração: publicação bloqueada]
```

Reutilizados: autenticação/RBAC/CSRF, auditoria, modelos Production e fontes/fingerprints existentes, cliente Qwen por socket, lock compartilhado `radar:qwen-lock`, Celery/fila `slax-video`, padrões de armazenamento privado e utilitário de timecode ASS. Não foi substituído o compositor anterior nem instalado outro modelo.

Novo módulo independente `backend/app/production35`: contratos, erros, providers, propostas, renderer, persistência, serviço e APIs. `ProductionError` foi separado do módulo de Qwen para permitir inspeção de mídia sem carregar banco/credenciais desnecessariamente.

## 3. Roteiros e rastreabilidade

Tons: **informativo, investigativo, explicativo e entretenimento**. Cada proposta tem título/legenda/hashtags, abertura neutra própria do tom, desenvolvimento atribuído às fontes e conclusão que aponta limites e fontes.

O fluxo desta fase é deliberadamente **extrativo e conservador**:

1. Uma notícia real precisa passar pela revisão humana de fontes já existente, com fingerprint atual e sem contradição bloqueante.
2. O editor fornece até3 afirmações curtas, IDs de evidência e tipo `fact`, `allegation` ou `opinion`.
3. Cada texto deve ser trecho **exato** do excerpt da fonte atual. Citação direta com aspas e expressões explicitamente qualificadas apresentadas como fato são bloqueadas.
4. O Qwen pode retornar somente IDs de trechos para ordenação. IDs inexistentes/duplicados e campos extras de texto inventado são rejeitados pelo contrato.
5. A aplicação monta o roteiro e metadados com templates e texto da fonte. Alegações/opiniões mantêm atribuição explícita; o modelo não promove esses tipos a fatos.
6. Versões imutáveis registram autor, revisão, fontes, fingerprint, modo e métricas disponíveis. Alterar fontes invalida o uso da versão anterior.

**Isso impede texto factual/citações livres inventados pelo modelo neste contrato, mas não é verificação semântica absoluta.** Recortar um trecho pode perder contexto; o tipo editorial ainda depende do editor. Roteiros e títulos continuam sujeitos a revisão humana. Parafraseamento criativo livre, classificação factual autônoma por IA e geração irrestrita de texto **não foram liberados**. Classificação de alegação/opinião é fornecida pelo editor, não declarada automaticamente verificada pelo Qwen.

## 4. Providers e Qwen

- `QwenPlanner`: reaproveita cliente local `/v1/models` e `/v1/chat/completions` por socket configurado em `QWEN_SOCKET`; não cria servidor/modelo/porta.
- Contexto limitado à configuração existente, resposta limitada, saída estrita, temperatura0,1 e até256 tokens de saída; concorrência protegida pelo lock Qwen compartilhado.
- Flags `AV_QWEN_ENABLED` e `AV_QWEN_REAL_AUTHORIZED` são necessárias para a rota real. Sem elas, não há chamada e não há fallback que invente um resultado.
- Cliente com timeout e sem proxies; ordenação testada com `httpx.MockTransport`, incluindo erro/timeout e rejeição de conteúdo inválido. Tokens reais só são registrados quando retornados pelo provedor; não foram inventadas contagens nesta fase.
- `PaidAdapter`: fronteiras separadas para OpenAI/imagem/vídeo; todas retornam bloqueio, mesmo se o chamador enviar uma flag de autorização. Integrações anteriores do projeto foram preservadas e não invocadas pelo pipeline novo.
- `LocalTTS`: espeak-ng para o ambiente Linux preparado; no Mac foi usada **Luciana PT-BR já disponível no sistema**, sem download de voz/modelo e sem API paga. Requer autorização explícita por job.

A sessão `slaxai` retornou expirada. **Disponibilidade, formato real de resposta, desempenho e conteúdo produzido pelo Qwen da EC2 não foram reconfirmados.** Não se declara integração real homologada.

## 5. Composição, mídia e qualidade

Composição atual: gráficos originais por cena, grade/elementos de identidade, variação cromática animada, cortes com fades curtos, narração local, trilha opcional de tom sintético original e marca de demonstração. Não representa filmagem jornalística real nem vídeo profissional final para publicação.

Exportação:1080×1920,9:16,H264/yuv420p,AAC48kHz,24fps, MP4 com faststart. Durações15/30/45/60s. Fontes/gráficos/trilha/voz usados nas demos são documentados; nenhum vídeo, imagem ou música de terceiros foi ingerido.

As legendas são queimadas em ASS com PlayRes1080×1920; também é criado SRT. O tempo total de fala de cada segmento é medido e as palavras são distribuídas em grupos dentro desse intervalo. **Não é alinhamento exato palavra a palavra**. Fades não são cross-dissolves sobrepostos. Novos providers/mídias poderão ser adicionados pelas interfaces depois de validação de direitos e autorização.

Controle: hash do arquivo, resolução/proporção, duração/tolerância, codecs/pixel format/sample rate/FPS, decodificação completa com erro fatal, limites de cues, arquivo corrompido, áudio não silencioso e clipping PCM. Naturalidade, inteligibilidade, adequação editorial e sincronismo percebido ainda exigem assistir/ouvir; **revisão auditiva humana não foi realizada pelo agente**.

Na inspeção visual foi detectada legenda excessivamente grande na primeira versão. Foi corrigida usando ASS com resolução explícita, e novas versões dos quatro vídeos foram geradas. Arquivos anteriores foram preservados, sem sobrescrever artefato aprovado.

## 6. Fila, limites e segurança

- Estados: queued/running/awaiting_review/demo_approved/rejected/changes_requested/cancelled/failed. `demo_approved` nunca habilita publicação.
- Chave única por ator/requisição e hash da configuração; replay da mesma solicitação reutiliza o job, e configuração divergente com a mesma chave retorna conflito.
- Singleton transacional para admissão; PostgreSQL usa FOR UPDATE. SQLite recebe reserva explícita de escrita, pois ignora FOR UPDATE. Quatro solicitações concorrentes locais produziram um único job.
- Uma execução ativa, no máximo10 pendentes e20 admissões/dia UTC. Renderizações têm deadline total de240s, timeouts por subprocesso e no máximo3 tentativas.
- Lease/heartbeat e invalidação de worker antigo; cancelamento encerra o grupo de processos criado pelo próprio renderer. Nada envia sinais a processos de outros serviços.
- Recuperação manual e manutenção local automática condicionada ao ambiente/flag, com redispatch limitado e tratamento de broker indisponível. Não foi ativado Beat/worker na EC2.
- Permissão do ator reconferida antes de iniciar e nos checkpoints; desativação/perda de perfil impede continuação.
- FFmpeg recebe argumentos fixos sem shell, protocolos `file,pipe` e uma thread configurada. Nenhuma URL externa é usada para renderização.
- Quota de mídia512MiB por padrão, capacidade mínima de disco, diretórios privados, paths confinados, SHA256 antes de preview/revisão e arquivos de tentativa separados.
- Preview/download exigem login; execução exige admin/editor; revisão/aprovação de demo exige admin, hash, justificativa e declaração explícita de que assistiu.
- Modelo de container isolado preparado com1CPU/1536MiB, rede desativada, sem portas, root readonly, sem capabilities e tmpfs. **Apenas configuração validada; container não iniciado na EC2.** Esses limites Docker não foram confundidos com consumo efetivo do Mac.

## 7. Banco e APIs

Migration **009_production35**, dependente de008, adiciona:

- `av35_script_versions`: versões de proposta, fonte/fingerprint, ator e conteúdo estruturado.
- `av35_demo_jobs`: chave/hash de requisição, referência à versão, config, lease/estado/tentativas, saída e erro controlado.

Banco isolado final: **45 modelos + alembic_version =46 tabelas**. Upgrade008→009 preservou configuração anterior em SQLite descartável; Alembic check sem drift. Downgrade destrutivo bloqueado. Não houve migration ou escrita de dados na produção/DB de desenvolvimento preexistente.

Novas rotas sob `/api/production35`:

| Método | Rota | Função |
|---|---|---|
| GET | `/status` | Capacidades e bloqueios reais |
| GET/POST | `/scripts` | Histórico/criação de proposta rastreável |
| POST | `/demos` | Fixture sintética original autorizada |
| POST | `/renders` | Enfileirar prévia da versão com gráficos sintéticos |
| GET | `/jobs` | Estados/histórico |
| POST | `/jobs/{id}/cancel` | Cancelamento com invalidação de lease |
| POST | `/jobs/{id}/recover` | Recuperação limitada/admin |
| GET | `/jobs/{id}/preview` | MP4 autenticado com integridade verificada |
| POST | `/jobs/{id}/review` | Decisão humana vinculada ao hash |

Celery: `slax.production35.render` e manutenção condicionada `slax.production35.maintenance`, reutilizando a fila existente. Novas tarefas não foram executadas no broker real da EC2.

## 8. Testes e evidências

| Verificação | Resultado |
|---|---|
| Backend completo final | **261 aprovados,2 pulados**,35,85s;28 casos novos contemplados |
| Casos pulados | Testes legados MP4/MOV dependentes de FFmpeg no PATH; as demos novas usaram binários explicitamente configurados |
| Avisos | Um aviso preexistente Starlette/httpx |
| Playwright completo | **4 passaram**,54,0s, incluindo legado, Instagram/fila, plataforma/direitos/custos e painel35 |
| Repetição visual afetada | **1 passou**,7,9s total; confirma conteúdo dentro da viewport e aguarda fontes/pintura e menu mobile fechado |
| Build final | Passou; Vite1,53s; JS337,19kB/gzip98,86kB; CSS36,43kB/gzip8,80kB |
| Migration SQLite descartável |46 tabelas, configuração preservada, metadata sem drift |
| Ruff novo módulo/testes/CLI | Passou |
| Compose isolado | `docker compose config --quiet` passou, sem iniciar container |
| Mídia real |4 MP4s decodificados integralmente, hashes/cues validados; cópia truncada rejeitada |
| Áudio técnico |4 arquivos não silenciosos, sem clipping PCM detectado |
| Qwen real/EC2/PostgreSQL real35 | **Não testados**, sessão AWS expirada |
| APIs pagas/publicação | **Nenhuma executada** |

Testes incluem grounding, tipos/atribuição, especulação/citação indevida, versões/fontes alteradas, contrato Qwen com mocks/timeout, bloqueio de providers pagos, RBAC/CSRF, consentimento TTS, idempotência concorrente, recuperação, cancelamento de subprocesso, hash de aprovação, preview autenticado, revogação do ator e erros redigidos.

Evidências:

- [Demos, hashes, qualidade e métricas](phase35/DEMO_EVIDENCE.json).
- [Migration](phase35/MIGRATION_EVIDENCE.json).
- [Arquivos e hashes do candidato](phase35/FILES_AND_HASHES.json).
- [Inventário atual](phase35/SOURCE_INVENTORY.json).
- [Painel desktop](phase35/studio35-desktop.png) e [mobile](phase35/studio35-mobile.png).
- [Quadro do MP4 de15s](phase35/demo15-frame.png).
- Logs completos privados em `private/phase35/`: backend-full, tests35-final, build, playwright e demonstrações por duração.

O inventário compartilhado gerado pela ferramenta anterior em `docs/phase34/SOURCE_INVENTORY.json` reflete agora o código corrente; os resultados históricos da3.4 continuam descritos nos relatórios e manifesto daquela fase. O snapshot novo está separado em `docs/phase35/SOURCE_INVENTORY.json`.

## 9. Demos e recursos observados

| Alvo | Duração medida | Render/validação, s | CPU acumulada dos filhos, s | Maior RSS de processo filho, MiB |
|---:|---:|---:|---:|---:|
|15s|15,0133|12,97|14,08|132,56|
|30s|30,0053|14,85|19,98|129,45|
|45s|45,0187|24,38|33,02|125,53|
|60s|60,0107|26,45|37,99|127,56|

Os números vêm do runner local/rusage; RSS é o máximo de um processo filho, não soma simultânea nem memória do host. CPU é acumulada dos filhos e pode superar o tempo de parede; o serviço de voz do macOS e demais custos do sistema não são inteiramente medidos por esse contador. Não se declarou pico total de CPU/RAM da EC2. Limites de container são configuração para isolamento futuro, não medição local.

O diretório privado desta fase ocupava aproximadamente75MiB antes dos últimos checks de áudio/capturas; inclui ferramentas e versões de teste. Nenhum artefato aprovado anterior foi apagado. Quota de512MiB aplica-se ao diretório de mídia gerado, não ao binário de ferramenta.

**Todas as demos reais permanecem `awaiting_review`, `human_approval=false`, `publish_enabled=false`.** Aprovações nos testes unitários usam arquivos de fixture explicitamente falsos, não estes vídeos reais.

## 10. Ferramentas, licenças e custos

No Mac não havia FFmpeg/FFprobe/espeak no PATH. Foi instalado **imageio-ffmpeg0.6.0 somente na virtualenv** para obter FFmpeg7.1 ARM e baixado FFprobe9.0.2 em diretório privado, com SHA256 do distribuidor conferido. Não houve instalação global, alteração de serviço ou download de modelo.

O primeiro distribuidor consultado retornou HTTP403; não foi contornado. O FFprobe alternativo vem de [OSXExperts](https://www.osxexperts.net/), que declara seus binários para fins educacionais. **Esse binário fica restrito à demonstração local e não é proposto para implantação comercial.** Na EC2 deve ser reutilizado o FFprobe/FFmpeg já disponível e validado o licenciamento pertinente. [Proveniência/checksum](phase35/TOOLCHAIN_PROVENANCE.json). Filtros de composição/ASS seguem a [documentação do FFmpeg](https://www.ffmpeg.org/ffmpeg-filters.html).

A voz Luciana é do sistema operacional, e sua utilização nesta execução é somente demonstração local autorizada. Não se declara licença comercial irrestrita de voz/fontes/binários. Espeak Linux está preparado como alternativa já existente, mas **não foi executado novamente na EC2**.

**Chamadas pagas, compra de créditos, inferência Qwen e publicação: zero.** Custo efetivo de API paga nesta fase:US$0,00. Infraestrutura/energia/rede/armazenamento normais não foram faturados/apurados pelo agente; download gratuito não significa infraestrutura gratuita.

## 11. Preservação e bloqueios

AWS `slaxai` expirada na verificação inicial. Não houve sincronização do candidato, inspeção interna atual, migration/restart produtivo ou alteração de Nginx/DNS/certificados/portas. Qwen/OpenJarvis e outras aplicações não receberam comandos desta tarefa.

Health público consultado em leitura: domínio, live e readiness HTTP200, versão0.3.1. [Evidência](phase35/PUBLIC_HEALTH.json). Isso não substitui inspeção individual dos29 containers/serviços internos; a saúde interna atual e sincronização seguem pendentes da sessão AWS válida.

## 12. Arquivos e retomada

**15 arquivos novos de implementação/teste/configuração**, listados integralmente no manifesto:

- `backend/app/production35/{__init__,contracts,errors,models,providers,render,router,scripts,service}.py`.
- `backend/tests/test_production35.py`.
- `backend/migrations/versions/009_production35_isolated_production_engine.py`.
- `frontend/src/Production35.tsx`, `frontend/tests/production35.spec.ts`.
- `scripts/demo-production35.py`, `deploy/phase35-isolated.compose.yaml`.

**8 arquivos de implementação/configuração modificados**: backend config/main/worker/migrations-env; frontend Studio/package/package-lock; script de servidor de testes. Relatórios, README, ROADMAP, arquitetura/implantação e evidências atualizados.

O manifesto173 da3.4 foi preservado. Os8 hashes divergentes dele são alterações locais legítimas desta fase autorizada, não falha de sincronização corrigida silenciosamente. O candidato tem188 arquivos de código/configuração hashados. **Não sobrescrever o desenvolvimento remoto sem comparar essas alterações com eventuais mudanças mais recentes da EC2.**

Reprodução local: `scripts/demo-production35.py` exige explicitamente `--authorize-local-tts`, provider local e paths das ferramentas. Ele força banco SQLite privado próprio, desabilita Qwen/pagos, aplica migrations somente nesse arquivo e deixa a saída em revisão. Não usar contra banco produtivo. No Linux isolado, o compose preparado usa espeak e ferramentas existentes, sem rede/portas.

Pendências para homologação completa:

1. Renovar AWS e concluir comparação remota da3.4, preservando diferenças mais recentes.
2. Validar migration009/concorrrência em PostgreSQL descartável e broker/worker/recovery reais em isolamento.
3. Confirmar Qwen/socket/recursos e executar um caso controlado de seleção de trechos com autorização, sem novos modelos.
4. Validar espeak/FFmpeg no container existente e aplicar limites de CPU/RAM efetivos no ambiente isolado.
5. Revisar auditivamente e visualmente as demos; melhorar ritmo/qualidade da voz e alinhamento se necessário, sem declarar sincronismo palavra a palavra.
6. Confirmar licenciamento comercial de ferramentas/voz/fontes e qualquer mídia futura antes de uso editorial; manter mídias de terceiros bloqueadas sem direitos.
7. Preparar ensaio de backup/restauração/implantação sob autorização posterior. Nada foi implantado nesta fase.

**A estrutura funciona e foi validada localmente com demos reais. A fase não está homologada integralmente na infraestrutura alvo. Nenhuma fase seguinte foi iniciada.**
