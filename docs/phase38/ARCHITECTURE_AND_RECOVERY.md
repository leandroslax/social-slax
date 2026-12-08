# Arquitetura e recuperação — candidata0.3.8-rc1

## Mudanças de contrato

A Fase3.8 substitui a política permissiva por prazo da3.7. Nenhum conteúdo sem decisão humana de vídeo pode chegar a `simulated_published`, mesmo após07:00 e mesmo com `auto_authorized_by` antigo. O campo antigo é preservado como histórico; status informa que foi ignorado. Solicitar nova autorização por silêncio retorna409. Provedores externos/publicação real continuam indisponíveis.

Aprovação e negativa usam vínculos distintos. Aprovar exige fontes, versão, mídia, perfil técnico e direitos atuais. Rejeitar/solicitar ajustes pode ocorrer depois de fonte/arquivo/direitos invalidados; usa hash `denial-only-v38`, que nunca concede aprovação/render/agendamento. O vínculo inclui a versão armazenada para evitar decidir sobre conteúdo diferente do visto. Negativa fenceia execução e conserva histórico.

Trechos automáticos longos não são mais cortados arbitrariamente em180caracteres: usam um span completo dentro do limite ou bloqueiam para revisão. Afirmações permanecem extrativas/atribuídas, sem redação livre ou garantia semântica. A aprovação de fonte não é aprovação de roteiro; aprovação de roteiro não é autorização de entrega.

## Lease do coordenador

Migration **011_stability38**, anterior010, acrescenta somente:

- `automation37_runs.coordinator_lease`: inteiro0, versão de fencing.
- `coordinator_lease_until`: timestamp nullable.
- `collection_attempts`: inteiro0, teto3na recuperação de pesquisa.

Linhas010 recebem defaults sem remoção de dados. Não há mudança produtiva. Downgrade destrutivo permanece bloqueado.

`execution38.execute` admite um coordenador por run, com lock transacional já existente. Lease300s, maior que hard timeout270s da task. Checkpoints validam versão/expiração/papel/cancelamento e renovam a lease. Um consumidor antigo não pode avançar depois de ser fenceado. A fila de render mantém leases/heartbeat próprios e concorrência global1do motor35.

Ao recuperar coleta interrompida: cancelar job antigo, criar `ResearchJob` novo, incrementar tentativa, persistir vínculo e liberar apenas o token Redis comprovadamente pertencente à coleta anterior. Nunca apagar lock de outro proprietário. O coletor verifica checkpoint/estado antes e depois da rede e antes de finalizar; cancelamento não pode virar sucesso ou inserir artigos depois de observado. Entrega duplicada de coleta não falha um job já running.

O token do lock é dado interno de coordenação, não credencial de provider. Não foi incluído em relatórios; fica restrito ao banco isolado durante os ensaios. Retry esgotado mantém bloqueio. Recuperação do render usa o mecanismo35existente; coordenação não abrange renderizadores legados ou outros projetos.

## Interface

Roteiro, fontes clicáveis, versão, tempo, estado, motivos legíveis e decisões/justificativas ficam no mesmo cartão da execução. Prévia só aparece depois de mídia pronta; aprovação de vídeo desabilitada antes disso. Rejeição/correção continuam acessíveis para conteúdo bloqueado. Regeneração cria versão nova e não reaproveita aprovação. Histórico usa horário de Brasília. CSS controla áreas/tamanhos/overflow em desktop e390px.

## Composição audiovisual

`design38.py` produz filtros nativos FFmpeg com grafismos próprios: hierarquia de título, selo de revisão, cartões de texto que mudam em até≈4,5s nas amostras, movimento discreto, indicador temporal e áreas seguras. Textos vão para arquivos UTF-8 com `expansion=none`, sem shell, URLs ou comandos provenientes das fontes. Não há gráficos de popularidade inventados nem mídia de terceiros.

A fala medida define os tempos; legenda proporcional por número de palavras e largura limitada. SRT/ASS não representam alinhamento ASR. NativeTTS/FFmpeg são placeholders técnicos conforme orientação do usuário; APIs futuras necessitam autorização/configuração e nova homologação, sem relaxar os gates.

## Limites da prova

Expiração de leases é acelerada em fixtures, não altera relógio do host. O Beat usa timer real com relógio editorial05:30sintético em seu próprio processo. Não é um ensaio noturno completo, HA, desastre de disco ou benchmark em pico. Resultados devem ser lidos com os logs/métricas e falhas registradas no relatório final.
