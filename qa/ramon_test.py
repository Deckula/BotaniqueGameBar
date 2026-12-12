"""Whisky-only orders, Ramon's RPG, referenced portrait and a real Old Fashioned."""
import hashlib
import json
import shutil
import subprocess
import time
import urllib.request
from browser_test import CDP, ROOT, OUT

RULES=r'''(()=>{
 const {PEOPLE,NightShift,reaction}=BarCustomers,{Conversation,epilogue}=BarConversations;
 const p=PEOPLE.find(p=>p.id==='ramon'),checks=[],before=JSON.stringify(BAR_RECIPES);
 const check=(name,ok)=>{if(!ok)throw Error(name);checks.push(name);};
 const random=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 const allowed=BAR_RECIPES.filter(r=>p.acceptsRecipe(r));
 check('Nine guests have unique identities and names, including Marina and one Camila',PEOPLE.length===9&&new Set(PEOPLE.map(p=>p.id)).size===9&&new Set(PEOPLE.map(p=>p.name)).size===9&&PEOPLE.filter(p=>p.name==='Camila').length===1&&PEOPLE.some(p=>p.name==='Marina'));
 check('Ramon chooses the four actual whisky recipes',allowed.map(r=>r.name).join('|')==='Old Fashioned|Manhattan|Whisky Sour|Mark Twain');
 check('A cocktail name cannot falsely imply a whisky ingredient',!p.acceptsRecipe({...BAR_RECIPES[0],name:'Whisky de mentira'}));
 const drawn=new Set();let normalEncounters=0,normalOpenings=0;
 for(let seed=1;seed<=600;seed++){
   const night=new NightShift(BAR_RECIPES,{random:random(seed)}),position=night.people.findIndex(p=>p.id==='ramon');
   if(night.people.length!==5||new Set(night.people.map(p=>p.id)).size!==5||new Set(night.orders).size!==5)throw Error('Repeated guests or recipes at seed '+seed);
   if(night.people.filter(p=>p.id==='deivid').length!==1||night.people.findIndex(p=>p.id==='deivid')>2)throw Error('Deivid recurrence changed');
   if(position>=0){normalEncounters++;if(position===0)normalOpenings++;const recipe=BAR_RECIPES[night.orders[position]];if(!p.acceptsRecipe(recipe))throw Error('Non-whisky order at seed '+seed);drawn.add(recipe.name);}
 }
 check('Normal shifts keep five distinct guests and recipes, and Deivid recurs',true);
 check('Ramon can arrive in normal shifts and open the bar',normalEncounters>0&&normalOpenings>0);
 check('Whisky orders vary across all four recipes',drawn.size===4);
 for(let seed=1;seed<=80;seed++){
   const night=new NightShift(BAR_RECIPES,{random:random(seed),firstCustomerId:'ramon'});night.next();
   if(night.current.person.id!=='ramon'||!p.acceptsRecipe(night.current.recipe)||new Set(night.orders).size!==5)throw Error('Forced encounter ignored preference');
 }
 check('A requested Ramon opening always gets whisky without duplicate orders',true);
 const noWhisky=BAR_RECIPES.filter(r=>!p.acceptsRecipe(r)),unavailable=new NightShift(noWhisky,{firstCustomerId:'ramon',random:random(23)});
 check('Ramon never receives an incompatible order when whisky is absent',!unavailable.people.some(p=>p.id==='ramon'));
 const scarce=[allowed[0],...noWhisky.slice(0,4)];let scarceEncounters=0;
 for(let seed=1;seed<=100;seed++){
   const n=new NightShift(scarce,{random:random(seed)}),pos=n.people.findIndex(p=>p.id==='ramon');
   if(pos>=0){scarceEncounters++;if(!p.acceptsRecipe(scarce[n.orders[pos]])||new Set(n.orders).size!==5)throw Error('The only whisky order was consumed by another guest');}
 }
 check('The available whisky recipe is reserved before other guests choose',scarceEncounters>0);
 const c=new Conversation(p,allowed[0]);check('The greeting asks for the actual whisky cocktail',c.view().line.includes(allowed[0].name));
 c.choose('story');check('Ramon has his own whisky and Patanegra story',c.view().line===p.lore.story&&c.view().line.includes('Chopp Patanegra'));
 c.choose('kind');c.choose('taste');c.choose('story');c.choose('kind');check('Kindness builds affinity only once',c.rapport===1);
 c.choose('leave');check('The conversation can pause and resume',!c.finished&&c.view().line===p.lore.waiting);c.choose('accept');check('The player can accept his order',c.finished);
 const rude=new Conversation(p,allowed[0]);rude.choose('story');rude.choose('curt');check('A curt reply still changes affinity',rude.rapport===-1);
 for(const score of [30,65,80,100]){
   const line=reaction(p,{score,empty:false,extras:[]});
   check(score+' points / Ramon appreciates the drink and prefers Patanegra',line.includes('Chopp Patanegra')&&/excelente|bom|seu valor/.test(line));
   check(score+' points / post-drink replies preserve the running joke',epilogue(p,{score,empty:false},{satisfied:score>=65,rapport:0}).every(r=>r.reply.includes('Chopp Patanegra')));
 }
 const bad=new NightShift(BAR_RECIPES,{firstCustomerId:'ramon'});bad.next();bad.accept();const receipt=bad.resolve({score:30,empty:false,extras:[]});
 check('Polite praise cannot grant tips or protect reputation for a poor drink',!receipt.satisfied&&receipt.tip===0&&bad.lives===2);
 check('An empty glass is acknowledged instead of being tasted',reaction(p,{score:0,empty:true}).includes('faltou o drink'));
 check('A timeout ends with a farewell instead of a tasting',epilogue(p,{score:0},{timeout:true})[0].reply.includes('Chopp Patanegra'));
 check('The customer never changes any recipe',before===JSON.stringify(BAR_RECIPES));
 return checks;
})()'''

def main():
    profile=(OUT/('ramon-profile-'+str(time.time_ns()))).resolve()
    proc=subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=9295','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    c=None;report={'checks':[]}
    def check(name,ok):
        if not ok:raise AssertionError(name)
        report['checks'].append(name);print(name,flush=True)
    def load(path,query=''):
        c.call('Page.navigate',url=path.as_uri()+query)
        for _ in range(120):
            if c.evaluate('document.readyState==="complete"&&!!window.BAR_RAMON_GUESTS'):return
            time.sleep(.05)
        raise AssertionError('Ramon did not load')
    def empty_order():
        c.click('[data-dialogue-choice="accept"]');c.click('[data-glass="low"]')
        for _ in range(7):
            if c.evaluate('document.querySelector(".layout").dataset.stage')=='finish':break
            c.click('#stage-next')
        c.click('#stage-next')
    try:
        manifest=json.loads((ROOT/'assets/customers/manifest.json').read_text(encoding='utf-8'));art=next(a for a in manifest['assets'] if a['key']=='ramon')
        check('The portrait has real transparency and preserves the provided reference',len(manifest['assets'])==9 and art['color_type']==6 and art['transparent_pixels']>10000 and art['reference_sha256']==hashlib.sha256((ROOT/'Ramon.jpeg').read_bytes()).hexdigest())
        for _ in range(70):
            try:pages=json.load(urllib.request.urlopen('http://127.0.0.1:9295/json',timeout=1));break
            except OSError:time.sleep(.1)
        c=CDP(next(p for p in pages if p['type']=='page')['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable');c.call('Page.addScriptToEvaluateOnNewDocument',source='Math.random=()=>.99999;localStorage.setItem("botanique-tutorial-v1","false");')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        load(ROOT/'index.html','?cliente=ramon');c.evaluate('BarAudio.setEnabled(false)');report['checks'].extend(c.evaluate(RULES))
        check('The direct link starts Ramon with an Old Fashioned',c.evaluate('document.getElementById("customer-name").textContent==="Ramon"&&document.getElementById("order-summary").textContent==="Old Fashioned"'))
        c.click('[data-dialogue-choice="story"]');c.click('#dialogue-skip')
        c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        for width,height in [(1280,850),(390,844),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.12)
            check(f'{width}px / portrait, dialogue and choices fit',c.evaluate('document.getElementById("rpg-portrait").naturalWidth>0&&document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1&&document.getElementById("rpg-choices").getBoundingClientRect().bottom<=innerHeight'))
            c.screenshot(f'ramon-story-{width}.png')
        c.call('Emulation.setDeviceMetricsOverride',width=1280,height=850,deviceScaleFactor=1,mobile=False)
        c.click('[data-dialogue-choice="kind"]');c.click('[data-dialogue-choice="accept"]');c.click('[data-glass="low"]');c.click('#large-ice');c.click('#stage-next')
        for name,ml in [('Whisky Verve',60),('Xarope simples',10)]:
            c.click('[data-bottle='+json.dumps(name)+']');c.hold('#hold-pour',ml/20);c.click('#mixing-rest')
        c.click('[data-bottle="Bitter"]')
        for _ in range(4):c.click('#add-dash')
        c.click('#stage-next');c.click('#prep-ice');c.hold('#hold-mix',15.3);c.click('#finish-mix');c.click('#strain-single');c.click('[data-garnish="orange-peel"]');c.click('[data-garnish="cherry"]');c.click('#stage-next')
        check('A real correctly prepared whisky cocktail scores 100 and earns a tip',c.evaluate('document.getElementById("result-dialog").open&&document.querySelector(".result-score").firstChild.textContent==="100"&&document.querySelector(".tip-award strong").textContent==="+R$ 13"'))
        check('After tasting Ramon praises the drink and prefers Chopp Patanegra',c.evaluate('document.querySelector(".reaction-speech blockquote").textContent.includes("excelente")&&document.querySelector(".reaction-speech blockquote").textContent.includes("prefiro o Chopp Patanegra")'))
        c.screenshot('ramon-good-drink.png');tips=c.evaluate('document.querySelector("[data-night-tips]").textContent');c.click('[data-npc-reply="0"]')
        check('The player can joke back without duplicating the reward',c.evaluate('document.querySelector(".reaction-speech blockquote").textContent.includes("Chopp Patanegra")&&document.querySelector("[data-night-tips]").textContent')==tips)
        c.click('#next-drink');c.click('#training')
        for index in range(28):
            valid=c.evaluate(f'''(()=>{{const picker=document.getElementById('recipe-picker');picker.value={json.dumps(str(index))};picker.dispatchEvent(new Event('change'));return document.getElementById('customer-actor').dataset.person!=='ramon'||BAR_RAMON_GUESTS[0].acceptsRecipe(BAR_RECIPES[{index}]);}})()''')
            if not valid:raise AssertionError('Practice shows Ramon asking for a non-whisky cocktail')
        check('Practice never shows Ramon requesting a non-whisky drink',True)
        load(ROOT/'index.html','?cliente=ramon');c.evaluate('BarAudio.setEnabled(false)');empty_order()
        check('An empty glass keeps the joke but loses reputation and earns no tip',c.evaluate('document.querySelector(".reaction-speech blockquote").textContent.includes("faltou o drink")&&document.querySelector(".reaction-speech blockquote").textContent.includes("Chopp Patanegra")&&document.querySelector(".tip-award strong").textContent==="Sem gorjeta"&&document.querySelector("[data-night-lives]").textContent.split("♥").length===3'))
        load(ROOT/'index.html','?cliente=ramon')
        c.evaluate('(()=>{const proto=BarCustomers.NightShift.prototype,original=proto.tick;proto.tick=function(dt){proto.tick=original;return original.call(this,10000);};})()');c.click('[data-dialogue-choice="accept"]');time.sleep(.15)
        check('A real timeout uses Ramon farewell and the Patanegra reference',c.evaluate('document.querySelector(".patron-reaction").dataset.mood==="left"&&document.querySelector(".reaction-speech blockquote").textContent.includes("Chopp Patanegra")'))
        load(ROOT/'assets/customers/ramon.html');c.evaluate('(async()=>await Promise.all([...document.images].map(i=>i.decode())))()')
        check('The catalogue exposes only his four whisky orders',c.evaluate('document.querySelectorAll("#preview-drink option").length===4&&document.querySelector(".play").getAttribute("href").endsWith("?cliente=ramon")'))
        c.click('[data-topic="happy"]');check('The preview uses his actual tasting script',c.evaluate('document.getElementById("speech").textContent.includes(BAR_RAMON_GUESTS[0].happy)'))
        for width,height in [(1280,850),(320,740)]:
            c.call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=width<700);time.sleep(.12)
            check(f'{width}px / Ramon catalogue fits horizontally',c.evaluate('document.documentElement.scrollWidth<=innerWidth'));c.screenshot(f'ramon-preview-{width}.png')
        check('Ramon has no runtime exceptions',not c.exceptions);report['passed']=True
    except Exception as error:
        report.update(passed=False,error=str(error))
        if c:report['exceptions']=c.exceptions;c.screenshot('ramon-failure.png')
        raise
    finally:
        (OUT/'ramon-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'passed':report.get('passed'),'checks':len(report['checks']),'error':report.get('error')}),flush=True)
        if c:
            try:c.call('Browser.close')
            except Exception:pass
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=8)
        if profile.is_relative_to(OUT.resolve()) and profile.exists():shutil.rmtree(profile,ignore_errors=True)

if __name__=='__main__':main()
