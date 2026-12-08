# Social SLAX — Fase 3.5: painel editorial e direitos

Data: 06/11/2026. Candidato local: **0.3.5-dev**, schema **009_production35**.

## Resumo executivo e situação

O painel existente foi ampliado no workspace, reutilizando autenticação, APIs, armazenamento privado, direitos, auditoria e os motores audiovisuais existentes. Implementação e validação local realizadas; **não implantado nem homologado na EC2**. Publicação externa permanece desabilitada. Nenhuma inferência real, API paga ou aquisição de créditos foi acionada nesta tarefa.

Este relatório complementa o [relatório do motor audiovisual](RELATORIO_FASE3_5_SOCIAL_SLAX.md); não substitui seus resultados históricos nem resolve os bloqueios remotos da Fase 3.4. A Fase 3.5 **não está integralmente homologada**.

## Implementado e testado

- Painel integrado nas áreas de vídeos gerados, fila e revisão, com tendências, prioridade editorial explicitamente distinta de popularidade, fontes e links, propostas e versões de roteiro, geração, prévia autenticada e custos registrados. Valores não apurados permanecem indisponíveis.
- Leitura de jobs do motor 3.5 e dos motores anteriores; aprovação de demonstração identificada separadamente da revisão editorial e da autorização de publicação.
- Identificação visual independente da situação de direitos: produção SLAX, upload próprio e conteúdo de terceiros. Obter uma licença não altera a origem do vídeo. Indicador adicional informa autorização registrada.
- Dados de terceiros: plataforma, autor, URL original, data conhecida e métricas registradas. Ausência de métricas não vira zero. Não há scraping ou coleta automática de redes nesta entrega.
- Formulário de contexto de origem para vídeos de terceiros, inclusive enviados manualmente; preserva a origem, valida URLs oficiais e não baixa o conteúdo.
- Cadastro de autorização com identidade, declaração/referência, evidência privada, data, redes, finalidade, usos e validade opcional.
- Botão **APROVAR REPUBLICAÇÃO** exige registro em revisão, justificativa, usos compatíveis e confirmação explícita de revisão humana do documento. O servidor valida os mesmos requisitos, independentemente do botão.
- Aprovação vinculada por hash à identidade da mídia, comprovante, autorizante, escopo, redes e usos. Mudança de autoria, arquivo, evidência ou escopo invalida a autorização aplicável. Evidência ausente/alterada, expiração, revogação e uso/rede incompatíveis bloqueiam a operação.
- Registros antigos são preservados. Autorizações sem vínculo documental e usos registrados exigem nova autorização/revisão, sem aprovação retroativa automática.
- Fluxo de vídeo com conferência, envio à revisão, aprovação humana, rejeição, solicitação de ajustes e cancelamento. Estado aprovado vinculado à versão, rede e uso; alteração posterior exige revisão. Apenas administrador aprova/rejeita conteúdo; editor prepara e encaminha; leitor consulta.
- Vídeos já existentes pulam roteiro/produção no fluxo de arquivo; não são apresentados como produzidos pelo SLAX. O painel de tendências acompanha as etapas do motor audiovisual. Agendamentos existentes permanecem registros editoriais, sem envio externo.
- Upload existente reforçado com extensão/tamanho no cliente, titular declarado, prévia local por URL temporária e identificação da origem. Servidor mantém inspeção real do contêiner/codec/duração, limite configurado, quota, nomes gerenciados e arquivos privados. MP4/MOV: limite inicial 64 MB; comprovantes PNG/JPEG/PDF: 8 MB.
- Sugestões de texto de upload disponíveis como **edição determinística local, sem IA**. Não analisam o vídeo, não inventam informações e não são salvas automaticamente. Propostas de IA rastreáveis continuam no Estúdio, com os bloqueios e autorizações do motor 3.5.
- Decisões auditadas; aprovação de roteiro, direitos e conteúdo são decisões distintas. Nenhuma delas publica automaticamente.

## APIs

Novas rotas autenticadas:

| Método | Rota | Função |
|---|---|---|
| GET | `/api/editorial35/overview` | Radar, fontes, versões, geração, custos e histórico |
| GET | `/api/editorial35/assets/{id}` | Estado editorial por rede e uso |
| POST | `/api/editorial35/assets/{id}/decision` | Conferir, encaminhar, aprovar, rejeitar, ajustar ou cancelar |
| POST | `/api/editorial35/assets/{id}/suggestions` | Sugestões determinísticas locais, sem IA |
| POST | `/api/platform/assets/{id}/source` | Contexto de origem sem mudar autoria de origem |

Rotas existentes de upload, consulta, direitos e decisões foram reforçadas. Cadastro de direitos recebe `uses`; validação exige `evidence_reviewed`. Conferências de uso nos serviços existentes passaram a exigir aprovação documental vinculada. Publicações existentes aceitam rejeição/solicitação de ajustes sem envio externo.

## Banco e preservação

**Nenhuma migration criada ou executada em produção.** Estado editorial utiliza JSON existente de `platform_assets`; usos, vínculo da revisão e histórico utilizam `audit`. Schema continua 009. SQLite descartável em `private/editorial35/migration-check.db`: upgrade até head e `alembic check` executados; nenhuma operação adicional de upgrade detectada. Não foram modificados dados produtivos, volumes, Nginx, DNS, certificados ou containers compartilhados.

## Testes e evidências

| Verificação | Resultado |
|---|---|
| Backend completo | **270 aprovados, 2 ignorados** |
| Novos testes de painel/direitos | **9 aprovados**, incluídos no total |
| Playwright | **5 fluxos aprovados**, desktop/mobile |
| Frontend TypeScript + Vite | Aprovado |
| Ruff dos módulos de plataforma e novo teste | Aprovado |
| Migration SQLite descartável / check | Aprovado, sem drift |
| Qwen, Meta, publicação ou APIs pagas reais | Não acionados |
| EC2/PostgreSQL/containers remotos | Não homologados nesta tarefa |

Os dois testes ignorados são verificações legadas dependentes de FFmpeg no PATH. Não foram contabilizados como aprovação. O relatório anterior contém as verificações reais de MP4 do motor 3.5; esta entrega não gerou novos vídeos. Novas verificações incluem checkbox obrigatório, revisão de conteúdo, rede incompatível, revogação, adulteração de comprovante, alteração de autoria/escopo, ausência de métricas, ausência de direitos, permissões e URL interna bloqueada.

Evidências: [direitos desktop](editorial35/rights-desktop.png), [direitos mobile](editorial35/rights-mobile.png), [painel mobile](editorial35/panel-mobile.png), [manifesto de arquivos](editorial35/FILES_AND_HASHES.json) e [resultados estruturados](editorial35/TEST_RESULTS.json). Logs completos permanecem privados em `private/editorial35/`.

Falhas corrigidas durante a validação:

1. Fixtures antigas aprovavam registros sem a nova evidência vinculada: atualizadas exclusivamente as fixtures sintéticas, preservando o bloqueio de registros reais antigos.
2. Import de fixture removido como não utilizado pelo linter: fixture de armazenamento isolado declarada explicitamente no novo teste.
3. Teste móvel tentava navegar sem abrir o menu: corrigida a navegação do teste e adicionada espera pelo fechamento do menu antes dos screenshots.
4. Revisão vinculada somente ao documento não cobria alteração de autoria: adicionada identidade da mídia e validação de integridade do comprovante.

## Recursos, custos e ambiente

Suíte backend medida localmente: **40,03 s reais**, **41,26 s de CPU em usuário + 13,44 s em sistema**; utilização média agregada aproximada de 137% de um núcleo lógico, não pico de CPU da aplicação. A medição ocorreu em paralelo com o navegador e não constitui benchmark de produção. O macOS bloqueou a coleta de pico de memória via `time -l` (`sysctl kern.clockrate`); **pico de RAM indisponível**, sem estimativa inventada.

Armazenamento observado antes da consolidação final: `private/editorial35` 648 KiB, screenshots `docs/editorial35` 816 KiB e build `frontend/dist` 396 KiB. São diretórios locais de validação, não consumo incremental da EC2.

**Despesa externa desta tarefa: US$ 0.** Custos históricos exibidos no painel vêm de registros existentes; desconhecidos permanecem indisponíveis. Nenhum serviço da EC2 recebeu restart, migration ou alteração por esta tarefa. A última verificação disponível do perfil AWS indicava sessão expirada; a saúde interna atual dos containers e a sincronização remota não foram confirmadas. Não declarar que produção foi atualizada.

## Arquivos criados e modificados

Novos: `backend/app/platform/editorial.py`, `editorial_router.py`, `rights.py`; `frontend/src/EditorialRights35.tsx`, `EditorialOverview35.tsx`; `backend/tests/rights_fixtures.py`, `test_panel_rights35.py`; `frontend/tests/rights35.spec.ts`; este relatório e evidências em `docs/editorial35/`.

Modificados: `backend/app/main.py`, `backend/app/platform/router.py`, `service.py`, `models.py` (formatação, sem alteração de schema); testes `test_platform33.py`, `test_instagram34.py`, `test_instagram_technical34.py`, `test_professional33.py`; `frontend/src/PlatformHub.tsx`, `styles.css`; README, ROADMAP e relatório geral. O manifesto registra hashes e comparação com o snapshot anterior do motor 3.5.

## Pendências e limitações

- **Homologação real pendente**: EC2, PostgreSQL, concorrência entre processos, containers, sincronização e aplicação das alterações no ambiente isolado remoto. Nenhuma implantação autorizada por esta entrega foi feita.
- Conectores oficiais e métricas reais dependem de credenciais/permissões e homologação Meta. Não são simulados como dados reais. Cadastro manual registra proveniência, mas não comprova por si só a veracidade das métricas.
- Revisão humana do documento verifica o registro; o software não certifica juridicamente autoria, poderes do autorizante ou autenticidade de documentos. Arquivo de prova é tratado como download privado, sem execução.
- Título/descrição/hashtags de upload recebem sugestões locais sem análise semântica do vídeo. IA real depende de configuração e autorização; não declarada testada nesta tarefa.
- Safari/iOS físico, Android físico e compatibilidade de prévia de todos os codecs MOV não foram testados; Playwright usa Chrome desktop com viewport móvel. O servidor inspeciona formato; navegador pode não reproduzir certos codecs.
- Histórico e painel usam seleções limitadas recentes, não exportação completa de toda a auditoria. Custos de CPU local não são convertidos em cobrança de API.
- O painel reúne motores existentes; não transforma automaticamente um upload em roteiro ou uma revisão editorial em autorização de publicação. Não há integração real de publicação nesta entrega.

## Validação pelo usuário e próximos passos

No ambiente de desenvolvimento validado, acessar **Vídeos gerados por IA**, **Fila de produção**, **Upload de vídeos**, **Vídeos de terceiros** e **Revisão e aprovação**. Cadastrar somente mídia própria/autorizada; conferir identificação de origem, visualizar o arquivo, registrar prova, redes e escopo; encaminhar direitos à revisão e realizar a conferência humana. Conferir que o botão permanece bloqueado até os requisitos e que revogar a autorização volta a impedir aprovação aplicável. Revisar separadamente o conteúdo da versão. Não testar com publicação real.

Para implantação futura: renovar autenticação AWS quando a homologação remota for autorizada, comparar o manifesto sem sobrescrever divergências legítimas, preservar backup de código/configuração/banco/mídia e validar em ambiente isolado antes de substituir apenas a aplicação Social SLAX. Não há migration nova deste painel. Rollback de código deve preservar novos registros/auditoria e considerar que a versão anterior não aplica os novos vínculos; **não fazer downgrade de segurança com publicação habilitada**. Homologação e implantação não foram executadas.

Recomenda-se resolver os bloqueios remotos da 3.4, homologar PostgreSQL, upload real e revisão humana, obter credenciais oficiais e revisar a documentação vigente antes de qualquer conexão/publicação real. Nenhuma fase seguinte iniciada.
