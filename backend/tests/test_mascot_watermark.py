import shutil
import pytest
import json,subprocess
from pathlib import Path
from types import SimpleNamespace
from app.reshare48.service import build_command,DEFAULT_CONFIG


@pytest.mark.skipif(shutil.which('ffmpeg') is None, reason='ffmpeg ausente')
def test_mascot_real_render_keeps_duration_audio_and_layout(tmp_path):
    path=tmp_path/'input.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=navy:s=320x180:r=10:d=1','-f','lavfi','-i','sine=frequency=440:duration=1','-c:v','libx264','-threads','1','-c:a','aac','-shortest',str(path)],check=True,capture_output=True,timeout=30)
    source=SimpleNamespace(path=str(path),width=320)
    config={'mode':'watermark_only','watermark':{**DEFAULT_CONFIG['watermark'],'position':'tr'}}
    job=SimpleNamespace(id='mascot-test',config=config)
    cmd,target=build_command(job,source)
    graph=cmd[cmd.index('-filter_complex')+1]
    assert 'colorkey=' in graph and 'aa=0.18' in graph
    assert 'drawtext' not in graph and 'crop=' not in graph and '-t' not in cmd
    subprocess.run(cmd,check=True,capture_output=True,timeout=30)
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(target)]))
    video=next(x for x in data['streams'] if x['codec_type']=='video')
    assert (video['width'],video['height'])==(320,180)
    assert any(x['codec_type']=='audio' for x in data['streams'])
    assert abs(float(data['format']['duration'])-1)<0.2
