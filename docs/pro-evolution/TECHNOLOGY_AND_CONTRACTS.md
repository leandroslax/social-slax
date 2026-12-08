# Tecnologia, contratos oficiais e bloqueios

Conferência em 18/11/2026. Não foram instalados pacotes de modelos, baixados pesos ou contratados serviços. As referências fundamentam a preparação; não certificam integração upstream real.

## Escolha de ferramentas

| Tecnologia | Benefício esperado | Recursos e manutenção | Decisão nesta entrega |
|---|---|---|---|
| FFmpeg/FFprobe existentes | Inspeção, áudio, sinais de silêncio/cena, cortes, ASS/SRT e codificação | CPU limitada; dados reais de laboratório abaixo; decoder requer isolamento e atualização planejada | Reutilizados em execução real, sem rede |
| eSpeak NG existente | Fala sintética local PT-BR, sem API | Voz de teste; não substitui aceite de naturalidade profissional | Gerou a frase conhecida das amostras |
| faster-whisper | ASR com timestamps; opção CPU/int8 | Requer biblioteca, pesos locais, corpus de validação e limite de hardware | Adaptador offline preparado com `local_files_only`; não instalado nem executado |
| WhisperX | Alinhamento e diarização adicionais | Mais dependências/modelos; verificar consentimentos/licenças e capacidade | Avaliado, não instalado, não homologado |
| PySceneDetect | Mudanças visuais e segmentação de cenas | Dependência adicional de visão; não compreende contexto semântico | Avaliado; a etapa atual utiliza sinais FFmpeg de baixo custo |
| Qwen existente | Roteiros e análise semântica futura | Configuração informa modelo 30B, contexto 8192, quatro threads e paralelo 1; endpoint indisponível | Somente diagnóstico; zero inferências |
| APIs multimodais/TTS comerciais | Integração opcional futura | Credencial, orçamento, direitos, latência e aceite próprios | Nenhuma ativação ou chamada paga |

Não foram produzidos benchmarks comparativos de ASR ou garantia de qualidade em português/gameplay. Latência, memória e taxa de erro de modelos dependem de hardware, idioma e corpus; números de terceiros não foram tratados como resultado da EC2.

Fontes primárias: [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [WhisperX](https://github.com/m-bain/whisperX), [PySceneDetect](https://www.scenedetect.com/docs/latest/).

## YouTube: metadados e quota

O novo leitor aceita apenas `search.list`, `videos.list` e `playlistItems.list` na origem fixa oficial, com timeouts, corpo limitado, redirecionamentos desativados e chave em cabeçalho. A chave deve estar em arquivo privado `youtube_data_api_key` do ambiente, sem permissão para grupo/outros; não existe cadastro de segredo no frontend.

A documentação consultada registra bucket próprio de Search Queries: uma unidade por busca e indicação de 100 chamadas/dia. O leitor aplica limite local conservador padrão de dez buscas e 200 unidades de leitura/dia por ambiente, com reserva antes da chamada e sem reembolso de falhas. A quota real do projeto Google deve ser conferida na homologação; várias chaves/ambientes de um mesmo projeto não são coordenados por esse contador local.

Cada pesquisa lê uma página de até 20 itens, usando o primeiro idioma/região configurados. Canal, playlist, duração, ordenação, publicação e tipos de live têm contratos preparados. Não há varredura extensiva nem acesso a playlists privadas com API key pública. URLs watch/live/shorts/embed e youtu.be são normalizadas para IDs; a URL enviada nunca é utilizada como destino HTTP arbitrário.

[search.list](https://developers.google.com/youtube/v3/docs/search/list), [videos.list](https://developers.google.com/youtube/v3/docs/videos/list), [playlistItems.list](https://developers.google.com/youtube/v3/docs/playlistItems/list), [API keys](https://docs.cloud.google.com/docs/authentication/api-keys-use).

## Direitos e dados de API

Metadados e licença reportada não concedem download/edição/republicação. O código não baixa conteúdo audiovisual do YouTube e solicita mídia própria/autorizada por upload. Estatísticas ausentes permanecem nulas. A pontuação derivada de YouTube fica bloqueada até validação das permissões e políticas aplicáveis; as regras atuais contemplam condições adicionais para desenvolvedores auditados. Não há inferência de crescimento/engajamento a partir de números inventados.

Caches de metadados/snapshots novos expiram em 29 dias; o scheduler isolado remove somente esses registros de API e a listagem oculta expirados. Exclusão explícita está preparada para administrador, sem afetar o conteúdo upstream. Integração real depende também de revisão de termos, privacidade, consentimento, atualização e exclusão de dados.

[Políticas oficiais](https://developers.google.com/youtube/terms/developer-policies).

## Perfis de duração

Shorts: a documentação oficial aceita até três minutos para o formato elegível; o seletor automático local continua limitado a 60 segundos e a frases completas, sem prometer retenção. O perfil foi datado e exige reconferência após 16/02/2027.

[YouTube Shorts](https://support.google.com/youtube/answer/15424877).

Duração automática de TikTok/Instagram/Facebook permanece bloqueada até homologação dos limites efetivamente aplicáveis à conta/API. Arquivos locais de 15/30/60 s não constituem autorização de publicação. O TikTok demanda consulta às capacidades do criador no fluxo real; Meta também exige configuração e permissões próprias.

[Diretório TikTok](https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post), [Publicação Instagram](https://developers.facebook.com/documentation/instagram-platform/content-publishing).

## Preparação para homologação real

1. Definir projeto Google/credencial restrita, propriedade e política de quota por ambiente.
2. Concluir avisos de termos/privacidade, exclusão, retenção e revisão da utilização dos dados; obter permissões específicas quando aplicáveis.
3. Autorizar teste pequeno de leitura, validar request/response reais, erros, quota e redigir evidência sem segredos.
4. Manter mídia separada da descoberta: só processar upload legitimamente obtido, com identidade e evidência do autorizante.
5. Escolher ASR local/modelo ou API autorizada; homologar precisão, timestamps, custo e consumo com corpus permitido.
6. Validar perfis, marca, revisão humana e recibos antes de considerar qualquer escrita social.

Nada nessa lista constitui autorização para executar chamadas pagas, carregar modelos ou publicar.
