# Fase 4.5 — Backup e recuperação

## Backup criado (produção, sem interrupção)

| Item | Valor |
|---|---|
| Data/hora UTC | 2026-11-08 02:01:42 |
| Arquivo | `/opt/slax-social/private/backups/slax-social-20261108T020142Z.dump` |
| Tamanho | 152.289 bytes |
| SHA-256 | `49a8fe93b490055176622dd5eb92e43f0cba90c1d39b4a5ab3f1d00bf7fe41c2` |
| Schema | 005_editorial |
| Tabelas | 22 |
| Registros | users 1 · articles 173 · trends 162 · audit 78 |
| Banco | slax_social (owner `slax_owner` de conexão; tabelas de `slax_social`) |
| Backup anterior | preservado (9 dumps na pasta) |
| Método | `pg_dump -Fc` dentro do container, cópia para diretório privado 0600 |

## Restore validado (PostgreSQL 17 isolado)

| Passo | Resultado |
|---|---|
| `pg_restore --no-owner --role=slax_social` | 0 erros |
| Ownership | tabelas em `slax_social` (igual à produção) |
| Leitura pela role de aplicação | OK (`select count(*) from users` = 1) |
| Migração 005 → 014 | rc 0 |
| Tabelas | 22 → 53 |
| Contagens após migração | 1 / 173 / 162 / 78 (idênticas) |
| Tabela nova lida pela app | OK (`videoapi_generations`) |
| `alembic check` | No new upgrade operations detected |
| Limpeza | containers e rede removidos |

## Achado operacional importante

Se o restore for feito com `--role` errado (ex.: `slax_owner`), os objetos mudam de dono e a role `slax_social` perde acesso (`permission denied`). O procedimento correto é **preservar a ownership da role de aplicação** (`--role=slax_social`) ou recriar grants explicitamente.

## RTO/RPO propostos

| Métrica | Proposta |
|---|---|
| RPO | ≤ 24 h (dump diário) |
| RTO | ≤ 60 min para restore + migração em ambiente isolado; ≤ 2 h incluindo validação |
| Retenção | 7 diários · 4 semanais · 3 mensais |
| Cópia externa | necessária contra perda de EBS (custo a autorizar) |

## Limitações

- Backup no mesmo EBS não protege contra perda do volume.
- Não houve ensaio de desastre de host/disco.
- Roles/segredos de produção não foram restaurados (apenas ownership e leitura validados).
