# Fase 4.5 — Auditoria de segurança (somente leitura)

Nenhuma regra, IAM, porta ou configuração foi alterada.

## Portas e exposição

| Item | Estado |
|---|---|
| 22 / 80 / 443 | abertas em `0.0.0.0` (SSH e HTTP/HTTPS) |
| 10051 (Zabbix trapper) | escuta **apenas** em `10.203.0.93` (IP privado); SG permite `0.0.0.0/0`, mas não há bind público |
| PostgreSQL 5432 / Redis 6379 | sem portas publicadas (`null`), apenas rede interna |
| APIs internas | `127.0.0.1` (18120 etc.) |

## Security Groups

- `sg-06d2c117f167b5d84` (instância): 80, 443 e **10051** com `0.0.0.0/0`.
- Recomendação: remover `10051` do SG ou restringir aos IPs do Zabbix (`45.71.109.174/32`, `187.111.19.82/32`). **Não aplicado.**

## IAM

| Item | Valor |
|---|---|
| Usuários IAM | 0 |
| Roles | 7 |
| MFA da conta | **habilitado** |
| Chaves de acesso root | **nenhuma** |
| Observação | O perfil local `slaxai` usa sessão de login root; recomenda-se role de operação com menor privilégio |

## Containers Social

Todos com `user` não-root, `privileged=false`, rootfs `read_only`, `cap_drop: ALL` e `no-new-privileges`. PostgreSQL/Redis sem porta publicada.

## Nginx / TLS

- Um `ssl_protocols` legado contém **TLSv1/TLSv1.1**; o bloco efetivo do Social usa **TLSv1.2/1.3**.
- Recomendação: remover TLS 1.0/1.1 de todos os vhosts e revisar ciphers.
- Certificado `social.slax.com.br` válido até 02/02/2027.

## Logs e segredos

- Amostra de 24 h do log da API: **0** ocorrências de `password/token/secret/authorization`.
- Segredos via Docker secrets; nenhum valor exposto nos relatórios.

## Systemd

- `slax-quant-smoke.service` e `systemd-networkd-wait-online.service` em falha (fora do Social).

## Recomendações priorizadas

1. Restringir 10051 no SG (impacto: apenas Zabbix; exige aprovação do responsável).
2. Role IAM dedicada com MFA para operação (impacto: muda o perfil local).
3. Desativar TLS 1.0/1.1 globalmente.
4. Rotina de backup diário + cópia externa.
5. Revisar `systemd` em falha com os donos dos serviços.
