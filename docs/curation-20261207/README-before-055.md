# Social SLAX — Central Editorial

**Produção: versão 0.5.4 em https://social.slax.com.br, validada em 07/12/2026.**

Plataforma para radar de notícias, fontes, pautas, conversa editorial com IA, roteiros, uploads, renderização, direitos e revisão humana.

[Relatório completo da versão](RELATORIO_CONCLUSAO_OPERACIONAL_SOCIAL_SLAX_0_5_4.md) · [Guia de uso com telas](docs/completion-20261207/COMO_USAR.md) · [Evidências](docs/completion-20261207) · [Arquitetura](ARCHITECTURE.md) · [Implantação e rollback](DEPLOYMENT.md) · [Pendências](ROADMAP.md).

## Ambiente principal e recuperação

A **EC2 é o ambiente principal** de execução, configuração e desenvolvimento isolado. O Mac mantém uma cópia de segurança para reconstrução em outra EC2. Novos segredos devem ser configurados diretamente no servidor.

## Evolução em preparação na EC2

[Narração natural](docs/natural-voice/IMPLEMENTATION.md): três perfis, comparação sem custo e adaptador ElevenLabs atualizado, testados em desenvolvimento na EC2 (42 testes), em `/opt/slax-social/development/natural-voice-20261207`, com 260 hashes conferidos. Não implantados na aplicação pública; áudio real depende de chave/voz e teto específico. A cópia Mac inclui essas mudanças para recuperação, posteriores ao manifesto produtivo 0.5.4.

## Estado atual

- Sete serviços saudáveis na EC2 Ohio; PostgreSQL schema `020_editor_conversations`, 80 tabelas. Nenhuma migration nesta atualização.
- Alibaba `qwen-flash` habilitado sob ação explícita no Editor/equipe/planejamento. Duas chamadas fictícias reais validadas. Orçamento estimado total não renovável de US$ 0,50 e 20 chamadas/dia, sem fallback silencioso.
- Roteiro manual e importação literal de pauta aprovada vinculada ao Radar; upload MP4/MOV, marca d’água, prévia e download final autenticado com direitos atuais.
- 573 testes backend passaram no Mac (6 skips de mídia); 105 testes Linux passaram, cobrindo mídia real; 24 Playwright passaram. Não somar suítes sobrepostas.
- Publicação Instagram/YouTube, geração paga de imagem/vídeo/voz, Qwen local e OpenCode desabilitados nesta instalação.

## Limites importantes

**O projeto completo ainda tem pendências.** Calendário/Analytics não estão completos; projeto iniciado só pela conversa ainda não gera todo o MP4 automaticamente. Contas e mídias da EC2 antiga não foram recuperadas.

**Ambientes privados/compartilhados não foram reprovisionados (`ACCOUNTS_ENABLED=false`). Equipe não cria ambientes independentes.** Não cadastrar usuários que devam permanecer isolados até homologar esse requisito.

A IA produz propostas, não garante veracidade nem direitos. Aplicação, aprovação e publicação são ações distintas. Nenhuma publicação foi feita nesta entrega.

## Desenvolvimento

Backend FastAPI/SQLAlchemy/Alembic, PostgreSQL, Redis/Celery; frontend React/TypeScript/Vite; FFmpeg/eSpeak para demonstração sintética. Segredos ficam fora do código. Consulte a arquitetura e os scripts existentes antes de executar testes ou deploy; nunca usar banco/filas produtivos como fixtures.

A fonte e os relatórios anteriores foram preservados. [README anterior — histórico, não configuração atual](docs/completion-20261207/history/README-before-054.md). O Compose canônico da instalação atual é `/opt/slax-social/compose.ohio.json`; não aplicar exemplos históricos indiscriminadamente.
