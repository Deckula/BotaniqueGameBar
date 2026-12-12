"""All physical vessels stay visible and accept doses without selecting a mode."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag


def main():
    profile=(OUT/('scene-vessels-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9271','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(name,value):
        if not value:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    def visible():
        return c.evaluate('''(()=>{
          const method=document.querySelector('.layout').dataset.tool;
          return [document.getElementById('glass-object'),...['shaker','mixing'].map(t=>document.getElementById(t===method?'tool-object':t+'-rest'))].every(e=>{
            const r=e.getBoundingClientRect();return !e.hidden&&r.width>30&&r.height>30&&r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight;
          });
        })()''')
    try:
        for _ in range(70):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9271/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        check('There is no tool selection menu',c.evaluate('!document.querySelector(".tool-choices")'))
        check('All three vessels are visible before starting',visible())
        c.click('[data-glass=coupe]');c.click('#stage-next')
        for width,height in [(1280,720),(768,844),(390,844),(320,844)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700)
            time.sleep(.25)
            check('All three physical recipients fit at '+str(width)+'px',visible())
            check('There is no horizontal overflow at '+str(width)+'px',c.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            c.screenshot('scene-vessels-'+str(width)+'.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.click('[data-bottle="Gin Verve"]');drag(c,'#bottle-rest','#jigger-touch',hold=.3)
        drag(c,'#jigger-touch','#mixing-rest')
        check('The unselected mixing glass receives a dose directly',c.evaluate('Number(document.querySelector("[data-vessel=mixing]").dataset.volume)>0'))
        check('All three vessels stay available after the first dose',visible())
        drag(c,'[data-prop=ice]','#shaker-rest')
        check('Using the shaker keeps the filled mixing glass visible',c.evaluate('!document.getElementById("mixing-rest").hidden&&Number(document.querySelector("[data-vessel=mixing]").dataset.volume)>0'))
        check('The shaker and serving glass remain empty',c.evaluate('Number(document.querySelector("[data-vessel=shaker]").dataset.volume)===0&&Number(document.getElementById("glass-object").dataset.volume)===0'))
        check('The lid stays available while using either utensil',c.evaluate('!document.getElementById("lid-object").hidden'))
        check('No recipient has a selected-mode indicator',c.evaluate('!document.querySelector(".vessel-active")&&!document.querySelector(".workbench [data-tool][aria-pressed]")'))
        check('No runtime exceptions',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            try:c.screenshot('scene-vessels-failure.png')
            except Exception:pass
        raise
    finally:
        (OUT/'scene-vessels-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:c.call('Browser.close')
            except Exception:pass
            c.sock.close()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.terminate()
        if profile.is_relative_to(OUT.resolve()):shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False))


if __name__=='__main__':main()
