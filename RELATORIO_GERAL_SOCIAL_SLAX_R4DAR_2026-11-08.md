# Social SLAX / R4DAR — Relatório geral

**Data:** 08/11/2026 · **Horário:** 02:55 America/Sao_Paulo (05:55 UTC)
**Produção:** `https://social.slax.com.br` — **0.4.2-rc1 / schema 016** · 8/8 containers healthy
**Custo acumulado de APIs pagas:** **US$ 0,00**

---

## 1. O que é o projeto

O **Social SLAX / R4DAR** é uma central editorial que transforma notícias e tendências em vídeos verticais, com revisão humana antes de publicar. O fluxo cobre:

**radar de notícias → pauta → roteiro → vídeo → QC → aprovação humana → publicação (simulada) em Instagram/YouTube.**

A produção roda na AWS EC2 `i-0dce308878f46f79d` (m6i.2xlarge, us-east-1), atrás de `social.slax.com.br`, com PostgreSQL 17, Redis, FastAPI, Celery, React 19 e FFmpeg.

---

## 2. Linha do tempo das fases

| Fase | Entrega principal | Estado |
|---|---|---|
| **4.0** | Conexões sociais simuladas (Instagram/Facebook), cofre de credenciais, publicações mock | concluída |
| **4.1** | Pipeline editorial de 17 etapas (pauta → publicação) | concluída |
| **4.2** | Studio de mídia, uploads privados e prévias | concluída |
| **4.3** | Video API com provedores simulados e bloqueio de provedor real sem autorização | concluída |
| **4.4** | Revisão, custo estimado/real e teto de gasto | concluída |
| **4.5** | Templates locais (`fast_news`, `curiosity`, `trend_summary`) e render FFmpeg | concluída |
| **4.6** | **3 MP4 reais com QC**, módulo YouTube simulado, painel e docs | concluída |
| **4.7** | **Radar de Virais**, Viral Score, direitos, recomendações multiplataforma e fila | concluída |
| **Deploy** | Produção atualizada de 0.3.1/005 para **0.4.2-rc1/016** | concluído em 08/11 |

Marcos anteriores relevantes: correção de dependência de relógio nos testes (3.8), renderizador com `espeak-ng` e design `news38-v1`, e o conserto do payload React no Scene Workshop (`onInput` + refs).

---

## 3. Fase 4.6 — vídeos reais

Três MP4 verticais gerados no container `slax-social-studio`, com narração pt-BR, legendas, QC de tela preta e *pacing* validado:

| Vídeo | Duração | Tamanho | SHA-256 |
|---|---:|---:|---|
| `R4DAR_fast_news.mp4` | ~25 s | 1,4 MB | `61635e25…` |
| `R4DAR_curiosity.mp4` | ~25 s | 1,6 MB | `3f571956…` |
| `R4DAR_trend_summary.mp4` | ~25 s | 2,1 MB | `4aa77fc5…` |

Além deles, a **notícia real do Enem 2026** (Agência Brasil, 07/11/2026) virou dois vídeos:

| Vídeo | Formato | Duração | SHA-256 |
|---|---|---:|---|
| `R4DAR_enem2026.mp4` | 1080×1920 | 25,01 s | `aa2ed6b3…` |
| `R4DAR_enem2026_story.mp4` | 1080×1920 | 34,02 s | `9def3780…` |

O segundo é o **storytelling**: fundo em gradiente animado, grão de filme, vinheta, tipografia cinética, quatro cenas (gancho → expectativa → contexto → fechamento prático), trilha sintética e crédito à fonte. Nenhuma mídia de terceiros foi usada.

O módulo **YouTube** ficou simulado (OAuth mock, quota 1.600/unidade, envio mock) — sem credenciais reais.

---

## 4. Identidade visual — vídeos de apresentação

Criados a partir da logo enviada (globo + fones + alvo), com **fundo vermelho #D80200** amostrado do próprio arquivo, logo recortada por chroma-key (só o símbolo branco aparece) e ícones oficiais de YouTube/Instagram em branco.

| Vídeo | Formato | Duração | Tamanho | SHA-256 |
|---|---|---:|---:|---|
| `R4DAR_apresentacao_vertical.mp4` | 1080×1920 | 15 s | 938 KB | `387b857d…` |
| `R4DAR_apresentacao_horizontal.mp4` | 1920×1080 | 15 s | 919 KB | `f26cd788…` |

Conteúdo: logo → “R4DAR” → “Notícias em vídeo” → ícones + **@r4darbrasil** (YouTube) e **@r4dar.com.br** (Instagram) → “Siga a R4DAR”. Música original sintetizada, normalizada em −16 LUFS. Efeitos: vinheta suave, grão, brilho e entrada em fade/zoom.

Os arquivos estão em `~/Downloads/` no Mac e os scripts em [scripts/render_story.py](scripts/render_story.py) e [scripts/render_brand.py](scripts/render_brand.py).

---

## 5. Fase 4.7 — Radar de Virais

### Backend (`backend/app/viral47`)
- **Candidatos** com URL única, autor, legenda, hashtags, áudio, tema, origem e timestamp (deduplicação por URL).
- **Observações** de views/likes/comentários/compartilhamentos ao longo do tempo.
- **Viral Score 0–100** com sete componentes e pesos configuráveis: crescimento 25 · engajamento 20 · debate 15 · adaptação 15 · novidade 10 · curiosidade 10 · audiência 5.
- **Confiança** e explicação por componente; confiança < 0,5 → **“Dados insuficientes”**.
- Faixas: 85–100 máxima · 70–84 alta · 50–69 monitoramento · 0–49 baixa.
- **Áudios e temas**: ranking **da amostra**, com aviso explícito de que não é ranking global.
- **Recomendações** para Instagram, TikTok, YouTube Shorts, Facebook e X, com formato, duração, título, legenda, hashtags e status `mock`.
- **Direitos**: titular, autorizante, licença, evidência, validade, plataformas, uso comercial e edição; estados pendente/autorizado/recusado/revogado.
- **Bloqueios reais**: aprovar sem autorização válida → **409**; fila exige aprovação; conteúdo próprio dispensa terceiros.

### Painel
Seção **“Radar de virais (MOCK)”** com dataset de demonstração, score, confiança, origem, modo, áudio e cards por plataforma. Botões de análise, recomendação, registro de autorização, aprovação e fila. Nada publica de verdade.

Capturas: [desktop](docs/phase47/viral-desktop.png) · [mobile](docs/phase47/viral-mobile.png).

---

## 6. Testes e qualidade

| Execução | Resultado |
|---|---|
| Pytest (backend) | **410 passed · 2 skipped · 0 failed · 66,29 s** |
| Funções de teste | ~305 (com parametrização) |
| Playwright (frontend) | **9/9 · 49,3 s** |
| Migrações | 16 revisões (001 → 016) |
| Tabelas | **60** (59 de aplicação + Alembic) |

Cobrem: autenticação, radar, pauta, aprovação, render, custos, social, YouTube, radar de virais (seed, score, dados insuficientes, deduplicação, direitos, expiração, RBAC, fila) e regressão visual desktop/mobile.

---

## 7. Deploy em produção

**Autorizado explicitamente** e executado em 08/11/2026.

| Item | Valor |
|---|---|
| Versão anterior | 0.3.1 / schema 005 / 22 tabelas |
| Versão atual | **0.4.2-rc1 / schema 016** |
| Backup pré-deploy | `slax-social-20261108T054047Z.dump` · 152.386 B · sha256 `c3f9592…` |
| Dados preservados | 1 usuário · 173 artigos · 162 tendências · 79 eventos de auditoria |
| Imagens | api `8784aee1…` · studio `9b222258…` · web `0b745101…` |
| Validação isolada | restore 005 → migrate 016 → contagens idênticas → 60 tabelas → `alembic check` limpo |
| `compose.yaml` | backup `compose.yaml.pre47-20261108T054841Z` |
| Saúde pós-deploy | **8/8 healthy**, `live`/`ready` 200, site 200 em 0,16 s |
| Logs | sem erros |

O bundle público contém o texto **“Radar de virais (MOCK)”**, confirmando que o painel foi realmente publicado.

Rollback documentado em [docs/deploy/2026-11-08_FASE4_7.md](docs/deploy/2026-11-08_FASE4_7.md).

---

## 8. Estado atual

**Produção**
- `https://social.slax.com.br` → 200, versão 0.4.2-rc1.
- Radar, YouTube e Video API disponíveis; rotas exigem sessão.
- Instagram e YouTube continuam **MOCK**: sem credenciais reais, nada é coletado ou publicado.
- Backup, compose anterior e imagens 0.3.1 preservados para rollback.

**Máquina local**
- Ambiente de teste em `http://127.0.0.1:5173` (API 18120), banco temporário, dataset MOCK.
- Vídeos e imagens finais em `~/Downloads/`.

---

## 9. Limitações e pendências

| Pendência | Impacto |
|---|---|
| Credenciais Meta/Instagram | Sem coleta real, sem métricas reais, sem áudio real |
| Credenciais YouTube | Envio permanece mock |
| Aceite humano dos vídeos 4.6/4.7 | Nada foi publicado nas redes |
| Vídeo generativo neural (Kling/Runway) | Não contratado; o que existe é motion graphics em FFmpeg |
| Calibração do Viral Score | Pesos são hipóteses iniciais |
| Score de desinformação/conteúdo sensível | Não implementado |
| Integração automática com o Studio | Hoje é manual |
| Voz pt-BR | `espeak-ng` é funcional, mas robótica |
| App Meta revisado | Requisito para qualquer conexão real |

---

## 10. Riscos

1. **Métricas mock podem ser confundidas com dados reais** — a UI marca MOCK, mas o score parece real.
2. **Schema 016 × código 0.3.1** — rollback de código mantém o banco em 016; migrações são aditivas, mas o caminho seguro é restore do dump.
3. **Sem varredura oficial**, não há como afirmar tendência nacional.
4. **Direitos registrados manualmente** dependem de validação humana verdadeira.
5. **Sem aceite editorial**, publicar os vídeos seria prematuro.

---

## 11. Próxima fase recomendada — 4.8

1. App Meta revisado + permissões mínimas + leitura real de métricas.
2. Ingestão real de áudios legalmente disponíveis.
3. Calibração do Viral Score com resultados reais.
4. Score de risco editorial e integração com o Studio.
5. Histórico completo de republicações e aprovação em lote.
6. Publicação real somente após aceite humano e autorização específica.

---

## 12. Índice de artefatos

**Relatórios e docs**
- [Relatório Fase 4.7](RELATORIO_FASE4_7_SOCIAL_SLAX_R4DAR.md)
- [Arquitetura do Radar](docs/phase47/ARCHITECTURE.md)
- [Evidências 4.7](docs/phase47/README.md)
- [Deploy 4.7](docs/deploy/2026-11-08_FASE4_7.md)
- [Execução 4.7](docs/execucao/2026-11-08_FASE4_7.md)
- [Relatório Fase 4.6](RELATORIO_FASE4_6_SOCIAL_SLAX_R4DAR.md)
- [Docs de render/QC](docs/phase46/RENDER_AND_QC.md) · [YouTube](docs/phase46/YOUTUBE_OAUTH.md)

**Código**
- `backend/app/viral47/` — radar, score, direitos, recomendações
- `backend/app/youtube/` — OAuth/upload mock
- `backend/app/production35/` — render e design
- `frontend/src/ViralRadar.tsx` · `frontend/src/YouTubePanel.tsx`
- `scripts/render_story.py` · `scripts/render_brand.py`

**Evidências visuais**
- [Radar desktop](docs/phase47/viral-desktop.png) · [Radar mobile](docs/phase47/viral-mobile.png)

**Vídeos (Mac)**
- `~/Downloads/R4DAR_fast_news.mp4`
- `~/Downloads/R4DAR_curiosity.mp4`
- `~/Downloads/R4DAR_trend_summary.mp4`
- `~/Downloads/R4DAR_enem2026.mp4`
- `~/Downloads/R4DAR_enem2026_story.mp4`
- `~/Downloads/R4DAR_apresentacao_vertical.mp4`
- `~/Downloads/R4DAR_apresentacao_horizontal.mp4`

**Logs e auditoria**
- `private/ec2-audit/` (parâmetros e transcrições do deploy)
- `/opt/slax-social/private/deploy/phase47` (fonte usada no build)

---

## 13. Conclusão

O projeto chegou a um estado **operacional em produção**: radar de notícias, studio, render real de vídeos, aprovação humana, módulos sociais simulados e o novo Radar de Virais. A produção foi atualizada com backup, validação isolada, health checks e rollback documentado, sem perda de dados.

O que falta para a operação real é **credencial e aceite humano** — não arquitetura. O próximo passo com maior retorno é a conexão oficial Meta/YouTube e a calibração do score com dados verdadeiros.
