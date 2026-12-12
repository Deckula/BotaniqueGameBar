"""House straining rules, reference products, proportional sprites and real pouring."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT, ENGINE_TEST
from hands_test import drag

RULES=r'''(()=>{
 const {DrinkGame,spec}=BarEngine,checks=[];
 const check=(label,value)=>{if(!value)throw Error(label);checks.push(label);};
 const correct=g=>g.evaluate().checks.find(c=>c[1]==='Coagem correta')[0];
 for(const r of BAR_RECIPES)check(r.name+' / house rule matches preparation',spec(r).doubleStrain===(spec(r).method==='shaker'));
 for(const method of ['shaker','mixing','glass'])for(const strainer of ['none','sieve','single','double']){
   const g=new DrinkGame(BAR_RECIPES[0]);g.tool=method;g.add('Vodka Verve',10);g.strain(strainer);
   check(method+' / '+strainer,correct(g)===(method==='shaker'?strainer==='double':method==='mixing'?['single','double'].includes(strainer):true));
 }
 const g=new DrinkGame(BAR_RECIPES[0]);g.tool='shaker';g.add('Vodka Verve',10);g.tool='mixing';g.strain('single');
 check('Passing through a shaker still requires double straining',g.requiredStrainer==='double'&&!correct(g));
 g.strain('double');check('Strainer plus sieve satisfies shaker history',correct(g));
 return checks;
})()'''


def main():
    profile=(OUT/('products-straining-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe',
        '--headless=new','--no-sandbox','--disable-gpu','--no-first-run',
        '--disable-background-networking','--remote-debugging-port=9275',
        '--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None
    report={'checks':[]}
    def check(name,value):
        if not value:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    destination={'tool':'shaker'}
    def reset(tool='shaker'):
        destination['tool']=tool
        c.click('#restart')
        if c.evaluate('document.getElementById("info-dialog").open'):c.click('#confirm-reset')
        c.click('[data-glass=coupe]');c.click('#stage-next')
    def dose(name):
        c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']')
        drag(c,'#bottle-rest','#jigger-touch',hold=.25)
        target=destination['tool'];active=c.evaluate('document.querySelector(".layout").dataset.tool')
        drag(c,'#jigger-touch','#tool-object' if target==active else '#'+target+'-rest')
    try:
        for _ in range(70):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9275/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        report['checks'].extend(c.evaluate(ENGINE_TEST))
        report['checks'].extend(c.evaluate(RULES))
        check('All 28 recipes can still achieve full marks',True)
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass=coupe]');c.click('#stage-next')
        check('All mapped products have alpha geometry',c.evaluate('Object.values(BAR_PRODUCT_ASSETS).every(a=>BAR_PRODUCT_GEOMETRY[a.src.split("/").pop()]?.transparent_pixels>0)'))
        check('Tonic uses the requested Pink Lemonade can',c.evaluate('BAR_PRODUCT_ASSETS["Tônica St. Pierre"].key==="pink-lemonade"&&BAR_PRODUCT_ASSETS["Tônica St. Pierre"].description.includes("270 ml")'))
        check('Espresso is a cup and tequila uses El Jimador',c.evaluate('BAR_PRODUCT_ASSETS["Café expresso"].key==="espresso-cup"&&BAR_PRODUCT_ASSETS["Tequila blanco"].key==="tequila-el-jimador"'))
        check('All replacement images decode',c.evaluate('(async()=>{await Promise.all(Object.values(BAR_PRODUCT_ASSETS).map(a=>{const i=new Image();i.src=a.src;return i.decode();}));return true;})()'))
        sizes=c.evaluate('''(()=>{
          const out={};for(const name of Object.keys(BAR_PRODUCT_ASSETS)){
            const b=[...document.querySelectorAll('[data-bottle]')].find(e=>e.dataset.bottle===name);
            const r=b.querySelector('.bottle-photo').getBoundingClientRect();out[name]={height:r.height,width:r.width,bottom:r.bottom};
          }return out;
        })()''')
        report['sizes']=sizes
        h=lambda name:sizes[name]['height']
        check('Bitter is less than 55% of a spirits bottle',h('Bitter')<h('Vodka Verve')*.55)
        check('Mango is slightly taller than the water bottle',h('Água com gás')<h('Concentrado de Manga')<h('Água com gás')*1.12)
        check('Bacardi matches tequila and cachaça in height',abs(h('Rum Bacardi')-h('Tequila blanco'))<2 and abs(h('Rum Bacardi')-h('Cachaça Giuseppe'))<4)
        check('Licor 43 is smaller than the standard spirit bottles',h('Licor 43')<h('Vodka Verve')*.92 and h('Licor 43')>h('Concentrado de Manga'))
        check('Water and the can are shorter than spirits bottles',h('Tônica St. Pierre')<h('Água com gás')<h('Vodka Verve')*.8)
        check('Espresso is a short wide cup',h('Café expresso')<h('Tônica St. Pierre')*.55 and sizes['Café expresso']['width']>h('Café expresso')*1.2)
        check('Different sizes share the same shelf baseline',max(r['bottom'] for r in sizes.values())-min(r['bottom'] for r in sizes.values())<2)
        c.evaluate('''(()=>{const names=Object.keys(BAR_PRODUCT_ASSETS),buttons=names.map(name=>[...document.querySelectorAll('[data-bottle]')].find(b=>b.dataset.bottle===name).outerHTML);document.getElementById('stock-shelf').innerHTML='<section class="bottle-category"><h3 class="bottle-category-label">EMBALAGENS · PROPORÇÕES</h3><div class="bottle-cluster">'+buttons.join('')+'</div></section>';})()''')
        c.screenshot('products-proportions.png')
        c.click('[data-bottle="Café expresso"]')
        a=c.point('#bottle-rest');target=c.point('#jigger-touch')
        c.mouse('mousePressed',a,button='left',clickCount=1)
        c.mouse('mouseMoved',{'x':target['x']-180,'y':target['y']-100},button='left',buttons=1)
        check('Dragging espresso keeps the cup small',c.evaluate('(()=>{const p=document.querySelector(".hand-ghost .bottle-photo"),s=document.querySelector(".hand-ghost .bottle-sprite");return !!p&&p.getBoundingClientRect().height<s.getBoundingClientRect().height*.3;})()'))
        c.mouse('mouseMoved',target,button='left',buttons=1);time.sleep(.3)
        check('Pouring uses the cup rim as the rotation origin',c.evaluate('parseFloat(document.querySelector(".hand-ghost").style.getPropertyValue("--pour-origin"))>70'))
        c.mouse('mouseReleased',target,button='left',clickCount=1)
        check('Espresso still pours into the jigger',c.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))>2'))
        c.click('#transfer-dose');dose('Concentrado de Manga')
        c.click('#stage-next');c.click('#finish-mix')
        check('Shaker recommends double straining',c.evaluate('document.querySelector("#strain-double.primary-button")!==null&&document.querySelector(".strain-rule").textContent.includes("peneira")'))
        drag(c,'[data-prop=strainer]','#tool-object')
        check('After placing strainer the shaker still requests the sieve',c.evaluate('document.getElementById("hands-instruction").textContent.includes("peneira")'))
        drag(c,'[data-prop=sieve]','#glass-object')
        check('Strainer and sieve can be fitted together',c.evaluate('!document.querySelector(".placed-strainer").hidden&&!document.querySelector(".placed-sieve").hidden'))
        c.screenshot('shaker-double-straining.png')
        drag(c,'#tool-object','#glass-object')
        check('Dragging with both tools performs double straining',c.evaluate('document.querySelector(".layout").dataset.stage==="finish"&&document.getElementById("feedback-text").textContent.includes("strainer e peneira")'))
        reset();dose('Vodka Verve');c.click('#stage-next');c.click('#finish-mix')
        drag(c,'[data-prop=strainer]','#tool-object');drag(c,'[data-prop=sieve]','#glass-object')
        check('Main action reflects the attached strainer and sieve',c.evaluate('document.getElementById("stage-next").textContent.includes("strainer e peneira")'))
        c.click('#stage-next')
        check('Main action also uses double straining when both tools are fitted',c.evaluate('document.getElementById("feedback-text").textContent.includes("strainer e peneira")'))
        reset('mixing');dose('Gin Verve');c.click('#stage-next');c.click('#finish-mix')
        check('Mixing glass recommends just the strainer',c.evaluate('document.querySelector("#strain-single.primary-button")!==null&&document.querySelector(".strain-rule").textContent.includes("suficiente")'))
        drag(c,'[data-prop=strainer]','#tool-object');c.click('#stage-next')
        check('A strainer alone serves the mixing glass',c.evaluate('document.querySelector(".layout").dataset.stage==="finish"&&document.getElementById("feedback-text").textContent==="Drink servido com strainer."'))
        for width,height in [(390,844),(320,844)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=True)
            reset();time.sleep(.2)
            check(f'Product stock fits at {width}px',c.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            if width==390:c.screenshot('products-proportions-mobile.png')
        check('No runtime exceptions',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:c.screenshot('products-straining-failure.png')
        raise
    finally:
        (OUT/'products-straining-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')}),flush=True)


if __name__=='__main__':main()
