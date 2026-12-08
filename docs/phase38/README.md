# Evidências da Fase 3.8 — candidata 0.3.8-rc1

Índice e limites das provas desta fase. Relatório consolidado: [RELATORIO_FASE3_8_SOCIAL_SLAX.md](../../RELATORIO_FASE3_8_SOCIAL_SLAX.md).

## O que foi provado

| Evidência | Arquivo | Escopo |
|---|---|---|
| 50 checks isolados em PostgreSQL 17/Redis/Celery reais | [ISOLATED_VALIDATION.json](ISOLATED_VALIDATION.json) | 005→010→011, concorrência, fencing, timeout, restart, backup/restore, broker/Redis, Beat 05:30 sintético |
| Regressão local final | [TEST_RESULTS.json](TEST_RESULTS.json) | 317 pytest, 2 skips por `ffmpeg` ausente, 6 Playwright, tsc/Vite |
| Delimitação de escopo humano | [HUMAN_REVIEW_SCOPE.md](HUMAN_REVIEW_SCOPE.md) | amostras são testes; sem aceite perceptual |
| Checklist de aceite humano | [HUMAN_REVIEW_CHECKLIST.md](HUMAN_REVIEW_CHECKLIST.md) | 10 critérios por amostra; decisão registrada |
| Contrato e limites Meta | [META_ACTIVATION_CHECKLIST.md](META_ACTIVATION_CHECKLIST.md) | MockTransport, sem AppID/Secret real |
| Arquitetura, lease e recuperação | [ARCHITECTURE_AND_RECOVERY.md](ARCHITECTURE_AND_RECOVERY.md) | mudanças de contrato da 3.8 |
| Plano operacional e rollback | [OPERATION_AND_ROLLBACK.md](OPERATION_AND_ROLLBACK.md) | não executado |
| Gates | [ACCEPTANCE_CRITERIA.json](ACCEPTANCE_CRITERIA.json) | PASS/BLOQUEADO/PENDENTE |
| Base de infraestrutura preservada | [INFRA_BEFORE.json](INFRA_BEFORE.json) | leitura 06/11, 59 containers, 8 serviços Social |
| Preservação | [PRESERVATION.json](PRESERVATION.json) | nenhuma escrita produtiva |
| Recursos | [RESOURCES.json](RESOURCES.json) | amostras pontuais, limites |
| Deltas de código | [SOURCE_CHANGES.json](SOURCE_CHANGES.json) | 17 modificados, 24 novos vs baseline 0.3.5-dev |
| Amostras audiovisuais | [MEDIA_RESULTS.json](MEDIA_RESULTS.json), [MEDIA_QC.json](MEDIA_QC.json), [BROWSER_PLAYBACK.json](BROWSER_PLAYBACK.json) | 15/30/45/60 s, `news38-v1` |
| Manifesto do candidato | [CANDIDATE_SOURCE_MANIFEST.json](CANDIDATE_SOURCE_MANIFEST.json) | 111 arquivos de aplicação/migrations |
| Smoke da release antiga | [LEGACY_READONLY_SMOKE.json](LEGACY_READONLY_SMOKE.json) | 0.3.1 contra schema 011, somente leitura |

## O que não foi provado

- Qualidade perceptual de voz, ritmo, legenda e estética; **nenhuma aprovação humana de vídeo**.
- Integração Meta real, permissões, contrato vigente e recibo remoto.
- Inferência Qwen real, qualidade de provedores pagos, custos efetivos.
- Imagens finais de release, backup/restore com dados produtivos, RPO/RTO e rollback 0.3.1↔011.
- Operação noturna prolongada, pico com outros motores, HA e desastre de disco.

## Observações de leitura

- `Amostras` são fixtures técnicas originais; a fonte do vídeo editorial foi alterada ao final para testar invalidação e **não** é conteúdo elegível atual.
- O manifesto de 111 arquivos cobre backend/aplicação e duas ferramentas; frontend e testes **não** fazem parte do hash de snapshot.
- Dois ajustes locais pós-snapshot (relógio determinístico em teste e corrida de `scene_count` na UI) estão registrados em [SOURCE_CHANGES.json](SOURCE_CHANGES.json); não foram reensaiados na EC2.
- Contagens de execuções distintas não devem ser somadas como um único teste.
- A suíte Playwright grava capturas em `docs/`; executá-la novamente sobrescreve imagens históricas de fases anteriores. As 13 imagens afetadas nesta rodada foram restauradas da cópia de segurança.
