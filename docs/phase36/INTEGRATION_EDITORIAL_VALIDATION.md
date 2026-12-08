# Social SLAX — Fase3.6, etapa3
# Validação das integrações e do fluxo editorial

**06/11/2026, America/Sao_Paulo. Candidato0.3.5-dev/schema009, não implantado.**

## 1. Resumo executivo e parecer

Executadas **272 verificações backend, todas aprovadas e sem skips**, mais **34 verificações de um fluxo editorial sintético**: RSS em memória→radar→fontes→revisão de fontes em fixture→quatro propostas de roteiro→consentimento TTS→render real45s→prévia autenticada. MP4 reproduzido no Chrome com viewport móvel; H.264/AAC,1080×1920,45,002667s e decodificação integral validados. SRT/ASS conferidos contra os cues e duração.

O Qwen existente foi inspecionado **somente por leitura e GET**, incluindo modelo, socket, configuração e recursos. **Nenhuma inferência foi enviada.** Um teste controlado foi preparado como payload/plano, sem execução nem autorização implícita.

OAuth, permissões, expiração/revogação, publicação e falhas Instagram foram testados com mocks. **Não há transporte Meta real habilitado.** A consulta à documentação oficial ficou parcialmente bloqueada; não se declara homologação de endpoints/versão vigentes.

**Parecer: validação técnica executada, homologação integral pendente.** Foram identificadas lacunas que impedem tratar o motor como produção editorial profissional concluída:

1. Ausência de aprovação independente e persistida do roteiro3.5 **antes** do render; revisão de fontes e consentimento TTS não a substituem.
2. Ritmo:45s de vídeo contêm aproximadamente24,06s de fala e20,94s de preenchimento, decorrentes de alocação fixa por seção.
3. Reconciliação de publicação de resultado `uncertain` não implementada; o sistema bloqueia reenvio, mas não resolve o resultado remoto.
4. Qwen real, contrato/credenciais/permissões Meta e avaliação humana de qualidade permanecem não homologados.

Nenhum deploy, chamada paga, escrita externa ou publicação real. Nenhuma dessas lacunas foi mascarada por afrouxamento de validação ou aprovação automática.

## 2. Qwen existente — inspeção somente de leitura

Inspeção em06/11/2026,12:26:38 de Brasília. Evidência: [QWEN_READONLY.json](stage3/QWEN_READONLY.json).

| Item | Observado |
|---|---|
| Serviço |`qwen-server`, active/running |
| PID/início |1654762;30/10/2026,16:40:31UTC; NRestarts0 |
| Modelo |`Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf`, já carregado |
| Servidor |Metadata indica `llamacpp`; loopback127.0.0.1:8080 |
| Configuração de inicialização |4 threads, contexto8192, parallel1 |
| Metadata |GET `/health`, `/v1/models`, `/props` retornaram200; um modelo/slot |
| Defaults selecionados |`n_predict=-1`, temperatura≈0,8, top_k40, top_p≈0,95; defaults do servidor, não os limites de uma futura requisição Social |
| Cgroup systemd |MemoryMax e CPUQuota sem teto explícito (`infinity`) |
| Socket Social |`/run/qwen/social.sock` no container; volume `slax-social_qwen_socket`; socket0660, UID/GID10001 |
| Ponte |GET health pelo socket retornou200; nenhuma chamada de chat |
| RSS de processo |18.595.905.536bytes, aproximadamente17,32GiB |
| MemoryCurrent do serviço |18.737.393.664bytes, aproximadamente17,45GiB |
| CPU da amostra2s |0% de um núcleo lógico; não prova ociosidade permanente |
| RAM disponível do host |Aproximadamente12,91GiB; swap utilizada≈9,72GiB |
| Inferências/modelos novos |Zero inferências nossas; nenhum modelo carregado/instalado |

Somente opções permitidas foram extraídas de cmdline; não foi publicado ExecStart completo, ambiente ou chaves. `/props` foi filtrado; template/prompt bruto não foi exportado. Não foi feito hash/scan do arquivo grande de modelo ou dump de seus pesos.

### Riscos e limites

O lock Redis do Social coordena seus próprios consumidores, **não todos os projetos da EC2**. Parallel1 no servidor não assegura janela exclusiva nem ausência de filas de outros clientes. A utilização baixa em2s não autoriza iniciar inferência. Threads4, modelo residente e limites systemd abertos exigem coordenação com o responsável pelo host; nenhum limite foi modificado.

O modelo identificado é orientado a código pelo próprio nome; adequação editorial, latência, obediência ao JSON e qualidade em português **não foram demonstradas por metadata**. O adaptador atual restringe o Qwen à ordenação de IDs de afirmações fornecidas; o roteiro é montado de forma extrativa. Não se trata de redação livre validada.

No código candidato, o contexto padrão é4000 caracteres e o adaptador limita a saída a até256 tokens; são limites diferentes do contexto8192 do servidor. O timeout padrão do adaptador é30s. Caracteres não foram convertidos em tokens estimados. A guarda de recursos é ignorada em `ENVIRONMENT=test`; qualquer futuro teste real deve usar ambiente development com guardas explícitas, não copiar o ambiente dos mocks.

### Teste controlado preparado, não executado

[QWEN_CONTROLLED_TEST_PLAN.json](stage3/QWEN_CONTROLLED_TEST_PLAN.json) contém payload e critérios revisáveis:

- Uma única chamada futura, sem retentativa automática, pelo socket existente.
- Uma afirmação sintética rastreável; resposta somente com IDs permitidos; rejeitar IDs desconhecidos/duplicados ou texto extra.
- Temperatura0,1, teto128 tokens, timeout30s; confirmar ID atual de modelo antes de executar.
- Guardas propostas: RAM disponível≥8GiB, load1≤2 e janela acordada sem uso concorrente do modelo.
- Sem publicação ou aprovação automática; registrar uso real retornado, duração e estado do host.

**Exige nova autorização específica do usuário.** Nenhum POST de inferência real foi enviado. Timeout do cliente não comprova cancelamento do processamento no servidor; essa semântica também precisa de homologação controlada. O payload pronto não habilita flags nem fornece um executor automático.

## 3. Fluxo editorial e rastreabilidade

O ensaio local criou banco SQLite novo, privado, schema009. Não acessou PostgreSQL/Redis produtivos. RSS foi construído em memória e passou pelo parser/ingestão reais, sem coleta externa. Duas fontes/grupos e artigos distintos foram identificados como **SYNTHETIC**, com URLs `example.invalid` e textos explícitos de simulação. Não são notícias reais, fontes jornalísticas reais ou evidências de um acontecimento.

A revisão das fontes foi uma **ação simulada de administrador em fixture**, exercitando o endpoint e os requisitos de grupos/IDs/fingerprint; não foi uma confirmação humana de veracidade. Um pedido de roteiro anterior à revisão foi bloqueado. Alterar uma evidência ao final bloqueou novos roteiros, preservando o histórico.

Quatro tons testados: **informativo, investigativo, explicativo e entretenimento**, com histórico de versões e vínculo às fontes. A variação atual está principalmente na abertura; não comprova investigação jornalística ou domínio estilístico profissional. Sem Qwen real, as propostas foram determinísticas/extrativas, não apresentadas como geração livre de IA.

Três classes de afirmações foram mantidas em seções separadas:

- Fato atribuído: texto exato do trecho fornecido.
- Alegação atribuída, com indicação de que não é conclusão.
- Opinião atribuída à fonte.

Tentativa de inserir afirmação inventada e de relabelar alegação como fato foi rejeitada. Os testes backend também verificaram citações diretas, especulações, IDs desconhecidos, texto gerado adicional, fontes alteradas e falhas/timeouts do contrato Qwen com mocks. Cópia exata e heurísticas de linguagem **não certificam a verdade semântica**; afirmações falsas contidas em uma fonte ainda exigem revisão humana.

### Lacuna de aprovação do roteiro

O modelo `ScriptVersion35` não possui registro independente de aprovação antes de renderizar. A API aceitou202 para um roteiro proposto após revisão de fontes e consentimento de TTS, sem esse aceite separado. Esse comportamento foi registrado, **não declarado como requisito aprovado**. A aprovação técnica `approve_demo` ocorre depois do render e continua sem poder de publicação. A inspeção do handler mostra validação de arquivo/hash/acknowledgment, sem rechecagem própria de fontes e direitos nessa ação; portanto ela não deve ser tratada como autorização editorial completa. Não foi executada aprovação positiva do arquivo real para testar esse limite.

Não foi acrescentada aprovação fictícia ao vídeo real. Testes negativos de acknowledgment e hash impediram aprovação incompleta/adulterada. Aprovação de direitos, conteúdo e roteiro continua sendo conceitos distintos.

## 4. Produção audiovisual, legendas e qualidade

Um vídeo real de45s foi gerado localmente usando o motor candidato, FFmpeg e a voz **Luciana `pt_BR` já instalada no macOS**, confirmada pela lista do sistema. Nenhuma voz/modelo foi baixado. A marca visual informa **DEMONSTRAÇÃO SINTÉTICA**; mídia é composição gráfica original, sem imagens de terceiros.

| Verificação | Resultado |
|---|---|
| MP4 |3.339.700bytes |
| Vídeo |1080×1920,9:16,H.264,24fps |
| Áudio |AAC,48kHz; PCM decodificado com pico15187 e RMS3053 em escala16bits |
| Duração |45,002667s |
| Integridade |SHA-256 e decodificação integral validados |
| Legendas |11 cues SRT e11 eventos ASS |
| Tempos SRT versus cues |Erro máximo0s na precisão armazenada |
| Tempos ASS versus cues |Erro máximo0,005s pela precisão do formato |
| Canvas ASS |1080×1920 |
| Reprodução |Chrome desktop headless, viewport390×844, play e seek reais sem erro |
| Prévia/autenticação |API retornou arquivo ao autenticado e401 ao anônimo |
| Estado final |`awaiting_review`, human_approval=false, publish_enabled=false |

SHA-256 do MP4: `251c3781edc142a3d71424e154939ab303be7cdf208b17912787b13afd9357dc`.

As legendas agrupam palavras proporcionalmente **dentro da duração medida da fala de cada seção**. Não há alinhamento por palavra/ASR. Conferir os timestamps não comprova pronúncia ou sincronia labial/palavra a palavra. A voz identificada é PT-BR; inteligibilidade, naturalidade e contexto ainda requerem escuta humana.

### Problema de ritmo observado

Cada uma das cinco seções recebeu9s. A fala medida totalizou24,064s, com20,936s de preenchimento. Aproximadamente46,9% das janelas PCM de200ms ficaram abaixo do limiar de baixa amplitude≈−40dBFS. Esse indicador **não é uma nota de qualidade ou detecção semântica de silêncio**; complementa a medição dos paddings.

A composição tem longas pausas e espaço gráfico abstrato. O frame inspecionado apresentou marca e legenda legíveis, mas não valida coerência de todas as cenas, retenção, naturalidade ou padrão profissional. **Não se declara o vídeo profissionalmente aprovado.** Recomenda-se distribuir duração pela fala/cenas e revisar o ritmo antes de nova avaliação humana, sem acelerar voz ou encurtar contexto indiscriminadamente.

Evidências: [QC](stage3/MEDIA_QC.json), [frame](stage3/editorial-frame.png), [prévia Chrome móvel](stage3/browser-preview-mobile.png), [reprodução](stage3/BROWSER_PLAYBACK.json).

[MP4 local para revisão](/Users/leandrosantos/Documents/ChatGPT/Social/private/phase36-stage3/editorial-a47e5aac/media/1d10a03e-d2a4-4d7c-a143-d6561c2f816e/preview.mp4) · [Áudio extraído para escuta](/Users/leandrosantos/Documents/ChatGPT/Social/private/phase36-stage3/narration-preview.wav).

O browser reproduziu arquivo local; a autenticação foi testada separadamente por TestClient. Não se afirma nova versão do painel implantada ou preview autenticado da nova release pelo domínio público. O teste alterou o hash de uma evidência **após** o render para testar invalidação; a prévia permanece um artefato sintético histórico, sem aprovação.

## 5. Direitos e aprovação humana

A regressão incluiu19 casos de plataforma/direitos e9 do painel editorial, além das precondições Instagram. Foram verificados ausência de autorização, palavra-chave insuficiente, expiração/revogação, evidência alterada, origem/escopo/rede incompatíveis, revisão vinculada por hash, alteração de autoria e permissões.

Esses testes usam documentos e decisões **sintéticos**. Não são autorizações legais para republicar mídia real. A interface/servidor mantém origem de terceiros separada de produção original e aprovação de direitos distinta de aprovação editorial/publicação. A validação documental do software não certifica poderes do autorizante ou autenticidade jurídica.

O vídeo novo não passou por aprovação positiva automática. Testes unitários de decisões positivas existentes são fixtures isoladas; não aprovam o MP4 desta etapa ou conteúdo produtivo.

## 6. Instagram/OAuth — revisão e mocks

Foram executados38 casos de integração técnica Instagram e12 de preparação, incluídos nos272 totais. Cobrem state vinculado à sessão, uso único/replay, Origin/CSRF, papéis, ciphertext/vínculo/rotação do cofre, expiração/renovação, falha de autenticação, revogação/desconexão e corrida entre callback/desconexão/revogação de papel.

Publicação simulada passou por preparação→processing→ready→`simulated_published`, com aprovação explícita de fixture, idempotência e rechecagem de direitos. `published=false` permanece. Foram exercitados401/403/429/5xx, erro incerto, pré-condições técnicas, arquivo alterado e ausência/expiração/revogação de direitos. **HTTP MockTransport interceptou todas as operações de provedor; nenhum POST/DELETE externo ocorreu.**

### Reconciliação: parcial, não concluída

Polling de processing e mapeamento de estados estão implementados/testados. Em resultado incerto de POST, a operação fica `uncertain`; nova tentativa não reenvia o POST. Esse bloqueio previne duplicação, mas **não resolve se a ação ocorreu remotamente**. Não existe rotina homologada de reconciliação para buscar, confirmar e persistir o resultado incerto. O teste `test_reel_uncertain_post_not_retried` confirma a permanência nesse estado. Não foi chamado esse comportamento de reconciliação concluída.

### Documentação oficial e configuração

A coleção oficial Meta no Postman distingue **Facebook Login** de **Instagram Login** e lista, para este último, os escopos `instagram_business_basic` e `instagram_business_content_publish`. Os exemplos Reels consultados estão na seção Facebook Login; não servem para homologar automaticamente o host/fluxo Instagram Login. [Coleção oficial da Meta](https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api).

O código candidato solicita somente esses dois escopos de negócios, sem mensagens/comentários. A página oficial de [Business Login](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/business-login/) retornou429; [Content Publishing](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing/) não ficou acessível pela ferramenta. Não houve contorno de bloqueio. **Endpoints, versão, regras completas de lifetime/refresh e revogação não foram integralmente reconfirmados.** `v25.0` continua fixture de testes, não recomendação de versão vigente.

Antes de conexão real: App ID/Secret do produto correto, conta profissional autorizada, callback HTTPS exato, cofre/chave externa, permissões efetivamente concedidas, App Review/modo de acesso adequado e mídia HTTPS segura, além da revalidação oficial dos contratos. Não foram lidos segredos ou consultada conta real nesta etapa. Transporte real permanece ausente/bloqueado, inclusive quando flags ou credenciais fictícias aparecem nos testes. Mocks em produção também são bloqueados.

[Revisão de documentação](stage3/META_DOCUMENTATION_REVIEW.json) e [contratos históricos e limites](../phase34/META_CONTRACTS.md).

## 7. Testes e recursos desta rodada

| Execução | Resultado / consumo |
|---|---|
| Backend completo |272 aprovados,0 falhas,0 skips;69,76s; aviso preexistente Starlette/httpx |
| Fluxo editorial novo |34 verificações aprovadas;77,31s do validador |
| Quatro tons |Quatro propostas geradas/testadas; **um** vídeo de45s renderizado |
| Contratos produção35 |28 casos da suíte, incluindo Qwen mock e gates de execução |
| Inteligência/RSS |32 casos da suíte, incluindo parser/SSRF/deduplicação/evidências |
| Render |76,317s no manifest;76,68s na medição externa incluindo verificações subsequentes |
| CPU filhos do render |25,71s acumulados |
| Maior RSS de filho |125.026.304bytes≈119,23MiB; não memória total da árvore |
| Disco local observado |`private/phase36-stage3`≈9,77MiB antes da documentação final; artefatos/evidências no Mac |
| Reprodução Chrome |Play e seek aprovados; viewport móvel, não dispositivo físico |
| Lint |Ruff do novo helper aprovado; código da aplicação não modificado |

A suíte backend e o render rodaram em paralelo no Mac; os tempos **não são benchmark isolado ou medição de capacidade da EC2**. O QC privado usa `audioop` no Python3.12, que emite aviso de depreciação; não foi incluído como dependência nova da aplicação. A inspeção Qwen foi leitura de recursos preexistentes, não consumo de uma inferência. PostgreSQL/Redis/Celery reais homologados na etapa2 não foram reiniciados; este ensaio usa SQLite/Redis simulado e execução síncrona explícita.

Resultados: [backend e casos por módulo](stage3/BACKEND_TEST_RESULTS.json), [fluxo e roteiros](stage3/EDITORIAL_FLOW.json), [lacunas](stage3/GAPS.json) e [índice de integridade](stage3/EVIDENCE_INDEX.json). Os5 Playwright completos da etapa anterior não foram recontabilizados como nova execução; aqui houve o teste específico de reprodução do arquivo.

## 8. Custos: medidos versus futuros

**Chamadas reais de inferência Qwen:0; OpenAI:0; geração paga de imagem/vídeo/TTS:0; publicações reais:0; custo externo de API de geração:US$0.** Tokens de inferência real: não aplicável. Tokens fictícios retornados por mocks não foram convertidos em consumo ou cobrança.

Foram medidos CPU, maior RSS de filho, disco, duração local e recursos já observáveis do Qwen. Esses valores não são preços. Infraestrutura AWS preexistente, eletricidade e contabilização de consultas AWS/SSM não foram apuradas como custo zero.

Estimativa futura depende de autorização, provedor/modelo, tokens reais, duração/quantidade de gerações e retentativas. Separar tarifas vigentes de orçamento e custo efetivo; sem esses parâmetros não há estimativa monetária confiável. O plano Qwen limita a futura amostra a128 tokens de saída, mas **não representa tokens já consumidos nem preço estimado de API**.

## 9. Preservação e arquivos

No fechamento, os **54 containers cadastrados**, incluindo os sete de homologação já parados, conservaram IDs, StartedAt, estados e reinícios comparados ao fim da etapa2. Permanecem29 running. Nginx, Qwen e OpenJarvis preservaram PID/início/estado; hashes Nginx iguais. Social live/readiness200 e versão pública0.3.1; Qwen/OpenJarvis200. Nenhum container foi iniciado/parado nesta etapa e nenhuma configuração remota alterada.

[Preservação](stage3/PRESERVATION.json), [leitura final](stage3/INFRA_FINAL_READONLY.json). Disponibilidade final não é auditoria contínua de SLA ou qualidade do Qwen.

Criado helper local `scripts/validate-phase36-editorial.py`; banco/mídias/logs somente em pasta nova `private/phase36-stage3`. Nenhum dos196 arquivos do candidato foi modificado. README, ROADMAP e relatório geral atualizados; evidências em `docs/phase36/stage3`. O helper exige autorização de TTS local na CLI, força flags Qwen/pagos desabilitadas e usa banco novo privado. Não foi sincronizado para produção.

## 10. Pendências e próximos passos recomendados

- **Qwen real:** requer autorização específica, janela coordenada, limites e execução única do plano; ainda não homologado.
- **Revisão de roteiro pré-render:** implementar decisão independente e vinculada à versão, com invalidação por edição/evidências. Ausência foi documentada; não corrigida nesta etapa de validação.
- **Ritmo/qualidade:** reduzir os paddings excessivos pela distribuição temporal de fala/cenas e submeter áudio, fontes e imagem à revisão humana. Não promover a demonstração a vídeo profissional aprovado.
- **Instagram:** reconfirmar contratos oficiais e credenciais/permissões; implementar reconciliação segura antes de qualquer transporte de escrita. Não tratar estado `uncertain` como sucesso ou retentar cegamente.
- **Entrega de mídia e homologação externa:** URL temporária segura, rede, callbacks e lifecycle reais continuam pendentes; tudo isso separado de aprovação editorial e direitos.
- **Implantação:** continua fora do escopo. Build final de release, backup/rollback e validação com dados representativos permanecem gates próprios conforme etapa2.

**Etapa de verificação documentada; integração e qualidade profissional não integralmente homologadas. Nenhuma próxima etapa iniciada.**
