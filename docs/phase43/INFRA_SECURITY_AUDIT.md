# Fase 4.3 — Auditoria de infraestrutura e segurança (somente leitura)

Leitura em **07/11/2026, 18:27 UTC** via SSM, sem escrita, sem restart e sem alteração de configuração.

## Estado medido

| Item | Valor |
|---|---|
| Host | Ubuntu 24.04.4 LTS, up 12 dias, load1 0,51 |
| RAM | 30,8 GiB total; **12,9 GiB disponíveis** |
| Swap | **9,5 GiB usadas** de 16 GiB (`pswpout` acumulado ~32,4 M páginas) |
| Disco | 290 GB; **133 GB livres** (55%) |
| Containers | **28 rodando / 72 registrados** |
| Social | 8 serviços running/healthy em **0.3.1** |
| API | `/api/health/live` 200 `0.3.1`; `/ready` 200 |
| PostgreSQL | 005_editorial, 22 tabelas |
| Redis | 28 chaves; filas vazias |
| TLS | `CN=social.slax.com.br`, válido até **02/02/2027** |
| Backups | dump `20261105T111130Z` (73 KB) + mídia 21,5 MB de 04/11 |
| Imagens do candidato | **nenhuma** `0.4.0-rc1` no host |
| Systemd em falha | `slax-quant-smoke`, `systemd-networkd-wait-online` (fora do Social) |

## Riscos e propostas (nada aplicado)

| # | Risco | Proposta | Depende de |
|---:|---|---|---|
| 1 | SG libera **10051** para `0.0.0.0/0` | restringir aos IPs do Zabbix (45.71.109.174/32, 187.111.19.82/32) | responsável Zabbix |
| 2 | Uso de **IAM root** | criar role de operação com menor privilégio + MFA | responsável AWS |
| 3 | Swap alto (9,5 GiB) | monitorar pressão; revisar limites de containers e memória do Qwen | autorização para tuning |
| 4 | Backups antigos e sem rotina | `pg_dump` diário + manifesto de mídias; retenção 7/4/3; cópia externa | autorização e custo |
| 5 | Snapshot EBS único (09/09) | lifecycle semanal + teste de restore | autorização |
| 6 | Namespaces de teste (`hom36/37/38`) com volumes | remover após aprovação, preservando evidências | autorização |
| 7 | Imagens antigas: 45,7 GB e 7,4 GB de cache | prune seletivo (~14 GB recuperáveis) | autorização |
| 8 | Dois systemd em falha | dono de cada serviço | fora do Social |

## Compatibilidade de schema

Ensaio em SQLite descartável (`scripts/validate-phase42.py`): 005→013 com usuário/pauta preservados, 22 tabelas antigas com hash idêntico, 53 tabelas ao final, sem drift.

**Não executado:** restore PostgreSQL representativo e teste da release 0.3.1 contra schema 013. Exigem ambiente isolado com PostgreSQL e autorização de consumo.

## Conclusão

Infraestrutura **estável** no momento da leitura; nenhum serviço compartilhado foi tocado. Os oito itens acima são propostas, não mudanças.
