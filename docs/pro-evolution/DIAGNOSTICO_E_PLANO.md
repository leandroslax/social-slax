# Evolução profissional — diagnóstico e plano anterior à implementação

18/11/2026, America/Sao_Paulo. Escopo autorizado: análise, desenvolvimento e testes locais seguros. Implantação, migrations produtivas, mudanças Nginx, publicação, inferência e despesas não estão autorizadas.

## Inventário e classificação

| Área | Evidência existente | Evolução necessária |
|---|---|---|
| Autenticação/ambientes | `accounts18`, 7 testes direcionados, validação PostgreSQL/Redis e produção 0.4.4-rc1/018 | Reutilizar SessionLocal/settings/cache e dispatcher; testar novos endpoints em duas contas |
| RSS/evidências | `intelligence`: fontes, coleta com intervalos/SSRF, artigos, verificação e conversão em pauta | Assuntos configuráveis, associação a artigos e ranking explicável |
| YouTube | `youtube`: OAuth/publicação exclusivamente simulados | Cliente de leitura oficial independente, pesquisa, URL, canal/playlist, classificação de lives e snapshots; credenciais/gate ausentes |
| Audiovisual | `studio`, `audiovisual`, `professional`, `production35`, `reshare48`: versões, jobs, FFmpeg e direitos | Seleção por transcrição, intervalos de cortes, scores, legendas sincronizadas, brand por ambiente |
| Editor/painel | React, timeline e upload/revisão existentes | Acrescentar área de inteligência no radar e controles de cortes ao estúdio, sem segundo app |
| Automação | `editorial`, `automation37`, `flow41`: leases, quotas, pausa e recuperação | Orquestrar responsabilidades especializadas no mesmo worker, registrar decisões e autorizações revogáveis |
| Redes/analytics | `social`, `instagram`, `youtube`: contratos e métricas manuais/mock | Conexões, publicação e métricas reais bloqueadas por configuração/autorização/homologação |

Não há ASR/diarização/multimodalidade semântica real comprovada no ambiente atual. FFmpeg local não está no PATH; há ffprobe em artefato anterior. Qwen e capacidade EC2 serão rechecados apenas em leitura. O proxy registrado limita uploads a 128 KiB; isso impede declarar upload de vídeos grandes operacional em produção.

## Arquitetura proposta

Manter monólito modular, PostgreSQL/Alembic, Celery/Redis, frontend e namespace de mídia por ambiente. Criar responsabilidade `editorialpro`: assuntos, descoberta/metadados, marcas versionadas e direção de cortes; referenciar `radar_sources/articles` e `reshare_sources`, sem duplicar ingestão de mídia nem editor completo.

- A: assuntos + coleta/reutilização RSS + cliente YouTube Data API de leitura; trend score com cobertura e componentes indisponíveis explícitos. API externa não baixa mídia, não obtém direitos e não cria transcrição a partir de URL.
- B: aceitar transcrição autorizada com timestamps e vincular por hash ao arquivo privado. Extração de áudio/cenas/silêncios reutiliza runner FFmpeg com timeout e cancelamento. Adaptador ASR opcional só usa modelo local previamente instalado e autorizado; ausência é bloqueio, nunca transcrição fabricada.
- C: candidatos de 15/30/60 s com limites de frases, score heurístico explicável e ajustes manuais. Render real separado de simulação, rechecagem de direitos/hash, arquivo privado e perfil 1080x1920 H.264/AAC.
- D: marca/preset R4DAR versionado, preferências de legenda/CTA/composição; utilizar wordmark existente identificado como tal e permitir asset próprio seguro. Integração ao radar/estúdio atual.
- E: componentes especializados como responsabilidades, sem novos modelos/processos por agente; política por marca, autorização/granularidade, pausa/cancelamento/retry, QA técnico e trilha de decisões.
- F: apenas preparação documental nesta entrega; publicação e analytics reais exigem credenciais, consentimento e autorização explícita posteriores.

Migrations somente aditivas, ensaiadas em banco descartável. API nunca seleciona banco/segredos a partir de um ID de workspace enviado pelo cliente. Operações de mídia devem falhar se o armazenamento privado não estiver disponível; não usar pasta temporária global como fallback entre contas.

## Priorização e aceite

| Prioridade | Entrega | Critério mensurável |
|---|---|---|
| P0 | Preservação/isolamento | Novos endpoints autenticados, CSRF/RBAC, IDs estrangeiros inacessíveis; zero alteração produtiva |
| P1 / A | Assuntos e busca | CRUD de GTA VI, aliases/exclusões/idiomas/regiões/fontes/frequência; RSS e contratos oficiais testados; URL inválida/SSRF rejeitada; dados ausentes nulos; duplicações evitadas |
| P1 / B | Proveniência/transcrição | Arquivo próprio/autorizado; transcript timestamped vinculado ao hash; acesso a mídia não concedido pela URL; ASR indisponível bloqueado |
| P1 / C | Cortes | Limites válidos, frases completas quando possível, durações 15/30/60, candidatos distintos; render/QC real com arquivo sintético quando ferramenta disponível |
| P2 / D | Marca/editor | Versões imutáveis e aplicação de configuração validada; player, cortes, score, ajustes e prévia no estúdio; desktop/mobile |
| P2 / E | Automação | Políticas sem ativar publicação/gasto, tarefas com idempotência, recuperação e auditoria; decisões com motivo e evidência |
| Bloqueada / F | Redes reais/analytics | Consentimento/API/credenciais e autorização específicos antes de escrita externa; métricas observadas sem causalidade presumida |

## Dependências, custos e riscos

YouTube Data API usa quota e credencial de projeto; não confundir quota com cobrança financeira nem garantir a quota global de um projeto por contador de um único workspace. Cliente deverá reservar e registrar consumo antes de chamadas. API keys ficam em arquivo privado do ambiente, nunca em payload/UI/logs. Termos de uso exigem revisão de retenção, atualização e exclusão dos dados de API; pesquisa não permite baixar/processar vídeos da plataforma.

ASR: faster-whisper favorece inferência CPU/int8 configurável, mas requer biblioteca/modelo; WhisperX acrescenta alinhamento e diarização com dependências/modelos/consentimento extras; PySceneDetect fornece mudanças visuais, não compreensão semântica. FFmpeg existente é adequado para inspeção, cortes e sinais de baixo custo. Benchmarks de terceiros não substituem medida local. Não instalar nem baixar modelos automaticamente.

Riscos: licença/direitos não inferidos de URL pública; prompt injection em títulos/transcrições; falsos positivos de pontuação; cortes fora de contexto; uso de RAM/CPU; falhas de worker; reativação de conteúdo após revogação; mistura de artefatos; credenciais vencidas; limites de proxy; scores tratados indevidamente como previsão de viralização. Preservar aprovação humana e bloqueios existentes.

## Fontes primárias a conferir na implementação

- https://developers.google.com/youtube/v3/docs/search/list
- https://developers.google.com/youtube/v3/docs/videos/list
- https://developers.google.com/youtube/terms/developer-policies
- https://support.google.com/youtube/answer/15424877
- https://github.com/SYSTRAN/faster-whisper
- https://github.com/m-bain/whisperX
- https://www.scenedetect.com/docs/latest/

As limitações e os resultados reais serão registrados separadamente, sem chamar fases incompletas de concluídas.
