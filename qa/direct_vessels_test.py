"""All three vessels are simultaneous physical drop targets with independent contents."""
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT, ENGINE_TEST
from hands_test import drag


RULES=r'''(()=>{
 const checks=[],check=(name,value)=>{if(!value)throw Error(name);checks.push(name);};
 const g=new BarEngine.DrinkGame(BAR_RECIPES[0]);g.glass='coupe';g.start();
 g.add('Vodka Verve',20);g.addPrepIce();g.closed=true;g.mixTime=2;
 g.selectTool('mixing');g.add('Gin Verve',10);g.mixTime=1;
 g.selectTool('glass');g.add('Xarope simples',5);
 check('Each vessel keeps its own ingredients',g.vesselTotal('shaker')===20&&g.vesselTotal('mixing')===10&&g.vesselTotal('glass')===5);
 check('Ice, lid and progress belong to the physical vessel',g.vessel('shaker').prepIce&&g.vessel('shaker').closed&&g.vessel('shaker').mixTime===2&&!g.vessel('mixing').prepIce&&g.vessel('mixing').mixTime===1);
 g.selectTool('shaker');g.pourInto('mixing');
 check('Pouring between utensils transfers and merges actual contents',g.vesselTotal('shaker')===0&&g.vesselTotal('mixing')===30&&g.vesselTotal('glass')===5);
 check('Transferred shaker contents retain the double-straining rule',g.requiredStrainer==='double');
 g.strain('double');
 check('Straining adds the mixture to what is already in the serving glass',g.total===35&&g.vesselTotal('glass')===35&&g.vesselTotal('mixing')===0&&g.evaluate().checks.find(c=>c[1]==='Coagem correta')[0]);
 const h=new BarEngine.DrinkGame(BAR_RECIPES[0]);h.glass='coupe';h.start();h.add('Rum Verve',50);h.selectTool('mixing');h.add('Vodka Verve',20);h.strain('single');
 check('Unserved ingredients in another vessel are excluded from the drink',h.total===20&&!h.evaluate().extras.includes('Rum Verve')&&h.vesselTotal('shaker')===50);
 check('An unused shaker does not require double straining of a separate mixing-glass drink',h.requiredStrainer==='single'&&h.evaluate().checks.find(c=>c[1]==='Coagem correta')[0]);
 return checks;
})()'''


def main():
    profile=(OUT/('direct-vessels-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9299','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(name,value):
        if not value:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    def physical(kind):
        if kind=='glass':return '#glass-object'
        return '#tool-object' if c.evaluate('document.querySelector(".layout").dataset.tool')==kind else '#'+kind+'-rest'
    def volumes():return c.evaluate('Object.fromEntries(["shaker","mixing"].map(t=>[t,Number(document.querySelector("[data-vessel="+t+"]").dataset.volume)]).concat([["glass",Number(document.getElementById("glass-object").dataset.volume)]]))')
    def dose(name,seconds,target,touch=False):
        c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');c.hold('#hold-pour',seconds)
        quantity=c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')
        drag(c,'#jigger-touch',physical(target),touch=touch);return quantity
    def pour_body(source,target):
        # Grab the side of the vessel so the spoon in its center stays in place.
        a=c.evaluate('(()=>{const r=document.querySelector('+json.dumps(physical(source))+').getBoundingClientRect();return {x:r.x+r.width*.7,y:r.y+r.height*.78};})()')
        b=c.point(physical(target));c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(1,17):
            c.mouse('mouseMoved',{k:a[k]+(b[k]-a[k])*i/16 for k in ['x','y']},button='left',buttons=1);time.sleep(.015)
        c.mouse('mouseReleased',b,button='left',clickCount=1);time.sleep(.3)
    try:
        for _ in range(70):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9299/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        report['checks'].extend(c.evaluate(ENGINE_TEST));report['checks'].extend(c.evaluate(RULES))
        c.click('#training');c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass=coupe]');c.click('#stage-next')
        before=c.evaluate('document.querySelector(".layout").dataset.tool');c.click('#mixing-rest')
        check('Clicking an empty vessel does not toggle a preparation mode',c.evaluate('document.querySelector(".layout").dataset.tool')==before and c.evaluate('!document.querySelector(".workbench [data-tool][aria-pressed]")'))
        q1=dose('Vodka Verve',.5,'mixing')
        v=volumes();check('A dose goes directly into the mixing glass without selecting it',abs(v['mixing']-q1)<.2 and v['shaker']==v['glass']==0)
        q2=dose('Gin Verve',.4,'shaker')
        v=volumes();check('The shaker independently accepts the next dose',abs(v['shaker']-q2)<.2 and abs(v['mixing']-q1)<.2 and v['glass']==0)
        q3=dose('Xarope simples',.3,'glass')
        v=volumes();check('The same jigger can pour directly into the serving glass in any recipe',abs(v['glass']-q3)<.2 and abs(v['mixing']-q1)<.2 and abs(v['shaker']-q2)<.2)
        drag(c,'[data-prop=ice]',physical('mixing'))
        check('Ice goes into the mixing glass without moving the other contents',c.evaluate('!!document.querySelector("#tool-object .ice-pack")') and volumes()==v)
        drag(c,'[data-prop=ice]',physical('shaker'))
        check('The filled mixing glass keeps its ice when the shaker is used',c.evaluate('!!document.querySelector("#mixing-rest .ice-pack")') and volumes()==v)
        c.screenshot('direct-vessels-filled.png')
        drag(c,'#lid-object',physical('shaker'))
        check('Dropping the lid closes the shaker directly',c.evaluate('document.getElementById("lid-object").classList.contains("lid-closed")'))
        a=c.point(physical('shaker'));c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(22):
            c.mouse('mouseMoved',{'x':a['x']+math.sin(i*.6)*65,'y':a['y']},button='left',buttons=1);time.sleep(.025)
        c.mouse('mouseReleased',a,button='left',clickCount=1)
        check('Shaking starts from the physical shaker without a selection click',c.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))>0'))
        p=c.point(physical('shaker'));drag(c,'#lid-object',{'x':p['x']-160,'y':p['y']-30})
        drag(c,'[data-prop=spoon]',physical('mixing'))
        check('The spoon starts stirring the already filled mixing glass directly',c.evaluate('document.querySelector(".layout").dataset.tool==="mixing"&&!document.getElementById("spoon-object").hidden') and volumes()==v)
        pour_body('mixing','shaker')
        v=volumes();report['after_transfer']={'volumes':v,'doses':[q1,q2,q3],'feedback':c.evaluate('document.getElementById("feedback-text").textContent')};check('Tilting the mixing glass into the shaker merges only those two contents',v['mixing']==0 and abs(v['shaker']-q1-q2)<.3 and abs(v['glass']-q3)<.2)
        c.click('#begin-mix');c.click('#finish-mix')
        drag(c,'[data-prop=strainer]',physical('shaker'));drag(c,'[data-prop=sieve]','#glass-object')
        drag(c,physical('shaker'),'#glass-object')
        v=volumes();check('Double straining empties the shaker into the existing serving-glass contents',v['mixing']==v['shaker']==0 and abs(v['glass']-q1-q2-q3)<.4)
        check('The three recipients remain simultaneously available',c.evaluate('document.querySelectorAll("[data-vessel]").length===2&&!document.getElementById("lid-object").hidden'))
        c.screenshot('direct-vessels-served.png')
        c.click('#restart');c.click('#confirm-reset')
        c.click('[data-glass=low]');c.click('#stage-next')
        c.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        c.call('Emulation.setTouchEmulationEnabled',enabled=True,maxTouchPoints=1)
        q=dose('Vodka Verve',.3,'glass',touch=True)
        check('Touch dragging can pour directly into the serving glass too',abs(volumes()['glass']-q)<.2 and volumes()['mixing']==volumes()['shaker']==0)
        q=dose('Gin Verve',.3,'mixing',touch=True)
        check('Touch dragging can use the mixing glass without a selector',abs(volumes()['mixing']-q)<.2 and volumes()['glass']>0)
        check('The mobile scene has no horizontal overflow',c.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        c.screenshot('direct-vessels-mobile.png')
        check('No runtime exceptions',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            try:c.screenshot('direct-vessels-failure.png')
            except Exception:pass
        raise
    finally:
        (OUT/'direct-vessels-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:c.call('Browser.close')
            except Exception:pass
            c.sock.close()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.terminate()
        if profile.is_relative_to(OUT.resolve()):shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False))


if __name__=='__main__':main()
