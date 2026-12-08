# music.slax.com.br — correção de memória (10/11/2026)

## Sintoma

A UI abria (HTTP 200), mas novos pedidos ficavam em **QUEUED** com a mensagem
“Espera prolongada por memória (15 h)… a fila retomará quando houver capacidade segura”.

## Diagnóstico

| Métrica | Antes |
|---|---|
| RAM total | 30 GiB |
| RAM usada | 19 GiB |
| Disponível | 11 GiB |
| Swap usado | 9,8 GiB |
| `qwen-server` (Qwen3-Coder-30B Q4) | **~19 GB RSS** |
| `slax-music` MemoryMax | **8 GiB** (drop-in `queue.conf`) |
| Pico do serviço de música | 8,0 GiB + 5,3 GiB de swap |

O porteiro de admissão (`web/resources.py`) exige **14 GiB disponíveis** para gerar.
Com o `qwen-server` ocupando 19 GB, sobravam 11 GiB → **nenhum job passava**.
Quando passava, o teto de 8 GiB do cgroup estrangulava o modelo (int8/CPU).

## Causa raiz

1. `qwen-server.service` (ferramenta de desenvolvimento, não usada pelo R4DAR — `AV_QWEN_ENABLED=false`)
   consome quase toda a RAM e volta sozinho no boot.
2. Cota de 8 GiB no `slax-music` menor que a necessidade real do ACE-Step em CPU.

## Mudanças aplicadas

- `systemctl stop qwen-server` + `systemctl disable qwen-server` (não volta no reboot).
- Drop-in `/etc/systemd/system/slax-music.service.d/zz-capacity.conf`:
  ```ini
  [Service]
  MemoryHigh=12G
  MemoryMax=14G
  MemorySwapMax=4G
  ```
  Nome `zz-` para aplicar **depois** de `queue.conf` (drop-ins são lidos em ordem alfabética).
- `daemon-reload` + restart do `slax-music`.

## Estado final

| Métrica | Depois |
|---|---|
| RAM usada | 13 GiB |
| Disponível | **16,9 GiB** |
| Swap usado | 3,3 GiB |
| `can_start(default)` | **True** |
| `slax-music` MemoryMax | **14 GiB** |
| music.slax.com.br | 200 |
| social.slax.com.br | 200 (intacto) |

## Como testar

1. Abra `https://music.slax.com.br` e envie uma música.
2. O job deve sair de `QUEUED` para `RUNNING` em segundos.
3. Acompanhe em `GET /api/jobs` ou no painel.

O job que falhou durante o restart precisa ser **reenviado** (“O serviço reiniciou durante esta geração”).

## Reativar o Qwen (quando precisar)

```bash
sudo systemctl start qwen-server     # volta a consumir ~19 GB
sudo systemctl stop  qwen-server     # liberar para a música
```

**Não** rode geração de música com o Qwen ativo: a RAM disponível cai abaixo dos 14 GiB e a fila volta a esperar.

## Rollback

```bash
sudo rm /etc/systemd/system/slax-music.service.d/zz-capacity.conf
sudo systemctl daemon-reload && sudo systemctl restart slax-music
sudo systemctl enable --now qwen-server
```

## Observações

- O `qwen-server` foi **desabilitado no boot**; se for usado no dia a dia, reative com `enable`.
- O limite de 14 GiB protege os demais serviços (R4DAR, analytics, Zabbix, Gitea).
- Swap segue em 3,3 GiB — aceitável; não foi necessário aumentar.
