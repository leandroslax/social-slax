# Implantação — Social SLAX 0.5.5, EC2 Ohio

Domínio https://social.slax.com.br; `/opt/slax-social`; Compose `/opt/slax-social/compose.ohio.json`; projeto `slax-social-ohio`. EC2 é principal, Mac é recuperação.

Somente API/web atualizados de 0.5.4 a 0.5.5. Não há migration, nova porta ou alteração de serviços compartilhados. Banco, Redis e workers preservados. Código completo de rebuild frontend foi restaurado dos arquivos ausentes da cópia Mac e validado na EC2.

Backup privado `/opt/slax-social/private/curation-20261207/backup`; restore isolado aprovado. Para rollback, restaurar o Compose anterior e executar `docker compose -p slax-social-ohio -f /opt/slax-social/compose.ohio.json up -d --no-deps --pull never --timeout 90 api web`. Restaurar também a fonte anterior se mantiver rollback. Não fazer downgrade, restore produtivo do banco, `down -v` ou limpeza de imagens/volumes.

Testes/backend/build/browser e postcheck em `docs/curation-20261207`. Publicação social e descoberta automática não ativadas. [Relatório completo](RELATORIO_CURADORIA_REPUBLICACAO_0_5_5.md).

Correção visual: web `slax-social-web:0.5.5-ui1`, sem nova alteração de API ou banco. Para desfazer apenas a correção visual, usar o Compose preservado em `private/curation-20261207/compose.before-ui1.json` e recriar somente web; nenhum rollback foi executado em produção.
