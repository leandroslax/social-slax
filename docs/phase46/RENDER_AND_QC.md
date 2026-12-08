# Fase 4.6 — Render real e controle de qualidade

Renderização executada na **imagem `slax-social-studio:0.4.1-rc1`**, em container isolado, **sem rede**, com diretório próprio em `/opt/slax-social/private/development/phase46/`. TTS local `espeak-ng` (pt-BR), FFmpeg da imagem, nenhuma API externa.

## Arquivos reais

| Template | Arquivo (EC2) | Bytes | Duração | Resolução | Codecs | SHA-256 |
|---|---|---:|---:|---|---|---|
| Notícia rápida | `.../phase46/videos/fast_news.mp4` | 1.448.611 | 15,010 s | 1080×1920 | H.264 / AAC 48 kHz | `61635e25a6a07d0255c80bb791858013e42038a1a47995ac09129097d02e4b57` |
| Curiosidade | `.../phase46/videos/curiosity.mp4` | 1.666.457 | 20,006 s | 1080×1920 | H.264 / AAC 48 kHz | `3f5719563da50adc036ac30b64aad4f1de49c60978afbd9f153ecbceff7e5051` |
| Resumo de tendência | `.../phase46/videos/trend_summary.mp4` | 2.164.323 | 30,007 s | 1080×1920 | H.264 / AAC 48 kHz | `4aa77fc5511f403cd8b7544f6ad550237d8e646ea2c03b1ce6f5318e4d18e540` |

Caminho base: `/opt/slax-social/private/development/phase46/videos/`

## QC automático

| Verificação | fast_news | curiosity | trend_summary |
|---|---|---|---|
| Arquivo existe | ✅ | ✅ | ✅ |
| Duração ≥ 15 s | 15,01 s | 20,01 s | 30,01 s |
| 1080×1920 | ✅ | ✅ | ✅ |
| H.264 | ✅ | ✅ | ✅ |
| AAC 48 kHz estéreo | ✅ | ✅ | ✅ |
| Decode integral | ✅ | ✅ | ✅ |
| Legendas SRT/ASS | geradas | geradas | geradas |
| Telas pretas (≥0,5 s) | **0** | **0** | **0** |
| Fala medida | 18,56 s | 22,57 s | 33,02 s |
| Fator de tempo | 1,24 | 1,13 | 1,10 |

Limites: o QC é técnico; **legibilidade, ritmo e estética dependem de aceite humano**. Não houve geração neural local nem mídia de terceiros.
