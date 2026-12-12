"""Real browser audio output, autoplay, volume controls and gameplay synchronization."""
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag


def main():
    profile=(OUT/('audio-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9261','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={}
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name);print(name,flush=True)
    def state():return c.evaluate('BarAudio.getState()')
    def click(selector):
        p=c.point(selector);c.mouse('mousePressed',p,button='left',clickCount=1)
        c.mouse('mouseReleased',p,button='left',clickCount=1);time.sleep(.08)
    def volume(name,value):
        c.evaluate(f'''(()=>{{const s=document.getElementById('volume-{name}');s.value={value};s.dispatchEvent(new Event('input'));}})()''')
    def peak(duration=.2):
        values=[];end=time.monotonic()+duration
        while time.monotonic()<end:
            values.append(c.evaluate('BarAudio.measure()'));time.sleep(.015)
        return max(values,default=0)
    def ready():
        for _ in range(120):
            if c.evaluate('document.readyState==="complete"&&!!window.BarAudio&&document.body.classList.contains("natural-controls")'):return
            time.sleep(.05)
        raise AssertionError('Game did not load')
    def rest():time.sleep(.95)
    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9261/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;localStorage.setItem("botanique-tutorial-v1","false");')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri());ready()
        check('Audio stays locked and silent before a real user gesture',not state()['unlocked'] and state()['context']=='locked' and state()['voices']==0)
        click('#sound')
        check('A trusted click unlocks real Web Audio output',state()['unlocked'] and state()['context']=='running')
        for _ in range(100):
            if state()['recordings']['status'] in ['ready','partial']:break
            time.sleep(.05)
        check('All eight supplied recordings decode offline without failures',state()['recordings']['status']=='ready' and len(state()['recordings']['loaded'])==8 and not state()['recordings']['failed'])
        check('Background music starts at a quiet default volume',state()['settings']['music']<=.2)
        check('Speaker retains its icon after enabling sound',c.evaluate('document.querySelector("#sound svg")!==null&&document.getElementById("sound").getAttribute("aria-pressed")==="true"'))
        click('#sound-settings')
        for width,height in [(1280,720),(390,844),(320,640),(768,844)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.08)
            check(f'{width}px / audio panel fits and all sliders are reachable',c.evaluate('(()=>{const r=document.getElementById("audio-dialog").getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight&&document.documentElement.scrollWidth<=innerWidth&&document.querySelectorAll(".audio-sliders input").length===5;})()'))
            c.screenshot(f'audio-settings-{width}.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        volume('music',0);volume('ambience',0);volume('dialogue',0)
        click('#audio-close');rest()
        c.evaluate('BarAudio.play("glass")')
        check('Glass foley produces an audible waveform at the output',peak()>.0001)
        c.evaluate('BarAudio.play("dash")')
        check('Bitter uses the supplied dash recording',any(v['key']=='dash' for v in state()['referenceVoices']))
        volume('effects',0);rest();c.evaluate('BarAudio.play("glass")')
        check('The effects slider silences the actual output',peak()<.000001)
        volume('ambience',42);rest()
        check('The ambience channel produces sound independently',peak(.35)>.00005)
        volume('ambience',0);volume('music',32);rest()
        check('The supplied background music produces sound independently',peak(1)>.00001 and state()['musicTrack']=='music-a')
        volume('music',0);volume('dialogue',50);rest()
        c.click('[data-dialogue-choice="story"]')
        check('RPG typing produces character sounds on its own channel',peak(.3)>.00001)
        volume('dialogue',0);rest()
        check('The dialogue slider silences typing without muting other settings',peak()<.000001 and state()['settings']['enabled'])
        volume('effects',80)
        c.evaluate('window.audioCues=[];const original=BarAudio.play;BarAudio.play=(kind,options)=>{audioCues.push(kind);return original(kind,options);};')
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        drag(c,'[data-glass="coupe"]','#glass-object')
        check('Placing a real glass triggers glass foley',c.evaluate('audioCues.includes("glass")'))
        c.click('[data-bottle="Vodka Verve"]')
        check('Selecting a bottle triggers bottle foley',c.evaluate('audioCues.includes("bottle")'))
        a=c.point('#bottle-rest');b=c.point('#jigger-touch')
        c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(1,17):
            p={k:a[k]+(b[k]-a[k])*i/16 for k in ['x','y']}
            c.mouse('mouseMoved',p,button='left',buttons=1);time.sleep(.015)
        time.sleep(.25)
        check('Holding a bottle over the jigger starts continuous pouring audio',state()['pouring'] and peak(.12)>.0001)
        check('Jigger pouring uses enchendo.mp3 as a loop',any(v['key']=='pour' and v['loop'] for v in state()['referenceVoices']))
        c.mouse('mouseReleased',b,button='left',clickCount=1);time.sleep(.15)
        check('Releasing the bottle immediately stops the pouring loop',not state()['pouring'])
        drag(c,'#jigger-touch','#tool-object')
        check('Transferring the actual dose triggers liquid foley',c.evaluate('audioCues.includes("pour-dose")'))
        c.click('#stage-next');c.click('#prep-ice');c.click('#toggle-lid')
        check('Ice and closing the lid use distinct cues',c.evaluate('audioCues.includes("ice")&&audioCues.includes("lid-close")'))
        p=c.point('#hold-mix');c.mouse('mousePressed',p,button='left',clickCount=1);time.sleep(.2)
        check('Holding the mix control produces rhythmic shaker audio',state()['mixing']=='shake' and peak(.15)>.0001)
        check('Shaking uses the supplied recording as one continuous loop',len([v for v in state()['referenceVoices'] if v['key']=='shake' and v['loop']])==1)
        c.mouse('mouseReleased',p,button='left',clickCount=1);time.sleep(.15)
        check('Releasing the mix control stops shaker audio',state()['mixing'] is None)
        click('#sound-settings');rest()
        check('Opening sound settings cancels every continuous action',not state()['pouring'] and state()['mixing'] is None)
        click('#audio-preview')
        check('The preview button produces sound while the game is paused',peak(.6)>.0001)
        volume('master',0);rest();c.evaluate('BarAudio.play("ice")')
        check('Master volume zero silences all sound at the real output',peak()<.000001)
        volume('master',60);click('#audio-close')
        c.click('#toggle-lid')
        check('Opening the shaker uses its own lid sound',c.evaluate('audioCues.includes("lid-open")'))
        p=c.point('#hold-mix');c.mouse('mousePressed',p,button='left',clickCount=1);time.sleep(.1)
        c.evaluate('window.dispatchEvent(new Event("blur"))');time.sleep(.15)
        check('Losing focus suspends the context and stops all active action loops',state()['context']=='suspended' and state()['mixing'] is None and not state()['pouring'])
        c.mouse('mouseReleased',p,button='left',clickCount=1)
        c.evaluate('window.dispatchEvent(new Event("focus"))');time.sleep(.2)
        check('Returning to the game resumes the context without another permission prompt',state()['context']=='running' and not state()['paused'])
        c.click('#shift');c.click('#confirm-reset');c.click('[data-dialogue-choice="accept"]')
        time.sleep(.2);click('#sound-settings');time.sleep(.3)
        before=c.evaluate('document.getElementById("patience-fill").style.width');time.sleep(.45)
        check('The customer clock pauses while adjusting sound',before==c.evaluate('document.getElementById("patience-fill").style.width'))
        click('#audio-close');time.sleep(.45)
        check('Closing audio settings resumes the customer clock',before!=c.evaluate('document.getElementById("patience-fill").style.width'))
        click('#sound');rest();c.evaluate('BarAudio.play("glass")')
        check('Mute silences every source while preserving the saved volumes',not state()['settings']['enabled'] and peak()<.000001 and state()['settings']['master']==.6)
        c.call('Page.reload');ready()
        check('Mute and independent volume choices survive a reload',not state()['settings']['enabled'] and state()['settings']['master']==.6 and state()['settings']['music']==0 and not state()['unlocked'])
        click('#dialogue-skip')
        check('An ordinary click respects the saved mute choice',not state()['unlocked'] and not state()['settings']['enabled'])
        click('#sound')
        check('Explicitly enabling after a reload works',state()['context']=='running' and state()['settings']['enabled'])
        c.evaluate('BarAudio.play("ice")')
        check('Re-enabled audio still produces a real waveform',peak()>.0001)
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="18";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass=balloon]');c.click('#stage-next')
        c.click('[data-bottle="Pre-batch — Pomar da Serra"]')
        p=c.point('#hold-pour');c.mouse('mousePressed',p,button='left',clickCount=1);time.sleep(.2)
        check('Pouring directly into the glass uses enchendo copo.mp3',any(v['key']=='pour-glass' and v['loop'] for v in state()['referenceVoices']))
        c.mouse('mouseReleased',p,button='left',clickCount=1)
        c.click('#restart');c.click('#confirm-reset')
        c.evaluate('document.getElementById("recipe-picker").value="22";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass=low]');c.click('#stage-next')
        c.click('[data-bottle="Xarope simples"]');c.hold('#hold-pour',.15);c.click('#mixing-rest');c.click('#stage-next')
        p=c.point('#hold-mix');c.mouse('mousePressed',p,button='left',clickCount=1);time.sleep(.2)
        check('Mixing glass uses its supplied recording as a loop',any(v['key']=='stir' and v['loop'] for v in state()['referenceVoices']))
        c.mouse('mouseReleased',p,button='left',clickCount=1);time.sleep(.15)
        check('Releasing the spoon control stops its recorded loop',not any(v['key']=='stir' for v in state()['referenceVoices']))
        check('Audio source count stays bounded',state()['voices']<70)
        check('No runtime exceptions during sound and gameplay integration',not c.exceptions)
        c.call('Page.addScriptToEvaluateOnNewDocument',source='window.AudioContext=undefined;window.webkitAudioContext=undefined;')
        c.call('Page.reload');ready();click('#sound-settings')
        check('Browsers without Web Audio keep the game working and explain the unavailable sound',not state()['supported'] and c.evaluate('!document.getElementById("audio-unavailable").hidden&&document.getElementById("sound").disabled') and not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            report['audio']=state();report['exceptions']=c.exceptions;c.screenshot('audio-failure.png')
        raise
    finally:
        report['checks']=checks
        (OUT/'audio-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)


if __name__=='__main__':main()
