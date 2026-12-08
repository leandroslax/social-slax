import os
from pathlib import Path
import httpx
from fastapi import HTTPException
from ..config import settings,base_settings
from ..accounts18.context import current_workspace
CHANNEL = 'UCimnPyxiCCxl3i0HTYRtVWw'
CHANNEL_NAME = 'Amigo dos amigos'
MARKER = 'publishing-chat-v1'
KIND = 'publish_chat'
TOKEN = '/run/secrets/publishing_gateway_token'
GATEWAY = 'http://publisher:8090'

def root_scope():
    context=current_workspace.get()
    return not base_settings().db_name.startswith('accounts18_') and (context is None or context.config is base_settings())

def require():
    if os.environ.get('PUBLISH_CHAT_ENABLED') != 'true':
        raise HTTPException(409,'Chat de publicação indisponível neste ambiente.')

def gateway(method,path,payload=None,timeout=10):
    if not root_scope():raise ValueError('workspace_publisher_not_configured')
    token=Path(TOKEN).read_text().strip()
    if len(token)<40: raise ValueError('publishing_gateway_unavailable')
    with httpx.Client(timeout=httpx.Timeout(timeout,connect=3),trust_env=False,follow_redirects=False) as client:
        response=client.request(method,GATEWAY+path,json=payload,headers={'Authorization':'Bearer '+token})
    if response.status_code!=200:
        try: message=response.json().get('error','publishing_gateway_unavailable')
        except Exception: message='publishing_gateway_unavailable'
        raise ValueError(message)
    return response.json()
