# Fase 4.7 — Arquitetura do Radar de Virais

## Princípio

O módulo **não faz varredura global do Instagram**. A API oficial não oferece Explore, ranking global de Reels nem ranking de áudios. O que existe é: cadastro manual de URLs, dataset MOCK de demonstração e um adaptador preparado para fontes oficiais futuras.

## Fluxo implementado

```mermaid
flowchart LR
  A[Cadastro manual ou dataset MOCK] --> B[Observações de métricas]
  B --> C[Viral Score 0-100]
  C --> D[Áudios e temas da amostra]
  C --> E[Recomendação por plataforma]
  E --> F[Direitos autorizados?]
  F -->|não| G[Aprovação bloqueada]
  F -->|sim| H[Aprovação humana]
  H --> I[Fila de republicação simulada]
```

## Viral Score

| Componente | Peso padrão | Fonte |
|---|---:|---|
| Crescimento do engajamento | 25 | ≥3 observações reais de views |
| Engajamento (curtidas+comentários+compartilhamentos/views) | 20 | métricas da última observação |
| Intensidade de debate (comentários/1k views) | 15 | métricas |
| Adaptação multiplataforma | 15 | regra de formato/tema |
| Novidade | 10 | horas desde a coleta |
| Curiosidade (heurística textual) | 10 | legenda |
| Alinhamento de audiência | 5 | tema versus editorias |

- Pesos configuráveis em `Viral_w_*`.
- Componentes ausentes são excluídos e a confiança cai; **confiança < 0,5 → "Dados insuficientes"**.
- Faixas: 85–100 máxima, 70–84 alta, 50–69 monitoramento, 0–49 baixa.
- Explicação por componente e disclaimer de amostra.

## Direitos

`viral_rights` guarda titular, autorizante, tipo, evidência, validade, plataformas, uso comercial e edição, com estados `pending/authorized/refused/revoked`. Aprovar exige autorização válida para a plataforma; expirada ou revogada bloqueia. Conteúdo próprio (`origin=own`) dispensa autorização de terceiros.

## API

| Método | Rota | Papel |
|---|---|---|
| GET | `/api/viral47/candidates` | admin/editor |
| POST | `/api/viral47/candidates` | admin/editor |
| POST | `/api/viral47/seed` | admin |
| GET | `/api/viral47/candidates/{id}` | admin/editor |
| POST | `/api/viral47/candidates/{id}/analyze` | admin |
| POST | `/api/viral47/candidates/{id}/rights` | admin |
| POST | `/api/viral47/candidates/{id}/recommendations` | admin/editor |
| POST | `/api/viral47/recommendations/{id}/approve` | admin |
| POST | `/api/viral47/recommendations/{id}/queue` | admin |
| GET | `/api/viral47/audios` · `/themes` | admin/editor |

## Limitações reais da Meta (documentadas)

- Sem acesso a Explore, Reels globais ou ranking de áudio.
- Métricas de terceiros dependem de permissões e do tipo de conta; insights completos só para contas próprias/autorizadas.
- Hashtag search é limitada e não representa tendência nacional.
- Nenhum scraping, cookie de sessão ou engenharia reversa é usado.
- Integração permanece `mock`; publicação real desabilitada.
