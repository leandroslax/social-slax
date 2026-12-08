# Social SLAX — Editor conversacional 0.5.1

20/11/2026 — `America/Sao_Paulo`.

## Resultado

**Implementado, testado e implantado em https://social.slax.com.br.** O menu **Editor de conteúdo** permite conversar sobre uma pauta existente ou um texto/roteiro colado. O Qwen local foi iniciado com a autorização específica do usuário e respondeu por meio da API pública. O modo inicial continua sendo o editor local, explicitamente identificado como não generativo.

Aplicar uma proposta exige confirmação humana. Pautas modificadas voltam a rascunho, perdem o aceite anterior e exigem nova revisão. Nenhum vídeo foi gerado ou publicado nesta entrega. Nenhuma API paga foi acionada.

## Escopo entregue

- Conversas persistentes e histórico por ambiente privado ou compartilhado, com título, corpo e fontes preservados.
- Seleção de pauta ou criação de rascunho livre; roteiro pode ser colado como texto.
- Pedidos livres ao Qwen existente; modo local com comandos explícitos e edição manual.
- Comparação antes/proposta, confirmação para aplicar, versões e bloqueio de sobrescrita quando a pauta ou conversa muda.
- Idempotência por mensagem, limites de requisições e quantidade de mensagens, permissões admin/editor e leitura para viewer.
- Auditoria de abertura, mensagens e aplicação; dados completos ficam no banco do ambiente, não no Redis global.
- Controle global de uma inferência admitida por vez pelo editor, usando o lock já utilizado pelo radar no Redis raiz. Falha nesse controle bloqueia a inferência.
- Status real do Qwen e botão para verificar disponibilidade. Falhas deixam o conteúdo salvo intacto.
- Interface responsiva, validada em desktop e largura de 390 pixels.

O editor **não modifica diretamente versões de roteiro, cenas, legendas sincronizadas ou MP4 do Estúdio**. Não confirma fatos ou direitos automaticamente. Pedir “30 segundos” produz uma sugestão textual, sem certificar a duração de uma futura narração.

## API e banco

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/api/editor-chat/status` | Disponibilidade e bloqueios |
| GET/POST | `/api/editor-chat/conversations` | Listar/abrir conversa |
| GET | `/api/editor-chat/conversations/{id}` | Histórico no ambiente ativo |
| POST | `/api/editor-chat/conversations/{id}/messages` | Propor ajuste local ou Qwen |
| POST | `/api/editor-chat/conversations/{id}/proposals/{turn}/apply` | Aplicação explícita como rascunho |

Migration aditiva **020_editor_conversations**, após `019_professional_editorial`: tabelas `editor_conversations` e `editor_turns`, FKs, índices e unicidade da chave de mensagem por conversa. Os três bancos passaram de 78 para **80 tabelas**, primeiro em clones restaurados e depois em produção. Nenhuma tabela ou dado anterior foi removido; downgrade destrutivo é bloqueado.

Os ambientes privados continuam em bancos separados. Membros autorizados de um ambiente compartilhado veem suas conversas em comum. Não existe uma base global de prompts ou histórico compartilhada entre ambientes privados.

## Qwen: configuração e validação real

Reutilizado o modelo já presente `Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf`, arquivo de 18.556.689.568 bytes. Não houve download ou instalação de modelo. Transporte: API → volume Unix `/run/qwen` somente leitura → bridge existente → serviço loopback `127.0.0.1:8080`.

- Serviço `qwen-server`: ativo, zero reinícios automáticos observados.
- Override **temporário** em `/run/systemd/system/qwen-server.service.d/90-social-editorchat.conf`.
- `MemoryMax=20G`, `CPUQuota=200%`, `Restart=no`.
- Threads de inferência: 2; paralelismo: 1; contexto existente: 8192; `--no-warmup` no início controlado.
- Limites da aplicação: payload de contexto até 5500 bytes, últimos dois turnos com instrução/resposta limitadas a 400 caracteres cada, até 384 tokens de saída, timeout de inferência 75 s, lock de admissão 120 s.
- Proxies: timeout de 100 s no Nginx web e 105 s no virtual host Social, limitados à rota de mensagens. Configurações dos demais sites e certificados preservadas; apenas reload gracioso do Nginx.
- Resposta JSON estrita; campos não alterados podem ser `null` e são preservados pelo servidor. URLs, números e citações não sustentados pelo conteúdo/pedido são rejeitados. Isso reduz riscos, sem garantir veracidade absoluta.

| Tentativa real | Ambiente | Resultado | Tempo | Tokens entrada/saída |
|---|---|---|---|---|
| Inicial | Banco isolado restaurado | Timeout, HTTP 503; sem aplicação | 75,104 s | Indisponíveis |
| Após otimização | Banco isolado restaurado | HTTP 200; título proposto; corpo/fontes preservados | 22,895 s | 342 / 40 |
| Pós-deploy | HTTPS público, rascunho sintético | HTTP 200; proposta não aplicada | 16,027 s | 385 / 56 |

Foram **três solicitações reais controladas**, duas concluídas. Totais conhecidos das respostas concluídas: 727 tokens de entrada e 96 de saída. Não há contagem final da chamada interrompida. Consultas de disponibilidade não iniciam inferência.

Os limites em `/run` expiram ao reiniciar a máquina. Não foi alterada a configuração de habilitação no boot. Persistência desses limites e operação contínua do modelo compartilhado precisam de decisão operacional posterior.

## Testes e evidências

| Validação | Resultado |
|---|---|
| Backend completo, código final | **477 passed, 2 skipped**, 73,24 s |
| Testes específicos do editor | **14 passed**, 2,71 s |
| Playwright completo | **14 passed**, 49,6 s |
| Playwright afetado, após botão de disponibilidade | **1 passed**, 7,6 s |
| TypeScript + Vite | Build aprovado, 1,35 s |
| Ruff no escopo alterado | Aprovado |
| Migration em SQLite descartável | Upgrade/check aprovados |
| PostgreSQL: 3 clones restaurados, migration 020 | 80 tabelas; Alembic check sem alterações pendentes |
| Imagem anterior 0.5.0 nos clones com schema 020 | Leitura compatível |
| Canário PostgreSQL/Redis isolado | **13 verificações aprovadas** |
| HTTPS autenticado nos 3 ambientes | Criar conversa, propor sem aplicar, histórico, CSRF e flags aprovados |
| Isolamento real | **6 acessos cruzados negados com 404** |
| Anônimo | HTTP 401 |
| Qwen real | Dois sucessos após uma falha por timeout, descritos acima |
| Navegador em produção | Desktop/mobile aprovados, sem overflow e sem erros de página |
| Integridade do código | **199 arquivos** iguais entre workspace/EC2; **151 arquivos Python** iguais dentro da imagem API |
| Integridade de negócio | Hashes de usuários, pautas e cadastros centrais iguais ao backup pré-deploy |

Os dois skips são preservados no JUnit; não contam como testes aprovados. Existe um aviso de depreciação de `httpx`/Starlette no ambiente de teste, sem falha. Os testes simulados não substituem homologação editorial com conteúdo real.

Evidências locais:

- [JUnit completo](docs/editorchat/BACKEND_JUNIT.xml)
- [Implantação, recursos e verificações](docs/editorchat/DEPLOYMENT_EVIDENCE.json)
- [Hashes de sincronização](docs/editorchat/SOURCE_INTEGRITY.json)
- [Navegador produtivo](docs/editorchat/PRODUCTION_BROWSER.json)
- [Desktop produtivo](docs/editorchat/production-desktop.png)
- [Celular produtivo](docs/editorchat/production-mobile.png)
- [Guia de utilização](docs/editorchat/COMO_USAR.md)

Logs completos e scripts operacionais estão no diretório privado local `private/editorchat/`. Backups e evidências operacionais na EC2: `/opt/slax-social/private/editorchat-20261120/`. Segredos, cookies e credenciais não foram incluídos neste relatório.

## Estado da produção e preservação

- API e web: **0.5.0 → 0.5.1**. Somente esses containers foram recriados.
- Worker, video-worker e scheduler permanecem nas imagens **0.5.0**, suficientes para esta entrega síncrona, sem novas tarefas Celery. Bridge preservado em `0.4.3-rc2`.
- Oito serviços históricos do Social SLAX em execução e `healthy`, sem reinícios automáticos registrados.
- PostgreSQL e Redis preservados; dois workers respondem em cada um dos três brokers consultados.
- Site, `live`, `ready`, Qwen e OpenJarvis: **HTTP 200**. Nginx, Qwen e OpenJarvis ativos.
- **107 dos 109 containers originais** preservaram identidade e horário de início; os outros dois são API/web atualizados. A comparação imediatamente anterior à ativação preservou 115 containers, incluindo verificadores novos.
- Inventário final: **117 containers, 39 em execução**. Verificadores PostgreSQL/Redis novos foram parados; seus dados e containers foram preservados.
- Existem nove containers **parados** com estado histórico de healthcheck `unhealthy`. Não são serviços ativos saudáveis/novamente homologados; foram preservados sem intervenção. Não havia container em execução com health `unhealthy` na consulta final.
- Usuários, pautas e tabelas centrais de identidades/ambientes/membros: hashes iguais ao backup pré-deploy. As pautas de GTA permanecem aprovadas nos dois ambientes privados onde já existiam.
- Foram criadas três conversas sintéticas **[VALIDAÇÃO 0.5.1]**, uma por ambiente. Todas as propostas produtivas permanecem não aplicadas. Sessões temporárias de validação foram revogadas.

## Recursos e custos

Medições são amostras, não garantia de pico global de toda a execução.

| Item | Observação |
|---|---|
| API, amostra final | 93,93 MiB / limite 512 MiB; CPU 0,11% |
| Web, amostra final | 7,738 MiB / limite 96 MiB; CPU 0,00% |
| Qwen, memória final observada | 14.614.315.008 bytes ≈ 13,61 GiB; limite 20 GiB |
| Memória disponível no host ao final | 15.501.176.832 bytes ≈ 14,44 GiB |
| Load average final | 0,61 / 0,56 / 0,96 |
| Disco livre final | 126.686.621.696 bytes ≈ 118 GiB |
| Disco, amostras durante validação | Uso 60% |
| Swap em amostras | ≈ 7,94 GiB de 16 GiB; sem alteração da configuração |
| Concorrência do Qwen | Uma admissão global por vez; serviço paralelo 1, CPU limitada a 2 CPUs |

A amostragem capturou estado após a requisição controlada; não mede isoladamente o pico de CPU de cada inferência. Não foi realizado teste prolongado de carga. O uso de swap requer acompanhamento; disponibilidade de RAM não demonstra ausência de pressão em todos os momentos.

**Custos externos efetivos desta entrega:** zero chamadas pagas; nenhum crédito comprado; nenhuma publicação. O Qwen consumiu recursos da EC2 já existente. Não foi calculado custo incremental de EC2/armazenamento, nem estimativa monetária futura. Tokens conhecidos são os indicados na tabela e não uma fatura.

## Problemas corrigidos

1. Inicialização com warmup não atingiu prontidão no prazo: serviço interrompido de forma controlada; novo início com opção já suportada `--no-warmup`, 2 threads e mesmos limites autorizados.
2. Primeira conversa real excedeu 75 s: prompt de execução reduzido e protocolo aceita somente campos alterados. Preservação ocorre no servidor; validações editoriais foram mantidas e testadas. Retry real passou em 22,895 s.
3. Falha de infraestrutura do lock global: passou a negar admissão com 503 em vez de prosseguir; teste específico aprovado.
4. Seleção de estilo no planejamento de cenas revertia: corrigidos handlers React para `onChange`; regressão Playwright passou.
5. Seletores/esperas dos testes do chat ajustados para aguardar a lista assíncrona e identificar corretamente o combo Conversa. A primeira captura produtiva falhou por espera do teste; repetição aprovada. Encerramento de sessão requer JSON; requisição corrigida e logout 204 confirmado.

## Arquivos criados/modificados

Criados:

- `backend/app/editorchat/{__init__.py,models.py,router.py,provider.py,prompt.txt,prompt_runtime.txt}`.
- `backend/migrations/versions/020_editor_conversations.py`.
- `backend/tests/test_editorchat.py`.
- `frontend/src/EditorialChat.tsx`.
- `frontend/tests/zzzzzzzzz_editorchat.spec.ts`.
- `docs/prompts/EDITOR_CONVERSACIONAL_SOCIAL_SLAX.txt`.
- `docs/editorchat/`: guia, capturas, JUnit, evidências JSON e inventário.
- Este relatório e scripts privados de preparação, backup, testes, transferência, ativação e validação.

Modificados:

- `backend/app/config.py`, `backend/app/main.py`, `backend/migrations/env.py`.
- `frontend/src/main.tsx`, `frontend/src/styles.css`, `frontend/src/SceneWorkshop.tsx`.
- `frontend/nginx.conf`, `frontend/package.json`, `frontend/package-lock.json`, build `frontend/dist`.
- `README.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `DEPLOYMENT.md`.
- Na EC2: compose resolvido do Social, fontes correspondentes, virtual host exclusivamente Social e override temporário autorizado do Qwen.

O compose histórico do workspace **não foi aplicado** sobre a produção. A configuração produtiva foi derivada do compose resolvido existente e preservou os demais serviços, redes, volumes e limites.

## Backup e rollback

Backup dos três bancos, configurações e chaves protegidas, árvores anteriores e três volumes de mídia. Dumps e mídias foram restaurados em ambiente isolado; nova rodada de dumps pré-deploy também foi restaurada e comparada. Imagens anteriores foram preservadas.

Rollback operacional, se necessário:

1. Confirmar o motivo e pausar novas alterações editoriais. Preservar primeiro um dump atual; não restaurar dump antigo sobre dados novos sem autorização.
2. Restaurar o compose salvo em `backup/compose-pre-activation.yaml`, usando o projeto `slax-social`; recriar **somente api e web** com imagens 0.5.0.
3. Restaurar `backup/social-pre-activation.conf`; executar `nginx -t` e reload gracioso se necessário.
4. **Manter schema 020 e conversas**. A imagem anterior foi testada em leitura com essa migration aditiva. Não executar downgrade/destruição de tabelas.
5. Validar site/live/ready, dados, workers e outros projetos. Parar/remover o override temporário do Qwen exige coordenar o uso compartilhado; não fazer isso automaticamente durante atendimento de outra aplicação.

Restauração de backup foi testada, mas o rollback completo de produção **não foi disparado**, pois não houve falha na ativação. Imagens antigas não exibem o novo editor; histórico permanece preservado no banco para retorno ao código novo.

## Pendências e limites

- Qualidade editorial de reescritas longas, múltiplos assuntos e duração audiovisual ainda requer avaliação humana. Os testes reais utilizaram textos sintéticos e ajustes de título.
- Modelo local é voltado a código, pode recusar/responder mal e ultrapassar timeout com textos maiores. O editor falha sem aplicar; não há garantia de latência.
- Contexto limitado pode rejeitar conteúdos aceitos pelo campo de texto maior; mensagem orienta reduzir ou abrir outra conversa. Somente os dois últimos turnos entram no prompt, embora o histórico completo fique salvo.
- Não há interrupção de inferência pelo botão da interface; há timeout, limites e paralelismo restrito. Teste prolongado de concorrência compartilhada e cancelamento no bridge não foi executado nesta entrega.
- Inferência síncrona ocupa uma thread da API. Avaliar fila dedicada antes de aumentar usuários/limites.
- Persistência dos limites Qwen após reboot e observabilidade contínua continuam pendentes.
- Sem integração de publicação real em YouTube/Meta nesta entrega, sem OAuth de produção novo e sem geração paga.
- Aplicação vinculada exige nova revisão; não reaprova pauta ou vídeo automaticamente.
- Guia antigo da plataforma continua histórico; o novo guia complementar cobre este editor.

## Validação pelo usuário

Abra **Editor de conteúdo**, escolha uma pauta ou cole um texto, abra a conversa, selecione **Qwen local** e envie um ajuste curto. Compare a proposta e aplique somente se desejar alterar o rascunho. Para sua pauta de GTA, a criação de uma conversa não muda a aprovação; aplicar mudanças à pauta exige revisão novamente.

**Parecer:** entrega do editor implantada e tecnicamente validada no escopo descrito. Publicação automática, qualidade audiovisual profissional e integrações externas não estão liberadas por este parecer. Aguardar novas instruções do usuário.
