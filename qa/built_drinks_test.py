"""Measured doses and circular stirring directly in the Moscow Mule serving mug."""
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT, ENGINE_TEST
from hands_test import drag


def main():
    profile=(OUT/('built-drinks-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe',
        '--headless=new','--no-sandbox','--disable-gpu','--no-first-run',
        '--disable-background-networking','--remote-debugging-port=9287',
        '--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(name,value):
        if not value:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    def amount():return c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')
    def total():return c.evaluate('Number(document.getElementById("mixture-total").textContent.replace(" ml","").replace(",","."))')
    def stage():return c.evaluate('document.querySelector(".layout").dataset.stage')
    def pour(name,wanted,direct=False):
        c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']')
        a=c.point('#bottle-rest');b=c.point('#glass-object' if direct else '#jigger-touch')
        c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(1,17):
            c.mouse('mouseMoved',{k:a[k]+(b[k]-a[k])*i/16 for k in ['x','y']},button='left',buttons=1);time.sleep(.012)
        deadline=time.monotonic()+5
        while time.monotonic()<deadline and amount()<wanted-.3:time.sleep(.025)
        c.mouse('mouseReleased',b,button='left',clickCount=1);time.sleep(.25)
    def recipe(index):
        c.evaluate('document.getElementById("recipe-picker").value='+json.dumps(str(index))+';document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
    try:
        for _ in range(70):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9287/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        report['checks'].extend(c.evaluate(ENGINE_TEST))
        check('Every recipe built in the serving glass defaults to it',c.evaluate('BAR_RECIPES.filter(r=>BarEngine.spec(r).method==="glass").every(r=>new BarEngine.DrinkGame(r).tool==="glass")'))
        c.click('#training');recipe(13)
        c.click('[data-tab=glasses]');drag(c,'[data-glass=mug]','#glass-object')
        check('Moscow Mule starts dosing directly into its serving mug',c.evaluate('document.querySelector(".layout").dataset.tool==="glass"') and stage()=='measure')
        drag(c,'[data-prop=ice]','#glass-object')
        pour('Vodka Verve',45);saved=amount()
        check('The measured dose stays in the jigger before transfer',saved>43 and total()==0)
        drag(c,'#jigger-touch',{'x':1250,'y':80})
        check('Dropping outside the mug preserves the dose',amount()==saved and total()==0)
        drag(c,'#jigger-touch','#glass-object')
        check('Dragging the jigger to the mug transfers the vodka',amount()==0 and abs(total()-45)<2)
        check('The liquid is visible inside the serving mug',c.evaluate('Number(document.querySelector("#glass-object .glass-liquid").getAttribute("height"))>7'))
        check('Both unused vessels remain empty and visible',c.evaluate('[...document.querySelectorAll(".idle-vessel")].every(e=>!e.hidden&&Number(e.querySelector(".glassware")?.style.getPropertyValue("--liquid-opacity")||0)===0)'))
        for name in ['Suco de limão','Xarope gengibre']:
            pour(name,20);drag(c,'#jigger-touch','#glass-object')
        check('All three measured ingredients stay in the same mug',abs(total()-85)<2 and c.evaluate('document.querySelectorAll("#mixture-list .mixture-row").length===3'))
        pour('Água com gás',174-total(),direct=True)
        check('The mug is topped with sparkling water before stirring',abs(total()-174)<2 and stage()=='measure')
        drag(c,'[data-prop=spoon]','#glass-object')
        check('The spoon opens the circle minigame in that same mug',stage()=='mix' and c.evaluate('!document.getElementById("spoon-object").hidden&&document.getElementById("spoon-object").parentElement.classList.contains("glass-station")'))
        orbit=c.evaluate('(()=>{const r=document.getElementById("glass-object").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height*.61,r:Math.min(62,Math.max(34,r.width*.34))};})()')
        a=c.point('#spoon-object');c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(240):
            c.mouse('mouseMoved',{'x':orbit['x']+math.cos(i*math.pi/20)*orbit['r'],'y':orbit['y']+math.sin(i*math.pi/20)*orbit['r']},button='left',buttons=1);time.sleep(.025)
            if i==75:c.screenshot('moscow-mule-stirring.png')
            if i%20==0 and stage()=='finish':break
        c.mouse('mouseReleased',a,button='left',clickCount=1)
        check('Circular stirring finishes without a straining step',stage()=='finish')
        c.click('[data-tab=garnishes]')
        for name in ['ginger-foam','lemon']:drag(c,'[data-garnish='+name+']','#glass-object')
        drag(c,'#glass-object','#serve-zone')
        check('The Moscow Mule prepared entirely in the mug earns 100 points',c.evaluate('document.getElementById("result-dialog").open&&document.querySelector(".result-score").textContent==="100/100"'))
        c.screenshot('moscow-mule-result.png')
        c.click('#retry-drink');recipe(26)
        c.click('[data-tab=glasses]');drag(c,'[data-glass=high]','#glass-object')
        check('Mania de Você also defaults to preparation in its own glass',c.evaluate('document.querySelector(".layout").dataset.tool==="glass"'))
        pour('Vodka Verve',40)
        c.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        c.call('Emulation.setTouchEmulationEnabled',enabled=True,maxTouchPoints=1)
        drag(c,'#jigger-touch','#glass-object',touch=True)
        check('Touch dragging also pours the measured dose into the serving glass',amount()==0 and abs(total()-40)<2)
        check('The mobile scene has no horizontal overflow',c.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        c.screenshot('built-drink-mobile.png')
        check('No JavaScript exceptions during built drink preparation',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            try:c.screenshot('built-drinks-failure.png')
            except Exception:pass
        raise
    finally:
        (OUT/'built-drinks-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:c.call('Browser.close')
            except Exception:pass
            c.sock.close()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.terminate()
        if profile.is_relative_to(OUT.resolve()):shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False))


if __name__=='__main__':main()
