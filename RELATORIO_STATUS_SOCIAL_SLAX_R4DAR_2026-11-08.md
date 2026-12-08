# Social SLAX / R4DAR — Relatório de status

**Data:** 08/11/2026 · **Hora:** 17:15 America/Sao_Paulo (20:15 UTC)
**Produção:** `https://social.slax.com.br` — **0.4.3-rc2 / schema 017** · **8/8 serviços healthy** · site 200
**Custo de APIs pagas:** **US$ 0,00**

---

## 1. Sumário executivo

O R4DAR saiu de um protótipo editorial para uma **central em produção** com:

- radar de notícias e tendências;
- roteiro e render real de vídeos verticais;
- aprovação humana antes de publicar;
- **Radar de Virais** com score e governança de direitos;
- **Recompartilhamento inteligente** de vídeos com identidade R4DAR;
- módulos de Instagram/YouTube prontos, ainda em modo **MOCK** por falta de credenciais.

A produção foi atualizada duas vezes nesta data (4.7 e 4.8), com backup, validação isolada, health checks e rollback documentado. Houve **um incidente de ~13 minutos** na primeira tentativa da 4.8, já corrigido e registrado.

---

## 2. Estado atual (verificado agora)

| Item | Valor |
|---|---|
| Versão | **0.4.3-rc2** |
| Schema | **017_reshare48_pipeline** |
| Tabelas | **62** |
| Serviços | **8/8 healthy** |
| Site | 200 em ~0,16 s |
| API `live`/`ready` | 200 / 200 |
| Dados | 1 usuário · 186 artigos · 175 tendências · 83 eventos de auditoria |
| Disco | 57% (125 GB livres) |
| Custo | US$ 0,00 |

Serviços: api, worker, scheduler, qwen-bridge, video-worker (studio), web, db, redis.

---

## 3. Linha do tempo

| Fase | Entrega | Estado |
|---|---|---|
| 4.0 | Conexões sociais mock, cofre de credenciais, publicações simuladas | concluída |
| 4.1 | Pipeline editorial de 17 etapas | concluída |
| 4.2 | Studio de mídia e prévias | concluída |
| 4.3 | Video API com provedores simulados e bloqueio de gasto real | concluída |
| 4.4 | Revisão, custo estimado/real e teto | concluída |
| 4.5 | Templates locais e render FFmpeg | concluída |
| 4.6 | **3 MP4 reais com QC** e YouTube simulado | concluída |
| 4.7 | **Radar de Virais**, score, direitos, recomendações | concluída + deploy |
| 4.8 | **Recompartilhamento** com identidade R4DAR | concluída + deploy |

Marcos técnicos: correção de dependência de relógio nos testes, design `news38-v1`, `espeak-ng` no studio, correção do payload React (`onInput` + refs) e endurecimento do CSRF para upload multipart.

---

## 4. Vídeos entregues

### 4.6 — notícias e templates
| Arquivo (em `~/Downloads`) | Duração | Tamanho | SHA-256 |
|---|---:|---:|---|
| `R4DAR_fast_news.mp4` | ~25 s | 1,4 MB | `61635e25…` |
| `R4DAR_curiosity.mp4` | ~25 s | 1,6 MB | `3f571956…` |
| `R4DAR_trend_summary.mp4` | ~25 s | 2,1 MB | `4aa77fc5…` |
| `R4DAR_enem2026.mp4` | 25,01 s | 1,9 MB | `aa2ed6b3…` |
| `R4DAR_enem2026_story.mp4` | 34,02 s | 4,8 MB | `9def3780…` |

O `story` é o storytelling com 4 cenas, gradiente animado, grão, vinheta, tipografia cinética e trilha sintética — fonte Agência Brasil, marcada como revisão pendente.

### Identidade visual
| Arquivo | Formato | Duração | SHA-256 |
|---|---|---:|---|
| `R4DAR_apresentacao_vertical.mp4` | 1080×1920 | 15 s | `387b857d…` |
| `R4DAR_apresentacao_horizontal.mp4` | 1920×1080 | 15 s | `f26cd788…` |

Fundo **#D80200** (tom amostrado da logo), símbolo branco por chroma-key, ícones oficiais de YouTube/Instagram, handles **@r4darbrasil** e **@r4dar.com.br**, música original normalizada em −16 LUFS.

---

## 5. Fase 4.7 — Radar de Virais

- Candidatos com URL única, autor, legenda, hashtags, áudio, tema e origem; deduplicação.
- Observações temporais de views/likes/comentários/compartilhamentos.
- **Viral Score 0–100** com 7 componentes e pesos configuráveis (25/20/15/15/10/10/5).
- Confiança por cobertura; **< 0,5 → “Dados insuficientes”**; faixas 85/70/50.
- Ranking de áudios/temas **da amostra**, com aviso explícito.
- Recomendações para Instagram, TikTok, YouTube, Facebook e X.
- Direitos com titular, autorizante, licença, evidência, validade e plataformas.
- **Bloqueios reais**: aprovar sem autorização → 409; fila exige aprovação.
- Painel “Radar de virais (MOCK)” com dataset, score e cards por plataforma.

Painel: [desktop](docs/phase47/viral-desktop.png) · [mobile](docs/phase47/viral-mobile.png).

---

## 6. Fase 4.8 — Recompartilhamento

- Upload local (até 200 MB) com SHA-256; URL **bloqueada** (`url_import_not_permitted`).
- Classificação: próprio, licenciado, autorizado, terceiros sem autorização.
- Adaptação automática **9:16 1080×1920** com FFmpeg (crop/zoom sem distorção).
- Marca R4DAR com posição, tamanho e transparência configuráveis.
- Templates Reels, Shorts, TikTok e Facebook; cabeçalho, rodapé, legenda e crédito.
- Prévia de 6 s (540×960) antes da aprovação.
- IA editorial local: título, descrição, hashtags, 3 cortes e avisos de verificação.
- Aprovação humana obrigatória; exportação simulada (`published: false`).
- Fila assíncrona `slax-video` em produção; render simulado quando não há FFmpeg.
- Histórico, auditoria e tratamento de falhas.

Painel: [desktop](docs/phase48/reshare-desktop.png) · [mobile](docs/phase48/reshare-mobile.png).
Render real validado no worker: **1080×1920 · 15,01 s · 705.372 B**.

---

## 7. Deploys e incidente

### 4.7 — 0.3.1/005 → 0.4.2-rc1/016
Backup `c3f9592…` · validação isolada 005→016 · 8/8 healthy · sem incidentes.

### 4.8 — 0.4.2-rc1/016 → 0.4.3-rc2/017
Backup `518fe8c5…` (258.791 B) · validação 016→017 com contagens idênticas · 62 tabelas.

**Incidente:** a rc1 não tinha `python-multipart` (o Dockerfile usa `requirements.lock`, e a dependência entrou só no `requirements.txt`). A API ficou unhealthy e o site caiu por ~13 min. O rollback automático também falhou porque o `migrate` 0.4.2 não reconhece a revisão 017.
**Contenção:** api/web/worker/scheduler em 0.4.2 com `--no-deps`; site voltou.
**Correção:** dependência no lock, imagens **rc2**, troca com rollback automático e verificação de `live` antes de concluir.

Detalhes: [INCIDENT.md](docs/phase48/INCIDENT.md) · [Deploy 4.8](docs/deploy/2026-11-08_FASE4_8.md) · [Deploy 4.7](docs/deploy/2026-11-08_FASE4_7.md).

---

## 8. Qualidade

| Execução | Resultado |
|---|---|
| Pytest | **423 passed · 2 skipped · 0 failed · 108,03 s** |
| Playwright | **10/10 · 1,1 min** |
| Migrações | 001 → **017** |
| Tabelas | 62 |
| `alembic check` | sem drift |

Cobrem autenticação, pauta, aprovação, render, custos, social, YouTube, Radar de Virais (score, direitos, expiração, RBAC, fila) e Recompartilhamento (importação, direitos, configuração, prévia, aprovação, exportação).

---

## 9. Segurança e governança

- Sessões por cookie, CSRF com `Origin` + `X-Slax-Request`; exceção restrita ao multipart da importação.
- RBAC: leitura admin/editor; aprovação/exportação/seed apenas admin.
- Auditoria de importação, análise, direitos, aprovação, exportação, deploy e fila.
- Cofre de credenciais (Fernet/MultiFernet); nenhum segredo exposto.
- Nenhuma publicação externa: todos os módulos sociais/YouTube seguem **MOCK**.
- Produção preservada com backup e `compose.yaml` versionado a cada deploy.

---

## 10. Custos

| Item | Custo |
|---|---|
| APIs pagas | US$ 0 |
| Qwen | US$ 0 (heurísticas locais) |
| Render | local na EC2 |
| Publicações | 0 |
| **Total** | **US$ 0,00** |

---

## 11. Limitações e pendências

| Pendência | Impacto |
|---|---|
| Credenciais Meta/Instagram | Sem coleta real, métricas e áudio reais |
| Credenciais YouTube | Envio permanece mock |
| Aceite humano dos vídeos | Nada publicado nas redes |
| Vídeo generativo neural | Não contratado; há motion graphics em FFmpeg |
| Transcrição local | Cortes/legendas são heurísticos |
| Importação por URL | Bloqueada até autorização técnica e de direitos |
| Remoção de banners de terceiros | Exige direito de edição e trabalho manual |
| Score de desinformação | Não implementado |
| Calibração de pesos | Pesos ainda são hipóteses |
| Publicação real | Exige credenciais + aprovação |

---

## 12. Riscos

1. Métricas mock podem ser confundidas com dados reais (UI marca MOCK, mas o score parece real).
2. Rollback de código com schema mais novo exige `--no-deps`; senão o `migrate` antigo falha.
3. Sem API oficial, não há como afirmar tendência nacional.
4. Direitos registrados manualmente dependem de validação humana verdadeira.
5. Deploy em produção exige janela e monitoramento nos primeiros minutos.

---

## 13. Próximos passos recomendados

1. **4.9 — Publicação oficial:** app Meta revisado, OAuth real, métricas e envio YouTube.
2. Transcrição local (Whisper) para cortes e legendas de verdade.
3. Calibração do Viral Score com resultados reais e aprendizado contínuo.
4. Score de risco editorial (desinformação/conteúdo sensível).
5. Agendamento e histórico completo de republicações.
6. Aceite humano dos 7 vídeos e publicação assistida.

---

## 14. Índice de artefatos

**Relatórios**
- [Relatório geral (4.7)](RELATORIO_GERAL_SOCIAL_SLAX_R4DAR_2026-11-08.md)
- [Relatório 4.7](RELATORIO_FASE4_7_SOCIAL_SLAX_R4DAR.md)
- [Relatório 4.8](RELATORIO_FASE4_8_SOCIAL_SLAX_R4DAR.md)
- [Incidente 4.8](docs/phase48/INCIDENT.md)

**Arquitetura e evidências**
- [Radar de Virais](docs/phase47/ARCHITECTURE.md) · [Recompartilhamento](docs/phase48/ARCHITECTURE.md)
- [Deploy 4.7](docs/deploy/2026-11-08_FASE4_7.md) · [Deploy 4.8](docs/deploy/2026-11-08_FASE4_8.md)
- [Execução 4.7](docs/execucao/2026-11-08_FASE4_7.md) · [Execução 4.8](docs/execucao/2026-11-08_FASE4_8.md)

**Código**
- `backend/app/viral47/` · `backend/app/reshare48/`
- `backend/app/production35/` · `backend/app/youtube/`
- `frontend/src/ViralRadar.tsx` · `frontend/src/ResharePanel.tsx`
- `scripts/render_story.py` · `scripts/render_brand.py`

**Vídeos** (em `~/Downloads`)
- `R4DAR_fast_news.mp4` · `R4DAR_curiosity.mp4` · `R4DAR_trend_summary.mp4`
- `R4DAR_enem2026.mp4` · `R4DAR_enem2026_story.mp4`
- `R4DAR_apresentacao_vertical.mp4` · `R4DAR_apresentacao_horizontal.mp4`

---

## 15. Conclusão

O R4DAR está **operacional em produção**, com o fluxo editorial completo e dois módulos novos de inteligência (virais e recompartilhamento). A atualização foi feita com backup, validação isolada e rollback documentado — e o incidente da primeira tentativa foi contido e corrigido no mesmo dia.

O que separa o sistema da operação real é **credencial oficial e aceite humano**, não arquitetura. A próxima fase com maior retorno é a conexão Meta/YouTube com publicação assistida.
