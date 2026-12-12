"""Adaptive two-order tutorial: all recipes, real gestures, glow, clock and opt-out."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag

RULES=r'''(()=>{
 const checks=[],check=(n,v)=>{if(!v)throw Error(n);checks.push(n);};
 for(const recipe of BAR_RECIPES){
   const g=new BarEngine.DrinkGame(recipe),c={enabled:true,mode:'shift',night:{status:'serving',current:{position:0}},game:g,selected:null,jigger:0,jiggerSize:60,jiggerAmounts:{},hands:{}},trace=[];
   let complete=false;
   for(let i=0;i<150;i++){
     const before=JSON.stringify(g),p=BarTutorial.plan(c);if(before!==JSON.stringify(g))throw Error('The guide performed an action itself');
     if(!p)throw Error(recipe.name+' / missing guide');trace.push(p.key);
     const key=p.key;
     if(key==='serve'){complete=true;break;}
     if(key==='glass')g.glass=g.spec.glass;
     else if(key==='chill')g.chill();
     else if(key==='salt')g.addGarnish('salt');
     else if(key==='service-ice')g.addServingIce(g.spec.largeIce);
     else if(key==='start')g.start();
     else if(key==='lime'){g.selectTool('glass');g.add('Limão',1);}
     else if(key==='sugar'){g.selectTool('glass');g.add(BarEngine.SUGAR,1);}
     else if(key==='muddle'){c.hands.muddlerPlaced=true;g.muddle();}
     else if(key.startsWith('bottle-'))c.selected=key.slice(7);
     else if(key.startsWith('pour-')){
       if(g.unit(key.slice(5))!=='ml')throw Error('A non-ml ingredient was sent to the jigger');
       const name=key.slice(5),s=g.ingredientStatus(name,g.vessel(g.spec.method).amounts),q=Math.min(c.jiggerSize,s.target-s.actual);
       c.jigger=q;c.jiggerAmounts={[c.selected]:q};
     }
     else if(key.startsWith('transfer-')){
       g.selectTool(g.spec.method);for(const [name,q]of Object.entries(c.jiggerAmounts))g.add(name,q);c.jigger=0;c.jiggerAmounts={};
     }
     else if(key.startsWith('fill-')){g.selectTool('glass');g.add(key.slice(5),g.fillTarget-g.total);}
     else if(key.startsWith('dash-')){g.selectTool(g.spec.method);g.add(key.slice(5),1);}
     else if(key==='prep-ice'||key==='second-ice'){g.selectTool(g.spec.method);g.addPrepIce();}
     else if(key.startsWith('open-'))g.closed=false;
     else if(key==='close'||key==='close-mix')g.closed=true;
     else if(key==='begin-mix')g.beginMix();
     else if(key==='spoon'){c.hands.spoonPlaced=true;g.selectTool(g.spec.method);g.beginStir();}
     else if(['shake','dry-shake','stir'].includes(key)){
       const dry=g.dryPhase;for(let n=0;n<400&&(dry?g.dryPhase:!g.ready);n++)g.tick(.1);
       if(g.tool==='glass'&&g.ready)g.finishMix();
     }
     else if(key==='strainer'){if(['measure','mix'].includes(g.stage))g.finishMix();c.hands.strainerPlaced=true;}
     else if(key==='sieve')c.hands.sievePlaced=true;
     else if(key==='strain')g.strain(g.requiredStrainer==='double'?'double':'single');
     else if(key.startsWith('garnish-'))g.addGarnish(key.slice(8));
     else throw Error(recipe.name+' / unexpected '+key+' / '+trace.join(' > '));
   }
   check(recipe.name+' / the guide reaches service with a perfect real recipe',complete&&g.evaluate().score===100);
   c.night.current.position=1;check(recipe.name+' / the second order is guided',BarTutorial.plan(c)?.lesson===2);
   c.night.current.position=2;check(recipe.name+' / the third order is free',BarTutorial.plan(c)===null);
 }
 const g=new BarEngine.DrinkGame(BAR_RECIPES[0]),c={enabled:true,mode:'training',night:{status:'serving',current:{position:0}},game:g};
 check('Practice is not changed by the tutorial',BarTutorial.plan(c)===null);
 c.mode='shift';c.enabled=false;check('Disabling the guide leaves the game free',BarTutorial.plan(c)===null);
 c.enabled=true;c.night.status='resolved';check('The result does not retain highlights',BarTutorial.plan(c)===null);
 c.night.status='serving';g.glass=g.spec.glass;g.start();c.jigger=10;c.jiggerAmounts={'Gin Verve':10};c.jiggerSize=60;
 check('An incorrect bottle is guided to discard without changing the dose',BarTutorial.plan(c).key==='discard'&&c.jigger===10);
 g.add('Vodka Verve',45);c.jiggerAmounts={'Vodka Verve':10};
 check('A redundant dose is discarded instead of overfilling a completed measure',BarTutorial.plan(c).key==='extra-dose');
 return checks;
})()'''

def main():
    profile=(OUT/('tutorial-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9307','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(name,ok):
        if not ok:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    def step(expected):
        for _ in range(35):
            if c.evaluate('document.getElementById("feedback").dataset.guideStep')==expected:return
            time.sleep(.05)
        raise AssertionError('Expected guide '+expected+', got '+str(c.evaluate('document.getElementById("feedback").dataset.guideStep')))
    def glow(selector):return c.evaluate('document.querySelector('+json.dumps(selector)+').classList.contains("tutorial-glow")')
    def fill_dose(ml):
        # Watch the real jigger like a player; headless drawing can vary frame timing.
        point=c.point('#hold-pour');c.mouse('mousePressed',point,button='left',clickCount=1)
        try:
            deadline=time.monotonic()+8
            while time.monotonic()<deadline:
                if c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')>=ml-.3:return
                time.sleep(.02)
            raise AssertionError('The real jigger did not reach '+str(ml)+' ml')
        finally:c.mouse('mouseReleased',point,button='left',clickCount=1)
    def ready():
        for _ in range(120):
            if c.evaluate('document.readyState==="complete"&&!!document.getElementById("tutorial-skip")'):return
            time.sleep(.05)
        raise AssertionError('Tutorial failed to load')
    def empty_order():
        c.click('[data-dialogue-choice="accept"]');c.click('[data-glass="low"]')
        for _ in range(7):
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='finish':break
            c.click('#stage-next')
        c.click('#stage-next')
    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9307/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable');c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False);c.call('Page.navigate',url=(ROOT/'index.html').as_uri());ready();c.evaluate('BarAudio.setEnabled(false)')
        report['checks'].extend(c.evaluate(RULES));step('greeting-accept')
        check('The first order starts with a glowing acceptance choice',glow('[data-dialogue-choice="accept"]'))
        check('The expected response has a subtle built-in highlight',c.evaluate('getComputedStyle(document.querySelector(".tutorial-control")).boxShadow.includes("inset")'))
        c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
        check('Reduced motion keeps the glow without pulsing',c.evaluate('getComputedStyle(document.querySelector(".tutorial-glow")).animationName==="none"'))
        c.call('Emulation.setEmulatedMedia',features=[]);c.click('[data-dialogue-choice="accept"]');step('glass')
        check('The requested glass and its destination glow',glow('[data-glass="coupe"]') and glow('#glass-object'))
        check('The glass contour uses the artwork alpha instead of a rectangle',c.evaluate('(()=>{const item=document.querySelector("[data-glass=coupe]"),art=item.querySelector(".tutorial-object");return getComputedStyle(item).boxShadow==="none"&&getComputedStyle(item).outlineStyle==="none"&&getComputedStyle(art).filter.includes("tutorial-object-edge");})()'))
        check('Only the object to pick twinkles',c.evaluate('document.querySelectorAll(".tutorial-primary").length===1&&document.querySelector("[data-glass=coupe] .tutorial-primary")!==null&&getComputedStyle(document.querySelector(".tutorial-primary")).animationName==="tutorial-object-twinkle"'))
        c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
        check('Reduced motion keeps the contour and hides sparkles',c.evaluate('getComputedStyle(document.querySelector(".tutorial-primary")).animationName==="none"&&getComputedStyle(document.querySelector(".tutorial-sparkles")).display==="none"&&getComputedStyle(document.querySelector(".tutorial-primary")).filter.includes("tutorial-object-edge")'))
        c.call('Emulation.setEmulatedMedia',features=[])
        frozen=c.evaluate('document.getElementById("patience-fill").style.width');time.sleep(.35)
        check('Guided orders pause patience but stay playable',c.evaluate('document.getElementById("patience-time").textContent==="Sem pressa"&&document.getElementById("patience-fill").style.width')==frozen)
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        for width,height in [(1280,720),(390,844),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.12)
            check(f'{width}px / tutorial fits with the real bar',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1&&document.getElementById("stage-next").getBoundingClientRect().bottom<=innerHeight'))
            c.screenshot(f'tutorial-opening-{width}.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.click('[data-glass="coupe"]');step('chill');drag(c,'#glass-object','[data-prop="ice"]');step('start');c.click('#stage-next')
        for name,ml in [('Vodka Verve',45),('Xarope de Cranberry',15),('Suco de limão',10),('Licor de laranja',20)]:
            step('bottle-'+name);check(name+' / the next bottle glows',glow('[data-bottle='+json.dumps(name,ensure_ascii=False)+']'))
            c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');step('pour-'+name);fill_dose(ml);step('transfer-'+name)
            check(name+' / the jigger and correct utensil glow',glow('#jigger-touch') and glow('#tool-object'));c.click('#transfer-dose')
        step('prep-ice');drag(c,'[data-prop="ice"]','#tool-object');step('close');drag(c,'#lid-object','#tool-object');step('begin-mix');c.click('#stage-next');step('shake')
        c.screenshot('tutorial-shake.png');c.hold('#hold-mix',12.3);step('open-strain');drag(c,'#lid-object','#feedback');step('strainer')
        check('Opening the real lid preserves the straining lesson',glow('[data-prop="strainer"]'))
        drag(c,'[data-prop="strainer"]','#tool-object');step('sieve');drag(c,'[data-prop="sieve"]','#glass-object');step('strain')
        check('The action names the actual double straining',c.evaluate('document.getElementById("stage-next").textContent.includes("strainer e peneira")'))
        c.screenshot('tutorial-strain.png');c.click('#stage-next');step('garnish-orange-peel')
        check('The requested garnish glows at the end',glow('[data-garnish="orange-peel"]'))
        c.click('[data-garnish="orange-peel"]');step('serve');check('The prepared drink and serving area glow',glow('#glass-object') and glow('#serve-zone'));c.click('#stage-next');time.sleep(.12)
        check('A fully guided real cocktail still scores 100',c.evaluate('document.querySelector(".result-score").firstChild.textContent==="100"'))
        check('Serving clears all tutorial glows',c.evaluate('document.querySelectorAll(".tutorial-glow").length===0'))
        c.click('#next-drink');step('greeting-accept');check('The second customer gets lesson two',c.evaluate('document.querySelector(".feedback-icon").textContent==="2/2"'))
        empty_order();check('Guidance still permits mistakes and a zero-score delivery',c.evaluate('document.querySelector(".result-score").firstChild.textContent==="0"&&document.querySelector(".tip-award strong").textContent==="Sem gorjeta"'))
        c.click('#next-drink');c.click('[data-dialogue-choice="accept"]');time.sleep(.15)
        check('The third customer has no guidance or glow',c.evaluate('document.querySelector(".layout").dataset.tutorial==="off"&&document.querySelectorAll(".tutorial-glow").length===0&&document.getElementById("tutorial-skip").hidden'))
        before=c.evaluate('document.getElementById("patience-fill").style.width');time.sleep(.4)
        check('The normal timer returns from customer three',c.evaluate('document.getElementById("patience-fill").style.width')!=before)
        c.click('#pause');c.click('#restart-night');step('greeting-accept');c.click('#tutorial-skip');time.sleep(.1)
        check('Skipping immediately releases all guidance',c.evaluate('localStorage.getItem(BarTutorial.KEY)==="false"&&document.querySelectorAll(".tutorial-glow").length===0'))
        c.call('Page.reload');ready();check('The skip choice survives a reload',c.evaluate('document.getElementById("tutorial-skip").hidden&&document.querySelector(".layout").dataset.tutorial==="off"'))
        c.click('#help');c.click('#tutorial-toggle');step('greeting-accept');check('The guide can be re-enabled in help',c.evaluate('localStorage.getItem(BarTutorial.KEY)==="true"'))
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri()+'?cliente=ramon');ready();c.evaluate('BarAudio.setEnabled(false)');c.click('[data-dialogue-choice="accept"]');c.click('[data-glass="low"]');step('service-ice')
        drag(c,'[data-prop="big-ice"]','#glass-object');step('start');c.click('#stage-next')
        for name,ml in [('Whisky Verve',60),('Xarope simples',10)]:
            step('bottle-'+name);c.click('[data-bottle='+json.dumps(name)+']');fill_dose(ml)
            destination='#tool-object' if c.evaluate('document.querySelector(".layout").dataset.tool')=='mixing' else '#mixing-rest'
            c.click(destination)
        step('bottle-Bitter');c.click('[data-bottle="Bitter"]');step('dash-Bitter')
        check('Bitters are guided directly to the vessel instead of the jigger',glow('#tool-object') and not glow('#jigger-touch'))
        for _ in range(4):c.click('#add-dash')
        step('prep-ice');drag(c,'[data-prop="ice"]','#tool-object');step('begin-mix');c.click('#stage-next');step('spoon')
        check('A mixing-glass recipe highlights the bailarina',glow('[data-prop="spoon"]') and glow('#tool-object'))
        drag(c,'[data-prop="spoon"]','#tool-object');step('stir');c.screenshot('tutorial-stir.png');c.hold('#hold-mix',15.3);step('strainer');drag(c,'[data-prop="strainer"]','#tool-object');step('strain')
        check('Mixing glass guidance correctly omits the fine sieve',not glow('[data-prop="sieve"]') and not c.evaluate('document.getElementById("stage-next").textContent.includes("peneira")'))
        c.click('#stage-next');step('garnish-orange-peel');c.click('[data-garnish="orange-peel"]');step('garnish-cherry');c.click('[data-garnish="cherry"]');step('serve');c.click('#stage-next')
        check('Guidance preserves Ramon whisky order and the 100-point result',c.evaluate('document.querySelector(".result-score").firstChild.textContent==="100"&&document.querySelector(".reaction-speech blockquote").textContent.includes("Chopp Patanegra")'))
        # Select a valid dry-shake recipe for the second lesson instead of relying on a random draw.
        c.evaluate('(()=>{const p=BarCustomers.NightShift.prototype,original=p.next;p.next=function(...args){p.next=original;const next=original.apply(this,args);if(next){next.recipeIndex=BAR_RECIPES.findIndex(r=>r.name==="Mar-íntimo");next.recipe=BAR_RECIPES[next.recipeIndex];}return next;};})()')
        c.click('#next-drink');c.click('[data-dialogue-choice="accept"]');c.click('[data-glass="coupe"]');c.click('#stage-next')
        for name,ml in [('Pre-batch — Mar-íntimo',50),('Xarope de Cranberry',20),('Limone',10),('Albumina',20)]:
            step('bottle-'+name);c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');fill_dose(ml);c.click('#transfer-dose')
        step('close');check('A dry shake starts without highlighting ice',not glow('[data-prop="ice"]'))
        drag(c,'#lid-object','#tool-object');step('begin-mix');c.click('#stage-next');step('dry-shake');c.hold('#hold-mix',8.3);step('open-second');drag(c,'#lid-object','#feedback');step('second-ice');drag(c,'[data-prop="ice"]','#tool-object');step('close-mix');drag(c,'#lid-object','#tool-object');step('shake')
        check('Physical lid and ice actions preserve the second shake',c.evaluate('document.querySelector(".layout").dataset.stage==="mix"'))
        c.hold('#hold-mix',8.3);step('open-strain');drag(c,'#lid-object','#feedback');step('strainer');drag(c,'[data-prop="strainer"]','#tool-object');step('sieve');drag(c,'[data-prop="sieve"]','#glass-object');step('strain');c.click('#stage-next')
        for garnish in ['bitter-drop','orange-aroma']:step('garnish-'+garnish);c.click('[data-garnish='+json.dumps(garnish)+']')
        step('serve');c.click('#stage-next');check('A complete guided dry shake scores 100 with both garnishes',c.evaluate('document.querySelector(".result-score").firstChild.textContent==="100"'))
        check('The tutorial has no runtime exceptions',not c.exceptions);report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['exceptions']=c.exceptions;report['hint']=c.evaluate('document.getElementById("feedback-text").textContent');c.screenshot('tutorial-failure.png')
        raise
    finally:
        (OUT/'tutorial-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')}),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)

if __name__=='__main__':main()
