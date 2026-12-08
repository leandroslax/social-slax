# Social SLAX — Fase 3.7

**06/11/2026 · America/Sao_Paulo · desenvolvimento e homologação isolados**  
**Produção preservada: 0.3.1 /005_editorial. Candidato nominal: 0.3.5-dev /010_automation37.**  
**Parecer: GO CONDICIONAL para continuidade da homologação isolada; NO-GO para implantação/ativação integral.**

## 1. Resumo executivo

Foram implementados o coordenador editorial isolado, o painel “Criar agora”, agendamento diário configurável, política simulada das07:00, pausa, cancelamento, regeneração com nova versão, aprovação de roteiro antes do render e invalidação de decisões dependentes. O motor passou a distribuir as cenas pela fala medida, sem preenchimento artificial planejado. Publicação externa continua indisponível por construção.

A regressão final teve **300 testes pytest aprovados**, sem skips/falhas, TypeScript e Vite aprovados. A suíte completa teve **seis Playwright aprovados**; após ajuste final da ação de regeneração, o fluxo afetado foi repetido e aprovado. Foram executados13 checks reais em PostgreSQL/Redis/Celery isolados, seis checks complementares em PostgreSQL sobre o coordenador final e36 verificações de um fluxo editorial com RSS e fontes sintéticos. Esses números são execuções distintas, não devem ser somados como um único pytest.

Foram gerados quatro MP4 originais sintéticos de15/30/45/60s no Mac, um MP4 de30s do fluxo editorial sintético e dois MP4 de15s em Linux por render/recuperação. Nenhum foi publicado; nenhum vídeo recebeu aprovação humana final por este trabalho. Decisões positivas de testes são fixtures explicitamente identificadas.

**A Fase3.7 não está integralmente homologada para operação editorial real.** Faltam aceite humano da qualidade, integração entre o coordenador e a entrega Meta real, contratos/permissões/credenciais Meta, teste Qwen real autorizado, ensaio prolongado de Beat/coleta/falhas e release/rollback com dados representativos. A proposta é utilizável para homologação isolada, não uma promessa de operação profissional autônoma às07:00.

## 2. Escopo, referências e arquitetura

Referências: [relatório3.6](RELATORIO_FASE3_6_SOCIAL_SLAX.md), [infraestrutura](docs/phase36/INFRA_AUDIT.md), [banco e filas](docs/phase36/DATABASE_QUEUE_VALIDATION.md), [editorial/integrações](docs/phase36/INTEGRATION_EDITORIAL_VALIDATION.md) e evidências anteriores. Foram inspecionados os módulos envolvidos de radar, estúdio, motor35, Instagram, segurança, modelos/migrations, Celery e frontend; não se realizou auditoria formal de cada linha de todos os projetos da EC2.

```mermaid
flowchart TD
  A[Beat isolado ou Criar agora] --> B[Run durável e quota diária]
  B --> C[Coletor RSS existente opcional]
  C --> D[Radar e fontes verificadas]
  D --> E[Pauta e roteiro extrativo versionado]
  E --> F[Aprovação humana da versão]
  F --> G[TTS local autorizado e render único]
  G --> H[MP4 e legendas / revisão de vídeo]
  H --> I[Revalidar fontes, versão, integridade e mídia original]
  I --> J[Política pausável / prazo 07:00]
  J --> K[Resultado simulado; published=false]
```

Sem fonte verificada ou aprovação atual de roteiro, o pipeline para. O prazo das07:00 não contorna essa aprovação pré-render. TTS precisa de autorização própria. Adaptadores pagos não foram habilitados. Não houve coleta externa real de notícias neste ensaio.

## 3. Implementado e testado em ambiente isolado

| Recurso | Comportamento e limite |
|---|---|
| Agendamento |Timezone America/Sao_Paulo; hora00–06/minuto configuráveis; Beat verifica a cada60s quando o motor isolado está habilitado. Uma execução automática diária, não um lote de N vídeos |
| Limites |Default3 admissões/dia, configurável1–10; inclui manuais/regenerações. Limites adicionais do motor35:20jobs/dia,10pendentes,3tentativas |
| Coleta |Opção explícita para reutilizar RSS/robots/SSRF/backoff/deduplicação existentes. Até6 fontes/orçamento180s; novos testes usam fixture do coletor, sem acesso externo |
| Seleção |Score editorial já existente, sem métricas inventadas. Top1 preservado; nas seleções seguintes do dia, preferência por categorias distintas. Somente fontes verificadas; cria pauta a partir de tendência confirmada quando necessário |
| Roteiro |Proposta extrativa conservadora, um trecho atribuído como alegação na automação, alvo15s. Fatos/opiniões/quatro tons continuam disponíveis no motor editorial existente; não há classificação semântica infalível ou redação livre validada |
| Aprovação pré-render |Decisão admin persistida, vinculada a versão, conteúdo, fontes, snapshot e declarações de direitos; revisão antiga/superada não libera render. Demonstração puramente técnica sem pauta permanece um caminho sintético separado |
| Invalidação |Mudança de fonte, declaração de direitos, snapshot, conteúdo/revisão, papel do revisor ou arquivo bloqueia decisões dependentes. Rechecagem também durante checkpoints do render |
| Criar agora |Admissão durável e dispatch assíncrono; falha do broker é sinalizada como recuperável. Jobs existentes não são considerados renderizados sem resultado |
| Duplicação |Chave idempotente por ator; mesma pauta ativa no dia reutiliza a execução mesmo com chaves diferentes; PostgreSQL serializa admissões |
| Regeneração |Endpoint dedicado cancela/fenceia trabalho ativo e cria execução nova. Aprovação não acompanha a nova versão; retentativa com a mesma chave é idempotente |
| Revisão |Roteiro e vídeo possuem decisões separadas. Rejeição/correção impedem avanço; confirmação de vídeo exige acknowledgment de que foi assistido |
| Prazo07:00 |Sem decisão de vídeo, só simula entrega se houver autorização explícita prévia da política, não pausada, e todos os gates atuais. Registra `human_approval=false`, nunca aprovação por silêncio |
| Agendado/pausa |Vídeo aprovado antes07:00 aguarda horário. Pausa bloqueia entrega inclusive de vídeo aprovado, por segurança. Dia editorial anterior expira; não publica fila antiga silenciosamente |
| Histórico |Eventos limitados na visualização e auditoria persistida; estados/logs/bloqueios visíveis. Eventos idênticos repetidos não geram spam de transições |
| Segurança |Autenticação, RBAC, Origin/CSRF existentes preservados; ambiente production bloqueia execução; nenhum provider pago ou saída social real |

A palavra “direitos” neste motor refere-se ao vínculo e à originalidade das **composições sintéticas** demonstradas. Não constitui licença jurídica para textos, imagens ou vídeos reais de terceiros. Autorizações documentais do painel anterior continuam separadas; a automação37 não os transforma em mídia original nem concede republicação.

## 4. Banco e APIs

Migration aditiva: [010_automation37_versioned_editorial.py](backend/migrations/versions/010_automation37_versioned_editorial.py), anterior009. Cria:

- `automation37_policy`: agenda, limite, pausa, consentimentos TTS/coleta/política de prazo e responsáveis.
- `automation37_runs`: chave/hash, dia editorial, pauta, pesquisa, roteiro, job e histórico.
- `automation37_decisions`: decisão, etapa, versão de roteiro/job, hash do vínculo, revisor e justificativa.

Preserva tabelas/dados anteriores, com FKs e unicidade ator/chave. Downgrade destrutivo bloqueado. Candidato:48 tabelas de aplicação +Alembic=49. **Nenhuma migration produtiva.**

| Endpoint | Finalidade |
|---|---|
| GET `/api/automation37/status` |Estado real da configuração isolada; não cria política em GET |
| POST `/api/automation37/policy` |Configuração/consentimentos auditados; admin |
| POST `/api/automation37/pause` |Pausa imediata da entrega simulada; admin |
| POST/GET `/api/automation37/runs` |Criar/listar execuções |
| POST `/api/automation37/runs/{id}/advance` |Reavaliar gates e solicitar processamento |
| POST `/api/automation37/runs/{id}/cancel` |Cancelar e fencear job ativo |
| POST `/api/automation37/runs/{id}/regenerate` |Nova execução/versão, sem carregar aprovação |
| GET `/api/automation37/bindings/{script_id}` |Hash atual de revisão; `job_id` opcional para vídeo |
| POST `/api/automation37/decisions` |Revisão de roteiro/vídeo; admin |
| POST `/api/instagram/reels/{id}/action` |Acrescenta `reconcile`, sempre mock |

Tasks novas: `slax.automation37.tick`, `slax.automation37.advance`; reutiliza `slax.production35.render`/manutenção e o coletor existente. O default da política é disabled/paused, sem autorização automática, TTS ou coleta. Os testes não habilitaram política na produção.

## 5. Arquivos criados/modificados e sincronização

[Inventário com hashes](docs/phase37/SOURCE_CHANGES.json): **nove arquivos existentes modificados e dez novos de implementação**, comparados aos196 arquivos registrados do candidato anterior.

Modificados:

- `backend/app/main.py`, `backend/app/worker.py`, `backend/migrations/env.py`.
- `backend/app/production35/{service,render,router}.py`.
- `backend/app/instagram/{api,reels}.py`.
- `frontend/src/Production35.tsx`.

Novos:

- `backend/app/automation37/{__init__,models,gates,service,router}.py`.
- Migration010 e `backend/tests/test_automation37.py`, `backend/tests/test_reconciliation37.py`.
- `frontend/src/Automation37.tsx`, `frontend/tests/zz_automation37.spec.ts`.

Helpers novos: `scripts/validate-phase37-{media,editorial,isolated}.py`. Coletores, métricas, raw logs, scripts complementares e bancos/mídias locais ficam em `private/phase37/`; evidências públicas filtradas em `docs/phase37/`. README, ROADMAP, ARCHITECTURE, DEPLOYMENT e relatório geral atualizados. Nenhuma dependência global ou modelo foi instalado.

O primeiro snapshot remoto serviu ao ensaio real de Celery/render/restore. Depois foram finalizados o alvo automático15s, deduplicação da pauta e regeneração. O complemento usou `source-final` novo, preservando o snapshot anterior, e conferiu **94/94 arquivos Python da aplicação** contra o workspace. Seus seis checks PostgreSQL cobrem o coordenador final. O worker do primeiro ensaio **não foi reconstruído nem declarado imagem final da revisão posterior**. Frontend/empacotamento completo não foram sincronizados ou implantados na EC2.

Produção mantém113/113 hashes iguais ao manifesto0.3.1. A diferença entre produção005 e candidato010 é intencional; não houve sobrescrita.

## 6. Testes e resultados reais

| Execução | Resultado |
|---|---|
| Pytest completo final |**300 passed**,0falhas/0skips,35,88s; wrapper36,97s |
| Novos testes37 incluídos no total |23 de automação/pacing/regeneração +5 de reconciliação; demais272 de regressão |
| Playwright completo |**6 passed**,0unexpected/0skipped/0flaky;48,47s |
| Playwright após ajuste final de regeneração |**1 passed**,4,77s, fluxo afetado; não soma novo teste distinto ao total6 |
| TypeScript |`tsc -b`, exit0,1,72s |
| Vite |Build exit0,1,36s do wrapper |
| PostgreSQL/Redis/Celery iniciais |**13 checks aprovados**,70,35s do ensaio completo incluindo restore |
| PostgreSQL complementar final |**6 checks aprovados**,metadata sem drift, unicidade sob4pedidos, aprovação/direitos e FK órfã |
| SQLite descartável |Upgrade010 e `alembic check`: sem novas operações/drift |
| Fluxo editorial real sintético |**36 checks aprovados**,14,02s; render30s em13,755s |
| Mídias |4amostras Mac +1editorial Mac +2renders Linux, decodificados na geração; QC extra em5 locais |
| Chrome reprodução |Play e seek dos4MP4 sintéticos; viewport390×844. Auth/download testados separadamente via API |

Os13 checks de integração comprovaram preservação de usuário005→010, concorrência de quatro admissões/umrun e dois claims/umlease, cancelamento com fencing, round-trip real do broker, render, integridade e ausência de aprovação automática, manutenção e recuperação. O complemento comprovou FKs e invalidação por mudança em direitos da fonte. Não há teste de falha total do host/HA ou outage prolongado do broker nesta rodada.

Relógio injetado:06:59,07:00,07:01; conversão UTC/Brasília, reinvocação sem duplicação, dia vencido, rejeição, correção, pausa, ausência de autorização, mudança de fonte/roteiro/mídia/direitos e papel revogado. Os contratos Qwen/OAuth e permissões herdados foram repetidos pela regressão completa, com mocks.

[Resultados](docs/phase37/TEST_RESULTS.json) · [PostgreSQL/filas](docs/phase37/ISOLATED_VALIDATION.json) · [complemento final](docs/phase37/FINAL_PG_VALIDATION.json) · [fluxo editorial](docs/phase37/EDITORIAL_FLOW.json).

## 7. Qualidade audiovisual

| Alvo | Duração medida | Fala original medida | Fator de tempo | Render Mac |
|---|---:|---:|---:|---:|
|15s |15,012667s |13,419s |0,895 |6,76s |
|30s |30,004333s |30,229s |1,008 |10,28s |
|45s |45,007s |43,648s |0,970 |14,13s |
|60s |60,010667s |56,289s |0,938 |18,16s |

Todos1080×1920, H.264/yuv420p, AAC48kHz,≈24fps, decode integral e SHA-256. SRT/ASS foram conferidos: erro SRT≤0,002s/ASS≤0,02s, cues dentro do arquivo. Quatro arquivos também reproduziram/seekaram no Chrome. Voz Mac: Luciana PT-BR existente; no Linux isolado, eSpeak PT-BR existente.

O novo motor mede todas as seções antes de compor, distribui o tempo proporcionalmente e rejeita tempo de fala incompatível: fator<0,8 ou>1,8. As amostras não precisaram dessa aceleração máxima. Preenchimento artificial planejado passou de≈20,94s no antigo45s para **zero** nas amostras novas. Baixa amplitude em janelas200ms/−40dBFS:1,3–2,6% nas quatro amostras;0% na fixture editorial30s. São indicadores técnicos, não uma avaliação perceptual nem promessa de retenção.

As legendas continuam proporcionais por grupos, não alinhamento ASR/palavra. O visual é demonstrativo (formas/cores originais); não foi convertido em reportagem cinematográfica. Naturalidade, pronúncia, legibilidade de todas as cenas e identidade profissional **aguardam escuta/revisão humana**. O vídeo editorial teve sua fonte alterada deliberadamente ao final para testar invalidação, portanto é artefato histórico de teste, não conteúdo elegível atual.

[Amostras e caminhos locais](docs/phase37/MEDIA_RESULTS.json) · [QC](docs/phase37/MEDIA_QC.json) · [reprodução](docs/phase37/BROWSER_PLAYBACK.json) · [frame](docs/phase37/synthetic-frame.png).

## 8. Qwen e Instagram

**Qwen:** reutilizado o adaptador existente, timeout30s, contexto padrão4000caracteres, saída≤256tokens, temperatura0,1, exclusão via Redis. IDs desconhecidos/duplicados/texto extra e falhas são rejeitados. O modelo identificado na3.6 foi Qwen3-Coder-30B-A3B-Instruct-Q4_K_M, parallel1, loopback/socket privado. Nesta fase houve health200/PID preservado, **zero inferências nossas e nenhum modelo novo**. O [plano controlado](docs/phase37/QWEN_CONTROLLED_PLAN.json) prevê uma chamada futura≤128tokens, sem retry, janela coordenada e guardas, **não executada nem autorizada implicitamente**. Lock Social não coordena consumidores de outros projetos.

**Instagram:** OAuth/cofre/permissões/expiração/revogação e ciclo de Reel continuam mocks, sem AppID/Secret reais exigidos. O novo reconciliador só aceita MockTransport e recibo exato de operação/container/conta/geração; resultado desconhecido/not_found não autoriza novo POST. Cinco casos novos cobrem sucesso simulado idempotente, incerteza, ausência, divergência e indisponibilidade, sempre GET em protocolo de fixture.

`reconciliation.invalid/mock-only` **não é endpoint oficial Meta**. É a fronteira de contrato para preparar reconciliação futura; nunca foi promovida a endpoint utilizável em rede. Versãov25.0 continua fixture histórica, não recomendação vigente. Contratos/permissões/endpoints reais devem ser reconfirmados na documentação oficial quando a conta/App estiver disponível; o bloqueio de acesso à documentação observado3.6 permanece uma pendência não resolvida aqui.

O coordenador37 registra a decisão/resultado local simulado; o ciclo mock Reels anterior é testado separadamente. **Não existe ligação produtiva completa entre Run37, ativos/direitos dos vídeos novos e transporte Meta real.** Nenhum conteúdo saiu do sistema. Mídias reais de terceiros não foram utilizadas.

## 9. Infraestrutura preservada e recursos

PerfilAWS `slaxai` autenticado; mesma EC2 `i-0dce308878f46f79d`, us-east-1. Leitura final **06/11,14:42:58BRT**:

- HTTPS/HTML, live/readiness, Qwen e OpenJarvis:200; API0.3.1; PostgreSQL005_editorial em consulta READ ONLY; RedisPONG.
-54containers da baseline conservaram IDs/imagens/StartedAt/estados/restarts/portas. Nginx/Qwen/OpenJarvis conservaram propriedades observadas e configurações Nginx preservaram hashes.
-59containers cadastrados ao final:29ativos; cinco novos testes37 encerrados. Oito serviços históricos Social continuam saudáveis. Serviços de outros projetos não foram reiniciados.
- Namespace exclusivo `slax-social-hom37-6f012caa`, rede interna sem porta pública, volumes novos próprios. Nenhum prune/remoção/alteração de rede compartilhada, DNS, SG ou certificado.

| Medição | Resultado e escopo |
|---|---|
| CPU host antes/depois, janelas2s |12,03% /3,58%; inclui demais projetos |
| RAM disponível antes/depois |12,16GiB /12,13GiB |
| RAM disponível mínima do monitor isolado |11,60GiB |
| Pico amostrado de RAM dos testes somados |380,46MiB,17amostras; não pico contínuo |
| Pico amostrado de CPU dos testes somados |54,8% de um núcleo lógico; não54,8% do host inteiro |
| Limites do primeiro ensaio |PG384MiB/0,5CPU; Redis128MiB/0,25CPU; tools e worker512MiB/0,5CPU cada; total1.536MiB/1,75CPU |
| Complemento final |PG próprio +tools512MiB/0,5CPU; sem worker/Redis/inferência; não coberto pelo primeiro monitor |
| Disco livre EC2 ao final |132,80GiB |
| Pytest Mac |36,97s,41,04sCPUuser+11,71sCPU sys; maiorRSSfilho≈205,56MiB |
| TypeScript/Vite Mac |1,72s/1,36s; maiorRSSfilho≈407,30/434,61MiB |
| Arquivos privados locais na consolidação |≈53,62MiB aparentes; inclui PCM, vídeos, logs e capturas preservadas |

Sem abort de capacidade/OOM no primeiro ensaio. Swap continua em uso no host; baixa carga pontual não comprova capacidade sob pico. Running/healthcheck não substituem SLA/auditoria funcional de todos os outros projetos. RegraSG10051aberta/rootIAM e serviços systemd falhos documentados3.6 não foram modificados.

[Preservação](docs/phase37/PRESERVATION.json) · [recursos](docs/phase37/RESOURCES.json) · [snapshot final](docs/phase37/INFRA_READONLY_AFTER.json).

## 10. Backup e rollback

Dump **sintético**, schema010,131.913bytes, restaurado em outra base do mesmo PostgreSQL descartável: **49tabelas com contagens/hashes iguais**. Produção nunca foi destino de teste de escrita. Esse dump precede as fixtures complementares finais, não representa backup produtivo atualizado.

As mídias sintéticas do namespace foram preservadas e submetidas a backup/restauração separados por hash: [evidência](docs/phase37/MEDIA_BACKUP_RESTORE.json). Nada foi removido. Restore no mesmo host não comprova recuperação de desastre do EBS.

[Plano completo](docs/phase37/OPERATION_AND_ROLLBACK.md): backup consistente de banco/configuração/mídias, restore isolado, retenção de imagens/digests/configuração0.3.1 e ensaio de compatibilidade005→010. Não executar downgrade; não restaurar automaticamente sobre produção. Rollback de código após migration depende de compatibilidade comprovada; restore exige avaliaçãoRPO/perdas e autorização específica. Não foi realizado deploy, backup produtivo novo ou ensaio representativo de rollback0.3.1↔010.

## 11. Custos efetivos e futuros

- Qwen real:0chamadas; tokens reais não aplicáveis.
- OpenAI/imagem/vídeo/TTS pagos:0chamadas; Instagram real:0escritas/publicações.
- **Consumo externo efetivo de APIs geradoras: US$0.** Tokens fictícios de mocks não são faturamento.
- EC2/EBS/SSM/hospedagem existentes não foram apurados; não são declarados gratuitos. Pequenos volumes/backups exclusivos de testes consomem armazenamento existente, sem compra de créditos/instância adicional.

Não há estimativa monetária confiável para APIs futuras sem provedor, tarifa vigente, volume, tokens e orçamento aprovados. Planejar separadamente custo por roteiro, segundos de mídia/TTS, retentativas, armazenamento e tráfego, com teto por tarefa/dia/mês. Preparar adaptador ou política não autoriza despesa.

## 12. Problemas encontrados e correções

1. **Pausas do motor antigo:** cenas com duração fixa preenchiam silêncio. Agora distribuição por fala medida, guardas de densidade e testes negativos; quatro durações renderizadas/decodificadas.
2. **Roteiro sem aprovação pré-render:** implementados vínculos versionados, revisão admin, bloqueios no enqueue/checkpoints e rechecagem na revisão técnica do vídeo.
3. **Duplicidade entre chaves diferentes:** deduplicação da mesma pauta ativa com lock PostgreSQL; regeneração separada com fencing e nova versão. Quatro admissões simultâneas testadas em banco real.
4. **Publicação incerta:** novo protocolo mock de reconciliação correlacionada, sem reenvio. Transporte/recibo remoto real permanece pendente.
5. **TTS Mac sob sandbox:** primeira tentativa produziu WAV sem duração; validação bloqueou os quatro arquivos. Repetição com acesso ao serviço de voz local já instalado passou. Arquivos/tentativas inválidos preservados, não promovidos a vídeos válidos.
6. **Ordem Playwright:** novo teste inicialmente criou conta antes do teste que exige primeiro acesso; uma falha real foi preservada em log. Renomeado para executar depois do fluxo bootstrap, sem remover a asserção; suíte6/6 passou.
7. **Screenshot móvel durante transição:** a primeira captura pegou sidebar em movimento; teste passou a aguardar seu fechamento/renderização. Capturas finais foram inspecionadas.
8. **Higiene de helpers:** ajustes de imports/formatação; aviso preexistente Starlette/httpx e depreciação `audioop` do QC privado permanecem documentados. Não houve nova dependência de produção para QC.

## 13. Pendências, riscos e critérios de aceite

| Critério | Situação |
|---|---|
| Regressão, desktop/mobile, TS/build |PASS no escopo local descrito |
| Migration010/FKs/concorrência |PASS em PostgreSQL sintético, sem drift |
| Redis/Celery/render/recuperação |PASS nos cenários executados; não HA/outages prolongados |
| Aprovação pré-render e invalidação |PASS com decisões sintéticas de teste |
| Prazo07:00/pausa/rejeição/idempotência |PASS em relógio simulado; não operação noturna longa |
| Perfil técnico de15/30/45/60 |PASS; qualidade editorial humana PENDENTE |
| Qwen real |BLOQUEADO por autorização específica; mocks PASS |
| Meta real |BLOQUEADO por cadastro/credenciais/contratos/transporte; mocks PASS |
| Publicação real desabilitada/produção preservada |PASS |
| Release final/restore representativo/rollback |NÃO TESTADOS; impedem deploy |

Pendências técnicas explícitas:

- Aceite humano de pronúncia/ritmo/imagens, revisão de legendas e amostras reais autorizadas. Não há alinhamento palavra a palavra nem qualidade profissional comprovada.
- Beat prolongado, janela de madrugada real e coordenação de pico com outros motores/projetos. Locks atuais não são exclusão global do host ou de todos os clientes Qwen.
- Rejeição/correção de vídeo pelo endpoint de decisões exige vínculo de revisão válido. Se a fonte/arquivo já estiver inválido, o avanço fica bloqueado e o cancelamento continua disponível; revisão histórica independente desses gates ainda não existe.
- Recuperação completa de coleta interrompida após registro do job; hoje pode permanecer bloqueada e exigir inspeção/regeneração. Falha total do host/broker/disco não homologada nesta fase.
- Candidato completo final não foi empacotado/homologado como imagem de release; primeiro worker de teste precede ajustes finais do coordenador, qualificados no inventário.
- Unificar, numa futura integração homologada, Run37→versão de vídeo→Asset/direitos documentais→ReelOperation→recibo remoto, preservando aprovações independentes. Simulação local não é confirmação remota.
- Direitos de textos/mídias reais, poderes do autorizante e autenticidade documental exigem revisão; não são provados por metadados sintéticos.
- Qwen real e Meta real somente após autorização/configuração/homologação específicas. Sem coleta real nesta rodada, diversidade/qualidade editorial em fontes vivas não foi medida.
- Release, menor privilégio/grants, backup representativo, RPO/RTO e compatibilidade0.3.1/schema010 continuam gates próprios.

## 14. Validação pelo usuário e próximo passo

1. Abrir as [capturas desktop](docs/phase37/automation-desktop.png) e [mobile](docs/phase37/automation-mobile.png). São da interface local com contrato explícito de simulação, não do site produtivo atualizado.
2. Consultar os caminhos das quatro amostras em [MEDIA_RESULTS.json](docs/phase37/MEDIA_RESULTS.json) e assistir/ouvir os MP4. Todos continuam sem aceite humano. O domínio produtivo ainda não contém esta fase.
3. Em homologação isolada configurada, entrar como admin, acessar Estúdio, conferir default paused/desautorizado e usar “Criar agora”. Sem fonte verificada verá bloqueio; com fonte válida verá o roteiro para revisão.
4. Revisar a versão/fontes/justificativa antes de aprovar roteiro; conceder consentimento TTS somente no ambiente isolado. Após render, assistir e decidir vídeo separadamente. Testes de deadline usam fixtures/relógio injetado; não mudar relógio da EC2.
5. Revisar riscos e [plano operacional](docs/phase37/OPERATION_AND_ROLLBACK.md) antes de solicitar qualquer implantação ou integração real.

**Próxima recomendação:** fechar as pendências de homologação/integração acima, depois preparar uma release concreta com backup/rollback ensaiados. **Não iniciar outra fase, implantar, inferir no Qwen ou publicar automaticamente por causa deste relatório.**

Parecer final: **GO CONDICIONAL para continuar homologação isolada; NO-GO para operação integral em produção. Fase3.7 com implementação e provas técnicas entregues, homologação integral pendente.**
