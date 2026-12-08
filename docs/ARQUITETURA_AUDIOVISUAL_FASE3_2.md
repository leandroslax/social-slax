# Social SLAX — arquitetura audiovisual da Fase 3.2

Candidato **0.3.2-dev / 006_generation**, somente no desenvolvimento isolado da mesma EC2. Produção permanece **0.3.1 / 005_editorial**.

```mermaid
flowchart TD
  A[Radar, fontes e roteiro existentes] --> B[Plano imutável de cenas]
  B --> C[Storyboard e cotação com hash]
  C --> D[Consentimento humano exclusivo de teste]
  D --> E[Execução idempotente e reserva simulada]
  E --> F[Celery e leases existentes]
  F --> G[Cache persistente por cena]
  G --> H{Modo permitido}
  H -->|Mock| I[Referências e eventos simulados]
  H -->|Fixture local em ambiente test| J[Registro de mídias autorizadas]
  J --> K[eSpeak PT-BR e clipes FFmpeg]
  K --> L[Legendas, trilha, sinais e composição]
  L --> M[Validação e MP4 sintético autenticado]
  I --> N[Revisão humana pendente]
  M --> N
  P[Codecs HTTP OpenAI, Runway, ElevenLabs] -. somente MockTransport .-> I
```

## Reutilização e limites

FastAPI, sessões, RBAC, auditoria, PostgreSQL, Redis, Celery, planos/produções/roteiros, templates, análise de retenção, triagem de evidências e editor da 0.3.1 foram reutilizados. Não há segundo editor, modelo, instância, porta pública ou serviço de monitoramento permanente.

O novo `GenerationPanel` é um painel dentro do editor de cenas existente. Suporta storyboard, estimativa, modo de teste, consentimento, progresso, cache, provedores e observabilidade. O editor existente mantém ordem, duração, descrição, narração, legendas, provedor, voz, trilha e versões.

## Contratos e persistência

- Planos incluem 15/30/45/60 s, provedor visual por cena, texto de legenda independente, ID de arquivo gerenciado, perfil de voz, trilha e sinais sonoros.
- Storyboard e cotação são derivados do plano; hash inclui conteúdo, parâmetros e referências de preço. Alterar a revisão ou cotação invalida o consentimento anterior.
- `av_generation_consents`: administrador, plano, hash, modo e notas. Não é aprovação editorial nem autorização de gasto.
- `av_scene_artifacts`: cache único por produção/roteiro/fontes e parâmetros da cena. Checkpoints são persistidos para recuperação; revisões não sobrescrevem cache histórico.
- `av_simulation_budget_months` e coluna nullable `month` na reserva existente: limites/reconciliação simulados mensais, preservando reservas da 005.
- Execuções, cancelamento, leases, heartbeat, idempotência e auditoria reutilizam `av_simulation_runs` e os mecanismos existentes.

O cache de metadados identifica mudanças de cena; o cache físico FFmpeg usa hash do arquivo de origem, voz, velocidade, narração, duração, movimento e transição. Legendas e ordenação podem exigir recompor o MP4 final, mas os clipes de mídia inalterados são reutilizados. Não se promete evitar uma recomposição tecnicamente necessária.

## Adaptadores

Os codecs HTTP possuem requests limitados, timeout, estados de tarefas e erros saneados. Aceitam exclusivamente `httpx.MockTransport` nesta release: chave em variável de ambiente ou orçamento não habilitam tráfego real. Não carregam credenciais reais.

OpenAI imagem/voz e ElevenLabs voz são respostas síncronas preparadas; Runway usa submissão, polling e cancelamento. GET transitório tem backoff limitado. POST com timeout é ambíguo e **não é repetido automaticamente**; circuit breaker impede insistência. URLs de saída continuam metadados não confiáveis e não são baixadas automaticamente. Alinhamento ElevenLabs é validado; não foi usado para afirmar precisão real da voz local.

A orquestração atual executa mocks ou fixtures locais. Um caminho externo de produção, transporte real, ingestão de arquivos de provedores, comprovação de cobrança e recuperação de submissão ambígua exigem ativação/implementação controlada após autorização. Mocks não comprovam esse fluxo real.

## Compositor local

Opera apenas com autorização de teste e em ambiente `test`; a API bloqueia `local_fixture` em produção mesmo com flag ligada. Arquivos vêm de registro gerenciado com ID, nome restrito, hash, licença, revisão e atestação de direitos. Sem URL arbitrária, playlist ou caminho enviado pelo usuário.

FFmpeg/ffprobe são processos próprios com timeout, sem shell, protocolos `file,pipe`, formatos permitidos, limites de arquivo/resolução/duração, filtros fixos e um thread de codificação. Cancelar interrompe somente o processo filho do teste. O container limita CPU/RAM e não monta arquivos ou segredos da produção.

Saída: 1080×1920, 24 fps, MP4/H.264/AAC; imagens com zoom/pan, vídeo local, cortes/fades curtos, narração PT-BR, legendas com destaque ou fade, marca de teste, tom de fundo e sinais breves nas trocas de cena. **Dissolvência sobreposta entre dois vídeos não está implementada**; a interface descreve o fade efetivo.

Os tempos de legenda da voz eSpeak derivam proporcionalmente da duração medida de fala por cena. Há validação de limites e duração A/V, mas não alinhamento forçado ou garantia palavra a palavra. Naturalidade profissional e qualidade jornalística visual não foram comprovadas com padrões geométricos.

## Segurança e finanças

Sessões, origem/CSRF, perfis, auditoria e aprovação anterior são preservados. Administrador consente apenas o teste; editor pode executar com consentimento vigente; leitor consulta e não autoriza/gera. O MP4 de teste requer sessão, ambiente de teste, execução concluída e caminho gerenciado.

Locks seguem produção → mês → dia → reserva. Reconciliação trava mês → dia → reserva e permanece idempotente. Os valores mensais, diários e por vídeo nesta etapa são **simulados**. Os limites pagos reais são zero e tráfego de provedores está bloqueado. Um ledger de cobrança real e ativação paga não estão homologados por esta prova.

Observabilidade: estados, fila Redis, tentativas, cache por cena, rastreamento, tempos e tamanhos locais, eventos de provedor, reservas e consumo fictícios. Tokens anteriores são estimativas; não há métricas sociais inventadas ou publicação.

## Compatibilidade de rollback dos planos

A 0.3.1 original valida contratos com campos extras proibidos e não aceita duração de 15 s. Portanto, apenas voltar suas imagens após gravar planos 3.2 não garante leitura desses novos planos. O rollback requer um artefato de compatibilidade: runtime 0.3.1 com o contrato tipado de planos atualizado, sem novos endpoints de geração ou permissividade genérica. As imagens originais permanecem preservadas. O ensaio desse artefato e os limites são registrados no plano de rollback.
