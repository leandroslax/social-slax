# Operação e limites — candidato 0.3.3-dev

Este documento não autoriza chamadas, habilitação de provedores ou implantação.

## Credenciais

Os clientes reais leem exclusivamente arquivos `openai_api_key`, `elevenlabs_api_key` e `runway_api_key` sob `PRO_SECRET_DIR` (padrão `/run/secrets`). Arquivos regulares, sem symlink, modo 0600/0400 e legíveis apenas pelo usuário do container. Não usar variáveis contendo o valor da chave, argumentos de linha de comando, frontend ou chat para transportar segredos. Não há credenciais reais neste repositório.

A voz deve ser configurada em `PRO_ELEVENLABS_VOICE_ID`. Configurar voz não habilita geração. Antes de qualquer cobrança, o administrador precisa registrar comprovante privado de licença comercial e validade em `POST /api/professional/licenses`. O registro documenta uma conferência humana; não comprova automaticamente o teor jurídico do documento nem saldo da conta.

## Ativação futura, após autorização específica

1. Conferir preços, licença, créditos e disponibilidade na conta de cada provedor. Nenhuma compra/assinatura automática.
2. Revalidar a notícia e registrar a revisão das fontes no fluxo existente. O piloto atual tem um só grupo institucional; não marcar confirmação independente inexistente.
3. Registrar proposta financeira vinculada ao plano imutável (`POST /professional/grants`), teto, provedores e número máximo de chamadas. Isso cria estado `pending`, sem poder de gasto.
4. Somente depois de autorização expressa do proprietário para aquele lote, um operador poderá configurar `PRO_PAID_ENABLED=true` **no ambiente isolado**. Isso exige alteração futura de configuração, não executada nesta fase. Não alterar produção.
5. Administrador registra limites globais em `/professional/account/limits` e autoriza o grant específico em `/professional/grants/{id}/authorize`, com a referência da aprovação. Ambos continuam bloqueados quando o flag do servidor é falso. Expiração de grant: 24 horas a partir da proposta.
6. Gerar apenas operações do plano autorizado. Narração/revisão editorial exigem texto exato do roteiro; imagens/vídeos exigem um visual_brief do plano. Não reaproveitar uma chave para outro payload. Se houver erro de rede depois do POST, não criar outra chave para repetir a cobrança: consultar operação remota e reconciliar primeiro.
7. Consultar tarefas Runway pelo ID registrado; no máximo 30 rodadas de consulta, até três tentativas GET por rodada (90 tentativas no teto), e janela de dez minutos. URLs de resultado só são baixadas com DNS público fixado, TLS e host explicitamente permitido em `PRO_DOWNLOAD_HOSTS`. Não liberar host privado ou aceitar URL arbitrária por formulário. A lista padrão poderá precisar de confirmação junto à resposta real do provedor.
8. Revisar direitos/pertinência dos recursos por cena. Cenas geradas são ilustrações; não registros reais. Sem pessoas ou eventos simulados apresentados como filmagem jornalística.
9. Solicitar composição pela API/painel. Worker Celery existente, concorrência 1; compositor até seis cenas, 60 s por mídia, exportação 1080×1920/H.264/AAC/24 fps. Não existe fallback automático para voz eSpeak no fluxo profissional.
10. Revisar áudio, legendas e visual do MP4. Aprovar/rejeitar/solicitar correção da **versão e hash**. A correção gera novo plano/execução/versão; a aprovação anterior não migra.
11. Reconciliar o custo efetivo com comprovante de faturamento. Estimativa fica separada de `actual=null`; não exibir zero como cobrança desconhecida. Reservas permanecem retidas em falha/cancelamento até reconciliação. Sobrecusto desliga novas admissões. Orçamentos são limites de admissão com preços estimados; não são garantia de teto do faturamento upstream.

Cancelar uma tarefa remota não garante estorno. GET/DELETE de tarefas já registradas podem ser usados para acompanhamento/cancelamento sem admitir novas gerações. O interruptor de gastos bloqueia POST gerador. Operação `submitting` perdida após crash não é reenviada automaticamente; cancelamento/revisão e reconciliação humana são necessários. Uma submissão ainda em andamento não pode ser reconciliada prematuramente.

## Recursos e arquivos

- `PRO_MEDIA_ROOT` privado; no desenvolvimento `/workspace/private/professional33`.
- Upload padrão até 64 MiB, comprovantes até 8 MiB, quota total 512 MiB e até 2.000 arquivos. MP4/MOV precisam passar por inspeção FFprobe (até 60 s, dimensão até 4096, codecs admitidos). MOV/HEVC depende do suporte do navegador; MP4/H.264 é o caminho preferido.
- PNG/JPEG/PDF de comprovantes: tipo por assinatura; download como anexo. Não existe antivírus/CDR; o comprovante continua sujeito a revisão humana.
- Upload não concede direito nem aprova conteúdo. Conteúdo de terceiros mantém origem distinta, URL, autor e situação de direitos.
- FFmpeg usa somente arquivos privados, protocolos `file,pipe`, argumentos sem shell, threads limitadas e timeout. Suspende composição se memória disponível no host ficar abaixo de 5 GiB, swap livre abaixo de 1 GiB quando existente, ou disco abaixo de 2 GiB. A configuração Docker deve manter limites de CPU/RAM antes de qualquer implantação.
- O Nginx produtivo não foi alterado. Seu limite de corpo/timeout precisa ser conferido no plano de implantação para suportar upload; não assumir que já aceita 64 MiB.
- Recuperação de renderização: administrador pode marcar tarefa parada há mais de dez minutos como falha em `/professional/renders/{id}/recover`. Nova tentativa exige chave nova e nova verificação, sem reinício de serviços ou remoção de artefatos.

## Infraestrutura preparada para ativação futura

A rede atual das ferramentas é interna e bloqueia egress. Foi preparado um serviço de desenvolvimento `pilot`, sob profile `paid-pilot-disabled`, com rede de saída e **sem portas publicadas**. Ele não foi iniciado e mantém `PRO_PAID_ENABLED=false`. Se houver autorização posterior de custos, deverá receber exclusivamente os segredos necessários por mount somente leitura, além dos gates financeiros. Não executar `docker compose up` para esse profile sem seguir a autorização do lote.

A composição usa a fila `slax-video`; o worker profissional de desenvolvimento também está em profile desligado (`professional-render-disabled`). Não há novo worker residente. Em produção, o worker existente dessa fila deve receber o código novo somente após autorização de implantação.

A imagem produtiva da API ainda não tem FFprobe e monta a mídia antiga somente para leitura. Portanto **não basta implantar o Python novo**: preparar imagem com FFmpeg/FFprobe/fontes, volume privado profissional separado (sem tornar a mídia antiga gravável), limites de memória/pids e acesso controlado aos provedores. O arquivo `deploy/phase33-production.proposed.yaml` é apenas uma proposta, nunca aplicado. Preserva oito serviços ativos, sem portas novas e flags pagos desligados. Nginx, OAuth e segredos exigem revisão específica de implantação.

O rollback que reutiliza código antigo deve evitar executar o migrador antigo contra schema007 desconhecido. Manter o migrador compatível ou usar `--no-deps` para iniciar apenas imagens já verificadas, conservando o banco aditivo e drenando a fila própria. Esse procedimento ainda não foi ensaiado com os novos volumes em produção.

## Redes sociais

O painel **não realiza OAuth nem armazena tokens sociais** nesta versão. Não há conexões fictícias: os cinco conectores ficam pendentes. É necessário implementar e homologar OAuth, renovação/revogação e armazenamento criptografado antes de habilitar conexões reais. Não solicitar senhas das redes.

Referências oficiais consultadas em 05/11/2026:

- [YouTube: consulta oficial de vídeos e estatísticas](https://developers.google.com/youtube/data/reference/rest/v3/videos/list).
- [TikTok: aplicativo e requisitos de Direct Post](https://developers.tiktok.com/doc/content-posting-api-get-started/).
- [X: acesso e modelo de cobrança](https://docs.x.com/x-api/introduction). Nenhuma consulta autenticada ou paga feita.
- [Meta: Content Publishing](https://developers.facebook.com/docs/instagram-platform/content-publishing/). A consulta retornou HTTP 429; detalhes por tipo de conta/permissão ainda precisam ser revalidados. Não houve tentativa de contornar a restrição.

Cadastro manual de links/perfis e métricas não equivale a coleta automática de vídeos virais. Métricas ausentes ficam nulas; crescimento por hora só aparece com duas observações válidas. Observações manuais são identificadas como tal, sem atestação automática de veracidade ou comparação normalizada entre plataformas.

Publicações/agendamentos são registros editoriais locais. Não existe worker de publicação nem endpoint que possa marcar sucesso externo. Rascunhos por rede possuem versões, aprovação individual e cancelamento; implementação/homologação de conectores, idempotência remota e agendador efetivo permanecem pendentes. Agendamento visível não promete entrega.

## Reversão do desenvolvimento

Backup anterior: `/opt/slax-social/private/development/phase33/pre-change-source.tar.gz` e `development-before007.dump`. Restauração foi ensaiada em outro banco de desenvolvimento. Não sobrescrever banco corrente para testar.

Schema007 é aditivo e não tem downgrade destrutivo. Para reverter código, drenar tarefas próprias e usar a cópia de código 0.3.2-dev, mantendo as tabelas novas preservadas. Não restaurar dump antigo sobre dados atuais. Produção continua 0.3.1/schema005 e não precisa rollback desta fase. O rollback futuro para 0.3.1 literal continua incompatível com contratos novos; consultar o artefato compatível da Fase 3.2.
