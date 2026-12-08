# Narração natural — preparação técnica

07/12/2026. **Preparado e testado no desenvolvimento isolado da EC2; ainda não implantado na aplicação pública.** A produção permanece na versão 0.5.4 do relatório anterior.

## Entrega

Reutilizado o adaptador ElevenLabs já existente, sem instalar SDKs/modelos. Três perfis de direção por solicitação: conversa natural, explicativa e dinâmica. Eles ajustam estabilidade/velocidade mantendo o mesmo timbre configurado; **não são três vozes diferentes**. Naturalidade e sotaque ainda precisam de avaliação auditiva real.

O adaptador continua usando `eleven_multilingual_v2` e `/v1/text-to-speech/{voice_id}/with-timestamps`, preservando o alinhamento de caracteres para as legendas. Removido `language_code=pt`: a documentação oficial informa que esse parâmetro não é suportado pelo Multilingual v2. Voz adequada e texto brasileiro determinam o sotaque; não prometer PT-BR só pelo nome de um parâmetro.

O perfil faz parte do contrato e da chave de idempotência usada pela interface, de modo que mudar a direção não reutilize silenciosamente outro resultado. Continua exigindo licença registrada, plano válido, autorização financeira, reserva de custo e chave configurada. Sem fallback para eSpeak, clonagem automática ou publicação.

Nova ação autenticada `GET /api/professional/dossiers/{id}/voice-preview-plan`, restrita a admin/editor: retorna três opções com o **mesmo trecho literal**, limitado a 240 caracteres, sem modificar o plano, gerar áudio ou chamar provedores. No painel **Vídeos gerados por IA**, selecione um plano existente: a seção de narração prepara a comparação e permite escolher a direção para a geração futura já protegida pelos controles financeiros. Ainda não existe botão que gere as três amostras de áudio pagas em lote.

Prompt editorial ajustado para frases curtas, transições simples e português falado; não adiciona tags de emoção/pausas à narração e não autoriza inventar fatos. Essa alteração de prompt foi testada em regressão com contratos/mocks; não foi feita inferência real para aferir sua qualidade subjetiva.

## Arquivos

- Novos: `backend/app/professional/voice.py`, `backend/tests/test_voice_direction.py`, `frontend/src/VoiceDirection.tsx`, `frontend/tests/voice-direction.spec.ts`, `scripts/configure-elevenlabs.py`.
- Alterados: `backend/app/professional/clients.py`, `router.py`, `backend/app/editorchat/prompt_runtime.txt`, `frontend/src/PlatformHub.tsx`, README e roadmap.
- Nenhuma migration ou tabela nova. Nenhuma alteração de produção ou consumo externo nesta etapa.

## Validação

- 42 testes de voz + módulo profissional passaram (incluem os seis testes novos).
- 29 testes de regressão de conversa/projeto de vídeo passaram.
- Os seis novos testes foram repetidos após revisão e passaram; não somar como testes adicionais.
- TypeScript/Vite: build aprovado.
- Playwright: três testes passaram, incluindo comparação desktop 1440 px, mobile 390 px e regressão profissional. A comparação usa respostas mock, explicitamente sem áudio.
- Ruff: aprovado nos arquivos Python envolvidos.
- Falhas da preparação dos testes: ambiente restrito inicialmente impediu bind em loopback; execução autorizada de teste local resolveu. Um erro de sintaxe no harness foi corrigido antes do resultado final aprovado. Nenhuma falha foi mascarada como teste passado.
- Sem chamada real ElevenLabs, sem MP3 natural produzido, sem avaliação humana de voz, sem render novo ou deploy. Custo externo desta etapa: **nenhuma chamada**.

Capturas da interface de desenvolvimento: [desktop](preview-1440.png), [mobile](preview-390.png). Logs nesta pasta.

## Ambiente principal

A EC2 é o ambiente principal. Candidato completo em `/opt/slax-social/development/natural-voice-20261207`, 260 hashes verificados e 42 testes aprovados em Linux no servidor (8,84 s), sem rede no container de teste. Evidências em `EC2_PREPARATION.json` e `EC2_VALIDATION.log`. O Mac mantém cópia para recuperação e não é necessário para operar o sistema. Os testes Mac acima antecederam essa definição de ambiente e não são um requisito de execução.

## Configuração segura para homologar áudio real

1. No painel ElevenLabs, escolher uma voz adequada ao português brasileiro e conferir licença/uso comercial. Se usar voz personalizada, registrar consentimento e direitos; clonagem não está autorizada por esta implementação.
2. Criar uma chave restrita. Não enviar pelo chat, print ou arquivo público.
3. Dentro da sessão SSH da EC2, executar:

```sh
sudo python3 /opt/slax-social/scripts/configure-elevenlabs.py
```

4. Informar a chave na entrada oculta, o Voice ID e o teto específico de testes de áudio. Enter no teto registra zero. O teto anterior de US$ 1 autorizava os modelos de texto Alibaba/Factory; não foi reutilizado para voz.
5. O auxiliar apenas salva arquivos protegidos na EC2: `secrets/elevenlabs_api_key` e `private/elevenlabs/configuration.json`; recusa sobrescrita e não habilita gastos. Não há chave real ElevenLabs salva por esta etapa. O auxiliar recusa execução fora de `/opt/slax-social`, para evitar configuração acidental no Mac.
6. Após configuração, conferir preço vigente, licença e montar o segredo apenas no serviço necessário; cadastrar limite/autorização pelos mecanismos financeiros existentes. A autorização financeira registrada pelo auxiliar é metadado de preparação, não reserva operacional por si só.
7. Preparar geração limitada das amostras, ouvir as opções e escolher antes de compor o vídeo completo. Só então homologar naturalidade e sincronização com o áudio real. Não declarar esse caminho validado antes desses testes.

## Continuidade

Pendente: configuração da conta/voz, geração limitada das amostras reais, escolha humana, homologação final e implantação desta evolução. Melhorias de cenas, trilha e eventual Runway seguem posteriores, sem contratação ou ativação nesta etapa.

Documentação consultada: [Speech with timing](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps), [Voice settings](https://elevenlabs.io/docs/api-reference/voices/settings/get), [Text to speech](https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech).

## Reteste após salvar permissões — 07/12/2026

Uma única tentativa adicional retornou HTTP 402, código `payment_required`. Nenhum áudio gerado; demais amostras interrompidas. Reserva conservadora acumulada de US$ 0,148 para duas tentativas, não custo faturado; fatura não verificada. Bloqueio financeiro do provedor exige conferir plano/saldo/elegibilidade da voz. Não contratar ou repetir automaticamente. Produção preservada. Evidência: `VOICE_PILOT_RETEST.json`.

## Amostra gratuita gerada na EC2 — 07/12/2026

Permissões de leitura confirmadas, conta Free, 10.000 créditos e excedente desativado. Voz padrão Roger usada em uma única geração com texto em português: MP3 mono 44,1 kHz, 5,746939 s, 92.412 bytes, HTTP 200 e decode integral aprovado. Esta é voz padrão originalmente identificada como inglês, não voz brasileira nativa certificada: sotaque/naturalidade dependem de escuta humana. Uso somente não comercial, sem aprovação humana ou publicação. Configuração da produção não foi alterada; Matheus permanece no cadastro anterior, candidato Roger registrado separadamente. Evidências `FREE_VOICE_SAMPLE.json`, áudio `samples/roger-free-ptbr.mp3`. As reservas monetárias anteriores não são custo faturado desta chamada gratuita. O auxiliar inicial de teste gratuito apresentou erro de sintaxe antes de chamar o provedor e foi corrigido.
