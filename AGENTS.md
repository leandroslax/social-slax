# Social SLAX — ambiente principal e cópia de recuperação

Preferência explícita do usuário, 07/12/2026:

- A EC2 Ohio é o ambiente principal de execução, desenvolvimento isolado e configuração. O Mac mantém uma cópia de segurança para reconstruir o projeto em outra EC2.
- Antes de mudar código, conferir a fonte e os hashes na EC2; preservar alterações mais recentes. Não tratar a cópia Mac como autoridade sobre o servidor.
- Executar validações novas em ambiente isolado na EC2, com limites de recursos e sem banco/filas produtivos. Atualizar a cópia de recuperação e a documentação após alterações verificadas.
- Configurar novos segredos diretamente na EC2, por entrada oculta. Não solicitar chaves no chat nem criar dependência de processos/servidores no Mac.
- Produção: /opt/slax-social; Compose: /opt/slax-social/compose.ohio.json; projeto Docker: slax-social-ohio. Desenvolvimento de voz: /opt/slax-social/development/natural-voice-20261207.
- Preservar os demais projetos da EC2. Seguir as autorizações existentes; não habilitar APIs de voz/imagem/vídeo pagas nem publicação sem a autorização específica e os limites exigidos.
