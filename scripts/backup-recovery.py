#!/usr/bin/env python3
"""Protected point-in-time recovery for this Social SLAX installation only."""
from pathlib import Path
import subprocess,json,hashlib,shutil,os,time
ROOT=Path('/opt/slax-social');DEST=ROOT/'private/backups/recovery-20261208';DEST.mkdir(parents=True,exist_ok=True);DEST.chmod(0o700)
def run(args,**kw):return subprocess.run(args,check=True,**kw)
def capture(args):return subprocess.check_output(args)
compose=['docker','compose','-p','slax-social-ohio','-f',str(ROOT/'compose.ohio.json')]
config=json.loads((ROOT/'compose.ohio.json').read_text())
images=sorted({x['image'] for x in config['services'].values()}|{'slax-social-api:0.5.8-publishchat3','slax-social-web:0.5.8-publishchat2'})
if not (DEST/'images.tar').exists():run(['docker','save','-o',str(DEST/'images.tar'),*images])
print('docker_images_saved',flush=True)
services=['api','video-worker','worker','scheduler','publisher']
private_composes=[['docker','compose','-p','accounts18-'+p.parent.name,'-f',str(p)] for p in (ROOT/'accounts18').glob('*/compose.json')]
run(['systemctl','stop','slax-social-signup.service'])
try:
 run(compose+['stop','-t','15',*services])
 for private in private_composes:run(private+['stop','-t','15','worker'])
 # Each dump is transactional; all application writers are stopped across dumps/media.
 dbdir=DEST/'databases';dbdir.mkdir(exist_ok=True)
 names=capture(['docker','exec','slax-social-ohio-db-1','sh','-c','psql -U "$POSTGRES_USER" -d postgres -Atc "SELECT datname FROM pg_database WHERE datname=\'slax_social\' OR datname LIKE \'accounts18_%\'"']).decode().split()
 for name in names:
  if name!='slax_social' and not __import__('re').fullmatch(r'accounts18_[a-f0-9]{32}',name):raise RuntimeError('unexpected_db')
  with (dbdir/(name+'.dump')).open('wb') as f:run(['docker','exec','slax-social-ohio-db-1','sh','-c','pg_dump -U "$POSTGRES_USER" -Fc --create '+name],stdout=f)
 with (DEST/'postgres-globals.sql').open('wb') as f:run(['docker','exec','slax-social-ohio-db-1','sh','-c','pg_dumpall -U "$POSTGRES_USER" --globals-only'],stdout=f)
 run(['docker','exec','slax-social-ohio-redis-1','redis-cli','SAVE'],stdout=subprocess.DEVNULL)
 run(compose+['stop','-t','10','redis'])
 for private in private_composes:run(private+['stop','-t','10','redis'])
 for vol,filename in [('slax-social-ohio_media_data','media-data.tar.gz'),('slax-social-ohio_redis_data','redis-data.tar.gz')]:
  path=json.loads(capture(['docker','volume','inspect',vol]))[0]['Mountpoint'];run(['tar','czf',str(DEST/filename),'-C',path,'.'])
 # Own service configuration, private media/queues and secrets only; never other projects.
 paths=['secrets','private/youtube-live-state','private/signup-provisioner','accounts18','workspaces','compose.ohio.json']
 run(['tar','czf',str(DEST/'host-data.tar.gz'),'-C',str(ROOT),*paths])
 manifest=json.loads((ROOT/'SOURCE_MANIFEST.json').read_text());files=list(manifest)+['SOURCE_MANIFEST.json']
 run(['tar','czf',str(DEST/'source.tar.gz'),'-C',str(ROOT),'-T','-'],input=('\n'.join(files)+'\n').encode())
finally:
 run(compose+['up','-d','--no-deps','redis',*services])
 for private in private_composes:run(private+['up','-d','--pull','never'])
 run(['systemctl','start','slax-social-signup.service'])
print('snapshot_saved_services_restarted',flush=True)
shutil.copy2(ROOT/'scripts/restore-recovery.py',DEST/'restore-recovery.py')
checks={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in DEST.iterdir() if p.is_file() and p.name!='images.tar'}
# Hash large Docker archive without reading it all into RAM.
h=hashlib.sha256()
with (DEST/'images.tar').open('rb') as f:
 for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
checks['images.tar']=h.hexdigest()
(DEST/'CHECKSUMS.json').write_text(json.dumps(checks,indent=2)+'\n')
# Small PostgreSQL restore rehearsal on a private temporary database server.
name='slax-recovery-rehearsal-20261208'
try:
 run(['docker','run','-d','--name',name,'--network','none','--memory','384m','--cpus','0.5','-e','POSTGRES_HOST_AUTH_METHOD=trust','-e','POSTGRES_USER=slax_owner','postgres:17-alpine'],stdout=subprocess.DEVNULL)
 for _ in range(30):
  if subprocess.run(['docker','exec',name,'pg_isready','-U','slax_owner'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:break
  time.sleep(1)
 globals=(DEST/'postgres-globals.sql').read_text();globals=__import__('re').sub(r'^CREATE ROLE slax_owner;\n','',globals,flags=__import__('re').M)
 run(['docker','exec','-i',name,'psql','-v','ON_ERROR_STOP=1','-U','slax_owner','-d','postgres'],input=globals.encode(),stdout=subprocess.DEVNULL)
 for dump in dbdir.glob('*.dump'):
  with dump.open('rb') as f:run(['docker','exec','-i',name,'pg_restore','--exit-on-error','--create','-U','slax_owner','-d','postgres'],stdin=f)
 result=capture(['docker','exec',name,'psql','-U','slax_owner','-d','slax_social','-Atc','select version_num from alembic_version; select count(*) from users; select count(*) from account18_identities;']).decode().split()
 assert result[:3]==['021_public_registration','1','1'],result
 print('database_restore_rehearsal_passed',flush=True)
finally:subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
# Authenticated encryption using the Mac's PUBLIC certificate only. Private key stays on Mac.
archive=DEST.parent/'social-slax-complete-20261208.cms'
tar=subprocess.Popen(['tar','czf','-','-C',str(DEST),'.'],stdout=subprocess.PIPE)
try:run(['openssl','cms','-encrypt','-aes-256-gcm','-binary','-stream','-outform','DER','-out',str(archive),'/home/ubuntu/signup-recovery-public.pem'],stdin=tar.stdout)
finally:tar.stdout.close()
if tar.wait():raise RuntimeError('tar_failed')
archive.chmod(0o600)
h=hashlib.sha256()
with archive.open('rb') as f:
 for block in iter(lambda:f.read(1048576),b''):h.update(block)
info={'file':archive.name,'bytes':archive.stat().st_size,'sha256':h.hexdigest(),'database_restore_rehearsal':True,'schema':'021_public_registration','cipher':'CMS AES-256-GCM/RSA-4096','snapshot_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
(DEST.parent/'recovery-20261208-receipt.json').write_text(json.dumps(info,indent=2)+'\n')
print(json.dumps(info),flush=True)
