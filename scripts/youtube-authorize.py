"""One-time loopback OAuth authorization on EC2. Never uploads or publishes."""
import base64,hashlib,hmac,json,os,secrets,stat,threading,time
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlencode,urlsplit,parse_qs
from urllib.request import Request,build_opener,HTTPRedirectHandler,ProxyHandler
from cryptography.fernet import Fernet

REDIRECT='http://127.0.0.1:18765/oauth2callback'
EXPECTED='UCimnPyxiCCxl3i0HTYRtVWw'
SCOPES=('https://www.googleapis.com/auth/youtube.upload','https://www.googleapis.com/auth/youtube.readonly')
STATE_DIR=Path('/state')


def read_secret(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077 or not 1<=s.st_size<=8192:
            raise ValueError('credential_permissions')
        return f.read()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def google_json(url,headers=None,data=None):
    allowed={'https://oauth2.googleapis.com/token','https://www.googleapis.com/youtube/v3/channels?'+urlencode({'part':'id,snippet','mine':'true'})}
    if url not in allowed:raise ValueError('endpoint_not_allowed')
    opener=build_opener(ProxyHandler({}),NoRedirect())
    with opener.open(Request(url,headers=headers or {},data=data),timeout=15) as response:
        raw=response.read(1048577)
        if len(raw)>1048576:raise ValueError('response_too_large')
        return json.loads(raw)


def save_token(tokens,channel,cipher):
    if channel.get('id')!=EXPECTED:raise ValueError('wrong_channel')
    if not tokens.get('refresh_token') or not tokens.get('access_token'):raise ValueError('offline_access_missing')
    if not set(SCOPES).issubset(set(tokens.get('scope','').split())):raise ValueError('scope_missing')
    payload={'expected_channel':EXPECTED,'channel_name':channel.get('snippet',{}).get('title',''),
             'client_id':CLIENT['client_id'],'tokens':tokens,'saved_at':int(time.time()),'expires_at':int(time.time())+int(tokens.get('expires_in',3600))}
    encrypted=cipher.encrypt(json.dumps(payload).encode())
    path=STATE_DIR/'youtube-token.fernet'
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(encrypted);f.flush();os.fsync(f.fileno())
    (STATE_DIR/'authorization-status.json').write_text(json.dumps({'authorized':True,'channel_id':EXPECTED,'channel_name':payload['channel_name'],'authorized_at':payload['saved_at'],'published':False},indent=2))
    (STATE_DIR/'authorization-status.json').chmod(0o600)


class OAuthHTTPServer(HTTPServer):
    def get_request(self):
        sock, address = super().get_request()
        sock.settimeout(5)
        return sock, address


class Handler(BaseHTTPRequestHandler):
    state=None;verifier=None;issued=0;consumed=False
    def log_message(self,*args):pass
    def send_page(self,status,message):
        raw=('<!doctype html><meta charset="utf-8"><title>Social SLAX — YouTube</title><h1>Social SLAX — YouTube</h1>'+message).encode()
        self.send_response(status);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:18765','localhost:18765'):
            return self.send_page(400,'Endereço inválido.')
        parsed=urlsplit(self.path)
        if parsed.path=='/':
            return self.send_page(200,'<p>Conecte o canal Amigo dos amigos. Este processo não envia nem publica vídeos.</p><p><a href="/authorize">Autorizar canal no Google</a></p>')
        if parsed.path=='/authorize':
            if (STATE_DIR/'youtube-token.fernet').exists():return self.send_page(409,'Já existe autorização salva. Não foi substituída.')
            Handler.state=secrets.token_urlsafe(32);Handler.verifier=secrets.token_urlsafe(64);Handler.issued=time.monotonic();Handler.consumed=False
            challenge=base64.urlsafe_b64encode(hashlib.sha256(Handler.verifier.encode()).digest()).rstrip(b'=').decode()
            params={'client_id':CLIENT['client_id'],'redirect_uri':REDIRECT,'response_type':'code','scope':' '.join(SCOPES),'state':Handler.state,'access_type':'offline','prompt':'consent','code_challenge':challenge,'code_challenge_method':'S256'}
            self.send_response(302);self.send_header('Location','https://accounts.google.com/o/oauth2/v2/auth?'+urlencode(params));self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.end_headers();return
        if parsed.path!='/oauth2callback':return self.send_page(404,'Página não encontrada.')
        q=parse_qs(parsed.query)
        supplied=q.get('state',[])
        if len(supplied)!=1 or not Handler.state or not hmac.compare_digest(supplied[0],Handler.state) or Handler.consumed or time.monotonic()-Handler.issued>600:
            return self.send_page(400,'Autorização ausente, inválida ou expirada. Volte ao início para tentar novamente.')
        Handler.consumed=True
        if q.get('error'):return self.send_page(400,'A autorização não foi concedida. Nenhum token foi salvo.')
        code=q.get('code',[])
        if len(code)!=1 or not 1<=len(code[0])<=4096:return self.send_page(400,'Código inválido.')
        try:
            tokens=google_json('https://oauth2.googleapis.com/token',{'Content-Type':'application/x-www-form-urlencoded'},urlencode({'client_id':CLIENT['client_id'],'client_secret':CLIENT['client_secret'],'code':code[0],'redirect_uri':REDIRECT,'grant_type':'authorization_code','code_verifier':Handler.verifier}).encode())
            channel_data=google_json('https://www.googleapis.com/youtube/v3/channels?'+urlencode({'part':'id,snippet','mine':'true'}),{'Authorization':'Bearer '+tokens['access_token']})
            channels=channel_data.get('items',[])
            target=next((item for item in channels if item.get('id')==EXPECTED),None)
            if target is None:return self.send_page(400,'Foi selecionado outro canal. Nenhum token foi salvo. Volte ao início e selecione Amigo dos amigos.')
            save_token(tokens,target,CIPHER)
        except Exception:
            return self.send_page(502,'Não foi possível concluir a autorização. Nenhum segredo foi exibido. Confira as permissões e tente novamente pelo início.')
        self.send_page(200,'<p>Canal Amigo dos amigos conectado. Credencial protegida salva na EC2.</p><p>Nenhum vídeo foi publicado. Você já pode voltar ao chat e informar: canal conectado.</p>')
        threading.Thread(target=self.server.shutdown,daemon=True).start()


def main():
    global CLIENT,CIPHER
    CLIENT=json.loads(read_secret('/run/secrets/youtube_oauth_client.json'))
    CIPHER=Fernet(read_secret('/run/secrets/youtube_vault_keys').strip())
    if (STATE_DIR/'youtube-token.fernet').exists():raise SystemExit('Já existe autorização; nada substituído.')
    server=OAuthHTTPServer(('0.0.0.0',18765),Handler)
    timer=threading.Timer(1800,server.shutdown);timer.daemon=True;timer.start()
    print('Autorizador temporário pronto. Sem upload ou publicação.',flush=True)
    try:server.serve_forever()
    finally:server.server_close();timer.cancel()

if __name__=='__main__':main()
