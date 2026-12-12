"""PNG alpha, registered glass layers, real garnishes and direct pre-batch service."""
import hashlib
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag


RULES=r'''(()=>{
 const before=JSON.stringify(BAR_RECIPES),checks=[],{DrinkGame,spec}=BarEngine;
 function check(name,value){if(!value)throw Error(name);checks.push(name);}
 const ready=BAR_RECIPES.filter(r=>spec(r).fillBatch);
 check('Seven ready-to-serve batches pour directly into the glass',ready.length===7);
 for(const recipe of ready){
   const g=new DrinkGame(recipe),s=g.spec;
   check(recipe.name+' / ready batch starts with preparation in the glass',g.tool==='glass');
   check(recipe.name+' / the batch uses a fill level rather than a jigger',s.ingredients.every(i=>i[1]===null));
   g.glass=s.glass;g.start();g.glassIce=true;if(s.garnish.includes('salt'))g.addGarnish('salt');g.add(s.ingredients[0][0],g.fillTarget);g.beginMix();
   for(let i=0;i<40&&!g.ready;i++)g.tick(.1);
   if(g.stage==='mix')g.finishMix();s.garnish.forEach(id=>g.addGarnish(id));
   check(recipe.name+' / filling, correct light stir and garnish can earn 100',g.evaluate().score===100);
   const name=s.ingredients[0][0];g.amounts[name]*=.2;
   check(recipe.name+' / serving too little remains possible and loses points',g.evaluate().score<80);
   g.amounts[name]=g.capacity;
   check(recipe.name+' / overfilling also loses points',g.evaluate().score<100);
 }
 for(const name of ['Old Mate','Bossa Rosa','Doce Instinto','Mar-íntimo','Mangaço']){
   const s=spec(BAR_RECIPES.find(r=>r.name===name));
   check(name+' / a batch used for mixing retains its measured dose',!s.fillBatch&&s.ingredients[0][1]!==null);
 }
 check('The original recipe data is unchanged',before===JSON.stringify(BAR_RECIPES));return checks;
})()'''


def main():
    profile=(OUT/('raster-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9269','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={}
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name);print(name,flush=True)
    def load(path):
        c.call('Page.navigate',url=path.as_uri())
        for _ in range(120):
            if c.evaluate('document.readyState==="complete"&&!!window.BarGlassware'):break
            time.sleep(.05)
    def field(selector,value,event='input'):
        c.evaluate('(()=>{const e=document.querySelector('+json.dumps(selector)+');e.value='+json.dumps(value)+';e.dispatchEvent(new Event('+json.dumps(event)+'));})()')
    def decode():
        c.evaluate('''(async()=>{const entries=[...Object.values(BAR_RASTER.glasses).flatMap(g=>[g.back,g.front]),...Object.values(BAR_RASTER.ice),...Object.values(BAR_RASTER.garnishes)];await Promise.all(entries.map(a=>{const img=new Image();img.src=new URL(a.file,BAR_RASTER.base).href;return img.decode();}));})()''')
    try:
        manifest=json.loads((ROOT/'assets/realistic/manifest.json').read_text(encoding='utf-8'))
        check('All 27 original PNGs are saved inside the project',len(manifest['assets'])==27 and all((ROOT/'assets/realistic'/a['file']).is_file() for a in manifest['assets']))
        check('Every generated PNG contains a real alpha channel',all(a['color_type']==6 and a['transparent_pixels']>1000 and a['partial_alpha_pixels']>0 for a in manifest['assets']))
        check('Every front overlay has a transparent center',all(a['center_alpha']<10 for a in manifest['assets'] if a['file'].endswith('-front.png')))
        check('The original drink guide remains byte-for-byte preserved',hashlib.sha256((ROOT/'Guia_Drinks_Bar.html').read_bytes()).hexdigest()=='a3817d00b95393ecef3a1812458b3c61ac19a455a58c2e28126c3f7222e049f9')
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9269/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1440,height=1050,deviceScaleFactor=1,mobile=False)
        load(ROOT/'assets/realistic/index.html');decode()
        check('The asset catalog renders all six cups and thirteen garnish choices',c.evaluate('document.querySelectorAll("#glasses .card").length===6&&document.querySelectorAll("#garnishes img").length===13'))
        check('Realistic ice and every garnish use PNG files',c.evaluate('[...document.querySelectorAll("#glasses .ice-cube,#glasses .garnish-png")].every(e=>e.tagName==="image"&&e.getAttribute("href").endsWith(".png"))'))
        check('All cups contain back and front PNG layers registered at identical coordinates',c.evaluate('''[...document.querySelectorAll('#glasses .glassware')].every(svg=>{const b=svg.querySelector('.glass-png-back'),f=svg.querySelector('.glass-png-front'),liquid=svg.querySelector('.glass-interior');return b&&f&&['x','y','width','height'].every(k=>b.getAttribute(k)===f.getAttribute(k))&&!!(b.compareDocumentPosition(liquid)&Node.DOCUMENT_POSITION_FOLLOWING)&&!!(liquid.compareDocumentPosition(f)&Node.DOCUMENT_POSITION_FOLLOWING);})'''))
        c.screenshot('raster-catalog.png')
        c.click('#front')
        check('The catalog can reveal the fluid by hiding only the front layer',c.evaluate('[...document.querySelectorAll("#glasses .glass-png-front")].every(e=>getComputedStyle(e).visibility==="hidden")'))
        c.click('#front');field('#level','0')
        check('Empty PNG glasses contain no visible liquid',c.evaluate('[...document.querySelectorAll("#glasses .glass-liquid")].every(e=>Number(getComputedStyle(e).opacity)===0)'))
        field('#level','95');c.click('#ice')
        check('Changing the fill level and ice does not require a different glass image',c.evaluate('document.querySelectorAll("#glasses .glass-png").length===12&&document.querySelectorAll("#glasses .ice-piece").length===0&&[...document.querySelectorAll("#glasses .glass-liquid")].every(e=>Number(getComputedStyle(e).opacity)>0)'))
        c.click('#ice');field('#level','72')
        load(ROOT/'index.html');c.evaluate('BarAudio.setEnabled(false)');c.click('#training');decode();checks.extend(c.evaluate(RULES))
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        for name in ['Brisa da Serra','Amor e Amora']:
            index=c.evaluate('BAR_RECIPES.findIndex(r=>r.name==='+json.dumps(name,ensure_ascii=False)+')')
            field('#recipe-picker',str(index),'change');c.click('[data-glass="balloon"]');c.click('#stage-next');c.click('#service-ice')
            batch=c.evaluate('BAR_RECIPES['+str(index)+'].ing[0][0]');c.click('[data-bottle='+json.dumps(batch,ensure_ascii=False)+']')
            check(name+' / the order asks to fill the serving glass',c.evaluate('document.getElementById("recipe-ingredients").textContent.includes("Completar no copo")&&document.getElementById("glass-object").getAttribute("aria-pressed")==="true"'))
            drag(c,'#bottle-rest','#jigger-touch',hold=.2)
            check(name+' / hovering over the jigger does not pour this ready batch',c.evaluate('document.getElementById("mixture-total").textContent==="0 ml"'))
            drag(c,'#bottle-rest','#glass-object',hold=7.5)
            check(name+' / a real glass pour fills the liquid and leaves the jigger empty',c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))>180&&Number(document.getElementById("jigger-liquid").getAttribute("height"))===0'))
            c.click('#stage-next')
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='mix':c.hold('#hold-mix',3.2)
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='mix':c.click('#stage-next')
            garnish='orange' if name=='Brisa da Serra' else 'leaf';c.click('[data-garnish='+json.dumps(garnish)+']')
            c.evaluate('document.querySelector(".button-fallback").open=false')
            c.screenshot('raster-'+('brisa' if name=='Brisa da Serra' else 'amora')+'.png');c.click('#stage-next')
            check(name+' / direct service and PNG garnish can satisfy the client perfectly',c.evaluate('document.querySelector(".result-score").firstChild.textContent.trim()==="100"&&document.querySelectorAll(".served-drink .glass-png").length===2&&!!document.querySelector(".served-drink .garnish-png")'))
            c.click('#retry-drink')
        check('PNG layers and direct ready-batch service are free of runtime errors',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['exceptions']=c.exceptions;c.screenshot('raster-failure.png')
        raise
    finally:
        report['checks']=checks
        (OUT/'raster-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)


if __name__=='__main__':main()
