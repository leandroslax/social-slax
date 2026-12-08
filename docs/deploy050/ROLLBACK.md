# Rollback operacional da versão 0.5.0

Preparado; não foi necessário executar rollback produtivo nesta entrega. A leitura pela imagem anterior sobre os três bancos com schema019 foi validada em cópias isoladas. Isso não substitui uma homologação completa de todos os fluxos antigos sobre a nova schema.

Backup protegido: `/opt/slax-social/private/deploy050-20261119/backup`. Não publicar essa pasta: contém dumps, configuração e chaves. Imagens anteriores permanecem locais. Seis containers de workers/schedulers antigos dos ambientes adicionais estão parados com sufixo `-pre050`.

1. Comunicar manutenção. Parar somente a API e os três schedulers Social SLAX para impedir novas tarefas. Deixar workers 0.5.0 compatíveis drenarem tarefas existentes; conferir jobs, filas slax-social/slax-video, tarefas ativas/reservadas e agendadas dos três brokers. Não apagar filas nem retornar workers antigos enquanto houver tarefas slax.pro pendentes.
2. Preservar configuração e evidências correntes. Interromper somente os workers Social SLAX, com prazo de encerramento gracioso. Manter a versão 0.5.0 disponível para investigação/recuperação.
3. Restaurar `/opt/slax-social/compose.yaml` a partir de `backup/compose.yaml`, validando `docker compose --project-name slax-social -f /opt/slax-social/compose.yaml config --quiet`. Recriar somente `api web worker video-worker scheduler` com `up -d --no-deps`. Não aplicar o Compose local histórico.
4. Para Raphael e ambiente compartilhado, parar os containers novos, renomeá-los para um nome de preservação disponível e devolver aos seis containers `-pre050` seus nomes originais. Iniciar somente esses seis; bancos/Redis e volumes continuam os mesmos.
5. Restaurar somente o virtual host Social de `backup/social.nginx.conf`, executar `nginx -t` e reload gracioso. Não modificar os outros virtual hosts, DNS, certificados ou Qwen/OpenJarvis.
6. Manter schema019 e suas tabelas aditivas. Não executar downgrade. Restauração de banco sobre dados posteriores exige autorização e reconciliação específica; os dumps não devem ser aplicados automaticamente sobre produção atual.
7. Validar site/live/ready, sessões e papéis, isolamento, Redis/Celery, mídia e dados. Manter publicação/provedores pagos/inferência real bloqueados. Se for preciso alinhar fonte operacional, preservar a árvore atual antes de restaurar `backup/source-before.tar.gz`.

O retorno à versão anterior também retorna os limites antigos de upload e o mount somente leitura da API original; registrar essa regressão operacional. O script privado `activate.py` contém tratamento automático de falha durante a implantação, que não foi acionado. O procedimento manual acima exige acompanhamento operacional e não deve ser executado apenas para demonstrar rollback.
