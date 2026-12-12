"""Reproduce the balloon-glass collapse during preparation directly in the glass."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT
from hands_test import drag


def main():
    profile=(OUT/('balloon-layout-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe',
        '--headless=new','--no-sandbox','--disable-gpu','--no-first-run',
        '--disable-background-networking','--remote-debugging-port=9273',
        '--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None
    report={'checks':[], 'layouts':[]}
    def check(name,value):
        if not value:raise AssertionError(name)
        report['checks'].append(name)
        print(name,flush=True)
    def layout(label):
        result=c.evaluate('''(()=>{
          const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,bottom:r.bottom,right:r.right};};
          const bench=document.querySelector('.workbench');
          const stations=[...bench.children].filter(e=>e.matches('.station')&&getComputedStyle(e).display!=='none');
          return {width:innerWidth,height:innerHeight,tool:document.querySelector('.layout').dataset.tool,
            rows:getComputedStyle(bench).gridTemplateRows,bench:rect(bench),
            stations:stations.map(rect),glass:rect(document.getElementById('glass-object')),
            svg:rect(document.querySelector('#glass-object>svg')),
            imageType:document.querySelector('#glass-object>svg').dataset.glassType,
            stockBottom:document.querySelector('.shelf-wrap').getBoundingClientRect().bottom,
            stockVisible:getComputedStyle(document.querySelector('.shelf-wrap')).display!=='none',
            scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight};
        })()''')
        report['layouts'].append({'label':label,**result})
        rows=result['stations']
        check(label+' / all recipients stay on one row',max(r['y'] for r in rows)-min(r['y'] for r in rows)<2)
        check(label+' / vessels retain their left-to-right positions',all(rows[i]['right']<=rows[i+1]['x']+1 for i in range(len(rows)-1)))
        check(label+' / glass retains its full size',result['glass']['height']>=(95 if result['width']<=760 else 145))
        check(label+' / glass SVG fills its control',result['svg']['height']>=result['glass']['height']*.95 and result['svg']['width']>=result['glass']['width']*.95)
        if result['stockVisible']:
            check(label+' / vessels stay below the bottle shelf',min(r['y'] for r in rows)>=result['stockBottom']-1)
        check(label+' / no horizontal page overflow',result['scrollWidth']<=result['width'])
        return result
    def reset(index,glass='balloon',tool='glass'):
        c.click('#restart')
        if c.evaluate('document.getElementById("info-dialog").open'):c.click('#confirm-reset')
        c.evaluate('document.getElementById("recipe-picker").value='+json.dumps(str(index))+';document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        c.click('[data-glass='+glass+']')
        if c.evaluate('document.querySelector(".layout").dataset.tool')!=tool:
            c.click('#glass-object' if tool=='glass' else '#'+tool+'-rest')
        c.click('#stage-next')
    try:
        for _ in range(70):
            try:
                pages=json.load(urllib.request.urlopen('http://127.0.0.1:9273/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Emulation.setDeviceMetricsOverride',width=1920,height=1080,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        c.click('#training')
        reset(18)
        c.click('#service-ice')
        c.screenshot('balloon-layout-initial.png')
        layout('Balloon glass with ice / 1920px')
        for width,height in [(1366,852),(1280,720),(768,844),(390,844),(320,844)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700)
            time.sleep(.2)
            layout(f'Balloon glass with ice / {width}px')
            if width in (1366,390):c.screenshot(f'balloon-layout-{width}.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        for method in ['shaker','mixing','glass']:
            reset(0,tool=method)
            layout('Balloon glass / '+method)
        for index,glass in [(18,'balloon'),(19,'balloon'),(25,'balloon'),(6,'aperol')]:
            reset(index,glass)
            drag(c,'[data-prop=ice]','#glass-object')
            name=c.evaluate('BAR_RECIPES['+str(index)+'].ing.find(i=>!/^Gelo/.test(i[0]))[0]')
            c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']')
            drag(c,'#bottle-rest','#glass-object',hold=.3)
            result=layout('Recipe '+str(index)+' / after pouring')
            check('Recipe '+str(index)+' / cup type remains correct',result['imageType']==glass)
            c.click('#stage-next')
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='mix':
                time.sleep(.35)
                layout('Recipe '+str(index)+' / light stirring')
                c.click('#finish-mix')
            layout('Recipe '+str(index)+' / finishing')
        check('No runtime exceptions',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:c.screenshot('balloon-layout-failure.png')
        raise
    finally:
        (OUT/'balloon-layout-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')}),flush=True)


if __name__=='__main__':main()
