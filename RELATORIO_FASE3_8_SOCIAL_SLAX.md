# Social SLAX — Fase 3.8

**07/11/2026 · America/Sao_Paulo · desenvolvimento e homologação isolados**
**Produção preservada: 0.3.1 / schema 005_editorial. Candidato: 0.3.8-rc1 / schema 011_stability38.**
**Parecer: GO CONDICIONAL para continuar a homologação isolada; NO-GO para implantação/ativação integral.**

## 1. Resumo executivo

A Fase 3.8 endureceu o contrato editorial que a 3.7 deixava permissivo. O prazo das 07:00 **não publica mais por silêncio**: sem decisão humana atual de vídeo não existe `simulated_published`, mesmo com autorização antiga gravada. Aprovação e negativa passaram a usar vínculos distintos — aprovar exige fontes, versão, mídia, perfil técnico e direitos atuais; rejeitar/corrigir continua possível depois de uma invalidação, com hash `denial-only-v38` que nunca concede render, agendamento ou publicação.

Foram acrescentados lease de coordenador (300 s, acima do hard timeout de 270 s), recuperação de coleta com teto de 3 tentativas e fencing, recorte de trechos automáticos sem corte arbitrário em 180 caracteres, novo layout audiovisual `news38-v1` com grafismos nativos de FFmpeg e consolidação do cartão de execução na interface. Migração **011_stability38** é aditiva: três colunas, nenhuma remoção de dados, downgrade destrutivo bloqueado.

Resultados reais: **317 testes pytest aprovados, 2 skips por ausência de `ffmpeg` local, 0 falhas** (38,81 s) e **6/6 Playwright** (47,0 s), com TypeScript/Vite aprovados (1.640 módulos). Em 06/11, o ensaio isolado em PostgreSQL/Redis/Celery reais passou **50 checks** (296,38 s), com 3 renders `news38-v1` concluídos (um quarto cancelado no ensaio de fencing), backup/restore de **49 tabelas** e restauração de **131 mídias** por hash; as 4 amostras 15/30/45/60 s foram geradas localmente, fora da EC2.

**Correção relevante desta rodada:** a suíte não era reproduzível em outro dia. Em 07/11 ela falhava **20 testes** porque as fixtures fixavam `2026-11-06` e `run.day` usa a data real. A causa foi provada e corrigida (relógio derivado de `America/Sao_Paulo`); depois disso, 0 falhas. Também foi corrigida uma corrida real no envio de `scene_count` da interface, que produziu 1 falha isolada de Playwright em execução sob carga.

**O que continua faltando:** aceite humano de áudio/vídeo, transporte Meta real, inferência Qwen autorizada, provedores pagos, imagens finais de release, backup/restauração com dados representativos e ensaio de rollback 0.3.1↔011. Este relatório **não autoriza** deploy, migração produtiva, publicação externa ou gasto.

## 2. Escopo, referências e arquitetura

Referências: [relatório 3.7](RELATORIO_FASE3_7_SOCIAL_SLAX.md), [evidências 3.8](docs/phase38/README.md), [arquitetura e recuperação](docs/phase38/ARCHITECTURE_AND_RECOVERY.md), [plano operacional](docs/phase38/OPERATION_AND_ROLLBACK.md) e [checklist Meta](docs/phase38/META_ACTIVATION_CHECKLIST.md).

```mermaid
flowchart TD
  A[Beat 1x/dia ou Criar agora] --> B[Run durável por dia editorial]
  B --> C[Coleta opcional com lease, tentativas e fencing]
  C --> D[Fontes verificadas e radar]
  D --> E[Roteiro extrativo versionado]
  E --> F[Aprovação humana da versão]
  F --> G[TTS local autorizado e render único]
  G --> H[MP4 news38-v1 e legendas]
  H --> I[Revalidar fontes, versão, mídia, perfil e direitos]
  I --> J[Decisão humana de vídeo]
  J -->|aprovar| K[Agendado / simulado, published=false]
  J -->|rejeitar ou corrigir| L[Bloqueado com histórico]
  I -->|prazo 07:00 sem decisão| L
```

Sem fonte verificada ou aprovação atual de roteiro, o pipeline para. Sem decisão humana de vídeo, o prazo não entrega. TTS exige consentimento próprio. Adaptadores pagos seguem desabilitados.

## 3. O que mudou em relação à Fase 3.7

| Área | Mudança da 3.8 | Limite |
|---|---|---|
| Prazo 07:00 | Removida a liberação por silêncio; autorização antiga é histórico ignorado; nova autorização por silêncio retorna 409 | Não há entrega automática em nenhum cenário |
| Aprovação/negativa | Vínculos separados; `denial-only-v38` registra decisão negativa sem autorizar nada | Aprovar continua exigindo estado atual completo |
| Lease | `coordinator_lease` + `coordinator_lease_until`; 300 s > hard timeout 270 s; checkpoints renovam e fenceiam | Não cobre renderizadores legados nem outros projetos |
| Coleta | Recuperação com `ResearchJob` novo, `collection_attempts` ≤ 3 e liberação apenas do lock do próprio dono | Falha total de host/disco não homologada |
| Roteiro | Trecho automático usa span completo dentro do limite ou bloqueia para revisão | Continua extrativo e atribuído; sem redação livre validada |
| Audiovisual | `design38.py`: hierarquia, selo de revisão, cartões de até ~4,5 s, áreas seguras, movimento discreto | Sem mídia de terceiros nem gráficos de popularidade inventados |
| Interface | Roteiro, fontes clicáveis, versão, tempo, estado, motivos e decisões no mesmo cartão | Prévia só após mídia pronta |

### 3.1 Arquivos modificados e novos

Comparado ao candidato anterior (196 arquivos do manifesto 0.3.5-dev): **17 arquivos modificados e 24 novos** acumulados até esta fase, incluindo ferramentas das fases 3.6–3.8. Lista completa com hashes em [SOURCE_CHANGES.json](docs/phase38/SOURCE_CHANGES.json).

| Grupo | Arquivos |
|---|---|
| Backend modificado | `main.py`, `worker.py`, `migrations/env.py`, `production35/{service,render,router}.py`, `instagram/{api,reels}.py`, `intelligence/tasks.py` |
| Backend novo | `automation37/{__init__,models,gates,service,router,execution38}.py`, `production35/design38.py`, migrations 010 e 011 |
| Frontend | `Production35.tsx`, `SceneWorkshop.tsx`, `styles.css`, `package.json`/`package-lock.json`; novo `Automation37.tsx`; specs Playwright |
| Testes | `test_automation37.py`, `test_stability38.py`, `test_reconciliation37.py`, `zz_automation37.spec.ts` |
| Ferramentas | `scripts/validate-phase37-*`, `validate-phase38-*`, `phase36_tasks.py`, `phase38_tasks.py` |

Dois ajustes são **posteriores** ao snapshot isolado de 06/11: relógio determinístico em `test_automation37.py` e correção de corrida em `SceneWorkshop.tsx` (ver §12). O snapshot de 111 arquivos de aplicação permanece íntegro — **110/110 hashes** conferidos em 07/11.

## 4. Banco e APIs

Migration aditiva [011_stability38](backend/migrations/versions/011_stability38_coordinator_leases.py), anterior [010_automation37](backend/migrations/versions/010_automation37_versioned_editorial.py):

- `automation37_runs.coordinator_lease` (inteiro, default 0) — versão de fencing.
- `automation37_runs.coordinator_lease_until` (timestamp nullable).
- `automation37_runs.collection_attempts` (inteiro, default 0, teto 3 na recuperação).

Linhas da 010 recebem defaults sem perda de dados. Candidato com **48 tabelas de aplicação + Alembic = 49**, sem drift de metadata. **Nenhuma migration produtiva.**

| Endpoint | Mudança |
|---|---|
| `POST /api/automation37/policy` | Autorização de prazo por silêncio retorna 409; exige consentimento explícito |
| `GET /api/automation37/runs/{id}` | Expõe fontes, versão, estado e motivos de bloqueio |
| `POST /api/automation37/decisions` | Aprovar usa vínculo completo; rejeitar/corrigir usa `denial-only-v38` |
| `POST /api/automation37/runs/{id}/regenerate` | Nova versão, sem carregar aprovação anterior |

Tasks: `slax.automation37.tick`, `slax.automation37.advance`, reutilizando `slax.production35.render` e o coletor existente. Default da política: disabled/paused.

## 5. Interface

O cartão de execução reúne roteiro, fontes clicáveis, versão, tempo, estado, motivos legíveis e decisões/justificativas. A prévia só aparece após mídia pronta; aprovação de vídeo fica desabilitada antes disso. Rejeição e correção continuam acessíveis para conteúdo bloqueado. Regeneração cria versão nova e não reaproveita aprovação. Histórico usa horário de Brasília.

Capturas: [desktop](docs/phase38/automation-desktop.png) · [mobile](docs/phase38/automation-mobile.png) · [regressão desktop/mobile](docs/phase38/regression). CSS controla áreas, tamanhos e overflow em desktop e 390 px.

## 6. Testes e resultados reais

### 6.1 Regressão local (07/11/2026)

| Execução | Resultado |
|---|---|
| Pytest completo | **317 passed, 2 skipped, 0 failed**; 38,81 s do pytest, 40,13 s do wrapper |
| Skips | `ffmpeg` ausente no PATH local; validação obrigatória roda no tools da EC2 |
| Playwright | **6 passed**, 0 falhas, 0 skips; 47,0 s; workers = 1 |
| TypeScript + Vite | `tsc -b` + build; 1.640 módulos; 1,21 s; JS 364,82 kB / gzip 106,05 kB |

**Antes da correção:** 297 passed, **20 failed**, 2 skipped. Causa única comprovada: as fixtures usavam `datetime(2026, 11, 6)` enquanto `run.day` era gravado com a data real; hoje o `advance` caía em `review_window_expired_regenerate`. Execução controlada mostrou `run.day = 2026-11-07` e `advance(06/11 02:00) → blocked`. Não era regressão de produto: eram os mesmos 319 testes de 06/11.

**Flake observado:** a primeira execução completa de Playwright falhou em `editorial.spec.ts` (timeline com 6 cenas em vez de 8). Passou isolada e em duas execuções completas seguintes. A causa era o `scene_count` poder vir do estado anterior do React; o payload passou a usar referência atualizada ([SOURCE_CHANGES](docs/phase38/SOURCE_CHANGES.json)).

[Resultados estruturados](docs/phase38/TEST_RESULTS.json) · logs privados em `private/phase38/final-local/`. Os números são de execuções distintas e **não devem ser somados** como um único pytest.

### 6.2 Ensaio isolado (06/11/2026)

**50 checks aprovados** em PostgreSQL/Redis/Celery reais, 296,38 s: 005→010→011 sem perda de colunas, FKs válidas, defaults seguros, 4 chaves distintas para a mesma pauta gerando 1 run, perda de filho prefork com preservação de pesquisa/lease, redelivery antes da expiração não reclamada, recuperação até `awaiting_script_review`, fencing de lease antigo, 3 renders `news38-v1` concluídos e 1 cancelamento, ausência de silêncio nas releases 6/7/8, autorização histórica sem efeito, CSRF/RBAC, negativa disponível, dois workers com 1 render, cancelamento, manutenção de render, timeout duro, restart do worker, queda de broker com run durável, queda de Redis/AOF e reconexão, Beat com dois ciclos e uma admissão diária, backup/restore e FK órfã rejeitada.

## 7. Qualidade audiovisual

| Alvo | Duração medida | Padding planejado | SRT erro máx. | ASS erro máx. |
|---|---:|---:|---:|---:|
| 15 s | 15,012667 s | 0 | 0,0 s | 0,004 s |
| 30 s | 30,004333 s | 0 | 0,0 s | 0,005 s |
| 45 s | 45,007 s | 0 | 0,0 s | ≤0,005 s |
| 60 s | 60,010667 s | 0 | 0,0 s | ≤0,005 s |

Todas 1080×1920, H.264/yuv420p, AAC 48 kHz, ~24 fps, decodificação integral e SHA-256. Os quatro MP4 também reproduziram e buscaram (seek) no Chrome em viewport móvel. Baixa amplitude em janelas de 200 ms/−40 dBFS: 1,3–2,6%.

O layout `news38-v1` produz cartões de texto que mudam em até ~4,5 s, selo de revisão, indicador temporal e áreas seguras (72–1008 px). Textos vão para arquivos UTF-8 com `expansion=none`, sem shell, URL ou comando vindo da fonte. **Continua demonstração técnica**: sem alinhamento ASR/palavra, sem avaliação perceptual e sem aprovação humana. O usuário declarou explicitamente que as amostras são apenas testes ([escopo](docs/phase38/HUMAN_REVIEW_SCOPE.md)).

**Limitação visual identificada na revisão do frame de 45 s** ([news38-frame.png](docs/phase38/news38-frame.png)): os cartões são divididos por contagem de palavras (`design38.scene`), não por limite de frase. Com isso, um cartão pode começar no meio da oração, terminar sem conclusão e deixar pontuação órfã (o cartão 02/05 começa em "cenas utilizam…" e exibe um "." isolado). A legenda abaixo repete o mesmo trecho, o que reforça a leitura fragmentada. Isso **não invalida** os testes técnicos, mas impede chamar o resultado de padrão profissional. Correção proposta para a 3.9: quebrar cartões em fim de frase/pontuação quando houver, nunca gerar cartão só com pontuação e evitar duplicar o mesmo trecho na legenda. Enquanto não corrigido, o item fica reprovado no [checklist humano](docs/phase38/HUMAN_REVIEW_CHECKLIST.md).

### 7.1 Amostras, caminhos e galeria

| Alvo | Arquivo | Bytes | SHA-256 (início) |
|---|---|---:|---|
| 15 s | `private/phase38/media-9e68a647/a42f14b2-d3ad-46bd-89d1-a52f46304a40/preview.mp4` | 1.376.557 | `0decebc39c94` |
| 30 s | `private/phase38/media-9e68a647/edcd0f30-60ba-4698-9a15-7b806002b6b2/preview.mp4` | 2.443.553 | `64724ec855cc` |
| 45 s | `private/phase38/media-9e68a647/69c9b018-7f72-4b5c-aaf4-1630ead56226/preview.mp4` | 3.391.962 | `e1714574bb99` |
| 60 s | `private/phase38/media-9e68a647/2e84d58b-f36b-4cbd-bff0-0a790022c1a0/preview.mp4` | 4.493.518 | `b7098f25eca1` |

- **Galeria para revisão humana:** abrir `private/phase38/review/index.html` no navegador (local, sem servidor, sem rastreadores).
- Cada diretório contém `captions.srt`, `captions.ass` e o MP4; as durações medidas e os hashes completos estão em [MEDIA_RESULTS.json](docs/phase38/MEDIA_RESULTS.json) e [MEDIA_QC.json](docs/phase38/MEDIA_QC.json).
- Perfil: 1080×1920, H.264/AAC 48 kHz, ~24 fps, voz Luciana PT-BR (`macos-say`), direitos `original_synthetic_demo_only`, `human_approval=false`.
- Os binários ficam em `private/` (ignorado pelo Git). O `ffmpeg` **não está no PATH local hoje**; regenerar amostras exige o container de ferramentas da EC2 ou instalação autorizada.

## 8. Qwen e Instagram/Meta

**Qwen:** nenhuma inferência nesta fase; health e PID preservados. Adaptador, timeouts e limites seguem os da 3.6/3.7, com testes por mock. Teste controlado continua **bloqueado** por autorização específica.

**Meta:** apenas `httpx.MockTransport`. Nenhum AppID/AppSecret/token real foi lido ou usado. As leituras oficiais de documentação continuaram indisponíveis/limitadas; os nomes de permissão e a versão `v25.0` são contrato de fixture, **não** recomendação vigente. `reconciliation.invalid` é protocolo de ensaio, não endpoint Meta. Não existe ligação produtiva Run37 → versão de vídeo → Asset/direitos → ReelOperation → recibo remoto.

## 9. Infraestrutura preservada e recursos

Leitura de 06/11, perfil `slaxai`, EC2 `i-0dce308878f46f79d`, us-east-1:

- HTTPS/HTML, live/readiness, Qwen e OpenJarvis: 200; API **0.3.1**; PostgreSQL 005_editorial consultado em transação READ ONLY; Redis PONG.
- **59 containers** cadastrados (29 running / 30 exited); os **8 serviços Social** permanecem saudáveis; Nginx, Qwen e OpenJarvis com PIDs (2383149, 1654762, 1280) e estados preservados; hashes das configurações Nginx inalterados.
- **113/113 hashes** de origem da release 0.3.1 iguais ao manifesto.
- Namespace exclusivo `slax-social-hom38-ae7c419b`, rede interna sem porta pública, 6 containers próprios encerrados ao final. Sem prune, sem mudança de rede compartilhada, DNS, SG ou certificado.

| Medição | Valor |
|---|---|
| RAM disponível antes / depois (EC2) | 12,06 / 11,96 GiB |
| RAM disponível mínima do monitor (71 amostras) | 11,41 GiB |
| CPU do host, pico amostrado | 28,28% |
| load1 máximo amostrado | 1,83 |
| Disco livre ao final | 132,60 GiB |
| Limites do ensaio | PG 384 MiB/0,5 CPU; Redis 128 MiB/0,25; tools e workers 512 MiB/0,5; beat 128 MiB/0,1 |
| Abortos de capacidade | 0 |

[Preservação](docs/phase38/PRESERVATION.json) · [recursos](docs/phase38/RESOURCES.json) · [base EC2](docs/phase38/INFRA_BEFORE.json). Amostras pontuais não provam capacidade sob pico nem SLA dos outros projetos.

### 9.1 Produção antes e depois (auditoria real de 07/11)

Leitura real via SSM, somente leitura, comparada ao baseline documentado de 06/11:

| Item | 06/11 | 07/11 (auditado) | Alteração |
|---|---|---|---|
| Versão da API | 0.3.1 | 0.3.1 | nenhuma |
| Schema | 005_editorial | 005_editorial | nenhuma |
| Hashes da release | 113/113 | 113/113 | nenhuma |
| Serviços Social | 8 healthy | 8 healthy | nenhuma |
| API live/ready | 200/200 | 200/200 | nenhuma |
| Domínio/TLS | 200 | 200; certificado até 02/02/2027 | nenhuma |
| Containers | 59 registrados / 29 ativos | 72 / 28 | +13 registros de ensaio encerrados |
| RAM disponível | 12,06 GiB | 12,6 GiB | sem pressão nova |
| Disco livre | 132,60 GiB | 133 GiB | estável |
| Deploy/migration/restart | 0 | 0 | nenhuma |

Dados em produção: 22 tabelas, 163 artigos, 152 tendências, 28 `research_jobs`, 8 `video_jobs`, 1 usuário admin, **0 decisões de vídeo**; filas Redis vazias; coleta automática a cada ~4 h; último login em 07/11, 10:42 BRT. Backups continuam restritos a dumps de 04/11 (12–46 KB) e um snapshot EBS de 09/09 — risco registrado e **não alterado** nesta fase.

## 10. Backup e rollback

Dump **sintético** do schema 011, 137.439 bytes, restaurado em outra base do mesmo PostgreSQL descartável: **49 tabelas com contagens/hashes iguais**. Mídias restauradas separadamente: **131 arquivos**, hashes iguais. Nada foi removido.

Esse dump precede as fixtures finais e **não** é backup produtivo. Não houve restore de dados representativos, ensaio de RPO/RTO nem rollback 0.3.1↔011. [Plano completo](docs/phase38/OPERATION_AND_ROLLBACK.md).

## 11. Custos

- Qwen real: **0** chamadas. OpenAI/imagem/vídeo/TTS pagos: **0** chamadas.
- Instagram real: **0** escritas/publicações.
- **Consumo externo efetivo de APIs geradoras: US$ 0.**
- EC2/EBS/SSM existentes não foram apurados e não são declarados gratuitos.

Preparar adaptador ou política não autoriza despesa. Qualquer provedor futuro exige orçamento, teto por tarefa/dia/mês e autorização própria.

## 12. Problemas encontrados e correções

1. **Testes dependentes da data:** 20 falhas em 07/11 por `datetime(2026, 11, 6)` fixo. Corrigido com relógio derivado de `flow.now()` em America/Sao_Paulo; teste de dia vencido passou a usar hoje+1.
2. **Corrida no `scene_count`:** falha isolada de Playwright (6 vs 8 cenas) sob carga. Corrigido com referência atualizada no envio do plano.
3. **Prazo permissivo da 3.7:** substituído por bloqueio obrigatório; autorização antiga visível, mas sem efeito.
4. **Negativa indisponível após invalidação:** agora usa vínculo `denial-only-v38`.
5. **Recuperação de coleta:** fencing, tentativas limitadas e liberação apenas do lock próprio.
6. **Corte de trecho em 180 caracteres:** substituído por span completo ou bloqueio para revisão.
7. **Lease de coordenador:** adicionada para impedir dois consumidores no mesmo run.
8. **Testes sobrescrevem evidências históricas:** a suíte Playwright grava capturas em `docs/`, inclusive de fases anteriores. Nesta rodada 13 imagens de 3.2–3.5 foram regeneradas; foram restauradas da cópia de segurança (`_backups/Social_COPIA_20261107_1403`) e permanecem como evidência histórica. Recomenda-se isolar a saída de screenshots em diretório próprio.

## 13. Pendências, riscos e critérios de aceite

| Critério | Situação |
|---|---|
| Regressão local, desktop/mobile, TS/build | **PASS** em 07/11 (317 + 6) |
| Migration 011/FKs/concorrência/fencing | **PASS** em PostgreSQL sintético, sem drift |
| Redis/Celery/render/recuperação | **PASS** nos cenários executados; não HA/outage prolongado |
| Aprovação/negativa/invalidação | **PASS** com decisões sintéticas |
| Prazo 07:00/pausa/idempotência | **PASS** em relógio simulado; não operação noturna real |
| Perfil técnico 15/30/45/60 | **PASS**; qualidade editorial humana **PENDENTE** |
| Qwen real | **BLOQUEADO** por autorização |
| Meta real | **BLOQUEADO** por cadastro/credenciais/contrato/transporte |
| Release final, restore representativo, rollback | **NÃO TESTADOS**; impedem deploy |

Pendências explícitas:

- Aceite humano de pronúncia, ritmo, imagens e legendas; não há alinhamento palavra a palavra.
- Meta: App, permissões, callback HTTPS, mídia temporária, rate limits e recibo remoto correlacionado.
- Qwen real: autorização, janela coordenada e guardas de capacidade.
- Release: imagens imutáveis com lockfiles, ferramentas/fontes/TTS Linux, grants mínimos.
- Backup/rollback: dados representativos, compatibilidade 0.3.1↔011, RPO/RTO acordados.
- Operação prolongada: Beat noturno, pico com outros motores, falha de host/disco, HA.
- Política: rejeição/correção histórica independente de gates ainda não existe; coleta interrompida pode exigir inspeção.
- Visual: cartões podem cortar frases no meio e exibir pontuação órfã (evidência no frame de 45 s); corrigir junto do aceite humano antes de qualquer release editorial.

## 14. Validação pelo usuário e próximo passo

1. Abrir as capturas [desktop](docs/phase38/automation-desktop.png) e [mobile](docs/phase38/automation-mobile.png) — interface local com contrato explícito de simulação.
2. Assistir/ouvir as quatro amostras na galeria `private/phase38/review/index.html` e registrar o aceite no [checklist humano](docs/phase38/HUMAN_REVIEW_CHECKLIST.md). Continuam **sem aceite humano**; hashes e durações em [MEDIA_RESULTS.json](docs/phase38/MEDIA_RESULTS.json).
3. Em homologação isolada, entrar como admin, conferir default paused/desautorizado e usar "Criar agora"; aprovar roteiro, conceder TTS, renderizar e decidir o vídeo separadamente.
4. Revisar riscos e o [plano operacional](docs/phase38/OPERATION_AND_ROLLBACK.md) antes de qualquer pedido de implantação.

**Próxima recomendação:** obter aceite humano das amostras e seguir o roteiro da §15 (release concreta com backup/rollback ensaiados). **Não iniciar outra fase, implantar, inferir no Qwen ou publicar por causa deste relatório.**

## 15. Recomendação para a Fase 3.9

A 3.9 deve ser uma fase **de release**, não de novas funcionalidades:

1. **Aceite humano** das quatro amostras: pronúncia, ritmo, cortes, legenda, legibilidade no celular e identidade visual. Sem esse aceite, nenhuma release editorial.
2. **Ajustes de qualidade** apenas no que o aceite apontar (roteiro, pacing, cartões), sem ampliar escopo.
3. **Release candidate:** imagens imutáveis de api/web/studio com lockfiles, `ffmpeg`/fontes/voz no Linux, grants mínimos, overlay de compose, digests e inventário de arquivos.
4. **Ensaio de dados:** backup consistente, restore representativo sanitizado, compatibilidade 0.3.1↔011 e rollback cronometrado em namespace isolado.
5. **Change set e autorização:** digests, migrations 006→011, janela, RTO/RPO, critérios de abort e plano de comunicação. Deploy só depois de autorização específica.
6. **Continuam bloqueados:** Meta real, publicação externa, Qwen real e provedores pagos.

Critério de saída da 3.9: release homologada com rollback provado — ou decisão explícita de adiar. **Nenhuma fase inicia automaticamente.**

Parecer final: **GO CONDICIONAL para continuar a homologação isolada; NO-GO para operação integral em produção. Fase 3.8 implementada e provada tecnicamente; homologação integral pendente.**
