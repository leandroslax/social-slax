# Social SLAX 0.5.6 — YouTube e cards de curadoria

Implantado em 07/12/2026 na EC2 Ohio. API, worker de vídeo e web atualizados; demais serviços preservados.

## Integração YouTube
Credencial corrigida, protegida com modo 0400 e montagem somente leitura em API/worker. Duas consultas públicas de validação retornaram HTTP 200 (host e adaptador isolado). Fluxo completo de pesquisa executou com sucesso: job c4c9fe26-73d5-4e5d-90a8-cdeb0254234a, assunto Curiosidades, 19 resultados e 19 capas oficiais salvas. A pesquisa registrou uma chamada de busca e uma de detalhes. Limites de produção: 10 buscas/dia e 20 leituras/dia; as duas consultas preliminares de validação ocorreram fora desses contadores.

## Uso
No Radar de vídeos virais, selecione Curiosidades e Atualizar links encontrados. Solicitar descoberta oficial enfileira nova consulta. Os cards exibem capa, título, autor, link, data e métricas disponíveis. Adicionar à curadoria importa metadados oficiais sem conceder direitos. Cadastre novos assuntos no próprio painel. Busca por tema/período não representa ranking global, nem certifica Shorts. Coleta periódica YouTube ainda não foi habilitada.

Curadoria manual também passou de tabela para cards selecionáveis. Falhas/ausência de imagem exibem Capa indisponível. Apenas URLs de capas YouTube do vídeo correspondente são aceitas; não há proxy de URLs arbitrárias. Importação idempotente mantém origem, observações e campos ausentes como nulos. Nenhum arquivo de vídeo foi baixado, gerado ou publicado.

## Redes pendentes
TikTok, Instagram e Facebook continuam sem busca automática conectada. Precisam de aplicativos/permissões e conectores compatíveis com o acesso de cada plataforma. Links manuais permanecem disponíveis; sem scraping, métricas inventadas ou promessa de busca global.

## Verificação e recuperação
52 testes backend passaram, TypeScript/Vite compilaram, quatro cenários Playwright passaram em desktop e celular. A interface móvel foi inspecionada visualmente. Sete serviços Social saudáveis após implantação; 11 serviços externos mantiveram IDs e horários de início. Backup anterior de fonte, Compose e banco em private/discovery-release-20261207; imagens anteriores preservadas. Sem migração de banco. Cópia Mac contém fonte/artefatos sem credenciais e sem o dump do banco; arquivos protegidos de operação continuam na EC2.

Publicação e APIs de mídia pagas permanecem desligadas. O selo de homologação geral do módulo profissional continua conservador; esta validação comprova especificamente leitura pública YouTube.

## Correção covers1 — 07/12/2026
A CSP do Nginx bloqueava capas externas, defeito não coberto pelos testes iniciais. Corrigido img-src para permitir exclusivamente https://i.ytimg.com além das origens anteriores. Os resultados salvos agora carregam ao selecionar automaticamente o primeiro assunto habilitado, sem disparar pesquisa paga ou nova coleta. Cinco cenários Playwright passaram, incluindo CSP positiva/negativa e autocarregamento desktop/mobile. Depois de publicar, um sexto teste carregou uma imagem real do YouTube com a CSP efetivamente retornada pelo site. Nginx -t passou e sete serviços Social estão saudáveis. Apenas o serviço web reiniciou; imagem slax-social-web:0.5.6-covers1. Rollback: Compose anterior e snapshot em private/covers-fix-20261207.

Orientação do usuário: usar os agentes de /Users/leandrosantos/Documents/ChatGPT/Slax Software Factory como revisão especializada. AGENTS.md, README e perfis QA/segurança/frontend foram consultados. O launcher oficial providers list retornou 0 credentials no Mac; o launcher /opt/slax-software-factory/factory não está instalado na EC2 Ohio. Nenhuma inferência Factory nem revisão por seus agentes foi executada. Não foi aplicado fallback de modelo/provedor. Pendência: autenticar/provisionar a fábrica na EC2 antes de exigir sua revisão nas próximas entregas; não copiar credenciais do Mac.

## Marca gráfica mascot1 — 07/12/2026
Marca solicitada pelo usuário: bonequinho branco original, sem vermelho, opacidade 0,18, largura de referência 12%, sem texto, no modo watermark_only. A composição usa o PNG original intacto com chromakey de vermelho e conversão do RGB de primeiro plano para branco; os dois resultados de extração generativa não foram usados por não preservarem a qualidade do desenho. Um quadro real foi inspecionado antes do deploy. A marca textual continua disponível para configurações antigas sem style. Novas configurações usam style mascot. A prévia de watermark_only passa a copiar o render integral concluído, eliminando segunda codificação idêntica; originais e versões anteriores preservados.

Testes: 58 regressões reshare passaram; o novo teste de FFmpeg passou após corrigir permissão do PNG para leitura pelo usuário 10001. Cinco testes Playwright passaram após pré-otimização explícita das dependências de desenvolvimento para evitar corrida da fixture. Build TypeScript/Vite passou. API/video-worker/web atualizados para 0.5.6-mascot1 com backup privado de fonte, Compose e banco.

Piloto: source 486a580a-d099-437d-a441-8b3d424ba40d, versão textual ee3aa2dc-5b9f-4d0d-8bb0-9864a9886d2d preservada. Nova versão gráfica 295dcd09-a33a-4f20-9bad-4714d83c58d7, 1080x1920, 62,182993 segundos, estéreo, decodificação completa sem erros e prévia idêntica por SHA256. O usuário declarou autorização de Cloide para editar e republicar no canal Amigo dos amigos UCimnPyxiCCxl3i0HTYRtVWw; evidência registrada como declaração, sem verificação documental. Aprovação e exportação passaram pelas travas normais do serviço. Envio pelo YouTube Studio autenticado é uma ação separada; o módulo de upload automático do Social permanece desativado/mock. Não declarar publicação até confirmação visível no Studio.

Preferência editorial: sempre preparar descrição com gancho fiel ao conteúdo, convite pertinente à participação, créditos do original e hashtags relevantes; não prometer viralização nem inventar fatos.

## Primeiro piloto publicado pela API — 07/12/2026
Canal real confirmado por OAuth: Amigo dos amigos, UCimnPyxiCCxl3i0HTYRtVWw. Após inclusão da conta como testadora, autorização foi salva cifrada na EC2. O callback temporário usa state, PKCE, validação explícita do canal, limite de tempo e token sem logs; foi corrigido timeout de conexão ociosa. Token e segredo não acompanham a cópia Mac.

Piloto com bonequinho branco (18% de opacidade) publicado pela YouTube Data API, diretamente da EC2: https://www.youtube.com/watch?v=4QD3w0kPMiE . Título: Carros blindados no GTA 6? Você usaria? 🚙🛡️ #Shorts . Créditos: Cloide e link do original; hashtags pertinentes no texto. Arquivo SHA256 25775ccc923bf98e2a8cf036e8be0beb2b874009603076f0af636230ec8b14b2. API confirmou channelId esperado, privacyStatus public, uploadStatus processed e processingStatus succeeded. Nenhuma rejeição foi informada nessa consulta; isso não é garantia contra reivindicações futuras.

Envio retomável com URL de sessão cifrada, idempotência por job/hash, lock, limite de um piloto, conferência de vídeos recentes para evitar duplicação, verificação de arquivo/direitos antes da exportação e destino fixado ao canal autorizado. Teste isolado sem rede simulou interrupção de resposta, retomada da mesma sessão, uma única inicialização, recibo idempotente, hash incorreto e endpoints inválidos. O envio real transferiu 77.744.114 bytes e gerou recibo verificado, registrado no editorial do job 295dcd09-a33a-4f20-9bad-4714d83c58d7 e no audit log.

Limite atual: a publicação real deste piloto usa scripts controlados em container privado; o módulo /api/youtube e seu botão de publicação ainda são mock/desativados. Não apresentar esse primeiro envio como automação completa do painel. Próxima implementação: integrar o publicador real à fila/painel com as mesmas travas, atualização/revogação de credenciais, quotas atuais e gestão de idempotência. O autorizador temporário não fica em porta pública; nenhum segredo foi colocado no código ou no backup Mac.
