"""Photographic tools, registered shaker parts and timed jigger operations."""
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag

def main():
    profile=(OUT/('generated-tools-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9289','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(n,v):
        if not v:raise AssertionError(n)
        report['checks'].append(n);print(n,flush=True)
    try:
        meta=json.loads((ROOT/'assets/realistic/tools/manifest.json').read_text(encoding='utf-8'))
        check('Seven new tool PNGs are saved with real alpha and original prompts',len(meta['assets'])==7 and all(a['color_type']==6 and a['transparent_pixels']>10000 and a['prompt'] and (ROOT/'assets/realistic'/a['file']).is_file() for a in meta['assets']))
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9289/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(x for x in pages if x['type']=='page')['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'assets/realistic/tools/index.html').as_uri())
        for _ in range(150):
            if c.evaluate('document.readyState==="complete"&&document.querySelectorAll(".card").length===13'):break
            time.sleep(.05)
        check('The tool catalog includes all thirteen current PNG sprites',c.evaluate('document.querySelectorAll(".card image").length===13'))
        c.evaluate('(async()=>await Promise.all(Object.values(BAR_TOOL_ART).filter(a=>a?.file).map(a=>{const i=new Image();i.src=new URL(a.file,BAR_TOOL_ART.base).href;return i.decode();})))()')
        c.screenshot('generated-tools-catalog.png')
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(150):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        c.evaluate('BarAudio.setEnabled(false)');c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        check('The resting shaker uses the new open-cup photograph',c.evaluate('[...document.querySelectorAll(".shaker-body")].some(i=>i.src.endsWith("/shaker-open.png"))'))
        check('The mixing glass uses its new registered front and back PNGs',c.evaluate('(()=>{const v=document.querySelector(".real-mixing"),b=v.querySelector(".glass-png-back"),f=v.querySelector(".glass-png-front");return b.getAttribute("href").endsWith("/mixing-back.png")&&f.getAttribute("href").endsWith("/mixing-front.png")&&["x","y","width","height"].every(k=>b.getAttribute(k)===f.getAttribute(k));})()'))
        c.click('[data-glass="coupe"]');c.click('#stage-next');c.click('[data-bottle="Vodka Verve"]')
        for size in [30,60]:
            c.click('[data-size="'+str(size)+'"]')
            check(str(size)+' ml / the actual jigger orientation changes',c.evaluate('document.querySelector("#jigger-art img").src.endsWith("/jigger-'+str(size)+'.png")'))
            c.hold('#hold-pour',.35)
            check(str(size)+' ml / the hold still measures actual liquid',c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))>4&&Number(document.getElementById("jigger-liquid").getAttribute("height"))>0'))
            check(str(size)+' ml / liquid is clipped to the opening of an opaque steel cup',c.evaluate('document.querySelector("#jigger-art clipPath ellipse")!==null&&Number(document.querySelector("#jigger-art clipPath ellipse").getAttribute("ry"))<=6'))
            if size==30:c.click('#empty-dose')
        drag(c,'#jigger-touch','#tool-object')
        check('The photographic jigger still transfers the measured dose',c.evaluate('document.getElementById("mixture-total").textContent!=="0 ml"&&Number(document.getElementById("jigger-liquid").getAttribute("height"))===0'))
        c.click('#stage-next');c.click('#prep-ice');drag(c,'#lid-object','#tool-object')
        check('Closing swaps to one complete assembled shaker photograph',c.evaluate('document.querySelector("#tool-object .shaker-body").src.endsWith("/shaker-closed.png")&&getComputedStyle(document.querySelector("#tool-object .shaker-body")).clipPath==="none"&&getComputedStyle(document.querySelector("#lid-object img")).visibility==="hidden"'))
        a=c.point('#tool-object');c.mouse('mousePressed',a,button='left',clickCount=1);frames=[]
        for i in range(24):
            point={'x':a['x']+math.sin(i*.5)*70,'y':a['y']+math.cos(i*.5)*9}
            c.mouse('mouseMoved',point,button='left',buttons=1);time.sleep(.025)
            frames.append(c.evaluate('document.getElementById("lid-object").parentElement===document.getElementById("tool-assembly")&&document.querySelector("#tool-object .shaker-body").src.endsWith("/shaker-closed.png")'))
        check('The lid stays in the rigid shaker assembly through real movement',all(frames))
        c.screenshot('generated-tools-shake.png');c.mouse('mouseReleased',a,button='left',clickCount=1);time.sleep(.3)
        target=c.point('#tool-object');drag(c,'#lid-object',{'x':target['x']-120,'y':target['y']-30})
        check('Opening uses the dedicated cup and lid images',c.evaluate('document.querySelector("#tool-object .shaker-body").src.endsWith("/shaker-open.png")&&document.querySelector("#lid-object img").src.endsWith("/shaker-lid.png")&&document.getElementById("lid-object").classList.contains("lid-open")'))
        for width,height in [(1280,850),(390,844)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.15)
            check(str(width)+' px / all updated tools fit the bar layout',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.querySelector(".bar-panel").getBoundingClientRect().bottom<=innerHeight+1'))
            c.screenshot('generated-tools-'+str(width)+'.png')
        check('New tool graphics do not raise runtime exceptions',not c.exceptions);report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['exceptions']=c.exceptions;c.screenshot('generated-tools-failure.png')
        raise
    finally:
        (OUT/'generated-tools-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)

if __name__=='__main__':main()
