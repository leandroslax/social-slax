"""Transactional registration mail only; no tokens in logs or API responses."""
import json,os,ssl,smtplib,html
from pathlib import Path
from email.message import EmailMessage
from ..config import base_settings

class MailUnavailable(Exception):pass

def configuration():
    p=Path(base_settings().registration_smtp_file)
    if not p.is_file() or p.is_symlink() or p.stat().st_mode&0o077:raise MailUnavailable()
    config=json.loads(p.read_text())
    if config.get('host')!='smtp.hostinger.com' or config.get('port')!=465 or config.get('username')!='social@slax.com.br' or not config.get('password'):raise MailUnavailable()
    return config

def configured():
    try:configuration();return True
    except Exception:return False

def send_confirmation(email,name,token):
    config=configuration();url=base_settings().origin+'/#confirmar-cadastro='+token
    message=EmailMessage();message['From']='Social SLAX <social@slax.com.br>';message['To']=email;message['Subject']='Confirme seu cadastro no Social SLAX'
    message.set_content('Olá, '+name+'!\n\nConfirme seu cadastro no Social SLAX abrindo o link abaixo e selecionando Confirmar cadastro:\n\n'+url+'\n\nO link vale por 24 horas. Seu perfil será individual; compartilhar com outras pessoas será uma escolha sua.\n\nSe você não solicitou este cadastro, ignore esta mensagem. Nenhuma conta será ativada sem confirmação.\n\nSocial SLAX\n'+base_settings().origin)
    message.add_alternative('<html><body style="font-family:Arial,sans-serif;background:#f4f6f2;color:#183025;padding:32px"><div style="max-width:560px;margin:auto;background:white;padding:32px;border-radius:16px"><h1>SLAX Social</h1><h2>Confirme seu cadastro</h2><p>Olá, '+html.escape(name)+'!</p><p>Seu perfil começa individual. Compartilhar com outras pessoas será uma escolha sua.</p><p><a style="display:inline-block;padding:14px 22px;background:#c7ed7c;color:#183025;border-radius:8px;text-decoration:none" href="'+html.escape(url,quote=True)+'">Confirmar cadastro</a></p><p>Este link vale por 24 horas. Se você não solicitou o cadastro, ignore esta mensagem.</p></div></body></html>',subtype='html')
    try:
        with smtplib.SMTP_SSL(config['host'],config['port'],timeout=20,context=ssl.create_default_context()) as smtp:
            smtp.login(config['username'],config['password']);smtp.send_message(message)
    except Exception:raise MailUnavailable() from None
