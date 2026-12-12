"""House bottle proportions and user-specified colors through actual preparation."""
import json
import shutil
import subprocess
import time
import urllib.request
from PIL import Image
from browser_test import CDP, ROOT, OUT, ENGINE_TEST
from hands_test import drag

EXPECTED={
    'Amor e Amora':'#b52230','Bossa Rosa':'#efb5c7','Boulevardier':'#884338',
    'Doce Instinto':'#c18c26','Mangaço':'#bd493b','Mar-íntimo':'#795038',
    'Negroni':'#884338','Old Mate':'#c18c26','Pammy':'#de7caa',
    'Pomar da Serra':'#e58a2c','Tropical':'#e58a2c','Aperol Spritz':'#f39c70',
    'Brisa da Serra':'#659349','Sunset':'#e58a2c','Xarope de Gengibre':'#8b5c20',
    'Xarope Simples':'#c18c26','Limone':'#8c9a79','Suco de Limão':'#bfd78d','Albumina':'#dcc68c'
}


def main():
    profile=(OUT/('batch-colors-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe',
        '--headless=new','--no-sandbox','--disable-gpu','--no-first-run',
        '--disable-background-networking','--remote-debugging-port=9291',
        '--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(name,value):
        if not value:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    def recipe(index):
        c.evaluate('document.getElementById("recipe-picker").value='+json.dumps(str(index))+';document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
    def select(name):c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']')
    def rgba(color):return 'rgb('+','.join(str(v) for v in bytes.fromhex(color[1:]))+')'
    try:
        with Image.open(ROOT/'assets/products/house-bottle-front.png') as image:
            check('The generated glass has real transparency inside the liquid cavity',image.mode=='RGBA' and image.getpixel((510,660))[3]<5 and image.getpixel((510,1350))[3]<5)
            check('The paper label remains opaque',image.getpixel((510,1000))[3]>245)
        for _ in range(70):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9291/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        report['checks'].extend(c.evaluate(ENGINE_TEST))
        for name,color in EXPECTED.items():
            check(name+' / requested liquid color',c.evaluate('BarGlassware.fluid({['+json.dumps(name,ensure_ascii=False)+']:40}).color')==rgba(color))
        check('Sunser resolves to Sunset and ginger matches the ingredient name',c.evaluate('BarGlassware.profile("Preshh — Sunser").color===BarGlassware.profile("Preshh — Sunset").color&&BarGlassware.profile("Xarope gengibre").color==="#8b5c20"'))
        c.click('#training');recipe(0);c.click('[data-glass=coupe]');c.click('#stage-next')
        check('Every house preparation has a unique label and colored liquid',c.evaluate('(()=>{const b=[...document.querySelectorAll("[data-bottle]")].filter(e=>BAR_PRODUCT_ASSETS[e.dataset.bottle]?.dynamicLiquid);return b.length===19&&b.every(e=>e.querySelector(".bottle-liquid").dataset.liquidColor===BarGlassware.profile(e.dataset.bottle).color&&e.querySelector(".bottle-paper").textContent===e.dataset.bottle.replace(/^(?:Pre-batch|Preshh)\\s*[—–-]\\s*/,""));})()'))
        sizes=c.evaluate('(()=>{const all=[...document.querySelectorAll("[data-bottle]")];const rect=n=>all.find(b=>b.dataset.bottle===n).querySelector(".bottle-photo").getBoundingClientRect();return all.filter(b=>BAR_PRODUCT_ASSETS[b.dataset.bottle]?.dynamicLiquid).map(b=>{const r=rect(b.dataset.bottle),t=rect("Tequila blanco");return {name:b.dataset.bottle,height:r.height,ratio:r.height/t.height,bottom:r.bottom,baseline:t.bottom};});})()')
        report['sizes']=sizes
        check('All pre-batch bottles use 96% of the spirits height and share the shelf baseline',all(abs(s['ratio']-.96)<.002 and abs(s['bottom']-s['baseline'])<1 for s in sizes if s['name'].startswith(('Pre-batch','Preshh'))))
        check('Liquid and glass share one coordinate system and exactly match their bottle frame',c.evaluate('''[...document.querySelectorAll('#stock-shelf .house-preparation .bottle-photo')].every(p=>{const s=p.querySelector('svg.bottle-liquid'),a=p.getBoundingClientRect(),b=s.getBoundingClientRect();return s.querySelector('.bottle-glass-front')&&['x','y','width','height'].every(k=>Math.abs(a[k]-b[k])<.1)&&getComputedStyle(s).margin==='0px'&&getComputedStyle(s).overflow==='hidden';})'''))
        c.call('Emulation.setDeviceMetricsOverride',width=1440,height=1600,deviceScaleFactor=1,mobile=False)
        c.evaluate(r'''(()=>{const names=[...document.querySelectorAll('[data-bottle]')].filter(e=>BAR_PRODUCT_ASSETS[e.dataset.bottle]?.dynamicLiquid||['Tequila blanco','Bitter'].includes(e.dataset.bottle));const sheet=document.createElement('div');sheet.id='batch-color-sheet';sheet.style.cssText='position:absolute;inset:0;z-index:1000;background:#17241c;padding:38px;color:#f6e4c1';sheet.innerHTML='<h1 style="font:36px Georgia;margin:0 0 8px">Botanique · conteúdos e proporções</h1><p style="margin:0 0 22px">Pré-batches, xaropes e bases · tequila e bitter como referência de tamanho</p><div style="display:grid;grid-template-columns:repeat(5,1fr);gap:12px"></div>';for(const b of names){const n=b.dataset.bottle,p=BarGlassware.profile(n),card=document.createElement('figure'),sprite=b.querySelector('.bottle-sprite').cloneNode(true);sprite.querySelectorAll('[id]').forEach(e=>e.id='catalog-'+e.id);sprite.querySelectorAll('*').forEach(e=>{for(const a of [...e.attributes])if(a.value.includes('url(#'))e.setAttribute(a.name,a.value.replace(/url\(#/g,'url(#catalog-'));});card.style.cssText='margin:0;height:252px;text-align:center;background:#223228;border:1px solid #ddd2b322;border-radius:9px;padding:10px;display:flex;align-items:center;flex-direction:column;justify-content:flex-end';Object.assign(sprite.style,{height:'183px',width:'120px',filter:'drop-shadow(2px 4px 3px #0008)'});const label=sprite.querySelector('.bottle-paper');if(label)label.style.fontSize='7px';card.append(sprite);const title=document.createElement('figcaption');title.style.cssText='font:16px Georgia;margin:9px 0 5px';title.textContent=n.replace(/^(?:Pre-batch|Preshh)\s*[—–-]\s*/,'');card.append(title);const swatch=document.createElement('small');swatch.style.color='#c3cab6';swatch.textContent=p.label||'Referência';card.append(swatch);sheet.lastElementChild.append(card);}document.body.append(sheet);})()''')
        c.evaluate('''(()=>{for(const p of document.querySelectorAll('#batch-color-sheet .bottle-photo')){
          const img=p.querySelector('img');if(!img)continue;const g=BAR_PRODUCT_GEOMETRY[img.src.split('/').pop()];
          let surface=p.querySelector('.bottle-liquid');
          if(!surface){surface=document.createElementNS('http://www.w3.org/2000/svg','svg');surface.setAttribute('viewBox',g.bounds[0]+' '+g.bounds[1]+' '+(g.bounds[2]-g.bounds[0])+' '+(g.bounds[3]-g.bounds[1]));surface.style.cssText='position:absolute;inset:0;width:100%;height:100%;overflow:visible';p.prepend(surface);}
          const front=document.createElementNS('http://www.w3.org/2000/svg','image');front.setAttribute('href',img.src);front.setAttribute('width',g.width);front.setAttribute('height',g.height);surface.append(front);img.remove();
        }})()''')
        check('Every bottle photo decodes in the color comparison',c.evaluate('(async()=>{const photos=[...document.querySelectorAll("#batch-color-sheet image")];await Promise.all(photos.map(e=>{const i=new Image();i.src=e.getAttribute("href");return i.decode();}));await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return photos.length===21;})()'))
        c.screenshot('batch-colors-catalog.png');c.evaluate('document.getElementById("batch-color-sheet").remove()')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.click('[data-tab=bottles]');select('Pre-batch — Amor e Amora')
        check('The selected bottle retains its red content and relative size',c.evaluate('document.querySelector("#bottle-rest .bottle-liquid").dataset.liquidColor==="#b52230"&&getComputedStyle(document.querySelector("#bottle-rest .bottle-sprite")).getPropertyValue("--product-scale")==="0.96"'))
        a=c.point('#bottle-rest');b=c.point('#jigger-touch');c.mouse('mousePressed',a,button='left',clickCount=1)
        for i in range(1,17):
            c.mouse('mouseMoved',{k:a[k]+(b[k]-a[k])*i/16 for k in ['x','y']},button='left',buttons=1);time.sleep(.012)
        time.sleep(.45)
        check('The bottle in hand and the pouring stream both remain red',c.evaluate('document.querySelector(".hand-ghost .bottle-liquid").dataset.liquidColor==="#b52230"&&document.querySelector(".hands-pour-stream").style.getPropertyValue("--stream-color")==="rgb(181,34,48)"'))
        check('Pouring keeps the glass and liquid in the same transformed SVG',c.evaluate('!!document.querySelector(".hand-ghost .bottle-liquid .bottle-glass-front")'))
        c.mouse('mouseReleased',b,button='left',clickCount=1);time.sleep(.3)
        check('The actual dose is red inside the jigger',c.evaluate('document.querySelector("#jigger-art .jigger-fluid-stop.color").getAttribute("stop-color")==="rgb(181,34,48)"'))
        c.click('#transfer-dose');c.click('#begin-mix');c.click('#finish-mix');c.click('#strain-double')
        check('The serving glass retains the color of the poured ingredient',c.evaluate('document.querySelector("#glass-object .fluid-stop.color").getAttribute("stop-color")==="rgb(181,34,48)"'))
        c.click('#restart');c.click('#confirm-reset');recipe(25);c.click('[data-glass=balloon]');c.click('#stage-next');c.click('#service-ice')
        select('Preshh — Brisa da Serra');drag(c,'#bottle-rest','#glass-object',hold=.6)
        check('A green ready batch fills the balloon glass with green liquid',c.evaluate('document.querySelector("#glass-object .fluid-stop.color").getAttribute("stop-color")==="rgb(101,147,73)"'))
        c.screenshot('batch-colors-green-drink.png')
        for width in [390,320]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=844,deviceScaleFactor=1,mobile=True)
            check('Colored bottles fit the shelf at '+str(width)+' px',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll("#stock-shelf .house-preparation .bottle-photo")].every(e=>e.getBoundingClientRect().width<37)'))
            check('Liquid stays aligned inside each bottle at '+str(width)+' px',c.evaluate('''[...document.querySelectorAll('#stock-shelf .house-preparation .bottle-photo')].every(p=>{const a=p.getBoundingClientRect(),b=p.querySelector('.bottle-liquid').getBoundingClientRect();return ['x','y','width','height'].every(k=>Math.abs(a[k]-b[k])<.1);})'''))
        check('No JavaScript exceptions',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            try:c.screenshot('batch-colors-failure.png')
            except Exception:pass
        raise
    finally:
        (OUT/'batch-colors-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:c.call('Browser.close')
            except Exception:pass
            c.sock.close()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.terminate()
        if profile.is_relative_to(OUT.resolve()):shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False))


if __name__=='__main__':main()
