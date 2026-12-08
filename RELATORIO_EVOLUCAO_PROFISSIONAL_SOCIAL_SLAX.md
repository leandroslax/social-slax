# Social SLAX / R4DAR — evolução profissional

**Data:** 18/11/2026 · **Candidato local:** `0.5.0-dev` · **Migration candidata:** `019_professional_editorial`.

**Parecer: continuidade da homologação isolada autorizada; evolução integral ainda não concluída. Não implantar este candidato em produção nem ativar publicação/provedores.**

## 1. Resumo executivo

A auditoria e o plano arquitetural foram registrados antes do código em [DIAGNOSTICO_E_PLANO.md](docs/pro-evolution/DIAGNOSTICO_E_PLANO.md). A implementação foi incremental no mesmo repositório: novo domínio de direção editorial integrado ao radar e estúdio, reutilizando autenticação, banco por ambiente, Redis/Celery, upload/arquivo existente, direitos, auditoria e runner FFmpeg.

Entregas concretas: assuntos configuráveis como GTA VI; busca RSS/indexação; conector oficial de metadados YouTube com gates; scores explicáveis e dados ausentes nulos; marca com versões/logo PNG; transcrição fornecida pelo usuário vinculada à mídia; propostas de cortes e edição de intervalos; render real 1080×1920 H.264/AAC com legendas/CTA; decisões, políticas revogáveis e jobs persistentes. Foram produzidos três MP4s reais de 15/30/60 s com mídia e fala sintéticas próprias, todos pendentes de revisão humana.

A produção permaneceu em **0.4.4-rc1/schema 018**, com as contas e o login `raphasou.vieira@gmail.com` preservados. A nova interface não está publicada no domínio. O código novo é bloqueado em `ENVIRONMENT=production`, mesmo com a flag de desenvolvimento ligada; não alterar o ambiente para contornar esse gate.

## 2. Escopo funcional implementado

### Assuntos e YouTube Intelligence

- Cadastro/edição/pausa de assuntos, termos relacionados, exclusões, idioma/região, fontes, frequência, prioridade e pesos.
- Reutilização de `radar_sources`/`radar_articles` e do coletor com intervalos/SSRF; sem segundo cadastro de RSS.
- Busca manual por tema ou URL HTTPS do YouTube; normalização estrita de IDs, sem utilizar URL arbitrária como destino de rede.
- Cliente de leitura na API oficial, preparado para pesquisa, canal/playlist, data, duração, ordenação, lives/arquivos e metadados disponíveis. Uma página de até 20 itens, primeiro idioma/região configurados; filtros de API são contratos, não homologação upstream.
- Reserva persistida de quota por ambiente, erros redigidos, timeout e resposta limitada; chave somente em arquivo privado, fora de URL/UI/logs.
- Estatísticas ausentes permanecem nulas. YouTube mostra licença/condições reportadas quando disponíveis, sem inferir direito de uso. Retenção de cache limitada e exclusão explícita preparadas.
- Trend Score RSS é lexical/editorial, não previsão de popularidade. Crescimento, engajamento, credibilidade e interesse não foram inventados. Score derivado de YouTube permanece bloqueado por política até homologação/permissão aplicável.

### Mídia, cortes e marca

- Reutilização de `reshare_sources` e do upload existente; verificação de namespace, checksum e direitos antes de analisar/renderizar/servir o arquivo.
- Transcrição manual via SRT no editor, convertida para segmentos tipados com timestamps e proveniência. Autorização por plataformas/validade; para terceiros, declaração isolada não basta: há exigência de autor e referência verificável, sujeita à revisão administrativa.
- Extração real de áudio, sinais de silêncio e cenas FFmpeg; janela de até 600 s para sinais e limite de mídia de duas horas no probe. Não são reconhecimento semântico, diarização ou ASR.
- Adaptador faster-whisper offline preparado, sem instalação/download. O endpoint permanece bloqueado até homologação do modelo e contrato de direitos.
- Clip Score com fatores disponíveis, justificativas e fatores não avaliados. Seleção por limites de frase, deduplicação de intervalos e ajustes manuais. Seleção automática local restrita ao perfil Shorts conferido e ao teto de 60 s; outras plataformas pedem homologação.
- Marcas e versões imutáveis, cores/configuração editorial, fonte/legenda, enquadramento, CTA e PNG próprio validado. Render aplica nome/wordmark ou asset enviado; não houve criação de logotipo definitivo.
- Enquadramento `fit` preserva conteúdo/HUD; corte central é opção manual. Não há rastreamento de rostos/assuntos nem animações profissionais completas.
- Saídas MP4, ASS e SRT; normalização de áudio, codec/duração/resolução/decode conferidos. Aprovação administrativa exige atestado de visualização e notas. Exportação final permanece bloqueada antes da aprovação; aprovação não publica.

### Orquestração e segurança

- Jobs `queued → running → succeeded/failed/blocked/cancelled`, idempotência com restrição de banco, retry limitado a três tentativas e recuperação por lease.
- Lock Redis e lock de arquivo limitam trabalhos deste módulo por ambiente. Dois workers reais receberam entregas duplicadas sem duplicar o render.
- Permissões do ator, direitos e validade são rechecados durante o processamento. Revogação interrompe o trabalho; mudança de hash invalida a proveniência.
- Políticas manual/semiautônoma/autônoma controlada existem para **pesquisa RSS somente**, com autorização datada, revogável e pausa. Não automatizam produção inteira, gasto ou publicação.
- Agentes são responsabilidades no mesmo runtime: decisões de pesquisa, verificação, vídeo, direção, marca, QA e bloqueio de publicação ficam registradas quando executadas. Marketing oferece extração local de metadados; não representa um estrategista multimodal/LLM homologado.

## 3. Arquitetura, APIs e banco

Novo pacote `backend/app/editorialpro/`: contratos, modelos, pesquisa/orquestração, leitor YouTube, scoring, mídia, perfis e adapter ASR. O frontend `ProfessionalIntelligence.tsx` entra no radar existente e no estúdio existente, sem novo aplicativo.

O escopo de dados vem da sessão/associação resolvida pelo `accounts18`, nunca de um workspace arbitrário no body. Banco, cache, fila, mídia e segredo continuam por ambiente. A suite testou IDs de assunto/marca de outra conta como inacessíveis.

Migration **aditiva 019**: dez novas tabelas, `pro_topics`, `pro_discoveries`, `pro_observations`, `pro_jobs`, `pro_brands`, `pro_brand_versions`, `pro_transcripts`, `pro_clips`, `pro_policies`, `pro_decisions`. PostgreSQL isolado passou de **68 para 78 tabelas**, preservando o usuário sintético anterior; `alembic check` limpo. SQLite descartável também recebeu 018→019 sem drift. Nenhuma migration produtiva.

Inventário: [API_AND_TABLES.json](docs/pro-evolution/API_AND_TABLES.json), com **23 caminhos / 27 operações** em `/api/pro/`. Grupos: status, assuntos/pesquisa/descobertas, marcas/versões/logo/políticas, transcrições/análise de fontes, cortes/metadados/render, jobs/ações/mídia e decisões.

## 4. Testes e evidências

| Verificação | Resultado |
|---|---|
| Backend completo final | **462 aprovados / 2 skips / zero falhas**, 81,64 s |
| Testes novos | 31 do módulo profissional + um de proteção por disco baixo |
| Playwright completo | **12 aprovados**, 53,4 s; novo fluxo repetido após ajustes de pesos e fixture |
| TypeScript/Vite | Build aprovado |
| Ruff do escopo modificado verificado | Aprovado, lista no registro de lint |
| PostgreSQL/Redis/Celery/FFmpeg reais isolados | **34 verificações aprovadas**, 95,418 s no programa principal |
| Render adicional com proteções finais | 15 s reais, engine FFmpeg, revisão pendente |
| Reprodução Chrome dos três MP4s | Duração, dimensões e avanço do player conferidos, zero erros de página |
| Backup do laboratório | Dump sintético restaurado, incluindo uma cópia final após o smoke test |
| Produção | 93 containers anteriores sem mudança de IDs/início; Nginx/unidades e 137 arquivos ativos da API iguais |

Os dois skips são testes específicos que exigem FFmpeg no PATH do Mac. Não foram convertidos artificialmente em passes. A ferramenta real foi reutilizada no container Studio existente na EC2. Há aviso de depreciação Starlette/httpx sem falha.

Os testes de política/ASR/YouTube cobrem gates e mocks. A autenticação upstream YouTube, transcrição automática, crash prolongado e aprovação editorial humana real não foram homologados. Os mocks de render usados para testar permissões não são as amostras MP4: estas foram efetivamente codificadas e decodificadas por FFmpeg.

Principais evidências: [JUnit final](docs/pro-evolution/FINAL_BACKEND_JUNIT.xml), [laboratório](docs/pro-evolution/LAB_EVIDENCE.json), [smoke real](docs/pro-evolution/FINAL_CODE_SMOKE.json), [Chrome](docs/pro-evolution/MEDIA_BROWSER.json), [preservação produtiva](docs/pro-evolution/PRODUCTION_PRESERVATION.json), [inventário/hashes](docs/pro-evolution/SOURCE_MANIFEST.json).

Capturas: [radar](docs/pro-evolution/radar-desktop.png), [estúdio desktop](docs/pro-evolution/studio-desktop.png), [mobile](docs/pro-evolution/studio-mobile.png), [galeria real](docs/pro-evolution/real-render-gallery.png).

## 5. Vídeos reais e qualidade

| Alvo | Resolução | Codecs | Execução no worker | Bytes | Revisão humana |
|---|---|---|---|---|---|
| 15 s | 1080×1920 | h264/aac | 8.758 s | 2,047,302 | Pendente |
| 30 s | 1080×1920 | h264/aac | 16.370 s | 4,096,772 | Pendente |
| 60 s | 1080×1920 | h264/aac | 32.805 s | 8,167,872 | Pendente |

Todos têm decode integral aprovado e cópia local com SHA-256 conferido. A voz PT-BR foi gerada pelo eSpeak existente a partir de uma frase técnica conhecida; as legendas usam os tempos dessa construção. **Não houve reconhecimento de fala, diarização ou alinhamento palavra a palavra.** A estética é uma amostra técnica com barras/imagens sintéticas, não um piloto profissional de notícia/gameplay. Naturalidade, retenção e aceite editorial continuam pendentes.

Galeria local: `private/pro-evolution/gallery.html`. Arquivos: `private/pro-evolution/examples/15s.mp4`, `30s.mp4`, `60s.mp4`, com SRT/ASS correspondentes. A cópia foi feita por túnel SSM autenticado, encerrado ao final; o servidor de artefatos esteve somente na rede interna do laboratório, sem porta publicada no host.

## 6. Infraestrutura, recursos e custos

EC2 existente `i-0dce308878f46f79d`, região `us-east-1`, perfil `slaxai` autenticado na auditoria. API produtiva **0.4.4-rc1**, banco **018**, 68 tabelas e 611 artigos preservados. Site/live/ready e OpenJarvis HTTP 200. Login atual do Raphael e isolamento existentes não foram alterados.

Qwen: a configuração consultada indica `Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf`, contexto 8192, quatro threads, paralelo 1, porta 8080. O socket bridge existe com modo 660/UID-GID 10001; `/health` e `/v1/models` não responderam adequadamente. Isso não demonstra modelo carregado ou inferência disponível. Nenhum processo foi iniciado/reiniciado nem modelo adicional carregado.

Laboratório: PostgreSQL, Redis, dois workers, runner, servidor interno de artefatos e runner final de smoke, todos em containers novos. **Os sete estão parados**; dados, dump, mídia, fonte e volumes foram preservados em `/opt/slax-social/private/pro-evolution-20261118`. Nenhuma porta pública e nenhum segredo/volume produtivo montado.

Limites principais: PostgreSQL 384 MiB/0,25 CPU; Redis 128 MiB/0,10 CPU; cada worker 384 MiB/0,75 CPU; runner 512 MiB/0,75 CPU. O módulo admitiu um job por ambiente. Duas amostras Docker registraram aproximadamente 458 MiB no conjunto inicial; são snapshots, majoritariamente em repouso, **não picos de RAM/CPU durante cada render**. O histórico completo está na evidência do laboratório. O diretório de dados principal tinha cerca de 27,8 MB antes do render adicional; essa medida não inclui o volume PostgreSQL, imagens-base ou overhead Docker.

EC2 ao final: memória disponível **24.199 GiB**, disco livre **119.887 GiB**, load **0.183/0.334/0.388**. Inventário final: 100 containers cadastrados, 39 em execução, preservando os 93 anteriores. Variações globais do host não são consumo exclusivo deste trabalho.

O Mac apresentou aproximadamente **1,3 GiB livres**, abaixo do guard audiovisual existente de 2 GiB. Não foi apagado conteúdo para liberar espaço. Renderização local pesada permanece bloqueada por essa condição. Os testes unitários de ritmo passaram a isolar o recurso de disco; um teste separado comprova que a proteção impede síntese/render com pouco espaço. O guard produtivo não foi enfraquecido.

**Custos efetivos desta evolução:** zero chamadas pagas, zero inferências Qwen, zero consultas reais à YouTube Data API, zero publicações, zero downloads de modelos. Não houve compra de créditos, EC2 nova ou serviço contratado. A infraestrutura AWS existente tem seu custo habitual, não apurado nesta rodada. Não há estimativa financeira de providers apresentada como gasto real.

## 7. Problemas corrigidos

- Escritas curtas em SQLite competiam com o heartbeat: ajuste do limite transacional antes da consulta independente de lease, preservando cancelamento/fencing.
- Idempotência concorrente: restrição de banco e recuperação da linha vencedora; teste com duas threads produz um único job.
- Revogação durante render: conferência de direitos/ator/validade durante checkpoints, além da verificação final de checksum.
- Armazenamento legado: removido fallback para pasta temporária global; falta de escrita no volume agora falha explicitamente. Fixtures usam armazenamento próprio.
- Logo/legendas: PNG validado por tamanho/dimensões/CRC; SRT/ASS sem comandos de override fornecidos pelo usuário.
- Aprovação/exportação: revisão exige visualização e notas; final sem aprovação não pode ser exportado pela API.
- Falhas intermediárias de testes: seletor acessível ambíguo e execução Playwright fora de seu diretório corrigidos; dois testes de ritmo dependiam do disco real do Mac e foram separados do teste de capacidade. Resultados finais acima, sem mascarar a limitação do host.

## 8. Estado por fase e pendências

| Fase | Estado | Pendências impeditivas de conclusão integral |
|---|---|---|
| A | Parcialmente homologada | Leitura YouTube real, credencial, revisão de termos/privacidade e permissões para métricas derivadas; semântica ainda lexical. |
| B | Parcialmente homologada | ASR real, diarização, alinhamento palavra a palavra e análise semântica multimodal; modelos/provedor dependem de autorização. |
| C | Parcialmente homologada | Qualidade editorial humana, smart tracking, acurácia semântica dos cortes, testes prolongados e perfis automáticos das demais redes. |
| D | Parcialmente homologada | Editor NLE completo, comparação visual avançada, animações de abertura/encerramento, biblioteca de FX licenciados e voz definitiva; nem todos os campos preparados têm efeito de render. |
| E | Parcialmente homologada | Semiautonomia/autonomia de produção completa; testes de crash/recuperação prolongada e monitoramento de pico por job. Marketing atual é extrativo e não usa IA. |
| F | Bloqueada / não executada | Credenciais, consentimentos, APIs reais, autorização de publicação/gasto e analytics autorizado; nenhuma publicação externa. |

Além disso: upload produtivo continua limitado a **128 KiB no Nginx**; o volume original da API foi observado como somente leitura. O limite de 200 MiB do backend não supera essas condições. Sem autorização produtiva para tratar proxy/mount e validar streaming/concorrência de uploads, não declarar ingestão de vídeos grandes funcional no domínio.

Fontes legadas eventualmente armazenadas fora do volume correto precisam de inventário/migração controlada por hash antes de uso neste pipeline; nenhum arquivo antigo foi removido ou movido automaticamente. As bibliotecas de efeitos/trilhas e os assets definitivos de intro/outro dependem de direitos e arquivos aprovados.

## 9. Arquivos, integração e implantação futura

Criados: pacote `editorialpro`, migration 019, testes profissionais, `ProfessionalIntelligence.tsx`, E2E profissional e fixture própria, diagnóstico, contratos, matriz de aceite, evidências e este relatório. Modificados: configuração, main/worker, integração `accounts18`, armazenamento legado `reshare48`, Alembic env, fixtures/testes de recursos, Radar/Studio/styles/main frontend, manifests npm, servidor local de testes e documentação.

O inventário de hashes contém os nomes exatos. O candidato não foi sincronizado sobre o checkout produtivo nem instalado nas imagens dos serviços existentes. Apenas cópias de laboratório receberam código para testes; o pacote original e o patch de segurança do laboratório são preservados como evidências. Ajustes finais de UI/scoring/contrato também foram cobertos localmente; não se está alegando que uma única imagem release imutável foi homologada para implantação.

Plano específico em [DEPLOYMENT_PLAN.md](docs/pro-evolution/DEPLOYMENT_PLAN.md). Exige autorização produtiva própria, credenciais/permissões quando aplicáveis, snapshots/backups recentes e restauráveis de **todos** os ambientes, build de imagens finais, canário, migrations por banco e validação de recursos/proxy. Não aplicar o Compose histórico, mudar `ENVIRONMENT` para contornar gates, reiniciar Qwen/OpenJarvis/Nginx ou executar downgrade/prune.

## 10. Como revisar agora

1. Abrir `private/pro-evolution/gallery.html` no navegador para as três amostras técnicas, todas pendentes de revisão.
2. Consultar as capturas e evidências deste relatório; nenhuma conclusão de qualidade humana foi criada automaticamente.
3. Para explorar o painel local, executar somente o servidor descartável `scripts/serve-test.py` e Vite, em loopback. Ele contém fixtures sintéticas e nunca deve apontar para dados/serviços produtivos.
4. No radar, abrir **Assuntos e YouTube**; no estúdio, abrir **Direção de cortes e Brand Studio**. Criar marca/assunto, fornecer mídia própria e SRT, revisar scores e ajustes.
5. YouTube real e ASR mostram bloqueios até configuração/autorização/homologação. A nova interface não aparece ainda em `social.slax.com.br`.

A continuidade recomendada é homologar uma credencial oficial de leitura e um mecanismo autorizado de transcrição, resolver as condições de upload/armazenamento mediante aprovação e obter avaliação humana das amostras. Esta entrega não inicia publicação real nem declara concluída a evolução profissional integral.
