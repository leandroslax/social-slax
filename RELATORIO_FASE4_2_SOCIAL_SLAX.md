# Social SLAX — Fase 4.2

**07/11/2026 · America/Sao_Paulo · homologação local; produção intocada**
**Produção: 0.3.1 / schema 005_editorial. Candidato: 0.4.0-rc1 / schema 013_social40_connections.**
**Parecer: release candidate tecnicamente homologada no escopo local; NO-GO para implantação — faltam imagens, restore representativo e autorização.**

## 1. Objetivo

Preparar uma versão candidata para produção, com validação técnica, segurança, banco, backup e release — **sem** autorizar implantação.

## 2. Funcionalidades implementadas

| Entrega | Conteúdo |
|---|---|
| Validação de release | `scripts/validate-phase42.py` com 16 checks em banco descartável |
| Compatibilidade | 005→013 com dados legados preservados e sem drift |
| Backup/restore | round-trip de 53 tabelas com hash idêntico |
| Inventário | 187 arquivos versionáveis + sha256 agregado |
| Segurança | 7 testes novos (CSRF, RBAC, ambiente, vazamento de credencial, auditoria) |
| Release candidate | versão `0.4.0-rc1`, dependências fixadas, Dockerfiles e migrations documentados |
| Rollback | procedimento e critérios em `RELEASE_CANDIDATE.md` |

## 3. Arquivos modificados

**Novos (6):** `scripts/validate-phase42.py`, `backend/tests/test_security42.py`, `docs/phase42/{SECURITY_REVIEW.md,BACKUP_RESTORE.md,RELEASE_CANDIDATE.md,ACCEPTANCE_MATRIX.json,README.md,RELEASE_VALIDATION.json}`.

**Alterados (3):** `backend/app/main.py` (versão 0.4.0-rc1), `frontend/package.json` (versão), `frontend/src/SceneWorkshop.tsx` (correção de corrida herdada da 4.1).

## 4. Alterações no banco

**Nenhuma.** Schema permanece 013; a fase valida a cadeia 006→013 e o round-trip de backup.

## 5. APIs implementadas

Nenhuma rota nova. As rotas 3.9–4.1 foram submetidas à matriz de segurança:
`/api/videoapi/*`, `/api/social/*`, `/api/editorial41/*`, `/api/radar/trends`.

## 6. Testes executados

- `backend/tests/test_security42.py` — **7 testes**.
- Regressão completa — **362 aprovados, 2 skips (`ffmpeg` ausente), 0 falhas**, 41,81 s.
- Playwright — **7/7**, 49,0 s.
- `scripts/validate-phase42.py` — **16/16**, resultado `all_passed: true`.
- Build — 1.641 módulos, TS + Vite.

## 7. Resultados reais

| Execução | Resultado |
|---|---|
| Pytest | 362 passed · 2 skipped · 0 failed · 41,81 s |
| Playwright | 7 passed · 49,0 s |
| Validação 4.2 | 16/16 checks |
| Migração 005→013 | aprovada, 22 tabelas legadas com hash preservado |
| Backup/restore | 53 tabelas · 729.088 bytes · sha256 `0a3a8101…` |
| Inventário | 187 arquivos · sha256 `d2d356bc…` |
| Custo | US$ 0 |

## 8. Evidências

- [RELEASE_VALIDATION.json](docs/phase42/RELEASE_VALIDATION.json) — checks, inventário e backup
- [SECURITY_REVIEW.md](docs/phase42/SECURITY_REVIEW.md)
- [BACKUP_RESTORE.md](docs/phase42/BACKUP_RESTORE.md)
- [RELEASE_CANDIDATE.md](docs/phase42/RELEASE_CANDIDATE.md)
- [ACCEPTANCE_MATRIX.json](docs/phase42/ACCEPTANCE_MATRIX.json)
- `private/phase42/pytest-full.log`, `private/phase42/playwright.log`

## 9. Recursos consumidos

- Execução local; SQLite descartável; nenhum container, EC2 ou modelo.
- pytest ~42 s; Playwright ~49 s; validação ~6 s.

## 10. Custos externos

**US$ 0** — nenhuma chamada paga, nenhuma inferência, nenhuma publicação.

## 11. Problemas encontrados

1. A comparação de tabelas legadas acusava diferença por incluir `alembic_version` (esperado mudar de 005 para 013). Corrigido excluindo a tabela de controle.
2. Teste de ambiente de produção enviava corpo vazio e recebia 422 antes do gate 409. Corrigido com payload válido.
3. A corrida de `scene_count` (6 vs 8 cenas) reapareceu na 4.1 sob carga; corrigida lendo o estilo do DOM no clique.

## 12. Correções realizadas

- Validador de release ignora `alembic_version` na comparação de dados.
- Teste de produção usa contrato completo.
- `SceneWorkshop` determinístico.
- Versão elevada para `0.4.0-rc1` no backend e no frontend.

## 13. Pendências

- **Imagens Docker:** daemon local indisponível; nenhuma imagem construída ou tagueada.
- **Restore PostgreSQL representativo:** não executado; apenas SQLite.
- **Compatibilidade 0.3.1↔013:** não executada com a release antiga real.
- **Aceite humano** das amostras audiovisuais.
- **Credenciais/apps oficiais** (Meta, TikTok, YouTube, X, Veo/Runway).
- **Autorização de mudança**, janela e RPO/RTO.

## 14. Riscos

- Sem imagens construídas, o candidato não está pronto para deploy imutável.
- Ensaio SQLite não cobre FKs/roles/grants de PostgreSQL.
- Rollback de código após 013 depende de compatibilidade não comprovada.
- Riscos de infraestrutura compartilhada seguem abertos (SG 10051, IAM root, swap alto, backups antigos).

## 15. Critérios de aceite

| Critério | Situação |
|---|---|
| Validação técnica completa | **PASS (escopo local)** |
| Segurança | **PASS** — 7 testes + revisão |
| Banco/migrations | **PASS** — 005→013 sem perda |
| Backup/restore | **PASS sintético** |
| Release candidate identificado | **PASS** — 0.4.0-rc1 |
| Imagens imutáveis | **FAIL** — não construídas |
| Restore representativo | **FAIL** — não executado |
| Deploy | **NÃO AUTORIZADO** |

## 16. Próximos passos

1. Construir e taguear as três imagens em ambiente com Docker.
2. Executar backup/restore PostgreSQL representativo e compatibilidade 0.3.1↔013.
3. Colher aceite humano das amostras.
4. Preparar change set com digests, janela e RTO/RPO.
5. Solicitar autorização específica — sem ela, nenhum deploy.
