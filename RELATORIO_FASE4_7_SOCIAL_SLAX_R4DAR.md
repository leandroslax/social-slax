# Social SLAX / R4DAR — Fase 4.7

**08/11/2026 · America/Sao_Paulo · Instagram Viral Intelligence (mock) e republicação multiplataforma**
**Produção: 0.3.1 / schema 005 — intacta. Candidato: 0.4.1-rc1 / schema 016.**
**Parecer: fluxo completo demonstrado em ambiente isolado com dados MOCK; nenhuma varredura ao vivo, publicação ou custo.**

## 1. Resumo executivo

A fase entregou o **Radar de Virais** com cadastro manual e dataset MOCK, **Viral Score** de 0 a 100 com sete componentes, confiança e “Dados insuficientes”, **ranking de áudios/temas da amostra**, **recomendações para cinco plataformas**, **registro de direitos com validade e plataformas** e **fila de republicação simulada** com aprovação humana obrigatória.

O critério de aceite foi demonstrado ponta a ponta em ambiente isolado: cadastro → análise → score → áudio/tema → recomendação → checagem de direitos → aprovação → fila. Nada foi publicado e a produção permanece em 0.3.1.

## 2. Funcionalidades implementadas

| Recurso | Comportamento |
|---|---|
| Candidatos | URL, autor, legenda, hashtags, áudio, tema, origem e timestamp |
| Deduplicação | URL única; reenvio devolve o mesmo candidato |
| Dataset MOCK | 3 candidatos identificados como MOCK, incluindo um sem métricas |
| Observações | Série temporal de views/likes/comments/shares por candidato |
| Viral Score | 7 componentes, pesos configuráveis, explicação e confiança |
| Dados insuficientes | Confiança < 0,5 → banda `insufficient_data` |
| Áudios | Ranking **da amostra**, com ocorrências, temas e links; aviso de que não é ranking global |
| Temas | Agregação por tema |
| Recomendações | Instagram, TikTok, YouTube, Facebook e X; formato, duração, título, legenda, hashtags |
| Direitos | Titular, autorizante, licença, evidência, validade, plataformas, uso comercial e edição |
| Bloqueio | Aprovar sem autorização válida → 409; fila exige aprovação |
| Conteúdo próprio | Dispensa autorização de terceiros |
| Painel | Seção “Radar de virais (MOCK)” com score, origem, modo, áudio e recomendações |

## 2.1 Deploy em produção (autorizado em 08/11/2026)

- Produção atualizada de **0.3.1/schema 005** para **0.4.2-rc1/schema 016**.
- Backup pré-deploy: `slax-social-20261108T054047Z.dump` (sha256 `c3f9592…`), dados 1/173/162/79.
- Build na EC2: api `8784aee1…`, studio `9b222258…`, web `0b745101…`.
- Validação isolada: restore 005 → migrate 016 → contagens idênticas → 60 tabelas → `alembic check` limpo.
- Troca com `compose.yaml` versionado (`pre47-20261108T054841Z`); 8/8 containers healthy; site público 200; sem erros nos logs.
- Rollback documentado em [docs/deploy/2026-11-08_FASE4_7.md](docs/deploy/2026-11-08_FASE4_7.md).

## 3. Fontes e APIs realmente disponíveis

- **Nenhuma chamada à API do Instagram/Meta** foi feita. Não há credenciais nem app revisado.
- Fontes reais usadas: apenas o que já existe no projeto (radar RSS para notícias) — não para virais.
- O adaptador oficial ainda **não existe**; o módulo trabalha com cadastro manual e dataset MOCK.

## 4. Limitações da API Instagram (documentadas)

- Sem acesso a Explore, ranking global de Reels ou ranking de áudios.
- Métricas de terceiros dependem de permissões e do tipo de conta; insights completos só para contas próprias/autorizadas.
- Busca por hashtag é limitada e não representa tendência nacional.
- Áudio/música associada só quando exposta legalmente pela API.
- Proibido scraping, cookies de sessão, engenharia reversa ou contorno de restrições.
- O módulo não afirma tendência global: tudo é “na amostra observada”.

## 5. Resultados dos testes

| Execução | Resultado |
|---|---|
| Pytest completo | **410 passed · 2 skipped (`ffmpeg` local) · 0 failed** |
| Novos testes 4.7 | **12** (`tests/test_viral47.py`) |
| Playwright | **9/9** |
| Migração 016 | aplicada, `alembic check` sem drift |

Cobrem: seed MOCK, score completo, score insuficiente, deduplicação, recomendações nas 5 redes, bloqueio sem direitos, autorização válida, direitos expirados, conteúdo próprio, ranking de áudio, RBAC e fila sem aprovação.

## 6. Capturas

- [desktop](docs/phase47/viral-desktop.png)
- [mobile](docs/phase47/viral-mobile.png)

## 7. MOCK versus REAL

| Item | Estado |
|---|---|
| Descoberta de Reels | **MOCK/manual** |
| Métricas | **MOCK** (observações sintéticas) |
| Áudio/tema | **MOCK** |
| Viral Score | **Real sobre dados mock** (matemática real, entrada simulada) |
| Direitos | Registro real no banco; evidências sintéticas |
| Recomendações | **Simuladas** (`integration: mock`) |
| Aprovação/fila | Reais no sistema, sem publicação |
| Publicação | **Desabilitada** |

## 8. Consumo de CPU/RAM/disco

- Execução local; nenhum container ou modelo carregado.
- pytest ~57 s; Playwright ~49 s.
- Migração 016 adiciona 4 tabelas (total **60**, sendo 59 de aplicação + Alembic).
- Nenhum recurso da EC2 foi usado nesta fase.

## 9. Custos

- APIs pagas: **0**.
- Qwen: **0** inferências (heurísticas locais em Python).
- Publicações: **0**.
- **US$ 0,00**.

## 10. Migrações e segurança

- Migração **016_viral47_intelligence**, aditiva: `viral_candidates`, `viral_observations`, `viral_rights`, `viral_recommendations`.
- `downgrade` bloqueado.
- RBAC: leitura admin/editor; seed, análise, direitos, aprovação e fila apenas admin.
- Auditoria: `viral.candidate_added`, `viral.analyzed`, `viral.rights_*`, `viral.recommendations_built`, `viral.recommendation_approved/queued`.
- Nenhum segredo novo; nenhuma credencial solicitada.

## 11. Pendências e riscos

**Pendências:**
- Integração oficial Meta (app revisado, permissões, transporte e limites reais).
- Coleta automática de métricas e áudio legalmente expostos.
- Extração/estudo de áudio protegido (exige licença).
- Score de risco de desinformação/conteúdo sensível (não implementado; hoje há apenas direitos).
- Calibração de pesos com resultados reais e aprendizado contínuo.
- Integração com o Studio (gerar roteiro a partir do tema) — hoje é manual.
- Aprovação em lote e histórico de republicações no painel.

**Riscos:**
- Métricas mock podem gerar expectativa incorreta; a UI marca MOCK, mas o score parece “real”.
- Pesos heurísticos não calibrados podem ranquear mal.
- Direitos registrados manualmente dependem de validação humana real.
- Sem API oficial, não há como provar tendência nacional.

## 12. Próxima fase recomendada

**Fase 4.8 — Conexão oficial e calibração:**
1. app Meta revisado + permissões mínimas + transporte real somente leitura;
2. ingestão real de métricas e áudios legalmente disponíveis;
3. calibração do Viral Score com resultados reais;
4. score de risco editorial (desinformação/sensível) e integração com Studio;
5. aprovação e fila com histórico completo;
6. só depois: publicação real, com autorização específica.

---

## Critério de aceite — demonstração

| Etapa | Evidência |
|---|---|
| Descoberta/cadastro de Reel | `POST /candidates` + dataset MOCK |
| Análise de tendência | `POST /candidates/{id}/analyze` |
| Viral Score | 7 componentes, confiança e banda |
| Áudio/tema | `GET /audios` e `/themes` |
| Recomendação de plataformas | 5 destinos por candidato |
| Checagem de direitos | aprovação bloqueada (409) sem autorização |
| Aprovação humana | `POST /recommendations/{id}/approve` (admin) |
| Fila simulada | `POST /recommendations/{id}/queue` |

**Classificação:** implementado e testado (score, direitos, recomendações, fila); implementado com mock (descoberta, métricas, áudio); pendente de credenciais (API Meta); pendente de autorização (publicação real); não implementado (risco de desinformação, aprendizado contínuo, integração automática com Studio).
