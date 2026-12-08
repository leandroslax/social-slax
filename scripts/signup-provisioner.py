#!/usr/bin/env python3
"""Host-only, bounded provisioning. Never mount Docker's socket into the application."""
import argparse,fcntl,json,os,re,secrets,subprocess,time
from pathlib import Path
from uuid import UUID
ROOT=Path('/opt/slax-social');API='slax-social-ohio-api-1';DB='slax-social-ohio-db-1';PROXY='slax-social-ohio-download-proxy-1'
IMAGE='slax-social-api:0.5.9-signup1'

def run(args,stdin=None):
    result=subprocess.run(args,input=stdin,text=True,capture_output=True,timeout=180)
    if result.returncode:raise RuntimeError('operator_command_failed')
    return result.stdout

def controller(action,*args,data=None):
    return json.loads(run(['docker','exec','-i',API,'python','-m','app.accounts18.provisioning',action,*args],json.dumps(data) if data is not None else None))

def secure_file(path,content,uid=10001):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_symlink():raise RuntimeError('invalid_secret_path')
    if not path.exists():
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,'w') as f:f.write(content)
        os.chown(path,uid,uid)
    return path.read_text().strip()

def network(wid):
    return 'slax-profile-'+str(UUID(wid))

def attached(name,net,alias=None):
    item=json.loads(run(['docker','inspect',name]))[0]
    if net not in item.get('NetworkSettings',{}).get('Networks',{}):
        cmd=['docker','network','connect']
        if alias:cmd+=['--alias',alias]
        run(cmd+[net,name])

def provision(plan):
    wid=str(UUID(plan['workspace_id']));rid=str(UUID(plan['registration_id']));net=network(wid);ident='accounts18_'+wid.replace('-','')
    if not re.fullmatch(r'accounts18_[a-f0-9]{32}',ident):raise RuntimeError('invalid_identity')
    folder=ROOT/'accounts18'/wid;folder.mkdir(parents=True,exist_ok=True);folder.chmod(0o700)
    secret=ROOT/'secrets/accounts18'/wid;secret.mkdir(parents=True,exist_ok=True);os.chown(secret,10001,10001);secret.chmod(0o700)
    dbpass=secure_file(secret/'app_password',secrets.token_hex(32));redispass=secure_file(secret/'redis_password',secrets.token_hex(32))
    for name in ['instagram_keys','youtube_keys','social_keys']:
        import base64
        secure_file(secret/name,base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())
    providers=secret/'providers';providers.mkdir(exist_ok=True);os.chown(providers,10001,10001);providers.chmod(0o700)
    media=ROOT/'workspaces'/wid;media.mkdir(parents=True,exist_ok=True);os.chown(media,10001,10001);media.chmod(0o700)
    data=folder/'redis-data';data.mkdir(exist_ok=True);os.chown(data,10001,10001);data.chmod(0o700)
    try:run(['docker','network','inspect',net])
    except RuntimeError:run(['docker','network','create','--internal','--label','slax.owner=public-signup','--label','slax.workspace='+wid,net])
    attached(DB,net,'accounts18-'+wid+'-db');attached(API,net);attached(PROXY,net,'download-proxy')
    exists=run(['docker','exec',DB,'sh','-c','psql -U "$POSTGRES_USER" -d postgres -Atc "SELECT 1 FROM pg_roles WHERE rolname=\''+ident+'\'"']).strip()
    if not exists:
        sql='CREATE ROLE "'+ident+'" LOGIN PASSWORD \''+dbpass+'\' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;\n'
        run(['docker','exec','-i',DB,'sh','-c','psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres'],sql)
    exists=run(['docker','exec',DB,'sh','-c','psql -U "$POSTGRES_USER" -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname=\''+ident+'\'"']).strip()
    if not exists:run(['docker','exec','-i',DB,'sh','-c','psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres'],'CREATE DATABASE "'+ident+'" OWNER "'+ident+'";\n')
    sql='GRANT CONNECT ON DATABASE slax_social TO slax_social; REVOKE CONNECT ON DATABASE slax_social FROM PUBLIC; REVOKE CONNECT ON DATABASE "'+ident+'" FROM PUBLIC; GRANT CONNECT ON DATABASE "'+ident+'" TO "'+ident+'";\n'
    run(['docker','exec','-i',DB,'sh','-c','psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres'],sql)
    run(['docker','exec','-i',DB,'sh','-c','psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d '+ident],'GRANT ALL ON SCHEMA public TO "'+ident+'"; REVOKE CREATE ON SCHEMA public FROM PUBLIC;\n')
    conf=secret/'redis.conf';secure_file(conf,'bind 0.0.0.0\nport 6379\nprotected-mode yes\nrequirepass '+redispass+'\nappendonly yes\nappendfsync everysec\ndir /data\nmaxmemory 48mb\nmaxmemory-policy noeviction\nsave ""\n')
    sroot='/run/secrets/accounts18/'+wid;mroot='/data/workspaces/'+wid
    runtime={'db_host':'accounts18-'+wid+'-db','redis_host':'accounts18-'+wid+'-redis','db_name':ident,'db_user':ident,'media_root':mroot,'secret_dir':sroot}
    environment={'ENVIRONMENT':'production','ORIGIN':'https://social.slax.com.br','ACCOUNTS_ENABLED':'false','PUBLIC_SIGNUP_ENABLED':'false','DB_HOST':runtime['db_host'],'DB_NAME':ident,'DB_USER':ident,'POSTGRES_PASSWORD_FILE':sroot+'/app_password','REDIS_HOST':runtime['redis_host'],'REDIS_PASSWORD_FILE':sroot+'/redis_password','MEDIA_ROOT':mroot,'RESHARE_ROOT':mroot+'/reshare','PRO_MEDIA_ROOT':mroot+'/professional','AV35_ROOT':mroot+'/production35','AV_GENERATION_ROOT':mroot+'/audiovisual-test','VIDEOAPI_ROOT':mroot+'/videoapi','PRO_SECRET_DIR':sroot+'/providers','YOUTUBE_VAULT_KEY_FILE':sroot+'/youtube_keys','INSTAGRAM_VAULT_KEY_FILE':sroot+'/instagram_keys','SOCIAL_VAULT_KEY_FILE':sroot+'/social_keys','PRO_EVOLUTION_ENABLED':'true','PRO_PRODUCTION_AUTHORIZED':'true','PRO_YOUTUBE_READ_ENABLED':'false','PRO_PAID_ENABLED':'false','EDITOR_ALIBABA_ENABLED':'false','EDITOR_ALIBABA_AUTHORIZED':'false','PUBLISH_CHAT_ENABLED':'true','LINK_DOWNLOAD_ENABLED':'true','YOUTUBE_ENABLED':'false','SOCIAL_ENABLED':'false'}
    def bind(src,dst,ro=True):return {'type':'bind','source':str(src),'target':dst,'read_only':ro,'bind':{'create_host_path':False}}
    common={'user':'10001:10001','read_only':True,'cap_drop':['ALL'],'security_opt':['no-new-privileges:true'],'restart':'unless-stopped','networks':['private'],'pids_limit':100,'init':True,'logging':{'driver':'json-file','options':{'max-size':'5m','max-file':'2'}}}
    compose={'services':{'redis':{**common,'image':'redis:7.4-alpine','container_name':runtime['redis_host'],'command':['redis-server','/run/profile-redis.conf'],'mem_limit':'67108864','cpus':0.2,'volumes':[bind(conf,'/run/profile-redis.conf'),bind(data,'/data',False)]},'worker':{**common,'image':IMAGE,'container_name':'accounts18-'+wid+'-worker','command':['celery','-A','app.worker.celery','worker','--loglevel=warning','--concurrency=1','--queues=slax-social,slax-video','--max-tasks-per-child=20','--without-gossip','--without-mingle'],'mem_limit':'805306368','cpus':0.25,'environment':environment,'tmpfs':['/tmp:rw,size=64m,mode=1777'],'volumes':[bind(secret,sroot),bind(media,mroot,False)]}},'networks':{'private':{'external':True,'name':net}}}
    composefile=folder/'compose.json';composefile.write_text(json.dumps(compose,indent=2));composefile.chmod(0o600)
    run(['docker','compose','-p','accounts18-'+wid,'-f',str(composefile),'up','-d','--pull','never'])
    # Wait for the authenticated private queue before activating its owner.
    ready=False
    for _ in range(20):
        try:
            pong=run(['docker','exec',runtime['redis_host'],'sh','-c','REDISCLI_AUTH="$(grep ^requirepass /run/profile-redis.conf | cut -c13-)" redis-cli ping'])
            if 'PONG' in pong:ready=True;break
        except Exception:pass
        time.sleep(1)
    if not ready:raise RuntimeError('private_queue_not_ready')
    # PostgreSQL and the API network/secret mounts must be ready before activation.
    result=controller('initialize',wid,data=runtime)
    if not result.get('active'):raise RuntimeError('profile_not_activated')
    print(json.dumps({'profile_ready':wid}),flush=True)

def reconcile():
    for row in controller('list'):
        wid=str(UUID(row['workspace_id']));net=network(wid)
        try:attached(DB,net,'accounts18-'+wid+'-db');attached(API,net);attached(PROXY,net,'download-proxy')
        except Exception:continue

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--once',action='store_true');args=parser.parse_args()
    fd=os.open(ROOT/'private/signup-provisioner.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    while True:
        try:
            reconcile();plan=controller('next')
            if plan:
                try:provision(plan)
                except Exception:
                    controller('failed',plan['registration_id']);print(json.dumps({'profile_provisioning_failed':plan['workspace_id']}),flush=True)
        except Exception:print(json.dumps({'provisioner_waiting_for_api':True}),flush=True)
        heartbeat=ROOT/'private/signup-provisioner';heartbeat.mkdir(parents=True,exist_ok=True);os.chown(heartbeat,10001,10001);heartbeat.chmod(0o700)
        temp=heartbeat/'status.tmp';temp.write_text(json.dumps({'heartbeat_at':time.time()}));os.chown(temp,10001,10001);temp.chmod(0o400);os.replace(temp,heartbeat/'status.json')
        if args.once:return
        time.sleep(5)
if __name__=='__main__':main()
