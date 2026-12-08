# Evidências — Fase 4.4

Relatório: [RELATORIO_FASE4_4_SOCIAL_SLAX_R4DAR.md](../../RELATORIO_FASE4_4_SOCIAL_SLAX_R4DAR.md)

| Item | Resultado |
|---|---|
| Imagens 0.4.1-rc1 | API 322 MB · Studio 990 MB · Web 82 MB — [detalhes](RELEASE_IMAGES.json) |
| Build na EC2 | isolado, `nice`, sem tocar produção — [procedimento e resultado](BUILD_AND_IMAGES.md) |
| Restore isolado | dump real 05/11 (schema 003) → **014**, 53 tabelas, contagens idênticas — [evidência](ISOLATED_RESTORE.json) |
| Migração | `alembic check` sem drift |
| Testes novos | 10 (6 de custo/revisão + 4 de cartões) |
| Regressão | **374 aprovados · 2 skips · 0 falhas · 48,75 s** |
| Playwright | **7/7 · 49,3 s** |
| Custos | **US$ 0** |
| Produção | intacta em 0.3.1/005 |
