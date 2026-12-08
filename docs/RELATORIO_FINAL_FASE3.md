# Social SLAX — relatório final de validação da Fase 3

Data: **04/11/2026**, America/Sao_Paulo. Release: **0.3.0**.  
Domínio: https://social.slax.com.br.

**Situação: validação técnica real concluída; revisão humana do exemplo pendente. A Fase 3 ainda não está encerrada integralmente. A Fase 4 não foi iniciada.**

Este relatório substitui o status técnico do [relatório parcial](RELATORIO_PARCIAL_FASE3.md), preservado como histórico. Evidências numéricas: [EVIDENCIAS_FASE3.json](EVIDENCIAS_FASE3.json). Nenhuma aprovação editorial real foi produzida pelos testes.

## 1. Resumo executivo

O Estúdio transforma uma notícia rastreável do radar em roteiro versionado, áudio PT-BR, legendas e MP4 vertical. O processamento reutiliza o Qwen existente, FFmpeg e eSpeak NG, com filas próprias, limites de recursos, arquivos protegidos e revisão obrigatória. Autenticação, permissões, pautas, radar e auditoria das Fases 1/2 foram preservados e receberam testes de regressão.

Foi executado o fluxo real desde uma notícia da UFSC até o estado REVISAO, incluindo Qwen, áudio, legendas e vídeos de 30, 45 e 60 segundos. O navegador real reproduziu todos os formatos, fez seek, chegou ao fim, baixou os arquivos autenticado e confirmou HTTP 401 sem sessão. Houve também renderização real a 24 fps após o modo adaptativo de 15 fps.

A última decisão depende de uma pessoa: a prévia continua não verificada e sem aprovação. Foi solicitada ao usuário a revisão do exemplo; não houve resposta registrada neste checkpoint. A aprovação positiva foi exercida apenas com fixture explícita na cópia restaurada, em transação revertida, sem aprovar o conteúdo real.

## 2. Causa do erro Qwen e correções

A reprodução com as mesmas evidências e o contrato anterior retornou JSON com **56 palavras na narração**. `ScriptContent.narration_length` exige **60 a 180 palavras**; a falha Pydantic foi `narration / value_error`. A captura genérica transformava qualquer violação em `qwen_invalid_script`, ocultando a regra.

O diagnóstico observado registrou 413 tokens de entrada, 285 de saída, 25.778 ms e término normal (`stop`), sem guardar a resposta bruta. Portanto, nessa reprodução não houve truncamento nem indisponibilidade: houve rejeição do comprimento da narração.

**Limite histórico:** a resposta da primeira falha, anterior à retomada, não foi armazenada; não é possível recuperar retroativamente sua regra exata. A causa acima é comprovada para a reprodução controlada. Não se atribui uma causa histórica não observada.

Correções:

- Contrato explicita o mínimo de 60 palavras e pede 85–105, além dos limites de campos e hashtags.
- Diagnóstico registra regra, campo, tipo, contagem e métricas numéricas, sem resposta bruta, prompts completos, senhas ou tokens de autenticação.
- Falhas preservam essas métricas no job e permanecem no estado ERRO; nenhum roteiro inválido é aceito.
- Mantidos limites de tamanho, estrutura JSON, IDs de evidências, rejeição de cópia extensa, timeout e controles de capacidade.
- A primeira resposta estruturalmente válida tinha um problema semântico: tratava no passado um evento futuro. Foi acrescentada data editorial de referência e instrução explícita sobre tempo verbal e atribuição; o roteiro seguinte usou futuro e identificou a fonte.
- O resultado confirma que JSON válido não garante correção factual. Revisão humana continua obrigatória.

A chamada final do Qwen usou **585 tokens de entrada / 348 de saída**, levou **49.925 ms** e produziu narração de **71 palavras**. Modelo existente: `Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf`.

## 3. Funcionalidades implementadas e testadas

| Recurso | Implementação e validação |
|---|---|
| Seleção de notícia | Radar existente, fontes rastreáveis e uma produção por tendência; testes de deduplicação |
| Roteiro Qwen | JSON validado, título, descrição, apresentação, hashtags e evidências; chamada real concluída |
| Edição e versões | Versões imutáveis; alteração invalida aprovação e mídia ativa; testes locais e PostgreSQL isolado |
| Narração | eSpeak NG PT-BR local; WAV 48 kHz mono; prévia autenticada e processamento real |
| Legendas | SRT e JSON, trechos de até oito palavras; conferência de conteúdo, continuidade e duração |
| Vídeo | 1080×1920, H.264/AAC, 30–60 s, composição própria e transições discretas |
| Identidade e direitos | Marca e marca-d’água configuráveis; gráficos próprios e trilha tonal original opcional |
| Fila | Celery/Redis, um worker de vídeo, espera por capacidade e erros recuperáveis |
| Painel | Editor, fila, histórico, players, downloads e decisão administrativa |
| Arquivos privados | Autenticação, RBAC, Range, proteção de caminhos e volume somente leitura na API |
| Aprovação | Exige vídeo pronto, visualização declarada, justificativa e fontes verificadas atuais; não é implícita |
| Auditoria | Solicitações, versões, falhas e decisões; testes de persistência e rollback |
| Retenção | Temporários inativos após 72 h; vídeos e artefatos aprovados não são apagados automaticamente |
| Preservação | 23 containers da baseline sem reinício; serviços compartilhados preservados |

## 4. Exemplo real e resultados dos vídeos

Fonte: [Notícias da UFSC — apresentação na Fortaleza de São José da Ponta Grossa](https://noticias.ufsc.br/2026/11/programacao-do-experimenta-ufsc-tem-show-gratuito-da-orquestra-filarmonica-na-fortaleza-de-sao-jose-da-ponta-grossa). A consulta de validação respondeu HTTP 200 e apresentou publicação em 04/11/2026 às 14h30, com anúncio para 08/11 às 16h. A consulta humana/técnica da página não foi transformada em nova evidência independente no radar; a geração recebeu somente o trecho RSS existente.

Produção: `8c3d70fa-602e-4e86-8dde-94078bcdb65d`.

| Duração | FPS | Processamento | MP4 | CPU de subprocessos | Pico RSS amostrado de subprocesso |
|---|---:|---:|---:|---:|---:|
| 30 s | 15 | 6.569 ms | 1.502.160 bytes | 5,729 s de CPU | 122.120 KiB |
| 45 s | 15 | 8.362 ms | 1.870.355 bytes | 8,318 s de CPU | 119.460 KiB |
| 60 s | 15 | 10.650 ms | 2.255.192 bytes | 10,595 s de CPU | 125.224 KiB |
| 45 s — imagem final | 24 | 11.982 ms | 2.174.339 bytes | 11,919 s de CPU | 122.424 KiB |

O modo de 15 fps é acionado quando a carga média ultrapassa 2; o quadro final comprova também 24 fps. A resolução foi mantida em todos os testes. A seleção é adaptativa, sem prometer sempre 24 fps na EC2 compartilhada.

Jobs: 30 s `32eaf1cf-2fe7-49ed-a858-e36043969db8`; 60 s `2bb41e01-c444-4a08-aa8e-d1cf87cd961a`; 45 s/15 fps `5a06fd30-ba0f-47a1-a357-1ee5279ff5fb`; 45 s/24 fps `694de041-4c9e-4306-910a-33afd1f8916a`.

Cópias privadas no workspace:

- `private/examples/social-slax-30s.mp4`.
- `private/examples/social-slax-45s.mp4` e `social-slax-45s-final.mp4`.
- `private/examples/social-slax-60s.mp4`.
- `private/examples/social-slax-preview.mp4`: exemplo de 45 s enviado para revisão.

Na EC2, os artefatos estão no volume `slax-social_media_data`, em `/data/media/artifacts/{production_id}/{script_id}/{job_id}/`. O último MP4 está em `/data/media/artifacts/8c3d70fa-602e-4e86-8dde-94078bcdb65d/f02b5b07-72a1-4180-8771-a53d6fb3fc22/694de041-4c9e-4306-910a-33afd1f8916a/video.mp4`. O manifesto protegido fornece fontes e metadados. O download exige sessão; não existe link público de artefato.

## 5. Áudio, legendas e reprodução

A validação decodificou integralmente os MP4 com FFmpeg/FFprobe. WAV e MP4 apresentaram durações corretas. Nos três primeiros formatos, os 11 segmentos cobriram todas as palavras da narração, com início em zero e fim na duração alvo, sem sobreposição ou lacunas entre marcações.

Os picos do WAV ficaram entre aproximadamente **−1,74 e −1,55 dBFS**, RMS perto de **−20,8 a −21 dBFS**, com **zero amostras saturadas**. O áudio não estava vazio e a codificação AAC foi identificada. Esses resultados são objetivos; não substituem ouvir a voz e avaliar pronúncia, naturalidade e adequação editorial.

Chrome real: metadados 1080×1920, avanço de reprodução, seek e término passaram nos quatro MP4. Download autenticado retornou 200 e `Content-Disposition: attachment`; Range retornou 206; acesso sem sessão retornou 401. O SHA-256 do download coincidiu com o arquivo da EC2. Desktop/móvel sem overflow e sem erros JavaScript. A reprodução automatizada foi silenciada; a avaliação auditiva humana está pendente.

Legendas usam alinhamento por trecho sintetizado, sem alinhamento fonético por palavra. A voz eSpeak tem naturalidade limitada. Não se declara qualidade de locução humana.

## 6. Arquitetura final e tecnologias

HTTPS → Nginx existente → web próprio em loopback 18120 → FastAPI → PostgreSQL/Redis privados.

Roteiro: API → fila `slax-social` → worker → ponte Unix → Qwen existente.  
Mídia: API → fila `slax-video` → video-worker → volume de mídia → API autenticada somente leitura.

React/TypeScript/Vite, FastAPI/Pydantic/SQLAlchemy, PostgreSQL 17, Redis, Celery, Alembic, FFmpeg, eSpeak NG e DejaVu Sans. Nenhum modelo adicional, provedor pago, bucket ou nova porta pública.

Lock compartilhado impede sobreposição de render e inferência do Social. Outros projetos não são coordenados por esse lock. O modelo Qwen não fica limitado pelo cgroup do worker.

## 7. Segurança, limites e publicação

- Sessões seguras, Argon2, RBAC, Origin e cabeçalho próprio preservados.
- Administrador decide; editor cria/edita; leitor consulta. Fontes desatualizadas ou sem verificação bloqueiam aprovação.
- API sem permissão de escrita no volume de mídia; arquivos só são servidos dentro de `artifacts`.
- Processamento sem shell, container não privilegiado, filesystem restrito e limites de PIDs.
- Worker de vídeo: concorrência 1, limite de 1 CPU e 1 GiB de memória.
- Qwen: timeout de 90 s, até 640 tokens de saída no estúdio, até cinco evidências curtas, retries limitados para indisponibilidade/timeout.
- Pedidos de roteiro: 3/minuto por usuário; mídia: 6/hora por usuário; orçamento compartilhado de chamadas Qwen por hora/dia.
- Guarda de novos trabalhos: carga acima de 4 ou memória disponível abaixo de 2 GiB mantém/adianta a espera por capacidade.
- Quota de mídia configurada em 2 GiB, reserva operacional e verificação de disco livre; temporários inativos após 72 horas.
- **Publicação em redes sociais, contas sociais, provedores pagos e autonomia permanecem desativados.** Não existe tarefa de publicação no pipeline.

### APIs adicionadas

Todas exigem autenticação. Escritas respeitam os perfis e controles existentes.

| Método | Endpoint | Uso |
|---|---|---|
| GET/POST | `/api/studio/productions` | Listar/criar produção |
| GET | `/api/studio/productions/{id}` | Detalhes e histórico |
| POST/PUT | `/api/studio/productions/{id}/script` | Gerar/salvar versão de roteiro |
| POST | `/api/studio/productions/{id}/audio` | Solicitar narração |
| POST | `/api/studio/productions/{id}/render` | Solicitar MP4 |
| POST | `/api/studio/productions/{id}/decision/{approve ou reject}` | Decisão administrativa |
| GET | `/api/studio/files/{job_id}/{kind}` | Mídia e metadados protegidos |

## 8. Consumo observado e alcance das medições

Amostragem de referência: **569 amostras de aproximadamente 1 segundo**, durante a validação e tarefas de operação.

| Métrica | Observação |
|---|---|
| Pico CPU do container de vídeo | 106,69% de um núcleo, amostra de ~1 s |
| Pico de memória do container | 318.308.352 bytes, aproximadamente 303,6 MiB; inclui memória/cache do cgroup |
| Pico CPU de subprocesso | Até 129,5% de um núcleo em janela de ~100 ms; na última renderização, 119,6% |
| Maior carga média de 1 minuto do host | 3,34 |
| Menor RAM disponível do host | 11.284.120 KiB, aproximadamente 10,76 GiB |
| Swap usado na janela | 8.675.312–8.676.856 KiB; variação de aproximadamente 1,5 MiB |
| Menor disco livre observado | 148.163.760.128 bytes, aproximadamente 138 GiB |
| Qwen existente | Aproximadamente 19,55 GiB residentes na inspeção; inferência final 49,9 s |

Percentuais acima de 100 usam **um núcleo como referência**, não o host inteiro de oito vCPUs; janelas curtas podem registrar rajadas mesmo com quota média de uma CPU. Não representam CPU sustentada acima da quota.

Não foi medido um novo pico isolado de CPU do processo Qwen durante esta retomada. A medição de inferência da Fase 2 era histórica e não é apresentada como medição atual. As medições atuais não equivalem a teste de carga prolongado, nem provam ausência de qualquer variação de latência nos demais projetos.

A última renderização tem **6.505.343 bytes de artefatos**, incluindo WAV, MP4, legendas, pôster e manifesto. O total final restaurado é de **29.450.759 bytes em 28 arquivos**; a medição final encontrou mais **46.063.541 bytes em 211 temporários**, totalizando **75.514.300 bytes (cerca de 72 MiB)** no volume de mídia até a retenção configurada. Quotas configuradas não são consumo medido.

## 9. Banco, backups e recuperação

Migração **003_studio**, aditiva: `video_productions`, `video_scripts`, `video_jobs`, `video_decisions`. Não houve downgrade, exclusão ou alteração destrutiva dos dados anteriores. As verificações preservaram 1 usuário, 0 pautas, 35 artigos e 33 tendências da base existente.

Primeiro backup atualizado: `private/backups/slax-social-20261104T214456Z.dump`, acompanhado de `slax-social-media-20261104T214456Z.tar.gz`. Restauração isolada comprovou **22 arquivos / 22.945.416 bytes**, todos idênticos por SHA-256; schema e APIs passaram no banco restaurado. O backup final após o último render é `private/backups/slax-social-20261104T215222Z.dump`, com `slax-social-media-20261104T215222Z.tar.gz`. A restauração em `slax_social_phase3_restorecheck_20261104_215222` e volume `slax-social-phase3-restorecheck-20261104-215222` passou: **28 arquivos / 29.450.759 bytes**, todos idênticos por SHA-256. As APIs da cópia também passaram com rollback.

O teste cria banco e volume com prefixo `phase3_restorecheck`, sem portas públicas e sem substituir produção. A aprovação positiva e a rejeição foram testadas na cópia com rollback; usuário e decisões de teste não persistiram. Bancos, volumes de recuperação e backups foram preservados, sem limpeza automática.

Backups permanecem no mesmo EBS; falta cópia externa e política operacional de retenção. A recuperação de código conserva imagens 0.2.0 e o arquivo `private/releases/before-phase3-20261104.tar.gz`. O snapshot adicional de código foi guardado em `private/releases/phase3-validated-source-20261104T215920Z.tar.gz`, sem credenciais, dependências ou dados privados; foi produzido antes desta última atualização documental de métricas. Não se deve executar downgrade destrutivo ou `docker compose down -v`.

## 10. Saúde e coexistência

Os 23 containers da baseline mantiveram identidade e horário de inicialização: **14 saudáveis por healthcheck e 9 sem healthcheck configurado, todos em execução**. Incluem PostgreSQL/Redis do Social e os 21 containers de outros projetos.

Nginx compartilhado e Qwen permaneceram ativos, com os mesmos processos observados antes: nenhum restart/reload do Nginx do host e nenhum restart do modelo nesta finalização. Foram reconstruídos/recriados somente serviços próprios do Social. A ponte própria Qwen foi atualizada; isso não reinicia o servidor do modelo.

Na conferência final, **os oito serviços do Social estavam saudáveis**; Redis respondeu PONG, PostgreSQL passou nos testes e o Qwen local listou o modelo existente. `nginx -t` passou sem reload. O scheduler passou a usar heartbeat próprio. A janela observada passou; observação por dias e o ciclo automático de coleta a cada quatro horas continuam sendo atividades operacionais de acompanhamento.

## 11. Testes e distinção de ambientes

| Teste | Ambiente / resultado |
|---|---|
| 57 testes Python/API | Local, SQLite/Redis simulado: passaram |
| Fluxo integrado Fases 1/2/3 | Playwright local com fixtures: passou, 15,8 s de execução total |
| Ruff / TypeScript / Vite | Passaram |
| Migração 003 | SQLite e PostgreSQL real: aplicada/validada |
| Qwen inválido e diagnóstico | Reprodução real falhou de forma controlada; testes de diagnóstico passaram |
| Qwen com contrato corrigido | Real: roteiro validado e versionado |
| Áudio/MP4 de 30/45/60 s | Real: geração, inspeção e decodificação passaram |
| 45 s a 24 fps | Real: nova imagem, métricas e navegador passaram |
| Autenticação e arquivos | HTTPS real: 200/206 autenticado e 401 anônimo |
| RBAC, CSRF, versões, rejeição e auditoria | PostgreSQL restaurado isolado: passaram com rollback |
| Aprovação positiva e edição que a invalida | Fixture controlada somente no banco restaurado; passou com rollback |
| Regressão Fases 1/2 | API/PostgreSQL de produção em transação revertida; passou |
| Backup/restauração de DB e mídias | Banco/volume isolados; integridade verificada |
| Decisão humana do exemplo real | **Pendente do usuário; não simulada** |

Aviso preexistente: depreciação Starlette/httpx no TestClient. Não houve falha associada. Chrome foi o navegador testado; Safari/iOS e outros dispositivos físicos não foram validados.

## 12. Problemas encontrados e soluções

1. `qwen_invalid_script` genérico: diagnóstico por regra/campo e contrato explícito, sem reduzir validação.
2. Evento futuro narrado no passado: referência temporal e instrução editorial; roteiro regenerado. O anterior permanece no histórico.
3. HTTP 502 após recriar API: proxy próprio mantinha IP Docker antigo; reload somente do web recuperou serviço e resolver Docker dinâmico foi implantado. Nginx compartilhado não foi alterado. A recriação posterior da API foi seguida de teste HTTPS real bem-sucedido.
4. Heartbeat do scheduler: substituído o uso indevido do mtime da agenda por heartbeat de execução.
5. Contagem de disco anterior não incluía o aumento do próprio manifesto: contagem estabilizada incluindo o arquivo final, teste de regressão e render real confirmaram correção. Artefatos anteriores não foram reescritos.
6. Comparação inicial da baseline usava IDs abreviados contra IDs completos: corrigida a ferramenta para comparar prefixo de ID, nome e horário; os 23 containers foram confirmados preservados. Não houve reinício real associado ao alerta inicial.
7. Transferência SSM privada recebeu CR duplicado: parser ajustado; cópia do MP4 realizada sem imprimir tokens ou payload.

## 13. Arquivos principais criados e modificados

Criados na Fase 3:

- `backend/app/studio/{__init__,models,schemas,service,ai,render,tasks,router}.py`.
- `backend/app/scheduler.py`, `backend/Dockerfile.studio`, `backend/migrations/versions/003_studio_studio.py`, `backend/tests/test_studio.py`.
- `frontend/src/Studio.tsx` e scripts operacionais `validate-production.mjs`, `run-production-media.mjs`, `validate-real-playback.mjs`, `validate-final-render.mjs`.
- `scripts/fetch-sample.py`, `monitor-phase3.py`, `verify-phase3-infra.py`, `verify-real-media.py`, `verify-phase3-restored.py`, `backup-verify-phase3.sh`, `verify-phase3-recovery.py`.
- Relatórios parcial/final, evidências JSON e capturas do estúdio.

Modificados:

- Backend: `app/config.py`, `app/main.py`, `app/worker.py`, `app/intelligence/qwen.py`, `migrations/env.py`, `Dockerfile`.
- Frontend: `src/main.tsx`, `src/styles.css`, `package.json`, `package-lock.json`, `tests/editorial.spec.ts`, `nginx.conf`.
- Operação: `compose.yaml`, `scripts/serve-test.py`, `scripts/verify-db.py`.
- Documentação: `README.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `DEPLOYMENT.md`, `docs/RELATORIO_PROJETO.md`; relatório histórico da Fase 2 preservado em arquivo próprio.

## 14. Sincronização workspace e EC2

Código da aplicação, configurações e documentação textual são sincronizados na pasta exclusiva `/opt/slax-social`. A conferência por SHA-256 confirmou **87 arquivos sem diferenças**. Nos cinco serviços Python, os **26 arquivos da aplicação em execução** coincidiram com a fonte; a configuração do proxy web também coincidiu. O manifesto está em `private/phase3-source-manifest.json`, e o resultado resumido nas evidências.

Diferenças intencionais: `.venv`, `node_modules`, builds locais, caches, `.git`, credenciais, sessões temporárias, logs, backups e volumes não são copiados como fonte. Capturas PNG de navegador e cópias locais dos exemplos são evidências no Mac; os originais de mídia, banco e backups permanecem na EC2. Esses arquivos não são expostos pelo servidor web.

A sessão temporária utilizada no navegador foi revogada ao terminar os testes; a revogação foi confirmada por HTTP 401. Seus dados não constam dos relatórios. Sessões existentes do usuário foram preservadas.

## 15. Implementado, não testado e pendente

**Implementado e testado:** estúdio, versões, Qwen real, mídia nas três durações, modo adaptativo/24 fps, arquivos autenticados, controles de decisão, auditoria, regressão, migração, backup/restauração e preservação da baseline.

**Implementado, sem validação humana final:** adequação editorial, pronúncia e naturalidade das prévias reais; decisão final sobre o exemplo no painel. O ramo positivo de aprovação não foi usado para aprovar notícia real.

**Pendente operacional:** aceite/rejeição do usuário; observação prolongada do agendador e capacidade; backup externo; testes Safari/iOS; eventual melhora gratuita da locução, somente após avaliar recursos e autorização de escopo. Não foi instalado outro modelo TTS/IA.

## 16. Validação pelo usuário e próxima fase

1. Entre em https://social.slax.com.br com sua conta existente e abra **Estúdio de vídeos**.
2. Abra a produção sobre o concerto da UFSC e confira as fontes e o aviso de prévia não verificada.
3. Assista/escute as durações disponíveis; a versão atual é de 45 s. No histórico, baixe as versões de 30 e 60 s.
4. Confira datas, atribuição, legendas, voz, identidade visual e contexto. Registre a revisão; se precisar de ajustes, rejeite com justificativa.
5. A aprovação exige verificação humana atual das fontes e nova renderização com essa condição. Não altere a classificação só para liberar o botão.
6. Após a decisão humana, atualizar este relatório e o status da Fase 3. **Sem essa etapa, não declarar encerramento integral.**

Recomendações para a Fase 4, ainda não autorizada: definir redes e escopo, OAuth oficial com menor privilégio, idempotência, aprovação vinculada à versão exata, limites por rede, revogação de credenciais e trilha de publicação. Não iniciar conectores ou postagem antes de autorização expressa.
