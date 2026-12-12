"""Exercise grouped stock, generated tools and circular mixing with real pointer input."""
import json
import math
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT, ENGINE_TEST
from hands_test import drag


def main():
    profile = (OUT / ('bar-details-profile-' + str(time.time_ns()))).resolve()
    proc = subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe',
        '--headless=new', '--no-sandbox', '--disable-gpu', '--no-first-run',
        '--disable-background-networking', '--remote-debugging-port=9269',
        '--user-data-dir=' + str(profile), 'about:blank'], stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    c = None
    report = {'checks': []}

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        report['checks'].append(name)
        print(name, flush=True)

    def seconds():
        return c.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))')

    def circle(turns, touch=False, recipient='tool-object',record=False):
        poses=[]
        o = c.evaluate('''(()=>{const r=document.getElementById('''+json.dumps(recipient)+''').getBoundingClientRect();
          return {x:r.x+r.width/2,y:r.y+r.height*.61,radius:Math.max(34,Math.min(62,r.width*.34))};})()''')
        a = c.point('#spoon-object')
        if touch:
            c.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[a])
        else:
            c.mouse('mousePressed', a, button='left', clickCount=1)
        for i in range(round(turns*42)+2):
            angle = i*math.tau/42
            p = {'x': o['x']+math.cos(angle)*o['radius'], 'y': o['y']+math.sin(angle)*o['radius']}
            if touch:
                c.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[p])
            else:
                c.mouse('mouseMoved', p, button='left', buttons=1)
            time.sleep(.025)
            if record and i%10==0:
                poses.append(c.evaluate('(()=>{const p=document.getElementById("spoon-object"),v=p.querySelector(".spoon-visual");return {transform:getComputedStyle(p).transform,roll:getComputedStyle(v).transform,x:parseFloat(p.style.getPropertyValue("--stir-x")),light:p.style.getPropertyValue("--spoon-light")};})()'))
        if touch:
            c.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
        else:
            c.mouse('mouseReleased', p, button='left', clickCount=1)
        return poses

    try:
        for _ in range(70):
            try:
                pages = json.load(urllib.request.urlopen('http://127.0.0.1:9269/json', timeout=1))
                break
            except OSError:
                time.sleep(.1)
        c = CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable')
        c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride', width=1280, height=850, deviceScaleFactor=1, mobile=False)
        c.call('Page.navigate', url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):
                break
            time.sleep(.05)
        report['checks'].extend(c.evaluate(ENGINE_TEST))
        check('Every built recipe can start the spoon minigame even without a mixing duration',c.evaluate('''BAR_RECIPES.filter(r=>BarEngine.spec(r).method==='glass').every(r=>{const g=new BarEngine.DrinkGame(r);g.glass=g.spec.glass;g.start();g.beginStir();return g.stage==='mix'&&g.duration>=3;})'''))
        c.click('#training')
        c.evaluate('document.getElementById("recipe-picker").value="22";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass=low]')
        c.click('#stage-next')
        check('Every bottle appears once across six named categories', c.evaluate('''(()=>{
          const buttons=[...document.querySelectorAll('#stock-shelf [data-bottle]')];
          const expected=new Set(BAR_RECIPES.flatMap(r=>r.ing.filter(i=>['ml','dash'].includes(i[2])||i[1]===null).map(i=>i[0])));
          return document.querySelectorAll('.bottle-category').length===6&&buttons.length===expected.size&&new Set(buttons.map(b=>b.dataset.bottle)).size===expected.size;
        })()'''))
        check('Rum, pre-batches and syrups have the expected categories', c.evaluate('''
          document.querySelector('[data-bottle="Rum Bacardi"]').closest('section').dataset.category==='spirits'&&
          document.querySelector('[data-bottle="Pre-batch — Old Mate"]').closest('section').dataset.category==='batches'&&
          document.querySelector('[data-bottle="Xarope simples"]').closest('section').dataset.category==='syrups'
        '''))
        check('Bottle spacing is compact', c.evaluate('document.querySelector(".bottle-cluster .stock-item").getBoundingClientRect().width<50'))
        c.mouse('mouseMoved', {'x': 10, 'y': 20})
        before = c.evaluate('document.querySelector(".bottle-cluster .bottle-sprite").getBoundingClientRect().top')
        c.mouse('mouseMoved', c.point('.bottle-cluster .stock-item'))
        time.sleep(.25)
        check('Hover lifts the bottle and displays its name and category', c.evaluate('''
          !document.getElementById('stock-tooltip').hidden&&document.getElementById('stock-tooltip').textContent.includes('Destilados')&&
          getComputedStyle(document.querySelector('.bottle-cluster .stock-item')).zIndex==='10'&&
          getComputedStyle(document.getElementById('stock-tooltip')).display!=='none'&&document.getElementById('stock-tooltip').getBoundingClientRect().width>30
        ''') and c.evaluate('document.querySelector(".bottle-cluster .bottle-sprite").getBoundingClientRect().top') < before-5)
        c.screenshot('bar-categories-desktop.png')
        c.mouse('mouseMoved', {'x': 10, 'y': 20})
        check('Leaving the shelf dismisses the tooltip', c.evaluate('document.getElementById("stock-tooltip").hidden'))
        c.evaluate('document.querySelector(".bottle-cluster .stock-item").focus()')
        check('Keyboard focus also describes the bottle', c.evaluate('!document.getElementById("stock-tooltip").hidden'))
        c.evaluate('document.activeElement.blur();document.getElementById("stock-search").value="xaropes";document.getElementById("stock-search").dispatchEvent(new Event("input"))')
        check('Searching a category retains matching grouped bottles', c.evaluate('document.querySelectorAll(".bottle-category").length===1&&document.querySelector(".bottle-category").dataset.category==="syrups"'))
        c.evaluate('document.getElementById("stock-search").value="";document.getElementById("stock-search").dispatchEvent(new Event("input"))')
        check('Empty mixing glass has two PNG layers and no spoon', c.evaluate('''
          document.querySelectorAll('#mixing-rest .glass-png').length===2&&document.getElementById('spoon-object').hidden&&
          !document.querySelector('#mixing-rest img')&&getComputedStyle(document.querySelector('#mixing-rest .glass-interior')).transform==='none'
        '''))
        check('Generated mixing glass foreground has a clear center', c.evaluate('BAR_UTENSILS["mixing-glass-front"].center_alpha<5'))
        check('All eight generated PNG assets load', c.evaluate('''(async()=>{
          await Promise.all(Object.values(BAR_UTENSILS).map(a=>{const i=new Image();i.src='assets/utensils/'+a.file;return i.decode();}));return Object.keys(BAR_UTENSILS).length===8;
        })()'''))
        check('Tray uses generated spoon, muddler, salt and scoop sprites', c.evaluate('''
          ['spoon','muddler','salt','ice'].every(p=>document.querySelector('[data-prop="'+p+'"] image').getAttribute('href').includes('utensils/'))
        '''))
        c.screenshot('bar-empty-mixing.png')
        c.click('[data-bottle="Pre-batch — Old Mate"]')
        c.hold('#hold-pour', .3)
        drag(c,'#jigger-touch','#mixing-rest')
        c.evaluate('document.querySelector(".button-fallback").open=false')
        drag(c, '[data-prop=ice]', '#tool-object')
        drag(c, '[data-prop=spoon]', '#tool-object')
        check('Placing the spoon starts the circular minigame', c.evaluate('!document.querySelector(".stir-minigame").hidden&&!document.querySelector(".stir-orbit").hidden'))
        a = c.point('#spoon-object')
        c.mouse('mousePressed', a, button='left', clickCount=1)
        time.sleep(.25)
        c.mouse('mouseReleased', a, button='left', clickCount=1)
        check('Holding the spoon still earns no mixing time', seconds()==0)
        o = c.evaluate('(()=>{const r=document.getElementById("tool-object").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height*.61}})()')
        c.mouse('mousePressed', c.point('#spoon-object'), button='left', clickCount=1)
        for i in range(24):
            c.mouse('mouseMoved', {'x':o['x']+(-1 if i%2 else 1)*45, 'y':o['y']}, button='left', buttons=1)
            time.sleep(.02)
        c.mouse('mouseReleased', o, button='left', clickCount=1)
        check('Straight back-and-forth motion cannot impersonate circles', seconds()==0)
        poses=circle(3,record=True)
        report['spoon_animation_samples']=poses
        report['runtime_exceptions']=c.exceptions
        check('Stirring animates both the circular spoon pose and its turning reflection',len({p['transform'] for p in poses})>4 and len({p['roll'] for p in poses})>3)
        check('Complete circles increase progress and count completed turns', seconds()>1 and c.evaluate('document.querySelector(".stir-minigame strong").textContent.startsWith("3 ")'))
        check('Mixing glass stays fixed while the spoon moves', c.evaluate('getComputedStyle(document.getElementById("tool-assembly")).transform')=='none')
        frozen = seconds()
        time.sleep(.25)
        check('Progress stops immediately when the spoon is released', seconds()==frozen)
        time.sleep(.35)
        settled=c.evaluate('getComputedStyle(document.getElementById("spoon-object")).transform')
        time.sleep(.15)
        check('The spoon settles to a stationary rest pose after release',c.evaluate('getComputedStyle(document.getElementById("spoon-object")).transform')==settled)
        check('The spoon bowl is placed inside the mixing glass',c.evaluate('(()=>{const p=document.getElementById("spoon-object"),r=p.getBoundingClientRect(),g=document.getElementById("tool-object").getBoundingClientRect();return r.top+r.height*.936>g.top&&r.top+r.height*.936<g.bottom;})()'))
        a=c.point('#hold-mix');c.mouse('mousePressed',a,button='left',clickCount=1);time.sleep(.14)
        first=c.evaluate('getComputedStyle(document.getElementById("spoon-object")).transform');time.sleep(.18)
        check('The alternative hold control also animates the spoon',c.evaluate('getComputedStyle(document.getElementById("spoon-object")).transform')!=first)
        c.mouse('mouseReleased',a,button='left',clickCount=1)
        c.evaluate('document.querySelector(".button-fallback").open=false')
        c.screenshot('bar-circular-mixing.png')
        for width, height in [(390,844),(768,844)]:
            c.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1, mobile=width<700)
            time.sleep(.35)
            check(f'Circular guide fits on {width}px screens', c.evaluate('''(()=>{const r=document.querySelector('.stir-orbit').getBoundingClientRect();return document.documentElement.scrollWidth<=innerWidth&&r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight;})()'''))
            if width==390:
                start = seconds()
                circle(2, touch=True)
                check('Touch circles also count mixing time', seconds()>start+.3)
                c.screenshot('bar-circular-mobile.png')
        c.call('Emulation.setDeviceMetricsOverride', width=1280, height=850, deviceScaleFactor=1, mobile=False)
        circle(10)
        check('Drawing circles completes the minigame and advances to straining', c.evaluate('document.querySelector(".layout").dataset.focus==="strain"'))
        check('Completed mixing hides the circular guide and spoon', c.evaluate('document.querySelector(".stir-orbit").hidden&&document.querySelector(".stir-minigame").hidden&&document.getElementById("spoon-object").hidden'))
        c.click('#restart');c.click('#confirm-reset')
        c.evaluate('document.getElementById("recipe-picker").value="26";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass=low]');c.click('#stage-next')
        c.click('[data-bottle="Vodka Verve"]');c.hold('#hold-pour',.3);c.click('#transfer-dose')
        drag(c,'[data-prop=spoon]','#glass-object')
        check('A built recipe without a prescribed stir opens the minigame in the serving glass',c.evaluate('document.querySelector(".layout").dataset.stage==="mix"&&!document.querySelector(".stir-orbit").hidden&&document.getElementById("spoon-object").parentElement.classList.contains("glass-station")&&document.getElementById("mix-seconds").nextElementSibling.textContent.includes("3")'))
        a=c.point('#spoon-object');c.mouse('mousePressed',a,button='left',clickCount=1)
        time.sleep(.25);c.mouse('mouseReleased',a,button='left',clickCount=1)
        check('Holding the spoon still in the serving glass earns no progress',seconds()==0)
        o=c.point('#glass-object');c.mouse('mousePressed',c.point('#spoon-object'),button='left',clickCount=1)
        for i in range(24):
            c.mouse('mouseMoved',{'x':o['x']+(-1 if i%2 else 1)*45,'y':o['y']},button='left',buttons=1);time.sleep(.02)
        c.mouse('mouseReleased',o,button='left',clickCount=1)
        check('Straight motions in the serving glass do not count as circles',seconds()==0)
        poses=circle(2,recipient='glass-object',record=True)
        check('The serving-glass spoon has the same animated circular motion',len({p['transform'] for p in poses})>4 and len({p['roll'] for p in poses})>3)
        check('Complete circles count in the serving glass too',seconds()>.3)
        check('The serving glass remains fixed while stirring',c.evaluate('getComputedStyle(document.getElementById("glass-object")).transform')=='none')
        check('The spoon bowl stays inside the serving glass',c.evaluate('(()=>{const p=document.getElementById("spoon-object"),r=p.getBoundingClientRect(),g=document.getElementById("glass-object").getBoundingClientRect();return r.top+r.height*.936>g.top&&r.top+r.height*.936<g.bottom;})()'))
        frozen=seconds();time.sleep(.25)
        check('Releasing the spoon pauses the serving-glass minigame',seconds()==frozen)
        c.screenshot('bar-circular-serving-glass.png')
        circle(4,recipient='glass-object')
        check('Completing the serving-glass minigame advances directly to garnish',c.evaluate('document.querySelector(".layout").dataset.stage==="finish"&&document.getElementById("spoon-object").hidden&&document.querySelector(".stir-orbit").hidden'))
        c.click('#restart');c.click('#confirm-reset')
        c.evaluate('document.getElementById("recipe-picker").value="17";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass=balloon]');c.click('#stage-next')
        c.click('[data-bottle="Pre-batch — Tropical"]');c.hold('#hold-pour',.3)
        drag(c,'[data-prop=spoon]','#glass-object')
        check('Ready pre-batches can also be stirred in their serving glass',c.evaluate('document.querySelector(".layout").dataset.stage==="mix"&&!document.getElementById("spoon-object").hidden'))
        c.call('Emulation.setDeviceMetricsOverride',width=390,height=844,deviceScaleFactor=1,mobile=True)
        time.sleep(.2)
        circle(2,touch=True,recipient='glass-object')
        check('Touch circles work in the balloon serving glass',seconds()>.3)
        c.screenshot('bar-circular-serving-mobile.png')
        c.call('Emulation.setDeviceMetricsOverride',width=320,height=844,deviceScaleFactor=1,mobile=True)
        check('The serving-glass circular guide fits a 320px screen',c.evaluate('(()=>{const r=document.querySelector(".stir-orbit").getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&document.documentElement.scrollWidth<=innerWidth;})()'))
        c.call('Emulation.setEmulatedMedia',features=[{'name':'prefers-reduced-motion','value':'reduce'}])
        time.sleep(.35)
        poses=circle(1.5,touch=True,recipient='glass-object',record=True)
        check('Reduced-motion mode keeps spoon travel small and disables changing reflections',poses and max(abs(p['x']) for p in poses)<4 and all(p['light']=='1' for p in poses))
        check('No JavaScript exceptions', not c.exceptions)
        report['passed'] = True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:
            c.screenshot('bar-details-failure.png')
        raise
    finally:
        (OUT/'bar-details-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:
                c.call('Browser.close')
            except Exception:
                pass
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():
            shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')}),flush=True)


if __name__=='__main__':
    main()
