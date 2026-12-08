# Inventário Docker — Fase3.6, somente leitura

47 containers encontrados:29 ativos e18 encerrados. `unhealthy` em container encerrado é estado histórico, não falha de serviço produtivo ativo.

| Container | Projeto/serviço | Imagem | Estado | Saúde | Reinícios |
|---|---|---|---|---|---:|
| slax-social-dev32-worker-1 | slax-social-dev32/worker | slax-social-development:phase32 | exited | sem healthcheck | 0 |
| slax-social-dev32-db-1 | slax-social-dev32/db | postgres:17-alpine | exited | unhealthy | 0 |
| slax-social-dev32-redis-1 | slax-social-dev32/redis | redis:7.4-alpine | exited | unhealthy | 0 |
| slax-social-worker-1 | slax-social/worker | slax-social-api:0.3.1 | running | healthy | 0 |
| slax-social-web-1 | slax-social/web | slax-social-web:0.3.1 | running | healthy | 0 |
| slax-social-video-worker-1 | slax-social/video-worker | slax-social-studio:0.3.1 | running | healthy | 0 |
| slax-social-api-1 | slax-social/api | slax-social-api:0.3.1 | running | healthy | 0 |
| slax-social-scheduler-1 | slax-social/scheduler | slax-social-api:0.3.1 | running | healthy | 0 |
| slax-social-qwen-bridge-1 | slax-social/qwen-bridge | slax-social-api:0.3.1 | running | healthy | 0 |
| slax-social-restore031-db-20261105 | sem label/— | postgres:17-alpine | exited | sem healthcheck | 0 |
| slax-social-dev311-worker-1 | slax-social-dev311/worker | slax-social-development:phase311 | exited | sem healthcheck | 0 |
| slax-social-dev311-db-1 | slax-social-dev311/db | postgres:17-alpine | exited | unhealthy | 0 |
| slax-social-dev311-redis-1 | slax-social-dev311/redis | redis:7.4-alpine | exited | unhealthy | 0 |
| slax-social-migrate-1 | slax-social/migrate | slax-social-api:0.1.0 | exited | sem healthcheck | 0 |
| slax-social-db-1 | slax-social/db | postgres:17-alpine | running | healthy | 0 |
| slax-social-redis-1 | slax-social/redis | redis:7.4-alpine | running | healthy | 0 |
| slax-operations-ui-dashboard-1 | slax-operations-ui/dashboard | slax-openai-observer:session-prep | running | healthy | 0 |
| slax-prospective-research-observer-1 | slax-prospective-research/observer | slax-openai-observer:session-prep | running | healthy | 0 |
| smartpms-api | slax-analytics/api | slax-analytics-api:20261030 | running | sem healthcheck | 0 |
| slax-paper-objective-watchdog-1 | slax-paper-objective/watchdog | slax-openai-observer:session-prep | exited | sem healthcheck | 0 |
| slax-paper-observation-watchdog-1 | slax-paper-observation/watchdog | slax-openai-observer:session-prep | exited | sem healthcheck | 0 |
| slax-operations-ui-data-exporter-1 | slax-operations-ui/data-exporter | slax-openai-observer:session-prep | running | sem healthcheck | 0 |
| slax-paper-objective-objective-1 | slax-paper-objective/objective | slax-openai-observer:session-prep | exited | unhealthy | 0 |
| slax-paper-observation-paper-1 | slax-paper-observation/paper | slax-openai-observer:session-prep | exited | unhealthy | 0 |
| slax-quantum-trading-freqtrade-1 | slax-quantum-trading/freqtrade | freqtradeorg/freqtrade@sha256:bd52747f04d0472ea326480e4800dbaf9dda0313b04e511fe518d04e108c817b | running | healthy | 0 |
| slax-analytics-airflow-triggerer-1 | slax-analytics/airflow-triggerer | slax-analytics-airflow:3.3.0 | running | healthy | 0 |
| slax-analytics-airflow-scheduler-1 | slax-analytics/airflow-scheduler | slax-analytics-airflow:3.3.0 | running | healthy | 0 |
| slax-analytics-airflow-apiserver-1 | slax-analytics/airflow-apiserver | slax-analytics-airflow:3.3.0 | running | healthy | 0 |
| slax-analytics-airflow-dag-processor-1 | slax-analytics/airflow-dag-processor | slax-analytics-airflow:3.3.0 | running | healthy | 0 |
| slax-analytics-airflow-init-1 | slax-analytics/airflow-init | slax-analytics-airflow:3.3.0 | exited | sem healthcheck | 0 |
| slax-analytics-postgres-1 | slax-analytics/postgres | postgres:17-alpine | running | healthy | 0 |
| robin-app-1 | robin/app | robin-slax:1.1 | running | sem healthcheck | 0 |
| robin-db-1 | robin/db | postgres:16-alpine | running | healthy | 0 |
| robin-ollama-1 | robin/ollama | ollama/ollama:0.40.13 | running | sem healthcheck | 0 |
| gitea-gitea-1 | gitea/gitea | docker.gitea.com/gitea:28.2.0 | running | sem healthcheck | 0 |
| vaultwarden-vaultwarden-1 | vaultwarden/vaultwarden | vaultwarden/server@sha256:efb3cde962015fcc036b2ea625242248611943b27212ebf4392841fb30fad055 | running | healthy | 0 |
| slax-remote-access-backend-1 | slax-remote-access/backend | slax-remote-access-backend | running | sem healthcheck | 0 |
| slax-remote-access-db-1 | slax-remote-access/db | postgres:15 | running | sem healthcheck | 0 |
| polymarket-brasil-dashboard-1 | polymarket-brasil/dashboard | polymarket-brasil-dashboard | exited | sem healthcheck | 0 |
| polymarket-brasil-collector-1 | polymarket-brasil/collector | polymarket-brasil-collector | exited | sem healthcheck | 0 |
| polymarket-brasil-db-1 | polymarket-brasil/db | postgres:16-alpine | exited | unhealthy | 0 |
| slax-quantum-ai | slax-quantum-ai/freqtrade | freqtradeorg/freqtrade:stable_freqai | exited | sem healthcheck | 0 |
| zabbix-recovery-zabbix-server-1 | zabbix-recovery/zabbix-server | zabbix/zabbix-server-pgsql:ubuntu-7.0.29 | running | sem healthcheck | 0 |
| zabbix-recovery-grafana-1 | zabbix-recovery/grafana | grafana/grafana:13.1.1 | running | sem healthcheck | 0 |
| zabbix-recovery-zabbix-web-1 | zabbix-recovery/zabbix-web | zabbix/zabbix-web-nginx-pgsql:ubuntu-7.0.29 | running | healthy | 0 |
| zabbix-recovery-postgres-1 | zabbix-recovery/postgres | postgres:16.14 | running | healthy | 0 |
| open-webui | sem label/— | ghcr.io/open-webui/open-webui:v0.11.1 | exited | unhealthy | 0 |

## Volumes

```text
1bb86df5410edd272d716064717ea894fe1372c543332fde4acb4b09fcd676fa	local	local
2a43cadb11235c65eb248b8bb99af494be0824525ddac8c5d974079f1c636202	local	local
461bcc9b429ded70c2f24323601688642a52314e0fae8b0aa01dc8eb54c7a13c	local	local
6291858b742bc1458f5371785030353e7d780466db24b3546cbd25a3cd1f21e7	local	local
open-webui-data	local	local
polymarket-brasil_election_pgdata	local	local
slax-remote-access_postgres_data	local	local
slax-social-dev32_dev_pg_data	local	local
slax-social-dev311_dev_pg_data	local	local
slax-social-phase3-restorecheck-20261104-214456	local	local
slax-social-phase3-restorecheck-20261104-215222	local	local
slax-social-restore031-db-20261105	local	local
slax-social-restore031-media-20261105	local	local
slax-social_media_data	local	local
slax-social_postgres_data	local	local
slax-social_qwen_socket	local	local
slax-social_redis_data	local	local
```

## Redes

| Nome | Driver | Interna | Sub-redes |
|---|---|---|---|
| bridge | bridge | False | 172.17.0.0/16 |
| gitea_default | bridge | False | 172.25.0.0/16 |
| host | host | False |  |
| none | null | False |  |
| polymarket-brasil_internal | bridge | False | 172.22.0.0/16 |
| robin_default | bridge | False | 172.26.0.0/16 |
| slax-analytics_default | bridge | False | 172.28.0.0/16 |
| slax-openai-observer_default | bridge | False | 172.30.0.0/16 |
| slax-paper-objective_default | bridge | False | 192.168.0.0/20 |
| slax-paper-observation_default | bridge | False | 172.31.0.0/16 |
| slax-prospective-research_default | bridge | False | 192.168.16.0/20 |
| slax-quantum-ai_default | bridge | False | 172.21.0.0/16 |
| slax-quantum-trading_default | bridge | False | 172.29.0.0/16 |
| slax-remote-access_default | bridge | False | 172.23.0.0/16 |
| slax-social-dev32_isolated | bridge | True | 192.168.96.0/20 |
| slax-social-dev311_isolated | bridge | True | 192.168.80.0/20 |
| slax-social_edge | bridge | False | 192.168.48.0/20 |
| slax-social_internal | bridge | True | 192.168.32.0/20 |
| slax-social_research | bridge | False | 192.168.64.0/20 |
| smartpms_default | bridge | False | 172.27.0.0/16 |
| vaultwarden_default | bridge | False | 172.24.0.0/16 |
| zabbix-recovery_agents | bridge | False | 172.20.0.0/16 |
| zabbix-recovery_recovery | bridge | True | 172.18.0.0/16 |
| zabbix-recovery_webaccess | bridge | False | 172.19.0.0/16 |

## Imagens locais

49 entradas de imagem/tag; não representam49 serviços. Tags rollback e imagens de desenvolvimento foram preservadas.

| Repositório | Tag | ID | Tamanho |
|---|---|---|---|
| slax-social-studio | rollback031-compatible32 | sha256:524451b8b363 | 974MB |
| slax-social-api | rollback031-compatible32 | sha256:1462310eef6e | 302MB |
| slax-social-development | phase32 | sha256:95640f023f12 | 2.3GB |
| slax-social-web | 0.3.1 | sha256:26df7dff7bf2 | 81.9MB |
| slax-social-web | phase311-candidate-20261105 | sha256:26df7dff7bf2 | 81.9MB |
| slax-social-studio | 0.3.1 | sha256:0af9d12b973a | 974MB |
| slax-social-studio | phase311-candidate-20261105 | sha256:0af9d12b973a | 974MB |
| slax-social-api | 0.3.1 | sha256:12a3b2c308d4 | 302MB |
| slax-social-api | phase311-candidate-20261105 | sha256:12a3b2c308d4 | 302MB |
| slax-social-development | phase311 | sha256:173579995a2d | 1.99GB |
| slax-social-studio | 0.3.0 | sha256:0e1678ef5946 | 974MB |
| slax-social-studio | rollback-030-20261105 | sha256:0e1678ef5946 | 974MB |
| slax-social-api | 0.3.0 | sha256:6671077feaea | 302MB |
| slax-social-api | rollback-030-20261105 | sha256:6671077feaea | 302MB |
| slax-social-web | 0.3.0 | sha256:69bb1487dba2 | 81.9MB |
| slax-social-web | rollback-030-20261105 | sha256:69bb1487dba2 | 81.9MB |
| slax-social-web | 0.2.0 | sha256:8bf0bf73a705 | 81.8MB |
| slax-social-api | 0.2.0 | sha256:69de9a665c46 | 302MB |
| slax-social-web | 0.1.0 | sha256:e3ac9d06ae45 | 81.8MB |
| slax-social-api | 0.1.0 | sha256:579550e6be53 | 299MB |
| slax-openai-observer | session-prep | sha256:4bd9e19ed7e6 | 1.38GB |
| slax-openai-observer | 1.0 | sha256:925e9ffe60ff | 1.38GB |
| slax-analytics-airflow | 3.3.0 | sha256:dc0ae735dcd2 | 3.57GB |
| smartpms-airflow | 3.3.0 | sha256:7b87703e32f5 | 3.57GB |
| smartpms-api | latest | sha256:3817af1c6002 | 390MB |
| slax-analytics-api | 20261030 | sha256:f8a4c406a60f | 390MB |
| freqtradeorg/freqtrade | stable | sha256:bd52747f04d0 | 1.33GB |
| ollama/ollama | 0.40.13 | sha256:b2f0122c476b | 8.47GB |
| node | 24-alpine | sha256:8a32c8cf649a | 244MB |
| python | 3.12-slim | sha256:b18b261e1b49 | 180MB |
| slax-remote-access-backend | latest | sha256:3926082de01a | 332MB |
| redis | 7.4-alpine | sha256:8da19c7399dc | 57.8MB |
| polymarket-brasil-dashboard | latest | sha256:334cab3297b5 | 915MB |
| polymarket-brasil-collector | latest | sha256:457c1c8dd1ba | 914MB |
| postgres | 17-alpine | sha256:266d3c257594 | 424MB |
| postgres | 16-alpine | sha256:f46107955874 | 420MB |
| postgres | 15 | sha256:baa22e6286bf | 633MB |
| docker.gitea.com/gitea | 28.2.0 | sha256:30777c91280d | 261MB |
| ghcr.io/open-webui/open-webui | main | sha256:4860ba005ae8 | 6.38GB |
| vaultwarden/server | latest | sha256:efb3cde96201 | 402MB |
| freqtradeorg/freqtrade | stable_freqai | sha256:e0ca51420b80 | 2.7GB |
| robin-slax | 1.1 | sha256:f206fad1db94 | 1.99GB |
| ghcr.io/open-webui/open-webui | v0.11.1 | sha256:6bb1fbe8ab0a | 7.16GB |
| postgres | 16.14 | sha256:95206741a5b2 | 642MB |
| zabbix/zabbix-web-nginx-pgsql | ubuntu-7.0.29 | sha256:c1c452e20b8b | 559MB |
| zabbix/zabbix-server-pgsql | ubuntu-7.0.29 | sha256:4d64e0c0082c | 405MB |
| grafana/grafana | 13.1.1 | sha256:7cb8c64c4d57 | 1.58GB |
| hello-world | latest | sha256:5e2309035332 | 25.9kB |
| nginxinc/nginx-unprivileged | 1.28-alpine | sha256:7377697a821c | 81.4MB |
