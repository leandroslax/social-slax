# Social SLAX — contas privadas e administração compartilhada

Data: 18/11/2026. Situação: **implantado e validado** em https://social.slax.com.br.

## Atualização posterior — e-mail de login

Em 18/11/2026, o login foi alterado de `raphasou@gmail.com` para **`raphasou.vieira@gmail.com`**, conforme pedido. O hash da senha permaneceu idêntico, assim como a identidade, ambiente e associação existente. A alteração foi registrada em auditoria e precedida de backups protegidos. A validação HTTPS confirmou login novo HTTP 200, login antigo HTTP 401 e logout HTTP 204. Evidência: `docs/accounts18/LOGIN_EMAIL_CHANGE.json`. As referências ao e-mail antigo abaixo documentam a implantação original.

## Resultado executivo

Criada a conta **Raphael Vieira**, com login por e-mail **raphasou@gmail.com** e a senha inicial informada pelo solicitante. A senha não consta deste relatório e é armazenada como hash Argon2id. O login, a navegação e o logout foram verificados por HTTPS e navegador real.

Cada pessoa tem ambiente privado no mesmo domínio. O usuário antigo conserva os dados existentes; Raphael recebeu banco, filas e arquivos próprios, sem cópia do conteúdo do outro usuário. Um terceiro ambiente, **Redes compartilhadas**, permite convidar pessoas para colaborar sobre as mesmas conexões e conteúdos. O proprietário deve enviar o convite, e a outra pessoa deve aceitá-lo. Raphael não foi incluído automaticamente nesse espaço.

A colaboração de três pessoas sobre um registro sintético de conexão Instagram foi testada localmente. **Conectar/publicar em redes reais continua sujeito às integrações externas já existentes e suas pendências. Esta entrega não ativou OAuth real, publicação, Qwen ou provedores pagos.**

## Versão e infraestrutura

| Item | Antes | Depois |
|---|---|---|
| API | 0.4.3-rc2 | 0.4.4-rc1 |
| Imagem web | slax-social-web:0.4.3-rc2 | slax-social-web:0.4.4-rc1-accounts4 |
| Migration | 017_reshare48_pipeline | 018_accounts_workspaces |
| Tabelas no banco original | 62 | 68 |
| Usuários na tabela de negócio original | 1 | 1 |
| Artigos no banco original | 611 | 611 |
| Pautas no banco original | 0 | 0 |
| Containers registrados / em execução | 74 / 30 | 93 / 39 |

EC2 `i-0dce308878f46f79d`, região `us-east-1`, perfil AWS `slaxai` autenticado durante a execução. Entre os 74 containers originais, **somente API e web foram recriados**. Os outros **72 mantiveram IDs e horários de início**. PostgreSQL, Redis, workers, scheduler e bridge originais foram preservados. As configurações Nginx mantiveram os mesmos hashes; os registros systemd de Nginx, Qwen e OpenJarvis permaneceram iguais.

Site, `/api/health/live` e `/api/health/ready`: HTTP 200. OpenJarvis: HTTP 200. **O health check HTTP do Qwen já falhava antes e continuou com URLError**; não foi reiniciado ou usado para inferência. Isso permanece uma pendência preexistente, não uma declaração de Qwen saudável.

## Mecanismo implementado

- Identidade e autenticação centrais, sessões opacas vinculadas ao ambiente e associação validada no servidor.
- Bancos privados separados: `accounts18_raphael_live` e `accounts18_shared_live`, com usuários PostgreSQL próprios; acesso entre os dois bancos foi recusado no teste físico.
- Redis autenticado independente para cada ambiente novo, volumes separados e caminhos de mídia/vault próprios. O ambiente original permanece no banco/Redis/volume originais.
- API e domínio comuns, com seleção de contexto autorizada no servidor. O cabeçalho `X-Slax-Workspace` detecta abas desatualizadas; não concede acesso nem escolhe o banco por conta própria.
- Seletor de ambiente, painel de integrantes, convites internos com validade de sete dias, aceite, mudança de perfil e revogação.
- Perfis: proprietário concede/revoga acessos; administrador possui os poderes editoriais existentes; editor prepara conteúdo; leitor consulta. As permissões valem dentro do espaço selecionado.
- Listagens de usuários, pautas, configurações e demais consultas de negócio usam o banco selecionado. A identidade central do Raphael não foi inserida na tabela de usuários do ambiente privado antigo.
- Sessões antigas legítimas do proprietário são adotadas no ambiente privado original. Revogar um acesso compartilhado não remove a conta nem o ambiente privado da pessoa.
- Auditoria de login, convites, aceite, alternância, perfis e revogação, com consultas limitadas ao espaço autorizado.
- Dispatch Celery para o broker do ambiente, workers com configuração estática própria e caminhos iguais aos utilizados pela API.

Não existe compartilhamento de senha entre os colaboradores. Os ambientes são separados no aplicativo e nos recursos de dados; continuam hospedados na mesma EC2 e atendidos pela mesma API. Operadores da infraestrutura continuam com os privilégios administrativos necessários à manutenção.

## Serviços novos

Um PostgreSQL `accounts18-db`, em rede interna nova, hospeda os bancos novos e o banco de homologação preservado. Cada ambiente definitivo possui um Redis e três processos próprios: worker, video worker e scheduler. São **nove containers novos em execução**. Não foram publicadas portas adicionais.

Limites: PostgreSQL 512 MiB/0,50 CPU; cada Redis 128 MiB/0,10 CPU; cada worker 256 MiB/0,25 CPU; cada video worker 512 MiB/0,50 CPU, concorrência 1; cada scheduler 128 MiB/0,10 CPU. O total potencial de processamento audiovisual aumenta com novos ambientes; os limites por container restringem seu impacto. Nenhuma renderização foi acionada nesta entrega.

Quatro serviços descartáveis da homologação foram pausados após a validação, preservando seus dados. Seis containers de configuração preliminar foram mantidos sem execução. Nada foi apagado. Os serviços novos definitivos usam restart `unless-stopped`; seus parâmetros operacionais protegidos estão no diretório privado de preparação da EC2.

## Banco e endpoints

Migration aditiva `018_accounts_workspaces`, ensaiada antes no banco restaurado isolado. Cria:

- `account18_identities`, `account18_workspaces`, `account18_memberships`;
- `account18_sessions`, `account18_invitations`, `account18_events`.

Estado central final: duas identidades, três ambientes, um membro proprietário no espaço compartilhado e nenhum convite pendente. Os dois bancos novos têm 68 tabelas, um usuário local cada, zero artigos, pautas e conexões sociais no instante da coleta.

Novas APIs, autenticadas:

| Método | Endpoint | Uso |
|---|---|---|
| GET | `/api/workspaces` | Ambientes autorizados e convites recebidos |
| POST | `/api/workspaces/switch` | Alternar ambiente e renovar sessão |
| GET | `/api/workspaces/members` | Integrantes do ambiente ativo |
| GET / POST | `/api/workspaces/invitations` | Consultar/enviar convites do espaço compartilhado |
| POST | `/api/workspaces/invitations/{id}/accept` | Aceite pela identidade destinatária |
| POST | `/api/workspaces/invitations/{id}/revoke` | Revogar convite pendente |
| POST | `/api/workspaces/members/{id}/role` | Alterar perfil, exceto proprietário |
| POST | `/api/workspaces/members/{id}/revoke` | Revogar associação e sessões desse espaço |
| GET | `/api/workspaces/events` | Eventos autorizados do ambiente |

Login/logout/troca de senha, listagem de usuários, health checks e despacho das APIs existentes foram adaptados. O antigo POST global de usuários fica bloqueado no modo de isolamento: criar uma identidade privada requer provisionamento operacional; convidar alguém não cria um novo usuário.

## Testes e evidências

| Verificação | Resultado |
|---|---|
| Suite completa backend | **428 aprovados, 2 skips**, 79,37 s; JUnit incluído |
| Suite final de isolamento | **7 aprovados**, 3,82 s; inclui dois testes adicionados depois da suite completa |
| Playwright completo | **11 aprovados**, 50,2 s |
| Repetição dos dois fluxos afetados pelo menu móvel | **2 aprovados**, 20,2 s |
| TypeScript + Vite | Build aprovado, 1,02 s no passo Vite |
| PostgreSQL/Redis/arquivos em homologação real EC2 | **35 verificações aprovadas** |
| API pública com a conta solicitada | **12 verificações aprovadas** |
| Navegador real em produção | Login, somente ambiente privado, equipe privada, desktop, celular e logout aprovados |
| Filas reais dos dois ambientes | Duas tarefas inofensivas `slax.health` concluídas nos brokers próprios |
| Workers novos | Seis em execução, sem reinícios; heartbeat dos schedulers e caminhos de armazenamento conferidos |
| Integridade do backend | **137 arquivos Python iguais** ao workspace |
| Integridade do frontend ativo | **4 arquivos iguais**, obtidos por HTTPS e comparados por SHA-256 |
| Backup/restauração e rollback | Restauração isolada aprovada; rollback da API/web exercitado e nova ativação concluída |

As contagens das suites direcionadas incluem testes já presentes na suite completa; não devem ser somadas como testes distintos. Os dois skips são fixtures que exigem FFmpeg indisponível no PATH local. Não houve alegação de nova homologação audiovisual nesta entrega. Existe aviso de depreciação do Starlette/httpx sem falha nos testes.

A suite de isolamento cobre banco por pessoa, tentativa de alteração por ID de outra conta, listagem de usuários, troca de contexto forjada, CSRF, aceite pelo destinatário correto, expiração, revogação, perfis, sessão antiga, cofre por ambiente e **três pessoas consultando a mesma conexão sintética em um espaço compartilhado**, sem visibilidade dela nos ambientes privados.

Evidências em `docs/accounts18/`: `INFRA_BEFORE.json`, `INFRA_AFTER.json`, `INTEGRITY.json`, `SOURCE_MANIFEST.json`, `DEPLOYMENT_EVIDENCE.json`, `ISOLATED_VALIDATION.json`, `PRODUCTION_API.json`, `PRODUCTION_BROWSER.json`, `WEB_INTEGRITY.json`, `FINAL_BACKUP_RESTORE.json`, JUnit e resumos dos testes.

Capturas:

- [Compartilhamento desktop](docs/accounts18/shared-desktop.png) e [celular](docs/accounts18/shared-mobile.png): contratos de UI simulados.
- [Raphael em produção desktop](docs/accounts18/production-raphael-desktop.png) e [celular](docs/accounts18/production-raphael-mobile.png): sessão real, sem senha exibida.

## Recursos e custos

Amostras da EC2: antes 21:29:27 UTC, depois 22:12:14 UTC de 18/11/2026.

| Medição | Antes | Depois |
|---|---|---|
| Memória disponível | 25,071 GiB | 24,168 GiB |
| Memória total | 30,813 GiB | 30,813 GiB |
| Swap livre | 13,631 GiB | 13,676 GiB |
| Disco livre | 120,243 GiB | 120,087 GiB |
| Load 1 / 5 / 15 min | 0,146 / 0,284 / 0,274 aproximadamente | 0,706 / 0,672 / 0,481 |

Snapshot Docker dos nove serviços novos: aproximadamente **841 MiB de memória em conjunto**, CPU instantânea individual entre 0,00% e 0,43%. API: 93,62 MiB/512 MiB, 5,22% CPU; web: 7,58 MiB/96 MiB, 0,00%. São amostras instantâneas, não medições de pico. A variação global de memória/disco inclui atividades da máquina inteira e não representa consumo exclusivo desta mudança.

**Zero chamadas pagas de IA, zero publicações e zero inferências Qwen.** Não foram adquiridos créditos, novos serviços pagos ou outra EC2. O custo-base AWS da instância existente não foi recalculado.

## Backup, rollback e correções

Backups na EC2: `/opt/slax-social/private/accounts18-20261118/backup/`, protegidos por diretório privado. Incluem banco original antes da ativação, configurações, segredos necessários à recuperação e arquivos de mídia. Os segredos permanecem fora do código e deste relatório.

- Dump original: 459.732 bytes, restaurado em PostgreSQL descartável e migrado até 018.
- Dump imediatamente anterior à ativação: 459.732 bytes, catálogo validado.
- Arquivos de mídia: 21.532.597 bytes, preservados em tar.gz.
- Backups iniciais dos dois bancos definitivos foram gerados após a criação. Ao finalizar, novos dumps do controle (474.463 bytes), Raphael (186.211 bytes) e compartilhado (185.795 bytes) foram restaurados com sucesso em três bancos isolados adicionais, conferindo 68 tabelas e os registros esperados. As chaves novas também foram incluídas no backup privado. Nenhuma restauração foi feita sobre bancos ativos. Hashes e contagens estão em `FINAL_BACKUP_RESTORE.json`; os bancos de restauração têm conexão pública revogada.

Intercorrências corrigidas:

1. Redis de homologação não conseguia ler seu arquivo protegido após mudança para o usuário do processo. Ajustado para o UID correto; Redis definitivo criado com esse proprietário desde o início.
2. Paths absolutos de mídia diferiam entre API e workers novos. Corrigidos antes de receberem tarefas; configurações preliminares preservadas sem execução.
3. A proteção da primeira ativação considerou o início dos seis workers planejados uma alteração indevida. O rollback ocorreu com sucesso, preservou os outros projetos e permitiu reativação após corrigir a lista de mudanças esperadas.
4. Logout limpava o contexto antes de enviar o cabeçalho necessário. Corrigida a ordem e acrescentado teste.
5. Diretório `assets` da imagem web ficou sem permissão de travessia para o usuário Nginx. A imagem final normaliza leitura/travessia dos arquivos estáticos. JS/CSS passaram a HTTP 200 com MIME correto; navegador real passou. Nginx compartilhado permaneceu intacto.
6. Tentativa de copiar script de validação para a API encontrou o filesystem somente leitura. Mantida a proteção e feita a execução do teste em memória via stdin.
7. Corrigidos seletores de testes ambíguos e contratos de resposta usados pelas novas asserções. Um teste legado de render simulado passou a forçar explicitamente essa modalidade, sem alterar o renderizador produtivo.

Rollback operacional: preservar primeiro qualquer dado novo; copiar `backup/compose-before-activation.yaml` para `/opt/slax-social/compose.yaml` e, a partir desse diretório, recriar **somente api e web** com `docker compose up -d --no-deps api web`. Esse caminho foi exercitado. A migration 018 é aditiva e permanece: não há downgrade nem restauração destrutiva automática. Dados/volumes dos novos ambientes devem ser preservados. Na versão antiga Raphael não autentica, porque não existe no cadastro global legado; o proprietário pode precisar entrar novamente. Uma restauração produtiva de dados exige avaliação própria para preservar alterações posteriores.

## Arquivos e sincronização

Novos: pacote `backend/app/accounts18/`, migration 018, `backend/tests/test_accounts18.py`, `frontend/src/Workspaces.tsx`, teste Playwright de ambientes, `scripts/provision-accounts18.py` e documentação/evidências desta entrega.

Modificados: `backend/app/{config,db,security,main,worker}.py`, `backend/migrations/env.py`, teste legado `backend/tests/test_reshare48.py`, `frontend/src/api.ts`, `frontend/src/{main,PlatformHub,ResharePanel}.tsx`, `frontend/src/styles.css`, versões dos manifests npm e seletor do teste YouTube. README, ARCHITECTURE, DEPLOYMENT e ROADMAP atualizados. O inventário com hashes contém os nomes exatos.

As imagens foram derivadas das imagens produtivas existentes, reutilizando dependências instaladas. Somente API e web receberam atualização de runtime; o serviço de migration teve a imagem configurada para a nova versão para operações futuras. O Compose produtivo foi preservado em backup e atualizado mantendo definições dos serviços originais. O `compose.yaml` local continua sendo um template histórico: **não o aplicar sobre a EC2**; a configuração operacional resolvida está na EC2. Os workers novos foram provisionados como containers dedicados, com parâmetros privados preservados no diretório de preparação. A verificação de sincronização cobre o código ativo das imagens e os quatro arquivos web referenciados; não equivale a sobrescrever todo o checkout histórico hospedado na EC2. O candidato do backend está em `private/accounts18-20261118/candidate` na EC2 e o contexto web final em `private/accounts18-20261118/web-final`.

## Pendências e limites

- Conexão/OAuth/publicação real em redes sociais continua pendente de credenciais e homologação anterior; esta entrega não declara Instagram real conectado.
- Convites são internos, sem disparo de e-mail, e exigem conta individual previamente provisionada. Não há tela de autoatendimento para criar bancos privados de novos usuários.
- Nenhuma conexão privada existente foi transferida para o espaço compartilhado. A escolha de qual rede compartilhar permanece com o proprietário.
- Incluir os bancos e volumes novos na rotina periódica de backup/restore; nesta execução há backups iniciais e restauração ensaiada.
- Avaliar em janela própria o Qwen com health check indisponível, já observado antes desta mudança.
- Limite de upload de 128 KiB observado nos Nginx existentes é preexistente e não foi alterado; uploads grandes exigem revisão específica antes de prometer funcionamento.
- Colaboração com três pessoas foi comprovada com registro sintético, sem chamadas reais às plataformas. A aprovação editorial e os bloqueios de publicação permanecem.
- Múltiplos ambientes compartilham a EC2 e a API; ampliar provisionamento deve considerar capacidade, backups e concorrência agregada.

## Como validar e compartilhar

1. Acessar https://social.slax.com.br, atualizar a página e entrar como `raphasou@gmail.com` com a senha informada. Conferir **Raphael Vieira · Privado** e apenas o próprio integrante.
2. Com a conta proprietária original, selecionar **Redes compartilhadas** no menu lateral.
3. Abrir **Equipe e acessos**, informar o e-mail do Raphael e o perfil desejado; criar o convite.
4. Raphael entra com seu próprio login, abre os convites e aceita. Depois seleciona **Redes compartilhadas**.
5. Dentro desse espaço os integrantes veem os mesmos conteúdos e conexões; em seus ambientes privados os dados continuam separados. Conceder acesso a esse espaço abrange seus conteúdos, arquivos e redes.
6. O proprietário pode alterar o perfil ou revogar o acesso. A conta e o ambiente privado do colaborador são preservados.

Parecer: **conta privada e mecanismo de compartilhamento entregues e validados**. A integração real com plataformas permanece na situação anterior, sem ativação automática nesta entrega.
