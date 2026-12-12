"""Real patience HUD, nine expression atlases, delivery reactions and protected tutorials."""
import hashlib
import json
import shutil
import struct
import subprocess
import time
import urllib.request
from browser_test import CDP,ROOT,OUT

RULES=r'''(()=>{
 const checks=[],check=(n,v)=>{if(!v)throw Error(n);checks.push(n);};
 const state=(ratio,extra={})=>BarEmotions.state({status:'serving',seconds:100,remaining:ratio*100,...extra});
 check('Patience changes through four degrees at the intended boundaries',[.9,.65,.38,.18].map(r=>state(r).key).join(',')==='calm,watchful,impatient,critical');
 check('Every waiting degree has its own expression',new Set([.9,.6,.3,.1].map(r=>state(r).expression)).size===4);
 check('The four degrees are readable without relying only on colour',new Set([.9,.6,.3,.1].map(r=>state(r).label)).size===4);
 check('Tutorial orders stay calm and full even with little model time',state(.01,{guided:true}).key==='guided'&&state(.01,{guided:true}).percent===100&&!state(.01,{guided:true}).running);
 check('Practice never shows urgency',state(.01,{mode:'training'}).key==='free'&&!state(.01,{mode:'training'}).alarm);
 check('No pressure is created before acceptance',state(.01,{status:'waiting'}).expression==='calm'&&!state(.01,{status:'waiting'}).running);
 check('Pause retains the expression while stopping urgency animations',state(.05,{paused:true}).expression==='critical'&&!state(.05,{paused:true}).alarm&&!state(.05,{paused:true}).running);
 check('Invalid remaining values cannot overflow the patience meter',state(5).percent===100&&state(-2).percent===0&&Number.isFinite(state(NaN).percent));
 check('Excellent and acceptable drinks have different smiles',state(.5,{receipt:{satisfied:true,score:100}}).expression==='delighted'&&state(.5,{receipt:{satisfied:true,score:80}}).expression==='content');
 check('A critical guest uses the real satisfaction verdict',state(.5,{receipt:{satisfied:false,score:84}}).expression==='disappointed');
 check('Timeouts do not show approval',state(0,{receipt:{satisfied:false,score:0,timeout:true}}).key==='left');
 const alerts=[],cue=BarEmotions.createCueTracker(level=>alerts.push(level)),order={};
 for(const r of [.9,.6,.3,.3,.12,.12,.05])cue.update(order,state(r));
 check('Warnings play once at each serious threshold, never every frame',alerts.join(',')==='2,3');
 const quiet=BarEmotions.createCueTracker(()=>{throw Error('An inactive clock warned');});
 quiet.update({},state(.01,{paused:true}));quiet.update({},state(.01,{guided:true}));quiet.update({},state(.01,{mode:'training'}));
 check('Pause, tutorial and practice do not emit warning cues',true);
 const n=new BarCustomers.NightShift(BAR_RECIPES,{random:()=>.99999});n.next();n.accept();n.tick(n.current.seconds*.97);
 check('Urgency remains tied to the real clock',state(n.current.remaining/n.current.seconds).alarm);
 const result=n.resolve({score:100});
 check('A late perfect drink can still satisfy the customer',result.satisfied&&result.tip>0&&BarEmotions.state({receipt:result}).expression==='delighted');
 return checks;
})()'''

def main():
    checks=[];report={};c=None
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(name);print(name,flush=True)
    manifest=json.loads((ROOT/'assets/customers/expressions/manifest.json').read_text(encoding='utf-8'))
    check('All nine named customers have expression artwork',len(manifest['assets'])==9 and len({a['id'] for a in manifest['assets']})==9)
    for entry in manifest['assets']:
        data=(ROOT/entry['file']).read_bytes();width,height,depth,colour=struct.unpack('>IIBB',data[16:26])
        check(entry['id']+' / generated atlas is transparent and has six portrait cells',colour==6 and width==height and entry['transparent_pixels']>10000 and len(entry['frames'])==6)
        check(entry['id']+' / the original likeness portrait is preserved',hashlib.sha256((ROOT/entry['reference']).read_bytes()).hexdigest()==entry['reference_sha256'])
        check(entry['id']+' / the generated PNG was copied without pixel edits',hashlib.sha256(data).hexdigest()==entry['sha256'])
    profile=(OUT/('emotions-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9309','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    def wait(expression):
        for _ in range(120):
            if c.evaluate(expression):return
            time.sleep(.05)
        raise AssertionError('Did not settle: '+expression)
    def phase(ratio,key):
        c.evaluate(f'window.testNight.current.remaining=window.testNight.current.seconds*{ratio}')
        wait('document.getElementById("customer-patience").dataset.state==='+json.dumps(key))
        time.sleep(.35)
    def empty_drink():
        accept_order()
        c.click('[data-glass="low"]')
        for _ in range(6):
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='finish':break
            c.click('#stage-next')
        c.click('#stage-next');wait('document.getElementById("result-dialog").open')
    def accept_order():
        for _ in range(6):
            if c.evaluate('document.getElementById("rpg-conversation").hidden'):return
            c.evaluate('(document.querySelector("[data-dialogue-choice=accept]")||document.querySelector("[data-dialogue-choice=kind]")||document.querySelector("[data-dialogue-choice]")).click()')
        raise AssertionError('The customer never accepted the order')
    try:
        for _ in range(80):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9309/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;localStorage.setItem("botanique-tutorial-v1","false");')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        wait('document.readyState==="complete"&&!!window.BarEmotions&&!!window.BarTutorial')
        checks.extend(c.evaluate(RULES))
        check('All nine transparent atlases decode offline',c.evaluate('(async()=>{const assets=await Promise.all(BarCustomers.PEOPLE.map(p=>BarEmotions.preload(p)));return assets.every(Boolean);})()'))
        # Capture the actual night at acceptance without adding a production debug API.
        c.evaluate('(()=>{const accept=BarCustomers.NightShift.prototype.accept;BarCustomers.NightShift.prototype.accept=function(...args){window.testNight=this;return accept.apply(this,args);};window.warnings=[];const play=BarAudio.play;BarAudio.play=(kind,options)=>{if(kind==="patience-warning")warnings.push(options.level);return play(kind,options);};})()')
        c.click('[data-dialogue-choice="accept"]')
        colours=[]
        for ratio,key in [(.9,'calm'),(.6,'watchful'),(.3,'impatient'),(.12,'critical')]:
            phase(ratio,key)
            colours.append(c.evaluate('getComputedStyle(document.getElementById("customer-patience")).getPropertyValue("--patience-color")'))
            wait('document.getElementById("customer-actor").dataset.displayExpression==='+json.dumps(key))
            check(key+' / actor and HUD portrait share the real expression',c.evaluate('document.getElementById("customer-actor").dataset.displayExpression===document.getElementById("customer-portrait").dataset.displayExpression'))
            check(key+' / the meter exposes remaining patience to assistive tools',abs(c.evaluate('Number(document.getElementById("patience-meter").getAttribute("aria-valuenow"))')-ratio*100)<=2)
            if key!='calm':check(key+' / one portrait frame is isolated from its neighbours',c.evaluate(r'(()=>{const e=document.getElementById("customer-actor"),parts=e.style.clipPath.match(/inset\(([^)]+)\)/)[1].split(" round ")[0].split(" ").map(parseFloat),top=parts[0],right=parts[1]??top,bottom=parts[2]??top,left=parts[3]??right,size=e.style.backgroundSize.split(" ").map(parseFloat);return e.clientWidth-right-left<=size[0]/3+.5&&e.clientHeight-top-bottom<=size[1]/2+.5;})()'))
            c.screenshot('emotions-'+key+'-1280.png')
        check('The four patience colours differ',len(set(colours))==4)
        check('Real transitions cue once without warning spam',c.evaluate('warnings.join(",")==="2,3"'))
        phase(.08,'critical')
        check('The last seconds pulse visibly',c.evaluate('document.getElementById("customer-patience").dataset.alarm==="true"&&getComputedStyle(document.querySelector(".patience-track")).animationName==="patience-beat"'))
        c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
        check('Reduced motion retains red urgency without pulsing',c.evaluate('getComputedStyle(document.querySelector(".patience-track")).animationName==="none"&&document.getElementById("customer-patience").dataset.state==="critical"'))
        c.call('Emulation.setEmulatedMedia',features=[])
        c.click('#pause');time.sleep(.35)
        frozen=c.evaluate('document.getElementById("patience-fill").style.width');time.sleep(.4)
        check('Pause freezes the bar and its pulse',c.evaluate('document.getElementById("patience-fill").style.width')==frozen and c.evaluate('document.getElementById("customer-patience").dataset.running==="false"&&getComputedStyle(document.querySelector(".patience-track")).animationName==="none"'))
        c.click('#resume-night')
        phase(.9,'calm')
        # The genuine prepared cocktail supplies the verdict for the reaction portrait.
        c.click('[data-glass="coupe"]');c.click('#chill-glass');c.click('#stage-next')
        for name,ml in [('Vodka Verve',45),('Xarope de Cranberry',15),('Suco de limão',10),('Licor de laranja',20)]:
            c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');c.hold('#hold-pour',ml/20);c.click('#transfer-dose')
        c.click('#stage-next');c.click('#prep-ice');c.click('#toggle-lid');c.hold('#hold-mix',12.3)
        c.click('#toggle-lid');c.click('#finish-mix');c.click('#strain-double');c.click('[data-garnish="orange-peel"]');c.click('#stage-next')
        wait('document.querySelector(".reaction-portrait")?.dataset.displayExpression==="delighted"')
        check('A real 100-point drink brings the approving expression to the result',c.evaluate('document.querySelector(".result-score").firstChild.textContent==="100"&&document.querySelector(".reaction-expression").textContent.includes("Adorou")'))
        wait('document.getElementById("customer-actor").dataset.displayExpression==="delighted"')
        check('Delivery ends urgency immediately',c.evaluate('document.getElementById("customer-patience").dataset.running==="false"&&document.getElementById("customer-patience").dataset.alarm==="false"'))
        c.screenshot('emotions-delighted.png')
        c.click('#next-drink');empty_drink()
        wait('document.querySelector(".reaction-portrait")?.dataset.displayExpression==="disappointed"')
        check('A real failed delivery changes the face and keeps the correct penalty',c.evaluate('document.querySelector(".tip-award strong").textContent==="Sem gorjeta"&&document.querySelector(".patron-reaction").dataset.mood==="disappointed"'))
        c.screenshot('emotions-disappointed.png')
        c.click('#next-drink');accept_order()
        for width,height in [(1280,720),(390,844),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700)
            phase(.12,'critical')
            check(str(width)+'px / urgency stays inside the compact customer card',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1&&document.getElementById("patience-time").getBoundingClientRect().right<=innerWidth'))
            c.screenshot('emotions-critical-'+str(width)+'.png')
        c.evaluate('testNight.current.remaining=.01')
        wait('document.querySelector(".patron-reaction")?.dataset.mood==="left"')
        wait('document.querySelector(".reaction-portrait")?.dataset.displayExpression==="disappointed"')
        check('An expired customer leaves with the disappointed portrait',c.evaluate('document.querySelector(".tip-award strong").textContent==="Sem gorjeta"'))
        # Review every expression in the offline gallery and guard against stale async portraits.
        c.call('Page.navigate',url=(ROOT/'assets/customers/expressions/index.html').as_uri())
        wait('document.querySelectorAll(".person").length===9')
        c.evaluate('document.getElementById("waiting").value=90;document.getElementById("waiting").dispatchEvent(new Event("input"))')
        wait('[...document.querySelectorAll(".person img")].every(i=>i.dataset.displayExpression==="critical"&&i.complete&&i.naturalWidth>0)')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=1180,deviceScaleFactor=1,mobile=False)
        c.screenshot('emotions-gallery-critical.png')
        c.click('[data-result="excellent"]')
        wait('[...document.querySelectorAll(".person img")].every(i=>i.dataset.displayExpression==="delighted")')
        c.screenshot('emotions-gallery-delighted.png')
        c.click('[data-result="good"]')
        wait('[...document.querySelectorAll(".person img")].every(i=>i.dataset.displayExpression==="content")')
        check('All nine portraits have a separate polite smile',c.evaluate('document.querySelectorAll(".person img[data-display-expression=content]").length===9'))
        check('The named Camila remains unique',c.evaluate('[...document.querySelectorAll(".person h2")].filter(e=>e.textContent==="Camila").length===1'))
        check('Rapid character changes cannot restore an old portrait asynchronously',c.evaluate('(async()=>{const e=document.createElement("img"),a={id:"ramon",image:"assets/customers/ramon-v2.png"},b={id:"deivid",image:"assets/customers/deivid.png"};e.style.cssText="position:fixed;top:-200px;width:80px;height:120px";document.body.append(e);BarEmotions.paint(e,a,"critical");BarEmotions.paint(e,b,"content");BarEmotions.paint(e,a,"calm");await Promise.all([BarEmotions.preload(a),BarEmotions.preload(b)]);await new Promise(r=>requestAnimationFrame(r));const ok=e.dataset.person==="ramon"&&e.getAttribute("src")===a.image&&e.dataset.displayExpression==="calm";e.remove();return ok;})()'))
        c.call('Page.addScriptToEvaluateOnNewDocument',source='(()=>{const original=CSS.supports;CSS.supports=(...args)=>args[0]==="object-view-box"?false:original.apply(CSS,args);})()')
        c.call('Page.navigate',url=(ROOT/'assets/customers/expressions/index.html').as_uri())
        wait('document.querySelectorAll(".person").length===9')
        c.click('[data-result="excellent"]')
        wait('[...document.querySelectorAll(".person img")].every(i=>i.dataset.displayExpression==="delighted")')
        check('Portraits work without experimental native image cropping',c.evaluate('!CSS.supports("object-view-box","inset(0%)")&&[...document.querySelectorAll(".person img")].every(i=>i.style.backgroundImage.includes("expressions/")&&i.style.objectPosition==="9999px 9999px")'))
        c.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        time.sleep(.35)
        check('Fallback portrait cropping follows responsive resizing',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll(".person img")].every(i=>parseFloat(i.style.backgroundSize)>0)'))
        c.screenshot('emotions-gallery-fallback-390.png')
        check('No runtime errors while changing moods and serving',not c.exceptions)
        report={'passed':True,'checks':checks}
    except Exception as error:
        report={'passed':False,'checks':checks,'error':str(error),'exceptions':c.exceptions if c else []}
        if c:
            try:c.screenshot('emotions-failure.png')
            except Exception:pass
    finally:
        (OUT/'emotions-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:c.sock.close()
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill()
        if profile.is_relative_to(OUT.resolve()):shutil.rmtree(profile,ignore_errors=True)
    print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')}),flush=True)
    if not report.get('passed'):raise SystemExit(1)

if __name__=='__main__':main()
