# Fase 4.3 — Comparação de provedores de vídeo

**Consulta em 07/11/2026.** Preços mudam sem aviso; isto é **estimativa para planejamento**, não orçamento aprovado. Nenhuma chamada paga foi feita.

## Fonte de preço

- Runway Dev, tabela oficial: <https://docs.dev.runwayml.com/guides/pricing/> — 1 crédito = **US$ 0,01**.
- Google (Veo direto): a página oficial de preços redirecionou para `aistudio.google.com` e não pôde ser lida pela ferramenta. **Reconfirmar no console oficial antes de qualquer compra.**
- Os modelos `veo3.1` aparecem na tabela da Runway (revenda/roteamento), o que permite estimar sem inventar tarifa do Google.

## Custo por segundo e por vídeo (só geração de vídeo)

| Modelo | Créditos/s | US$/s | 15 s | 30 s | 45 s | 60 s |
|---|---:|---:|---:|---:|---:|---:|
| `seedance2_mini` 480p (mín. 28) | 7 | 0,07 | 1,05 | 2,10 | 3,15 | 4,20 |
| `gen4_turbo` | 5 | 0,05 | 0,75 | 1,50 | 2,25 | 3,00 |
| `kling3.0_standard` sem áudio | 9 | 0,09 | 1,35 | 2,70 | 4,05 | 5,40 |
| `veo3.1_fast` sem áudio | 10 | 0,10 | 1,50 | 3,00 | 4,50 | 6,00 |
| `gen4.5` | 12 | 0,12 | 1,80 | 3,60 | 5,40 | 7,20 |
| `veo3.1_fast` com áudio | 15 | 0,15 | 2,25 | 4,50 | 6,75 | 9,00 |
| `veo3.1` sem áudio | 20 | 0,20 | 3,00 | 6,00 | 9,00 | 12,00 |
| `veo3.1` com áudio | 40 | 0,40 | 6,00 | 12,00 | 18,00 | 24,00 |

Exemplo: um Reel de 30 s no `gen4_turbo` custa **US$ 1,50** em créditos; com 1,3 tentativa média, **≈ US$ 1,95**.

## Comparação qualitativa (o que **não** foi medido)

| Critério | Situação |
|---|---|
| Custo | calculado acima |
| Qualidade percebida | **não avaliada** — exige amostra real paga |
| Duração máxima | conferir por modelo antes do piloto |
| Resolução/vertical 9:16 | conferir suporte por modelo |
| Latência | **não medida** |
| Disponibilidade/rate limit | **não verificada** |
| Direitos de uso comercial | exige leitura dos termos de cada provedor |

## Recomendação

1. **Piloto econômico:** `gen4_turbo` ou `seedance2_mini` para 15 s, com teto de **US$ 5** por experimento.
2. **Qualidade:** se o piloto econômico não atender, testar `gen4.5` ou `veo3.1_fast` com **1 vídeo de 15 s** (~US$ 1,80–2,25).
3. Manter o renderizador local (`news38-v1`) como alternativa gratuita e determinística.
4. Nenhuma compra sem autorização específica, provedor escolhido, chave em cofre e teto diário/mensal.
