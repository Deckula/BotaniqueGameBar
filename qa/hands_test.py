"""Checks real pointer/touch manipulation instead of calling game internals."""
from pathlib import Path
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT, ENGINE_TEST


def drag(c, source, target, hold=0, touch=False, steps=16):
    a=c.point(source)
    b=c.point(target) if isinstance(target,str) else target
    if touch:
        c.call('Input.dispatchTouchEvent',type='touchStart',touchPoints=[a])
    else:
        c.mouse('mousePressed',a,button='left',clickCount=1)
    for i in range(1,steps+1):
        p={key:a[key]+(b[key]-a[key])*i/steps for key in ['x','y']}
        if touch:c.call('Input.dispatchTouchEvent',type='touchMove',touchPoints=[p])
        else:c.mouse('mouseMoved',p,button='left',buttons=1)
        time.sleep(.012)
    if hold:time.sleep(hold)
    if touch:c.call('Input.dispatchTouchEvent',type='touchEnd',touchPoints=[])
    else:c.mouse('mouseReleased',b,button='left',clickCount=1)
    time.sleep(.29)


def main():
    profile=(OUT/('hands-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9245','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={}
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name);print(name,flush=True)
    def dose():return c.evaluate('Number(document.getElementById("dose-value")?.textContent.replace(",",".")||0)')
    def new_recipe(index):
        c.click('#restart');c.click('#confirm-reset')
        c.evaluate('document.getElementById("recipe-picker").value='+json.dumps(str(index))+';document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
    def bottle(name,duration=.15,target=None):
        c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']')
        drag(c,'#bottle-rest','#jigger-touch',hold=duration)
        active=c.evaluate('document.querySelector(".layout").dataset.tool');target=target or active
        drag(c,'#jigger-touch','#glass-object' if target=='glass' else '#tool-object' if target==active else '#'+target+'-rest')
    try:
        for _ in range(50):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9245/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1440,height=1080,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        check('Direct manipulation initializes without JavaScript errors',not c.exceptions and c.evaluate('!!document.getElementById("lid-object")'))
        engine=c.evaluate(ENGINE_TEST);checks.extend(engine)
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        c.screenshot('hands-desktop.png')
        c.click('[data-tab="glasses"]');drag(c,'[data-glass="coupe"]','#glass-object')
        check('Dragging a glass onto the mat starts preparation',c.evaluate('document.querySelector(".layout").dataset.stage')=='measure')
        drag(c,'#glass-object','[data-prop="ice"]')
        check('Passing the empty serving glass through the bucket chills it',c.evaluate('document.getElementById("glass-caption").textContent.includes("gelado")'))
        c.click('[data-bottle="Vodka Verve"]')
        drag(c,'#bottle-rest','#jigger-touch',hold=.35)
        amount=dose();check('Holding a bottle over the jigger fills it',amount>4)
        time.sleep(.2);check('Releasing the bottle stops the flow',dose()==amount)
        check('A measured dose stays in the jigger until transferred',c.evaluate('document.getElementById("mixture-total").textContent')=='0 ml')
        drag(c,'#jigger-touch',{'x':900,'y':570})
        check('An invalid drop returns the doser without losing the dose',dose()==amount)
        drag(c,'#jigger-touch','#tool-object')
        check('Tilting the jigger into the vessel transfers the actual dose',dose()==0 and c.evaluate('document.getElementById("mixture-list").textContent.includes("Vodka")'))
        for name in ['Xarope de Cranberry','Suco de limão','Licor de laranja']:bottle(name)
        drag(c,'[data-prop="ice"]','#tool-object')
        check('Dropping ice into the open shaker updates its state',c.evaluate('document.getElementById("feedback-text").textContent.includes("Gelo no utensílio")'))
        drag(c,'#lid-object','#tool-object')
        check('The lid snaps into the shaker',c.evaluate('document.getElementById("lid-object").classList.contains("lid-closed")'))
        start=c.point('#tool-object');c.mouse('mousePressed',start,button='left',clickCount=1)
        deadline=time.monotonic()+18;index=0
        while time.monotonic()<deadline:
            p={'x':start['x']+math.sin(index*.34)*105,'y':start['y']+math.cos(index*.34)*17}
            c.mouse('mouseMoved',p,button='left',buttons=1);time.sleep(.025);index+=1
            if index%20==0 and c.evaluate('document.querySelector(".layout").classList.contains("hands-ready")'):break
        c.mouse('mouseReleased',start,button='left',clickCount=1)
        check('Real broad back-and-forth gestures complete the 12-second shake',c.evaluate('document.querySelector(".layout").classList.contains("hands-ready")'))
        for _ in range(20):
            if c.evaluate('getComputedStyle(document.getElementById("tool-assembly")).transform') in ['none','matrix(1, 0, 0, 1, 0, 0)']:break
            time.sleep(.05)
        check('Releasing the shaker settles it back on the mat',c.evaluate('getComputedStyle(document.getElementById("tool-assembly")).transform') in ['none','matrix(1, 0, 0, 1, 0, 0)'])
        p=c.point('#tool-object');drag(c,'#lid-object',{'x':p['x']-180,'y':p['y']-20})
        check('Pulling the lid away opens the shaker',c.evaluate('document.getElementById("lid-object").classList.contains("lid-open")'))
        drag(c,'[data-prop="strainer"]','#tool-object')
        check('The Hawthorne strainer is physically positioned before service',c.evaluate('!document.querySelector(".placed-strainer").hidden'))
        drag(c,'#tool-object','#glass-object')
        check('Tilting the prepared vessel onto the glass strains the drink',c.evaluate('document.querySelector(".layout").dataset.stage')=='finish')
        c.click('[data-tab="garnishes"]');drag(c,'[data-garnish="orange-peel"]','#glass-object')
        check('Dragging a garnish onto the glass applies it',c.evaluate('document.querySelector("[data-garnish=orange-peel]").getAttribute("aria-pressed")')=='true')
        c.screenshot('hands-service.png')
        drag(c,'#glass-object','#serve-zone')
        check('Sliding the glass to the serving mark delivers the order',c.evaluate('document.getElementById("result-dialog").open'))
        c.click('#retry-drink')
        c.evaluate('document.getElementById("recipe-picker").value="22";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-tab="glasses"]');drag(c,'[data-glass="low"]','#glass-object')
        bottle('Pre-batch — Old Mate',target='mixing');drag(c,'[data-prop="ice"]','#tool-object');drag(c,'[data-prop="spoon"]','#tool-object')
        check('Dropping a spoon equips the mixing glass',c.evaluate('!document.getElementById("spoon-object").hidden'))
        b=c.evaluate('(()=>{const r=document.getElementById("tool-object").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height*.61}})()')
        a=c.point('#spoon-object');c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(65):
            c.mouse('mouseMoved',{'x':b['x']+math.cos(i*.18)*49,'y':b['y']+math.sin(i*.18)*49},button='left',buttons=1);time.sleep(.018)
        c.mouse('mouseReleased',a,button='left',clickCount=1)
        check('Circular spoon gestures count preparation time',c.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))')>.5)
        check('The mixing glass remains stationary while the spoon moves',c.evaluate('getComputedStyle(document.getElementById("tool-assembly")).transform')=='none')
        frozen=c.evaluate('document.getElementById("mix-seconds").textContent');time.sleep(.2)
        check('Stirring progress pauses on release',c.evaluate('document.getElementById("mix-seconds").textContent')==frozen)
        c.screenshot('hands-stirring.png')
        new_recipe(5);c.click('[data-tab="glasses"]');drag(c,'[data-glass="low"]','#glass-object');c.click('[data-tool="glass"]')
        drag(c,'[data-prop="lime"]','#glass-object')
        for _ in range(3):drag(c,'[data-prop="sugar"]','#glass-object')
        bottle('Xarope simples')
        drag(c,'[data-prop="muddler"]','#glass-object')
        check('The muddler can be picked up after lime and syrup',c.evaluate('!document.getElementById("muddler-object").hidden'))
        a=c.point('#muddler-object');c.mouse('mousePressed',a,button='left',clickCount=1)
        for _ in range(6):
            c.mouse('mouseMoved',{'x':a['x'],'y':a['y']+30},button='left',buttons=1);time.sleep(.04)
            c.mouse('mouseMoved',a,button='left',buttons=1);time.sleep(.04)
        c.mouse('mouseReleased',a,button='left',clickCount=1)
        check('Six real down-and-up strokes macerate the lime',c.evaluate('document.getElementById("muddle").disabled'))
        check('No orphaned ghost remains after manipulation',c.evaluate('document.querySelectorAll(".hand-ghost").length')==0)
        new_recipe(13);c.click('[data-tab="glasses"]');drag(c,'[data-glass="mug"]','#glass-object')
        check('Moscow Mule selects its own serving mug for preparation',c.evaluate('document.querySelector(".layout").dataset.tool')=='glass')
        drag(c,'[data-prop="ice"]','#glass-object')
        bottle('Vodka Verve',2.15);bottle('Suco de limão',.95);bottle('Xarope gengibre',.95)
        c.click('[data-bottle="Água com gás"]');drag(c,'#bottle-rest','#glass-object',hold=2.9)
        check('The player chooses when to end a built drink',c.evaluate('document.querySelector(".layout").dataset.stage')=='measure')
        c.click('#stage-next')
        check('Moscow Mule advances to stirring in its own mug',c.evaluate('document.querySelector(".layout").dataset.stage')=='mix')
        c.hold('#hold-mix',3.25)
        if c.evaluate('document.querySelector(".layout").dataset.stage')=='mix':c.click('#finish-mix')
        check('Finishing the stir advances directly to garnish',c.evaluate('document.querySelector(".layout").dataset.stage')=='finish')
        check('Built recipes display one serving glass rather than a duplicate vessel',c.evaluate('getComputedStyle(document.getElementById("tool-object")).visibility')=='hidden')
        check('The serving glass contains the measured liquid level',c.evaluate('!!document.querySelector("#glass-object .glass-liquid")'))
        new_recipe(1);c.click('[data-tab="glasses"]');drag(c,'[data-glass="low"]','#glass-object')
        c.click('[data-bottle="Bitter"]');drag(c,'#bottle-rest','#tool-object')
        check('A bitters dash goes directly into the mixing vessel',c.evaluate('document.getElementById("mixture-list").textContent.includes("1 dash")'))
        check('Bitters guidance uses dash instead of milliliters',c.evaluate('document.querySelector("#hands-hud strong").textContent')=='1 dash')
        new_recipe(5);c.click('[data-tab="glasses"]');drag(c,'[data-glass="low"]','#glass-object');c.click('[data-tool="glass"]')
        c.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        c.call('Emulation.setTouchEmulationEnabled',enabled=True,maxTouchPoints=1)
        c.click('[data-bottle="Xarope simples"]');c.evaluate('document.getElementById("jigger-touch").scrollIntoView({block:"center",behavior:"instant"})')
        a=c.point('#bottle-rest');b=c.point('#jigger-touch')
        c.call('Input.dispatchTouchEvent',type='touchStart',touchPoints=[a])
        for i in range(1,16):
            pt={key:a[key]+(b[key]-a[key])*i/15 for key in ['x','y']}
            c.call('Input.dispatchTouchEvent',type='touchMove',touchPoints=[pt]);time.sleep(.02)
        time.sleep(.3);c.call('Input.dispatchTouchEvent',type='touchEnd',touchPoints=[])
        check('Real touch dragging a bottle over the doser pours on mobile',dose()>2)
        check('Mobile scene has no horizontal page overflow',c.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        c.screenshot('hands-mobile.png')
        check('All native flows remain free of JavaScript exceptions',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            try:c.screenshot('hands-failure.png')
            except Exception:pass
        raise
    finally:
        report['checks']=checks;(OUT/'hands-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:c.call('Browser.close')
            except Exception:pass
            c.sock.close()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.terminate()
        if profile.is_relative_to(OUT.resolve()):shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False))


if __name__=='__main__':main()
