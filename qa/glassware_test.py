"""Glass materials, ice batches, moving liquid and serving art in a real browser."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT, ENGINE_TEST
from hands_test import drag


def main():
    profile=(OUT/('glassware-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9263','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={}
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name);print(name,flush=True)
    def reset(glass):
        c.click('#restart')
        if c.evaluate('document.getElementById("info-dialog").open'):c.click('#confirm-reset')
        c.click('[data-glass='+json.dumps(glass)+']');c.click('#stage-next')
    def count():return c.evaluate('document.querySelectorAll("#glass-object .ice-piece").length')
    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9263/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(120):
            if c.evaluate('document.readyState==="complete"&&!!window.BarGlassware&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        check('The original 28 recipes retain their complete scoring rules',len(c.evaluate(ENGINE_TEST))>130)
        for glass in ['low','coupe','high','balloon','aperol','mug']:
            reset(glass)
            check(glass+' / empty glass has no visible liquid',c.evaluate('getComputedStyle(document.querySelector("#glass-object .glass-liquid")).opacity')=='0')
            c.click('#service-ice')
            check(glass+' / ordinary ice is a batch of individually drawn cubes',count()>=4)
            check(glass+' / every cube is clipped to the glass interior',c.evaluate('[...document.querySelectorAll("#glass-object .ice-piece")].every(p=>p.closest(".glass-interior").hasAttribute("clip-path"))'))
            c.click('#large-ice')
            check(glass+' / choosing a large cube produces exactly one large cube',count()==1)
            c.click('#service-ice')
            check(glass+' / regular cubes can replace the large cube',count()>=4)
            c.click('#chill-glass')
            check(glass+' / chilling adds surface condensation',c.evaluate('document.querySelectorAll("#glass-object .glass-condensation ellipse").length')>8)
        reset('high')
        a=c.point('[data-prop="ice"]');b=c.point('#glass-object')
        c.mouse('mousePressed',a,button='left',clickCount=1)
        c.mouse('mouseMoved',{'x':a['x']+(b['x']-a['x'])*.5,'y':a['y']+(b['y']-a['y'])*.5},button='left',buttons=1)
        check('The hand carries a scoop with several photographic PNG cubes',c.evaluate('document.querySelectorAll(".hand-ghost.ice image.ice-cube").length===4&&[...document.querySelectorAll(".hand-ghost.ice image.ice-cube")].every(e=>e.getAttribute("href").endsWith(".png"))'))
        c.mouse('mouseMoved',b,button='left',buttons=1);c.mouse('mouseReleased',b,button='left',clickCount=1)
        check('Dropping ice animates several cubes rather than a single block',c.evaluate('document.querySelectorAll(".ice-flight").length')>=4)
        for _ in range(35):
            if c.evaluate('document.querySelectorAll(".ice-flight").length')==0:break
            time.sleep(.05)
        check('The falling cubes clean up after settling',c.evaluate('document.querySelectorAll(".ice-flight").length')==0)
        drag(c,'[data-prop="ice"]','#glass-object')
        check('A real ice drag puts multiple cubes into the serving glass',count()==8)
        c.click('[data-bottle="Vodka Verve"]');c.hold('#hold-pour',.5);c.click('#transfer-dose')
        while c.evaluate('document.querySelector(".layout").dataset.stage')!='finish':c.click('#stage-next')
        before=c.evaluate('document.querySelector("#glass-object .fluid-stop.color").getAttribute("stop-color")')
        check('Transferred liquid appears inside the chosen glass',float(c.evaluate('getComputedStyle(document.querySelector("#glass-object .glass-liquid")).opacity'))>0)
        check('Ice remains visible during finalization',count()==8)
        c.click('[data-garnish="orange"]')
        check('Garnish remains attached to the more realistic glass',c.evaluate('!!document.querySelector("#glass-object [data-glass-garnish=orange]")'))
        c.click('#stage-next')
        check('The served drink preserves the glass, all cubes and garnish',c.evaluate('document.querySelectorAll(".served-drink .ice-piece").length===8&&!!document.querySelector(".served-drink [data-glass-garnish=orange]")'))
        c.click('#retry-drink')
        c.evaluate('document.getElementById("recipe-picker").value=String(BAR_RECIPES.findIndex(r=>r.ing.some(i=>i[0]==="Água com gás"&&i[1]===null)));document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass="high"]');c.click('[data-tool="glass"]');c.click('#stage-next')
        c.click('[data-bottle="Água com gás"]')
        y0=c.evaluate('Number(document.querySelector("#glass-object .glass-liquid").getAttribute("y"))')
        p=c.point('#hold-pour');c.mouse('mousePressed',p,button='left',clickCount=1);time.sleep(.5)
        y1=c.evaluate('Number(document.querySelector("#glass-object .glass-liquid").getAttribute("y"))')
        check('The liquid surface rises continuously while serving',y1<y0)
        check('Pouring produces surface movement',c.evaluate('document.querySelector("#glass-object .glassware").classList.contains("fluid-active")'))
        c.mouse('mouseReleased',p,button='left',clickCount=1);time.sleep(.2)
        check('The surface settles when the pour stops',not c.evaluate('document.querySelector("#glass-object .glassware").classList.contains("fluid-active")'))
        check('Carbonated ingredients create visible fine bubbles',c.evaluate('getComputedStyle(document.querySelector("#glass-object .carbonation")).opacity')=='1')
        check('Fluids use the actual ingredients rather than the order name',c.evaluate('BarGlassware.fluid({"Vodka Verve":45}).color!==BarGlassware.fluid({"Xarope de Cranberry":45}).color'))
        c.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        time.sleep(.15);c.screenshot('glassware-mobile.png')
        check('The richer glass and fluids preserve the mobile layout',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.querySelector(".bar-panel").getBoundingClientRect().bottom<=innerHeight+1'))
        c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
        c.click('#service-ice');time.sleep(.1)
        check('Reduced motion retains the complete ice batch without falling animations',count()==8 and c.evaluate('document.querySelectorAll(".ice-flight").length')==0)
        check('No runtime errors while pouring, moving ice and serving',not c.exceptions)
        c.call('Emulation.setDeviceMetricsOverride',width=1440,height=1050,deviceScaleFactor=1,mobile=False)
        c.evaluate('''(()=>{const cards=[['low','Baixo · seis cubos',{'Whisky Verve':50,'Xarope simples':10}],['coupe','Coupe · cosmopolitan',{'Vodka Verve':45,'Xarope de Cranberry':15,'Suco de limão':15}],['high','Longo · gelo e gás',{'Gin Verve':50,'Tônica St. Pierre':150}],['balloon','Taça bojuda · manga',{'Concentrado de Manga':60,'Rum Verve':50}],['aperol','Aperol · nove cubos',{'Preshh — Aperol Spritz':180,'Água com gás':50}],['mug','Caneca · gengibre',{'Vodka Verve':50,'Xarope gengibre':35}]];const p=document.createElement('div');p.id='glassware-contact-sheet';p.style.cssText='position:absolute;inset:0 0 auto;min-height:100vh;background:radial-gradient(ellipse at 50% 20%,#344237,#111e18 70%);z-index:1000;padding:40px;color:#eee4c8';p.innerHTML='<h1 style="font:36px Georgia;margin:0 0 24px">Cristalaria · gelo · líquidos</h1><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:22px">'+cards.map(([type,name,amounts])=>'<figure style="margin:0;text-align:center;padding:10px;border:1px solid #ffffff13;border-radius:12px;background:linear-gradient(135deg,#ffffff03,#00000019)"><div style="height:370px">'+BarGlassware.render(type,{filled:true,total:Object.values(amounts).reduce((a,b)=>a+b,0),capacity:BarEngine.GLASSES.find(g=>g.id===type).capacity,ice:type!=='coupe',chilled:true,amounts})+'</div><figcaption style="font:18px Georgia">'+name+'</figcaption></figure>').join('')+'</div>';document.body.append(p);p.querySelectorAll('svg').forEach(s=>Object.assign(s.style,{height:'100%',width:'100%',overflow:'visible'}));})()''')
        check('The visual review sheet retains the real liquid materials',c.evaluate('[...document.querySelectorAll("#glassware-contact-sheet .glass-liquid")].every(e=>Number(getComputedStyle(e).opacity)>0)'))
        c.screenshot('glassware-materials.png');report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['exceptions']=c.exceptions;c.screenshot('glassware-failure.png')
        raise
    finally:
        report['checks']=checks
        (OUT/'glassware-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)


if __name__=='__main__':main()
