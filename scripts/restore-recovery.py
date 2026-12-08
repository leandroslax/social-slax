#!/usr/bin/env python3
"""Restore the decrypted recovery bundle on a NEW Ubuntu host only."""
import argparse,json,os,re,shutil,subprocess,time,tarfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('bundle',type=Path);p.add_argument('--fresh-host',action='store_true');a=p.parse_args()
if not a.fresh_host:raise SystemExit('Use --fresh-host somente numa EC2 nova, sem Social SLAX existente.')
def run(cmd,**kw):return subprocess.run(cmd,check=True,**kw)
if subprocess.run(['docker','inspect','slax-social-ohio-api-1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:raise SystemExit('Recusado: já existe Social SLAX neste servidor.')
r=Path('/opt/slax-social');b=a.bundle.resolve()
if (r/'compose.ohio.json').exists():raise SystemExit('Recusado: destino já configurado.')
r.mkdir(parents=True,exist_ok=True);r.chmod(0o750)
def extract(path,destination):
 with tarfile.open(path,'r:*') as t:
  for m in t:
   pp=Path(m.name)
   if pp.is_absolute() or '..' in pp.parts or m.issym() or m.islnk() or m.isdev():raise RuntimeError('unsafe_archive_member')
   t.extract(m,destination,filter='fully_trusted')
extract(b/'source.tar.gz',r)
extract(b/'host-data.tar.gz',r)
run(['docker','load','-i',str(b/'images.tar')])
c=json.loads((r/'compose.ohio.json').read_text())
for key,filename in [('media_data','media-data.tar.gz'),('redis_data','redis-data.tar.gz')]:
 name=c['volumes'][key]['name'];run(['docker','volume','create',name],stdout=subprocess.DEVNULL)
 mount=json.loads(subprocess.check_output(['docker','volume','inspect',name]))[0]['Mountpoint'];extract(b/filename,Path(mount))
compose=['docker','compose','-p','slax-social-ohio','-f',str(r/'compose.ohio.json')]
run(compose+['up','-d','db'])
for _ in range(60):
 if subprocess.run(['docker','exec','slax-social-ohio-db-1','pg_isready','-U','slax_owner'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:break
 time.sleep(1)
else:raise RuntimeError('database_not_ready')
globals=(b/'postgres-globals.sql').read_text()
# init-db.sh has already created these two root roles. Preserve ALTER ROLE/passwords/grants.
globals=re.sub(r'^CREATE ROLE (?:slax_owner|slax_social);\n','',globals,flags=re.M)
run(['docker','exec','-i','slax-social-ohio-db-1','psql','-v','ON_ERROR_STOP=1','-U','slax_owner','-d','postgres'],input=globals.encode(),stdout=subprocess.DEVNULL)
for dump in sorted((b/'databases').glob('*.dump')):
 with dump.open('rb') as f:run(['docker','exec','-i','slax-social-ohio-db-1','pg_restore','--exit-on-error','--clean','--if-exists','--create','-U','slax_owner','-d','postgres'],stdin=f)
# Recreate only this application's internal per-profile networks before starting its operator.
for item in (r/'accounts18').glob('*/compose.json'):
 pc=json.loads(item.read_text());net=pc['networks']['private']['name']
 run(['docker','network','create','--internal','--label','slax.owner=public-signup',net],stdout=subprocess.DEVNULL)
run(compose+['up','-d','--pull','never'])
for item in (r/'accounts18').glob('*/compose.json'):
 run(['docker','compose','-p','accounts18-'+item.parent.name,'-f',str(item),'up','-d','--pull','never'])
shutil.copy2(r/'deploy/slax-social-signup.service','/etc/systemd/system/slax-social-signup.service')
run(['systemctl','daemon-reload']);run(['systemctl','enable','--now','slax-social-signup.service'])
print('Restauração concluída. Configure HTTPS/Nginx/DNS somente do domínio Social SLAX; valide login, confirmação e canais antes de publicar.')
