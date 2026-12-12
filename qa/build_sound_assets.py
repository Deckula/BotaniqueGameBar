"""Prepare supplied audio for game loops and embed it for offline file:// playback."""
from pathlib import Path
import base64
import hashlib
import json
import subprocess
import numpy as np
import soundfile as sf
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'assets/sounds'
PREPARED=TARGET/'prepared'
PREPARED.mkdir(exist_ok=True)
SPECS={
    'music-a':('bar.mp3','music',0,None),
    'music-b':('bar2.mp3','music',0,None),
    'crowd':('people taliking.mp3','ambience',2,20),
    'pour':('enchendo.mp3','effects',1.4,3.6),
    'pour-glass':('enchendo copo.mp3','effects',1,4.6),
    'dash':('bitter.mp3','effects',2.98,.45),
    'shake':('shaking.mp3','effects',.65,6.3),
    'stir':('mixing glass.mp3','effects',2,6.5),
}
manifest={'source':'User-supplied recordings in assets/sounds','originals_preserved':True,
    'offline':'recordings.js embeds only the prepared MP3s so file:// needs no fetch or server.',
    'music':'bar.mp3 and bar2.mp3 alternate as quiet background music, as requested.', 'assets':[]}
bundle={}
for key,(filename,channel,start,length) in SPECS.items():
    path=TARGET/filename
    source,rate=sf.read(str(path),always_2d=True)
    segment=source[int(start*rate):int((start+length)*rate) if length else None]
    rms=float(np.sqrt(np.mean(segment**2)))
    peak=float(np.max(np.abs(segment)))
    gain=min(12,.11/max(rms,.00001),.88/max(peak,.00001))
    duration=len(segment)/rate
    fade=min(.035,duration/10) if channel!='music' else .8
    filters=f'volume={gain:.6f},afade=t=in:d={fade},afade=t=out:st={max(0,duration-fade):.4f}:d={fade}'
    args=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-ss',str(start),'-i',str(path)]
    if length:args+=['-t',str(length)]
    output=PREPARED/(key+'.mp3')
    args+=['-vn','-af',filters,'-ar','32000' if channel=='music' else '24000',
        '-ac','2' if channel=='music' else '1','-b:a','96k' if channel=='music' else '64k',str(output)]
    subprocess.run(args,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    binary=output.read_bytes()
    info=sf.info(str(output))
    bundle[key]={'file':'assets/sounds/prepared/'+output.name,'source':filename,'channel':channel,
        'duration':info.duration,'data':base64.b64encode(binary).decode('ascii')}
    manifest['assets'].append({'key':key,'source':filename,'file':'prepared/'+output.name,'channel':channel,
        'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'prepared_sha256':hashlib.sha256(binary).hexdigest(),
        'source_duration':len(source)/rate,'start':start,'duration':info.duration,'gain':round(gain,5),
        'sample_rate':info.samplerate,'channels':info.channels,'bytes':len(binary)})
    print(key,filename,'seconds',round(info.duration,2),'bytes',len(binary))
(TARGET/'recordings.js').write_text('/* Supplied recordings, prepared and embedded for offline playback. */\nwindow.BAR_RECORDINGS = '+json.dumps(bundle,separators=(',',':'))+';\n',encoding='utf-8')
(TARGET/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('bundle bytes',(TARGET/'recordings.js').stat().st_size)
