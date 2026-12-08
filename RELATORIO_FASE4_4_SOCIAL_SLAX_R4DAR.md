# Social SLAX / R4DAR — Fase 4.4

**07/11/2026 · America/Sao_Paulo · piloto real controlado (preparação)**
**Produção: 0.3.1 / schema 005 — intacta. Candidato: 0.4.1-rc1 / schema 014 — imagens construídas na EC2.**
**Parecer: pronto para iniciar o piloto real controlado; NO-GO para deploy até backup atual, credenciais e aceite humano.**

## 1. Resumo executivo

A Fase 4.4 fechou as duas lacunas que impediam o piloto: **as imagens da release foram construídas na EC2** (em diretório isolado, com prioridade reduzida) e **um dump real de produção foi restaurado e migrado até 014** em PostgreSQL isolado, com contagens idênticas e sem drift.

No código, o `videoapi` passou a ter **teto de US$ 5 por geração**, registro de **custo efetivo**, **aprovação humana** e armazenamento de metadados do resultado; e os **cartões de texto** deixaram de cortar frases no meio. Nenhuma chamada paga, publicação ou alteração de produção ocorreu.

## 2. Alterações realizadas

| Área | Mudança |
|---|---|
| Banco | migration **014_videoapi44_cost_review** (custo real, origem, revisão, revisor, data, notas) |
| videoapi | teto `VIDEOAPI_MAX_GENERATION_MICRO_USD` (padrão **US$ 5**), `POST /cost`, `POST /review`, `publication_allowed`, armazenamento de metadados |
| Design | `card_texts` divide cartões por frase, evita cartão só com pontuação |
| Build | imagens **0.4.1-rc1** (api/studio/web) na EC2, em isolamento |
| Documentação | `docs/phase44/*` e este relatório |
| Testes | 6 novos de custo/revisão + 4 de cartões |

## 3. Estado da infraestrutura

| Item | Antes do build | Depois |
|---|---|---|
| load1 | 0,38 | 1,40 (pós-build, normalizando) |
| RAM disponível | 12,9 GiB | 13,3 GiB |
| Disco livre | 133 GB | **129 GB** (≈4 GB de imagens) |
| Serviços Social | 8 healthy 0.3.1 | **8 healthy 0.3.1** |
| Imagens 0.4.1-rc1 | nenhuma | **3** |
| Resíduos do ensaio | — | **0 containers / 0 redes** |

## 4. Resultado do restore

Dump real de **05/11** (`slax-social-20261105T111130Z.dump`) restaurado em PostgreSQL 17 isolado, sem porta publicada:

| Momento | Schema | Tabelas | users | briefs | articles | trends | research | videojobs | audit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Antes | 003_studio | 16 | 1 | 0 | 55 | 51 | 9 | 8 | 34 |
| Depois | **014** | **53** | 1 | 0 | 55 | 51 | 9 | 8 | 34 |

`alembic check`: **No new upgrade operations detected.** Containers e rede removidos ao final.

**Limitação registrada:** o dump disponível antecede a migration 005 (está em 003). O ensaio prova 003→014, que inclui 005→014, mas **não** substitui um backup do estado atual (005, 163 artigos).

## 5. Resultado da migração

- 011 migrations aplicadas em sequência (004→014) sobre dados reais.
- Nenhuma perda ou alteração de contagem.
- Candidato em **014_videoapi44_cost_review**, 53 tabelas (52 app + Alembic).
- `downgrade` continua bloqueado; rollback exige restore/roll-forward.

## 6. Situação dos provedores de vídeo

- Arquitetura independente de provedor **implementada e testada com mock**.
- **Nenhuma API real foi chamada**; nenhuma credencial existe.
- Teto por geração: **US$ 5**; orçamento mensal configurável (padrão 0).
- Custo real passa a ser registrado (`provider_reported`/`manual`) e auditado.
- Aprovação humana obrigatória; `publication_allowed` só após decisão.
- Estimativa oficial (Runway, 07/11): US$ 0,75–1,50 (15 s econômico) a US$ 6–24 (Veo 3.1).

## 7. Situação da integração Instagram

- OAuth, cofre, permissões, expiração, publicação e recibo permanecem **mock**.
- **Nada foi conectado**; nenhum AppID/segredo, nenhum redirect real.
- Checklist de prontidão em `docs/phase43/INSTAGRAM_REAL_READINESS.md`.
- Requisitos ainda abertos: app Meta aprovado, permissões reconfirmadas, transporte real, refresh de token, mídia HTTPS, rate limits, conta de teste.

## 8. Testes executados

| Execução | Resultado |
|---|---|
| Pytest completo | **374 passed · 2 skipped (`ffmpeg`) · 0 failed · 48,75 s** |
| Novos: `test_videoapi44.py` | 6 |
| Novos: `test_design44.py` | 4 |
| Playwright | **7/7** |
| Migração 003→014 em PostgreSQL 17 | aprovada |
| `alembic check` | sem drift |
| Build das imagens | API/Studio/Web, sanidade `0.4.1-rc1` |

## 9. Evidências

- [RELEASE_IMAGES.json](docs/phase44/RELEASE_IMAGES.json) — IDs, tamanhos, contexto, sanidade
- [ISOLATED_RESTORE.json](docs/phase44/ISOLATED_RESTORE.json) — contagens e migração
- [BUILD_AND_IMAGES.md](docs/phase44/BUILD_AND_IMAGES.md) — impacto e o bug AppleDouble
- `private/phase44/pytest-full.log`, `private/phase44/playwright.log`
- Logs de build: `/opt/slax-social/private/development/phase44-v2/build.log` (na EC2)

## 10. Custos efetivamente realizados

| Item | Valor |
|---|---|
| APIs pagas | **US$ 0,00** |
| Vídeo real | **0 gerações** |
| Qwen | **0 inferências** |
| Publicações | **0** |
| Infra | EC2 existente; ≈4 GB de disco para imagens |

Estimativas (não gastos): US$ 0,75–1,50 por vídeo de 15 s em modelo econômico; até US$ 6–24 em Veo 3.1.

## 11. Riscos encontrados

1. **Backup disponível é antigo (schema 003)** e não representa o estado atual (005/163 artigos).
2. **Sem backup diário** do Social; snapshot EBS único de 09/09.
3. **SG 10051 aberto para `0.0.0.0/0`** e **IAM root** — riscos de infraestrutura compartilhada, não alterados.
4. **Swap em 9,5 GiB** e load oscilando durante o build.
5. **AppleDouble do macOS** corrompeu o contexto na primeira tentativa — corrigido, mas exige `COPYFILE_DISABLE=1` em futuros empacotamentos.
6. **Credenciais ausentes** para provedor e Meta.
7. **Aceite humano** das amostras ainda pendente.

## 12. Pendências

- Backup **atual** (005) e restore representativo com ele.
- Teste de grants/roles de produção no banco restaurado.
- Escolha do provedor de vídeo, contrato, credencial em cofre e autorização de gasto (≤ US$ 5).
- App Meta aprovado e teste em conta de teste.
- Aceite humano das amostras e correção dos cartões já aplicada (re-render pendente).
- Autorização de deploy, janela e RTO/RPO.

## 13. Critérios GO/NO-GO

**GO para piloto controlado** (sem deploy):
- imagens construídas e verificadas ✅
- ambiente isolado validado ✅
- restore + migração comprovados ✅
- orçamento e aprovação no código ✅
- testes aprovados ✅

**NO-GO para deploy** enquanto faltar:
- restore com backup **atual** (005)
- credenciais oficiais e teste real
- aceite humano
- autorização específica de mudança

## 14. Próxima fase recomendada

**Fase 4.5 — Piloto real controlado (execução):**
1. gerar **1 vídeo de 15 s** com provedor escolhido, teto **US$ 5**, sem retentativa paga automática;
2. revisão humana do resultado e registro de custo efetivo;
3. conectar Instagram em **conta de teste** (se o app Meta estiver aprovado);
4. publicar somente em conta de teste, com recibo e reconciliação;
5. colher aceite humano e então preparar change set de deploy.

---

## Classificação do estado

| Categoria | Itens |
|---|---|
| **Implementado** | custo real/revisão/teto no videoapi, correção de cartões, pipeline de build, restore isolado, migration 014 |
| **Testado com mock** | provedores de vídeo, OAuth/publicação social, reconciliação |
| **Testado em ambiente isolado** | build das 3 imagens, restore PostgreSQL, migração 003→014, `alembic check` |
| **Testado com API real** | **nenhum item** |
| **Pendente de credenciais** | Veo/Runway, Meta/Instagram, TikTok, YouTube, X |
| **Pendente de autorização** | gasto real, publicação, deploy produtivo |
