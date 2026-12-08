# Seleção de links e republicação autorizada — estado em 01/12/2026

Pedido: agentes selecionam links de vídeos com métricas disponíveis; o usuário obtém permissão e arquivo por meios autorizados; faz upload; o sistema aplica somente a marca Social SLAX e exige revisão antes de exportar/publicar.

## Base existente

- Assuntos e YouTube Intelligence: pesquisa oficial por tema, ordenação por visualizações e filtro de data, tarefas, limites de consultas e registros de origem. Leitura depende de autorização e credencial próprias. Não baixa vídeos.
- Radar viral: candidatos, observações e direitos. Dados mock/manuais precisam continuar identificados; não equivalem a descoberta ao vivo.
- Upload MP4/MOV, registro de titularidade/autorização, FFmpeg, prévia, aprovação humana e exportação com bloqueios de direitos.
- A seleção deve dizer “candidatos encontrados nesta pesquisa”, nunca alegar ranking global ou inventar métricas indisponíveis. Não calcular pontuações derivadas proibidas pelas políticas da plataforma.

## Alteração local implementada

Modo `watermark_only` em `backend/app/reshare48/service.py`, selecionável em `frontend/src/ResharePanel.tsx`:

- Texto fixo Social SLAX, posição/tamanho/opacidade configuráveis.
- Sem corte, zoom, reenquadramento vertical, título, rodapé ou novas legendas sobre o vídeo nesse modo.
- Mantém sequência completa e conteúdo de áudio; exportação reencoda H.264/AAC. Pode acrescentar uma borda de um pixel para compatibilidade de dimensões pares do codec.
- Prévia completa nesse modo; não promete ser uma cópia binária do original.
- Não remove créditos ou marcas originais. Revisão humana deve conferir se a nova marca está sobrepondo algum crédito e escolher outra posição quando necessário.
- Sem FFmpeg, esse modo falha de forma explícita; não entrega arquivo sem marca como se tivesse sido processado.
- Direitos e aprovação continuam obrigatórios para exportação. Marca não transforma a autoria original nem garante monetização.

## Validação e pendências

As regressões anteriores de recompartilhamento passaram. O novo teste de arquivo real é pulado porque FFmpeg/ffprobe não estão instalados/disponíveis neste Mac. A alteração não está homologada em vídeo real e não foi implantada nesta etapa.

Pendente: testar o arquivo sintético em ambiente isolado com FFmpeg; build/testes finais de frontend; homologação real da busca oficial com credencial autorizada; consolidar descoberta → permissões → upload e posição da marca; validar produção e atualizar relatório de implantação.

O candidato anterior de vídeo por conversa permanece separado da produção até sua implantação ser confirmada. Não declarar que geração audiovisual completa, busca ao vivo ou publicação real foram concluídas.

Nenhuma chamada paga, download de vídeo de terceiros ou publicação foi realizada neste ajuste. A ligação OpenAI/OpenCode ainda exige identificar a forma de autenticação e configurar uma integração suportada; não copiar tokens de outra aplicação.
