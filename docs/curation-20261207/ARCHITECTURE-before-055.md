# Arquitetura atual — 0.5.4, 07/12/2026

React/TypeScript/Vite → web Nginx em loopback → FastAPI → PostgreSQL 17. Redis 7.4 mantém filas e contadores; Celery worker coleta, scheduler agenda e worker de vídeo executa com concorrência 1. Sete serviços em execução; migrate é tarefa histórica concluída.

API/web/vídeo usam 0.5.4; coleta e scheduler continuam em 0.5.3 por não precisarem destas correções. Schema 020, 80 tabelas, nenhuma migration nesta entrega.

Alibaba é um adaptador editorial HTTP com endpoint/modelo fixados, chave em arquivo somente leitura montado apenas na API, timeout, contexto limitado, trava global e reserva atômica Redis. Propostas passam pelas validações editoriais existentes e exigem aplicação humana. Limite não renovável US$ 0,50 estimado e 20 chamadas/dia. Contadores Redis devem ser preservados. Instâncias não raiz de workspace não recebem a autorização/chave do ambiente raiz.

Estúdio continua distinto do planejamento iniciado pela conversa. Importação de pauta aprovada exige vínculo à tendência e verificação atual, sem salvar ou aprovar implicitamente. Upload usa ffprobe real; render FFmpeg limita threads; prévia e resultado final têm propósitos/permissões diferentes. Exportação exige direitos atuais e não publica em rede social.

ACCOUNTS_ENABLED=false: os ambientes independentes antigos não foram recriados na Ohio. Não interpretar o código de multiambiente como implantação ativa.

[Relatório e APIs](RELATORIO_CONCLUSAO_OPERACIONAL_SOCIAL_SLAX_0_5_4.md) · [Arquitetura histórica](docs/completion-20261207/history/ARCHITECTURE-before-054.md).
