# Social SLAX — central editorial

Versão em produção: **0.5.10-ai38 (schema 026)**, em https://social.slax.com.br, atualizada em 08/12/2026. A EC2 Ohio é o ambiente principal; este Mac mantém a cópia de recuperação.


## Atualizações de 08/12/2026

- **Seletor de IA na barra superior**: Alibaba Qwen Flash (pago), Qwen local (`qwen2.5:1.5b` em Ollama dedicado) e **Minha API** (OpenAI compatível, chave criptografada em `/run/secrets/ai_vault_key`, nunca devolvida ao navegador).
- **Agentes de IA**: marketing digital, engenharia de software (apenas diagnóstico/plano, sem executar), descrição de vídeos e direitos/compliance. Histórico, motor usado e custo por execução.
- **Revisar descrição** no Chat de publicação: reescreve a partir da versão atual usando o agente de descrição.
- **Radar de virais**: filtros mínimos (10.000 views / 1.000 curtidas), ordenação por views, categorias rápidas (Educação, Tecnologia, Games, Música, Esportes, Notícias, Entretenimento, Finanças, Saúde, Ciência), coleta em lote, filtro por plataforma e cadastro manual de links (Instagram/TikTok/Facebook/YouTube).
- **Cortes de vídeos longos**: upload até 8 GB (2–4 h), 3/4/5/10 cortes de 15–60 s, detecção de cenas, **Whisper local** para cortes por fala e **legendas automáticas queimadas**, prévia e download do corte.
- **Fila de publicação serializada**: um vídeo por vez, com modos **publicar agora**, **preparar prévia**, **baixar arquivo** e **agendar** (data/hora, calendário e cancelamento).
- **Download direto**: `/api/reshare48/jobs/{id}/download` e `/api/longcuts/clips/{id}/download` (sessão autenticada).
- **Conector oficial do Instagram** preparado (Graph API, hashtag search) e **desativado** até existir app Meta aprovado, conta profissional e token na EC2.
- **Serviços novos no Compose**: `ollama` (modelo local) e `pot-provider` (PO token); `yt-dlp` e `Deno` na imagem.

### Limitações conhecidas

- Download por link do YouTube/Instagram continua bloqueado a partir do IP da EC2; use o fluxo assistido (baixar no navegador e anexar no chat).
- Instagram/TikTok/Facebook não têm descoberta automática sem API aprovada; o cadastro é manual.
- Whisper usa o modelo `base` em CPU: preciso para fala limpa, lento em vídeos de várias horas.
- Capa/thumbnail do YouTube e transcrição em tempo real ainda não estão implementados.

## Arquitetura do sistema

A aplicação roda em uma EC2 Linux x86_64 na região Ohio. O desenho abaixo representa a implantação atual de `compose.ohio.json`: nove serviços permanentes, migração executada separadamente e ambientes privados criados sob demanda. O PostgreSQL é um servidor compartilhado com **bancos e usuários SQL separados por perfil**; cada perfil novo recebe seu próprio Redis, worker e diretório de mídia.

```mermaid
flowchart TB
    Usuario["Usuário no navegador"] -->|HTTPS| TLS["Nginx do host<br/>TLS de social.slax.com.br"]
    subgraph EC2["AWS EC2 Ohio — Ubuntu Linux x86_64"]
        TLS -->|"127.0.0.1:18120"| Web["web<br/>Nginx + aplicação React"]
        Web -->|"/api"| API["api<br/>FastAPI + autenticação + permissões"]
        API --> PG["db — PostgreSQL 17<br/>Identidades, sessões, permissões e conteúdo"]
        API --> Redis["redis — Redis 7.4<br/>Fila do perfil original, limites e orçamento"]
        API --> Media["Volumes de mídia<br/>Originais, prévias e resultados"]
        Beat["scheduler<br/>Celery Beat"] --> Redis
        Redis --> Worker["worker<br/>Tarefas editoriais e de operação"]
        Redis --> Video["video-worker<br/>Importação e processamento de vídeo"]
        Worker --> PG
        Video --> PG
        Video --> Media
        Video --> Proxy["download-proxy<br/>CONNECT HTTPS com destinos permitidos"]
        Video --> Publisher["publisher<br/>Gateway interno de publicação"]
        API --> Publisher
        Publisher --> PG
        Publisher -->|"Leitura do resultado"| Media
        Migrate["migrate — execução pontual<br/>Alembic até a revisão 021"] -.-> PG
        Operator["Provisionador systemd no host<br/>Docker fora da API"] -. "Consulta cadastros confirmados por CLI" .-> API
        Operator --> Perfis["Ambientes privados sob demanda<br/>Rede, banco SQL, Redis, worker e arquivos"]
        API --> Perfis
    end
    Video -->|"Somente texto, quando autorizado"| IA["Alibaba Cloud<br/>Qwen Flash"]
    Proxy --> CDN["Vídeos públicos e CDNs permitidos<br/>Instagram, TikTok e YouTube"]
    Publisher -->|"OAuth 2.0 e upload retomável"| YT["YouTube Data API v3"]
    API -->|"Confirmação de cadastro por SMTP TLS"| Mail["Hostinger Email"]
    EC2 -. "Backup protegido e transferência" .-> Mac["Mac de recuperação<br/>Código e pacote completo criptografado"]
```

O serviço `publisher` usa as credenciais do canal original em um contêiner separado. A API e os workers não recebem o socket Docker; somente o provisionador no host cria ambientes. Os ambientes privados não recebem os segredos de IA, SMTP ou OAuth do proprietário original. As conexões externas do diagrama dependem das permissões e configurações descritas neste README.

## Tecnologias utilizadas

```mermaid
flowchart LR
    Produto["Social SLAX"]
    Produto --> Front["Interface web"]
    Front --> React["React 19 + TypeScript 5"]
    Front --> Vite["Vite 6 + Node.js 24 no build"]
    Front --> Visual["CSS + ícones Lucide"]
    Produto --> Back["API e regras de negócio"]
    Back --> Python["Python 3.12 + FastAPI + Uvicorn"]
    Back --> Contratos["Pydantic + SQLAlchemy + Alembic"]
    Back --> Auth["Argon2 + sessões em cookie<br/>OAuth 2.0 + cofres Fernet"]
    Produto --> Dados["Dados e processamento assíncrono"]
    Dados --> Banco["PostgreSQL 17 + psycopg 3"]
    Dados --> Filas["Redis 7.4 + Celery 5 + Celery Beat"]
    Produto --> Video["Mídia e integrações"]
    Video --> Ferramentas["FFmpeg + ffprobe + yt-dlp"]
    Video --> Texto["Qwen Flash — texto editorial"]
    Video --> Plataformas["YouTube Data API v3<br/>SMTP TLS Hostinger"]
    Produto --> Infra["Infraestrutura e qualidade"]
    Infra --> Containers["AWS EC2 + Docker Compose<br/>Nginx + systemd"]
    Infra --> Testes["pytest + fakeredis<br/>Playwright + TypeScript"]
    Infra --> Recuperacao["OpenSSL 3<br/>AES-256-GCM + RSA-4096"]
```

| Camada | Tecnologia / versão declarada | Uso no projeto |
| --- | --- | --- |
| Interface | React 19.1.0, TypeScript 5.8.3 | Painel, chat, cadastro, convites e acompanhamento dos trabalhos |
| Build web | Vite 6.4.5, Node.js 24 | Compilação dos arquivos estáticos; Node não é o servidor da API |
| Apresentação | CSS e Lucide React 0.511.0 | Layout responsivo e ícones |
| API | Python 3.12, FastAPI 0.162.0, Starlette 1.10.0, Uvicorn 0.34.2 | HTTP, uploads, autenticação e regras de acesso |
| Validação | Pydantic 2.14.2 e pydantic-settings 2.9.1 | Contratos de entrada e configuração por ambiente |
| Persistência | PostgreSQL 17, SQLAlchemy 2.0.40, psycopg 3.2.9 | Conteúdo e dados separados por perfil |
| Migrações | Alembic 1.15.2 | Evolução do esquema; revisão atual `021_public_registration` |
| Filas | Redis 7.4, Celery 5.5.2 e Celery Beat | Execução assíncrona, agendamento, limites e controle de orçamento |
| Vídeo | FFmpeg e ffprobe | Validação, enquadramento vertical, marca d'água e renderização |
| Importação | yt-dlp 2026.12.06 | Importação de links públicos compatíveis, sujeita aos bloqueios das plataformas |
| Texto com IA | Alibaba Cloud, modelo `qwen-flash` | Título, descrição e hashtags, dentro do orçamento autorizado |
| Integração de publicação | YouTube Data API v3, OAuth 2.0 | Conexão autorizada do canal, upload retomável e confirmação do resultado |
| Confirmação de cadastro | SMTP SSL/TLS na porta 465, Hostinger Email | Envio da mensagem de verificação do endereço de e-mail |
| Segurança de aplicação | pwdlib 0.2.1 / Argon2, cryptography 46.0.3 / Fernet | Hash de senhas, cofres de credenciais, sessões e proteção das operações |
| Infraestrutura | AWS EC2, Ubuntu Linux x86_64, Docker, Compose, Nginx e systemd | Contêineres, redes internas, HTTPS e provisionamento dos perfis |
| Testes | pytest 9.2.0, fakeredis 2.28.1 e Playwright 1.56.1 | Backend, filas simuladas e interface em desktop/celular |
| Recuperação | OpenSSL 3, CMS AES-256-GCM e RSA-4096 | Backup completo criptografado e verificação de integridade |

As versões de bibliotecas vêm de `backend/requirements.txt`, `backend/requirements.lock`, `backend/requirements-dev.txt` e `frontend/package.json`. Os Dockerfiles registram os ambientes de build. A implantação de produção está em `compose.ohio.json`; `compose.yaml` conserva a base histórica e não representa, sozinho, todos os serviços da versão 0.5.9. Integrações antigas ou experimentais presentes no código não significam que estejam habilitadas em produção.

## Isolamento e compartilhamento entre pessoas

```mermaid
flowchart TB
    PessoaA["Pessoa A — login próprio"] --> PerfilA["Perfil A<br/>Individual por padrão"]
    PessoaB["Pessoa B — login próprio"] --> PerfilB["Perfil B<br/>Individual por padrão"]
    PessoaB -. "Convite aceito e permissão concedida" .-> PerfilA
    PerfilA --> ContextoA["API valida sessão e vínculo com A"]
    PerfilB --> ContextoB["API valida sessão e vínculo com B"]
    subgraph Central["Controle central de identidade e acesso"]
        Identidades["Identidades verificadas, sessões,<br/>convites e permissões de participação"]
    end
    ContextoA --> Identidades
    ContextoB --> Identidades
    subgraph PGServidor["Mesmo servidor PostgreSQL — bancos distintos"]
        DBA["Banco A + usuário SQL A"]
        DBB["Banco B + usuário SQL B"]
    end
    ContextoA --> DBA
    ContextoB --> DBB
    subgraph AmbienteA["Rede privada A"]
        RedisA["Redis A autenticado"] --> WorkerA["Worker A"]
        WorkerA --> ArquivosA["Arquivos e segredos do perfil A"]
    end
    subgraph AmbienteB["Rede privada B"]
        RedisB["Redis B autenticado"] --> WorkerB["Worker B"]
        WorkerB --> ArquivosB["Arquivos e segredos do perfil B"]
    end
    ContextoA --> RedisA
    ContextoB --> RedisB
    WorkerA --> DBA
    WorkerB --> DBB
```

Este desenho mostra os ambientes dos novos cadastros. O perfil original mantém sua implantação existente. Compartilhar dá acesso ao **mesmo perfil e às conexões que ele disponibiliza**, conforme a permissão concedida; não funde os perfis individuais. Revogar a participação encerra o acesso compartilhado e preserva a conta individual da pessoa.

## Fluxo de confirmação de cadastro

```mermaid
sequenceDiagram
    actor Pessoa
    participant Web as Interface
    participant API as API FastAPI
    participant DB as Cadastro central
    participant SMTP as SMTP Hostinger
    participant Host as Provisionador no host
    Pessoa->>Web: Informa nome, e-mail e senha
    Web->>API: POST /api/auth/register
    API->>DB: Salva cadastro pendente e hashes
    API->>SMTP: Envia link de confirmação
    SMTP-->>Pessoa: Mensagem em seu endereço de e-mail
    Note over Pessoa,API: Abrir o link não ativa a conta
    Pessoa->>Web: Clica em Confirmar cadastro
    Web->>API: POST /api/auth/confirm-email
    API->>DB: Verifica token e reserva perfil individual
    Host->>API: Consulta plano confirmado por CLI
    Host->>Host: Cria banco, rede, Redis, worker e arquivos
    Host->>API: Inicializa e ativa o perfil por CLI
    API->>DB: Ativa identidade e participação
    Web->>API: Consulta o estado da confirmação
    API-->>Web: Perfil ativo
    Pessoa->>Web: Entra com seu próprio login
```

O token expira em 24 horas e o banco guarda seu hash. O link usa fragmento de URL para evitar que o token seja enviado como parte do endereço HTTP. O perfil só fica ativo depois da confirmação e do provisionamento concluído.

## Fluxo do chat até o YouTube Shorts

```mermaid
flowchart TD
    Pedido["Mensagem no chat + arquivo ou link"] --> Destino{"Configuração necessária ao pedido disponível?"}
    Destino -->|Não| Configurar["Solicitar configuração ou correção<br/>Sem publicação"]
    Destino -->|Sim| Origem{"Arquivo ou link público?"}
    Origem -->|Arquivo| Upload["Upload e validação de tamanho"]
    Origem -->|Link| Importar["Fila de importação<br/>yt-dlp via proxy permitido"]
    Upload --> Probe["ffprobe valida a mídia"]
    Importar --> Probe
    Probe --> Texto["Qwen Flash gera somente texto<br/>Título, descrição e hashtags"]
    Texto --> Validar["Servidor valida a resposta<br/>e acrescenta os créditos originais"]
    Validar --> Render["FFmpeg prepara vídeo vertical<br/>e aplica a marca configurada"]
    Render --> Rever{"Pedido explícito de publicação<br/>e direitos confirmados?"}
    Rever -->|Não| Previa["Prévia e histórico<br/>Aguardar revisão ou autorização"]
    Rever -->|Sim| Revalidar["Revalidar usuário, direitos,<br/>limites e resultado do vídeo"]
    Revalidar --> Gateway["Gateway interno publisher<br/>Credencial OAuth do destino"]
    Gateway --> UploadYT["Upload retomável na API do YouTube"]
    UploadYT --> Confirmar["Consultar processamento e visibilidade<br/>Registrar recibo e evitar duplicação"]
    Confirmar --> Resultado["Exibir estado e link no chat"]
```

A IA não escolhe credenciais, não concede direitos e não decide publicar por conta própria. O servidor controla essas etapas. Neste lançamento, o gateway está configurado para o canal do perfil original; novos perfis precisam de configuração própria antes de usar publicação e IA. Se um link for bloqueado pela plataforma, o fluxo pede o arquivo e não contorna a proteção.


## Cadastro e perfis

Na tela de entrada, selecione **Criar conta**. Informe nome, e-mail e senha de pelo menos 12 caracteres. O remetente **social@slax.com.br** envia um link válido por 24 horas. Abra-o e clique em **Confirmar cadastro**. Só depois da confirmação e preparação do ambiente o cadastro fica ativo. Abrir o link, sozinho, não ativa a conta. Há opção de reenviar a confirmação; confira também a pasta de spam.

Cada usuário começa com um perfil individual. Banco, fila e arquivos ficam separados. Para publicar em equipe, o proprietário habilita o compartilhamento em **Equipe e compartilhamento**, convida o e-mail de outra pessoa cadastrada e escolhe a permissão. O convidado aceita dentro do sistema e alterna para o perfil compartilhado. Cada pessoa conserva seu próprio login e perfil individual. Apenas o proprietário gerencia os acessos; pode revogar um acesso sem excluir a conta individual do convidado. Convites de equipe aparecem no aplicativo; o envio por e-mail está implementado para a confirmação de cadastro.

Novos perfis não recebem as credenciais de IA nem os canais do proprietário original. A conexão de destinos e o provedor de IA precisam estar disponíveis no perfil para publicar pelo chat. O canal existente **Amigo dos amigos** continua restrito ao perfil original e à equipe que ele autorizar.

O lançamento aceita inicialmente 20 perfis novos, com 2 GB de mídia por perfil, limite de processamento e proteção contra repetição de cadastros. O provisionador de ambientes roda apenas no host EC2; a API não tem acesso ao Docker.

## Vídeos, descoberta e publicação

O **Radar de vídeos virais** tem cartões com miniaturas quando a fonte fornece uma capa. Itens MOCK são demonstrações e podem não ter capa; não representam coleta real. A descoberta oficial do YouTube depende da credencial configurada na EC2. Instagram, Facebook e TikTok não têm pesquisa universal de vídeos virais liberada por esta configuração.

Em **Chat de publicação**, envie arquivo ou link público compatível e explique o pedido. O fluxo pode importar, preparar o vídeo vertical, aplicar a marca R4DAR branca discreta, criar título/descrição e publicar no YouTube quando o destino estiver conectado e a publicação explicitamente solicitada. O histórico exibe o andamento e o link final. A descrição usa gancho fiel ao vídeo, crédito do original, convite à participação e hashtags pertinentes; não há garantia de viralização.

Links públicos de Instagram, YouTube e TikTok dependem da disponibilidade da plataforma. O importador não contorna login, CAPTCHA, DRM ou bloqueio de robôs. O YouTube pode recusar downloads originados da EC2; nesse caso, envie o arquivo obtido por meio permitido. Arquivos têm limite de 200 MB; novos perfis aceitam vídeo de até 180 segundos e resolução até 1080 × 1920, em qualquer orientação. O upload usa disco para arquivos grandes.

A republicação exige autorização dos direitos do vídeo, áudio e imagem. A marca não substitui esses direitos. Uma conversa ou preparação não publica automaticamente: o fluxo exige a intenção de publicar e um destino disponível. O perfil original tem orçamento já autorizado de US$ 0,50 para texto Alibaba, até 20 chamadas diárias e limite interno de uploads por dia desativado (0 = ilimitado); a cota externa do YouTube continua valendo (cerca de 6 uploads/dia). Voz, imagem e vídeo pagos continuam desabilitados.

YouTube Shorts é um vídeo elegível por formato e duração; não existe endpoint separado de upload de Shorts. O YouTube faz a classificação. Instagram, TikTok e Facebook não estão conectados para publicação automática neste fluxo.

## Operação na EC2

- Diretório: `/opt/slax-social`.
- Compose: `/opt/slax-social/compose.ohio.json`; projeto: `slax-social-ohio`.
- Cadastro: `ACCOUNTS_ENABLED=true` e `PUBLIC_SIGNUP_ENABLED=true` na API.
- Provisionador: `sudo systemctl status slax-social-signup.service`.
- Saúde: `/api/health/live`, `/api/health/ready`; disponibilidade do cadastro: `/api/auth/registration`.
- SMTP protegido: `/opt/slax-social/secrets/registration_smtp.json`, somente na EC2. Não imprimir ou colocar em código.
- Perfis: `/opt/slax-social/accounts18`, `/opt/slax-social/workspaces`, `/opt/slax-social/secrets/accounts18`.
- Manifesto: `SOURCE_MANIFEST.json`. Conferir os hashes do servidor antes de editar; o servidor é a fonte principal.

Não use a senha do remetente como senha do administrador. A conta administrativa existente foi preservada. O OAuth do Google ainda pode exigir reconexão enquanto o aplicativo estiver em teste.

## Backup e recuperação no Mac

O pacote completo fica em `private/recovery/social-slax-20261208/`. Consulte `RECUPERACAO_EC2.md` nessa pasta. Inclui código, imagens Docker, banco, mídias, estado OAuth e configurações protegidas, dentro de um arquivo **criptografado com AES-256-GCM**. A chave privada fica separada em `keys/recovery-private.pem`; guarde outra cópia segura dessa chave. Sem ela não é possível recuperar o pacote. Não publique essa pasta nem compartilhe a chave junto com o arquivo criptografado.

O backup é um retrato da data, não uma replicação contínua. Novas publicações e novos usuários posteriores precisam de um novo backup. O guia e o script de restauração destinam-se a uma EC2 nova. Não sobrescrevem silenciosamente uma instalação existente. O HTTPS e o DNS do domínio devem ser configurados no novo servidor; configurações e certificados de outros projetos não entram no pacote.

## Validação desta entrega

46 testes de backend e sete testes de interface em desktop/celular. Migração 021 aplicada, revertida e reaplicada em PostgreSQL isolado. Dois perfis reais temporários tiveram banco, arquivos e credenciais isolados verificados; acesso cruzado foi negado também pela API. Os perfis temporários foram removidos. O acesso do proprietário existente e upload de 45.879.873 bytes foram verificados sem publicar vídeo. Um e-mail técnico ao próprio remetente foi aceito pelo SMTP; isso confirma envio, não leitura na caixa de entrada.

Detalhes anteriores: `RELATORIO_CHAT_PUBLICACAO_0_5_8.md`, `RELATORIO_DOWNLOAD_POR_LINK_0_5_7.md` e `RELATORIO_DESCOBERTA_0_5_6.md`.
