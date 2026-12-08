# Social SLAX / R4DAR — Fase 4.6

**07/11/2026 · America/Sao_Paulo · vídeos reais, piloto editorial e YouTube**
**Produção: 0.3.1 / schema 005 — intacta. Candidato: 0.4.1-rc1 / schema 015.**
**Parecer: três vídeos reais renderizados e aprovados no QC técnico; YouTube simulado; publicação e conexão real seguem bloqueadas por credenciais. Nenhum deploy, nenhuma publicação e US$ 0 de custo.**

## 1. Resumo executivo

A fase entregou o que faltava para o piloto: **três MP4 reais**, um para cada template, renderizados na imagem Studio em container isolado e sem rede, todos em 1080×1920/H.264/AAC com duração de 15, 20 e 30 segundos e **zero telas pretas**. Também foi criado o módulo **YouTube** (OAuth mock, cofre, quota, upload simulado e auditoria), o painel “R4DAR / YouTube” e a documentação de configuração no Google Cloud.

No caminho, foi corrigido um **bug real de formulário**: os selects usavam `onChange` e, sob automação, o evento era perdido — o plano saía com 6 cenas em vez de 8. A migração para `onInput` estabilizou a interface.

## 2. Implementações concluídas

| Item | Estado |
|---|---|
| Render dos 3 templates | **3 MP4 reais** na imagem Studio |
| QC automático | ffprobe + blackdetect + hashes |
| Módulo YouTube | OAuth mock, cofre, quota, upload simulado, auditoria |
| Painel YouTube | conexão, preparo, envio simulado, histórico |
| Templates locais | `fast_news`, `curiosity`, `trend_summary` |
| Documentação OAuth | Google Cloud passo a passo |
| Correção de UI | selects migrados para `onInput` |

## 3. Testes executados

| Execução | Resultado |
|---|---|
| Pytest completo | **398 passed · 2 skipped (`ffmpeg` local) · 0 failed · 47,77 s** |
| Playwright | **8/8** |
| Novos backend | 9 (`test_youtube46.py`) |
| QC de vídeo | 3/3 aprovados |
| Migração 015 | aplicada e sem drift |

Os 2 testes ignorados continuam sendo os de FFmpeg no Mac; no ambiente apropriado (imagem Studio) o render real foi executado e validado.

## 4. Resultado do backup

Backup atual da produção permanece válido (Fase 4.5): 152.289 bytes, sha256 `49a8fe93…`, schema 005, 22 tabelas; restore isolado e migração até 014 já validados. Nesta fase nenhum novo backup foi necessário e **nenhum backup anterior foi removido**.

## 5. Resultado do restore

Não repetido nesta fase. O procedimento e o ensaio de 005→014 estão em `docs/phase45/BACKUP_RESTORE.md`. A migração nova (015) foi validada em SQLite descartável com `alembic check` limpo.

## 6. Estado da segurança

Mantido o da Fase 4.5: portas 22/80/443 públicas; 10051 apenas no IP privado; PostgreSQL/Redis sem porta publicada; containers não-root/read-only/cap-drop; IAM sem chaves root e MFA ativo; logs sem dados sensíveis; pendências (SG 10051, TLS legado, backup externo, systemd) seguem **sem alteração**.

## 7. Estado da geração local de vídeos

| Template | Arquivo | Duração | Bytes | SHA-256 |
|---|---|---:|---:|---|
| `fast_news` | `phase46/videos/fast_news.mp4` | 15,010 s | 1.448.611 | `61635e25…` |
| `curiosity` | `phase46/videos/curiosity.mp4` | 20,006 s | 1.666.457 | `3f571956…` |
| `trend_summary` | `phase46/videos/trend_summary.mp4` | 30,007 s | 2.164.323 | `4aa77fc5…` |

Caminho base na EC2: `/opt/slax-social/private/development/phase46/videos/`.
Todos 1080×1920, H.264/AAC 48 kHz, 24 fps, decode integral, **0 eventos de tela preta**, legendas SRT/ASS geradas, TTS local `espeak-ng`.

## 8. Estado da integração Instagram

Permanece **mock** (Fase 4.0/4.5): sem AppID, sem token real, sem publicação. A interface distingue “Conectado (simulado)” de conexão real.

## 9. Estado do painel web

- Seção **R4DAR / YouTube**: status, canal esperado, indicador MOCK, quota, conectar (simulado), preparar publicação, despachar (simulado), histórico e recibo mock.
- Capturas: `docs/phase46/youtube-desktop.png` e `youtube-mobile.png`.
- Fluxo de Estúdio: correção de eventos estabilizou o planejamento (8 cenas no template dinâmico).

## 10. Consumo de CPU, RAM e disco

| Item | Valor |
|---|---|
| Render (3 vídeos) | ~2 minutos no total, 1 thread por FFmpeg |
| RAM/CPU do host | sem pico relevante; load permaneceu baixo |
| Disco | +≈5 MB de vídeos + frames; imagens já existentes |
| Containers do ensaio | efêmeros, removidos (`--rm`, `--network none`) |
| Produção | 8 serviços healthy em 0.3.1 |

## 11. Custos efetivamente realizados

**US$ 0,00** — nenhuma API paga, nenhuma geração neural, nenhuma publicação. Apenas CPU/disco da EC2 existente.

## 12. Pendências

- **Upload real no YouTube:** app Google Cloud, OAuth, auditoria do projeto, transporte HTTP e upload resumível.
- **Conexão real Instagram:** app Meta aprovado e credenciais.
- **Provedor de vídeo real:** credencial + autorização de gasto (teto US$ 5).
- **Aceite humano** dos três vídeos (qualidade editorial/visual).
- **Cópia externa de backup** e rotina diária.
- **Deploy**: sem autorização.

## 13. Riscos

- Projetos YouTube não auditados podem manter uploads privados; não prometer publicação pública.
- Quota padrão (10.000 unidades/dia; 1.600 por upload) limita a ~6 uploads/dia.
- Vídeos usam TTS local `espeak` — qualidade perceptual inferior a provedores pagos.
- Sem credenciais, todo o fluxo YouTube permanece simulado e não homologado externamente.
- Riscos de infraestrutura da 4.5 permanecem abertos.

## 14. Próxima fase recomendada

**Fase 4.7 — Homologação externa controlada:**
1. aceite humano dos três vídeos (checklist);
2. criar app Google Cloud, conectar o canal R4DAR em modo de teste e enviar **1 vídeo privado** de 15 s;
3. se o app Meta estiver aprovado, testar Instagram em conta de teste;
4. revisar quota/auditoria e preparar o change set de deploy.

---

## Classificação do estado

| Categoria | Itens |
|---|---|
| **Implementado** | render dos 3 templates, QC, módulo YouTube, painel YouTube, guia OAuth, correção de eventos |
| **Testado** | pytest 398, Playwright 8/8, QC 3/3, migração 015 |
| **Simulado** | OAuth/upload YouTube, Instagram, provedores de vídeo |
| **Pendente de credenciais** | Google/YouTube, Meta/Instagram, Veo/Runway |
| **Pendente de autorização** | gasto real, publicação, deploy |
| **Não implementado** | upload real no YouTube, conexão real Instagram, aceite humano, cópia externa de backup |
