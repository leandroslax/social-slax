# Fase 4.2 — Backup, restauração e recuperação

## O que foi executado

Ensaio **sintético** em SQLite descartável (`scripts/validate-phase42.py`):

1. banco criado em `005_editorial` com usuário e pauta legados;
2. upgrade para `013_social40_connections`;
3. linhas legadas preservadas (usuário, pauta) e 22 tabelas antigas com hash idêntico;
4. `alembic check` sem drift;
5. backup por `sqlite3.backup` para arquivo separado;
6. restauração em outro banco e comparação de **53 tabelas** por contagem + SHA-256;
7. resultado: `all_passed: true`, arquivo restaurado com 729.088 bytes.

Evidência: `docs/phase42/RELEASE_VALIDATION.json`.

## Procedimento para produção (não executado)

1. Inventariar digests da release e schema-alvo; confirmar espaço livre ≥ 40 GiB.
2. Suspender **apenas** admissões/escritas do Social; aguardar jobs próprios.
3. `pg_dump` consistente + manifesto de mídias (SHA-256, tamanho) + configuração privada.
4. Restaurar em banco/volumes/Redis **novos**, com providers desligados; comparar contagens, FKs e hashes.
5. Testar o código 0.3.1 contra schema 013 (sem rodar migrator antigo) e o candidato 0.4.0-rc1 com role mínima.
6. Só então avaliar janela e autorização de deploy.

## RPO/RTO propostos (a aceitar)

| Item | Proposta |
|---|---|
| RPO | ≤ 24 h para banco; mídias conforme manifesto diário |
| RTO | ≤ 2 h para restore em ambiente isolado + 1 h de validação |
| Retenção | 7 diários, 4 semanais, 3 mensais (definir com o responsável) |
| Cópia externa | obrigatória para desastre de EBS; custo exige autorização |

## Limites

- Não houve backup PostgreSQL real nesta fase.
- O ensaio SQLite não cobre FKs/roles/grants de produção.
- Não houve ensaio de desastre de disco, HA ou perda do volume EBS.
- Dumps existentes de produção (04/11) **não foram alterados**.
