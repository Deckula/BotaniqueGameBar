"""Exercise the staged HUD through visible actions and check playable viewport bounds."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT


def main():
    profile = (OUT / ('stages-profile-' + str(time.time_ns()))).resolve()
    proc = subprocess.Popen([
        'C:/Program Files/Google/Chrome/Application/chrome.exe', '--headless=new',
        '--no-sandbox', '--disable-gpu', '--no-first-run', '--disable-background-networking',
        '--remote-debugging-port=9247', '--user-data-dir=' + str(profile), 'about:blank'
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    c = None
    checks = []
    report = {}

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)

    def inspect(phase):
        c.evaluate('document.querySelector(".button-fallback").open=false;document.getElementById("controls").scrollTop=0')
        for width, height in [(1280, 720), (390, 844), (768, 844)]:
            c.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1, mobile=width<700)
            c.evaluate('scrollTo({top:0,behavior:"instant"})')
            time.sleep(.35)
            bounds = c.evaluate('''(() => {
              const box=s=>{const r=document.querySelector(s).getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height};};
              return {width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,
                bar:box('.bar-panel'),controls:box('#controls'),feedback:box('#feedback'),steps:box('#journey')};
            })()''')
            check(f'{phase} / {width}px / no horizontal scroll', bounds['width']<=width)
            check(f'{phase} / {width}px / playable bar fits', bounds['bar']['bottom']<=height+1 and bounds['bar']['x']>=0)
            check(f'{phase} / {width}px / guidance fits', bounds['controls']['bottom']<=height+1)
            check(f'{phase} / {width}px / feedback stays below steps', bounds['feedback']['y']>=bounds['steps']['bottom'])
            check(f'{phase} / {width}px / no page scroll', bounds['height']<=height+1)
            check(f'{phase} / {width}px / feedback fits', bounds['feedback']['bottom']<=height+1)
            if width!=768:
                c.screenshot(f'stages-{phase}-{width}.png')
        c.call('Emulation.setDeviceMetricsOverride', width=1280, height=720, deviceScaleFactor=1, mobile=False)

    try:
        for _ in range(70):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9247/json',timeout=1))
                break
            except OSError:
                time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable')
        c.call('Runtime.enable')
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):
                break
            time.sleep(.05)
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        check('Starts at the glass stock, with no bottles in view',c.evaluate('document.querySelectorAll("#stock-shelf [data-glass]").length===6&&document.querySelectorAll("#stock-shelf [data-bottle]").length===0'))
        inspect('setup')
        check('The order is permanently visible during preparation',c.evaluate('document.getElementById("recipe-ingredients").checkVisibility()&&!document.querySelector("#order-details summary")'))
        check('The persistent order keeps the controls on screen',c.evaluate('document.getElementById("controls").getBoundingClientRect().bottom<=innerHeight+1'))
        check('The persistent receipt fits without covering the workbench',c.evaluate('document.querySelector(".ticket").getBoundingClientRect().bottom<=innerHeight+1'))
        c.click('[data-glass="coupe"]')
        c.click('#stage-next')
        check('Copo advances to dosing through the main action',c.evaluate('document.querySelector(".layout").dataset.focus==="measure"'))
        check('Full inventory allows choosing the wrong bottle',c.evaluate('document.querySelectorAll("#stock-shelf [data-bottle]").length>20'))
        c.click('#stock-filter')
        check('Optional assistance separates the order ingredients',c.evaluate('''(() => {
          const expected=BAR_RECIPES[0].ing.filter(i=>i[2]!=='unidade').map(i=>i[0]).sort();
          return JSON.stringify([...document.querySelectorAll('#stock-shelf [data-bottle]')].map(e=>e.dataset.bottle).sort())===JSON.stringify(expected);
        })()'''))
        check('Can skip missing ingredients',c.evaluate('!document.getElementById("stage-next").disabled'))
        check('Reference photo is used for the Verve bottle',c.evaluate('document.querySelector(".vodka-verve img").getAttribute("src")==="assets/products/vodka-verve.png"'))
        inspect('measure')
        c.click('#stock-filter')
        check('Full inventory is available on demand',c.evaluate('document.querySelectorAll("#stock-shelf [data-bottle]").length>20'))
        check('Every registered prebatch band keeps the guide color',c.evaluate('''(() => {
          const expected={'amarelo queimado':'#c18c26',bordo:'#7d243e',bordeaux:'#7d243e','marrom avermelhado':'#974b3f',azul:'#4f86c6',vermelho:'#c94c4c',vemelho:'#c94c4c',verde:'#5c9b62','verde claro':'#9acb83',laranja:'#e8893a','marrom escuro':'#5b3b2e',marrom:'#7a5747',amarelo:'#e2c149',roxo:'#7a5aa6',rosa:'#db8ca5',branco:'#f3f1ec',preto:'#171717',cinza:'#87929f',dourado:'#c5a157',transparente:'#b8ccd8'};
          return [...document.querySelectorAll('#stock-shelf [data-bottle]')].every(b=>{
            const colors=(BAR_COLORS[b.dataset.bottle]||[]).filter(v=>v.trim()), bands=[...b.querySelectorAll('.bottle-band')];
            return colors.length===bands.length&&bands.every((e,i)=>{
              const v=colors[i].trim(), hex=v[0]==='#'?v:expected[BarEngine.norm(v)];
              const p=document.createElement('span');p.style.color=hex;return e.style.backgroundColor===p.style.color;
            });
          });
        })()'''))
        c.click('#stock-filter')
        for name in c.evaluate('BAR_RECIPES[0].ing.filter(i=>i[2]!=="unidade").map(i=>i[0])'):
            c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']')
            c.hold('#hold-pour',.18)
            c.click('#transfer-dose')
        check('All present ingredients enable the next stage',c.evaluate('!document.getElementById("stage-next").disabled'))
        c.click('#stage-next')
        check('Mixing puts away the bottle tray',c.evaluate('getComputedStyle(document.querySelector(".shelf-wrap")).display==="none"'))
        check('Mixing puts away the jigger',c.evaluate('getComputedStyle(document.querySelector(".jigger-station")).display==="none"'))
        inspect('mix')
        c.click('#prep-ice')
        c.click('#toggle-lid')
        c.hold('#hold-mix',12.3)
        check('Ready mixture presents the straining tools',c.evaluate('document.querySelector(".layout").dataset.focus==="strain"&&!document.querySelector("[data-prop=strainer]").hidden&&!document.querySelector("[data-prop=sieve]").hidden'))
        check('Straining allows choosing to pour without a strainer',c.evaluate('!document.getElementById("stage-next").disabled'))
        inspect('strain')
        c.click('#finish-mix')
        c.click('#strain-single')
        check('Finishing replaces the stock with garnish',c.evaluate('document.querySelectorAll("#stock-shelf [data-bottle]").length===0&&document.querySelectorAll("#stock-shelf [data-garnish]").length>0'))
        check('Finishing keeps all three vessels in the scene',c.evaluate('[...document.querySelectorAll(".workbench>.vessel-station,.workbench>.glass-station")].every(e=>getComputedStyle(e).display!=="none")'))
        inspect('finish')
        c.click('#stage-next')
        check('Main serve action shows the evaluation',c.evaluate('document.getElementById("result-dialog").open'))
        c.call('Page.navigate',url=(ROOT/'assets'/'products'/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('window.BAR_PRODUCT_CATALOG&&document.querySelectorAll("#grid article").length===BAR_PRODUCT_CATALOG.length'):
                break
            time.sleep(.05)
        check('All product references are reviewable',c.evaluate('document.querySelectorAll("#grid article").length===BAR_PRODUCT_CATALOG.length'))
        check('Every photo and recreated image loads',c.evaluate('(async()=>{const imgs=[...document.images];imgs.forEach(i=>i.loading="eager");await Promise.all(imgs.map(i=>i.decode()));return imgs.length===BAR_PRODUCT_CATALOG.length*2&&imgs.every(i=>i.naturalWidth>0);})()'))
        c.screenshot('products-catalog.png')
        c.click('#used')
        check('Catalog identifies matching game ingredients',c.evaluate('document.querySelectorAll("#grid article:not([hidden])").length===BAR_PRODUCT_CATALOG.filter(p=>p.in_game).length'))
        check('No JavaScript exceptions',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            c.screenshot('stages-failure.png')
        raise
    finally:
        report['checks']=checks
        (OUT/'stages-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():
            shutil.rmtree(profile,ignore_errors=True)


if __name__=='__main__':
    main()
