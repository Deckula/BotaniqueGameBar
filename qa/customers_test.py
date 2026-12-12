"""A real bar shift: customers, orders, tips, patience, reputation and a round ending."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP,ROOT,OUT


RULES=r'''(() => {
 const {NightShift,PEOPLE,reaction}=BarCustomers,results=[];
 const check=(name,test)=>{if(!test)throw Error(name);results.push(name);};
 const create=()=>new NightShift(BAR_RECIPES,{random:()=>.99});
 const n=create();n.next();
 check('Five unique customers per night',new Set(n.people.map(p=>p.id)).size===5);
 check('Five unique orders from the guide',new Set(n.orders).size===5&&n.orders.every(i=>!!BAR_RECIPES[i]));
 check('A customer requests the registered drink',n.current.person.request(n.current.recipe.name).includes(n.current.recipe.name));
 check('Waiting for acceptance does not spend patience',n.tick(99999)===null&&n.status==='waiting');
 const remaining=n.current.remaining;n.accept();n.tick(2);
 check('Patience counts only after acceptance',n.current.remaining===remaining-2);
 check('An accepted order cannot restart its clock',!n.accept()&&n.current.remaining===remaining-2);
 const receipt=n.resolve({score:100});
 check('A good drink rewards tips',receipt.satisfied&&receipt.tip>0&&n.tips===receipt.tip);
 check('Serving twice cannot duplicate tips or results',n.resolve({score:100})===receipt&&n.results.length===1&&n.tips===receipt.tip);
 check('Next customer waits until the prior order is resolved',n.next()&&n.status==='waiting'&&!n.next());
 n.accept();const second=n.resolve({score:100});
 check('Consecutive good service earns a streak bonus',second.combo===2&&second.tip>receipt.tip);
 while(!n.finished){n.next();n.accept();n.resolve({score:100});}
 check('A full successful shift reaches victory',n.won&&n.summary().satisfied===5&&n.tips>=n.goal);
 check('A finished night cannot create a sixth customer',n.next()===null&&n.results.length===5);
 const failed=create();for(let i=0;i<3;i++){failed.next();failed.accept();failed.resolve({score:0,empty:true});}
 check('Three unhappy customers end the shift',failed.finished&&!failed.won&&failed.lives===0&&failed.results.length===3);
 const expired=create();expired.next();expired.accept();const left=expired.tick(99999);
 check('An expired customer leaves once with no tip',left.timeout&&left.tip===0&&expired.failures===1&&expired.tick(99)===null);
 check('Timeout produces a farewell instead of a tasting reply',left.speech===expired.current.person.leave);
 const streak=create();streak.next();streak.accept();streak.resolve({score:100});streak.next();streak.accept();streak.resolve({score:20});
 check('Poor service breaks the streak and loses reputation',streak.combo===0&&streak.lives===2);
 const fast=create(),slow=create();for(const s of [fast,slow]){s.next();s.accept();}slow.tick(slow.current.seconds*.7);
 check('Timely service earns a larger tip',fast.resolve({score:90}).tip>slow.resolve({score:90}).tip);
 check('An empty glass receives a specific customer reaction',reaction(PEOPLE[0],{score:0,empty:true}).includes('copo vazio'));
 check('Happy and disappointed reactions differ',reaction(PEOPLE[0],{score:100})!==reaction(PEOPLE[0],{score:30}));
 return results;
})()'''


def main():
    profile=(OUT/('customers-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9255','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={}
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name)
    def wait_result():
        for _ in range(80):
            if c.evaluate('document.getElementById("result-dialog").open'):return
            time.sleep(.05)
        raise AssertionError('Customer outcome did not appear')
    def empty_drink():
        if c.evaluate('!document.getElementById("rpg-conversation").hidden'):c.click('[data-dialogue-choice="accept"]')
        c.click('[data-glass="low"]')
        for _ in range(5):
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='finish':break
            c.click('#stage-next')
        c.click('#stage-next');wait_result()
    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9255/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        # Fixed shuffle for repeatable gameplay; production continues to use Math.random.
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;localStorage.setItem("botanique-tutorial-v1","false");')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        c.evaluate('(async()=>await Promise.all(BarCustomers.PEOPLE.map(p=>{const i=new Image();i.src=p.image;return i.decode();})))()')
        checks.extend(c.evaluate(RULES))
        check('The game opens as a shift, not as a recipe tutorial',c.evaluate('document.body.dataset.mode==="shift"&&document.getElementById("bar-hints").hidden'))
        check('The customer chooses the drink',c.evaluate('document.getElementById("recipe-picker").disabled&&getComputedStyle(document.getElementById("recipe-picker")).display==="none"'))
        check('The request names the actual guide recipe',c.evaluate('document.getElementById("customer-quote").textContent.includes(document.getElementById("recipe-name").textContent)'))
        check('A customer is visible behind the counter',c.evaluate('document.getElementById("customer-actor").naturalWidth>0&&document.getElementById("customer-name").textContent==="Marina"'))
        check('A new night starts with three chances and no tips',c.evaluate('document.querySelector("[data-night-lives]").textContent.split("♥").length-1===3&&document.querySelector("[data-night-tips]").textContent==="R$ 0"'))
        for width,height in [(1280,720),(390,844),(768,844)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700)
            time.sleep(.2)
            check(f'{width}px / shift fits the viewport',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1'))
            check(f'{width}px / order and conversation choices are accessible',c.evaluate('document.querySelector(".customer-card").getBoundingClientRect().bottom<innerHeight&&document.getElementById("rpg-choices").getBoundingClientRect().bottom<=innerHeight'))
            c.screenshot(f'customers-opening-{width}.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.click('[data-dialogue-choice="accept"]');time.sleep(.55)
        check('Accepting the order starts patience without choosing the glass for the player',c.evaluate('document.querySelector(".layout").dataset.stage==="setup"&&document.getElementById("patience-time").textContent.includes(":")'))
        c.click('#pause');time.sleep(.3);frozen=c.evaluate('document.getElementById("patience-fill").style.width');time.sleep(.4)
        check('Pausing also pauses customer patience',c.evaluate('document.getElementById("patience-fill").style.width')==frozen)
        c.click('#resume-night');time.sleep(.5)
        check('Resuming continues the same order clock',c.evaluate('document.getElementById("patience-fill").style.width')!=frozen)
        c.click('[data-glass="coupe"]');c.click('#chill-glass');c.click('#stage-next')
        for name,ml in [('Vodka Verve',45),('Xarope de Cranberry',15),('Suco de limão',10),('Licor de laranja',20)]:
            c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');c.hold('#hold-pour',ml/20);c.click('#transfer-dose')
        c.click('#stage-next');c.click('#prep-ice');c.click('#toggle-lid');c.hold('#hold-mix',12.3)
        c.click('#toggle-lid');c.click('#finish-mix');c.click('#strain-double');c.click('[data-garnish="orange-peel"]');c.click('#stage-next');wait_result()
        check('The real customer tastes the real prepared drink',c.evaluate('document.querySelector(".reaction-speech h2").textContent==="Marina"&&document.querySelector(".served-drink [data-glass-garnish=orange-peel]")!==null'))
        check('A correct cocktail earns an enthusiastic reaction and a tip',c.evaluate('document.querySelector(".result-score").firstChild.textContent==="100"&&document.querySelector(".tip-award strong").textContent==="+R$ 12"'))
        check('Tips are credited to the turn',c.evaluate('document.querySelector("[data-night-tips]").textContent==="R$ 12"'))
        c.screenshot('customers-happy.png')
        c.click('#retry-drink')
        check('Reviewing the recipe does not restart or duplicate the order',c.evaluate('document.querySelector(".result-details").open&&document.querySelector("[data-night-progress]").textContent==="Cliente 1/5"'))
        c.click('#next-drink')
        check('The next customer has a different identity and order',c.evaluate('document.getElementById("customer-name").textContent==="Davi"&&document.getElementById("recipe-name").textContent!=="Cosmopolitan"'))
        empty_drink()
        check('An incorrect drink receives a disappointed customer response',c.evaluate('document.querySelector(".reaction-speech blockquote").textContent.includes("copo vazio")&&document.querySelector(".tip-award strong").textContent==="Sem gorjeta"'))
        check('Poor service removes one reputation chance',c.evaluate('document.querySelector("[data-night-lives]").textContent.split("♥").length-1===2'))
        c.click('#serve-drink')
        check('Repeated delivery cannot take a second reputation chance',c.evaluate('document.querySelector("[data-night-lives]").textContent.split("♥").length-1===2'))
        c.screenshot('customers-unhappy.png');c.click('#next-drink')
        # Fast-forward the exported clock for a real UI timeout, keeping all resolution logic intact.
        c.evaluate('''(()=>{const proto=BarCustomers.NightShift.prototype,original=proto.tick;proto.tick=function(dt){proto.tick=original;return original.call(this,10000);};})()''')
        c.click('[data-dialogue-choice="accept"]');wait_result()
        check('An impatient customer actually leaves',c.evaluate('document.querySelector(".patron-reaction").dataset.mood==="left"&&document.querySelector("[data-night-lives]").textContent.split("♥").length-1===1'))
        c.click('#next-drink');empty_drink()
        check('Three bad outcomes close the night',c.evaluate('document.getElementById("next-drink").textContent.includes("Fechar o turno")'))
        c.click('#next-drink')
        check('The ending shows the goal, tip total and customer history',c.evaluate('document.querySelector(".night-summary.lost")!==null&&document.querySelectorAll(".night-history>div").length===4&&document.querySelector(".night-final-money").textContent.includes("R$ 12")'))
        c.screenshot('customers-night-ended.png')
        c.click('#new-night')
        check('A new night resets its own tips and reputation',c.evaluate('!document.getElementById("result-dialog").open&&document.querySelector("[data-night-tips]").textContent==="R$ 0"&&document.querySelector("[data-night-lives]").textContent.split("♥").length-1===3'))
        c.click('#training')
        check('Practice remains optional with free recipe choice',c.evaluate('document.body.dataset.mode==="training"&&!document.getElementById("recipe-picker").disabled&&!document.getElementById("bar-hints").hidden'))
        check('No JavaScript exceptions during the shift',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:c.screenshot('customers-failure.png')
        raise
    finally:
        report['checks']=checks
        (OUT/'customers-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)


if __name__=='__main__':main()
