"""Two referenced portraits, branching critical guests, thresholds and live RPG encounters."""
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT

RULES=r'''(()=>{
 const {PEOPLE,NightShift,qualityTarget,reaction}=BarCustomers,{Conversation,epilogue}=BarConversations,checks=[];
 const check=(n,v)=>{if(!v)throw Error(n);checks.push(n);},before=JSON.stringify(BAR_RECIPES);
 check('Nine unique guests preserve the five original identities and have distinct names',PEOPLE.length===9&&new Set(PEOPLE.map(p=>p.id)).size===9&&new Set(PEOPLE.map(p=>p.name)).size===9&&PEOPLE.slice(0,5).map(p=>p.id).join(',')==='camila,davi,helena,rafa,marcos');
 for(const id of ['jean','camila-critica']){
   const p=PEOPLE.find(p=>p.id===id),target=id==='jean'?80:85;
   check(id+' / a separate generated portrait is registered',p.image.endsWith('/'+id+'.png')&&p.critical&&qualityTarget(p)===target);
   const c=new Conversation(p,BAR_RECIPES[0]);check(id+' / the greeting requests the actual recipe',c.view().line.includes('Cosmopolitan'));
   c.choose('story');const story=c.view().line;check(id+' / a distinct story and three player responses are present',story!==p.request('Cosmopolitan')&&c.view().choices.length===3);
   c.choose('kind');check(id+' / listening builds affinity',c.rapport===1);
   c.choose('taste');c.choose('story');c.choose('kind');check(id+' / repeated replies cannot farm affinity',c.rapport===1);
   check(id+' / the encounter may pause and resume before accepting',c.choose('leave').closed&&c.view().line===p.lore.waiting&&!c.finished);
   check(id+' / accepting finishes this conversation',c.choose('accept').accepted&&c.finished);
   const curt=new Conversation(p,BAR_RECIPES[0]);curt.choose('story');curt.choose('curt');check(id+' / a rushed reply changes the relationship',curt.rapport===-1&&curt.view().line===p.lore.curt);
   const night=score=>{const n=new NightShift(BAR_RECIPES,{random:()=>.999,firstCustomerId:id});n.next();n.accept();return {n,r:n.resolve({score})};};
   const below=night(target-1),at=night(target),perfect=night(100);
   check(id+' / the requested first guest leads a five-person unique shift',below.n.current.person.id===id&&new Set(below.n.people.map(x=>x.id)).size===5);
   check(id+' / a result below this guest standard loses reputation',!below.r.satisfied&&below.r.tip===0&&below.n.lives===2);
   check(id+' / the threshold is inclusive',at.r.satisfied&&at.r.tip>0);
   check(id+' / excellent service earns an extra tip',perfect.r.tip===14&&perfect.n.resolve({score:100})===perfect.r&&perfect.n.tips===14);
   const friendly=new NightShift(BAR_RECIPES,{firstCustomerId:id});friendly.next();friendly.setRapport(1);friendly.accept();check(id+' / rapport does not bypass the quality standard',!friendly.resolve({score:target-1}).satisfied);
   const dose={score:30,details:[{name:'Vodka Verve',actual:'5 ml',target:'45 ml',ok:false}]};
   check(id+' / dosing feedback identifies the ingredient and actual quantities',reaction(p,dose).includes('Vodka Verve')&&reaction(p,dose).includes('5 ml')&&reaction(p,dose).includes('45 ml'));
   check(id+' / straining errors receive specific feedback',reaction(p,{score:30,checks:[[false,'Coagem correta']]}).toLowerCase().includes('coagem'));
   check(id+' / extra ingredients receive specific feedback',reaction(p,{score:30,extras:['Whisky Verve']}).includes('Whisky Verve'));
   check(id+' / missing garnish receives specific feedback',reaction(p,{score:30,missingGarnishes:['leaf']}).includes('Folha de limão'));
   const receipt={person:p,recipe:BAR_RECIPES[0],rapport:0,satisfied:false},empty={score:0,empty:true};
   const replies=epilogue(p,empty,receipt);check(id+' / asking for feedback develops the response',replies.length===2&&replies[0].reply!==reaction(p,empty));
   const left=night(0).n;check(id+' / portrait and ID do not collide with another guest',PEOPLE.filter(x=>x.image===p.image).length===1);
 }
 check('Existing guests retain their original quality standard',PEOPLE.slice(0,5).every(p=>qualityTarget(p)===65));
 check('Guest behavior does not alter a recipe',before===JSON.stringify(BAR_RECIPES));return checks;
})()'''

def main():
    profile=(OUT/('critical-guests-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9287','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(n,v):
        if not v:raise AssertionError(n)
        report['checks'].append(n);print(n,flush=True)
    def load(path,query=''):
        c.call('Page.navigate',url=path.as_uri()+query)
        for _ in range(150):
            if c.evaluate('document.readyState==="complete"&&!!window.BAR_CRITICAL_GUESTS'):break
            time.sleep(.05)
    try:
        manifest=json.loads((ROOT/'assets/customers/manifest.json').read_text(encoding='utf-8'))
        new=[a for a in manifest['assets'] if a['key'] in ['jean','camila-critica']]
        check('Two critical portraits preserve all five original portraits',len(manifest['assets'])==9 and len(new)==2 and all(a['color_type']==6 and a['transparent_pixels']>10000 for a in new))
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9287/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(x for x in pages if x['type']=='page')['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable')
        c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        load(ROOT/'assets/customers/index.html');c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        check('The character gallery loads both reference-based portraits and encounter links',c.evaluate('document.querySelectorAll(".guest img").length===2&&document.querySelectorAll("a.play[href*=cliente]").length===2&&[...document.images].every(i=>i.naturalWidth>0)'))
        c.click('[data-guest="jean"] [data-topic="story"]');check('The gallery previews the actual Jean script',c.evaluate('document.querySelector("[data-guest=jean] .speech").textContent.includes("ajudando amigos")'))
        c.screenshot('critical-guests-gallery.png')
        for id in ['jean','camila-critica']:
            load(ROOT/'index.html','?cliente='+id);c.evaluate('BarAudio.setEnabled(false)');report['checks'].extend(c.evaluate(RULES)) if id=='jean' else None
            c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
            check(id+' / the selected critic is the live opening customer',c.evaluate('document.getElementById("customer-actor").dataset.person==='+json.dumps(id)+'&&document.getElementById("rpg-portrait").src.endsWith('+json.dumps('/'+id+'.png')+')'))
            check(id+' / the higher quality standard is visible before accepting',c.evaluate('document.getElementById("rpg-affinity").textContent.includes("Exige")'))
            for width,height in [(1280,850),(390,844)]:
                c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.12)
                check(id+f' / {width}px / dialogue and choices fit',c.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1&&document.getElementById("rpg-choices").getBoundingClientRect().bottom<=innerHeight'))
                c.screenshot('critical-'+id+'-'+str(width)+'.png')
            c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
            c.click('[data-dialogue-choice="story"]');c.click('[data-dialogue-choice="kind"]');c.click('[data-dialogue-choice="accept"]');c.click('[data-glass="coupe"]')
            for _ in range(6):
                if c.evaluate('document.querySelector(".layout").dataset.stage')=='finish':break
                c.click('#stage-next')
            c.click('#stage-next')
            check(id+' / serving an empty drink produces the critical reaction without a tip',c.evaluate('document.querySelector(".result-score").firstChild.textContent==="0"&&document.querySelector(".tip-award strong").textContent==="Sem gorjeta"'))
            before=c.evaluate('document.querySelector(".reaction-speech blockquote").textContent');c.click('[data-npc-reply="0"]')
            check(id+' / the player can ask for a more detailed critique',c.evaluate('document.querySelector(".reaction-speech blockquote").textContent')!=before)
        check('New portraits and roleplaying remain free of runtime errors',not c.exceptions);report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['exceptions']=c.exceptions;c.screenshot('critical-guests-failure.png')
        raise
    finally:
        (OUT/'critical-guests-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')},ensure_ascii=False),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)

if __name__=='__main__':main()
