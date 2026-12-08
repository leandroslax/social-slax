# Plano futuro de implantação e rollback

Data: 18/11/2026. **Planejado, não autorizado nem executado.** Candidato local 0.5.0-dev/019; produção observada 0.4.4-rc1/018. O laboratório não é uma imagem release homologada.

## Pré-condições

1. Obter autorização específica para implantação e migrations. Manter publicação, chamadas pagas e inferência real bloqueadas. O módulo exige ambiente test/development; preparar e revisar um gate produtivo próprio, sem mudar ENVIRONMENT para contornar a proteção.
2. Repetir inventário somente de leitura e comparar imagens, containers, hashes, versões, saúde e recursos. Registrar todos os ambientes privados e compartilhados e seus bancos, brokers, workers, arquivos e cofres, sem registrar segredos.
3. Fazer backup recente de configurações, banco central, todos os bancos editoriais, mídias e chaves. Guardar chaves separadamente com acesso restrito. Restaurar cada conjunto em isolamento e verificar identidade, vínculos, permissões e arquivos. O restore sintético desta entrega não substitui esse teste de backup produtivo.
4. Resolver mediante autorização o volume somente leitura da API original e o limite de upload de 128 KiB do proxy. Não alterar Nginx ou mounts de outros projetos. Inventariar arquivos legados e conferir hashes antes de qualquer movimentação.
5. Construir imagens imutáveis finais, registrar digest e dependências, testar o mesmo artefato em canário isolado. Medir picos por job e concorrência agregada entre motores/ambientes; o lock atual limita apenas o novo módulo por ambiente.

## Sequência proposta

- Congelar mudanças editoriais somente na janela autorizada e tirar backup consistente. Preservar imagens/configuração anteriores.
- Aplicar 019 aditiva separadamente a cada banco editorial autorizado, com migrator correto; não presumir que o banco de identidades recebe tabelas editoriais. Conferir 68→78 apenas onde a baseline é 018 e confirmar dados preexistentes.
- Atualizar somente componentes necessários da aplicação: API, frontend e workers/schedulers próprios de cada ambiente afetado. Não aplicar o Compose histórico. PostgreSQL, Redis, Qwen, OpenJarvis e aplicações alheias ficam preservados.
- Começar com gates desabilitados. Validar sessões, CSRF, trocas de ambiente, IDs cruzados, armazenamento e direitos. Liberar gradualmente apenas capacidades homologadas e autorizadas; não habilitar YouTube/ASR por herança de segredo de outra conta.
- Conferir saúde, filas, leases, repetição idempotente, cancelamento, consumo e erros. Exportação exige revisão; nenhuma publicação externa faz parte deste plano.

## Interrupção

Interromper diante de vazamento entre contas, acesso indevido, falha de restore, perda de dados, migração incompatível, publicação/chamada externa inesperada, indisponibilidade, mudança em serviço alheio ou pressão de recursos que comprometa a baseline. Definir limiares de CPU/RAM/disco na homologação de pico antes da janela; os snapshots atuais não bastam para dimensioná-los.

## Rollback

Pausar produtores/políticas e impedir novas tarefas. Drenar/cancelar jobs novos com worker compatível, preservando estado e evidências; não deixar tarefas desconhecidas para workers antigos. Reverter somente imagens/configuração afetadas, sem reiniciar dependências compartilhadas. Manter tabelas 019 e dados aditivos: downgrade destrutivo é bloqueado. Testar previamente compatibilidade de 018 com banco contendo 019, sem acionar migrações antigas automaticamente. Uma restauração de banco sobre dados mais recentes exige decisão específica e reconciliação; não restaurar cegamente.

## Aceite pós-implantação

Exigir domínio/API saudáveis, login privado e colaboração corretos, isolamento comprovado, ausência de novos erros, mídia autenticada, filas estáveis e baseline dos demais serviços inalterada. Registrar versão, digests, migrations por banco, métricas, hashes e decisão humana. Até cumprir essas condições, este candidato permanece sem autorização de produção.
