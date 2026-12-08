# Implantação atual — Ohio, Social SLAX 0.5.4

Produção https://social.slax.com.br. EC2 `i-0da0c10d608a75241`, `us-east-2`, perfil `kali-ohio`. O acesso desta entrega usou SSH existente; AWS CLI não foi declarado renovado. Diretório `/opt/slax-social`, Compose `/opt/slax-social/compose.ohio.json`, projeto `slax-social-ohio`.

Em 07/12/2026 foram atualizados somente api/web/video-worker para 0.5.4. Banco, Redis, coleta e scheduler preservados. Schema 020/80 tabelas. Sem migrations, novos listeners públicos, alteração de Nginx/DNS/certificados ou serviços de outros projetos.

Backup privado: `/opt/slax-social/private/completion-20261207/backup`. Banco restaurado e mídia extraída em ambiente isolado; imagens anteriores preservadas. Nunca expor arquivos de segredos desse diretório.

## Rollback

Restaurar o Compose anterior do backup e executar na EC2:

```sh
docker compose -p slax-social-ohio -f /opt/slax-social/compose.ohio.json up -d --no-deps --pull never --timeout 90 api web video-worker
```

Verificar live/ready, versão 0.5.3 e saúde. Restaurar a fonte anterior para coerência com as imagens se o rollback for mantido. Não apagar volumes/contadores Redis, não fazer downgrade ou restaurar banco produtivo: o schema não mudou. Rollback de containers foi preparado, não ensaiado em produção.

## Verificações

Domínio/live/ready HTTP 200; live 0.5.4. Endpoints privados sem sessão HTTP 401. Sete serviços healthy; 256 hashes locais/EC2 conferidos. Aplicação Alibaba autorizada com teto estimado total US$ 0,50 não renovável; publicação e APIs pagas de mídia desligadas. Validar login do usuário e seguir o guia antes de uso editorial real.

[Relatório completo](RELATORIO_CONCLUSAO_OPERACIONAL_SOCIAL_SLAX_0_5_4.md) · [Histórico](docs/completion-20261207/history/DEPLOYMENT-before-054.md).
