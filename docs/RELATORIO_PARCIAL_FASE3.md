# Social SLAX — relatório parcial do projeto

Data de referência: **04/11/2026**, fuso America/Sao_Paulo.  
Aplicação: https://social.slax.com.br — release implantada **0.3.0**.  
**Fase 3 em validação; ainda não concluída.** Este documento registra o trabalho até este ponto, sem substituir uma validação final de produção.

## 1. Resumo executivo

As Fases 1 e 2 estabeleceram a central editorial: autenticação, permissões, equipe, pautas, aprovação humana, auditoria, radar RSS regional e integração privada com o Qwen existente. A Fase 2 foi implantada e validada; seu relatório histórico está em [RELATORIO_PROJETO.md](RELATORIO_PROJETO.md).

Na Fase 3 foram implementados e implantados o estúdio de produção, roteiros versionados, áudio em português, legendas, geração vertical de MP4 e revisão humana. A suíte local passou com 54 testes e o fluxo de navegador passou com serviços simulados. Um benchmark real na EC2 gerou vídeo técnico sintético de 45 segundos com sucesso.

**A cadeia completa com notícia real ainda não passou:** a primeira resposta do Qwen para o roteiro foi recusada pela validação (`qwen_invalid_script`). A produção permaneceu em erro, sem roteiro aceito, vídeo de notícia real ou aprovação. A causa específica ainda precisa de diagnóstico. O sucesso do benchmark de vídeo não equivale ao sucesso desse fluxo completo.

Nenhuma publicação automática foi habilitada, nenhum novo modelo foi instalado e nenhum provedor pago foi contratado. A Fase 4 não foi iniciada.

## 2. Situação por fase

| Fase | Situação neste checkpoint |
|---|---|
| 0 — Auditoria | Concluída; infraestrutura compartilhada inventariada |
| 1 — Fundação | Implantada; regressões incluídas nos testes locais |
| 2 — Inteligência | Implantada e validada anteriormente; observação prolongada da coleta permanece necessária |
| 3 — Estúdio de vídeos | Código e migração implantados; validação real completa pendente |
| 4 e seguintes | Não iniciadas |

## 3. Implementado e testado

- API autenticada e interface do estúdio, seleção de tendência, histórico de produções e jobs.
- Roteiros imutáveis com versões, edição humana, título, descrição, apresentação, hashtags e referências às evidências.
- Estados de produção: PENDENTE, ROTEIRO, PROCESSANDO, REVISAO, APROVADO, REJEITADO e ERRO.
- Processamento assíncrono em filas; geração de áudio e renderização em worker próprio com concorrência limitada.
- TTS local com eSpeak NG em português brasileiro, duração alvo de 30/45/60 segundos, legendas SRT e metadados de sincronização.
- Composição própria com FFmpeg, identidade visual, marca-d’água, fontes e sinalização de prévia não verificada.
- Saída vertical 1080×1920 H.264/AAC, pôster e manifesto. Música tonal original opcional, desligada por padrão.
- Download autenticado; suporte a requisições parciais de mídia e proteção contra caminhos fora do diretório permitido.
- Aprovação administrativa explícita, confirmação de visualização e justificativa. Evidências desatualizadas ou não verificadas impedem aprovação.
- Alterar roteiro invalida aprovação anterior. Não há aprovação nem publicação decorrente da geração.
- Tratamento de falhas, espera por recursos disponíveis, isolamento de execução e limpeza apenas de temporários inativos.

Esses itens têm cobertura local automatizada; o processamento real de mídia foi comprovado separadamente com conteúdo técnico sintético. A aprovação humana em produção não foi exercida com uma notícia real nesta fase.

## 4. Implementado, mas com validação real pendente

- Geração de roteiro com Qwen no estúdio: integração implantada; a tentativa real falhou na validação da resposta.
- Fluxo notícia → roteiro Qwen → vídeo → revisão: ainda não concluído em produção.
- Reprodução e download de vídeo real pelo navegador autenticado: testes locais existem, mas a validação com mídia real de produção está pendente.
- Durações de 30 e 60 segundos: opções implementadas; benchmark real disponível apenas para 45 segundos.
- Métricas adicionais de CPU e pico de memória do processamento: instrumentação adicionada, sem medição final consolidada.
- Heartbeat próprio do scheduler: correção implantada; observação prolongada pendente.

## 5. Arquivos criados e modificados

Principais arquivos criados:

- `backend/app/studio/`: `models.py`, `schemas.py`, `service.py`, `ai.py`, `render.py`, `tasks.py`, `router.py` e `__init__.py`.
- `backend/migrations/versions/003_studio_studio.py`: quatro tabelas do estúdio.
- `backend/Dockerfile.studio`: imagem de processamento com FFmpeg, eSpeak NG e fonte local.
- `backend/app/scheduler.py`: heartbeat do agendador.
- `backend/tests/test_studio.py`: 12 testes adicionais.
- `frontend/src/Studio.tsx`: interface do estúdio.
- `scripts/fetch-sample.py`: utilitário para obtenção privada de exemplos via SSM; ainda não executado.
- `docs/studio-desktop.png` e `docs/studio-mobile.png`: capturas de validação local com fixtures.
- Este relatório parcial.

Principais arquivos modificados:

- Backend: `app/config.py`, `app/main.py`, `app/worker.py`, `app/intelligence/qwen.py`, `migrations/env.py` e `Dockerfile`.
- Frontend: `src/main.tsx`, `src/styles.css`, `package.json`, `package-lock.json` e `tests/editorial.spec.ts`.
- Operação: `compose.yaml`, `scripts/serve-test.py` e `scripts/verify-db.py`.
- Documentação: `README.md`, `ROADMAP.md` e `docs/RELATORIO_PROJETO.md`.

A relação descreve o escopo principal; a conferência final de equivalência entre todos os arquivos locais e os da EC2 ainda está pendente.

## 6. Banco de dados e recuperação

A migração aditiva **003_studio** foi aplicada no PostgreSQL. Foram criadas:

| Tabela | Finalidade |
|---|---|
| `video_productions` | Produções, estado e vínculo com tendência/evidências |
| `video_scripts` | Versões imutáveis dos roteiros |
| `video_jobs` | Execuções, arquivos, métricas e erros |
| `video_decisions` | Decisões humanas rastreáveis |

A conferência após a migração preservou 1 usuário, 0 pautas e 35 artigos existentes. Não houve exclusão de dados da Fase 1/2. Uma produção real de teste foi registrada e permaneceu em ERRO; não foi aprovada.

Backups na EC2, relativos a `/opt/slax-social`:

- `private/backups/slax-social-20261104T205733Z.dump`.
- `private/backups/slax-social-20261104T210559Z.dump`, imediatamente antes da migração.
- `private/releases/before-phase3-20261104.tar.gz`, código anterior.

As imagens 0.2.0 foram preservadas. A restauração do backup da Fase 2 havia sido validada em banco separado; **a restauração de um backup posterior à Fase 3 ainda não foi validada**. Backups no mesmo EBS não substituem cópia externa.

## 7. APIs do estúdio

Todas sob autenticação e permissões existentes:

| Método e caminho | Função |
|---|---|
| `GET /api/studio/productions` | Listar produções |
| `POST /api/studio/productions` | Criar produção vinculada à tendência |
| `GET /api/studio/productions/{id}` | Consultar produção e histórico |
| `POST /api/studio/productions/{id}/script` | Solicitar roteiro Qwen |
| `PUT /api/studio/productions/{id}/script` | Salvar nova versão humana |
| `POST /api/studio/productions/{id}/audio` | Solicitar áudio |
| `POST /api/studio/productions/{id}/render` | Solicitar vídeo |
| `POST /api/studio/productions/{id}/decision/{approve|reject}` | Registrar decisão administrativa |
| `GET /api/studio/files/{job_id}/{kind}` | Obter mídia ou metadados protegidos |

Tipos de arquivo: vídeo, áudio, pôster, legendas, marcações de legendas e manifesto. Não existe endpoint de publicação nesta entrega.

## 8. Fontes e Qwen

Fontes da Fase 2 reutilizadas: **Notícias da UFSC**, **Governo de Santa Catarina** e **Agência Brasil/EBC**. Nenhuma fonte adicional foi homologada na Fase 3. Permanecem a prioridade regional, o uso de RSS/trechos curtos e a rastreabilidade de URLs; não há licença presumida para republicar textos ou imagens de terceiros.

O teste real do estúdio utilizou uma notícia da UFSC sobre programação do Experimenta UFSC e apresentação na Fortaleza de São José da Ponta Grossa:
https://noticias.ufsc.br/2026/11/programacao-do-experimenta-ufsc-tem-show-gratuito-da-orquestra-filarmonica-na-fortaleza-de-sao-jose-da-ponta-grossa

O Qwen existente foi reutilizado pela ponte privada de socket Unix, sem outro processo de inferência nem porta pública adicional. O serviço local existente não foi reiniciado. Configuração do roteiro: timeout de 90 segundos, resposta JSON, saída de até 640 tokens e contexto limitado a até cinco evidências curtas. Validação rejeita estrutura inválida, referências desconhecidas e reprodução extensa de trechos.

O estúdio compartilha lock de recursos entre suas chamadas Qwen e renderizações. Esse controle não limita chamadas de outros projetos ao modelo.

## 9. Desempenho observado

| Medição | Resultado / alcance |
|---|---|
| EC2 inspecionada | 8 vCPU, aproximadamente 30,8 GiB de RAM utilizável |
| Memória disponível antes da atualização | Aproximadamente 10 GiB |
| Qwen existente | Aproximadamente 19,55 GiB residentes |
| Swap observado | Aproximadamente 7,8 GiB de 16 GiB; estável no ponto observado |
| Disco disponível | Aproximadamente 141 GiB |
| Benchmark real de vídeo | 45 s, 1080×1920, 24 fps, H.264/AAC |
| Tempo de processamento | 12.344 ms (cerca de 12,3 s) |
| Tamanho do MP4 | 1.995.786 bytes (cerca de 2 MB) |
| Legendas no benchmark | 15 segmentos sincronizados por trecho |
| Limites do worker de vídeo | 1 CPU e 1 GiB de RAM configurados |

**Limites configurados não são consumo medido.** Não há ainda pico de CPU/RAM do render consolidado nem medição prolongada sob concorrência. As medições do host são fotografias operacionais, não garantias de capacidade.

O benchmark usou conteúdo técnico sintético e música original opcional ativada. O artefato está na EC2 em `/opt/slax-social/private/phase3-benchmark/artifacts/benchmark/script/benchmark-first/`. Ele não constitui uma notícia pronta para publicação.

## 10. Testes executados

| Teste | Resultado |
|---|---|
| Python/API | **54 passaram**: 42 anteriores + 12 do estúdio |
| Autenticação, permissões e aprovação | Passaram em testes locais, incluindo rejeição de acesso e invalidação de aprovação |
| Contrato Qwen e falhas | Passaram com respostas simuladas; tentativa real de roteiro falhou na validação |
| Filas, deduplicação, versões e evidências alteradas | Passaram localmente |
| Mídia autenticada, Range e proteção de caminhos | Passaram localmente |
| Falha/recuperação e limpeza de temporários | Passaram localmente |
| Navegador desktop/móvel Fases 1/2/3 | Passou com IA/mídia simuladas |
| Ruff e build Vite | Passaram |
| Configuração Compose | Validada |
| Migração SQLite e PostgreSQL | Validadas; 003 aplicada na EC2 |
| FFmpeg/eSpeak reais em container isolado | Benchmark de 45 segundos passou; saída conferida com FFprobe |
| Fluxo completo de notícia real | **Não passou**: bloqueado na resposta de roteiro do Qwen |

Há um aviso de depreciação preexistente na integração Starlette/httpx. Não foi tratado como falha. Os testes de navegador não comprovam reprodução real do MP4 em produção.

## 11. Problemas encontrados e correções

- Healthcheck do scheduler usava a data de modificação da agenda e podia sinalizar falha quando não havia tarefa vencida. Foi substituído por heartbeat próprio; falta observação prolongada.
- Uma aprovação antiga de pauta poderia ser considerada diante de notícia atualizada. A verificação passou a exigir revisão compatível com a atualização das evidências; teste de regressão passou.
- Proteções adicionais rejeitam cópia extensa dos trechos e caminhos de mídia fora do armazenamento autorizado; testes passaram.
- **Pendente:** resposta real do Qwen recusada como `qwen_invalid_script`. O erro agregado ainda não permite afirmar qual regra falhou. A geração foi interrompida de forma controlada; não se deve atribuir causa sem diagnóstico.

## 12. Segurança e preservação da infraestrutura

Não foram habilitados publicação, serviços pagos ou portas internas adicionais. O processamento usa container não privilegiado, limites de CPU/RAM, filesystem restrito e comandos sem shell para a mídia. A API acessa o volume de mídia em modo de leitura. Downloads exigem sessão; não foram criados links públicos de artefatos.

O armazenamento tem quota configurada de 2 GiB e verificação de espaço livre. A manutenção remove apenas temporários inativos após 72 horas; não apaga vídeos aprovados. Novas tarefas aguardam quando faltam recursos. A geração não substitui a verificação editorial.

Foram atualizados serviços próprios do Social. Nginx e Qwen existentes não foram reiniciados. O PostgreSQL e Redis do Social não foram recriados. **A comparação final dos 23 containers da baseline e a saúde prolongada de todos os serviços ainda precisam ser repetidas após esta atualização**; a preservação integral já havia sido conferida ao concluir a Fase 2.

## 13. Pendências e limitações

1. Diagnosticar a rejeição do roteiro real, corrigir a integração e repetir a chamada Qwen com limites controlados.
2. Concluir um exemplo real até MP4, conferir fontes, áudio, legendas, reprodução e download autenticado.
3. Validar o fluxo de revisão com material real sem aprovar informação não verificada.
4. Consolidar CPU/RAM durante processamento e conferir saúde/baseline final dos serviços.
5. Conferir sincronização final do código e documentos entre workspace e EC2.
6. Gerar backup pós-atualização e testar sua restauração em banco separado.
7. Observar coleta agendada e heartbeat por período prolongado; produzir relatório final da Fase 3.

A voz eSpeak é funcional, mas tem naturalidade limitada. Legendas são sincronizadas por trechos, sem alinhamento individual de cada palavra. O visual usa composição própria; não há busca automática de imagens nem direitos presumidos sobre material externo. Verificação automática não garante veracidade. O disco compartilhado e o Qwen compartilhado exigem observação de capacidade.

## 14. Como visualizar agora

1. Acesse **https://social.slax.com.br** e entre com sua conta existente.
2. Atualize a página para carregar a versão atual e abra **Estúdio**.
3. Consulte a produção de teste e seu histórico. Neste checkpoint, ela pode aparecer em **ERRO** devido à validação do Qwen.
4. As áreas **Radar**, **Pautas**, **Equipe**, **Auditoria** e **Configurações** continuam compondo o sistema conforme seu perfil.
5. Não considere a produção em erro um vídeo pronto: ainda não há exemplo de notícia real validado ponta a ponta.

Não é necessário acessar diretamente a porta do Qwen ou serviços internos. Não compartilhe senhas ou tokens para validar a interface.

## 15. Próxima etapa recomendada

Concluir as pendências da **Fase 3**, registrar as medições e entregar o relatório final antes de iniciar a Fase 4. Integrações oficiais com redes, credenciais e publicação deverão ter escopo e autorização próprios. Este checkpoint não declara a Fase 3 concluída.
