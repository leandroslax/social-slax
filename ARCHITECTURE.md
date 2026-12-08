# Arquitetura — 0.5.5

React/TypeScript/Vite → web Nginx em loopback → FastAPI → PostgreSQL 17. Redis/Celery para coleta, agendamento e vídeo. API/web 0.5.5; vídeo 0.5.4; coleta/scheduler 0.5.3. Schema 020, 80 tabelas.

Curadoria manual reutiliza ViralCandidate; URL normalizada identifica a plataforma. Nenhum fetch é executado no cadastro. Upload grava a URL existente em ReshareSource, sem migration. Se o link corresponde ao candidato, as checagens de aprovação/exportação/download consultam também a autorização atual do radar e a plataforma do job. Prévia é autenticada para revisão e não constitui direito de publicar.

CaptionAssistant reutiliza conversas/mensagens do editor e o adaptador Alibaba com limites existentes. Envia contexto escrito sob clique explícito; créditos são acrescentados localmente. Não envia arquivo de vídeo nem concede aprovação. Descoberta automática nas três redes não implementada; status expressa esse bloqueio.

[Relatório](RELATORIO_CURADORIA_REPUBLICACAO_0_5_5.md) · [Arquitetura anterior](docs/curation-20261207/ARCHITECTURE-before-055.md).
