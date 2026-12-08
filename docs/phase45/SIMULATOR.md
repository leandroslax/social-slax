# Fase 4.5 — Simulador de provedores

`VIDEOAPI_SIMULATE` controla o comportamento do adaptador mock:

| Valor | Efeito |
|---|---|
| `ok` (padrão) | progresso 0→100, conclui em 2 polls |
| `fail` | falha imediata `provider_failed`, permite retry |
| `timeout` | permanece em `processing` indefinidamente |

O resultado sempre carrega `simulated: true`, `published: false` e nunca é apresentado como geração real. Custo estimado/efetivo, teto de US$ 5 e revisão humana continuam valendo em qualquer modo.
