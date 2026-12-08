# Chat de publicação — 08/12/2026

Implementado e implantado no menu Chat de publicação. Recebe vídeo ou link, usa Alibaba/Qwen Flash dentro do orçamento existente para gerar título, descrição e hashtags; preserva créditos; aplica o bonequinho R4DAR branco, tamanho 12%, opacidade 0,18 no canto superior direito. Vídeos horizontais recebem tela vertical sem corte. Destino real disponível: Amigo dos amigos no YouTube Shorts. Instagram, Facebook e TikTok permanecem pendentes de conexão para publicação.

Conversa tem histórico e contexto: pedidos seguintes podem reutilizar o último vídeo e seus direitos já registrados. Nova mídia não herda direitos anteriores. O usuário escolhe preparar prévia ou enviar e publicar; instruções de não publicar prevalecem. Declaração de direitos cobre edição, imagem, áudio e uso comercial no YouTube. Revogação impede envio, inclusive após retomada.

Pipeline em worker dedicado, processo de publicação separado sem porta pública, token interno, conta/canal conferidos, hash do arquivo e direitos revalidados antes do envio. Upload retomável com estado cifrado; arquivo já publicado reutiliza o comprovante sem novo upload, indicando que novo texto não foi aplicado. Confirmação de processamento usa consultas posteriores, sem nova IA/renderização/upload. Limite de três novos envios por janela de 24 horas; IA mantém 20 chamadas diárias e orçamento total estimado de US$0,50 já configurados.

Testes por suíte: 27 de chat na revisão final; 30 de download e 58 de recompartilhamento na rodada inicial; 8 de curadoria e 46 dos editores anteriores. Dez testes de navegador na primeira rodada, incluindo desktop e celular; os três casos de chat foram repetidos após as mudanças de contexto. Builds TypeScript/Vite aprovados. Testes isolados na EC2, sem banco/fila produtivos.

Homologação real: conversa 5e3b043a-52f6-42ad-b8b2-701476016635, tarefa 349be25a-e25c-4e3d-8822-22a89d405a3c, render be35a541-d103-422e-8ba7-d9dabdc9f8b7. Alibaba gerou texto e hashtags; custo estimado reconciliado de 66 micro-US$. FFmpeg concluiu a prévia com hash ad5d051c5bc1bfdf0922e23ccfc6b56fc113a509e9d5ff6bf1d23761ac54b56e. Pedido explicitamente prepare-only respeitado; nenhum novo vídeo público, comprovantes continuam dois. Canal real verificado por leitura autenticada.

API/worker/publicador: slax-social-api:0.5.8-publishchat3; web: slax-social-web:0.5.8-publishchat2. Nove serviços Social saudáveis e 11 contêineres de outros projetos preservados. Publicador usa init e encerramento de dez segundos; atraso de desligamento durante implantação foi corrigido. Sem migração de schema nesta etapa.

Backup anterior protegido na EC2: private/backups/publishing-chat-20261208 (fonte, Compose, manifesto e pg_dump). Não restaurar banco nem apagar volumes para rollback de código. Credenciais ficam na EC2. Fábrica de agentes não executada: sem provedores autenticados, conforme AGENTS.md. Não simular revisão.

Próxima etapa solicitada: cadastro público com confirmação de e-mail e perfis individuais por padrão; compartilhamento opcional do mesmo perfil por convite. Não delegar o canal, chaves ou dados do proprietário a novos perfis.
