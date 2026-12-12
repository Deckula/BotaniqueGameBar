"""Offline cold start, real progress, silent audio, fullscreen and failure recovery."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP,ROOT,OUT

def main():
    profile=(OUT/('boot-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9311','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={};init_scripts=[]
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(name);print(name,flush=True)
    def wait(expression,seconds=30):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            if c.evaluate(expression):return
            time.sleep(.05)
        raise AssertionError('Did not settle: '+expression)
    def click(selector):
        point=c.point(selector);c.mouse('mousePressed',point,button='left',clickCount=1);c.mouse('mouseReleased',point,button='left',clickCount=1)
    def navigate(script=''):
        for identifier in init_scripts:c.call('Page.removeScriptToEvaluateOnNewDocument',identifier=identifier)
        init_scripts.clear()
        source='Math.random=()=>.99999;window.starts=0;document.addEventListener("bar-started",()=>window.starts++);'+script
        init_scripts.append(c.call('Page.addScriptToEvaluateOnNewDocument',source=source)['identifier'])
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        wait('!!window.BarBoot&&document.readyState==="complete"')
    try:
        for _ in range(80):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9311/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'],auto_start=False)
        c.call('Page.enable');c.call('Runtime.enable')
        # Headless Chrome denies fullscreen by default, including trusted clicks.
        # Grant it only in this disposable profile so the native API can be tested.
        c.call('Browser.grantPermissions',permissions=['automaticFullscreen'])
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        navigate('''window.holdBoot=true;window.decodeCounts={};
          const decode=HTMLImageElement.prototype.decode;
          HTMLImageElement.prototype.decode=function(){const url=this.src;decodeCounts[url]=(decodeCounts[url]||0)+1;return decode.call(this).then(()=>url.endsWith('/bar-room.png')&&holdBoot?new Promise(resolve=>{window.releaseBoot=()=>{holdBoot=false;resolve();};}):undefined);};''')
        wait('typeof window.releaseBoot==="function"')
        wait('BarBoot.getState().loaded>20')
        check('The first screen shows genuine incomplete loading progress',c.evaluate('BarBoot.getState().phase==="loading"&&Number(document.getElementById("boot-progress").getAttribute("aria-valuenow"))>0&&Number(document.getElementById("boot-progress").getAttribute("aria-valuenow"))<100'))
        check('Starting early cannot skip pending resources',c.evaluate('document.getElementById("boot-start").disabled&&!BarBoot.start()&&starts===0'))
        check('The customer and game controls wait behind the loading screen',c.evaluate('document.querySelector(".layout").inert&&getComputedStyle(document.querySelector(".layout")).display==="none"&&document.getElementById("customer-name").textContent===""'))
        click('#boot-title');time.sleep(.15)
        check('Clicking during loading cannot start music or unlock audio',c.evaluate('!BarAudio.getState().unlocked&&BarAudio.getState().voices===0&&BarAudio.measure()===0'))
        c.screenshot('boot-loading-1280.png')
        c.evaluate('releaseBoot()');wait('BarBoot.getState().phase==="ready"')
        state=c.evaluate('BarBoot.getState()')
        report['resource_inventory']=state['items']
        check('Every startup resource is prepared before the entry button is released',state['total']==state['loaded'] and not state['failed'] and c.evaluate('!document.getElementById("boot-start").disabled&&document.getElementById("boot-percent").textContent==="100%"'))
        check('Resource URLs are de-duplicated',len({item['id'] for item in state['items']})==len(state['items']))
        check('Every supplied recording is decoded before the first gesture',c.evaluate('BarAudio.getState().recordings.status==="ready"&&BarAudio.getState().recordings.loaded.length===Object.keys(BAR_RECORDINGS).length&&!BarAudio.getState().unlocked&&BarAudio.getState().context==="locked"'))
        check('Every recipe photograph is preloaded',c.evaluate('BAR_RECIPES.filter(r=>r.photo).every(r=>BarBoot.getState().items.some(i=>i.id===new URL(r.photo,document.baseURI).href&&i.status==="ready"))'))
        check('All nine characters and their expression sheets are preloaded',c.evaluate('BarCustomers.PEOPLE.every(p=>[p.image,BarEmotions.atlases[p.id]].every(src=>BarBoot.getState().items.some(i=>i.id===new URL(src,document.baseURI).href&&i.status==="ready")))'))
        check('The ready screen cannot advance the shift on its own',c.evaluate('starts===0&&!BarBoot.playing&&document.getElementById("customer-name").textContent===""'))
        for width,height in [(1280,720),(768,844),(390,844),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.15)
            check(str(width)+'px / the loading screen and entry controls fit',c.evaluate('(()=>{const r=document.querySelector(".boot-card").getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight&&document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1;})()'))
            c.screenshot('boot-ready-'+str(width)+'.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.evaluate('(()=>{const original=document.documentElement.requestFullscreen.bind(document.documentElement);window.fullscreenCalls=0;document.documentElement.requestFullscreen=(...args)=>{window.fullscreenCalls++;window.fullscreenGesture=navigator.userActivation.isActive;return original(...args);};})()')
        click('#boot-start');wait('BarBoot.playing&&!!document.fullscreenElement')
        check('One trusted click opens real fullscreen and starts one shift',c.evaluate('fullscreenGesture&&fullscreenCalls===1&&starts===1&&document.fullscreenElement===document.documentElement'))
        check('The loader leaves no keyboard or pointer obstruction after starting',c.evaluate('document.getElementById("boot-screen").hidden&&!document.querySelector(".layout").inert&&document.getElementById("customer-name").textContent==="Marina"'))
        wait('BarAudio.getState().context==="running"')
        check('The start gesture also releases the preloaded sound',c.evaluate('BarAudio.getState().unlocked&&BarAudio.getState().recordings.loaded.length===8'))
        check('Repeated starts cannot duplicate a shift',c.evaluate('!BarBoot.start({fullscreen:false,audio:false})&&starts===1'))
        wait('document.getElementById("fullscreen-toggle").getAttribute("aria-pressed")==="true"')
        click('#fullscreen-toggle');wait('!document.fullscreenElement')
        check('The fullscreen button exits without restarting the game',c.evaluate('starts===1&&BarBoot.playing&&document.getElementById("fullscreen-toggle").getAttribute("aria-pressed")==="false"'))
        # Chromium imposes a short native cooldown after exiting fullscreen.
        time.sleep(5.1)
        click('#fullscreen-toggle');wait('!!document.fullscreenElement')
        check('The fullscreen button can return to immersive play',c.evaluate('starts===1&&document.getElementById("fullscreen-toggle").getAttribute("aria-pressed")==="true"'))
        c.evaluate('document.exitFullscreen()');wait('!document.fullscreenElement')
        for width,height in [(1280,720),(768,844),(390,844),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.2)
            check(str(width)+'px / the new fullscreen control fits the real game header',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll(".header-actions>button")].filter(b=>!b.hidden).every(b=>{const r=b.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth;})'))
            c.screenshot('boot-playing-'+str(width)+'.png')
        # A missing image stops the progress, but a retry loads only that image.
        navigate('''window.failImage=true;window.decodeCounts={};const decode=HTMLImageElement.prototype.decode;
          HTMLImageElement.prototype.decode=function(){const url=this.src;decodeCounts[url]=(decodeCounts[url]||0)+1;return decode.call(this).then(()=>{if(url.endsWith('/low-front.png')&&failImage)throw Error('Simulated unavailable art');});};''')
        wait('BarBoot.getState().phase==="failed"')
        check('An unavailable image gives an honest failure state and recovery choice',c.evaluate('!BarBoot.getState().critical&&BarBoot.getState().failed.length===1&&!document.getElementById("boot-retry").hidden&&starts===0'))
        c.screenshot('boot-retry-320.png')
        c.evaluate('window.beforeRetry={...decodeCounts};window.failImage=false');click('#boot-retry');wait('BarBoot.getState().phase==="ready"')
        check('Retry restores readiness without reloading successful images',c.evaluate('Object.entries(decodeCounts).every(([url,count])=>count===beforeRetry[url]+(url.endsWith("/low-front.png")?1:0))&&BarBoot.getState().failed.length===0'))
        click('#boot-windowed');wait('BarBoot.playing')
        check('Windowed entry is available without losing prepared resources',c.evaluate('!document.fullscreenElement&&starts===1&&BarBoot.getState().loaded===BarBoot.getState().total'))
        # A denied fullscreen request remains a playable window with a retry control.
        navigate('Element.prototype.requestFullscreen=()=>Promise.reject(new DOMException("Denied for test","NotAllowedError"));')
        wait('BarBoot.getState().phase==="ready"');click('#boot-start');wait('BarBoot.playing')
        wait('!document.getElementById("fullscreen-notice").hidden')
        check('A denied fullscreen request keeps the game usable without throwing',c.evaluate('!document.fullscreenElement&&starts===1&&!document.querySelector(".layout").inert&&!document.getElementById("fullscreen-toggle").hidden'))
        # Browsers with no fullscreen or audio support keep the whole game available.
        navigate('Element.prototype.requestFullscreen=undefined;Element.prototype.webkitRequestFullscreen=undefined;window.AudioContext=undefined;window.webkitAudioContext=undefined;')
        wait('BarBoot.getState().phase==="ready"')
        check('Unsupported fullscreen has a clear normal entry and no inactive button',c.evaluate('document.getElementById("boot-start").textContent==="Entrar no Botanique"&&document.getElementById("fullscreen-toggle").hidden&&document.getElementById("boot-windowed").hidden'))
        check('Unsupported Web Audio does not trap the player in loading',c.evaluate('BarBoot.getState().items.filter(i=>i.type==="sound").every(i=>i.status==="fallback")'))
        click('#boot-start');wait('BarBoot.playing')
        check('The silent browser still gets a real customer and tutorial',c.evaluate('document.getElementById("customer-name").textContent==="Marina"&&document.getElementById("feedback").dataset.guided==="true"'))
        # A missing game dependency cannot be silently treated as ready.
        navigate('Object.defineProperty(window,"BarHands",{configurable:true,get:()=>undefined,set(){}});')
        wait('BarBoot.getState().phase==="failed"')
        check('A missing game module offers reload instead of a broken match',c.evaluate('BarBoot.getState().critical&&document.getElementById("boot-start").textContent==="Recarregar o bar"&&!BarBoot.start()&&starts===0'))
        check('Startup, retries and fullscreen produce no runtime exceptions',not c.exceptions)
        report.update(passed=True,checks=checks)
    except Exception as error:
        report.update(passed=False,checks=checks,error=str(error),exceptions=c.exceptions if c else [])
        if c:
            try:c.screenshot('boot-failure.png');report['state']=c.evaluate('window.BarBoot?.getState()')
            except Exception:pass
    finally:
        (OUT/'boot-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:c.sock.close()
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill()
        if profile.is_relative_to(OUT.resolve()):shutil.rmtree(profile,ignore_errors=True)
    print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')}),flush=True)
    if not report.get('passed'):raise SystemExit(1)

if __name__=='__main__':main()
