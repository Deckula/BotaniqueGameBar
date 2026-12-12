"""RPG dialogue branches, keyboard choices, affinity, and an actual drink delivery."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP,ROOT,OUT


RULES=r'''(() => {
 const {Conversation,epilogue}=BarConversations,{PEOPLE,NightShift}=BarCustomers,checks=[];
 const check=(name,test)=>{if(!test)throw Error(name);checks.push(name);};
 const before=JSON.stringify(BAR_RECIPES),stories=new Set();
 for(const person of PEOPLE){
   const c=new Conversation(person,BAR_RECIPES[0]);
   check(person.name+' / greeting requests the real drink',c.view().line.includes(BAR_RECIPES[0].name));
   check(person.name+' / three playable opening replies',c.view().choices.length===3);
   c.choose('story');stories.add(c.view().line);
   check(person.name+' / story differs from the request',!c.view().line.includes(person.request(BAR_RECIPES[0].name)));
   c.choose('kind');check(person.name+' / an empathetic reply builds affinity',c.rapport===1);
   c.choose('taste');c.choose('story');c.choose('kind');
   check(person.name+' / repeating kindness cannot farm affinity',c.rapport===1);
   const leave=c.choose('leave');check(person.name+' / player may leave before accepting',leave.closed&&!c.finished&&c.view().choices.some(x=>x.id==='accept'));
   const accepted=c.choose('accept');check(person.name+' / accepting ends this conversation',accepted.accepted&&c.finished&&c.view().choices.length===0&&c.choose('story')===null);
   const rude=new Conversation(person,BAR_RECIPES[0]);rude.choose('story');rude.choose('curt');
   check(person.name+' / a curt reply changes the mood',rude.rapport===-1&&rude.view().line!==c.view().line);
 }
 check('Every character has a distinct story',stories.size===PEOPLE.length);
 const neutral=new NightShift(BAR_RECIPES,{random:()=>.99});neutral.next();const original=neutral.current.seconds;
 neutral.setRapport(1);check('Affinity grants a bounded patience bonus',neutral.current.seconds===original+15);
 neutral.setRapport(1);check('Repeating dialogue does not extend the bonus twice',neutral.current.seconds===original+15);
 neutral.accept();neutral.tick(1);const left=neutral.current.remaining;neutral.setRapport(1);
 check('Conversation cannot reset a running order clock',neutral.current.remaining===left);
 const tip=neutral.resolve({score:100}).tip;check('Affinity can affect the earned tip',tip===13);
 const distant=new NightShift(BAR_RECIPES,{random:()=>.99});distant.next();const base=distant.current.seconds;distant.setRapport(-1);
 check('A tense conversation reduces patience',distant.current.seconds===base-15);
 distant.accept();check('A tense conversation reduces the tip without blocking service',distant.resolve({score:100}).tip===11);
 const replies=epilogue(PEOPLE[0],{score:100,empty:false},{satisfied:true,rapport:1});
 check('After serving, the player can answer the client',replies.length===2&&replies.every(r=>r.label&&r.reply));
 check('Conversation never changes a guide recipe',JSON.stringify(BAR_RECIPES)===before);
 return checks;
})()'''


def main():
    profile=(OUT/('conversations-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new',
        '--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking',
        '--remote-debugging-port=9259','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;checks=[];report={}
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name)
    def choice(name):c.click('[data-dialogue-choice='+json.dumps(name)+']')
    def key(value):
        c.call('Input.dispatchKeyEvent',type='keyDown',key=value,code='Digit'+value,windowsVirtualKeyCode=48+int(value))
        c.call('Input.dispatchKeyEvent',type='keyUp',key=value,code='Digit'+value,windowsVirtualKeyCode=48+int(value))
    try:
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9259/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl'])
        c.call('Page.enable');c.call('Runtime.enable')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        c.call('Page.navigate',url=(ROOT/'index.html').as_uri())
        for _ in range(100):
            if c.evaluate('document.readyState==="complete"&&document.body.classList.contains("natural-controls")'):break
            time.sleep(.05)
        checks.extend(c.evaluate(RULES))
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        check('The encounter opens as an RPG conversation',c.evaluate('!document.getElementById("rpg-conversation").hidden&&document.querySelectorAll("[data-dialogue-choice]").length===3'))
        key('2');time.sleep(.1)
        check('Number keys select real dialogue branches',c.evaluate('document.getElementById("rpg-full-line").textContent.includes("promovida")'))
        check('The dialogue uses progressive text',c.evaluate('(()=>{const full=document.getElementById("rpg-full-line").textContent,line=document.getElementById("rpg-line").textContent;return line.length>0&&line.length<full.slice(full.indexOf(": ")+2).length;})()'))
        c.click('#dialogue-skip')
        check('The player can reveal the full line',c.evaluate('(()=>{const full=document.getElementById("rpg-full-line").textContent;return document.getElementById("rpg-line").textContent===full.slice(full.indexOf(": ")+2)&&document.getElementById("dialogue-skip").hidden;})()'))
        check('The chosen player reply is part of the conversation',c.evaluate('document.getElementById("rpg-player-line").textContent.includes("O que te trouxe")'))
        for width,height in [(1280,720),(390,844),(768,844)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.15)
            check(f'{width}px / story and choices fit on screen',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1&&document.getElementById("rpg-choices").getBoundingClientRect().bottom<=innerHeight'))
            c.screenshot(f'rpg-story-{width}.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=720,deviceScaleFactor=1,mobile=False)
        choice('kind');c.click('#dialogue-skip')
        check('A warm answer changes the client response and affinity',c.evaluate('document.getElementById("rpg-affinity").textContent.includes("Boa conexão")&&document.getElementById("rpg-line").textContent.includes("Obrigada")'))
        choice('leave')
        check('Leaving the conversation returns to the bar without accepting',c.evaluate('document.getElementById("rpg-conversation").hidden&&!document.getElementById("talk-customer").disabled&&document.getElementById("patience-time").textContent===""'))
        c.click('#talk-customer');c.click('#dialogue-skip')
        check('Clicking the portrait resumes the same encounter',c.evaluate('!document.getElementById("rpg-conversation").hidden&&document.getElementById("rpg-affinity").textContent.includes("Boa conexão")&&document.getElementById("rpg-line").textContent.includes("Cosmopolitan")'))
        choice('accept')
        check('Accepting the request reveals the playable bar and starts the order',c.evaluate('document.getElementById("rpg-conversation").hidden&&document.getElementById("talk-customer").disabled&&getComputedStyle(document.querySelector(".shelf-wrap")).display!=="none"'))
        c.click('[data-glass="coupe"]');c.click('#chill-glass');c.click('#stage-next')
        for name,ml in [('Vodka Verve',45),('Xarope de Cranberry',15),('Suco de limão',10),('Licor de laranja',20)]:
            c.click('[data-bottle='+json.dumps(name,ensure_ascii=False)+']');c.hold('#hold-pour',ml/20);c.click('#transfer-dose')
        c.click('#stage-next');c.click('#prep-ice');c.click('#toggle-lid');c.hold('#hold-mix',12.3);c.click('#toggle-lid');c.click('#finish-mix');c.click('#strain-double');c.click('[data-garnish="orange-peel"]');c.click('#stage-next')
        check('The conversation bonus reaches the actual earned tip',c.evaluate('document.querySelector(".result-score").firstChild.textContent==="100"&&document.querySelector(".tip-award strong").textContent==="+R$ 13"'))
        check('The tasting opens new roleplaying responses',c.evaluate('document.querySelectorAll("[data-npc-reply]").length===2'))
        c.click('[data-npc-reply="0"]')
        check('The client follows up on the conversation after tasting',c.evaluate('document.querySelector(".reaction-speech blockquote").textContent.includes("contar como foi")&&document.querySelector(".reaction-speech .rpg-player-line").textContent.includes("brinde")'))
        check('A dialogue follow-up cannot duplicate the tip',c.evaluate('document.querySelectorAll("[data-npc-reply]").length===0&&document.querySelector("[data-night-tips]").textContent==="R$ 13"'))
        c.screenshot('rpg-after-serving.png');c.click('#next-drink')
        check('The next client starts a different conversation',c.evaluate('document.getElementById("rpg-speaker").textContent==="Davi"&&document.getElementById("rpg-affinity").textContent.includes("Primeiro encontro")'))
        choice('story');choice('curt');c.click('#dialogue-skip')
        check('A curt reply has a distinct NPC response',c.evaluate('document.getElementById("rpg-affinity").textContent.includes("Clima tenso")&&document.getElementById("rpg-line").textContent.includes("meu canto")'))
        choice('accept');c.click('[data-glass="low"]')
        for _ in range(5):
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='finish':break
            c.click('#stage-next')
        c.click('#stage-next');c.click('[data-npc-reply="0"]')
        check('An unhappy client can explain the failed order in dialogue',c.evaluate('document.querySelector(".reaction-speech blockquote").textContent.includes("copo chegou sem bebida")'))
        check('No runtime errors throughout branching conversations',not c.exceptions)
        report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['result']=c.evaluate('document.getElementById("result-content").textContent');print(report['result'],flush=True)
        if c:c.screenshot('rpg-failure.png')
        raise
    finally:
        report['checks']=checks
        (OUT/'conversations-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(checks),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)


if __name__=='__main__':main()
