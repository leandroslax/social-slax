# Download por link — release 0.5.7, 07/12/2026

Implantado na EC2 Ohio: api e video-worker slax-social-api:0.5.7-download1; web slax-social-web:0.5.7-download1. Novo download-proxy sem portas públicas, volumes ou credenciais. Demais serviços preservados.

## Uso

Em Upload de vídeos, cole um link no formulário Baixar vídeo por link. Na curadoria do Radar de vídeos virais, use Baixar para revisão em um candidato real do YouTube, Instagram ou TikTok. Para resultados da pesquisa oficial, primeiro escolha Adicionar à curadoria. O botão acompanha fila, processamento, conclusão ou erro. Reenviar o mesmo link consulta a tarefa existente e não duplica a importação. Arquivos concluídos aparecem nas fontes de Upload de vídeos.

O serviço aceita MP4 público com áudio e vídeo juntos, até 1080p, três minutos e 200 MB. Prazo de cinco minutos por tentativa. Dez links novos por janela de 24 horas, além do limite existente de tarefas por usuário. Não há coleta contínua nem download automático irrestrito de todos os resultados. A pesquisa do YouTube continua limitada aos assuntos e períodos selecionados; não representa ranking global de viralização.

O download não concede autorização: fontes novas ficam como terceiros sem autorização e direitos pendentes. Não cria render, não aprova nem publica. Marca, créditos e revisão continuam nos fluxos existentes. A autorização do piloto Cloide não é aplicada a outros vídeos.

## Proteções

URLs HTTPS canônicas de vídeos, rejeitando credenciais, portas, playlists e hosts indevidos. Processo yt-dlp 2026.12.06 sem cookies, senhas, cache, código remoto ou runtime JavaScript. Formatos HTTPS diretos; sem uso de manifests remotos pelo FFmpeg. Proxy obrigatório, allowlist de redes/CDNs, porta 443, resolução de todos os endereços com rejeição de IPs não públicos e conexão ao IP já validado. Limites de transferência, conexões e tempo. Tarefas privadas com cancelamento verificado periodicamente, nomes locais fixos, diretórios temporários próprios e limpeza após erro. FFprobe verifica o arquivo antes de importá-lo. Limite de espaço de 5 GiB para o conjunto de mídia existente mais importações.

Não contorna desafios de login, CAPTCHA, DRM ou restrições de acesso. OAuth para publicação não fornece uma API para baixar vídeos de terceiros. Um bloqueio oferece upload manual por meio permitido.

## Validação

119 testes backend aprovados (importação, idempotência, autenticação, direitos, SSRF/DNS privado, limites e regressões de recompartilhamento/editorial). 7 testes Playwright aprovados em desktop e celular, incluindo bloqueio honesto e capas/CSP. Build TypeScript/Vite aprovado. Testes isolados na EC2, sem banco produtivo.

Teste real sem credenciais: o YouTube bloqueou o vídeo oJxZH_jX9ds pedindo login para confirmar que não é robô. O proxy restrito retornou o erro seguro platform_access_restricted.

Piloto real com os três links mais vistos da amostra GTA 6 disponível: tarefas 1ea1b1e4-305d-4025-b83a-98a1e37f3858, 50f4a982-7ae5-4589-ad01-8fe62962b9a9, 63e06ef5-4520-4832-a1fd-81306d448449. Todas encerradas com platform_access_restricted; nenhum arquivo importado e nenhuma publicação. Instagram e TikTok têm tratamento de links e extratores, mas nenhum download real dessas duas redes foi validado nesta sessão. Não declarar sucesso nessas plataformas.

Fábrica de agentes: launcher sem provedores autenticados conforme AGENTS.md; nenhuma revisão por agentes Factory foi simulada. Validação descrita acima executada por testes e inspeção direta.

## Recuperação

Backup anterior protegido na EC2: private/backups/link-download-20261207 (fonte, Compose, manifesto e pg_dump). Rollback dos serviços usando compose.before.json e imagens 0.5.6-mascot1; remover apenas download-proxy se desejado. Não restaurar banco nem apagar volumes para esse rollback. Sem migração de schema.

Cópia Mac contém código, testes, frontend compilado e este relatório, sem segredos, tokens, arquivos de mídia ou banco. Não é backup completo dos dados de produção. Requer restaurar os dados e credenciais protegidos separadamente. Nova dependência fixada em backend/requirements.txt.

## Atualização — piloto Instagram validado em 07/12/2026

Correção 0.5.7-download4 no api e video-worker: Instagram omite duração e dimensões em alguns formatos. A duração ausente pode avançar para download limitado, mas a importação só ocorre após FFprobe confirmar até 180 segundos, lado menor até 1080 e maior até 1920. Mídia privada e restrição etária continuam bloqueadas mesmo sem duração. Formatos MP4 HTTPS completos com dimensões ausentes são aceitos para validação posterior; também há fallback para vídeo e áudio HTTPS separados, unidos localmente com whitelist file,pipe do FFmpeg. Removido max_downloads=1, que fazia o yt-dlp lançar exceção depois do único download concluído; URL canônica, noplaylist, playlist_items=1 e rejeição de resultados playlist/multi_video mantêm a importação de uma mídia por tarefa.

30 testes específicos passaram. Download real sem login de https://www.instagram.com/reel/DgTt8OZgRdf/ concluído: 5.744.050 bytes, 16,724042 segundos, 720x1280, áudio e vídeo. Fonte 98304f65-732d-4a43-a143-a6afe0ec7bb8. Tarefa de download 9726dc1a-e445-4d71-89f2-8c69c66d6d80 concluída na terceira tentativa após correções. Não foi necessário usar cookies, senha ou alterar o proxy.

Render privado a94fa52b-89c4-4fcf-b712-4633a84ad8e7: Shorts, watermark_only, bonequinho R4DAR original branco, tamanho 12%, opacidade 0,18, canto superior direito. Arquivo 9.118.790 bytes, SHA256 ad5d051c5bc1bfdf0922e23ccfc6b56fc113a509e9d5ff6bf1d23761ac54b56e. Decodificação integral aprovada; quadros 3 e 10 segundos revisados; créditos originais preservados. Título e descrição de 541 caracteres com créditos, CTA e hashtags salvos no job. Não afirmar que o clipe é gameplay oficial; origem não verificada.

Estado rendered, direitos pending, nenhuma aprovação/exportação/publicação. Confirmar autorização específica do criador/titular antes de publicar; a autorização anterior de Cloide não é transferida para esse vídeo. Destino pretendido: Amigo dos amigos UCimnPyxiCCxl3i0HTYRtVWw. O uploader controlado anterior mantém o limite do primeiro piloto; eventual extensão deve vincular o novo job autorizado, sem ativar publicação geral no painel.

Rollback da correção: private/backups/instagram-pilot-20261207; imagens anteriores e fonte preservadas. Sem alteração de schema, DNS, Nginx do host ou serviços de outros projetos.

## Publicação concluída em 08/12/2026

Usuário confirmou autorização específica para republicar o Reel DgTt8OZgRdf no canal Amigo dos amigos. Registro de direitos contém a declaração do usuário, sem alegar verificação documental independente. Fonte autorizada/confirmed; versão aprovada e exported. Publicação real executada pela API, a partir da EC2.

Vídeo YouTube x0C9uK2j1wc: https://www.youtube.com/shorts/x0C9uK2j1wc. Canal UCimnPyxiCCxl3i0HTYRtVWw. API confirmou privacy public, upload_status processed, processing_status succeeded e nenhuma rejeição informada. Título: O jacaré não estava para brincadeira 🐊😂 #Shorts. Descrição e tags conferidas com igualdade ao manifesto. Áudio original em inglês; título/descrição em português. O arquivo vertical 720x1280 e 16,724042s atende ao formato Shorts; não foi feita inspeção dessa segunda publicação no Studio.

Comprovante gravado no job a94fa52b-89c4-4fcf-b712-4633a84ad8e7 e na trilha de auditoria. Manifesto expirou antes da primeira transmissão e foi renovado; não houve sessão/upload para o manifesto expirado. Uma inicialização de upload efetiva, com 9.118.790 bytes do hash previamente validado.

Uploader agora aceita exclusivamente os dois jobs/hashes declarados na allowlist: o piloto anterior Cloide e este vídeo Instagram. Limite de dois comprovantes; sem ativar publicação geral ou agendada. Teste sintético sem rede aprovado: retomada da mesma sessão, inicialização única, recibo idempotente, rejeição de job não autorizado, hash e endpoint. Novos scripts prepare-instagram-publication.py, run-youtube-instagram-pilot.py e record-instagram-publication.py.

Credenciais e estado de retomada continuam protegidos na EC2. Cópia Mac contém apenas código e documentação; não inclui credenciais ou banco de produção.
