# Social SLAX / R4DAR — Fase 4.5

**07/11/2026 · America/Sao_Paulo · operação sem APIs externas**
**Produção: 0.3.1 / schema 005 — intacta. Candidato: 0.4.1-rc1 / schema 014.**
**Parecer: base operacional validada (backup, restore, migração, segurança, modelos locais e simuladores); integrações reais seguem pendentes de credenciais. Nenhum deploy e nenhum custo.**

## 1. Resumo executivo

A fase fechou o ciclo de recuperação com um **backup atual da produção** (schema 005), restaurou-o em PostgreSQL isolado e migrou até **014** sem perda, com **ownership da role de aplicação preservada** e `alembic check` limpo. Também auditou a segurança do host, implementou **três modelos locais de vídeo** e completou o **simulador de provedores** (progresso, falha, timeout, retry, orçamento e custo).

Tudo foi executado sem deploy, sem publicação, sem chamada paga e sem alterar serviços compartilhados.

## 2. Implementações concluídas

| Item | Estado |
|---|---|
| Backup atual da produção | criado, 0600, hash registrado, anteriores preservados |
| Restore isolado + migração 005→014 | aprovado com contagens idênticas |
| Ownership/roles no restore | aprovado (`slax_social` lê a tabela nova) |
| Auditoria de segurança | concluída, recomendações sem aplicação |
| Modelos locais | 3 (`fast_news`, `curiosity`, `trend_summary`) com planos 15/20/30 s |
| Simulador de provedores | `ok` / `fail` / `timeout`, progresso, retry |
| Catálogo de templates | `GET /api/videoapi/local-templates` |
| Instagram mock | já existente; estados explícitos; real pendente |

## 3. Testes executados

| Execução | Resultado |
|---|---|
| Pytest completo | **389 passed · 2 skipped (`ffmpeg`) · 0 failed · 43,93 s** |
| Novos: `test_templates45.py` | 11 |
| Novos: `test_simulate45.py` | 4 |
| Playwright | **7/7** |
| Migração 005→014 em PostgreSQL 17 | aprovada |
| `alembic check` | sem drift |

## 4. Resultado do backup

| Item | Valor |
|---|---|
| Arquivo | `/opt/slax-social/private/backups/slax-social-20261108T020142Z.dump` |
| Tamanho | **152.289 bytes** |
| SHA-256 | `49a8fe93b490055176622dd5eb92e43f0cba90c1d39b4a5ab3f1d00bf7fe41c2` |
| Schema | 005_editorial |
| Tabelas | 22 |
| Registros | users 1 · articles 173 · trends 162 · audit 78 |
| Dumps anteriores | 9 preservados |

Método: `pg_dump -Fc` online dentro do container, cópia para diretório privado, sem interrupção.

## 5. Resultado do restore

| Passo | Resultado |
|---|---|
| `pg_restore --no-owner --role=slax_social` | 0 erros |
| Ownership | preservada em `slax_social` |
| Leitura pela app | OK |
| Migração 005→014 | rc 0 |
| Tabelas | 22 → **53** |
| Contagens | 1 / 173 / 162 / 78 (idênticas) |
| Tabela nova | app lê `videoapi_generations` |
| `alembic check` | limpo |

**Achado operacional:** restaurar com ownership errada (`slax_owner`) faz a app perder acesso. O procedimento correto está documentado em `docs/phase45/BACKUP_RESTORE.md`.

## 6. Estado da segurança

- Portas públicas: 22, 80, 443. 10051 escuta **apenas** no IP privado, apesar do SG permitir `0.0.0.0/0`.
- PostgreSQL/Redis sem porta publicada.
- Containers Social: não-root, `read_only`, `cap_drop: ALL`, `no-new-privileges`.
- IAM: 0 usuários, 7 roles, MFA root ativo, **nenhuma chave root**.
- Nginx: bloco do Social em TLS 1.2/1.3; há vhost legado com TLS 1.0/1.1.
- Logs da API em 24 h: **0** ocorrências sensíveis.
- 2 serviços systemd em falha fora do Social.

Recomendações (não aplicadas): restringir 10051 no SG, role IAM dedicada, remover TLS antigo, backup diário/cópia externa.

## 7. Estado da geração local de vídeos

- 3 modelos com plano vertical 1080×1920, hook/desenvolvimento/fechamento e duração exata.
- Catálogo via API e testes de 15 casos (3 modelos × 3 durações + validações).
- Renderizador FFmpeg existente permanece o motor; **o MP4 dos três modelos novos não foi renderizado nesta fase** (sem FFmpeg local; exigiria a imagem Studio em ambiente isolado). O motor já foi validado com 4 amostras em 3.8.
- Nenhuma mídia de terceiros; legendas e cartões seguem a correção da 4.4.

## 8. Estado da integração Instagram

- Apenas mock: estados “Não configurado” e “Conectado (simulado)”, OAuth simulado, cofre, expiração, publicação simulada e recibo mock.
- Nenhum AppID, token ou chamada real; nenhuma publicação.
- Interface distingue claramente simulado de real (`official_api: false`, `real_publish_enabled: false`, rótulo “simulado”).
- Configuração futura documentada em `docs/phase43/INSTAGRAM_REAL_READINESS.md`.

## 9. Estado do painel web

- 7 fluxos Playwright (48,8 s): primeiro acesso/pauta, Instagram mock, plataforma/direitos, motor35, direitos, automação38 e redes sociais.
- **Bug real encontrado e corrigido:** o formulário de planejamento montava o payload com estado React defasado — a tela mostrava `dynamic/science/8`, mas o POST enviava `journalistic/general/6`, gerando 6 cenas em vez de 8. O payload passou a ser lido diretamente dos controles no momento do clique; a suíte completa ficou 7/7.
- Nenhuma métrica fictícia é exibida como real.

## 10. Consumo de CPU, RAM e disco

| Item | Valor |
|---|---|
| load1 após build/testes | ≈1,4 (normalizando) |
| RAM disponível | ≈13,3 GiB |
| Disco livre | ≈129 GB (≈4 GB usados por imagens) |
| Containers do ensaio | removidos (0 resíduos) |
| Produção | 8 serviços healthy em 0.3.1 |

## 11. Custos efetivamente realizados

**US$ 0,00** — nenhuma API paga, nenhuma geração real, nenhuma publicação. Apenas armazenamento local de imagens e backups.

## 12. Pendências

- Renderizar os 3 modelos em MP4 no ambiente isolado (imagem Studio).
- Conexão real do Instagram (app Meta aprovado).
- Provedor de vídeo real (credencial + autorização de até US$ 5).
- Cópia externa de backup e rotina diária.
- Restore testando também senhas/segredos de roles (hoje ownership e leitura).
- Aceite humano das amostras.
- Autorização de deploy.

## 13. Riscos

- Backup no mesmo EBS não protege contra perda do volume.
- SG 10051 aberto e TLS legado em vhost antigo.
- Swap alto e carga variável durante builds.
- Integrações reais não testadas: mocks não provam qualidade, latência ou limites.
- Sem cópia externa, RPO de 24 h depende do disco local.

## 14. Próxima fase recomendada

**Fase 4.6 — Render local dos 3 modelos + piloto em conta de teste:**
1. renderizar 15 s de cada modelo (`fast_news`, `curiosity`, `trend_summary`) na imagem Studio isolada, com QC de áudio/legenda;
2. revisão humana das amostras;
3. conectar Instagram em conta de teste **se** o app Meta estiver aprovado;
4. só então preparar change set de deploy.

---

## Classificação do estado

| Categoria | Itens |
|---|---|
| **Implementada e testada** | backup atual, restore+migração, ownership/roles, modelos locais (plano), simulador (ok/fail/timeout/retry), catálogo de templates |
| **Implementada com mock** | provedores de vídeo, Instagram/OAuth/publicação |
| **Validada em ambiente isolado** | restore PostgreSQL atual, migração 005→014, `alembic check`, imagens 0.4.1-rc1 |
| **Pendente de API externa** | geração real de vídeo, métricas de redes |
| **Pendente de credenciais** | Meta/Instagram, TikTok, YouTube, X, Veo/Runway |
| **Pendente de autorização** | gasto real, publicação, deploy |
| **Não implementada** | render MP4 dos 3 modelos novos, cópia externa de backup |
