# Operação isolada, limites e plano futuro de rollback — Fase 3.8

Este documento **não autoriza implantação**. Produção permanece **0.3.1 / schema 005_editorial**; o candidato nominal é **0.3.8-rc1**, com migration **011_stability38**. Nenhuma migration produtiva, imagem de release, inferência real ou publicação externa foi executada.

## Operação de desenvolvimento

- Usar banco, Redis, storage e namespace exclusivos; `ENVIRONMENT=development`. Nunca trocar a variável produtiva por `test/development` para contornar bloqueio de execução.
- Revisar as migrations 006→011 e executar `alembic upgrade 011_stability38` **somente** em banco descartável. A 011 é aditiva: `coordinator_lease` (inteiro, default 0), `coordinator_lease_until` (nullable) e `collection_attempts` (inteiro, default 0).
- `AV35_ENABLED` é requisito técnico do ambiente isolado, não autorização editorial. A política nasce `disabled/paused`, sem consentimento de TTS, coleta ou prazo.
- Beat chama `slax.automation37.tick` a cada 60 s apenas nesse ambiente. Há **uma admissão automática diária** em America/Sao_Paulo; o limite diário inclui pedidos manuais e regenerações.
- Lease do coordenador: 300 s, maior que o hard timeout de 270 s da task. Checkpoints validam versão, expiração, papel e cancelamento, e renovam a lease. Consumidor fenceado não avança.
- Recuperação de coleta interrompida: cancelar o job antigo, criar `ResearchJob` novo, incrementar `collection_attempts` (teto 3), persistir vínculo e liberar **apenas** o token Redis pertencente à coleta anterior. Nunca apagar lock de outro proprietário.
- Render usa `slax-video`, worker concurrency 1/prefetch 1, locks de banco e filesystem, leases e heartbeat próprios. Publicação real continua indisponível.
- **Prazo das 07:00 não libera nada por silêncio.** Sem decisão humana de vídeo, o máximo é bloqueio. Autorização antiga `auto_authorized_by` fica registrada como histórico e é ignorada; pedir nova autorização por silêncio retorna 409.
- Rejeição/correção continuam disponíveis mesmo com fonte/arquivo/direitos já inválidos, via vínculo `denial-only-v38`, que nunca concede aprovação, render, agendamento ou publicação.
- Mudanças em fontes, snapshot, roteiro, revisão, perfil técnico, arquivo ou direitos invalidam vínculos. Aprovar roteiro não aprova vídeo; aprovar vídeo não publica.
- Áudio/vídeo/legendas são **provas técnicas** (`news38-v1`), não aceite perceptual. Nenhum vídeo real recebeu aprovação humana.

## Falhas e recuperação

O ensaio isolado comprovou: perda de filho prefork durante coleta, fencing de lease antigo, retomada até `awaiting_script_review`, dois workers com um único render, timeout duro, restart do worker, queda de broker com run durável, queda de Redis com AOF e reconexão. **Não** foi comprovada falha total de host/disco, HA ou indisponibilidade prolongada.

Resultado Meta incerto nunca é reenviado automaticamente. `reconciliation.invalid` é protocolo de fixture, **não** endpoint oficial Meta. Desconhecido/`not_found` permanece incerto e exige inspeção.

## Backup consistente e restauração futura

1. Inventariar release, configuração, digests, schema-alvo 011, roles e grants; segredos ficam fora de manifests e relatórios.
2. Em mudança futura autorizada, suspender apenas novas admissões/escritas do Social conforme procedimento ensaiado; aguardar jobs próprios e produzir dump consistente, configuração privada e manifesto de mídias. Não parar Qwen/OpenJarvis/Nginx nem outros projetos.
3. Conferir hashes, tamanhos, FKs e cópia recuperável. Backup no mesmo EBS não protege contra perda do host/volume; cópia externa com custo exige autorização.
4. Restaurar primeiro em banco/storage/Redis exclusivos, com providers desligados. Comparar contagens, hashes, FKs e versões; testar a aplicação com role mínima equivalente à produção.
5. O dump desta fase é **sintético**: schema 011, 137.439 bytes, 49 tabelas com contagens/hashes iguais após restore em outra base do mesmo PostgreSQL descartável. Mídias foram restauradas separadamente (131 arquivos, hashes iguais). Isso não substitui backup produtivo, RPO/RTO ou recuperação de desastre.

## Implantação futura e rollback — não executados

- Fechar os gates do relatório, definir release concreta e construir imagens imutáveis com lockfiles, ferramentas de mídia/fontes/TTS Linux e limites. O build Vite local não é imagem de release.
- Ensaiar 005→011 com dados representativos sanitizados e testar o código **0.3.1 contra schema 011**, sem executar o migrator antigo. Downgrade destrutivo permanece bloqueado.
- Obter autorização específica para release/digests/migrations exatos, janela, critérios de abort e RPO/RTO. Não usar `compose up` genérico que dispare migrations implícitas.
- Atualizar somente os componentes Social necessários; preservar db/redis/volumes/portas e todos os demais serviços. Não habilitar Qwen, Meta ou pagamentos por consequência do deploy.
- Antes de schema/dados: abandonar o candidato e manter 0.3.1. Após schema aditivo: retornar imagens/configuração apenas se a compatibilidade tiver sido ensaiada, preservando dados e mídias novas. Sem compatibilidade: congelar o change, preservar evidências e decidir roll-forward/restore explicitamente.
- Restore produtivo nunca é automático: avaliar perdas posteriores ao backup e obter autorização específica. Não usar o rollback antigo 0.3.1→0.3.0 nem prune/remoção de volumes.
- Critérios de abort herdados: sem backup/restauração/digests aprovados, RAM disponível < 10 GiB ou disco livre < 40 GiB antes → não iniciar; durante, RAM < 8 GiB repetida, load1 > 4 sustentado ou > 6 pontual, OOM, disco < 20 GiB, corrupção, reinício de serviço externo ao plano, inferência/publicação/gasto indevido → interromper apenas o change Social.

Próxima atividade recomendada: aceite humano das amostras e fechamento das lacunas de release/rollback. **Nenhuma próxima fase inicia automaticamente.**
