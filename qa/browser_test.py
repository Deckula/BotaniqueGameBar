"""Browser QA using Chrome DevTools Protocol and Python's standard library."""
from pathlib import Path
import base64
import hashlib
import json
import math
import os
import socket
import shutil
import struct
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'qa' / 'output'
OUT.mkdir(parents=True, exist_ok=True)


class CDP:
    def __init__(self, url, auto_start=True):
        self.auto_start=auto_start
        from urllib.parse import urlparse
        parsed = urlparse(url)
        self.sock = socket.create_connection((parsed.hostname, parsed.port), timeout=45)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f'GET {parsed.path} HTTP/1.1\r\nHost: {parsed.netloc}\r\n'
                           f'Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n'
                           'Sec-WebSocket-Version: 13\r\n\r\n').encode())
        data = b''
        while not data.endswith(b'\r\n\r\n'):
            data += self.sock.recv(1)
        assert data.split(b'\r\n',1)[0].startswith(b'HTTP/1.1 101 '), data
        self.next_id = 0
        self.exceptions = []

    def read(self, count):
        data = b''
        while len(data) < count:
            part = self.sock.recv(count-len(data))
            if not part:
                raise EOFError('Chrome closed the connection')
            data += part
        return data

    def receive(self):
        data = b''
        while True:
            first, second = self.read(2)
            length = second & 127
            if length == 126:
                length = struct.unpack('!H', self.read(2))[0]
            elif length == 127:
                length = struct.unpack('!Q', self.read(8))[0]
            mask = self.read(4) if second & 128 else None
            part = self.read(length)
            if mask:
                part = bytes(c ^ mask[i % 4] for i, c in enumerate(part))
            data += part
            if first & 128:
                return json.loads(data)

    def call(self, method, **params):
        self.next_id += 1
        call_id = self.next_id
        payload = json.dumps({'id':call_id, 'method':method, 'params':params}).encode()
        mask = os.urandom(4)
        header = bytes([129])
        if len(payload) < 126:
            header += bytes([128 | len(payload)])
        elif len(payload) < 65536:
            header += bytes([128 | 126]) + struct.pack('!H', len(payload))
        else:
            header += bytes([128 | 127]) + struct.pack('!Q', len(payload))
        self.sock.sendall(header + mask + bytes(c ^ mask[i % 4] for i,c in enumerate(payload)))
        while True:
            response = self.receive()
            if response.get('method') == 'Runtime.exceptionThrown':
                self.exceptions.append(response['params']['exceptionDetails'])
            if response.get('id') == call_id:
                if 'error' in response:
                    raise RuntimeError(response['error'])
                return response.get('result', {})

    def evaluate(self, expression):
        # Existing gameplay suites enter silently in a window after genuine preloading.
        # Startup/fullscreen tests opt out and exercise the visible entrance themselves.
        if self.auto_start:
            prepared=self.call('Runtime.evaluate',expression='(async()=>{if(window.BarBoot&&!BarBoot.playing){const ready=await BarBoot.ready;if(!ready)throw Error("Bar resources failed: "+JSON.stringify(BarBoot.getState()));BarBoot.start({fullscreen:false,audio:false});}return true;})()',returnByValue=True,awaitPromise=True)
            if 'exceptionDetails' in prepared:raise RuntimeError(prepared['exceptionDetails'])
        result = self.call('Runtime.evaluate', expression=expression, returnByValue=True, awaitPromise=True)
        if 'exceptionDetails' in result:
            raise RuntimeError(result['exceptionDetails'])
        return result.get('result', {}).get('value')

    def click(self, selector):
        return self.evaluate(f'''(() => {{const e=document.querySelector({json.dumps(selector)}); if(!e)throw Error('Missing '+{json.dumps(selector)}); if(e.disabled)throw Error('Disabled '+{json.dumps(selector)}); e.click(); return true;}})()''')

    def point(self, selector):
        return self.evaluate(f'''(() => {{const el=document.querySelector({json.dumps(selector)});if(!el)throw Error('Missing '+{json.dumps(selector)});for(let parent=el.parentElement;parent;parent=parent.parentElement)if(parent.tagName==='DETAILS')parent.open=true;let r=el.getBoundingClientRect();if(r.top<0||r.bottom>innerHeight){{el.scrollIntoView({{block:'center',behavior:'instant'}});r=el.getBoundingClientRect();}}return {{x:r.x+r.width/2,y:r.y+r.height/2}};}})()''')

    def mouse(self, kind, point, **extra):
        self.call('Input.dispatchMouseEvent', type=kind, x=point['x'], y=point['y'], **extra)

    def hold(self, selector, duration):
        p = self.point(selector)
        self.mouse('mousePressed', p, button='left', clickCount=1)
        time.sleep(duration)
        self.mouse('mouseReleased', p, button='left', clickCount=1)

    def screenshot(self, filename):
        data = self.call('Page.captureScreenshot', format='png', captureBeyondViewport=True)
        (OUT / filename).write_bytes(base64.b64decode(data['data']))


ENGINE_TEST = r'''(() => {
  const {DrinkGame,spec,GLASSES}=BarEngine, results=[];
  function check(test, condition, details='') { if(!condition)throw Error(test+': '+details); results.push(test); }
  for(const recipe of BAR_RECIPES) {
    const g=new DrinkGame(recipe),s=g.spec;
    g.glass=s.glass;g.tool=s.method;g.chilled=s.chill;
    if(s.garnish.includes('salt'))g.addGarnish('salt');
    check(recipe.name+' / start',!g.start());
    if(s.muddle){g.add('Limão',1);if(s.sugarTarget)g.add(BarEngine.SUGAR,s.sugarTarget);g.add('Xarope simples',20);for(let i=0;i<6;i++)check(recipe.name+' / muddle '+i,!g.muddle());}
    if(s.servingIce){g.glassIce=true;g.largeIce=s.largeIce;}
    for(const [name,q,unit] of s.ingredients) {
      if(g.amounts[name])continue;
      g.add(name,q===null?g.fillTarget-g.total:q);
    }
    check(recipe.name+' / ingredients',!g.beginMix(),JSON.stringify(g.missing));
    if(s.seconds){
      if(s.method==='shaker')g.closed=true;
      if(s.dry){for(let i=0;i<100;i++) {if(!g.dryPhase)break;g.tick(.1);}check(recipe.name+' / dry shake',!g.dryPhase);}
      if(s.method!=='glass')g.prepIce=true;
      for(let i=0;i<300&&!g.ready;i++)g.tick(.1);
      check(recipe.name+' / active preparation',g.ready);
      check(recipe.name+' / finish mixing',!g.finishMix());
      if(s.method!=='glass')g.strain(s.doubleStrain?'double':'single');
    }
    for(const id of s.garnish)g.addGarnish(id);
    const result=g.evaluate();
    check(recipe.name+' / perfect score',result.score===100,JSON.stringify(result));
  }
  const dry=new DrinkGame(BAR_RECIPES.find(r=>r.name==='Mar-íntimo'));
  check('Mar-íntimo / hidden garnishes',dry.spec.garnish.join(',')==='bitter-drop,orange-aroma');
  dry.stage='mix';dry.closed=true;dry.prepIce=true;dry.tick(.15);
  check('Dry shake permits ice and records the mistake',dry.dryTime>0&&dry.mistakes.has('dry-shake-ice'));
  dry.prepIce=false;dry.closed=false;dry.tick(.15);check('Open shaking records the mistake',dry.mistakes.has('open-shaker'));
  const c=new DrinkGame(BAR_RECIPES[0]);c.glass='low';c.tool='glass';c.add('Vodka Verve',90);c.add('Rum Verve',10);
  check('Wrong drink receives penalty',c.evaluate().score<40);
  check('Missing ingredients do not block preparation',!c.beginMix()&&c.stage==='mix');
  const caipi=new DrinkGame(BAR_RECIPES.find(r=>r.name==='Caipirinha'));
  check('Empty muddling is recorded',!caipi.muddle()&&caipi.mistakes.has('muddle-empty'));
  caipi.add('Limão',1);caipi.add('Xarope simples',20);caipi.glassIce=true;
  check('Muddling after ice is recorded',!caipi.muddle()&&caipi.mistakes.has('muddle-order'));
  const old=new DrinkGame(BAR_RECIPES.find(r=>r.name==='Old Fashioned'));
  check('Old Fashioned / two garnishes',old.spec.garnish.length===2);
  const mule=new DrinkGame(BAR_RECIPES.find(r=>r.name==='Moscow Mule'));
  check('Moscow Mule / two garnishes',mule.spec.garnish.includes('lemon')&&mule.spec.garnish.includes('ginger-foam'));
  check('All 28 recipes present',BAR_RECIPES.length===28);
  check('All bottle colors preserved',Object.keys(BAR_COLORS).length===40);
  check('All photos load',Array.from(document.images).every(i=>!i.src||i.complete));
  return results;
})()'''


def main():
    chrome = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
    if not chrome.exists():
        chrome = Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
    original_hash = hashlib.sha256((ROOT/'Guia_Drinks_Bar.html').read_bytes()).hexdigest()
    profile = (OUT / ('browser-profile-'+str(time.time_ns()))).resolve()
    proc = subprocess.Popen([str(chrome), '--headless=new', '--no-sandbox', '--disable-gpu', '--no-first-run',
                             '--no-default-browser-check', '--disable-background-networking',
                             '--remote-debugging-port=9237', f'--user-data-dir={profile}',
                             'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    cdp = None
    report = {'checks':[], 'original_sha256':original_hash}
    try:
        pages = None
        for _ in range(100):
            if proc.poll() is not None:
                raise RuntimeError('Browser exited early: '+str(proc.returncode))
            try:
                with urllib.request.urlopen('http://127.0.0.1:9237/json', timeout=1) as response:
                    pages = json.load(response)
                break
            except OSError:
                time.sleep(.1)
        if not pages:
            raise RuntimeError('Browser did not start')
        cdp = CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        cdp.call('Page.enable'); cdp.call('Runtime.enable')
        cdp.call('Emulation.setDeviceMetricsOverride', width=1440, height=1080, deviceScaleFactor=1, mobile=False)
        cdp.call('Page.navigate', url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if cdp.evaluate('document.readyState === "complete" && !!window.BarEngine'):
                break
            time.sleep(.05)
        cdp.click('#training')
        cdp.evaluate('document.getElementById("recipe-picker").value="0";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        cdp.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        report['checks'] += cdp.evaluate(ENGINE_TEST)
        media=cdp.evaluate('(async()=>{const imgs=[...document.images];return await Promise.all(imgs.map(async i=>{try{await i.decode();return {src:i.getAttribute("src"),ok:i.naturalWidth>0}}catch{return {src:i.getAttribute("src"),ok:false}}}))})()')
        assert all(i['ok'] for i in media), media
        report['checks'].append('All initial realistic bottle and tool assets decode successfully')
        cdp.screenshot('desktop.png')
        assert cdp.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'Desktop overflow'
        report['checks'].append('Desktop no horizontal overflow')
        cdp.click('#choose-glass');cdp.click('[data-glass="coupe"]');cdp.click('#chill-glass');cdp.click('#start-drink')
        cdp.click('[data-bottle="Vodka Verve"]')
        cdp.hold('#hold-pour', .75)
        dose = cdp.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')
        assert 10 < dose < 20, f'Hold duration dose incorrect: {dose}'
        frozen = dose
        time.sleep(.2)
        assert cdp.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))') == frozen, 'Pour did not stop'
        report['checks'].append('Real pointer hold controls dose and release stops it')
        cdp.click('[data-bottle="Gin Verve"]')
        assert cdp.evaluate('document.querySelector("[data-bottle=\\\"Gin Verve\\\"]").getAttribute("aria-pressed")==="true"')
        report['checks'].append('Bottle swap with a filled doser is allowed')
        cdp.click('#transfer-dose')
        assert 'Vodka Verve' in cdp.evaluate('document.getElementById("mixture-list").textContent')
        report['checks'].append('Measured dose transfers to mixture')
        cdp.click('[data-bottle="Vodka Verve"]')
        start=cdp.point('#bottle-rest');p=cdp.point('#jigger-touch')
        cdp.mouse('mousePressed',start,button='left',clickCount=1)
        for i in range(1,12):
            cdp.mouse('mouseMoved',{k:start[k]+(p[k]-start[k])*i/11 for k in ['x','y']},button='left',buttons=1)
            time.sleep(.012)
        time.sleep(.3)
        assert cdp.evaluate('document.getElementById("bar-scene").classList.contains("is-pouring")')
        cdp.screenshot('pouring.png')
        cdp.mouse('mouseReleased',p,button='left',clickCount=1)
        assert cdp.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')>3
        cdp.click('#empty-dose')
        report['checks'].append('A dragged bottle doses over the jigger and stops on release')
        assert cdp.evaluate('!document.getElementById("stage-next").disabled')
        report['checks'].append('Player can advance with missing ingredients')
        # Complete a real UI recipe, including shake and serving.
        for name in ['Xarope de Cranberry','Suco de limão','Licor de laranja']:
            cdp.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');cdp.hold('#hold-pour',.2);cdp.click('#transfer-dose')
        cdp.click('#begin-mix');cdp.click('#prep-ice');cdp.click('#toggle-lid')
        cdp.hold('#hold-mix', .3)
        assert cdp.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))') > 0
        report['checks'].append('Accessible mixing uses active hold time')
        point=cdp.point('#tool-object')
        cdp.mouse('mousePressed', point, button='left', clickCount=1)
        for i in range(24):
            cdp.mouse('mouseMoved', {'x':point['x']+math.sin(i*.7)*52,'y':point['y']}, button='left',buttons=1)
            time.sleep(.025)
        cdp.mouse('mouseReleased',point,button='left',clickCount=1)
        assert cdp.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))') > .5
        report['checks'].append('Real side-to-side pointer gesture advances shaking')
        # The remainder is held in real time to validate the 12-second recipe.
        cdp.hold('#hold-mix',12)
        assert cdp.evaluate('!document.getElementById("finish-mix").disabled')
        cdp.click('#finish-mix');cdp.click('#strain-single');cdp.click('[data-garnish="orange-peel"]');cdp.click('#serve-drink')
        assert cdp.evaluate('document.getElementById("result-dialog").open')
        report['checks'].append('Full real UI recipe reaches scored result')
        cdp.screenshot('result.png')
        cdp.click('#retry-drink')
        assert cdp.evaluate('document.getElementById("stage-badge").textContent.includes("bancada")')
        report['checks'].append('Retry resets preparation')
        # Validate keyboard-driven dosing with another recipe.
        cdp.click('#choose-glass');cdp.click('[data-glass="coupe"]');cdp.click('#start-drink')
        cdp.click('[data-bottle="Vodka Verve"]')
        cdp.evaluate('document.querySelector(".button-fallback").open=true;document.getElementById("hold-pour").focus()')
        cdp.call('Input.dispatchKeyEvent',type='keyDown',key=' ',code='Space',windowsVirtualKeyCode=32)
        time.sleep(.3)
        cdp.call('Input.dispatchKeyEvent',type='keyUp',key=' ',code='Space',windowsVirtualKeyCode=32)
        assert cdp.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))') > 2
        report['checks'].append('Keyboard hold doses correctly')
        cdp.click('#restart');cdp.click('#confirm-reset')
        # Dry shake is a distinct, gated phase, using actual active seconds.
        cdp.evaluate('document.getElementById("recipe-picker").value="20";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        cdp.click('#choose-glass');cdp.click('[data-glass="coupe"]');cdp.click('#start-drink')
        for name in ['Pre-batch — Mar-íntimo','Xarope de Cranberry','Limone','Albumina']:
            cdp.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');cdp.hold('#hold-pour',.15);cdp.click('#transfer-dose')
        cdp.click('#begin-mix')
        assert cdp.evaluate('!document.getElementById("prep-ice").disabled')
        cdp.click('#toggle-lid');cdp.hold('#hold-mix',8.25)
        assert cdp.evaluate('document.getElementById("mix-phase").textContent.includes("2/2")')
        cdp.click('#prep-ice')
        assert 'Abra a coqueteleira' in cdp.evaluate('document.getElementById("feedback-text").textContent')
        cdp.click('#toggle-lid');cdp.click('#prep-ice');cdp.click('#toggle-lid');cdp.hold('#hold-mix',8.25)
        cdp.click('#finish-mix');cdp.click('#strain-double')
        cdp.click('[data-garnish="bitter-drop"]');cdp.click('[data-garnish="orange-aroma"]');cdp.click('#serve-drink')
        assert cdp.evaluate('document.getElementById("result-dialog").open')
        report['checks'].append('Real dry shake, opening lid, second shake, double strain and hidden garnishes')
        cdp.click('#retry-drink')
        # Circular mixing, including a pause with no active progress.
        cdp.evaluate('document.getElementById("recipe-picker").value="22";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        cdp.click('#choose-glass');cdp.click('[data-glass="low"]');cdp.click('[data-tool="mixing"]');cdp.click('#large-ice');cdp.click('#start-drink')
        cdp.click('[data-bottle="Pre-batch — Old Mate"]')
        cdp.hold('#hold-pour',.2);cdp.click('#transfer-dose');cdp.click('#begin-mix');cdp.click('#prep-ice')
        box=cdp.evaluate('(()=>{const r=document.getElementById("gesture-zone").getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height*.6}})()')
        start={'x':box['x']+47,'y':box['y']}
        cdp.mouse('mousePressed',start,button='left',clickCount=1)
        for i in range(40):
            cdp.mouse('mouseMoved',{'x':box['x']+math.cos(i*.2)*47,'y':box['y']+math.sin(i*.2)*47},button='left',buttons=1)
            time.sleep(.02)
        cdp.mouse('mouseReleased',start,button='left',clickCount=1)
        seconds=cdp.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))')
        assert seconds>.5
        time.sleep(.2)
        assert seconds==cdp.evaluate('Number(document.getElementById("mix-seconds").textContent.replace(",","."))')
        report['checks'].append('Real circular gesture stirs mixing glass; released gesture pauses time')
        cdp.click('#restart');cdp.click('#confirm-reset')
        # Caipirinha ordering and manual muddling.
        cdp.evaluate('document.getElementById("recipe-picker").value="5";document.getElementById("recipe-picker").dispatchEvent(new Event("change"))')
        cdp.click('#choose-glass');cdp.click('[data-glass="low"]');cdp.click('[data-tool="glass"]');cdp.click('#start-drink')
        cdp.click('#add-lime')
        for _ in range(3):cdp.click('#add-sugar')
        cdp.click('[data-bottle="Xarope simples"]');cdp.hold('#hold-pour',1);cdp.click('#transfer-dose')
        for i in range(6): cdp.click('#muddle')
        cdp.click('#service-ice');cdp.click('[data-bottle="Cachaça Giuseppe"]');cdp.hold('#hold-pour',2.5);cdp.click('#transfer-dose')
        cdp.click('#begin-mix');cdp.hold('#hold-mix',3.25);cdp.click('#serve-drink')
        assert cdp.evaluate('document.getElementById("result-dialog").open')
        report['checks'].append('Real Caipirinha flow: lime, three spoons of white sugar, syrup, muddle, ice, cachaça, stir, serve')
        cdp.click('#retry-drink')
        for width in [390,768,1024]:
            cdp.call('Emulation.setDeviceMetricsOverride',width=width,height=844,deviceScaleFactor=1,mobile=width<700)
            time.sleep(.15)
            assert cdp.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'Overflow at {width}px'
            report['checks'].append(f'No horizontal page overflow at {width}px')
            if width==390:
                cdp.call('Emulation.setTouchEmulationEnabled',enabled=True,maxTouchPoints=1)
                cdp.click('#choose-glass');cdp.click('[data-glass="low"]');cdp.click('#start-drink');cdp.click('[data-bottle="Xarope simples"]')
                cdp.evaluate('document.getElementById("jigger-touch").scrollIntoView({block:"center",behavior:"instant"})')
                a=cdp.point('#bottle-rest');p=cdp.point('#jigger-touch')
                cdp.call('Input.dispatchTouchEvent',type='touchStart',touchPoints=[a])
                for i in range(1,12):
                    cdp.call('Input.dispatchTouchEvent',type='touchMove',touchPoints=[{k:a[k]+(p[k]-a[k])*i/11 for k in ['x','y']}])
                    time.sleep(.012)
                time.sleep(.3)
                cdp.call('Input.dispatchTouchEvent',type='touchEnd',touchPoints=[])
                assert cdp.evaluate('Number(document.getElementById("dose-value").textContent.replace(",","."))')>2
                report['checks'].append('Real touch dragging a bottle over the doser pours on mobile')
                cdp.click('#restart');cdp.click('#confirm-reset')
                cdp.evaluate('scrollTo({top:0,behavior:"instant"})')
                cdp.call('Emulation.setTouchEmulationEnabled',enabled=False)
                cdp.screenshot('mobile.png')
        cdp.call('Emulation.setDeviceMetricsOverride',width=1440,height=1080,deviceScaleFactor=1,mobile=False)
        cdp.click('#show-recipe')
        assert cdp.evaluate('document.getElementById("info-dialog").open')
        cdp.click('#close-info')
        report['checks'].append('Recipe consultation opens and closes')
        cdp.evaluate('localStorage.removeItem("botanique-session-v1")')
        assert not cdp.exceptions, cdp.exceptions
        report['checks'].append('No JavaScript runtime exceptions')
        assert hashlib.sha256((ROOT/'Guia_Drinks_Bar.html').read_bytes()).hexdigest()==original_hash
        report['checks'].append('Original guide unchanged')
        report['passed']=True
    except Exception as error:
        report['passed']=False;report['error']=str(error)
        if cdp:
            try: cdp.screenshot('failure.png')
            except Exception: pass
        raise
    finally:
        (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if cdp:
            try: cdp.call('Browser.close')
            except Exception: pass
            cdp.sock.close()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.terminate()
        if profile.is_relative_to(OUT.resolve()) and profile.name.startswith('browser-profile-'):
            shutil.rmtree(profile,ignore_errors=True)
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False))


if __name__ == '__main__':
    main()
