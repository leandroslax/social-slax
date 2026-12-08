# Social SLAX / R4DAR — Fase 4.3

**07/11/2026 · America/Sao_Paulo · preparação para produção e piloto real**
**Produção: 0.3.1 / schema 005_editorial — intocada. Candidato: 0.4.0-rc1 / schema 013.**
**Parecer: plataforma tecnicamente preparada para piloto controlado; GO apenas para solicitar autorização de release — NO-GO para deploy até imagens, restore representativo e credenciais.**

## 1. Resumo executivo

A Fase 4.3 preparou o caminho para operar com integrações reais, sem executar nenhuma delas. Foram feitos: nova auditoria somente leitura da EC2, proposta de correções de infraestrutura, validação de compatibilidade 005→013, teste **ponta a ponta** do fluxo editorial em modo simulado, avaliação de custos de provedores de vídeo com fonte oficial e checklist do Instagram real.

Nada foi implantado, publicado, contratado ou cobrado. A produção continua em 0.3.1, com os mesmos 8 serviços e 113/113 hashes.

## 2. Estado inicial

| Item | Valor |
|---|---|
| Produção | 0.3.1, schema 005, 22 tabelas, 163 artigos, 152 tendências |
| Candidato | 0.4.0-rc1, schema 013, 53 tabelas |
| Testes | 362 backend + 7 Playwright (antes desta fase) |
| Serviços | 8 Social healthy; 28 containers ativos de 72 registrados |
| Backups | dump de 05/11 (73 KB) + mídia de 04/11 (21,5 MB) |
| Imagens 0.4.0-rc1 | **nenhuma** no host |

## 3. Alterações realizadas

- `backend/tests/test_e2e43.py` — **2 testes** de fluxo completo (radar→...→publicação simulada, duplicidade, direitos, auditoria).
- `docs/phase43/INFRA_SECURITY_AUDIT.md`
- `docs/phase43/PROVIDER_COMPARISON.md`
- `docs/phase43/INSTAGRAM_REAL_READINESS.md`
- `docs/phase43/BUILD_ON_EC2.md` (procedimento, não executado)
- Este relatório.

**Nenhuma alteração de código de aplicação, schema ou configuração de produção.**

## 4. Arquitetura atualizada

```mermaid
flowchart LR
  A[Radar nacional] --> B[Pauta + fontes]
  B --> C[Roteiro versionado]
  C --> D[Aprovação 1]
  D --> E[Render local ou API de vídeo]
  E --> F[Aprovação 2]
  F --> G[Conexões sociais]
  G --> H[Publicação simulada]
  H --> I[Recibos e auditoria]
```

Nenhum componente novo; a arquitetura permanece a das fases 3.9–4.2.

## 5. Testes executados

| Execução | Resultado |
|---|---|
| Pytest completo | **364 passed · 2 skipped (ffmpeg) · 0 failed · 46,52 s** |
| Novos testes 4.3 | **2** (E2E) |
| Playwright | **7/7** |
| Compatibilidade 005→013 | 16/16 checks (fase 4.2, revalidado) |
| Build | 1.641 módulos |

O teste E2E percorre: fontes verificadas → pauta → roteiro → aprovação humana → render sintético → aprovação de vídeo → conexão social → publicação simulada → recibo mock, e verifica duplicidade, bloqueio de direitos de terceiros e trilha de auditoria.

## 6. Evidências

- `private/phase43/pytest-full.log`, `private/phase43/playwright.log`
- `docs/phase42/RELEASE_VALIDATION.json` (migração + backup)
- `docs/phase43/*` (auditoria, custos, Instagram, build)

## 7. Pendências

| Pendência | Bloqueio |
|---|---|
| Construir imagens `0.4.0-rc1` na EC2 | autorização para consumir CPU/disco do host |
| Restore PostgreSQL representativo | ambiente isolado + autorização |
| Compatibilidade real 0.3.1↔013 | mesma condição acima |
| Instagram real | app Meta, credenciais, revisão |
| Provedor de vídeo | escolha, contrato, chave, orçamento |
| Aceite humano audiovisual | revisão das amostras |
| Correção dos cartões que cortam frase | decisão de prioridade |

## 8. Custos estimados

Somente **estimativa**, com preço oficial consultado em 07/11/2026 (Runway Dev, 1 crédito = US$ 0,01):

| Cenário | 15 s | 30 s | 45 s | 60 s |
|---|---:|---:|---:|---:|
| Econômico (`gen4_turbo`) | US$ 0,75 | US$ 1,50 | US$ 2,25 | US$ 3,00 |
| Intermediário (`gen4.5`) | US$ 1,80 | US$ 3,60 | US$ 5,40 | US$ 7,20 |
| Veo 3.1 fast sem áudio | US$ 1,50 | US$ 3,00 | US$ 4,50 | US$ 6,00 |
| Veo 3.1 com áudio | US$ 6,00 | US$ 12,00 | US$ 18,00 | US$ 24,00 |

Com fator de retentativa 1,3: um Reel de 30 s no `gen4_turbo` ≈ **US$ 1,95**. Nenhum valor foi gasto. Google direto não pôde ser lido (redirecionamento); reconfirmar antes de comprar.

## 9. Riscos

- **Infraestrutura:** SG 10051 aberto, IAM root, swap 9,5 GiB, backups antigos, snapshot único — propostas registradas, nada aplicado.
- **Release:** imagens não construídas; restore representativo não executado.
- **Terceiros:** contratos, preços e limites podem mudar; mocks não provam qualidade.
- **Conteúdo:** direitos de terceiros e likeness exigem base legal.
- **Operação:** sem RPO/RTO aceitos, sem janela definida.

## 10. Checklist de produção

- [x] Regressão 364/2 skips
- [x] Playwright 7/7
- [x] Migração 005→013 sem perda
- [x] Backup/restore sintético
- [x] E2E do fluxo editorial
- [x] Revisão de segurança (4.2)
- [x] Custos de provedores com fonte
- [ ] Imagens `0.4.0-rc1` na EC2
- [ ] Restore PostgreSQL representativo
- [ ] Compatibilidade 0.3.1↔013 real
- [ ] Aceite humano
- [ ] Autorização de mudança

## 11. Critérios GO/NO-GO

**GO para solicitar autorização de release** se: imagens construídas e inspecionadas, restore representativo aprovado, compatibilidade 0.3.1↔013 provada, aceite humano registrado, janela e RPO/RTO aceitos.

**NO-GO** enquanto qualquer item acima faltar, ou se houver publicação/gasto não autorizado.

## 12. Próxima fase recomendada

**Fase 4.4 — Piloto real controlado:** construir imagens na EC2, restaurar backup representativo em namespace isolado, homologar **uma** chamada real de vídeo de 15 s com teto de US$ 5, e conectar o Instagram em conta de teste. Sem publicar no perfil principal e sem deploy de produção.

---

## Respostas objetivas

1. **O que está realmente funcionando:** radar, pauta, roteiro, render local sintético, duas aprovações, pipeline de 17 passos, conexões mock, publicação simulada, auditoria, migrações e backup sintético.
2. **O que ainda está simulado:** provedores de vídeo, OAuth/publicação das 5 redes, recibos e reconciliação.
3. **O que depende de credenciais:** Meta, TikTok, YouTube, X e Veo/Runway.
4. **Quanto custaria um vídeo real:** de **US$ 0,75** (15 s econômico) a **US$ 24** (60 s Veo com áudio), só geração; ≈ US$ 1,95 para 30 s econômico com retentativa.
5. **O que falta para o Instagram:** app Meta aprovado, permissões reconfirmadas, redirect HTTPS, transporte real, troca/renovação de token, mídia HTTPS, rate limits e teste em conta de teste.
6. **Está pronta para pedir autorização de implantação?** **Ainda não.** Falta construir imagens, provar restore representativo e compatibilidade 0.3.1↔013, e obter aceite humano. Tecnicamente, o candidato está pronto para o piloto controlado.
