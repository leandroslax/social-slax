# Social SLAX — curadoria e republicação, versão 0.5.5

07/12/2026. **Entrega parcial implantada; descoberta automática e publicação nas redes ainda não concluídas.**

## Objetivo alinhado ao usuário

Identificar candidatos a vídeos em alta no TikTok, Instagram e Facebook, apresentar os links, obter autorização e arquivo por ação humana, receber upload, aplicar a marca Social SLAX e preparar descrição com créditos para revisão e republicação autorizada. Geração de voz e vídeo do zero fica em segundo plano.

## O que foi publicado

- Cadastro manual de links das três redes, com identificação da plataforma, normalização de URL e deduplicação. Aceita formatos conhecidos de Reels, TikTok e Facebook; não consulta, baixa ou confirma o conteúdo do link. Remove parâmetros de rastreio em formatos suportados. Links internos, hosts semelhantes maliciosos, credenciais embutidas, portas explícitas e formatos incompatíveis são rejeitados.
- Link original clicável no radar. Métricas ausentes continuam indisponíveis; não há alegação de ranking global.
- Upload MP4/MOV preserva URL original, autor e contexto informado. O arquivo passa pela validação de mídia existente. O link não dá permissão nem comprova que o arquivo enviado corresponde a ele.
- Modo existente de somente marca textual Social SLAX, preservando sequência, áudio e enquadramento; prévia e download autenticado continuam disponíveis após os controles editoriais. Logo gráfico personalizado em imagem não foi implementado nesta entrega.
- Assistente de descrição no upload: usa o contexto digitado, chama o adaptador Alibaba somente após clique explícito e acrescenta os créditos localmente. Permite revisar e copiar. A IA não assistiu ao vídeo, não consulta os links e não certifica fatos ou direitos. Não modifica automaticamente a legenda de uma publicação.
- Rótulos de regras corrigidos: pontuação e descrição heurísticas não são apresentadas como inferência de IA.
- Formulário de revisão administrativa dos direitos do arquivo. No radar, a autorização declara plataformas, validade e permissões para edição e uso comercial, sem evidência sintética preenchida por padrão.
- A autorização mais recente é considerada no radar. Revogação, expiração ou escopo incompatível bloqueiam aprovação/fila. Quando o arquivo possui a mesma URL do candidato, aprovação, exportação e download final revalidam também os direitos do radar para a plataforma escolhida. Não se transferem direitos automaticamente apenas por ter fornecido um link.
- Novo `GET /api/viral47/discovery-status` informa que os conectores automáticos das três redes não estão implementados.

## Estado produtivo e segurança

Domínio https://social.slax.com.br, EC2 Ohio, versão anterior 0.5.4 → **0.5.5**. Atualizados somente API e web. Worker de vídeo continua 0.5.4; coleta/scheduler continuam 0.5.3. Sete serviços saudáveis. Schema `020_editor_conversations`, 80 tabelas; nenhuma migration ou alteração de schema. Nginx, DNS, certificados, portas e volumes preservados. Os 12 registros de containers dos outros projetos mantiveram IDs e horários de início.

Autenticação e papéis continuam obrigatórios. Cadastro de candidato/descrição não aprova nem publica. A publicação real continua desligada. O editor mantém o orçamento Alibaba previamente autorizado; nenhuma nova inferência externa foi executada nesta entrega. Não houve contratação ou ativação de API de voz/imagem/vídeo.

Ambientes independentes continuam não reprovisionados na Ohio (`ACCOUNTS_ENABLED=false`); esta entrega não resolve isolamento entre contas. Equipe não deve ser interpretada como isolamento de dados.

## Validação e limites da evidência

- **107 testes backend passaram** em container Linux isolado sem rede, em 79,85 s: curadoria, links, direitos, upload, republicação, render FFmpeg existente e editor.
- TypeScript/Vite: build aprovado na própria EC2, em container descartável sem root. Não foram instaladas dependências globais.
- **Dois testes Playwright passaram**, desktop 1440 px e mobile 390 px, em 7,7 s. Cobrem cadastro, link, descrição por contrato mock, créditos, HTML inerte, revisão e ausência de chamadas de aprovação/exportação/publicação automáticas.
- A descrição foi validada com mocks nesta entrega, não com análise de vídeo real. A escuta da amostra de voz anterior não valida a curadoria.
- `live` e `ready` públicos HTTP 200, API 0.5.5. Endpoints privados sem sessão HTTP 401. Login autenticado do usuário após deploy permanece para aceite humano; nenhuma sessão administrativa anterior foi reutilizada.
- Fonte implantada conferida em **266 hashes**, após correção UI1. Os 256 hashes anteriores foram verificados antes de atualizar, evitando sobrescrever divergências desconhecidas.
- Backup do banco restaurado em PostgreSQL descartável: schema 020, 80 tabelas e um usuário. Dump, código, Compose, segredos protegidos e mídia preservados no servidor. Nenhum teste escreveu em banco/fila produtivos.

Falhas encontradas durante preparação: arquivos de build frontend ausentes no servidor foram restaurados da cópia Mac; container sem root inicialmente não conseguia ler o diretório e executar ferramentas no tmpfs. As permissões foram ajustadas somente no ambiente descartável. O teste detectou associação ambígua de campos; rótulos acessíveis explícitos foram acrescentados e os testes repetidos com aprovação. Há um aviso de depreciação TestClient/httpx, sem falha.

## Recursos e custos

Testes backend limitados a 1 CPU/1 GiB; build/browser a 1 CPU/2 GiB, com execução temporária de ferramentas dentro do container. Não foi instrumentado pico global nesta entrega. Amostra pós-deploy e utilização de cada container em `POSTCHECK.json`; não confundir amostra com pico histórico.

Nenhuma chamada de inferência paga durante implementação/testes. Dependências públicas foram instaladas somente no container de build; custos correntes AWS não foram recalculados. Descrições solicitadas posteriormente pelo usuário consomem o saldo Alibaba existente, com limite total não renovável de US$ 0,50 e limite diário. Não foi contratada pesquisa paga de redes sociais.

## Arquivos e banco

Principais alterações: `viral47/links.py` novo, `viral47/service.py`, `viral47/router.py`, `reshare48/service.py`, `reshare48/router.py`, `backend/app/main.py`, novo `frontend/src/CaptionAssistant.tsx`, `ViralRadar.tsx`, `ResharePanel.tsx`, `api.ts`, versões de package e assets. Testes novos em `backend/tests/test_curation_workflow.py` e `frontend/tests/curation-ui.spec.ts`; contratos de autorização existentes ajustados. Configurações de rebuild TypeScript/Vite/index restauradas da cópia de recuperação. Nenhuma tabela nova.

Inventário completo e hashes em `docs/curation-20261207/SOURCE_HASHES.json`. Desenvolvimento isolado preservado em `/opt/slax-social/development/viral-curation-20261207`. EC2 é o ambiente principal; Mac é cópia de recuperação, não serviço em execução.

## Pendências que impedem concluir o objetivo integral

1. **Descoberta automática de vídeos em alta não implementada nas três redes.** Hoje é necessário trazer o link manualmente. Conectores exigem acesso permitido e homologação. Não se prometeu varredura global, métricas inventadas ou scraping não autorizado.
2. A API de pesquisa do TikTok exige elegibilidade específica; não pode ser presumida como opção para este projeto comercial. Instagram/Facebook têm escopos e permissões limitados; não equivalem a um catálogo global dos mais virais. A arquitetura deverá usar somente fontes e campos efetivamente autorizados, mostrando cobertura e métricas disponíveis.
3. Publicação real, OAuth e permissões das contas de destino continuam pendentes de configuração/homologação e autorização para a ação concreta. Exportar não publica.
4. Qualidade das descrições de vídeos reais requer avaliação humana; o modelo não recebe os arquivos de vídeo neste fluxo.
5. Marca em imagem personalizada, vínculo persistente mais rico entre arquivo/candidato, maior variedade de URLs compartilhadas e comparação de tendências entre fontes são evoluções futuras.
6. Arquivos sem candidato correspondente no radar dependem do registro manual de direitos do arquivo; não há verificação jurídica independente ou detecção de falsificação de autorização. Atribuição não substitui licença.

Documentação consultada: https://developers.tiktok.com/docs/en/research-api-faq/ ; https://developers.tiktok.com/products/research-api/ ; https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api ; https://developers.secure.facebook.com/docs/graph-api/reference/page/ .

## Rollback

Backup privado `/opt/slax-social/private/curation-20261207/backup`, imagens 0.5.4 preservadas. Restaurar o Compose anterior e recriar somente `api web` com `docker compose -p slax-social-ohio -f /opt/slax-social/compose.ohio.json up -d --no-deps --pull never --timeout 90 api web`. Restaurar fonte do arquivo anterior para coerência se o rollback for mantido. Não executar `down -v`, downgrade ou restore do banco produtivo. Schema não mudou. Rollback de aplicação preparado, não ensaiado em produção.

**Parecer:** GO para os componentes publicados e documentados; objetivo integral de descoberta automática e republicação integrada permanece parcial.

## Correção visual UI1

Frontend publicado como `slax-social-web:0.5.5-ui1`, API mantida em 0.5.5. A revisão visual revelou repetição do formulário de direitos causada por chaves React iguais entre irmãos; foram usados prefixos distintos. Tabelas ganharam rolagem interna no celular e o YouTube ficou recolhido como pesquisa opcional. TypeScript/Vite e dois Playwright repetidos passaram (7,4 s), incluindo formulário único, ausência de avisos de chave duplicada e ausência de overflow global em 390 px. Captura móvel conferida visualmente antes da publicação. Somente web foi recriada nessa correção. Compose anterior em `private/curation-20261207/compose.before-ui1.json`; imagens anteriores preservadas.
