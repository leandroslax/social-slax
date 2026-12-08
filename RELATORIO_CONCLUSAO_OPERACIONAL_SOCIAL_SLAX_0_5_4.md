# Social SLAX — correções operacionais e implantação 0.5.4

Data: 07/12/2026. Parecer: **GO CONDICIONAL para os fluxos editoriais descritos abaixo; projeto integral ainda não concluído.**

## Resultado executivo

Atualização produtiva de **0.5.3 para 0.5.4** em https://social.slax.com.br. API, web e worker de vídeo atualizados; sete serviços saudáveis. Fonte local e fonte implantada conferem em **256 hashes**. Schema permanece `020_editor_conversations`, com 80 tabelas; nenhuma migration produtiva executada. Nginx, DNS, certificados e serviços de outros projetos não foram alterados.

O diagnóstico encontrou coleta ativa de RSS — 221 artigos, 204 tendências e 30 coletas concluídas no instante da inspeção — e problemas reais nos caminhos de produção, exportação, direitos e disponibilidade de IA. Isso não significa que todas as telas ou integrações históricas estejam operacionais.

## Implementado e testado

- **Alibaba Cloud Model Studio / qwen-flash** no Editor, equipe editorial e planejamento de novos vídeos. Duas chamadas reais com conteúdo fictício passaram pelo adaptador e pelas validações editoriais. Propostas dependem de aplicação humana; não aprovam nem publicam.
- Seleção explícita de provedor, aviso de envio de texto, referências e histórico ao provedor externo, estados de indisponibilidade e saldo. Sem troca silenciosa para outro provedor.
- Limites: uma inferência por vez, timeout de 45 s, contexto limitado, resposta limitada, 20 chamadas/dia e orçamento estimado **US$ 0,50 total, sem renovação automática**, controlado atomicamente no Redis persistente. Falhas mantêm reserva conservadora. Não confundir estimativa com faturamento certificado.
- Agentes de seleção, evidências, roteiro e qualidade registrados por etapa, sob solicitação. Não são agentes com acesso irrestrito à internet ou autorização para conceder direitos.
- Importação literal da pauta aprovada vinculada à tendência para o formulário do Estúdio. Ação não salva, reescreve ou aprova automaticamente. Roteiro manual continua disponível; botão Qwen respeita disponibilidade/autorização.
- Validação real de uploads MP4/MOV: ferramentas presentes na imagem API, duração/dimensões válidas, timeout, restrições de protocolos e limpeza somente dos arquivos recém-criados em caso de erro.
- Renderização FFmpeg com threads limitadas. Modo marca d’água preserva áudio, enquadramento e duração. Modo de adaptação voltou a renderizar no container limitado.
- Download final autenticado exige resultado real, aprovação e direitos atuais; revogação bloqueia o download final. Simulação aparece explicitamente na interface. A prévia autenticada continua acessível para revisão e não deve ser tratada como autorização para publicar.
- Processamento acompanhado por polling serializado e cancelado ao sair da tela. Erros de formulário em português sem devolver dados de entrada sensíveis.
- Configuração malformada de render retorna erro controlado antes de criar job/auditoria de criação. Rejeita tipos inválidos, valores não finitos e textos excessivos.
- Capa extraída após o fade inicial: o primeiro frame preto da demonstração identificou o defeito. O teste real verificou a correção sem modificar o MP4.

## Arquitetura e produção

| Serviço | Imagem após atualização | Saúde |
|---|---|---|
| API | slax-social-api:0.5.4 | healthy |
| Web | slax-social-web:0.5.4 | healthy |
| Worker vídeo | slax-social-studio:0.5.4 | healthy |
| Worker coleta | slax-social-api:0.5.3 | healthy, preservado |
| Scheduler | slax-social-api:0.5.3 | healthy, preservado |
| PostgreSQL | postgres:17-alpine | healthy, preservado |
| Redis | redis:7.4-alpine | healthy, preservado |

EC2 Ohio `i-0da0c10d608a75241`, IP observado `18.191.27.52`, diretório `/opt/slax-social`, Compose canônico `/opt/slax-social/compose.ohio.json`, projeto `slax-social-ohio`. Web permanece vinculada a loopback `127.0.0.1:18120`, atrás do Nginx existente. Não foram abertas novas portas.

Os 12 registros de containers dos demais projetos mantiveram os mesmos IDs e horários de início. SmartPMS, Airflow, Ollama e Zabbix continuaram nos estados anteriores; o init do Airflow já estava encerrado. Saúde de aplicação profunda desses outros projetos não foi testada. OpenJarvis da instalação antiga não foi identificado nesta baseline: não declarar sua recuperação ou saúde.

Qwen local/Ollama não recebeu inferência nem novo modelo. OpenCode/OpenAI permanecem desabilitados no Social. A chave usada é **Alibaba**, com interface compatível com OpenAI; não é a assinatura ChatGPT. Chave em arquivo protegido, montado somente na API, fora do código e dos relatórios. A chave enviada no chat deve ser substituída no provedor e pelo mecanismo de entrada oculta.

## Arquivos criados e modificados

O inventário verificável está em `docs/completion-20261207/FILES_CHANGED.json`: 19 arquivos existentes modificados contra o backup, dois novos dentro dos diretórios respaldados e 42 arquivos do manifesto sem baseline anterior registrada (principalmente testes; não confundir com arquivos comprovadamente novos).

| Área | Arquivos principais |
|---|---|
| Configuração/versão | `backend/app/config.py`, `backend/app/main.py`, `frontend/package.json`, `frontend/package-lock.json` |
| IA | novo `backend/app/editorchat/alibaba.py`; `editorchat/provider.py`, `router.py`, `agents.py`; `backend/app/accounts18/service.py` |
| Estúdio | `backend/app/studio/router.py`, `service.py`, `render.py` |
| Republicação | `backend/app/reshare48/router.py`, `service.py` |
| Interface | `frontend/src/Studio.tsx`, `ResharePanel.tsx`, `EditorialChat.tsx`, `VideoProject.tsx`, `api.ts` e assets compilados |
| Testes | `backend/tests/test_alibaba_adapter.py`, `test_studio.py`, `test_reshare48.py`; `frontend/tests/alibaba-completion.spec.ts`, `frontend-completion.spec.ts`, `zzzzzz_reshare48.spec.ts` |
| Auxiliares/documentação | `scripts/configure-alibaba.py`, `scripts/serve-test.py`; README, ROADMAP, ARCHITECTURE, DEPLOYMENT, este relatório e evidências em `docs/completion-20261207/` |

Auxiliares privados de testes/deploy permaneceram fora do pacote de aplicação. Não contêm credenciais embutidas. Os documentos anteriores foram preservados em `docs/completion-20261207/history/`.

## APIs e banco

- `GET /api/studio/status`: disponibilidade do Qwen e caminho manual, sem inferência.
- `GET /api/studio/productions/{id}/brief-draft`: importação restrita a pauta aprovada/verificada e vínculo atual; permissões de editor/admin.
- Endpoints existentes de `/api/editor-chat/…`: aceitam `engine=alibaba`, incluindo mensagens e etapas de agentes; status e catálogo expõem capacidades/saldo.
- Download existente `/api/reshare48/jobs/{id}/download`: resultado real, autenticação e direitos atuais.
- Nenhuma tabela ou migration criada nesta correção. Orçamento e limites de chamadas usam Redis; preservar seu volume. Não zerar contadores para contornar o teto.

## Testes e evidências

| Verificação | Resultado real |
|---|---|
| Backend completo no Mac | **573 passaram, 6 skips**, 172,50 s |
| Playwright completo | **24 passaram**, aproximadamente 1,5 min |
| TypeScript e Vite | build aprovado; evidência de build e testes direcionados salva |
| Linux isolado, mídia/Estúdio/Alibaba | **105 passaram**, nenhum skip, 75,22 s |
| Adaptador Alibaba real, texto fictício | **2/2 passaram**, 2,967 s, nenhuma proposta aplicada |
| Navegador autenticado pré-deploy | 16 páginas, 0 erros JS/0 falhas API; sessão temporária revogada |
| Domínio pós-deploy | `/`, live e ready HTTP 200; live informa **0.5.4** |
| Proteção sem sessão pós-deploy | auth/me, editor-chat/status e studio/status HTTP 401 |
| Backup/restauração isolada | schema 020, 80 tabelas, 1 usuário, 221 artigos preservados |
| Integridade fonte implantada | **256/256 hashes** |

Os seis skips locais exigiam FFmpeg ausente no Mac e foram cobertos pelos testes reais Linux. As 105 verificações Linux incluem sobreposição com a suíte completa; não somar como testes únicos. Há um aviso de depreciação do TestClient/httpx, sem falha. A suíte Playwright utiliza contratos/mock nos fluxos externos; não prova publicação real ou OAuth real.

Demonstração real sintética: **30 s, 1080×1920, H.264/AAC, voz eSpeak PT-BR, 13 segmentos de legendas**, decode integral aprovado. Não foi humanamente aprovada e não contém inferência real. Não equivale a qualidade profissional de vídeo gerado por API. A capa preta original é evidência do defeito anterior; a correção posterior foi validada por teste real.

Evidências em [docs/completion-20261207](docs/completion-20261207): `BACKEND_JUNIT.xml`, logs das suítes, `ALIBABA_LIVE_VALIDATION.json`, `FACTORY_EXECUTION.json`, `BACKUP_RESTORE.json`, `DEPLOY_RESULT.json`, `POSTCHECK.json`, `PUBLIC_CHECK.json`, `PUBLIC_BROWSER.json`, capturas e `demo/video.mp4`.

A navegação autenticada pós-deploy com conta do usuário permanece para validação dele; não foi reutilizada a sessão administrativa revogada. Tela pública pós-deploy e contratos locais são verificações separadas.

## Agentes e Slax Software Factory

As responsabilidades de arquitetura, backend, frontend, engenharia de IA e QA foram usadas pelos agentes Codex. Adicionalmente, a Factory nativa executou gerente → QA com `qwen3-coder-flash`, somente sobre um cenário fictício. Sua saída foi limitada a duas etapas por agente e não representa auditoria completa do código pela Factory. Nenhum diagnóstico ou métrica interna da produção foi enviado a essa execução externa. A distinção evita atribuir aos agentes externos trabalho que foi executado no workspace.

## Recursos e custos

Amostra pós-deploy: 61,77 GiB de RAM total, aproximadamente 57,04 GiB disponíveis; sem swap configurada. Load averages 0,21 / 0,32 / 0,26. Disco: 28,90 GiB usados e 454,94 GiB livres. São amostras, não máximos históricos.

API: 84,91 MiB/512 MiB, CPU 0,11%; web: 12,43 MiB/96 MiB, CPU 0%; vídeo: 117,4 MiB/1 GiB, CPU 0,03%. Demais serviços e amostra completa em `POSTCHECK.json`.

Render sintético: 7,493 s, 7,462 s CPU de processos filhos, pico de RSS amostrado 136.040 KiB (~132,9 MiB), pico instantâneo CPU amostrado 119,7%, MP4 1.494.775 bytes, artefatos 4.384.678 bytes. Container limitado a 1 CPU/1 GiB; pico amostrado instantâneo não é consumo sustentado. Testes de mídia sem rede; canário Alibaba sem porta pública, 0,5 CPU/256 MiB.

| Uso externo | Custo estimado por tokens |
|---|---:|
| Probe inicial qwen-flash | US$ 0,000004 |
| Factory gerente/QA qwen3-coder-flash | US$ 0,0083127 |
| Duas chamadas do adaptador qwen-flash | US$ 0,000104 |
| **Total de testes estimado** | **US$ 0,0084207** |

Teto autorizado US$ 1. Não foi consultada fatura: custo efetivamente cobrado ainda não verificado. Estimativas usam preços oficiais registrados em `AI_BUDGET.json`. Novas interações da aplicação descontam do teto não renovável de US$ 0,50; sem APIs pagas de imagem, voz ou vídeo e sem publicação. Recursos EC2 já existentes continuam sujeitos ao contrato AWS; não afirmar custo de infraestrutura zero.

## Problemas corrigidos e dificuldades da validação

1. FFmpeg falhava com EAGAIN/“Resource temporarily unavailable” no modo de adaptação; threads de decodificação, filtros e codificação foram limitadas. Reteste real aprovado.
2. API anterior não tinha ffprobe; candidato reutiliza a base Studio com ferramentas instaladas, sem download de modelo.
3. Revogação de direitos não bloqueava todos os caminhos finais e exportação simulada era ambígua; guardas e estados corrigidos.
4. Capa no tempo zero pegava fade preto; extração após início e teste de integridade corrigiram o comportamento.
5. Configurações inválidas podiam causar 500; validação antecipada cobre tipos e limites.
6. Auxiliar isolado apresentou erro de `Path.chown` e caminho Python; corrigidos antes da chamada real, sem custo dessas falhas. Nenhum serviço produtivo foi usado como ambiente de escrita dos testes.

## Backup, rollback e sincronização

Backup privado remoto: `/opt/slax-social/private/completion-20261207/backup`. Inclui código anterior, Compose, vhost, banco, mídia e segredos protegidos. Restauração do banco e extração da mídia testadas exclusivamente em ambiente isolado. Dump adicional pré-deploy preservado. Imagens 0.5.3 e volumes mantidos.

Rollback operacional, se necessário: restaurar o Compose anterior desse backup e recriar **somente** `api web video-worker` com `docker compose -p slax-social-ohio -f /opt/slax-social/compose.ohio.json up -d --no-deps --pull never --timeout 90 api web video-worker`. Confirmar versão/health, desativação Alibaba e preservar Redis/volumes. Restaurar fonte a partir do arquivo anterior para manter workspace remoto coerente. Não executar `down -v`, downgrade ou restore destrutivo do banco. Não houve alteração de schema, portanto rollback da aplicação não requer restauração do banco. Restauração produtiva não foi executada nem testada: somente isolada.

A verificação de implantação abortava se a fonte produtiva tivesse divergido do backup; não houve divergência. Inventário dos 256 arquivos em `SOURCE_HASHES.json`. A documentação desta entrega foi sincronizada separadamente, com hashes próprios; ela não integra a imagem web.

## Pendências e riscos explícitos

- Meta/YouTube: credenciais oficiais, permissões, OAuth e homologação real ainda pendentes; publicação desabilitada. Não postar agora com estes resultados de teste.
- Ambientes privados/compartilhados não reprovisionados (`ACCOUNTS_ENABLED=false`). Usuários de Equipe compartilham a operação; não prometer isolamento entre contas. Requisito antigo de contas independentes permanece pendente na nova EC2.
- Conta Raphael e dados antigos não recuperados sem acesso ou backup da EC2 anterior. Não foram inventados registros.
- Novo vídeo iniciado só pela conversa ainda não atravessa automaticamente todas as etapas até MP4. Há planejamento e rascunhos; Estúdio ainda depende de tendência vinculada ou de preenchimento manual apropriado.
- Radar usa fontes configuradas/RSS, não monitora toda a internet. A ação legada de análise Qwen não foi convertida à Alibaba nesta entrega.
- Calendário e Analytics ainda contêm funcionalidades futuras. Geração profissional de imagens, vídeo e voz por provedores permanece pendente/configurada para não chamar.
- Validadores impedem URLs, números e citações novos detectáveis; não garantem ausência de alucinação semântica. Fontes e afirmações exigem revisão humana.
- Estimativa de orçamento depende de preços/tokens e persistência Redis; não substitui teto financeiro do provedor. Recomenda-se também limitar a conta no painel Alibaba.

## Próximos passos e aceite do usuário

1. Abrir o domínio e recarregar sem cache; seguir [guia operacional](docs/completion-20261207/COMO_USAR.md).
2. Testar a conversa Alibaba com conteúdo não sensível, comparar e aplicar explicitamente um rascunho.
3. Revisar importação de pauta aprovada, upload próprio e prévia com marca; não publicar.
4. Priorizar isolamento real de ambientes antes de adicionar usuários que não devam compartilhar dados.
5. Concluir passagem de projetos de conversa para Estúdio, integração das ações legadas do Radar e conectores oficiais de publicação em etapa posterior autorizada.

**Conclusão:** infraestrutura e correções desta versão implantadas e testadas nos escopos documentados. O projeto completo não está encerrado; as pendências acima impedem declará-lo integralmente funcional ou pronto para publicação automática.
