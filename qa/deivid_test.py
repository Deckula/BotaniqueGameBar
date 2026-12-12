"""Recurring guest: narrative progression, memory, dialogue branches and real visits."""
import hashlib
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT

RULES=r'''(()=>{
 const R=BarRegulars,{NightShift,PEOPLE}=BarCustomers,{Conversation}=BarConversations,checks=[];
 const check=(n,v)=>{if(!v)throw Error(n);checks.push(n);},saved=localStorage.getItem(R.key),recipes=JSON.stringify(BAR_RECIPES);
 try{
   check('Nine unique guests include one recurring Deivid',PEOPLE.length===9&&PEOPLE.filter(p=>p.recurring).length===1&&PEOPLE.find(p=>p.recurring).id==='deivid');
   check('Twelve original authored tales have distinct titles and plots',R.chapters.length===12&&new Set(R.chapters.map(c=>c.story)).size===12&&new Set(R.chapters.map(c=>c.title)).size===12);
   const before=JSON.stringify(R.getProgress());
   for(let i=1;i<=80;i++)R.personFor({visit:i,token:null});
   check('Browsing or creating preview characters does not advance the visits',before===JSON.stringify(R.getProgress()));
   check('Tales continue growing after chapter twelve without looping',R.chapter(13).story!==R.chapter(14).story&&R.chapter(25).title!==R.chapter(13).title&&R.chapter(100).number===100);
   const positions=new Set();
   for(const random of [()=>0,()=>.13,()=>.26,()=>.5,()=>.999]){
     const n=new NightShift(BAR_RECIPES,{random});
     const position=n.people.findIndex(p=>p.id==='deivid');positions.add(position);
     check('Every ordinary shift includes Deivid exactly once among the first three arrivals / '+random(),n.people.length===5&&new Set(n.people.map(p=>p.id)).size===5&&n.people.filter(p=>p.recurring).length===1&&position>=0&&position<=2);
   }
   check('The shuffle can place Deivid first, second or third',positions.size===3);
   for(const id of ['jean','camila-critica','deivid']){
     const n=new NightShift(BAR_RECIPES,{firstCustomerId:id});
     check(id+' / a requested opening guest is preserved without duplicating Deivid',n.people[0].id===id&&n.people.filter(p=>p.recurring).length===1&&new Set(n.people.map(p=>p.id)).size===5);
   }
   check('Planning shifts has no story-memory side effect',before===JSON.stringify(R.getProgress()));
   const a=R.beginVisit(),b=R.beginVisit();
   check('The pending arrival is reserved once and reused',a.visit===1&&a.token===b.token&&R.getProgress().completed===0);
   const person=R.personFor(a),c=new Conversation(person,BAR_RECIPES[0]);
   c.choose('story');check('Listening reveals the correct frozen tale',c.view().line===R.chapter(1).story);
   c.choose('proof');check('The player can ask for the proof',c.view().line===R.chapter(1).proof);
   c.choose('doubt');check('A skeptical question gets its own answer without reducing rapport',c.view().line===R.chapter(1).doubt&&c.rapport===0);
   c.choose('kind');check('Playing along builds affinity',c.rapport===1);
   c.choose('taste');c.choose('story');c.choose('kind');check('Retelling the tale cannot farm affinity or another episode',c.rapport===1&&R.getProgress().completed===0);
   c.choose('leave');check('Leaving the conversation keeps the same visit',!c.finished&&R.getProgress().active.visit===1);
   c.choose('accept');check('Accepting the order does not prematurely consume the next tale',c.finished&&R.getProgress().completed===0);
   check('An unrelated receipt cannot complete the pending visit',!R.completeVisit({...a,token:'wrong'}, {satisfied:true})&&!R.completeVisit({...a,visit:2},{satisfied:true}));
   check('Serving completes one visit',R.completeVisit(a,{satisfied:true})&&R.getProgress().completed===1);
   check('The same receipt cannot advance the story twice',!R.completeVisit(a,{satisfied:true})&&R.getProgress().completed===1);
   const after=JSON.stringify(R.getProgress());BarConversations.epilogue(person,{score:100},{satisfied:true});
   check('Post-service replies do not advance another visit',JSON.stringify(R.getProgress())===after);
   const next=R.beginVisit(),returning=R.personFor(next);
   check('The returning guest has a larger new tale and remembers the good drink',next.visit===2&&returning.chapter.story!==person.chapter.story&&returning.request('Cosmopolitan').includes('Voltei pelo drink'));
   check('A timeout ends its visit exactly once',R.completeVisit(next,{satisfied:false,timeout:true})&&!R.completeVisit(next,{satisfied:false,timeout:true}));
   const third=R.personFor(R.beginVisit());check('The next greeting remembers having left before the drink arrived',third.visit===3&&third.request('Cosmopolitan').includes('antes de ir embora'));
   check('Narrative progression leaves all recipes intact',recipes===JSON.stringify(BAR_RECIPES));
   return checks;
 }finally{if(saved===null)localStorage.removeItem(R.key);else localStorage.setItem(R.key,saved);}
})()'''

def main():
    profile=(OUT/('deivid-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9291','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(n,v):
        if not v:raise AssertionError(n)
        report['checks'].append(n);print(n,flush=True)
    def ready():
        for _ in range(150):
            if c.evaluate('document.readyState==="complete"&&!!window.BarRegulars'):return
            time.sleep(.05)
        raise AssertionError('The recurring guest did not load')
    def load(path,query=''):
        c.call('Page.navigate',url=path.as_uri()+query);ready()
    def progress():return c.evaluate('BarRegulars.getProgress()')
    def skip():c.click('#dialogue-skip')
    def key(value):
        c.call('Input.dispatchKeyEvent',type='keyDown',key=value,code='Digit'+value,windowsVirtualKeyCode=48+int(value))
        c.call('Input.dispatchKeyEvent',type='keyUp',key=value,code='Digit'+value,windowsVirtualKeyCode=48+int(value))
    def empty_order():
        if c.evaluate('!document.getElementById("rpg-conversation").hidden'):c.click('[data-dialogue-choice="accept"]')
        c.click('[data-glass="coupe"]')
        for _ in range(7):
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='finish':break
            c.click('#stage-next')
        c.click('#stage-next')
    try:
        manifest=json.loads((ROOT/'assets/customers/manifest.json').read_text(encoding='utf-8'));art=next(a for a in manifest['assets'] if a['key']=='deivid')
        check('The new referenced portrait has real PNG transparency',len(manifest['assets'])==9 and art['color_type']==6 and art['transparent_pixels']>10000)
        check('The provided Deivid photo remains unchanged',hashlib.sha256((ROOT/'Deivid.jpeg').read_bytes()).hexdigest()==art['reference_sha256'])
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9291/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        load(ROOT/'index.html','?cliente=deivid');c.evaluate('BarAudio.setEnabled(false)')
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        check('A direct encounter starts with Deivid and the first tale',c.evaluate('document.getElementById("customer-actor").dataset.person==="deivid"&&document.getElementById("rpg-affinity").textContent.includes("Causo 1")') and progress()['completed']==0)
        report['checks'].extend(c.evaluate(RULES));c.call('Page.reload');ready();c.evaluate('BarAudio.setEnabled(false)')
        key('2');skip();first=c.evaluate('document.getElementById("rpg-line").textContent')
        check('Number keys open the authored tale in the real RPG',first==c.evaluate('BarRegulars.chapter(1).story'))
        for width,height in [(1280,850),(390,844),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.12)
            check(f'{width}px / the portrait, story and choices fit',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1&&document.getElementById("rpg-choices").getBoundingClientRect().bottom<=innerHeight'))
            c.screenshot('deivid-story-'+str(width)+'.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        key('2');skip();check('The proof is a separate playable response',c.evaluate('document.getElementById("rpg-line").textContent===BarRegulars.chapter(1).proof'))
        key('1');skip();check('The player can question the story without skipping to another episode',c.evaluate('document.getElementById("rpg-line").textContent===BarRegulars.chapter(1).doubt') and progress()['completed']==0)
        c.click('[data-dialogue-choice="kind"]');c.click('[data-dialogue-choice="leave"]');c.click('#talk-customer');c.click('[data-dialogue-choice="story"]');skip()
        check('Resuming the encounter retells the same tale',c.evaluate('document.getElementById("rpg-line").textContent')==first and progress()['nextVisit']==1)
        c.click('[data-dialogue-choice="kind"]');c.click('[data-dialogue-choice="accept"]');c.click('#restart')
        check('Restarting a drink preserves the reserved tale',progress()['completed']==0 and progress()['active']['visit']==1)
        empty_order()
        check('Resolving a real order advances one persistent visit',progress()['completed']==1 and progress()['active'] is None)
        c.click('[data-npc-reply="0"]');check('The post-drink reply stays in character and grants no extra visit',c.evaluate('document.querySelector(".reaction-speech blockquote").textContent.includes("minha história")') and progress()['completed']==1)
        for _ in range(2):c.click('#next-drink');empty_order()
        c.click('#next-drink');check('The normal shift ends without creating bonus customers',c.evaluate('!!document.getElementById("new-night")'))
        c.click('#new-night')
        for _ in range(2):empty_order();c.click('#next-drink')
        check('Deivid returns in the next normal shift with a new tale',c.evaluate('document.getElementById("customer-actor").dataset.person==="deivid"&&document.getElementById("rpg-affinity").textContent.includes("Causo 2")') and progress()['completed']==1)
        c.click('[data-dialogue-choice="story"]');skip();check('The second live story differs and recalls the first one',c.evaluate('document.getElementById("rpg-line").textContent===BarRegulars.chapter(2).story') and c.evaluate('document.getElementById("rpg-line").textContent')!=first)
        c.screenshot('deivid-return.png');token=progress()['active']['token'];c.call('Page.reload');ready()
        check('Reloading resumes the pending return without consuming another story',progress()['completed']==1 and progress()['active']['visit']==2 and progress()['active']['token']==token)
        load(ROOT/'assets/customers/deivid.html');c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        before=json.dumps(progress(),sort_keys=True)
        for _ in range(13):c.click('#next')
        c.click('[data-topic="proof"]')
        check('The preview exposes later tales without changing game progress',json.dumps(progress(),sort_keys=True)==before and c.evaluate('document.getElementById("chapter-number").textContent.includes("14")'))
        c.screenshot('deivid-tales-preview.png')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.13;')
        load(ROOT/'index.html')
        check('An ordinary shift can open with Deivid without a special link',c.evaluate('!location.search&&document.getElementById("customer-actor").dataset.person==="deivid"'))
        check('The shuffled opening preserves the pending tale and visit history',progress()['completed']==1 and progress()['active']['visit']==2 and progress()['active']['token']==token)
        c.screenshot('deivid-random-opening.png')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Storage.prototype.getItem=function(){throw Error("Storage unavailable")};Storage.prototype.setItem=function(){throw Error("Storage unavailable")};')
        load(ROOT/'index.html','?cliente=deivid')
        check('Without browser storage, encounters still advance safely for the session',c.evaluate('(()=>{const visit=BarRegulars.beginVisit();return BarRegulars.completeVisit(visit,{satisfied:true})&&BarRegulars.beginVisit().visit===2;})()'))
        check('The recurring narrative has no runtime exceptions',not c.exceptions);report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['exceptions']=c.exceptions;report['progress']=progress();c.screenshot('deivid-failure.png')
        raise
    finally:
        (OUT/'deivid-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)

if __name__=='__main__':main()
