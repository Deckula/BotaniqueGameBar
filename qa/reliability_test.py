"""Regression checks for real dosage progress, spills, service ice and page restoration."""
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT, ENGINE_TEST
from hands_test import drag

RULES=r'''(()=>{
 const {DrinkGame}=BarEngine,checks=[],check=(n,v)=>{if(!v)throw Error(n);checks.push(n);};
 const g=new DrinkGame(BAR_RECIPES[0]);g.glass='coupe';g.start();
 check('An empty ingredient is not complete',!g.ingredientStatus('Vodka Verve').complete);
 g.add('Vodka Verve',4);check('A partial dose stays incomplete',!g.ingredientStatus('Vodka Verve').complete&&g.ingredientStatus('Vodka Verve').actual===4);
 g.add('Vodka Verve',41);check('The requested dose becomes complete',g.ingredientStatus('Vodka Verve').complete);
 g.add('Vodka Verve',2);check('The original dosage tolerance remains valid',g.ingredientStatus('Vodka Verve').complete);
 g.add('Vodka Verve',10);check('An overdose is distinguished from a complete dose',g.ingredientStatus('Vodka Verve').over&&!g.ingredientStatus('Vodka Verve').complete);
 g.add('Limone',5);g.add('Suco de limão',5);check('Combined citrus volumes use the same completion rule as scoring',g.ingredientStatus('Suco de limão').complete&&g.evaluate().details.find(d=>d.name==='Suco de limão').ok&&g.evaluate().substitutions[0].penalty===2);
 const batch=BAR_RECIPES.find(r=>BarEngine.spec(r).fillBatch),fill=new DrinkGame(batch);fill.glass=fill.spec.glass;fill.glassIce=true;fill.selectTool('glass');
 const base=fill.spec.ingredients.find(i=>i[1]===null)[0];fill.add(base,1);
 check('One millilitre does not complete a prebatch glass',!fill.ingredientStatus(base).complete);
 fill.add(base,fill.fillTarget-1);check('Reaching the filling mark completes the prebatch',fill.ingredientStatus(base).complete);
 fill.add(base,fill.capacity*.1);check('Filling past the margin is visibly excessive',fill.ingredientStatus(base).over);
 const s=new DrinkGame(BAR_RECIPES[0]);s.glass='coupe';s.start();s.add('Vodka Verve',45);s.add('Xarope simples',15);s.add('Bitter',4);s.beginMix();s.prepIce=true;
 for(let i=0;i<10;i++)s.tick(.1);
 check('Shaking open removes the actual spilled liquid',Math.abs(s.total-52)<1e-7&&Math.abs(s.spilled-8)<1e-7);
 check('Spilled mixtures retain their original ingredient proportions',Math.abs(s.amounts['Vodka Verve']/s.amounts['Xarope simples']-3)<1e-7&&s.amounts.Bitter<4);
 s.closed=true;const held=s.total;for(let i=0;i<10;i++)s.tick(.1);
 check('Closing the shaker prevents further liquid loss',s.total===held);
 s.closed=false;for(let i=0;i<100;i++)s.tick(.15);
 check('Spills cannot create negative liquid or exceed the original volume',s.total===0&&Math.abs(s.spilled-60)<1e-7&&Object.values(s.amounts).every(n=>n>=0));
 s.selectTool('mixing');s.selectTool('shaker');check('Switching vessels cannot restore spilled ingredients',s.total===0);
 s.add('Vodka Verve',8);for(let i=0;i<10;i++)s.tick(.1);
 check('New liquid can spill after the previous portion ran out',s.total<1e-7&&Math.abs(s.spilled-68)<1e-7);
 return checks;
})()'''

def main():
    profile=(OUT/('reliability-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9303','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(name,ok):
        if not ok:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    def row(name):return c.evaluate('(()=>{const r=[...document.querySelectorAll(".recipe-row")].find(r=>r.firstElementChild.textContent==='+json.dumps(name)+');return {classes:r.className,title:r.title};})()')
    def dose(name,seconds):
        c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');c.hold('#hold-pour',seconds);c.click('#transfer-dose')
    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9303/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(120):
            if c.evaluate('document.readyState==="complete"&&!!window.BarHands'):break
            time.sleep(.05)
        c.evaluate('BarAudio.setEnabled(false)');report['checks'].extend(c.evaluate(ENGINE_TEST));report['checks'].extend(c.evaluate(RULES))
        c.evaluate('const originalAdd=BarEngine.DrinkGame.prototype.add;BarEngine.DrinkGame.prototype.add=function(...args){window.auditGame=this;return originalAdd.apply(this,args);};')
        c.click('#training');c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))');c.click('[data-glass="coupe"]');c.click('#stage-next')
        dose('Vodka Verve',.2);partial=row('Vodka Verve')
        check('The real receipt never marks a small dose as finished','partial' in partial['classes'] and 'done' not in partial['classes'] and 'incompleta' in partial['title'])
        c.click('[data-bottle="Limone"]');time.sleep(.1)
        check('The doser explains the permitted citrus substitution',c.evaluate('document.getElementById("target-text").textContent.includes("Troca leve")&&!document.getElementById("target-text").textContent.includes("fora da comanda")'))
        c.hold('#hold-pour',.21);c.click('#transfer-dose');dose('Suco de limão',.21)
        check('The real HUD combines lemon juice and Limone quantities','done' in row('Suco de limão')['classes'] and c.evaluate('document.getElementById("target-text").textContent.includes("já adicionada")'))
        start=c.point('#bottle-rest');end=c.point('#jigger-touch');c.mouse('mousePressed',start,button='left',clickCount=1)
        for i in range(1,10):c.mouse('mouseMoved',{k:start[k]+(end[k]-start[k])*i/9 for k in ['x','y']},button='left',buttons=1)
        time.sleep(.12);c.click('#help');held=c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')
        c.mouse('mouseMoved',end,button='left',buttons=1);time.sleep(.18)
        check('Opening help cancels a held bottle and stops its liquid',not c.evaluate('document.body.classList.contains("hands-dragging")') and held==c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))'))
        c.mouse('mouseReleased',end,button='left',clickCount=1);c.click('#close-info')
        c.evaluate('window.auditFrames=0;const tick=BarGlassware.tick;BarGlassware.tick=function(...args){auditFrames++;return tick.apply(this,args)};window.auditRequests=0;const raf=requestAnimationFrame;window.requestAnimationFrame=function(fn){auditRequests++;return raf(fn);};')
        time.sleep(.08);c.evaluate('dispatchEvent(new PageTransitionEvent("pagehide",{persisted:true}));');frames=c.evaluate('auditFrames');time.sleep(.1)
        check('Leaving the page stops its animation loop',c.evaluate('auditFrames')==frames)
        check('Restoring a cached page restarts exactly one loop',c.evaluate('(()=>{const before=auditRequests;dispatchEvent(new PageTransitionEvent("pageshow",{persisted:true}));dispatchEvent(new PageTransitionEvent("pageshow",{persisted:true}));return auditRequests-before===1;})()'))
        time.sleep(.15);check('Animation continues after page restoration',c.evaluate('auditFrames')>frames)
        c.click('#empty-dose');c.click('#stage-next');c.click('#prep-ice');before=c.evaluate('auditGame.total');c.hold('#hold-mix',.3)
        check('Open shaking visibly updates the actual mixture volume',c.evaluate('auditGame.total')<before and abs(c.evaluate('auditGame.total')-c.evaluate('Number(document.getElementById("mixture-total").textContent.replace(" ml","").replace(",","."))'))<.25)
        c.click('#finish-mix');c.evaluate('document.querySelector(".button-fallback").open=false');before=c.evaluate('({stage:auditGame.stage,tool:auditGame.tool,time:auditGame.mixTime,total:auditGame.total})')
        drag(c,'[data-prop="ice"]','#glass-object')
        check('Dragging service ice keeps the active utensil, stage and progress',c.evaluate('({stage:auditGame.stage,tool:auditGame.tool,time:auditGame.mixTime,total:auditGame.total})')==before and c.evaluate('auditGame.glassIce'))
        c.click('#strain-double');before=c.evaluate('({stage:auditGame.stage,tool:auditGame.tool,time:auditGame.mixTime,total:auditGame.total})');c.click('#service-ice')
        check('Adding ice after straining does not restart the finished cocktail',c.evaluate('({stage:auditGame.stage,tool:auditGame.tool,time:auditGame.mixTime,total:auditGame.total})')==before and before['stage']=='finish')
        c.click('#stage-next');c.click('#retry-drink')
        for width,height in [(1280,720),(390,844),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700)
            for index in range(28):
                c.evaluate(f'document.getElementById("recipe-picker").value="{index}";document.getElementById("recipe-picker").dispatchEvent(new Event("change"));')
                check(f'{width}px / recipe {index+1} fits the persistent receipt',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.getElementById("stage-next").getBoundingClientRect().bottom<=innerHeight+1&&document.getElementById("recipe-ingredients").checkVisibility()'))
            c.screenshot(f'reliability-receipt-{width}.png')
        check('No runtime errors after invalid and interrupted actions',not c.exceptions);report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['exceptions']=c.exceptions;c.screenshot('reliability-failure.png')
        raise
    finally:
        (OUT/'reliability-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')}),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)

if __name__=='__main__':main()
