> Documento da análise inicial. Atualização técnica: OAuth, cofre, fila e ciclo de Reels foram implementados **somente para mocks**. Contratos reais continuam pendentes de reconferência. Consulte [contratos e limites](META_CONTRACTS.md) e [relatório técnico atual](../RELATORIO_FASE3_4_SOCIAL_SLAX.md). As descrições de “futuro” abaixo registram o desenho original, não o status atual.

# Instagram — arquitetura de preparação da Fase 3.4

Estado: proposta e validações locais. Nenhuma conexão Meta, publicação ou configuração produtiva.

## Decisão inicial

Priorizar **Instagram API com Instagram Login**, para uma conta profissional autorizada. Não misturar seus escopos/identificadores com o caminho Instagram API com Facebook Login. O segundo caminho possui requisitos próprios, incluindo vínculo com Página; não se presume esse vínculo na conta Radar.

A categoria Empresa de mídia/notícias e a conversão para Empresa são informações do proprietário, não uma validação por API nem aprovação de permissões. App ID, App Secret, token, ID/username de conta autenticada e permissões concedidas continuam ausentes.

Fonte primária consultada: [coleção oficial Meta no Postman](https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api), seção Instagram Login. Proposta de menor privilégio: `instagram_business_basic` para a primeira conexão de leitura; `instagram_business_content_publish` somente quando a publicação for implementada, autorizada e revisada. Não solicitar mensagens, comentários, anúncios ou insights apenas por conveniência. Escopos finais, versão Graph API e revisão do app devem ser revalidados quando o cadastro for liberado.

A [documentação direta Meta](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/) retornou429. Não houve tentativa de contornar o limite nem o bloqueio de cadastro do proprietário. A coleção pública foi usada como referência documental, sem executar suas requisições. Sua seção Facebook Login não é prova dos requisitos do fluxo escolhido.

## Arquitetura alvo — ainda não executável

```mermaid
flowchart LR
    U[Administrador autenticado] --> P[Painel Instagram]
    P --> A[API e RBAC existentes]
    A --> O[OAuth futuro: state, sessão e callback exato]
    O --> V[Cofre criptografado futuro]
    A --> R[PostgreSQL: revisão, direitos e versões]
    R --> Q[Fila futura de operações Instagram]
    Q --> W[Worker próprio com concorrência 1]
    W --> M[API oficial Meta]
    W --> E[Estados e auditoria sem tokens]
```

Na Fase3.4 só existem preparação e pré-checagem local. Os blocos OAuth/cofre/operações Meta são contratos/propostas, não implementações nem serviços ativados. Nenhuma nova tarefa foi registrada no Celery/Beat.

## Limites atuais de código

- `app/instagram/preparation.py`: contexto reportado, dependências, escopos propostos e estado bloqueado imutável. Sem cliente HTTP ou leitura de credenciais.
- `GET /api/instagram/preparation`: diagnóstico autenticado. Sempre `connected=false`, nenhuma permissão/métrica e nenhuma capacidade remota ativa.
- `GET /api/instagram/publications/{id}/preflight`: diagnóstico local para admin/editor, com limite de acesso. Reutiliza rascunhos, direitos e revisão de vídeo. Não faz escrita SQL, concede aprovação, cria fila ou chamada externa. O rate limiter existente pode atualizar seu contador Redis quando o endpoint for usado.
- Mesmo com aprovação local e direitos vigentes, `eligible_for_external_execution=false`. Credenciais/flags colocados no ambiente não mudam esse bloqueio.
- Fingerprint da proposta inclui rascunho e hash **registrado** da mídia; não é chave de idempotência remota nem prova de bytes atuais. Integridade, áudio e frame rate precisam de inspeção final.
- `/platform/connections` mantém as cinco entradas por compatibilidade/histórico, mas apenas Instagram fica no escopo inicial. Outros conectores continuam desligados e recolhidos no painel. Nenhum registro antigo foi excluído.
- Nenhum formulário recebe App Secret, senha do Instagram ou token. Não implementado callback; o caminho listado é proposta e responde404 hoje.

## OAuth futuro

Quando o cadastro Meta estiver liberado, preparar o aplicativo correto e confirmar redirect exato HTTPS. Caminho reservado apenas na documentação: `/api/instagram/oauth/callback`. Não foi cadastrado nem exposto no Nginx.

Antes de implementar/ativar:

1. State criptograficamente aleatório, só hash no Redis/DB, TTL curto e consumo atômico único, vinculado ao usuário/sessão/purpose/redirect. Rejeitar state reutilizado, ausente, expirado e tentativa por outra sessão. Usar PKCE somente conforme suporte efetivamente confirmado no fluxo oficial escolhido.
2. Redirect fixo, sem URLs de retorno arbitrárias. Negação de consentimento não cria conexão parcial.
3. Code/token exchange exclusivamente no servidor e hosts oficiais. Não registrar query do callback, códigos, segredos, tokens, headers Authorization ou resposta bruta. Observar também logs do proxy, antes da ativação.
4. Verificar identidade/tipo profissional e permissões reais retornadas. Não derivar conta/IG ID de nome de perfil nem de ID de Página de outro fluxo.
5. Rotação/expiração/revogação e reconexão auditadas, sem retornar token para o frontend.

Cadastro bloqueado por segurança é dependência externa: aguardar o fluxo normal da Meta. Não criar contas alternativas para contornar a proteção nem insistir em solicitações automáticas.

## Persistência futura — desenho, sem migration nesta fase

Schema produtivo permanece005; schema007 do candidato anterior possui ativos, versões, direitos e publicações reutilizáveis. Nenhuma tabela de tokens existe hoje.

Proposta futura, a revisar antes de escrever migration:

| Entidade | Conteúdo proposto |
|---|---|
| Conta Instagram | ID retornado pela API, tipo/verificação, escopos concedidos, usuário responsável e estado da conexão |
| Tentativa OAuth | Hash do state, sessão/ator, purpose, TTL, consumo único e redirect validado |
| Credencial | Ciphertext autenticado, key ID, validade, rotação/revogação; sem token em JSON/auditoria |
| Operação remota | Rascunho/revisão/hash da mídia/conta, chave única, container ID, media ID, estados e erro sanitizado |
| Snapshot de métricas | Indicador, valor realmente retornado, data de observação, escopo e origem API |

Cofre deve usar criptografia autenticada com biblioteca auditada. Chave de proteção fora do banco/backup comum, por segredo restrito e rotação identificável. Não implementar criptografia caseira. Backups devem separar dados e mecanismo de recuperação das chaves. Isso ainda é trabalho técnico futuro; App Secret disponível não o resolve sozinho.

## Publicação futura com revisão humana

Reutilizar `Publication`, `VideoVersion` e `RightsRecord`:

- Vincular autorização individual à conta de destino, revisão do texto, créditos/fontes e SHA-256 real da mídia. Revalidar direitos/expiração e fonte antes da submissão.
- Preparar container, consultar processamento e publicar como etapas distintas, com IDs persistidos antes de avançar.
- Timeout após submissão/publicação vira resultado desconhecido: não repetir POST com uma chave nova. Reconciliar IDs/status antes de retry. A idempotência local não deve ser apresentada como garantia nativa da Meta.
- Concorrência1 e polling limitado; nenhuma nova agenda/residente até validação da capacidade.
- Nenhum estado Publicado sem resposta oficial reconciliada. Cancelamento local pode não desfazer ação remota já efetivada.
- Publicar teste real exigirá autorização explícita, além de OAuth/permissões. Aprovação editorial não habilita o transporte nesta fase.

## Entrega de mídia e segurança

O arquivo atual exige cookie de sessão. A Meta não pode usar esse cookie e não se deve abrir o endpoint privado atual. A coleção oficial documenta entrega via URL alcançável pelo provedor no fluxo apresentado; o mecanismo exato deve ser confirmado para o fluxo escolhido.

Projetar entrega HTTPS de arquivo específico, com validade curta, hash/versão vinculados, Range e limitação de acesso/retries; não usar token de sessão nem expor diretório/listagem. Assinaturas em URLs exigem cuidado com logs/referers. Não tornar links estritamente single-use sem considerar múltiplas leituras/Range do provedor. Nenhuma URL pública, bucket, porta ou regra Nginx foi criada.

O perfil local de pré-checagem mantém a política Social de 1080×1920, H.264 e 3–60 segundos. São limites internos conservadores, **não uma cópia completa das regras da Meta**. Metadados ausentes permanecem desconhecidos. Não se homologou áudio, MOV, duração aceita pela conta ou uma publicação real.

## Radar e métricas

A primeira conexão deve começar com dados da conta profissional autorizada. Não tratar Instagram Login como buscador irrestrito de todo vídeo público. Descoberta de terceiros, insights e limites de acesso dependem de endpoints/permissões específicos a confirmar. Não inventar visualizações/compartilhamentos nem converter métricas manuais anteriores em métricas da API.

## Plano de retomada

1. Liberar cadastro Meta pelo procedimento oficial; confirmar app/fluxo/versão/escopos com documentação atual.
2. Implementar OAuth seguro e cofre, com testes de state, replay, sessão, criptografia e rotação.
3. Homologar conexão somente leitura em ambiente isolado, verificando identidade e permissões reais.
4. Implementar mídia e operações remotas persistentes; ensaiar timeout/reconciliação com mocks explicitamente identificados.
5. Solicitar autorização separada para publicação de teste. Implantação em produção exige outra autorização e backup/rollback revisados.
