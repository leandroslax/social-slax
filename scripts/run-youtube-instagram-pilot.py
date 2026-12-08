from pathlib import Path
import subprocess,sys,json
root=Path('/opt/slax-social');volume=json.loads(subprocess.check_output(['docker','volume','inspect','slax-social-ohio_media_data']))[0]['Mountpoint']
folder=Path(volume)/'reshare/98304f65-732d-4a43-a143-a6afe0ec7bb8'
args=['docker','run','--rm','--name','slax-youtube-instagram-pilot-publish','--user','10001:10001','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','256m','--cpus','0.5','--pids-limit','64','--tmpfs','/tmp:rw,size=8m']
mounts=[(root/'scripts/youtube-publish-pilot.py','/code/youtube-publish-pilot.py',True),(root/'secrets/youtube_oauth_client.json','/run/secrets/youtube_oauth_client.json',True),(root/'secrets/youtube_vault_keys','/run/secrets/youtube_vault_keys',True),(root/'private/youtube-live-state','/state',False),(folder/'youtube-publish-manifest.json','/input/manifest.json',True),(folder/'a94fa52b-89c4-4fcf-b712-4633a84ad8e7.mp4','/media/pilot.mp4',True)]
for source,target,ro in mounts:
 args+=['--mount',f'type=bind,src={source},dst={target}'+(',readonly' if ro else '')]
args+=['--entrypoint','python','slax-social-api:0.5.7-download4','/code/youtube-publish-pilot.py']
if '--check' in sys.argv:args+=['--check']
raise SystemExit(subprocess.run(args).returncode)
