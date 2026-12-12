"""Wrong choices must remain playable, preserve actual ingredients and lower the score."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag


RULES = r'''(() => {
 const {DrinkGame}=BarEngine,results=[];
 const recipe=n=>BAR_RECIPES.find(r=>r.name===n);
 const check=(name,test)=>{if(!test)throw Error(name);results.push(name);};
 function perfect(name){
   const g=new DrinkGame(recipe(name)),s=g.spec;g.glass=s.glass;g.tool=s.method;g.chilled=s.chill;
   if(s.garnish.includes('salt'))g.addGarnish('salt');g.start();
   if(s.muddle){g.add('Limão',1);if(s.sugarTarget)g.add(BarEngine.SUGAR,s.sugarTarget);g.add('Xarope simples',20);for(let i=0;i<6;i++)g.muddle();}
   if(s.servingIce){g.glassIce=true;g.largeIce=s.largeIce;}
   for(const [n,q]of s.ingredients)if(!g.amounts[n])g.add(n,q===null?g.fillTarget-g.total:q);
   g.beginMix();g.closed=true;
   if(s.dry)while(g.dryPhase)g.tick(.1);
   if(g.tool!=='glass')g.prepIce=true;
   while(!g.ready)g.tick(.1);
   g.finishMix();if(g.tool!=='glass')g.strain(s.doubleStrain?'double':'single');
   s.garnish.forEach(n=>g.addGarnish(n));return g;
 }
 const base=perfect('Cosmopolitan');check('A correct cocktail still scores 100',base.evaluate().score===100);
 for(const [label,change]of [
   ['Missing ingredient',g=>delete g.amounts['Licor de laranja']],
   ['Overdose',g=>g.add('Vodka Verve',45)],
   ['Underdose',g=>g.amounts['Vodka Verve']=5],
   ['Wrong bottle',g=>g.add('Gin Verve',20)],
   ['Wrong glass',g=>g.glass='mug'],
   ['Wrong utensil',g=>g.tool='mixing'],
   ['Short preparation',g=>g.mixTime=1],
   ['No strainer',g=>g.strainer='none'],
   ['Wrong garnish',g=>g.garnishes=['ginger-foam']],
   ['Unrequested serving ice',g=>g.glassIce=true]
 ]){const g=perfect('Cosmopolitan');change(g);check(label+' lowers the score',g.evaluate().score<base.evaluate().score);}
 const empty=new DrinkGame(recipe('Cosmopolitan'));empty.glass='low';empty.start();
 check('Missing ingredients do not block mixing',!empty.beginMix());
 check('Zero active time does not block service',!empty.finishMix());empty.strain('none');
 check('Serving an empty glass scores zero',empty.evaluate().score===0);
 const caipi=new DrinkGame(recipe('Caipirinha'));caipi.glass='low';caipi.tool='glass';caipi.start();
 caipi.glassIce=true;caipi.add('Cachaça Giuseppe',60);caipi.add('Limão',1);caipi.add('Xarope simples',20);
 for(let i=0;i<6;i++)check('Wrong-order maceration remains playable '+i,!caipi.muddle());
 caipi.beginMix();while(!caipi.ready)caipi.tick(.1);caipi.finishMix();
 check('Wrong-order maceration remains a fault after six strokes',caipi.mistakes.has('muddle-order')&&!caipi.evaluate().checks.find(c=>c[1]==='Maceração')[0]);
 check('Wrong-order maceration lowers a complete drink score',caipi.evaluate().score<perfect('Caipirinha').evaluate().score);
 const dry=new DrinkGame(recipe('Mar-íntimo'));dry.glass='coupe';dry.start();dry.beginMix();dry.closed=true;
 dry.addPrepIce();dry.tick(.1);
 check('Ice in dry shake does not freeze the timer',dry.dryTime>0);
 check('Ice in dry shake is remembered',dry.mistakes.has('dry-shake-ice'));
 dry.prepIce=false;while(dry.dryPhase)dry.tick(.1);dry.prepIce=true;while(!dry.ready)dry.tick(.1);dry.finishMix();dry.strain('double');
 check('Later correct steps do not erase the dry-shake mistake',!dry.evaluate().checks.find(c=>c[1]==='Primeira batida sem gelo')[0]);
 const open=new DrinkGame(recipe('Cosmopolitan'));open.glass='coupe';open.add('Vodka Verve',45);open.start();open.beginMix();open.tick(.1);
 check('An open shaker can move and spill',open.mixTime>0&&open.spilled>0&&open.mistakes.has('open-shaker'));
 const salt=perfect('Margarita');salt.rimBefore=false;
 check('Salt added after liquid lowers the score',salt.evaluate().score<perfect('Margarita').evaluate().score);
 return results;
})()'''


def main():
    profile=(OUT/('mistakes-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9249','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={}
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name)
    def dose():return c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')
    def select(name):c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']')
    def new(index,glass,tool):
        c.click('#retry-drink')
        c.evaluate('document.getElementById("recipe-picker").value='+json.dumps(str(index))+';document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass='+json.dumps(glass)+']');c.click('[data-tool='+json.dumps(tool)+']');c.click('#stage-next')
    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9249/json',timeout=1));break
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
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        checks.extend(c.evaluate(RULES))
        c.click('[data-glass="low"]');c.click('#stage-next')
        check('No correct bottle is selected for the player',c.evaluate('document.getElementById("bottle-rest").hidden'))
        check('Incorrect bottles are available in the compact shelf',c.evaluate('!!document.querySelector("[data-bottle=\\\"Gin Verve\\\"]")'))
        select('Vodka Verve');c.hold('#hold-pour',.3);first=dose()
        select('Gin Verve');c.hold('#hold-pour',.3);combined=dose()
        check('Different bottles may be combined in the jigger',combined>first+2)
        check('The jigger identifies the mixed contents',c.evaluate('document.getElementById("jigger-caption").textContent.includes("2 ingredientes")'))
        c.click('#mixing-rest')
        amounts=c.evaluate('[...document.querySelectorAll("#mixture-list .mixture-row")].map(r=>[r.firstElementChild.textContent,Number(r.lastElementChild.textContent.replace(" ml","").replace(",","."))])')
        actual=dict(amounts)
        check('Transfer preserves each bottle quantity',abs(actual['Vodka Verve']-first)<.2 and abs(actual['Gin Verve']-(combined-first))<.2)
        c.click('#stage-next')
        check('Player advances despite omitted ingredients',c.evaluate('document.querySelector(".layout").dataset.stage==="mix"'))
        c.hold('#hold-mix',.25)
        check('Preparation proceeds without ice',c.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))')>0)
        c.click('#stage-next')
        check('Player can stop before the recipe time',c.evaluate('document.querySelector(".layout").dataset.stage==="strain"'))
        c.evaluate('document.querySelector(".button-fallback").open=false')
        drag(c,'#tool-object','#glass-object')
        check('A real drag can pour without a strainer',c.evaluate('document.querySelector(".layout").dataset.stage==="finish"'))
        c.click('[data-garnish="ginger-foam"]');c.click('#stage-next')
        score=c.evaluate('Number(document.querySelector(".result-score").firstChild.textContent)')
        review=c.evaluate('document.querySelector(".result-errors").textContent')
        check('An incorrect order is served and scored',c.evaluate('document.getElementById("result-dialog").open') and score<80)
        check('Result identifies the wrong ingredient', 'Ingrediente extra: Gin Verve' in review)
        check('Result identifies wrong glass, tool, timing and straining',all(s in review for s in ['Copo correto','Utensílio correto','Tempo de preparo completo','Coagem correta']))
        check('Result identifies missing ingredients and wrong garnish',all(s in review for s in ['Xarope de Cranberry: 0','Espuma de gengibre']))
        check('Result keeps the next-order action visible',c.evaluate('document.getElementById("next-drink").getBoundingClientRect().bottom<=innerHeight'))
        c.screenshot('mistakes-result.png')
        c.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        check('Result actions stay visible on mobile',c.evaluate('document.getElementById("next-drink").getBoundingClientRect().bottom<=innerHeight'))
        c.screenshot('mistakes-result-mobile.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        new(5,'low','glass')
        c.click('#service-ice');select('Cachaça Giuseppe');c.hold('#hold-pour',.2);c.click('#transfer-dose');c.click('#add-lime')
        for _ in range(6):c.click('#muddle')
        select('Xarope simples');c.hold('#hold-pour',.2);c.click('#transfer-dose');c.click('#stage-next');c.click('#stage-next');c.click('#stage-next')
        check('Wrong-order caipirinha reaches service',c.evaluate('document.getElementById("result-dialog").open'))
        check('Wrong-order caipirinha explains the maceration error','Maceração depois do gelo ou da cachaça' in c.evaluate('document.querySelector(".result-errors").textContent'))
        new(20,'coupe','shaker');c.click('#stage-next');c.click('#prep-ice');c.click('#toggle-lid');c.hold('#hold-mix',.25)
        check('UI lets the player shake with ice during dry shake',c.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))')>0)
        c.click('#stage-next');c.click('#strain-double');c.click('#stage-next')
        check('Dry-shake ice mistake is explained at service','Gelo colocado na etapa de batida sem gelo' in c.evaluate('document.querySelector(".result-errors").textContent'))
        check('An empty drink receives zero in the UI',c.evaluate('document.querySelector(".result-score").firstChild.textContent')=='0')
        new(0,'coupe','shaker');select('Vodka Verve');c.hold('#hold-pour',.25)
        drag(c,'#lid-object','#tool-object');drag(c,'#jigger-touch','#tool-object')
        check('A dose poured on the closed lid spills instead of entering the drink',c.evaluate('document.getElementById("mixture-total").textContent==="0 ml"&&document.getElementById("feedback-text").textContent.includes("derramou")'))
        c.click('#stage-next');c.click('#stage-next');c.click('#strain-none');c.click('#stage-next')
        check('Closed-lid pouring is reported at service','Dose despejada sobre a tampa fechada' in c.evaluate('document.querySelector(".result-errors").textContent'))
        new(0,'coupe','mixing');select('Vodka Verve');c.hold('#hold-pour',.25)
        c.click('#stage-next');c.click('#stage-next');c.click('#strain-none');c.click('#stage-next')
        check('An untransferred dose is treated as waste',c.evaluate('document.querySelector(".result-details").textContent.includes("Descarte / derramamento:")'))
        check('An untransferred dose does not become an ingredient','Vodka Verve: 0 ml' in c.evaluate('document.querySelector(".result-errors").textContent'))
        check('No runtime errors during incorrect play',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:c.screenshot('mistakes-failure.png')
        raise
    finally:
        report['checks']=checks
        (OUT/'mistakes-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)


if __name__=='__main__':main()
