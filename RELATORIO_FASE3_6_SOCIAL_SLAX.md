# Social SLAX — Relatório consolidado da Fase 3.6

**Etapa4: consolidação, critérios de aceite e plano futuro de implantação**  
**Data:** 06/11/2026, America/Sao_Paulo.  
**Parecer final: NO-GO para implantação/ativação integral do candidato.**

## 1. Resumo executivo

A Fase3.6 comprovou controles importantes do candidato **0.3.5-dev/schema009**: migrations PostgreSQL005→009 em bancos sintéticos, preservação de dados, Redis/Celery reais isolados, idempotência, concorrência, cancelamento, timeout, recuperação, restauração e controles de autenticação/direitos. A rodada atual repetiu **272 testes pytest e5 fluxos Playwright**, sem falhas, skips ou flakiness, além de TypeScript/Vite aprovados. Os sete MP4s sintéticos selecionados — cinco locais e dois na EC2 — passaram novamente por hash e decodificação integral.

A produção observada permanece **0.3.1 /005_editorial**, com oito serviços Social saudáveis. Os54 containers cadastrados conservaram identidade/início/estado/reinícios em relação à etapa3;29 estão ativos e os sete containers de homologação continuam parados. Nginx, Qwen e OpenJarvis foram preservados. **Nenhuma implantação, migration produtiva, restart compartilhado, inferência Qwen ou publicação real foi executada.**

O parecer é **NO-GO para a entrega integral**, apesar dos testes aprovados, porque faltam funcionalidades e provas essenciais:

- Aprovação independente do roteiro antes do render e gate editorial completo com fontes/direitos atuais.
- Ritmo/qualidade audiovisual e aceite humano; o vídeo45s de teste contém cerca de21s de preenchimento.
- Transporte/contratos/permissões Meta reais e reconciliação de resultados `uncertain`.
- Autorização e homologação de uma inferência real Qwen, caso se pretenda ativá-lo.
- Imagens finais de release, restauração de dados representativos, compatibilidade de rollback0.3.1↔009 e capacidade/coexistência operacional.

Este parecer **não recomenda parar a produção0.3.1**. Ela deve continuar no estado atual. Também não autoriza um deploy parcial ou a ativação de integrações desabilitadas. A passagem para GO/GO CONDICIONAL exige nova avaliação de uma release concreta após os gates abaixo. A Fase3.7 não foi iniciada.

## 2. Escopo e evidências

O relatório consolida as etapas1–3 e distingue seus ensaios históricos dos testes repetidos nesta etapa4:

| Etapa | Entrega | Evidência |
|---|---|---|
|1 |Inventário, capacidade, versão/schema, hashes e riscos, somente leitura |[INFRA_AUDIT.md](docs/phase36/INFRA_AUDIT.md) |
|2 |PostgreSQL/Redis/Celery exclusivos, concorrência, recuperação e restauração sintéticas |[DATABASE_QUEUE_VALIDATION.md](docs/phase36/DATABASE_QUEUE_VALIDATION.md) |
|3 |Qwen metadata sem inferência, fluxo editorial, qualidade e contratos Meta mock |[INTEGRATION_EDITORIAL_VALIDATION.md](docs/phase36/INTEGRATION_EDITORIAL_VALIDATION.md) |
|4 |Nova regressão local, revalidação de arquivos, observação produtiva e parecer |[Resultados atuais](docs/phase36/stage4/TEST_RESULTS.json) |

Os46 checks da etapa2 e34 do fluxo da etapa3 **não são somados novamente aos272 pytest atuais** como se fossem todos da mesma execução. As duas falhas de fixtures da etapa2 permanecem documentadas; foram corrigidas sem modificar a aplicação, e as repetições passaram. Mocks não foram apresentados como integração externa real.

## 3. Estado real da infraestrutura

Leitura atual: **06/11/2026,13:07:36 de Brasília**. Perfil `slaxai` válido, instância documentada `i-0dce308878f46f79d`, `us-east-1`, m6i.2xlarge,8vCPU. Nenhuma instância nova ou serviço pago contratado.

| Item | Resultado observado |
|---|---|
| Domínio/HTML |HTTPS200, validação TLS normal |
| API live |HTTP200, versão0.3.1 |
| API readiness |HTTP200 |
| PostgreSQL Social |17.11, schema005_editorial, consultado em transação READ ONLY |
| Redis Social |PONG; duas listas de fila consultadas sem escrita |
| Nginx |active, PID2383149 e início preservados; hashes das configurações iguais |
| Qwen |health200, PID1654762 e início preservados; nenhuma inferência |
| OpenJarvis |HTTP200, PID1280 e início preservados |
| Containers |54 cadastrados,29 running; sete de homologação parados |
| Serviços Social |Oito running/healthy |
| Fontes produtivas comparadas |113/113 hashes iguais ao manifesto de implantação0.3.1 |

LLEN0 nas listas `slax-social`/`slax-video` não comprova ausência de tarefas ativas, reservadas ou atrasadas. Nenhum broadcast Celery ou teste de escrita foi enviado ao broker produtivo. Readiness e processos preservados não constituem monitoramento contínuo de SLA dos outros projetos.

[Snapshot atual](docs/phase36/stage4/INFRA_READONLY.json) · [Preservação](docs/phase36/stage4/PRESERVATION.json) · [Inventário completo](docs/phase36/stage4/SERVICE_INVENTORY.md).

### Oito serviços permanentes Social SLAX

| Serviço | Imagem atual | ID curto | Saúde | Função |
|---|---|---|---|---|
| api |slax-social-api:0.3.1 |ff0359c480f1 |healthy |APIs/RBAC/dados |
| worker |slax-social-api:0.3.1 |f5190eb7b747 |healthy |Fila editorial/pesquisa |
| scheduler |slax-social-api:0.3.1 |9cb12b96afca |healthy |Agendador existente |
| qwen-bridge |slax-social-api:0.3.1 |17d245f28db7 |healthy |Socket privado para Qwen |
| video-worker |slax-social-studio:0.3.1 |c35b31dfeb08 |healthy |Fila de mídia |
| web |slax-social-web:0.3.1 |dc66a4a39cd9 |healthy |Frontend/proxy próprio |
| db |postgres:17-alpine |8eac4f64100e |healthy |PostgreSQL privado |
| redis |redis:7.4-alpine |8d741d993963 |healthy |Redis privado |

A tarefa `migrate` encerrada com exit0 é pontual, não um nono serviço permanente. Os21 outros containers ativos pertencem a operações/pesquisa, analytics/Airflow, trading, Robin/Ollama, Gitea, Vaultwarden, acesso remoto e Zabbix. Alguns não possuem healthcheck; running não atesta funcionamento completo. O inventário detalha também containers antigos encerrados, volumes e redes nas evidências da etapa1. Os novos recursos da etapa2 foram preservados, sem prune/limpeza.

## 4. Versão, código, migrations e dependências

Backend e frontend locais identificam **0.3.5-dev**. O manifesto de196 arquivos do candidato continua íntegro. Foram acrescentados helpers de validação nas etapas anteriores, sem alterar esses196 arquivos de implementação.

| Comparação atual | Iguais | Diferentes | Ausentes no alvo |
|---|---:|---:|---:|
| Produção versus manifesto0.3.1 |113 |0 |0 |
| Produção versus candidato local,196 arquivos |83 |26 |87 |

Essas diferenças refletem releases distintas; **não foram corrigidas por sobrescrita**. Na etapa1, o workspace remoto3.4 conferiu173/173 hashes contra seu próprio manifesto, incluindo `backend/app/editorial/models.py`. Essa conferência3.4 é histórica, não uma sincronização3.5 nova. [Comparação atual individual](docs/phase36/stage4/VERSION_SOURCE_COMPARISON.json).

Migrations pendentes **na produção**, já ensaiadas em PostgreSQL sintético:

1. `006_generation`: geração/cache/consentimentos e orçamento mensal simulado; acrescenta campo nullable a reservas antigas.
2. `007_platform`: ativos, direitos, filas, publicações e controles da plataforma.
3. `008_instagram_editorial`: OAuth/contas/operações mock e planejamento editorial.
4. `009_production35`: versões de roteiro e jobs do novo motor.

Produção005 tem22 tabelas com Alembic; candidato009 tem46, das quais45 de aplicação. Nenhuma dessas quatro migrations foi executada na produção nesta fase. [Arquivos, revisões e hashes](docs/phase36/stage4/PENDING_MIGRATIONS.json).

Dependências/gates pendentes: grants/roles mínimos da aplicação nas tabelas novas, imagem final de API/web/worker com lockfiles, ferramentas de mídia/fontes/TTS adequadas ao Linux, armazenamento privado e quotas, chave externa/cofre e contratos Meta reais, coordenação de filas/motores e backup/rollback. A imagem de desenvolvimento reutilizada com dependências3.4 em mount RO não é prova de empacotamento final.

**O motor3.5 atualmente bloqueia execução em `ENVIRONMENT=production`. Não contornar essa proteção mudando produção para test/development.** A ativação produtiva exige desenho/implementação e homologação próprios. Se as correções acrescentarem migrations depois009, repetir os ensaios para o novo alvo concreto; não executar um `upgrade head` não revisado.

## 5. Testes locais repetidos na etapa4

| Execução real | Resultado | Duração |
|---|---|---:|
| pytest backend completo |**272 passed**,0 falhas,0 skips; aviso preexistente Starlette/httpx |36,63s do pytest;38,80s do wrapper |
| Playwright |**5 passed**,0 unexpected,0 skipped,0 flaky |99,68s totais do runner |
| TypeScript |`tsc -b`, exit0 |2,73s |
| Vite6.4.5 |Build exit0,1639 módulos |1,90s interno;2,35s do wrapper |
| Mídia local existente |5 hashes/probes/decodes completos aprovados |3,25s |
| Mídia sintética preservada na EC2 |2 hashes/probes/decodes completos aprovados |Não usada como benchmark |

Playwright exercitou primeiro acesso/pautas, Instagram mock/fila, plataforma/direitos, motor35 e revisão/revogação de autorização em Chrome, incluindo viewport móvel. São servidores locais e fixtures, não login/testes de escrita na produção. TypeScript rodou com a configuração strict/noEmit existente. Build: JS353,50kB/gzip103,20kB; CSS37,38kB/gzip8,96kB.

Logs/JUnit e saída JSON Playwright estão em `private/phase36-stage4/`. Foram preservadas cópias privadas de19 screenshots anteriores antes da reexecução; quatro capturas atuais estão no diretório de evidências. Não foram alteradas expectativas para forçar sucesso.

[Resultados estruturados](docs/phase36/stage4/TEST_RESULTS.json) · [Painel móvel](docs/phase36/stage4/panel-mobile.png) · [Direitos desktop](docs/phase36/stage4/rights-desktop.png) · [Estúdio desktop](docs/phase36/stage4/studio35-desktop.png) · [Estúdio móvel](docs/phase36/stage4/studio35-mobile.png).

## 6. PostgreSQL, Redis, Celery e recuperação — consolidação

**Etapa2, homologada no ambiente sintético:**5 checks de migrations/integridade,38 de integração e3 do Redis. PostgreSQL preservou todas as colunas/linhas originais de005→009, sem drift. O complemento preservou19 registros em17 tabelas preenchidas, incluindo orçamento/reserva e lease legado. FKs validadas e órfão rejeitado.

Quatro pedidos simultâneos geraram um único job; dois claims e dois workers respeitaram uma admissão global no pipeline35. Cancelamento, perda de filho prefork, hard timeout e fencing de lease antigo foram exercitados. A recuperação gerou dois vídeos reais sintéticos, revalidados nesta etapa4.

Dump sintético125.384bytes restaurado em outro banco:94 registros de aplicação em45 tabelas com contagens/hashes iguais, schema009 e FKs válidas.39 arquivos de mídia restaurados com hashes iguais. O lock do mesmo diretório impediu um segundo render entre host/container.

**Limites:** timestamps de lease foram envelhecidos em fixtures; Redis foi interrompido sem job ativo; manutenção foi invocada explicitamente, sem Beat longo. Isso não valida HA, falha completa do host/disco, todos os cenários de partição/unacked ou coordenação com renderizadores legados/Qwen. Backup/restauração produtiva e rollback da nova release não foram ensaiados. Nesta etapa4 esses testes de escrita não foram repetidos na EC2; os bancos de homologação continuam parados.

## 7. Qwen

Serviço existente identificado na etapa3: **Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf**, servidor compatível llama.cpp,4 threads, contexto8192,parallel1, loopback8080 e socket `/run/qwen/social.sock`,0660/UID-GID10001. Health/model metadata/socket foram consultados somente por GET. RSS≈17,32GiB, MemoryCurrent≈17,45GiB; sem teto explícito de CPU/RAM no serviço observado.

**Homologado:** saúde/configuração/socket no escopo de leitura. **Parcialmente homologado:** adaptador por contratos mock. **Bloqueado:** inferência real sem autorização específica. O plano de uma chamada controlada, saída128 tokens, timeout30s e guardas de capacidade está preparado, **não executado**. [Plano](docs/phase36/stage3/QWEN_CONTROLLED_TEST_PLAN.json).

O adaptador só ordena IDs e o montador é extrativo; isso não comprova redação jornalística livre. O lock Social não coordena todos os projetos. Baixa CPU em uma amostra não comprova janela exclusiva; modelo orientado a código pelo nome não atesta qualidade editorial. Nenhum modelo novo ou inferência nesta fase.

## 8. Instagram

OAuth/state/CSRF, cofre, expiração/revogação, permissões, ciclo de Reel e falhas passaram com **HTTP MockTransport**. O código não dispõe de transporte real habilitável por mera inclusão de credenciais; produção bloqueia inclusive os mocks. A publicação simulada permanece `published=false`.

`uncertain` impede reenvio, mas **não reconcilia o resultado remoto**. Polling de processamento não substitui essa reconciliação. Não publicar enquanto faltar prova de resultado/antiduplicação no transporte real.

A revisão oficial da etapa3 foi parcial: páginas Meta bloqueadas/inacessíveis; coleção oficial consultada distingue os fluxos de login, mas não homologa todos os contratos Instagram Login. `v25.0` é fixture, não versão vigente recomendada. App ID/Secret/permissões/conta real, redirect HTTPS, mídia temporária segura, rate limits, expiração/reautorização e homologação externa continuam gates. Não foram lidos segredos nem enviadas escritas externas.

[Revisão e limites](docs/phase36/INTEGRATION_EDITORIAL_VALIDATION.md) · [Documentação consultada e bloqueios](docs/phase36/stage3/META_DOCUMENTATION_REVIEW.json).

## 9. Qualidade audiovisual e fluxo editorial

Nesta etapa4 foram lidos/verificados, sem gerar novos vídeos:

- Quatro demonstrações locais originais de15/30/45/60s da entrega anterior.
- Vídeo45s do fluxo sintético da etapa3.
- Dois vídeos15s de recuperação da etapa2 preservados na EC2.

Todos os sete passaram em integridade e decode integral; perfil técnico1080×1920/H.264/AAC confirmado. São sete caminhos e seis hashes distintos: as duas recuperações utilizam a mesma fixture deliberadamente; a contagem não representa sete conteúdos/notícias distintos. A verificação remota usou uma thread/baixa prioridade, com guardas de RAM/carga. Nenhum artefato aprovado ou backup foi removido. [Arquivos locais](docs/phase36/stage4/MEDIA_LOCAL_VALIDATION.json) e [arquivos remotos](docs/phase36/stage4/INFRA_READONLY.json).

A etapa3 validou quatro tons de roteiro com fatos/alegações/opiniões atribuídos a trechos, bloqueio de invenção/citação sem evidência e invalidação por alteração de fontes. RSS/fontes eram **sintéticos identificados**, não notícias ou confirmações humanas reais. Roteiros foram determinísticos, sem Qwen real.

O vídeo45s tem11 cues SRT/ASS, erro de arredondamento ASS≤0,005s e áudio Luciana pt_BR,48kHz. A reprodução Chrome local passou; não é teste em Instagram, Safari/iOS/Android físicos ou painel candidato implantado. Sincronia é por grupos proporcionais dentro da fala medida, não ASR/palavra a palavra.

**Impedimentos editoriais:** não há aprovação independente persistida do roteiro antes do render; `approve_demo` verifica arquivo/hash/ack e não representa revalidação completa de fontes/direitos. O vídeo45s contém24,064s de fala e20,936s de padding, com longas pausas. Qualidade profissional e aceite humano continuam pendentes; integridade técnica não é aprovação editorial. Nenhum dos arquivos recebeu nova aprovação humana nesta etapa.

## 10. Segurança e direitos autorais

Autenticação, RBAC, Origin/CSRF, auditoria, evidências por hash, revogação/expiração, origem de mídia e escopo/rede de autorização foram testados em fixtures. Palavra-chave isolada não concede direitos. Autorizações antigas sem vínculo documental não são promovidas automaticamente. Os testes não certificam juridicamente autoria, consentimento ou autenticidade documental.

O gate editorial precisa vincular **versão de roteiro/vídeo, fontes atuais e direitos compatíveis**, preservando histórico e invalidando aprovação por edição/revogação. Aprovação de demo, roteiro ou direitos isoladamente não autoriza publicar. Esse gate integrado ainda não está demonstrado no pipeline35.

Riscos de infraestrutura conhecidos: regra SG10051/TCP para `0.0.0.0/0` reconfirmada nesta etapa; sua necessidade deve ser revista pelo responsável Zabbix, sem alteração automática. Principal root foi identificado na etapa1; uso operacional de menor privilégio é recomendado. Dois serviços systemd em falha foram registrados na etapa1, fora do Social; não foram corrigidos nem reavaliados integralmente agora. Running sem healthcheck e endpoints200 não equivalem a auditoria de segurança/SLA de todos os projetos.

## 11. Classificação de integrações

| Integração/componente | Classificação | Escopo/limite |
|---|---|---|
| PostgreSQL005→009 |**Homologada** |Sintético, FKs e dados legados representativos |
| Redis/Celery |**Homologada** |Cenários isolados de concorrência/cancelamento/recuperação |
| Backup/restauração sintética |**Homologada** |Não substitui restauração produtiva |
| Restauração/rollback de release com dados produtivos |**Não testada** |Gate obrigatório antes de migration produtiva |
| Auth/RBAC/CSRF/auditoria |**Homologada** |No escopo de testes; não WORM/SLA integral |
| Qwen saúde/socket |**Homologada** |Somente leitura |
| Qwen adaptador |**Parcialmente homologada** |Mocks/ordenação de IDs |
| Qwen inferência real |**Bloqueada** |Sem autorização/amostra |
| Instagram OAuth/cofre |**Parcialmente homologada** |Mocks, não conta/permissões reais |
| Instagram escrita real |**Bloqueada** |Transporte e homologação ausentes |
| Reconciliação Instagram incerta |**Bloqueada** |Não implementada |
| Motor audiovisual técnico |**Homologada** |Originais sintéticos e perfil de arquivo |
| Qualidade audiovisual profissional |**Parcialmente homologada** |Pacing/escuta/aceite humano pendentes |
| Aprovação pré-render de roteiro |**Bloqueada** |Não implementada |
| Direitos e decisões do painel |**Parcialmente homologada** |Controles testados; gate integrado pendente |
| Direitos de mídias reais de terceiros |**Não testada** |Nenhuma mídia real de terceiro foi utilizada |
| Frontend desktop/mobile |**Homologada** |Chrome/viewport móvel; não dispositivos físicos |
| Imagem final/configuração produtiva |**Não testada** |Não confundir build Vite com build Docker de release |
| Coexistência de motores/Qwen sob pico |**Não testada** |Não há lock global para todos os projetos |

[Classificação estruturada](docs/phase36/stage4/INTEGRATION_STATUS.json). “Homologada” nesta tabela sempre conserva o limite indicado, não significa integração produtiva completa.

## 12. CPU, RAM e armazenamento consolidados

| Escopo/data | Medição | Limite de interpretação |
|---|---|---|
| EC2 atual, leitura etapa4 |CPU10,73% em2s, load≈0,39/0,37/0,45; RAM disponível≈12,20GiB; swap usada≈9,73GiB; disco livre≈132,91GiB |Ponto no tempo, não capacidade em pico |
| Etapa2,137 amostras/~554s |CPU host pico28,96%; memória Docker somada dos testes pico508,31MiB; RAM disponível mínima12,24GiB |Inclui outros projetos no host; pico amostrado |
| Limites da etapa2 |Principal1792MiB/2,25CPU; complemento640MiB/0,75CPU após parar o principal |Tetos, não reservas ou consumo atual |
| Armazenamento etapa2 |≈138,75MiB alocados em diretórios/volumes próprios finais |Inclui backups/restaurações preservados; não imagens preexistentes |
| Qwen etapa3 |RSS≈17,32GiB; serviço≈17,45GiB; CPU0% numa amostra2s |Modelo já residente; não custo de inferência nova |
| Render local45s etapa3 |≈76,3s; CPU filhos25,71s; maior RSS de filho119,23MiB |Mac; concorrente à suíte, não benchmark EC2 |
| pytest atual |38,80s wall;39,69s user+13,20s sys; maior RSS de filho≈178,89MiB |Não soma de toda a árvore |
| TypeScript atual |2,73s; maior RSS de filho≈308,03MiB |Mac |
| Vite atual |2,35s wrapper; maior RSS de filho≈267,69MiB |Mac |
| Playwright atual |99,68s totais |CPU/RAM totais do navegador não medidos |

As métricas de etapas, máquinas e janelas diferentes não foram somadas como se representassem consumo simultâneo. Os testes nesta etapa4 não geraram novos vídeos; apenas decodificaram arquivos existentes. Nenhuma quota de Qwen/Nginx/outros projetos foi modificada. Não se garante operação prolongada sob pico com essas amostras.

## 13. Custos efetivos e projeções

| Item | Efetivo observado |
|---|---|
| Qwen real |0 chamadas nossas de inferência; tokens reais não aplicáveis |
| OpenAI |0 chamadas pagas |
| Imagem/vídeo/TTS pagos |0 chamadas |
| Instagram real |0 publicações/escritas |
| API de geração externa |**US$0** de consumo |
| EC2/EBS/SSM existentes |Não apurado; não declarado gratuito ou US$0 |

Tokens/respostas de mocks não foram faturamento. Foram reutilizados modelos, vozes, imagens Docker e bibliotecas existentes; não houve nova instância, compra de créditos ou publicação. Recursos locais/EC2 medidos são consumo técnico, não cotação.

**Projeções separadas do efetivo:**

- Cenário atual, integrações pagas bloqueadas: consumo autorizado de APIs geradoras permanece zero; hospedagem existente continua com sua contabilização normal, não consultada aqui.
- Qwen local: API externa pode continuar sem cobrança por token, mas custo/capacidade da EC2 e duração real precisam ser medidos numa chamada autorizada; não há estimativa confiável de throughput ou tempo por roteiro.
- Providers pagos futuros: `C = N_roteiros × ((T_in × P_in + T_out × P_out)/1.000.000) + N_imagens × P_imagem + segundos_vídeo × P_segundo + unidades_TTS × P_TTS + armazenamento/tráfego`. Incluir retentativas e impostos/planos mínimos quando aplicáveis.

N, tokens, providers, tarifas vigentes e orçamento ainda não foram aprovados. **Não há valor monetário projetado confiável** para operação paga. Antes de ativar, medir uma amostra autorizada, definir teto por tarefa/dia/mês e separar estimativa, reserva e custo efetivo. Nenhum exemplo antigo de preço é autorização de despesa.

## 14. Critérios de aceite e impeditivos

| Gate | Estado atual | Para fechar |
|---|---|---|
|A01 — regressão local |PASS |Manter resultados sobre o hash final de release |
|A02 — ensaios sintéticos/preservação |PASS |Manter escopo e evidências |
|A03 — aprovação pré-render |FAIL |Implementar decisão por versão, RBAC, invalidação e testes |
|A04 — gate editorial completo |FAIL |Vincular fontes/direitos atuais; não promover `approve_demo` |
|A05 — qualidade/aceite humano |PENDENTE |Ajustar pacing e obter revisão humana explícita |
|A06 — Meta/reconciliação |BLOQUEADO |Implementação/contratos/permissões e reconciliação comprovadas |
|A07 — Qwen real |BLOQUEADO |Autorização específica e teste controlado aprovado |
|A08 — imagens/configuração finais |NÃO TESTADO |Build imutável, lockfiles, ferramentas e guards testados |
|A09 — backup/restauração/rollback |NÃO TESTADO |Cópia representativa e compatibilidade0.3.1 com alvo aditivo |
|A10 — coexistência/capacidade |NÃO TESTADO |Coordenação de motores e limites sob carga representativa |
|A11 — operação/RPO/RTO/exceções |PENDENTE |Responsáveis, janela e risco compartilhado aceitos |
|A12 — autorização de mudança |PENDENTE |Release/hash/plano concretos aprovados explicitamente |

A06/A07 são imprescindíveis para ativar suas respectivas integrações. Um eventual escopo parcial mantendo-as bloqueadas exigiria outro parecer e autorização própria, sem ignorar os gates editoriais, de imagem e de dados. Os impeditivos atuais não são resolvidos apenas alterando flags. [Matriz de aceite](docs/phase36/stage4/ACCEPTANCE_CRITERIA.json).

## 15. Plano futuro de backup e restauração — não executado

1. Recoletar baseline de todos os projetos: IDs/imagens/inícios/health, limites, portas, redes, volumes, PID/estado de Nginx/Qwen/OpenJarvis e hashes do Nginx. Confirmar instância/projeto correto `/opt/slax-social`; não utilizar pastas de outros serviços como `/opt/slax-ai-social`.
2. Registrar a release anterior0.3.1: digests das imagens API/web/studio, configuração Compose/overlays efetivos, manifestos e permissões dos diretórios. Guardar configurações/segredos apenas privadamente, com acesso restrito; nunca incluí-los no relatório.
3. Definir janela de escrita e drenagem **somente dos componentes Social**, em procedimento previamente ensaiado. Não parar bancos/Redis/Nginx/Qwen compartilhados. Uma lista Redis vazia não basta para afirmar drenagem.
4. Criar dump PostgreSQL consistente, backup das mídias e configuração com SHA-256, tamanhos, timestamps e espaço suficiente. Parear banco/mídias mediante freeze de escrita ou mecanismo consistente validado. Não presumir snapshot coordenado de arquivos enquanto jobs escrevem.
5. Restaurar em banco/volumes novos, quotas e rede isolada; sanitizar/impedir uso de credenciais reais e bloquear toda saída de provider. Comparar contagens/hashes, FKs, leitura e funcionalidades, incluindo dados anteriores das fontes/pautas/aprovações.
6. Na cópia, migrar005→alvo revisado e executar o candidato; testar também a **imagem anterior0.3.1 contra o schema alvo**, sem disparar o migrator antigo. Exercitar o candidato com role de aplicação restrita equivalente à produção; os ensaios sintéticos anteriores não demonstram todos esses grants. Demonstrar o retorno de código antes de confiar no rollback.
7. Definir RPO/RTO e indisponibilidade aceitável com o usuário; o restore sintético de4s não estabelece esses valores. Validar cópia externa/recuperabilidade se exigida pela política; backup no mesmo EBS não protege contra perda da instância/volume.

Não restaurar sobre produção nem apagar backups/artefatos para liberar espaço. Qualquer cópia externa/serviço com custo adicional exige aprovação própria. Esta etapa não criou backup produtivo novo nem o ensaio de rollback representativo.

## 16. Plano futuro de build e implantação — não executado

1. Resolver os gates A03–A11 aplicáveis; repetir testes no hash final. Definir explicitamente o escopo, versão de release, revision de banco e flags permitidas. Não usar a tag de desenvolvimento como release aprovada.
2. Construir imagens finais imutáveis, com limites e sem alterar tags produtivas durante o ensaio. Incluir dependências por lockfile e ferramentas/fontes/TTS reais dentro da imagem adequada; não depender de mount de workspace ou `/deps34` em produção. Revisar o empacotamento de fixtures/ferramentas de teste.
3. Homologar essas imagens em rede/banco/Redis próprios, com restore representativo, filas e consentimentos. Produção deve manter publicação e providers pagos bloqueados. Não contornar guards usando `ENVIRONMENT=test/development` na operação real.
4. Preparar o change set revisável: digests novos/anteriores, source/config hashes, migrations exatas, serviços a atualizar, backup/restauração, janela, critérios e acionamento de rollback. Obter autorização específica **depois** desse material pronto.
5. Em execução futura autorizada, confirmar baseline/capacidade, suspender novas escritas/jobs somente do Social conforme o ensaio, comprovar drenagem e aplicar a migration-alvo uma vez, com role e timeout apropriados. Não rodar um `compose up` genérico que dispare `migrate` implicitamente.
6. Atualizar apenas API/worker/scheduler/qwen-bridge/video-worker/web necessários ao plano; PostgreSQL/Redis existentes devem conservar containers/volumes, salvo mudança separadamente aprovada. Nenhum pull/build/restart de outros projetos ou Nginx compartilhado.
7. Manter bind web127.0.0.1:18120 e redes privadas; sem porta pública nova, alteração de DNS/certificado/virtual host ou exposição de banco/Redis. Não habilitar inferência, publicação ou pagamentos por consequência da troca de imagem.
8. Observar critérios e executar a validação pós-deploy abaixo. Não prometer zero downtime: o ambiente não possui réplica redundante dessa release, e atualização anterior teve502 transitório. A janela tolerada precisa estar acordada.

Se a correção funcional mudar o schema depois009, todo o plano deve referenciar esse novo alvo e repetir migração/restauração/compatibilidade; este documento não autoriza futuras migrations por antecipação.

## 17. Critérios de interrupção e validação pós-deploy

**Critérios propostos, a aceitar e testar antes do change:**

- Antes: sem backup/restauração comprovados, release/digests exatos, espaço≥40GiB, RAM disponível≥10GiB ou baseline íntegro → **não iniciar**.
- Durante: RAM disponível<8GiB em duas amostras5s, load1>4 por30s ou>6 numa amostra, swapping persistente/pressão/OOM, disco<20GiB, erro de migration, corrupção/inconsistência → interromper o procedimento.
- Reinício/indisponibilidade inesperada de serviço externo ao plano, mudança de Nginx/portas/volumes/identidade compartilhada → interromper e preservar evidências.
- Readiness não retornar no orçamento de aquecimento/indisponibilidade aprovado, ou falhas sustentadas de login/API/assets → interromper e seguir apenas rollback **previamente ensaiado**. Proposta inicial: teto60s para readiness após a troca; não é SLA garantido e depende de aceite/ensaio.
- Inferência, escrita Meta, publicação, gasto, approval indevido ou segundo render admitido fora da política → bloquear a capacidade nova no escopo Social e interromper; não encerrar o Qwen ou outros projetos.
- Não tentar “corrigir” automaticamente com prune, downgrade, remoção de volumes ou alteração de infraestrutura compartilhada.

**Validação após eventual deploy autorizado:**

1. HTTPS/HTML/JS/CSS, live/readiness e versão/schema esperados; oito serviços Social e serviços originais saudáveis nas condições do baseline.
2. IDs/inícios de db/redis e outros projetos preservados; somente containers de aplicação explicitamente previstos podem ter sido substituídos. Nginx/Qwen/OpenJarvis e seus hashes/estados permanecem íntegros.
3. Autenticação com conta/sessão aprovada, RBAC, leitura de dados/histórico e negativo CSRF que não altere conteúdo. Não inserir fixtures/demonstrações ou criar administrador de teste na produção.
4. Conferir quotas, erro/redação de logs, auditoria, filas e ausência de jobs órfãos/duplicados. Retomar somente agendamentos previstos, após decisão explícita.
5. Comparar dados e artefatos com o backup/manifesto; aprovação de versões novas permanece bloqueada até revisão humana. Não usar publicação/inferência paga como smoke test.
6. Observar recursos/erros por uma janela acordada (proposta mínima30min mais um ciclo operacional relevante); não encerrar a mudança apenas por um único200. Entregar evidência final e eventuais exceções.

Os limites são guardas operacionais propostos, não resultado de capacity planning completo ou aprovação do usuário nesta conversa.

## 18. Estratégia de rollback

**Alvo de código a preservar:** release produtiva0.3.1 atual, seus três digests de API/web/studio e Compose/overlays reais. O rollback preparado em05/11 para voltar de0.3.1 a0.3.0 **não é** o procedimento de rollback de uma nova release com schema009.

- **Antes de alteração de dados/schema:** abandonar o candidato e manter/restabelecer apenas a configuração/imagens0.3.1 verificadas.
- **Depois de schema aditivo:** voltar somente código/configuração Social se a compatibilidade0.3.1↔alvo tiver sido comprovada. Preservar tabelas/dados novos e mídias. Não executar o migrator antigo sobre revision009, que ele pode não reconhecer.
- **Compatibilidade não demonstrada ou alteração parcial:** congelar o change e novas escritas do Social conforme plano ensaiado, preservar diagnóstico e decidir recuperação/roll-forward com responsável. Não improvisar retorno às cegas.
- **Restauração de dados produtivos:** último recurso, com autorização específica e avaliação dos registros posteriores ao backup/RPO; nunca restaurar automaticamente sobre o banco principal nem apagar volumes. Preferir destino novo e validar antes de qualquer decisão de troca.
- **Após rollback:** repetir os checks de versão/schema, autenticação/leitura, integridade, filas e preservação dos demais projetos. Manter publicação, providers pagos e inferência real bloqueados.

A versão anterior não aplica os novos vínculos de direitos/approval da3.5; retornar código não pode reabilitar escrita social. RTO/RPO e a possibilidade prática de rollback deste candidato continuam **não comprovados** com dados representativos.

## 19. Evidências, alterações e recomendações finais

Artefatos atuais: [índice de integridade](docs/phase36/stage4/EVIDENCE_INDEX.json), [testes](docs/phase36/stage4/TEST_RESULTS.json), [mídia](docs/phase36/stage4/MEDIA_LOCAL_VALIDATION.json), [infra atual](docs/phase36/stage4/INFRA_READONLY.json), [hashes/versões](docs/phase36/stage4/VERSION_SOURCE_COMPARISON.json), [classificação](docs/phase36/stage4/INTEGRATION_STATUS.json), [gates](docs/phase36/stage4/ACCEPTANCE_CRITERIA.json) e [preservação](docs/phase36/stage4/PRESERVATION.json).

Nesta etapa foram alteradas apenas documentação/evidências e saídas dos testes locais; nenhum dos196 arquivos do candidato foi modificado. README, ROADMAP, ARCHITECTURE, DEPLOYMENT e relatório geral apontam para este parecer. Logs/JUnit, scripts de coleta/QC e snapshots de capturas anteriores estão em `private/phase36-stage4/`; não contêm export de credenciais produtivas.

**Recomendações prioritárias:** implementar os gates editoriais sem enfraquecer direitos/fontes; corrigir pacing e colher revisão humana; finalizar reconciliação/transporte Meta apenas após contratos e autorização; executar Qwen real somente com autorização específica; construir/ensaiar a release e seu rollback antes de qualquer pedido de implantação. Responsáveis por infraestrutura devem revisar10051/IAM e aceitar ou mitigar formalmente riscos preexistentes em mudança própria.

**Conclusão: NO-GO para implantação/ativação integral.** Operação atual0.3.1 preservada; evidências técnicas positivas registradas, bloqueios explícitos. Aguardar análise e autorização do usuário. **Nenhuma implantação ou Fase3.7 iniciada.**
