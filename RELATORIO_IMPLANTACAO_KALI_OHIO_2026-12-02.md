# Implantação Social SLAX — EC2 kali-ohio

Data: 02/12/2026, America/Sao_Paulo.

## Resultado

**Código local 0.5.3 publicado em https://social.slax.com.br, com HTTPS válido.** Instalação nova autorizada após o usuário informar que perdeu acesso à conta antiga. Não houve recuperação de contas, pautas, mídias ou autenticações da EC2 anterior. A aplicação aguarda a criação do administrador pelo primeiro acesso protegido.

O código está implantado; isso não significa que provedores externos e todos os módulos estejam homologados ou ativados. A conexão OpenAI/OpenCode e os ambientes privados/compartilhados anteriores não foram migrados.

## Infraestrutura e serviços

- AWS: perfil `kali-ohio`, região `us-east-2`, instância existente `i-0da0c10d608a75241`, `m6id.4xlarge`.
- IP observado: `18.191.27.52`; nenhum Elastic IP novo foi contratado. Confirmar estabilidade do endereço antes de parar/iniciar a EC2.
- Pasta exclusiva: `/opt/slax-social`; Compose canônico desta instalação: `compose.ohio.json`, projeto `slax-social-ohio`.
- Sete serviços contínuos saudáveis: API, Web, PostgreSQL 17, Redis 7.4, worker, video-worker e scheduler.
- Migrator executado com sucesso, encerrado. Qwen bridge não iniciado, pois não há modelo/serviço Qwen nesta EC2.
- API/Web/Studio: imagens locais `0.5.3`. PostgreSQL e Redis sem portas públicas; Web publicada apenas em `127.0.0.1:18120`, atrás do Nginx.
- Containers sem privilégios adicionais; aplicação executa como usuário sem root, com limites de memória/CPU, filesystem somente leitura e tmpfs conforme Compose.
- Worker de vídeo com concorrência 1. O build foi limitado por memória/CPU e não instalou dependências globais no host.
- Nginx: virtual host exclusivo, certificado de social.slax.com.br, redirecionamento HTTPS e limites de upload específicos; configurações de monitoramento preservadas.

O DNS já apontava para a instância nova; nenhuma alteração DNS foi realizada por esta execução. Os quatro containers existentes de Zabbix/Grafana/PostgreSQL mantiveram ID e início. O domínio monitoramento.slax.com.br permaneceu disponível.

## Dados, acessos e funcionalidades

- Banco novo em `020_editor_conversations`, 80 tabelas; zero usuários e pautas no momento da conferência.
- Primeiro acesso: criar administrador com nome, e-mail, senha nova de pelo menos 12 caracteres e código de uso único. O código foi entregue em arquivo local privado, fora dos relatórios e código-fonte.
- Cadastro inicial exige o código correto, serializa a criação e recusa novos administradores iniciais após o primeiro usuário.
- Novas credenciais internas geradas na própria EC2; não reutilizadas nem copiadas da instalação antiga.
- Radar, pautas, editor conversacional, uploads, direitos, filas e estúdio estão presentes no código. Recursos que exigem direitos, revisão, credenciais ou configuração mantêm os bloqueios existentes.
- Evolução profissional habilitada para a release; leitura oficial YouTube e provedores pagos desativados.
- **IA real desativada:** Qwen e OpenCode não estão disponíveis/configurados nesta EC2. Não houve inferência, instalação de modelo ou cópia de tokens OAuth.
- **Publicação nas redes desativada.** Nenhum conteúdo enviado para redes sociais.
- **Ambientes privados/compartilhados anteriores não recriados:** `ACCOUNTS_ENABLED=false`. O primeiro acesso inicializa uma operação básica. Usuários adicionados em Equipe pertencem à mesma operação; não equivalem a ambientes privados independentes. Provisionamento de contas privadas e espaço compartilhado exige configuração posterior antes de prometer isolamento entre pessoas.

## Verificações executadas nesta implantação

| Verificação | Resultado |
|---|---|
| Código copiado | 281 arquivos conferidos por SHA-256 antes da preparação |
| Imagens API, Studio e Web | Construídas com sucesso na EC2 |
| Migrations isoladas | Upgrade até 020 e `alembic check`, sem drift |
| Banco isolado | 80 tabelas; backup/restauração em outro banco aprovados |
| Banco publicado | Dump restaurado em PostgreSQL descartável; schema, tabelas e contagens iguais |
| Site / live / ready por HTTPS | HTTP 200 nos três |
| APIs sem autenticação | HTTP 401 |
| CSRF | Origem externa bloqueada com HTTP 403 |
| Código inicial inválido | HTTP 403; nenhum administrador de teste criado |
| Playwright desktop | 1440×1000, sem erro JS ou overflow horizontal, imagem e primeiro acesso visíveis |
| Playwright mobile | 390×844, sem erro JS ou overflow horizontal, imagem e primeiro acesso visíveis |
| Nginx | `nginx -t` aprovado e reload gracioso |
| FFmpeg | Disponível e executável na imagem Studio |
| Serviços | Sete healthy, sem reinícios observados |
| Outros projetos | Quatro containers preservados; monitoramento HTTPS disponível |

A primeira execução do navegador falhou por um seletor estrito que incluía o texto auxiliar do label. O seletor foi corrigido e os dois tamanhos passaram; não foi necessário alterar o produto. Houve também uma tentativa de preparação HTTPS cujo processo não iniciou por timeout da revisão automática; a execução posterior foi autorizada e concluída.

A suíte completa backend/Playwright das fases anteriores não foi repetida integralmente nesta implantação. As evidências históricas não substituem estes testes efetivamente realizados. Login autenticado e fluxo editorial do administrador em produção permanecem pendentes da criação da conta pelo usuário. Renderização e inferência reais não foram executadas nesta entrega.

## Recursos e custos

Disponibilidade observada após a implantação: **60274 MiB de RAM** e **471.63 GiB de disco**. Snapshot dos sete containers: CPU entre 0,00% e 2,46% por container; memória individual entre 5,25 MiB e 117,4 MiB. São amostras instantâneas, não picos nem teste de carga. Limites por serviço constam na evidência e no Compose.

Nenhuma API paga ativada, nenhum crédito adquirido, nenhuma chamada de IA ou publicação externa. A instância já existente e seus recursos continuam sujeitos à cobrança normal da AWS; faturamento efetivo não foi consultado. Não foram criadas outras instâncias ou serviços pagos.

## Backup e rollback

Backups privados na EC2: `/opt/slax-social/private/ohio-migration/backup-published/`. Incluem dump do banco novo, configuração canônica e segredos internos protegidos. O dump foi restaurado em `published_ohio_restore`, em PostgreSQL isolado; o container verificador foi parado ao final. O backup comprova restauração da instalação nova, não recuperação dos dados antigos.

Configuração anterior do Nginx e inventário dos quatro containers estão no diretório privado de migração. O vhost de manutenção anterior à liberação foi preservado.

Em falha, restaurar somente `social-maintenance-before-release.conf` para o virtual host Social SLAX, executar `nginx -t` e reload gracioso. Preservar volumes, dump e credenciais. Não usar `docker compose down -v`, não restaurar sobre o banco sem validação nem alterar serviços de monitoramento. Não existe rollback para os dados antigos, indisponíveis sem acesso ou backup daquela instalação. Não aplicar o Compose histórico 0.3.1 sobre este ambiente.

## Pendências e próximos passos

1. Usuário criar administrador e validar login, configurações e fluxo editorial.
2. Reprovisionar ambientes privados e compartilhados antes de adicionar pessoas com expectativa de isolamento.
3. Reconectar OpenAI/OpenCode ou configurar outro provedor autorizado na nova EC2; não copiar autenticações antigas.
4. Configurar conectores oficiais das redes e homologar permissões, direitos e publicação separadamente.
5. Se um backup antigo ficar disponível, avaliar importação em ambiente isolado, sem sobrescrever dados novos.
6. Programar backups recorrentes, testar recuperação e monitorar disco/filas; avaliar IP estável e alertas sem contratar recursos sem autorização.

## Evidências

- [Saúde e recursos](docs/deploy-ohio/PRODUCTION_EVIDENCE.json)
- [Migrations e restauração isolada](docs/deploy-ohio/VALIDATION_RESULT.json)
- [Navegador desktop/mobile](docs/deploy-ohio/BROWSER_VALIDATION.json)
- [Hashes da fonte transferida](docs/deploy-ohio/SOURCE_HASHES.json)
- [Primeiro acesso desktop](docs/deploy-ohio/login-desktop.png)
- [Primeiro acesso mobile](docs/deploy-ohio/login-mobile.png)

**Parecer:** implantação da aplicação concluída; operação editorial condicionada à criação do administrador. Migração de dados antigos, múltiplos ambientes e integrações reais não concluídas. Nenhuma próxima fase iniciada.
