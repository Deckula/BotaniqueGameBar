"""Caipirinha recipe, preparation order and real sugar/dosing/stirring gestures."""
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag


RULES = r'''(()=>{
 const {DrinkGame,SUGAR,spec}=BarEngine,r=BAR_RECIPES.find(r=>r.name==='Caipirinha'),checks=[];
 const check=(name,value)=>{if(!value)throw Error(name);checks.push(name);};
 const base=(sugar=3)=>{const g=new DrinkGame(r);g.glass='low';g.start();g.add('Limão',1);if(sugar)g.add(SUGAR,sugar);g.add('Xarope simples',20);return g;};
 const muddle=g=>{for(let i=0;i<6;i++)g.muddle();};
 const finish=g=>{g.beginMix();for(let i=0;i<100&&!g.ready;i++)g.tick(.1);g.finishMix();return g.evaluate();};
 const correct=base();muddle(correct);correct.addServingIce();correct.add('Cachaça Giuseppe',50);
 const result=finish(correct);
 check('Caipirinha starts in the serving glass',new DrinkGame(r).tool==='glass');
 check('Three bar-spoons are counted without conversion to milliliters',spec(r).sugarTarget===3&&correct.unit(SUGAR)==='bailarina'&&correct.total===70);
 check('Stirring in the glass takes three seconds without a dry shake',!spec(r).dry&&spec(r).seconds===3&&correct.dryTime===0);
 check('Correct recipe and sequence receive full marks',result.score===100&&result.mistakes.length===0);
 check('The result spells out three bar-spoons of white crystal sugar',result.details.find(d=>d.name===SUGAR).actual==='3 bailarinas');
 for(const amount of [0,2,4]){
  const g=base(amount);muddle(g);g.addServingIce();g.add('Cachaça Giuseppe',50);
  const v=finish(g);check('Incorrect sugar quantity '+amount+' is evaluated',v.score<100&&!v.details.find(d=>d.name===SUGAR).ok);
 }
 const earlyIce=base();earlyIce.addServingIce();muddle(earlyIce);earlyIce.add('Cachaça Giuseppe',50);
 check('Ice before muddling is recorded',finish(earlyIce).score<100&&earlyIce.mistakes.has('caipirinha-order')&&earlyIce.mistakes.has('muddle-order'));
 const earlySpirit=base();muddle(earlySpirit);earlySpirit.add('Cachaça Giuseppe',50);earlySpirit.addServingIce();
 check('Cachaça before ice is recorded',finish(earlySpirit).score<100&&earlySpirit.mistakes.has('caipirinha-order'));
 const lateSugar=base(2);muddle(lateSugar);lateSugar.add(SUGAR,1);lateSugar.addServingIce();lateSugar.add('Cachaça Giuseppe',50);
 check('Sugar added after muddling cannot repair the preparation order',finish(lateSugar).score<100&&lateSugar.mistakes.has('caipirinha-order'));
 const noStir=base();muddle(noStir);noStir.addServingIce();noStir.add('Cachaça Giuseppe',50);noStir.beginMix();noStir.finishMix();
 check('The final stir is required',noStir.evaluate().checks.some(([ok,name])=>!ok&&name==='Tempo de preparo completo'));
 return checks;
})()'''


def main():
    profile=(OUT/('caipirinha-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe',
        '--headless=new','--no-sandbox','--disable-gpu','--no-first-run',
        '--disable-background-networking','--remote-debugging-port=9283',
        '--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None
    report={'checks':[]}
    def check(name,value):
        if not value:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    def dose(name,amount):
        c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']')
        a=c.point('#bottle-rest');b=c.point('#jigger-touch')
        c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(1,17):
            c.mouse('mouseMoved',{k:a[k]+(b[k]-a[k])*i/16 for k in ['x','y']},button='left',buttons=1)
            time.sleep(.012)
        end=time.monotonic()+5
        while time.monotonic()<end:
            if c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')>=amount-.3:break
            time.sleep(.025)
        c.mouse('mouseReleased',b,button='left',clickCount=1)
        time.sleep(.25)
        drag(c,'#jigger-touch','#glass-object')
    try:
        for _ in range(70):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9283/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        report['checks'].extend(c.evaluate(RULES))
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="5";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-tab=glasses]');drag(c,'[data-glass=low]','#glass-object')
        check('Placing the glass starts caipirinha preparation directly in it',c.evaluate('document.querySelector(".layout").dataset.tool==="glass"&&document.querySelector(".layout").dataset.stage==="measure"'))
        check('Dry sugar is an actual tray utensil rather than a liquid bottle',c.evaluate('!document.querySelector("[data-prop=sugar]").hidden&&![...document.querySelectorAll("[data-bottle]")].some(b=>b.dataset.bottle==="Açúcar cristal branco")'))
        check('An empty glass starts without lime pieces',c.evaluate('document.querySelectorAll("#glass-object .lime-piece").length===0'))
        check('Lime juice alone never creates solid lime pieces',c.evaluate('(()=>{const p=document.createElement("div");p.innerHTML=BarGlassware.render("low",{filled:true,total:20,amounts:{"Suco de limão":20}});return !p.querySelector(".lime-piece");})()'))
        for width in [390,320]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=844,deviceScaleFactor=1,mobile=True)
            check('The seven caipirinha utensils fit at '+str(width)+' px',c.evaluate('(()=>{const p=[...document.querySelectorAll(".hands-tray [data-prop]")].filter(p=>!p.hidden);return p.length===7&&p.every(p=>{const r=p.getBoundingClientRect();return r.width>20&&r.left>=0&&r.right<=innerWidth;})&&document.documentElement.scrollWidth<=innerWidth;})()'))
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        drag(c,'[data-prop=sugar]',{'x':1250,'y':80})
        check('Dropping sugar outside the glass does not add it',c.evaluate('document.querySelector("[data-prop=sugar]").dataset.count==="0/3"'))
        drag(c,'[data-prop=lime]','#glass-object')
        check('Adding one cut lime shows six real lime pieces inside the glass',c.evaluate('document.querySelectorAll("#glass-object .lime-piece").length===6&&[...document.querySelectorAll("#glass-object .ingredient-lime-png")].every(e=>e.getAttribute("href").endsWith("garnishes/lime-wedge.png")&&!!e.closest(".glass-interior[clip-path]"))'))
        check('The lime stays in its own glass rather than appearing in other vessels',c.evaluate('!document.querySelector("#mixing-rest .lime-piece")&&!document.querySelector("#tool-object .lime-piece")'))
        fresh_lime=c.evaluate('[...document.querySelectorAll("#glass-object .lime-piece")].map(e=>e.getAttribute("transform"))')
        for _ in range(3):drag(c,'[data-prop=sugar]','#glass-object')
        check('Three sugar-spoon gestures count three measures',c.evaluate('document.querySelector("[data-prop=sugar]").dataset.count==="3/3"&&document.getElementById("mixture-list").textContent.includes("3 bailarinas")'))
        dose('Xarope simples',20)
        check('The syrup is dosed before muddling',c.evaluate('document.getElementById("hands-instruction").textContent.includes("seis")'))
        c.screenshot('caipirinha-sugar.png')
        drag(c,'[data-prop=muddler]','#glass-object')
        a=c.point('#muddler-object');c.mouse('mousePressed',a,button='left',clickCount=1)
        for _ in range(6):
            c.mouse('mouseMoved',{'x':a['x'],'y':a['y']+30},button='left',buttons=1);time.sleep(.04)
            c.mouse('mouseMoved',a,button='left',buttons=1);time.sleep(.04)
        c.mouse('mouseReleased',a,button='left',clickCount=1)
        check('Six presses finish muddling before adding ice',c.evaluate('document.getElementById("muddle").disabled&&document.getElementById("hands-instruction").textContent.includes("gelo")'))
        check('Muddling visibly compresses and repositions the lime pieces',c.evaluate('document.querySelector("#glass-object .glassware").dataset.muddles==="6"&&[...document.querySelectorAll("#glass-object .lime-pack")].every(e=>e.dataset.muddled==="true")') and c.evaluate('[...document.querySelectorAll("#glass-object .lime-piece")].map(e=>e.getAttribute("transform"))')!=fresh_lime)
        c.screenshot('caipirinha-muddled-lime.png')
        drag(c,'[data-prop=ice]','#glass-object');dose('Cachaça Giuseppe',50)
        check('Lime remains visible around the ice and liquid',c.evaluate('document.querySelectorAll("#glass-object .lime-piece").length===6&&document.querySelectorAll("#glass-object .ingredient-front .lime-piece").length===3&&!!document.querySelector("#glass-object .ice-pack")&&!document.querySelector("#glass-object [data-glass-garnish=lime-wedge]")'))
        c.screenshot('caipirinha-lime-and-ice.png')
        check('Only the 20 ml syrup and 50 ml cachaça count as liquid',c.evaluate('Math.abs(Number(document.getElementById("mixture-total").textContent.replace(" ml","").replace(",","."))-70)<2'))
        drag(c,'[data-prop=spoon]','#glass-object')
        check('The final stir uses the spoon in the serving glass',c.evaluate('document.querySelector(".layout").dataset.stage==="mix"&&!document.getElementById("spoon-object").hidden'))
        orbit=c.evaluate('(()=>{const r=document.getElementById("glass-object").getBoundingClientRect();return {x:r.x+r.width/2,y:r.top+r.height*.61,r:Math.min(62,Math.max(34,r.width*.34))};})()')
        a=c.point('#spoon-object');c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(240):
            p={'x':orbit['x']+math.cos(i*math.pi/20)*orbit['r'],'y':orbit['y']+math.sin(i*math.pi/20)*orbit['r']}
            c.mouse('mouseMoved',p,button='left',buttons=1);time.sleep(.025)
            if i%20==0 and c.evaluate('document.querySelector(".layout").dataset.stage==="finish"'):break
        c.mouse('mouseReleased',a,button='left',clickCount=1)
        check('Drawing circles completes the caipirinha without a straining step',c.evaluate('document.querySelector(".layout").dataset.stage==="finish"'))
        drag(c,'#glass-object','#serve-zone')
        check('The exact recipe with real gestures receives 100 points',c.evaluate('document.getElementById("result-dialog").open&&document.querySelector(".result-score").textContent==="100/100"'))
        check('The result shows all three spoonfuls of sugar',c.evaluate('document.querySelector(".result-table").textContent.includes("3 bailarinas")'))
        check('The delivered caipirinha still contains the lime pieces',c.evaluate('document.querySelectorAll(".served-drink .lime-piece").length===6'))
        c.screenshot('caipirinha-result.png')
        check('No JavaScript exceptions during preparation',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            try:c.screenshot('caipirinha-failure.png')
            except Exception:pass
        raise
    finally:
        (OUT/'caipirinha-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:c.call('Browser.close')
            except Exception:pass
            c.sock.close()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.terminate()
        if profile.is_relative_to(OUT.resolve()):shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False))


if __name__=='__main__':main()
