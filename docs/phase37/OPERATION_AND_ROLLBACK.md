# Operação isolada, limites e plano futuro de rollback — Fase 3.7

Este documento não autoriza implantação. Produção permanece 0.3.1/schema005; candidato nominal 0.3.5-dev, agora com migration **010_automation37**.

## Operação de desenvolvimento

- Usar banco e Redis exclusivos, `ENVIRONMENT=development`, storage privado e limites de container. Nunca substituir a variável produtiva por `test/development` para contornar o bloqueio.
- Revisar migrations006→010 antes de executar num banco descartável; `alembic upgrade 010_automation37` somente nesse destino. A migration010 cria três tabelas, não migra dados produtivos.
- `AV35_ENABLED` é requisito técnico de ambiente isolado, não autorização editorial. Política começa disabled/paused; deadline e TTS não autorizados. Redis, timezone, voz Linux e ferramentas devem ser configurados no próprio ambiente.
- Beat chama `slax.automation37.tick` a cada60s apenas nesse ambiente. Hora/minuto da política definem o primeiro horário elegível do dia em America/Sao_Paulo. Há **uma execução agendada diária**, com chave persistida; limite diário também inclui pedidos manuais/regenerações. Não é um lote automático de N vídeos.
- `slax.automation37.advance` usa fila Social; render usa `slax-video`, worker concurrency1/prefetch1, locks de banco e filesystem existentes. A publicação é sempre simulada. Cronometrias dos testes usam relógio injetado, não espera até07:00.
- A coleta opcional usa somente fontes RSS previamente configuradas e o coletor existente (robots/SSRF/tamanho/backoff, até6 fontes e orçamento180s). Não autoriza scraping ou chamadas a provedores de IA. Nos testes novos, coleta externa não foi executada: o coletor foi substituído por fixture explícita.
- Fonte insuficiente/não verificada → bloqueio. Roteiro aguarda decisão admin por versão. Aprovação do roteiro não aprova o vídeo. TTS precisa de consentimento local separado.
- Render curto demais para a duração solicitada falha com `script_underfilled_regenerate_more_grounded_text`. Acrescentar trechos válidos/revisados ou escolher duração compatível; nunca preencher silêncio ou inventar conteúdo.
- Rejeição/correção/cancelamento preservam histórico e impedem avanço. Regenerar usa endpoint dedicado, cancela/fenceia trabalho ativo e cria execução/roteiro novos dentro da quota; não reaproveita aprovação.
- Janela07:00 somente simula entrega se fontes/versão/arquivo/perfil técnico/originalidade continuarem válidos, política explícita ativa e não pausada. Sem decisão de vídeo, registra `human_approval=false`. Dia editorial anterior expira e exige nova proposta. Uma aprovação humana de vídeo antes07:00 fica `scheduled`.
- Mudanças em fontes, declaração de direitos, snapshot, roteiro/revisão ou arquivo invalidam vínculos. Publicações reais e mídia de terceiros permanecem sem autorização por este motor.

## Falhas e recuperação

Jobs de render mantêm lease, heartbeat e limite3 tentativas. Manutenção recupera leases expirados e jobs duráveis, sem sobrescrever artefatos. O teste isolado comprovou reprocessamento por broker real. Queda durante coleta depois de persistir `research_job_id` pode deixar coleta pendente: inspeção/reexecução explícita ou regeneração é necessária; não há promessa de retomada automática de coleta em todo cenário. Não zerar filas nem apagar jobs.

Um resultado Meta incerto nunca é reenviado automaticamente. O novo reconciliador aceita apenas `httpx.MockTransport`; exige recibo correlacionado por fingerprint/container/conta/geração. Unknown/not_found permanecem incertos. `reconciliation.invalid` é protocolo de ensaio, **não endpoint oficial Meta**. Construir o transporte remoto exige documentação oficial, autorização e teste próprios. A decisão por prazo37 não transforma registros antigos de publicação em aprovados e não cria aprovação humana fictícia.

## Backup consistente e restauração futura

1. Inventariar release/configuração/digests, schema-alvo010, roles e grants; guardar segredos fora de manifests/relatórios.
2. Em change futuro autorizado, suspender só novas admissões/escritas Social conforme plano ensaiado; aguardar seus jobs e produzir dump consistente PostgreSQL, configuração privada e snapshot/manifesto das mídias. Não parar Qwen/OpenJarvis/Nginx ou alterar outros projetos.
3. Conferir hashes, tamanho, chaves externas necessárias e cópia recuperável. Backup no mesmo EBS não protege contra perda do host/volume. Cópia externa/custo depende de autorização.
4. Restaurar primeiro em banco/storage/Redis exclusivos, com providers desligados. Comparar contagens, hashes, FKs e versões; testar aplicação com role mínima. Redis não é a única fonte de estado: reconciliar jobs persistidos e impedir duplicação.
5. Testes desta fase usaram dados sintéticos, não representam restore produtivo ou RPO/RTO aceitos. O dump010 foi restaurado antes das fixtures complementares de PostgreSQL; mídias possuem ensaio separado por hash.

## Implantação futura e rollback — não executados

- Resolver gates no relatório, definir versão de release e construir imagens finais imutáveis. O nome local0.3.5-dev não é uma release3.7 aprovada.
- Ensaiar005→010 com dados representativos sanitizados e testar código0.3.1 contra schema010 **sem executar migrator antigo**. Não há downgrade destrutivo permitido.
- Obter autorização específica para release/digests/migrations exatos, janela, critérios de abort e RPO/RTO. Não usar Compose `up` genérico que dispare migrations implícitas.
- Se futuramente autorizado, atualizar somente componentes Social necessários; preservar db/redis/volumes/portas e todos os demais serviços. Não habilitar Qwen, Meta ou pagamentos por consequência do deploy.
- Antes de schema/dados: abandonar candidato e manter0.3.1. Após schema aditivo: retornar imagens/configuração somente se compatibilidade ensaiada; preservar novos dados/mídias. Sem compatibilidade, congelar o change, preservar evidências e decidir roll-forward/restore explicitamente.
- Restore produtivo nunca automático: avaliar perdas posteriores ao backup e obter autorização específica. Não usar rollback antigo0.3.1→0.3.0 nem prune/remoção de volumes.
- Propostas de abort herdadas3.6: sem backup/restauração/digests aprovados ou RAM<10GiB/disco<40GiB antes → não iniciar; durante RAM<8GiB repetida, load>4 sustentado/>6 pontual, OOM, disco<20GiB, corrupção, reinício de outro projeto ou inferência/publicação/gasto indevido → interromper só o change Social. Limites/SLA precisam de aceite e ensaio.

Próxima atividade recomendada: homologação humana de qualidade e fechamento das lacunas do relatório. Nenhuma próxima fase inicia automaticamente.
