# Inventário observado — etapa4

54 containers cadastrados,29 running; sete containers de homologação continuam parados. Sem criação, restart ou deploy nesta etapa.

| Container | Projeto / serviço | Imagem | Estado | Saúde |
|---|---|---|---|---|
| slax-social-hom36-c4b856bb-rich-tools | sem label / — | slax-social-development:phase32 | exited | sem healthcheck |
| slax-social-hom36-c4b856bb-rich-db | sem label / — | postgres:17-alpine | exited | sem healthcheck |
| slax-social-hom36-c4b856bb-worker-b | sem label / — | slax-social-development:phase32 | exited | sem healthcheck |
| slax-social-hom36-c4b856bb-worker-a | sem label / — | slax-social-development:phase32 | exited | sem healthcheck |
| slax-social-hom36-c4b856bb-tools | sem label / — | slax-social-development:phase32 | exited | sem healthcheck |
| slax-social-hom36-c4b856bb-redis | sem label / — | redis:7.4-alpine | exited | sem healthcheck |
| slax-social-hom36-c4b856bb-db | sem label / — | postgres:17-alpine | exited | sem healthcheck |
| slax-social-dev32-worker-1 | slax-social-dev32 / worker | slax-social-development:phase32 | exited | sem healthcheck |
| slax-social-dev32-db-1 | slax-social-dev32 / db | postgres:17-alpine | exited | unhealthy |
| slax-social-dev32-redis-1 | slax-social-dev32 / redis | redis:7.4-alpine | exited | unhealthy |
| slax-social-worker-1 | slax-social / worker | slax-social-api:0.3.1 | running | healthy |
| slax-social-web-1 | slax-social / web | slax-social-web:0.3.1 | running | healthy |
| slax-social-video-worker-1 | slax-social / video-worker | slax-social-studio:0.3.1 | running | healthy |
| slax-social-api-1 | slax-social / api | slax-social-api:0.3.1 | running | healthy |
| slax-social-scheduler-1 | slax-social / scheduler | slax-social-api:0.3.1 | running | healthy |
| slax-social-qwen-bridge-1 | slax-social / qwen-bridge | slax-social-api:0.3.1 | running | healthy |
| slax-social-restore031-db-20261105 | sem label / — | postgres:17-alpine | exited | sem healthcheck |
| slax-social-dev311-worker-1 | slax-social-dev311 / worker | slax-social-development:phase311 | exited | sem healthcheck |
| slax-social-dev311-db-1 | slax-social-dev311 / db | postgres:17-alpine | exited | unhealthy |
| slax-social-dev311-redis-1 | slax-social-dev311 / redis | redis:7.4-alpine | exited | unhealthy |
| slax-social-migrate-1 | slax-social / migrate | slax-social-api:0.1.0 | exited | sem healthcheck |
| slax-social-db-1 | slax-social / db | postgres:17-alpine | running | healthy |
| slax-social-redis-1 | slax-social / redis | redis:7.4-alpine | running | healthy |
| slax-operations-ui-dashboard-1 | slax-operations-ui / dashboard | slax-openai-observer:session-prep | running | healthy |
| slax-prospective-research-observer-1 | slax-prospective-research / observer | slax-openai-observer:session-prep | running | healthy |
| smartpms-api | slax-analytics / api | slax-analytics-api:20261030 | running | sem healthcheck |
| slax-paper-objective-watchdog-1 | slax-paper-objective / watchdog | slax-openai-observer:session-prep | exited | sem healthcheck |
| slax-paper-observation-watchdog-1 | slax-paper-observation / watchdog | slax-openai-observer:session-prep | exited | sem healthcheck |
| slax-operations-ui-data-exporter-1 | slax-operations-ui / data-exporter | slax-openai-observer:session-prep | running | sem healthcheck |
| slax-paper-objective-objective-1 | slax-paper-objective / objective | slax-openai-observer:session-prep | exited | unhealthy |
| slax-paper-observation-paper-1 | slax-paper-observation / paper | slax-openai-observer:session-prep | exited | unhealthy |
| slax-quantum-trading-freqtrade-1 | slax-quantum-trading / freqtrade | freqtradeorg/freqtrade@sha256:bd52747f04d0472ea326480e4800dbaf9dda0313b04e511fe518d04e108c817b | running | healthy |
| slax-analytics-airflow-triggerer-1 | slax-analytics / airflow-triggerer | slax-analytics-airflow:3.3.0 | running | healthy |
| slax-analytics-airflow-scheduler-1 | slax-analytics / airflow-scheduler | slax-analytics-airflow:3.3.0 | running | healthy |
| slax-analytics-airflow-apiserver-1 | slax-analytics / airflow-apiserver | slax-analytics-airflow:3.3.0 | running | healthy |
| slax-analytics-airflow-dag-processor-1 | slax-analytics / airflow-dag-processor | slax-analytics-airflow:3.3.0 | running | healthy |
| slax-analytics-airflow-init-1 | slax-analytics / airflow-init | slax-analytics-airflow:3.3.0 | exited | sem healthcheck |
| slax-analytics-postgres-1 | slax-analytics / postgres | postgres:17-alpine | running | healthy |
| robin-app-1 | robin / app | robin-slax:1.1 | running | sem healthcheck |
| robin-db-1 | robin / db | postgres:16-alpine | running | healthy |
| robin-ollama-1 | robin / ollama | ollama/ollama:0.40.13 | running | sem healthcheck |
| gitea-gitea-1 | gitea / gitea | docker.gitea.com/gitea:28.2.0 | running | sem healthcheck |
| vaultwarden-vaultwarden-1 | vaultwarden / vaultwarden | vaultwarden/server@sha256:efb3cde962015fcc036b2ea625242248611943b27212ebf4392841fb30fad055 | running | healthy |
| slax-remote-access-backend-1 | slax-remote-access / backend | slax-remote-access-backend | running | sem healthcheck |
| slax-remote-access-db-1 | slax-remote-access / db | postgres:15 | running | sem healthcheck |
| polymarket-brasil-dashboard-1 | polymarket-brasil / dashboard | polymarket-brasil-dashboard | exited | sem healthcheck |
| polymarket-brasil-collector-1 | polymarket-brasil / collector | polymarket-brasil-collector | exited | sem healthcheck |
| polymarket-brasil-db-1 | polymarket-brasil / db | postgres:16-alpine | exited | unhealthy |
| slax-quantum-ai | slax-quantum-ai / freqtrade | freqtradeorg/freqtrade:stable_freqai | exited | sem healthcheck |
| zabbix-recovery-zabbix-server-1 | zabbix-recovery / zabbix-server | zabbix/zabbix-server-pgsql:ubuntu-7.0.29 | running | sem healthcheck |
| zabbix-recovery-grafana-1 | zabbix-recovery / grafana | grafana/grafana:13.1.1 | running | sem healthcheck |
| zabbix-recovery-zabbix-web-1 | zabbix-recovery / zabbix-web | zabbix/zabbix-web-nginx-pgsql:ubuntu-7.0.29 | running | healthy |
| zabbix-recovery-postgres-1 | zabbix-recovery / postgres | postgres:16.14 | running | healthy |
| open-webui | sem label / — | ghcr.io/open-webui/open-webui:v0.11.1 | exited | unhealthy |
