"""EC2-only secret intake for read-only discovery. No network or service changes."""
import argparse
import getpass
import json
import os
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description='Cadastrar credencial de leitura, sem ativar integração.')
    parser.add_argument('provider', choices=['youtube', 'instagram', 'facebook', 'tiktok'])
    provider = parser.parse_args().provider
    root = Path(__file__).resolve().parent.parent
    if root != Path('/opt/slax-social'):
        raise SystemExit('Execute este auxiliar diretamente na EC2 em /opt/slax-social/scripts/.')
    secret_dir = root / 'secrets'
    private_dir = root / 'private' / 'discovery'
    if any(p.is_symlink() for p in [secret_dir, root/'private', private_dir]):
        raise SystemExit('Diretório inválido. Nada salvo.')
    secret_dir.mkdir(mode=0o700,exist_ok=True)
    private_dir.mkdir(mode=0o700,parents=True,exist_ok=True)
    filename = {'youtube':'youtube_data_api_key','instagram':'meta_discovery_user_token','facebook':'facebook_discovery_page_token','tiktok':'tiktok_discovery_access_token'}[provider]
    keyfile = secret_dir / filename
    configfile = private_dir / (provider+'.json')
    if any(p.exists() or p.is_symlink() for p in [keyfile,configfile]):
        raise SystemExit('Já há configuração. Nada sobrescrito; solicitar revisão antes de substituir.')
    print('Cadastro de leitura '+provider+'. Não publica, não baixa vídeos nem ativa cobrança.')
    token = getpass.getpass('Chave/token oficial (entrada oculta): ').strip()
    if not re.fullmatch(r'[A-Za-z0-9._~-]{20,4096}',token):
        raise SystemExit('Formato inválido; nada salvo. Não use cookies ou senhas.')
    config={'provider':provider,'read_only':True,'enabled':False,'daily_call_limit':10,'secret_filename':filename}
    if provider in ('instagram','facebook'):
        account=input('ID numérico da conta Instagram profissional' if provider=='instagram' else 'ID numérico da Página Facebook')
        if not re.fullmatch(r'[0-9]{1,30}',account.strip()):
            raise SystemExit('ID inválido; nada salvo.')
        version=input('Versão Graph API suportada pelo seu app, por exemplo v26.0: ').strip()
        if not re.fullmatch(r'v[0-9]{2}\.0',version):
            raise SystemExit('Versão inválida; confirme na documentação Meta. Nada salvo.')
        config.update(account_id=account.strip(),graph_version=version)
    fd=os.open(keyfile,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o400)
    with os.fdopen(fd,'w') as f:
        f.write(token+'\n')
    os.chown(keyfile,10001,10001)
    with os.fdopen(os.open(configfile,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600),'w') as f:
        json.dump(config,f,indent=2)
    print('Credencial salva de forma protegida na EC2. Integração ainda não ativada.')
    print('Avise apenas: credencial '+provider+' salva. Não envie a chave/token no chat.')


if __name__=='__main__':
    main()
