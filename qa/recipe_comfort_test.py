"""Citrus substitutions keep their measured volume; the recipe stays beside the bar."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT

RULES=r'''(()=>{
 const {DrinkGame}=BarEngine,checks=[],before=JSON.stringify(BAR_RECIPES);
 const check=(name,ok)=>{if(!ok)throw Error(name);checks.push(name);};
 function perfect(recipe){
   const g=new DrinkGame(recipe),s=g.spec;g.glass=s.glass;g.tool=s.method;g.chilled=s.chill;
   if(s.garnish.includes('salt'))g.addGarnish('salt');g.start();
   if(s.muddle){g.add('Limão',1);g.add(BarEngine.SUGAR,s.sugarTarget);g.add('Xarope simples',20);for(let i=0;i<6;i++)g.muddle();}
   if(s.servingIce){g.glassIce=true;g.largeIce=s.largeIce;}
   for(const [n,q]of s.ingredients)if(!g.amounts[n])g.add(n,q===null?g.fillTarget-g.total:q);
   g.beginMix();g.closed=true;
   if(s.dry)while(g.dryPhase)g.tick(.1);
   if(g.tool!=='glass')g.prepIce=true;
   while(!g.ready)g.tick(.1);
   g.finishMix();if(g.tool!=='glass')g.strain(s.doubleStrain?'double':'single');
   s.garnish.forEach(n=>g.addGarnish(n));return g;
 }
 for(const recipe of BAR_RECIPES){
   const g=perfect(recipe);check(recipe.name+' / the unchanged recipe still scores 100',g.evaluate().score===100);
   const citrus=g.spec.ingredients.find(i=>['Suco de limão','Limone'].includes(i[0]));if(!citrus)continue;
   const [name,q]=citrus,alternate=name==='Limone'?'Suco de limão':'Limone';
   delete g.amounts[name];g.amounts[alternate]=q;
   const result=g.evaluate();
   check(recipe.name+' / swapping the citrus costs just two points',result.score===98);
   check(recipe.name+' / the substitute is neither missing nor an unrelated extra',!g.missing.some(i=>i[0]===name)&&!result.extras.includes(alternate)&&result.details.find(d=>d.name===name).ok);
   check(recipe.name+' / the review preserves the requested and actual ingredient names',result.substitutions.length===1&&result.substitutions[0].requested===name&&result.substitutions[0].used===alternate&&result.details.find(d=>d.name===name).actual.includes(alternate));
   check(recipe.name+' / the original amounts remain physically distinct',!g.amounts[name]&&g.amounts[alternate]===q);
   g.amounts[name]=q/2;g.amounts[alternate]=q/2;
   check(recipe.name+' / split citrus volumes are combined once',g.evaluate().score===98&&g.ingredientDose(name)===q);
   g.amounts[name]=0;g.amounts[alternate]=q*3;
   check(recipe.name+' / excess substitute still loses dosage points',g.evaluate().score<98&&!g.evaluate().details.find(d=>d.name===name).ok);
   g.amounts[alternate]=q/5;
   check(recipe.name+' / insufficient substitute still loses dosage points',g.evaluate().score<98);
 }
 const cosmo=BAR_RECIPES.find(r=>r.name==='Cosmopolitan'),wrong=perfect(cosmo);
 delete wrong.amounts['Suco de limão'];wrong.add('Gin Verve',10);
 check('A different wrong bottle retains its usual missing and extra penalties',wrong.evaluate().score<90&&wrong.evaluate().extras.includes('Gin Verve')&&wrong.missing.some(i=>i[0]==='Suco de limão'));
 const extra=perfect(BAR_RECIPES.find(r=>r.name==='Negroni'));extra.add('Limone',10);
 check('Unrequested citrus is still an extra in a recipe without either citrus',extra.evaluate().extras.includes('Limone')&&!extra.evaluate().substitutions.length);
 const both=new DrinkGame({...cosmo,ing:[['Suco de limão',10,'ml',''],['Limone',20,'ml','']]});both.add('Limone',30);
 check('A recipe explicitly requesting both citrus ingredients cannot count one twice',both.ingredientDose('Suco de limão')===0&&both.ingredientDose('Limone')===30&&!both.evaluate().substitutions.length);
 check('Scoring never rewrites the registered recipes',before===JSON.stringify(BAR_RECIPES));
 return checks;
})()'''

def main():
    profile=(OUT/('recipe-comfort-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9293','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(name,ok):
        if not ok:raise AssertionError(name)
        report['checks'].append(name)
    def inspect(phase,mode):
        c.evaluate('document.querySelector(".button-fallback").open=false;document.getElementById("controls").scrollTop=0')
        for width,height in [(1280,720),(768,844),(390,844),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700)
            c.evaluate('scrollTo(0,0)');time.sleep(.12)
            geometry=c.evaluate('''(()=>{
              const box=s=>{const r=document.querySelector(s).getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,height:r.height};};
              return {page:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,recipe:box('#recipe-ingredients'),ticket:box('.ticket'),bar:box('.bar-scene'),feedback:box('#feedback'),controls:box('#controls'),next:box('#stage-next')};
            })()''')
            report.setdefault('layouts',[]).append({'phase':phase,'mode':mode,'width':width,**geometry})
            check(f'{mode} / {phase} / {width}px / the recipe is visible',c.evaluate('document.getElementById("recipe-ingredients").checkVisibility()') and geometry['recipe']['height']>0)
            check(f'{mode} / {phase} / {width}px / no horizontal overflow',geometry['page']<=width)
            check(f'{mode} / {phase} / {width}px / recipe does not cover the bar',geometry['ticket']['right']<=geometry['bar']['x']+1 or geometry['ticket']['x']>=geometry['bar']['right']-1 or geometry['ticket']['bottom']<=geometry['bar']['y']+1)
            check(f'{mode} / {phase} / {width}px / recipe and main action fit the screen',geometry['ticket']['bottom']<=height+1 and geometry['next']['bottom']<=height+1)
            if width<700:check(f'{mode} / {phase} / {width}px / utensils and feedback stay above the controls',geometry['bar']['bottom']<=geometry['controls']['y'] and geometry['feedback']['bottom']<=geometry['controls']['y'])
            check(f'{mode} / {phase} / {width}px / no vertical page overflow',geometry['height']<=height+1)
            if width in [1280,390,320]:c.screenshot(f'recipe-comfort-{mode}-{phase}-{width}.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9293/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        c.evaluate('BarAudio.setEnabled(false)');report['checks'].extend(c.evaluate(RULES))
        check('Practice remains reachable before accepting a customer',c.evaluate('document.getElementById("training").checkVisibility()'))
        c.click('[data-dialogue-choice="accept"]');inspect('setup','shift')
        c.click('[data-glass="coupe"]');c.click('#stage-next');inspect('measure','shift')
        check('The displayed recipe keeps the original citrus and quantity',c.evaluate('document.getElementById("recipe-ingredients").textContent.includes("Suco de limão10 ml")'))
        c.click('[data-bottle="Limone"]');c.hold('#hold-pour',.5);c.click('#transfer-dose')
        check('A real substitute marks the requested citrus as present',c.evaluate('[...document.querySelectorAll(".recipe-row")].some(r=>r.classList.contains("done")&&r.textContent.includes("Suco de limão"))'))
        c.click('#stage-next');inspect('mix','shift');c.click('#stage-next');inspect('strain','shift')
        c.click('#stage-next');inspect('finish','shift');c.click('#stage-next')
        check('The delivery explains the small substitution penalty',c.evaluate('document.querySelector(".result-substitutions").textContent.includes("Limone no lugar de Suco de limão (−2 pontos)" )'))
        check('The substitution is not reported as an extra bottle',c.evaluate('!document.getElementById("result-content").textContent.includes("Ingrediente extra: Limone")'))
        c.screenshot('recipe-comfort-result.png')
        c.click('#next-drink');c.click('#training');inspect('setup','training')
        # Dosing has the largest stock; the longest recipe must remain readable too.
        c.evaluate('document.getElementById("recipe-picker").value=BAR_RECIPES.findIndex(r=>r.name==="Caipirinha");document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        inspect('caipirinha','training')
        check('No runtime exceptions in scoring or the persistent recipe',not c.exceptions);report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:c.screenshot('recipe-comfort-failure.png');report['exceptions']=c.exceptions
        raise
    finally:
        (OUT/'recipe-comfort-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')}),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)

if __name__=='__main__':main()
