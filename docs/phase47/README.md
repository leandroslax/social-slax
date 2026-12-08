# Evidências — Fase 4.7

Relatório: [RELATORIO_FASE4_7_SOCIAL_SLAX_R4DAR.md](../../RELATORIO_FASE4_7_SOCIAL_SLAX_R4DAR.md)

| Item | Resultado |
|---|---|
| Módulo | `backend/app/viral47` (candidatos, observações, direitos, recomendações) |
| Migration | **016_viral47_intelligence** (4 tabelas) |
| Viral Score | 7 componentes com pesos configuráveis, confiança e "Dados insuficientes" |
| Direitos | registro com validade/plataformas; aprovação bloqueada sem autorização |
| Recomendações | 5 plataformas, com estado e integração mock |
| Testes novos | **12** (`tests/test_viral47.py`) |
| Regressão | **410 aprovados · 2 skips · 0 falhas · 66,29 s** |
| Playwright | **9/9** |
| Custos | **US$ 0** |
| Coleta ao vivo | **nenhuma** (dataset MOCK e cadastro manual) |
| Deploy | **produção 0.4.2-rc1 / schema 016** em 08/11/2026, 8/8 healthy |
