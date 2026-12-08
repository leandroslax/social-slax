# Social SLAX — Fase 3.5: validação e entrega consolidada

**Data:** 06/11/2026, horário de Brasília. **Candidato:** 0.3.5-dev / schema009.

## 1. Resumo executivo e parecer

A estrutura do motor audiovisual e do painel editorial foi consolidada e validada **localmente**: 272 testes de backend aprovados, nenhum ignorado; cinco fluxos Playwright aprovados; build TypeScript/Vite e Ruff aprovados. Foram exercitados uploads MP4/MOV reais sintéticos e leitura autenticada. Uma nova demonstração de 15 segundos foi renderizada; os vídeos sintéticos de 15/30/45/60 segundos foram verificados por hash, inspeção técnica e decodificação integral. Nenhum vídeo foi publicado ou aprovado automaticamente.

**A Fase 3.5 não está integralmente homologada.** A sessão AWS `slaxai` está expirada; não foi possível inspecionar a infraestrutura interna da EC2, comparar o candidato com o servidor ou executar migrations e concorrência em PostgreSQL descartável nesta rodada. O Mac dispõe do cliente libpq, mas não de servidor PostgreSQL; Docker não está ativo. Os trabalhos independentes foram concluídos sem instalar serviços novos ou alterar produção.

**Produção observável:** em 06/11/2026, às 00:27 de Brasília, domínio, liveness e readiness responderam HTTP200; a API pública informou **0.3.1**. Isso não significa implantação do candidato 0.3.5. Nenhuma migration produtiva, restart, publicação real ou chamada paga foi realizada. Fase 3.6 não iniciada.

Relatórios complementares: [painel e direitos](RELATORIO_FASE3_5_PAINEL_DIREITOS.md), [motor inicial preservado](RELATORIO_FASE3_5_MOTOR_INICIAL.md) e [pendências de sincronização 3.4](RELATORIO_SINCRONIZACAO_FASE3_4_SOCIAL_SLAX.md).

## 2. Funcionalidades e evidências

| Funcionalidade | Situação e limite |
|---|---|
| Autenticação, papéis, Origin/CSRF, API e auditoria | Implementados; regressão backend e navegador aprovada |
| Roteiros com quatro tons e fontes rastreáveis | Implementados; propostas determinísticas/extrativas e contratos Qwen testados; inferência Qwen real não homologada |
| Fatos, alegações, opiniões e bloqueio de citações inventadas | Validações de saída e evidências testadas; não equivalem a garantia de veracidade |
| Qwen por socket existente | Adaptador, timeout, concorrência e falhas testados com mocks; servidor real não acessado |
| Providers opcionais OpenAI/imagem/vídeo | Interfaces preparadas e execução paga bloqueada; não homologadas com provedores reais |
| Narração PT-BR | Voz Luciana já instalada no Mac, autorizada para demonstração local; nenhum modelo instalado |
| Vídeo vertical 1080×1920/H264/AAC | Renderização real sintética e decodificação integral aprovadas |
| Legendas ASS/SRT | Segmentos medidos e grupos proporcionais; limites de tempo testados; não há alinhamento por palavra/ASR |
| Trilha e mídia | Formas originais e trilha sintética; nenhuma mídia de terceiro utilizada na demonstração |
| Versionamento, prévia e revisão por hash | Implementados e testados; demo real permanece em revisão humana |
| Fila, admissão única, idempotência, cancelamento, timeout e recuperação | Testados localmente, inclusive concorrência SQLite; broker/worker e locks PostgreSQL reais pendentes |
| Limites | Concorrência1, limites de contexto/processos/armazenamento e bloqueios de recursos testados; quotas do container preparadas, não executadas nesta rodada |
| Painel editorial integrado | Radar, fontes, propostas, etapas, versões, prévia e custos registrados; testado em Chrome desktop e viewport móvel |
| Upload MP4/MOV | Inspeção real de contêiner/codec/duração, armazenamento privado, integridade e leitura autenticada aprovadas em testes sintéticos |
| Direitos de terceiros | Identidade, evidência, redes, usos, escopo, prazo, revisão e vínculo por hash testados; expiração/revogação/alterações bloqueiam autorização |
| Origem da mídia | Terceiros permanecem terceiros mesmo após autorização; origem e direitos têm identificação separada |
| Sugestões de metadados de upload | Sugestões determinísticas locais, explicitamente sem IA; não analisam semanticamente o vídeo |
| Instagram/Reels | Contratos OAuth e operações persistentes testados com mocks; conexão/publicação real bloqueadas |
| Métricas sociais | Dados ausentes permanecem indisponíveis; não há scraping nem indicadores inventados |
| Agendamento | Registro editorial existente; não envia conteúdo à rede social |

## 3. Arquitetura

Monólito modular FastAPI/SQLAlchemy/Alembic com frontend React/TypeScript/Vite. PostgreSQL e Redis pertencem à infraestrutura existente; Celery utiliza a fila de vídeo preparada. O candidato local mantém integração por socket com o Qwen existente, sem criar processo de inferência ou expor portas adicionais.

```mermaid
flowchart LR
 R[Radar e evidências] --> S[Propostas e versões de roteiro]
 S --> H[Revisão humana das fontes e roteiro]
 H --> J[Fila durável e controles de recursos]
 J --> T[TTS local autorizado]
 T --> F[FFmpeg e legendas]
 F --> Q[Inspeção e prévia privada]
 Q --> E[Revisão humana da versão]
 U[Upload próprio ou de terceiros] --> D[Origem, direitos e evidência]
 D --> E
 E --> A[Registro editorial ou agendamento]
 A --> B[Envio externo bloqueado]
```

Módulo `production35`: propostas extrativas, providers, validações, persistência de versões/jobs, composição e revisão. Módulos `platform/editorial`, `rights` e `editorial_router`: visão consolidada, transições do arquivo e autorizações documentais vinculadas. Módulos anteriores de estúdio e produção profissional continuam consultados pelo painel.

O estado editorial de arquivos é armazenado em JSON existente e auditado. Aprovação de roteiro, direitos de uso e conteúdo são decisões separadas; nenhuma ativa publicação. A classificação de origem não é convertida em produção original por um formulário de direitos.

## 4. APIs e tabelas

Inventário gerado do OpenAPI atual: [42 caminhos dos módulos pertinentes](phase35-final/API_INVENTORY.json). Principais grupos:

- `/api/production35`: status, versões de roteiro, criação de demonstração/render, jobs, cancelamento, recuperação, revisão e prévia autenticada.
- `/api/editorial35/overview`: tendências, evidências, roteiro, geração, custos e histórico.
- `/api/editorial35/assets/{id}` e `/decision`: estado por rede/uso; conferência, envio à revisão, aprovação, rejeição, ajustes e cancelamento.
- `/api/editorial35/assets/{id}/suggestions`: sugestão determinística sem IA.
- `/api/platform/assets`: upload, arquivo privado, origem, metadados, métricas e direitos; `/rights/{id}/decision` exige confirmação humana e vínculo documental.
- `/api/instagram`: contratos de conexão, permissões e operações simuladas; não constituem transporte produtivo homologado.

Schema do candidato: **009_production35**, 45 tabelas de aplicação mais `alembic_version`, total46. Novas tabelas do motor: `av35_script_versions` e `av35_demo_jobs`. O painel reutiliza `platform_assets`, `platform_rights_records`, `platform_publications`, `audit` e entidades editoriais existentes; não cria migration adicional. [Inventário completo das tabelas](phase35-final/TABLES.json).

## 5. Testes executados nesta entrega

| Verificação | Resultado | Evidência/alcance |
|---|---|---|
| Backend completo | **272 aprovados, zero falhas, zero ignorados** | `private/phase35-final/backend-final.log` |
| Autenticação, autorização, CSRF, contratos, direitos, roteiros e filas | Aprovados na suíte completa | Casos existentes e novos; mocks são explicitamente isolados |
| MP4 e MOV reais sintéticos | Aprovados | Geração FFmpeg, inspeção, upload, arquivo autenticado e contrato Reels simulado |
| Playwright | **5 fluxos aprovados**, 51,7s | Primeiro acesso/pautas, Instagram mock/fila, plataforma, motor35 e revisão/revogação de direitos |
| Frontend | TypeScript e Vite aprovados | JS353,50kB, gzip103,20kB; CSS37,38kB, gzip8,96kB |
| Ruff módulos motor/plataforma e testes afetados | Aprovado | `private/phase35-final/ruff.log` |
| Migration SQLite descartável008→009 | Aprovada, dado anterior preservado, sem drift | [MIGRATION.json](phase35-final/MIGRATION.json) |
| Migration PostgreSQL descartável | **Bloqueada, não executada** | AWS expirada; sem Docker ativo/servidor PostgreSQL local |
| Demo15 nova | Aprovada tecnicamente, em revisão | Render9,8s; arquivo1.686.084bytes; SHA-256 registrado |
| Demos15/30/45/60 | Integridade, contêiner, resolução, duração/codecs e decode integral aprovados nesta rodada | [MEDIA.json](phase35-final/MEDIA.json); somente15 foi gerada novamente |
| Domínio/liveness/readiness públicos | HTTP200; API0.3.1 | [PUBLIC_HEALTH.json](phase35-final/PUBLIC_HEALTH.json) |
| Containers e infraestrutura interna EC2 | **Bloqueados, não inspecionados** | Não inferir saúde de todos os containers a partir do endpoint público |

As ferramentas FFmpeg/FFprobe já existentes foram vinculadas apenas em pasta privada de teste, sem instalação global. Os dois testes antes ignorados passaram a executar. A validação de concorrência local não substitui PostgreSQL real; os testes de broker/provedores usam doubles/mocks onde indicado. A suíte de navegador usa Chrome com viewport móvel, não dispositivos iOS/Android físicos.

Resultados estruturados: [TEST_RESULTS.json](phase35-final/TEST_RESULTS.json). Logs completos ficam privados em `private/phase35-final/`, sem publicação de senhas/tokens.

## 6. Capturas e demonstração

- [Painel editorial mobile](phase35-final/panel-mobile.png).
- [Direitos desktop](phase35-final/rights-desktop.png) e [direitos mobile](phase35-final/rights-mobile.png).
- [Estúdio desktop](phase35-final/studio35-desktop.png) e [estúdio mobile](phase35-final/studio35-mobile.png).

As telas usam dados sintéticos de teste. Aprovações feitas nos testes são fixtures fictícias, sem autorizar conteúdo real. A nova demonstração permanece `awaiting_review`, `human_approval=false`, `publish_enabled=false`. Caminho local do MP4 e hashes constam em MEDIA.json; os artefatos anteriores e aprovados não foram removidos.

## 7. Recursos e custos

### Recursos medidos no Mac

- Backend: **32,36s** reais, **36,31s CPU usuário + 10,56s sistema**; utilização média agregada aproximada de145% de um núcleo lógico. Não é pico de CPU nem benchmark da EC2.
- Maior RSS de processo filho da suíte: **201.588.736bytes, aproximadamente192,25MiB**. Não é soma de memória de todos os processos.
- Demo15: **9,8s** reais, **7,6s CPU de processos filhos**, maior RSS de filho **133.824.512bytes, aproximadamente127,63MiB**. Narração e FFmpeg locais, sem inferência externa.
- MP4 novo: **1.686.084bytes**, aproximadamente1,61MiB. Pastas temporárias privadas incluem também banco, intermediários e a tentativa interrompida; o inventário final de disco acompanha RESOURCE_DISK.json.
- Host local observado: cerca de21,7GiB livres e95% de uso do volume. Isto é estado do Mac, não da EC2. Pico de CPU, memória total da árvore e carga basal exclusiva da aplicação não foram medidos; não foram estimados artificialmente.
- CPU/RAM/disco da EC2: **indisponíveis nesta rodada**. Nenhum comando foi enviado ao servidor após constatar expiração da sessão.

### Custos efetivos desta rodada

| Provedor/operação | Chamadas reais de geração/inferência | Tokens reais | Custo externo efetivo |
|---|---:|---|---:|
| Qwen EC2 | 0 | Não aplicável; sem inferência | US$0 |
| OpenAI | 0 | Não aplicável | US$0 |
| Provedores pagos de imagem/vídeo/TTS | 0 | Não aplicável | US$0 |
| TTS Luciana e FFmpeg locais | Renderização local; uma demo concluída e uma tentativa inicial interrompida | Não se aplica | US$0 de API |
| Contratos Meta | Apenas mocks locais | Não se aplica | US$0 |

**Total externo de geração/inferência: US$0.** Não inclui custos preexistentes de hospedagem AWS, não consultados nem atribuídos à tarefa. Consultas públicas de saúde e tentativa de autenticação não são chamadas de geração. Testes com tokens fictícios não representam tokens faturados.

### Estimativas futuras, separadas do efetivo

Com os bloqueios atuais, gasto autorizado de provedores pagos permanece zero. Para eventual ativação, estimar separadamente: quantidade de roteiros × tokens medidos × tarifa vigente do modelo; duração/número de gerações de imagem/vídeo × tarifa e número de tentativas; caracteres/minutos de TTS × tarifa; armazenamento e tráfego adicionais. Provedor, modelo, preço vigente, volume e orçamento ainda não foram definidos/homologados: **não há estimativa monetária confiável para operação paga**. Exigir teto por tarefa/dia/mês, aprovação financeira explícita e medição de uma amostra controlada antes de estimar escala.

## 8. Problemas encontrados e correções

1. **Dois testes de MP4/MOV eram ignorados por PATH sem FFmpeg.** Ferramentas locais existentes foram usadas em PATH privado da execução; ambos passaram a executar e validar arquivos reais sintéticos.
2. **Fixtures substituíam o asset depois da revisão documental.** O novo controle rejeitou corretamente com `compatible_rights_required`. O teste agora confirma esse409 e registra nova revisão vinculada ao asset sintético antes de esperar sucesso. Nenhum bypass foi adicionado ao serviço.
3. **Voz macOS retornou mídia inválida no sandbox.** A falha foi preservada e a demo ficou `failed`, sem arquivo aprovado. Uma execução restrita com acesso à voz do sistema concluiu o render. Não houve download de voz/modelo nem mudança em serviço compartilhado.
4. **Ensaio inicial de migration usou fixture incompleta/duplicada.** A tentativa foi abandonada sem remover bancos/artefatos; o ensaio final usou banco novo, atualizou a configuração fictícia já semeada, migrou008→009 e confirmou preservação e ausência de drift.
5. **AWS expirada.** Confirmado por STS com o perfil existente; inspeção remota interrompida. Não se declara sincronização, PostgreSQL descartável ou saúde de containers concluídos.

Os problemas de navegação mobile, vínculos de autoria/evidência e fixtures documentados no [relatório do painel](RELATORIO_FASE3_5_PAINEL_DIREITOS.md) permanecem corrigidos; sua regressão passou novamente.

## 9. Estado exato da produção e serviços

| Elemento | Confirmado nesta rodada |
|---|---|
| `social.slax.com.br` / frontend público | HTTP200 |
| `/api/health/live` | HTTP200, statusok, versão0.3.1 |
| `/api/health/ready` | HTTP200, statusok; observação indireta do readiness da aplicação |
| Schema produtivo | Último registro de implantação indica005_editorial; **não consultado diretamente agora** |
| Oito serviços Social SLAX / baseline23 containers | Último estado histórico preservado; **inventário e saúde atuais não confirmados** |
| Qwen local | Sem inferência/chamada nesta entrega; processo/socket e recursos atuais não confirmados |
| OpenJarvis e demais projetos | Nenhuma alteração enviada; saúde atual não confirmada |
| PostgreSQL e Redis internos | Readiness público respondeu; containers, versão, carga e integridade interna não inspecionados |
| Nginx | HTTPS público respondeu; processo/configuração/certificados não alterados nem reinspecionados internamente |
| CPU/RAM/disco EC2 | Não medidos |
| Implantação do candidato | **Não realizada** |

O status HTTP não comprova saúde dos demais projetos. Nenhum serviço foi reiniciado, nenhum volume apagado e nenhuma porta pública criada. Não se alega rollback produtivo ensaiado nesta rodada.

## 10. Arquivos e inventário

Implementação acumulada do painel em relação ao snapshot inicial do motor: oito arquivos novos e dez modificados. Novos: `backend/app/platform/{editorial.py,editorial_router.py,rights.py}`, `backend/tests/{rights_fixtures.py,test_panel_rights35.py}`, `frontend/src/{EditorialOverview35.tsx,EditorialRights35.tsx}`, `frontend/tests/rights35.spec.ts`.

Modificados: `backend/app/main.py`, `backend/app/platform/{router.py,service.py,models.py}`, `backend/tests/{test_instagram_technical34.py,test_instagram34.py,test_platform33.py,test_professional33.py}`, `frontend/src/{PlatformHub.tsx,styles.css}`. A alteração adicional desta rodada de entrega está em `test_instagram_technical34.py`, para testar revalidação documental após substituição de mídia. `models.py` recebeu formatação, sem mudança de schema.

O motor inicial acrescentou `backend/app/production35`, migration009, componente frontend de produção, testes, runner de demonstração e compose isolado; seu inventário e relatório histórico foram preservados. Inventário consolidado: [FILES_AND_HASHES.json](phase35-final/FILES_AND_HASHES.json), com196 arquivos de implementação e comparação contra os snapshots anteriores. Documentação atualizada: README, ROADMAP, ARCHITECTURE, DEPLOYMENT, RELATORIO_PROJETO e este relatório. Novas evidências estão em `docs/phase35-final`; relatório inicial preservado em `RELATORIO_FASE3_5_MOTOR_INICIAL.md`. Não há sincronização remota confirmada.

## 11. Implantação futura e rollback — plano, não executado

1. Renovar autenticação AWS e realizar inventário somente de leitura: identidade da instância, containers23/base histórica, oito serviços Social SLAX, Qwen, OpenJarvis, Nginx e recursos. Comparar hashes sem sobrescrever divergências legítimas.
2. Preparar ambiente isolado PostgreSQL/Redis com CPU/RAM/disco limitados; repetir upgrade do schema produtivo até009, preservação de dados, restauração de backup e concorrência com múltiplas sessões/processos.
3. Criar backup fresco de banco, código/imagens/configuração e mídias, com permissões restritas; validar restauração em banco novo, sem tocar produção. Registrar hashes e identificação do release anterior.
4. Submeter implantação para autorização específica com resultados concretos; manter Qwen real, providers pagos, publicação e tarefas automáticas desabilitados. Não reutilizar o runner local em produção.
5. Em implantação autorizada futura, atualizar somente os componentes Social SLAX necessários; observar locks, compatibilidade do schema e dependências antes de qualquer migration. Preservar demais serviços.
6. Rollback futuro: restaurar imagens/configuração identificadas anteriormente, preservando banco/mídias e as novas tabelas aditivas. **Não executar downgrade destrutivo** nem restaurar backup sobre dados novos sem avaliar perda e obter autorização. Um release anterior não aplica todos os vínculos novos de direitos: publicação deve permanecer bloqueada.
7. Validar saúde/versão/fluxos após eventual rollback. A possibilidade prática de restauração do estado atual **não foi demonstrada nesta rodada**, pois acesso interno está bloqueado.

## 12. Pendências, riscos e recomendações para3.6

**Bloqueados:** autenticação AWS, inventário interno atual, comparação local/EC2, PostgreSQL descartável e validação do broker/container/quotas/restauração no ambiente alvo. Não equivalem a falha de código comprovada, mas impedem homologação integral.

**Integração Meta pendente:** App ID/Secret e cadastro disponíveis, permissões oficiais e contratos vigentes reconferidos, redirectURI/HTTPS, cofre/chave externa, conta profissional e permissões reais, mídia acessível à Meta com política segura, reconciliação de containers remotos, expiração/reautorização e homologação real. Os mocks não comprovam aprovação da Meta ou publicação. [Contratos e limitações históricos](phase34/META_CONTRACTS.md).

**Qwen real pendente:** disponibilidade e resposta pelo socket, consumo/tokenização, latência, adequação editorial e interferência no host compartilhado. Manter limite de concorrência1 e contexto curto. Não ativar automaticamente ao renovar AWS.

**Qualidade pendente:** revisão humana do áudio/imagem/contexto, alinhamento mais fino das legendas se necessário, múltiplos navegadores/dispositivos físicos e codecs MOV diferentes. Demonstração técnica sintética não é vídeo jornalístico aprovado. O software registra evidências e bloqueios; não certifica juridicamente direitos nem garante veracidade de fontes.

**Recomendação para futura3.6:** resolver primeiro os bloqueios de homologação; depois priorizar integração Instagram oficial e amostra editorial humana controlada. Qualquer ativação real/paga/publicação requer autorização específica. Não iniciar por conta própria.

## 13. Como revisar a entrega

Ler este relatório e os resultados estruturados; revisar as capturas desktop/mobile e a demonstração local indicada em MEDIA.json. Conferir separadamente fontes, roteiro, mídia, autorização e conteúdo. Em ambiente de desenvolvimento isolado, reproduzir o build e a suíte:

```sh
.venv/bin/python -m pytest backend/tests -q
npm --prefix frontend run build
```

Os dois testes de mídia exigem FFmpeg/FFprobe no PATH; nesta rodada as ferramentas já existentes foram vinculadas somente em `private/phase35-final/tools`. Playwright deve rodar a partir de `frontend`, com apenas os servidores locais de teste. Nunca apontar fixtures, migrações ou runners de demonstração para produção. Reprodução exata, logs, runner privado e hashes estão preservados; não contêm credenciais produtivas.

**Parecer final:** validação local consolidada aprovada; implantação e homologação integral bloqueadas/pendentes. Aguardar análise e autorização do usuário. Fase3.6 não iniciada.
