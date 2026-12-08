# Evidências — Fase 4.5

Relatório: [RELATORIO_FASE4_5_SOCIAL_SLAX_R4DAR.md](../../RELATORIO_FASE4_5_SOCIAL_SLAX_R4DAR.md)

| Item | Resultado |
|---|---|
| Backup atual | 152.289 bytes · sha256 `49a8fe93…` · schema 005 · 22 tabelas — [detalhes](BACKUP_RESTORE.md) |
| Restore isolado | 005→014 · 22→53 tabelas · contagens idênticas · ownership preservada |
| Roles | app `slax_social` lê tabela nova após migração |
| Segurança | [auditoria](SECURITY_AUDIT.md) — recomendações sem aplicação |
| Modelos locais | 3 (`fast_news`, `curiosity`, `trend_summary`) — [detalhes](LOCAL_VIDEO.md) |
| Simulador de provedores | falha, timeout, progresso e retry |
| Instagram | mock com estados explícitos; real pendente de credenciais |
| Testes | **389 aprovados · 2 skips · 0 falhas · 43,93 s** |
| Playwright | **7/7** |
| Custos | **US$ 0** |
