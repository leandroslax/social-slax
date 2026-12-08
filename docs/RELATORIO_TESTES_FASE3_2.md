# Social SLAX — testes da Fase 3.2

Data: 05/11/2026. Candidato **0.3.2-dev**, esquema **006_generation** em desenvolvimento isolado na EC2. Produção **0.3.1 / 005_editorial**, sem implantação desta fase.

## Resultados finais

| Grupo | Resultado | Evidência / alcance |
|---|---|---|
| Python/API e regressão | **124 passaram**, 24,67 s | Inclui testes anteriores e novos casos de contrato, consentimento, cache, finanças, perfis, cancelamento e recuperação |
| Ruff | Passou | Backend, migrações, testes e scripts |
| React/TypeScript/Vite | Passou, 5,98 s | JS 291,37 kB; gzip 87,32 kB; CSS 35,07 kB |
| Navegador Chromium | **1 fluxo completo passou**, 23,6 s; total 30,3 s | Primeiro acesso, radar, pautas, estúdio, versões, storyboard, consentimento, simulação, provedores, observabilidade e sessão |
| Desktop/mobile | Passou no fluxo isolado | 1280×900 e 390×844, screenshots e verificações de overflow |
| PostgreSQL | Passou | Migrações, registros antigos, locks, reservas e JSON de planos |
| Redis/Celery | Passou com serviços reais de teste | Uma execução local consumida pelo worker, com MP4 e idempotência |
| FFmpeg | Passou | MP4s sintéticos de 15/30/45/60 s, decodificação completa e checagens de codecs/duração/legendas |
| Download de prévia | HTTP **206** autenticado e **401** anônimo | Range de 64 bytes e cabeçalho MP4 conferidos na API isolada |
| APIs externas reais | **Não executadas** | Somente documentação e MockTransport; cobrança zero |
| Qwen real | **Não executado** | Adaptador anterior preservado/desativado |

O único aviso Python da regressão foi a depreciação preexistente Starlette/httpx. Não impediu os testes; não houve alteração ampla de dependências para suprimi-lo.

## Mídia local autorizada

Arquivos próprios de teste: imagens geométricas com grid, vídeo `testsrc2`, fala eSpeak PT-BR, tom de fundo e sinais breves sintetizados. Não representam notícia nem resultado de provedor externo. Formato configurado: 1080×1920, 24 fps, MP4/H.264/AAC.

| Alvo | Duração medida | Tempo final observado | Tamanho | Clipes reutilizados | Perfil local |
|---|---|---|---|---|---|
| 15 s | 15.016 s | 5.82 s | 6,660,445 bytes | 3/3 | mock-pt-br-female |
| 30 s | 30.004 s | 21.60 s | 13,154,416 bytes | 0/3 | mock-pt-br-male |
| 45 s | 45.013 s | 14.53 s | 19,731,769 bytes | 3/3 | mock-pt-br-female |
| 60 s | 60.001 s | 37.57 s | 26,274,677 bytes | 1/3 | mock-pt-br-male |

Os tempos misturam cache frio e quente e não são benchmark de qualidade ou latência de IA. As primeiras execuções, antes do cache final, levaram 12,27/19,12/28,07/37,04 s para 15/30/45/60 s. Os clipes inalterados podem ser reutilizados, enquanto o MP4 final precisa ser recomposto.

Ao alterar somente a narração da cena intermediária de um teste de três cenas, **duas cenas foram reutilizadas**. Um teste de falha após persistir a primeira cena confirmou reaproveitamento no próximo job. A amostra de 15 s teve frames do primeiro clipe comparados: os hashes diferem, comprovando movimento no quadro e não apenas troca de legendas.

As legendas foram verificadas quanto a ordem, limites por cena e duração total A/V; a voz local usa alinhamento proporcional à duração medida. **Não foi testado alinhamento forçado nem precisão palavra a palavra.** A resposta ElevenLabs com timestamps foi testada apenas por fixtures HTTP válidas/inválidas.

A naturalidade da fala, mistura sonora subjetiva, reprodução manual completa do novo MP4 em navegador e qualidade jornalística de mídia real **não foram homologadas**. A decodificação FFmpeg e os controles da interface foram testados separadamente. A amostra permanece para revisão humana.

## Segurança, orçamento e recuperação

- Nenhum transporte real é aceito pelos codecs nesta release; credenciais reais não são carregadas.
- Codecs OpenAI imagem/voz, Runway submit/poll/cancel e ElevenLabs timestamps exercitados com HTTP mocks.
- POST com timeout retorna estado de submissão incerta e não é repetido automaticamente. GET transitório usa backoff limitado; circuit breaker e saneamento de resposta inválida testados.
- Perfis: leitor consulta storyboard, mas não registra consentimento nem executa geração; administrador registra consentimento de teste. Sem aprovação de conteúdo.
- `local_fixture` é rejeitado em ambiente de produção mesmo com flag ligada; prévia exige autenticação e caminho gerenciado.
- IDs/caminhos, hashes, assinatura de arquivo, direitos pendentes e texto ASS não confiável cobertos por validação/testes; nenhuma URL externa foi baixada.
- Cancelar interrompe o processo filho próprio; teste de processo dormindo terminou em menos de três segundos. Nenhum processo compartilhado foi sinalizado.
- Idempotência, falha após checkpoint/cache e liberação/reconciliação de reservas foram exercitadas.

Concorrência PostgreSQL: **oito concorrentes**, reserva fictícia de 30 cada e limite mensal 100, em produções diferentes: **três aceitos**, pico reservado 90. Reconciliação de 10 por reserva totalizou **30 unidades fictícias**, não cobrança. Os registros permanecem no banco isolado.

O teste de API inicialmente encontrou o limite zero após esse consumo fictício. A fixture foi corrigida para usar limites de ledger simulado explícitos no processo de teste, preservando as linhas existentes. Transporte pago permaneceu bloqueado e orçamento pago real zero.

## Migração e compatibilidade

- Fixture de esquema 004 preservada ao aplicar 005/006, inclusive execução antiga com `lease_version=0`.
- Reserva criada no esquema 005 sem campo mensal permaneceu existente com `month=NULL` após a 006.
- `alembic check` sem diferenças em PostgreSQL.
- SQLite descartável **003 → 006** preservou usuários/pautas e passou no Alembic.
- A imagem 0.3.1 original aceitou o plano de controle antigo e rejeitou 11 documentos novos, diagnosticando a limitação de rollback.
- O artefato 0.3.1 com contrato tipado compatível leu **12/12 planos**, incluindo o histórico pela função da API antiga, no esquema 006 isolado. Não alterou dados nem foi aplicado em produção.

## Estabilidade e evidências

Na conferência final, **29/29 containers originais preservados**, mesmos IDs/horários/health status; oito serviços Social saudáveis, domínio readiness 200, produção 0.3.1/schema005 e Qwen editorial desativado. Processos Nginx/Qwen/OpenJarvis preservados. Containers e monitor temporários da fase foram parados, conservando volumes, imagens, caches, fixtures e logs.

[EVIDENCIAS_FASE3_2.json](EVIDENCIAS_FASE3_2.json) contém métricas, formatos, resultados da fila e ensaio de rollback. Logs completos e capturas estão na EC2 em `private/development/phase32` e nas cópias locais privadas da entrega. Estes testes não equivalem a homologação dos provedores reais ou implantação.
