"""Rendered garnish geometry and a rigid shaker assembly under real mouse/touch gestures."""
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag


def main():
    profile=(OUT/('visuals-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9253','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={};snapshots=[]

    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name)

    def reset():
        c.click('#restart')
        if c.evaluate('document.getElementById("info-dialog").open'):c.click('#confirm-reset')
        c.evaluate('document.querySelector(".button-fallback").open=false;scrollTo({top:0,behavior:"instant"})')

    def rigid():
        return c.evaluate('''(() => {
          const a=document.getElementById('tool-assembly'),t=document.getElementById('tool-object'),l=document.getElementById('lid-object');
          const m=new DOMMatrix(getComputedStyle(a).transform),photo=t.querySelector('.shaker-body');
          return {together:l.parentElement===a&&t.parentElement===a,
            singlePhoto:getComputedStyle(photo).clipPath==='none'&&getComputedStyle(l.querySelector('img')).visibility==='hidden',
            noSeparateMotion:getComputedStyle(t).transform==='none'&&getComputedStyle(l).transform==='none',
            moved:Math.abs(m.m41)+Math.abs(m.m42)+Math.abs(m.b)};
        })()''')

    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9253/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        for width,height in [(1600,1000),(1280,720),(1024,768),(390,844)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700)
            reset();c.click('[data-glass="coupe"]');c.click('#stage-next')
            drag(c,'#lid-object','#tool-object')
            check(f'{width}px / lid closes by dragging',c.evaluate('document.getElementById("lid-object").classList.contains("lid-closed")'))
            alignment=c.evaluate('''(() => {const t=document.getElementById('tool-object').getBoundingClientRect(),l=document.getElementById('lid-object').getBoundingClientRect();return Math.abs(t.x-l.x)<1&&Math.abs(t.y-l.y)<1&&Math.abs(t.width-l.width)<1&&Math.abs(t.height*.38-l.height)<1;})()''')
            check(f'{width}px / closed lid hit area matches the actual tool dimensions',alignment)
            before=rigid();check(f'{width}px / closed shaker renders one complete photo',before['together'] and before['singlePhoto'])
            touch=width<700
            if touch:c.call('Emulation.setTouchEmulationEnabled',enabled=True,maxTouchPoints=1)
            a=c.point('#tool-object')
            if touch:c.call('Input.dispatchTouchEvent',type='touchStart',touchPoints=[a])
            else:c.mouse('mousePressed',a,button='left',clickCount=1)
            frames=[]
            for i in range(32):
                p={'x':a['x']+math.sin(i*.36)*85,'y':a['y']+math.cos(i*.36)*16}
                if touch:c.call('Input.dispatchTouchEvent',type='touchMove',touchPoints=[p])
                else:c.mouse('mouseMoved',p,button='left',buttons=1)
                time.sleep(.025)
                frames.append(rigid())
                if i==12:c.screenshot(f'visual-shake-{width}.png')
            if touch:c.call('Input.dispatchTouchEvent',type='touchEnd',touchPoints=[])
            else:c.mouse('mouseReleased',a,button='left',clickCount=1)
            if touch:c.call('Emulation.setTouchEmulationEnabled',enabled=False)
            check(f'{width}px / shaker really follows the hand',max(f['moved'] for f in frames)>8)
            check(f'{width}px / cap and body remain rigid through all shake frames',all(f['together'] and f['singlePhoto'] and f['noSeparateMotion'] for f in frames))
            for _ in range(25):
                if c.evaluate('getComputedStyle(document.getElementById("tool-assembly")).transform')=='none':break
                time.sleep(.05)
            check(f'{width}px / assembly settles on release',c.evaluate('getComputedStyle(document.getElementById("tool-assembly")).transform')=='none')
            target=c.point('#tool-object');drag(c,'#lid-object',{'x':max(18,target['x']-140),'y':target['y']-30})
            check(f'{width}px / attached cap is still removable',c.evaluate('document.getElementById("lid-object").classList.contains("lid-open")&&!document.getElementById("tool-assembly").contains(document.getElementById("lid-object"))'))
            open_size=c.evaluate('''(() => {const a=document.getElementById('tool-assembly'),i=document.querySelector('#lid-object>img');return Math.abs(parseFloat(getComputedStyle(i).height)-a.offsetHeight)<1;})()''')
            check(f'{width}px / loose lid keeps the same scale as the body',open_size)
            drag(c,'#lid-object','#tool-object');c.screenshot(f'visual-closed-{width}.png')
            check(f'{width}px / cap fits after reopening',rigid()['singlePhoto'])
            if not c.evaluate('!!document.getElementById("hold-mix")'):c.click('#stage-next')
            p=c.point('#hold-mix');c.mouse('mousePressed',p,button='left',clickCount=1);time.sleep(.17)
            check(f'{width}px / button alternative also moves the complete assembly',rigid()['together'] and rigid()['noSeparateMotion'])
            c.mouse('mouseReleased',p,button='left',clickCount=1)

        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=900,deviceScaleFactor=1,mobile=False)
        glasses=c.evaluate('BarEngine.GLASSES.map(g=>g.id)');garnishes=c.evaluate('BarEngine.GARNISHES')
        for glass in glasses:
            reset();c.click('[data-glass='+json.dumps(glass)+']');c.click('#stage-next')
            c.click('[data-bottle="Vodka Verve"]');c.hold('#hold-pour',1);c.click('#transfer-dose')
            for _ in range(3):c.click('#stage-next')
            for garnish in garnishes:
                if c.evaluate('!document.getElementById("clear-garnish").disabled'):c.click('#clear-garnish')
                selector='[data-garnish='+json.dumps(garnish['id'])+']'
                if glass=='coupe' and garnish['id']=='orange-peel':drag(c,selector,'#glass-object')
                else:c.click(selector)
                geometry=c.evaluate('''(() => {
                  const group=document.querySelector('#glass-object [data-glass-garnish]');if(!group)return null;
                  const r=group.getBoundingClientRect(),cup=document.getElementById('glass-object').getBoundingClientRect();
                  return {id:group.dataset.glassGarnish,width:r.width,height:r.height,
                    nearby:r.left>=cup.left-30&&r.right<=cup.right+30&&r.top>=cup.top-30&&r.bottom<=cup.bottom+30,
                    pathsValid:[...group.querySelectorAll('path')].every(p=>Number.isFinite(p.getTotalLength())&&p.getTotalLength()>0)};
                })()''')
                check(f'{glass} / {garnish["id"]} / visible garnish on the glass',geometry and geometry['id']==garnish['id'] and geometry['width']>1 and geometry['height']>1 and geometry['nearby'] and geometry['pathsValid'])
                if glass=='coupe':snapshots.append({'name':garnish['name'],'svg':c.evaluate('document.querySelector("#glass-object>svg").outerHTML')})
            c.click('#clear-garnish');c.click('[data-garnish="orange-peel"]');c.click('[data-garnish="cherry"]')
            check(f'{glass} / multiple garnishes remain visible together',c.evaluate('document.querySelectorAll("#glass-object [data-glass-garnish]").length===2'))
            c.click('#clear-garnish')
            check(f'{glass} / removing garnish clears its artwork',c.evaluate('document.querySelectorAll("#glass-object [data-glass-garnish]").length===0'))

        c.call('Emulation.setDeviceMetricsOverride',width=1400,height=1200,deviceScaleFactor=1,mobile=False)
        c.evaluate('''(() => {const panel=document.createElement('div');panel.id='garnish-contact-sheet';panel.style.cssText='position:absolute;inset:0 0 auto;z-index:1000;background:#17241a;padding:24px;min-height:100vh;color:#eedfc0';panel.innerHTML='<h1 style="font:32px Georgia;margin:0 0 20px">Guarnições aplicadas ao copo</h1><div id="visual-cards" style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px"></div>';document.body.append(panel);})()''')
        c.evaluate('document.getElementById("visual-cards").innerHTML='+json.dumps(''.join('<figure style="margin:0;padding:12px;text-align:center;border:1px solid #6b714a;border-radius:6px;background:#223425"><div style="height:190px">'+s['svg'].replace('<svg ','<svg style="width:140px;height:190px;overflow:visible" ',1)+'</div><figcaption style="font:14px Georgia">'+s['name']+'</figcaption></figure>' for s in snapshots),ensure_ascii=False))
        c.screenshot('visual-garnishes.png')
        check('No runtime errors during visual gestures and rendering',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:c.screenshot('visuals-failure.png')
        raise
    finally:
        report['checks']=checks
        (OUT/'visuals-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)


if __name__=='__main__':main()
