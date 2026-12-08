# Social SLAX / R4DAR — Fase 4.8

**08/11/2026 · Sistema inteligente de recompartilhamento de vídeos**
**Candidato: 0.4.3-rc1 / schema 017. Produção: ver seção 8.**
**Custo: US$ 0,00.**

## 1. Resumo executivo

A fase entregou o módulo de **recompartilhamento** com importação local, classificação de direitos, adaptação automática para **9:16 (1080×1920)** com identidade R4DAR, prévia, sugestões editoriais locais, aprovação humana obrigatória, exportação simulada e histórico.

O fluxo do painel — **importar → verificar direitos → analisar → template → editar → visualizar → aprovar → exportar** — foi validado por 13 testes de backend e 1 teste Playwright desktop/mobile.

## 2. Funcionalidades

| Recurso | Comportamento |
|---|---|
| Upload local | multipart, limite de 200 MB, SHA-256, bytes e metadados |
| Importação por URL | **bloqueada** com `url_import_not_permitted` até autorização técnica e de direitos |
| Classificação | próprio, licenciado, autorizado, terceiros sem autorização |
| Direitos | próprio libera; licenciado/autorizado exigem status `confirmed` **e evidência**; terceiros sem autorização sempre bloqueados |
| Marca R4DAR | PNG transparente com posição (4 cantos), tamanho (5–60%) e transparência (0–1) |
| Templates | Reels, Shorts, TikTok e Facebook, com rodapé próprio |
| Edição | corte para 9:16, zoom 1–2×, cabeçalho, rodapé, legenda queimada e crédito à fonte |
| Créditos | autor e URL no rodapé quando habilitado; marca editorial separada da autoria |
| Prévia | vídeo MP4 de 6 s (540×960) antes da aprovação |
| IA editorial | título, descrição, hashtags, 3 cortes sugeridos e avisos de verificação (heurística local) |
| Aprovação | humano, admin, exige render concluído e direitos confirmados |
| Exportação | exige aprovação; marca `exported` e **não publica** |
| Histórico | lista de jobs por fonte, com estado, engine e data |

## 3. Direitos e bloqueios

- `third_party_unauthorized` → aprovação **409** `rights_required_before_approval`.
- `licensed`/`authorized` sem evidência → bloqueado até `PATCH /sources/{id}/rights` com status e evidência.
- `own` → pré-confirmado na importação.
- Exportar sem aprovação → **409** `approval_required_before_export`.
- Nenhuma remoção de marca de terceiros é feita; o crédito é preservado.

## 4. Render

- FFmpeg no **worker** (`slax-video`, imagem studio) em produção; fila assíncrona.
- Sem FFmpeg (ambiente local), render **simulado** e identificado (`engine: simulated-no-ffmpeg`).
- Saída 1080×1920, H.264 CRF 20, áudio AAC 160k preservado, `faststart`.
- Prévia 540×960, 6 s, CRF 27.

## 5. Painel

Seção **“Recompartilhamento inteligente”** dentro de *Upload de vídeos*: formulário de importação, tabela de fontes, template, posição/tamanho/transparência, legenda, botões de gerar versão, analisar, renderizar, aprovar e exportar, player de prévia e histórico.

Capturas: [desktop](docs/phase48/reshare-desktop.png) · [mobile](docs/phase48/reshare-mobile.png).

## 6. Testes

| Execução | Resultado |
|---|---|
| Pytest | **423 passed · 2 skipped · 0 failed · 108,03 s** |
| Novos testes 4.8 | **13** |
| Playwright | **10/10 · 1,1 min** |
| Migration 017 | aplicada, `alembic check` sem drift |

## 7. Segurança

- RBAC: leitura admin/editor; aprovar/exportar admin; render admin.
- CSRF mantido; exceção apenas para multipart da importação.
- Auditoria: `reshare.source_imported`, `reshare.job_created`, `reshare.approved`, `reshare.exported`.
- Nenhuma publicação externa; `published: false` em todas as respostas.

## 8. Deploy em produção

- Produção: **0.4.2-rc1/schema 016** → **0.4.3-rc2/schema 017**.
- Backup: `slax-social-20261108T174900Z.dump` · 258.791 B · sha256 `518fe8c5…` · dados 1/174/163/82.
- Validação isolada: restore 016 → migrate **017**, contagens idênticas, **62 tabelas**, `alembic check` limpo.
- Imagens: api `333f7741…` (322,6 MB) · studio `daba3ffa…` (990,4 MB) · web `46a1fc9b…` (82,0 MB).
- **Incidente:** a primeira tentativa (rc1) falhou porque a imagem não tinha `python-multipart` (`requirements.lock`, não `requirements.txt`). A API ficou unhealthy e o site caiu por ~13 min. O rollback automático também travou: o `migrate` 0.4.2 não reconhece a revisão 017. Contenção: subir api/web/worker/scheduler com `--no-deps`, restaurando 0.4.2. Correção: dependência adicionada ao lock, imagens **rc2**, troca refeita com rollback automático.
- Pós-deploy: **8/8 healthy**, `live`/`ready` 200, site 200 (0,16 s), schema 017, versão 0.4.3-rc2, dados 1/186/83.
- Render real no worker: **1080×1920, 15,01 s, 705.372 B**.
- Evidências: [deploy](docs/deploy/2026-11-08_FASE4_8.md) · [incidente](docs/phase48/INCIDENT.md).

## 9. Limitações

- Sem transcrição automática: cortes e textos vêm de heurística, não de fala.
- Importação por URL permanece bloqueada.
- Watermark é wordmark R4DAR (PNG), não o símbolo completo.
- Remoção/substituição de banners de terceiros não é automática; exige direito de edição e trabalho manual.
- Qwen não é chamado nesta fase (heurística local).
- Publicação real continua impossível sem credenciais.

## 10. Próximos passos

1. Transcrição local (Whisper) para cortes e legendas reais.
2. Detecção de rostos/trechos e enquadramento inteligente.
3. Fila de exportação com agendamento.
4. Integração com o Radar de Virais (importar candidato autorizado).
5. Publicação real só com credenciais e aceite humano.
