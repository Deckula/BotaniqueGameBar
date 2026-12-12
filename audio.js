/* Gravações fornecidas pelo usuário, com síntese para os demais efeitos e fallback offline. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id),clamp=(n,a=0,b=1)=>Math.min(b,Math.max(a,n)),TAU=Math.PI*2;
  const defaults={enabled:true,master:.65,music:.18,ambience:.42,effects:.8,dialogue:.5};
  let settings={...defaults};
  try{const saved=JSON.parse(localStorage.getItem('botanique-audio-v1')||'{}');for(const key of Object.keys(defaults))if(key==='enabled'?typeof saved[key]==='boolean':Number.isFinite(saved[key]))settings[key]=key==='enabled'?saved[key]:clamp(saved[key]);}catch{}
  let supported=!!(window.AudioContext||window.webkitAudioContext);
  let ctx=null,master=null,analyser=null,channels={},unlocked=false,resuming=null,paused=false,scene='bar',musicBeat=0,nextBeat=0,nextRoom=0,lastTalk=0,lastEvent={};
  let pourVoice=null,pourKind=null,roomVoice=null,mixVoice=null,musicVoice=null,mixing=null,nextMix=0,variant=0;
  let musicIndex=0,musicOffset=0,musicStarted=0,musicStartOffset=0,recordingStatus='idle';
  const recorded=new Map(),recordingFailures=[];let recordingPromise=null;
  const recordedKey=kind=>['pour-dose','strain','spill'].includes(kind)?'pour-glass':kind;
  const voices=new Set(),samples=new Map();
  let seed=0x2b719a;
  const random=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296;};
  const midi=n=>440*Math.pow(2,(n-69)/12);
  const ramp=(param,value,time=.045)=>{if(!ctx)return;param.cancelScheduledValues(ctx.currentTime);param.setTargetAtTime(value,ctx.currentTime,Math.max(.004,time));};
  function loadRecordings(decoder=ctx,onProgress){
    if(recordingPromise)return recordingPromise;if(!decoder)return Promise.resolve();
    recordingStatus='loading';
    recordingPromise=Promise.all(Object.entries(window.BAR_RECORDINGS||{}).map(async([key,asset])=>{
      let ok=false;
      try{
        const binary=atob(asset.data),bytes=new Uint8Array(binary.length);
        for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
        const buffer=await decoder.decodeAudioData(bytes.buffer);recorded.set(key,buffer);ok=true;
      }catch{recordingFailures.push(key);}
      onProgress?.({key,ok});
    })).then(()=>{
      recordingStatus=recordingFailures.length?'partial':'ready';
      if(roomVoice&&!roomVoice.recorded){stopVoice(roomVoice);roomVoice=null;}
      ensureRoom();ensureMusic();
    });return recordingPromise;
  }
  async function preload(onProgress){
    if(recordingPromise){await recordingPromise;return {status:recordingStatus,failed:[...recordingFailures]};}
    if(!supported)return {status:'unavailable',failed:[]};
    let decoder;
    try{
      const Offline=window.OfflineAudioContext||window.webkitOfflineAudioContext;
      decoder=Offline?new Offline(2,1,32000):new (window.AudioContext||window.webkitAudioContext)();
      await loadRecordings(decoder,onProgress);
      const kinds=['tap','choice','glass','bottle','metal','ice','big-ice','lid-close','lid-open','wood','garnish','salt','pour-dose','strain','spill','shake','stir','pour','room',...(window.BarCustomers?.PEOPLE||[]).map(person=>'voice-'+person.id)];
      for(const kind of kinds)for(let variant=0;variant<3;variant++)sample(kind,variant,decoder);
      return {status:recordingStatus,failed:[...recordingFailures]};
    }catch{return {status:'unavailable',failed:[]};}
    finally{if(decoder?.close)void decoder.close().catch(()=>{});}
  }
  function sample(kind,index=0,context=ctx){
    const key=kind+':'+index;if(samples.has(key))return samples.get(key);
    const rate=24000,durations={tap:.065,choice:.12,glass:.8,bottle:.24,metal:.35,ice:.65,'big-ice':.7,'lid-close':.3,'lid-open':.26,wood:.19,garnish:.16,salt:.2,'pour-dose':.5,strain:.85,spill:.6,shake:.2,stir:.3,pour:2,room:4};
    const duration=kind.startsWith('voice-')?.065:durations[kind]||.2;
    const buffer=context.createBuffer(1,Math.ceil(rate*duration),rate),data=buffer.getChannelData(0);
    let a=0,b=0,peak=0;
    const detune=1+(index-1)*.035;
    const modal=(t,frequencies,decay)=>frequencies.reduce((sum,f,i)=>sum+Math.sin(TAU*f*detune*t)*Math.exp(-t*(decay+i*3))/(i+1),0);
    for(let i=0;i<data.length;i++){
      const t=i/rate,n=random()*2-1;a=.92*a+.08*n;b=.985*b+.015*n;
      const attack=Math.min(1,t/.003);let v=0;
      if(kind==='tap'||kind==='choice')v=(Math.sin(TAU*185*t)*.35+a*.8)*Math.exp(-t*80)*attack;
      else if(kind==='glass')v=(modal(t,[890,1327,2210,3127,4870],9)*.3+n*Math.exp(-t*950)*.16)*attack;
      else if(kind==='metal'||kind==='lid-close')v=(modal(t,[1430,2417,3551,5180],23)*.27+n*Math.exp(-t*230)*.2)*attack;
      else if(kind==='lid-open')v=a*.9*Math.sin(Math.PI*t/duration)*Math.exp(-t*6)+modal(Math.max(0,t-.13),[1850,2797,4131],33)*.12*(t>.13?1:0);
      else if(kind==='bottle')v=(modal(t,[1020,1920,2825],30)*.22+b*2)*Math.exp(-t*12)*attack;
      else if(kind==='wood')v=(Math.sin(TAU*(140-80*t)*t)*.52+a*2.4)*Math.exp(-t*27)*attack;
      else if(kind==='ice'||kind==='big-ice'){
        const points=kind==='ice'?[0,.055,.13,.23]:[0,.12],factor=kind==='ice'?1:.72;
        for(const start of points){const u=t-start;if(u>=0)v+=(modal(u,[1670*factor,2483*factor,3931*factor,5370*factor],19)*.22+n*Math.exp(-u*270)*.17)*Math.min(1,u/.002);}
      }else if(kind==='garnish'||kind==='salt')v=(n-a)*.3*Math.pow(Math.sin(Math.PI*t/duration),2)*Math.exp(-t*10);
      else if(['pour','pour-dose','strain','spill'].includes(kind)){
        const liquid=a*.8+b*1.6+Math.sin(TAU*145*t+2.5*Math.sin(TAU*5*t))*.025;
        const bubbles=.6+.4*Math.sin(TAU*(kind==='strain'?8:5.5)*t+.7*Math.sin(TAU*2*t));
        const envelope=kind==='pour'?1:Math.pow(Math.sin(Math.PI*t/duration),.6);
        v=liquid*bubbles*envelope*(kind==='spill'?1.5:1);
      }else if(kind==='shake'){
        const grain=Math.pow(Math.sin(Math.PI*t/duration),.7);
        v=(n*.13+a*1.25+modal(t,[1817,2791,4213],45)*.12)*grain;
        if(t>.06)v+=modal(t-.06,[2110,3297,5500],36)*.07;
      }else if(kind==='stir')v=(a*.55+b*1.7)*Math.pow(Math.sin(Math.PI*t/duration),1.1)+modal(t,[1320,2477,3811],30)*.055*attack;
      else if(kind==='room')v=b*3+a*.16;
      else if(kind.startsWith('voice-')){
        const pitch={camila:225,davi:145,helena:190,rafa:175,marcos:125,deivid:138,ramon:152,jean:155,'camila-critica':205}[kind.slice(6)]||180;
        v=(Math.sin(TAU*pitch*t)+Math.sin(TAU*pitch*2*t)*.3+Math.sin(TAU*pitch*3*t)*.1)*Math.sin(Math.PI*t/duration)*.12;
      }
      if(kind==='room'||kind==='pour')v*=Math.min(1,t/.015,(duration-t)/.015);
      data[i]=v;peak=Math.max(peak,Math.abs(v));
    }
    if(peak>.92)for(let i=0;i<data.length;i++)data[i]*=.92/peak;
    samples.set(key,buffer);return buffer;
  }
  function build(){
    if(ctx)return true;if(!supported)return false;
    try{
      ctx=new (window.AudioContext||window.webkitAudioContext)();
      const bus=ctx.createGain(),compressor=ctx.createDynamicsCompressor();
      compressor.threshold.value=-15;compressor.knee.value=15;compressor.ratio.value=8;compressor.attack.value=.004;compressor.release.value=.16;
      master=ctx.createGain();master.gain.value=0;analyser=ctx.createAnalyser();analyser.fftSize=1024;analyser.smoothingTimeConstant=.4;
      bus.connect(compressor);compressor.connect(master);master.connect(analyser);analyser.connect(ctx.destination);
      const reverb=ctx.createConvolver(),wet=ctx.createGain();wet.gain.value=.32;
      const impulse=ctx.createBuffer(2,Math.floor(ctx.sampleRate*.7),ctx.sampleRate);
      for(let c=0;c<2;c++){const data=impulse.getChannelData(c);let smooth=0;for(let i=0;i<data.length;i++){smooth=.6*smooth+.4*(random()*2-1);data[i]=smooth*Math.pow(1-i/data.length,3)*.5;}}
      reverb.buffer=impulse;reverb.connect(wet);wet.connect(bus);
      for(const name of ['music','ambience','effects','dialogue']){const gain=ctx.createGain(),send=ctx.createGain();gain.connect(bus);gain.connect(send);send.gain.value=name==='ambience'?0:name==='effects'?.15:.09;send.connect(reverb);channels[name]=gain;}
      applyGains();void loadRecordings();return true;
    }catch{if(ctx)void ctx.close().catch(()=>{});ctx=null;supported=false;renderControls();return false;}
  }
  function applyGains(){
    if(!ctx)return;
    const duck=scene==='dialogue'?.52:scene==='paused'?.38:scene==='result'?.6:1;
    ramp(master.gain,settings.enabled&&!paused?settings.master:0,.018);
    for(const name of Object.keys(channels))ramp(channels[name].gain,settings[name]*(name==='music'?duck:name==='ambience'&&scene==='dialogue'?.6:1));
  }
  function remember(){try{localStorage.setItem('botanique-audio-v1',JSON.stringify(settings));}catch{}}
  function audible(){return !!(ctx&&unlocked&&settings.enabled&&!paused&&ctx.state==='running');}
  function track(source,gain,channel,at,end,offset=0){
    const voice={source,gain,channel,stopping:false,stop(){this.stopping=true;try{source.stop();}catch{}gain.disconnect();voices.delete(voice);}};
    voices.add(voice);source.onended=()=>{source.disconnect();gain.disconnect();voices.delete(voice);if(!voice.stopping)voice.onFinish?.();};
    if(source.buffer)source.start(at,offset);else source.start(at);
    if(Number.isFinite(end))source.stop(end);return voice;
  }
  function playBuffer(kind,{volume=.45,channel='effects',at,rate=1,loop=false,offset=0}={}){
    if(!audible()||settings[channel]<=0)return null;
    const time=at??ctx.currentTime,source=ctx.createBufferSource(),gain=ctx.createGain();
    const key=recordedKey(kind),buffer=recorded.get(key),fallback=kind==='dash'?'pour-dose':kind==='pour-glass'?'pour':kind==='crowd'?'room':kind;
    source.buffer=buffer||sample(fallback,fallback==='room'||fallback==='pour'||fallback.startsWith('voice-')?0:(variant++%3));source.playbackRate.value=rate;source.loop=loop;
    offset=clamp(offset,0,Math.max(0,source.buffer.duration-.001));
    const limit=buffer?({'pour-dose':.55,strain:.85,spill:.6}[kind]??Infinity):Infinity;
    const duration=Math.min(source.buffer.duration-offset,limit)/rate;
    gain.gain.value=loop?0:volume;source.connect(gain);gain.connect(channels[channel]);
    if(buffer&&!loop){gain.gain.setValueAtTime(volume,time+Math.max(0,duration-.025));gain.gain.linearRampToValueAtTime(0,time+duration);}
    const voice=track(source,gain,channel,time,loop?Infinity:time+duration,offset);voice.recorded=!!buffer;voice.key=key;
    if(loop)gain.gain.setTargetAtTime(volume,time,.035);return voice;
  }
  function stopVoice(voice){
    if(!voice||!ctx)return;
    voice.stopping=true;
    const now=ctx.currentTime;voice.gain.gain.cancelScheduledValues(now);voice.gain.gain.setTargetAtTime(0,now,.015);
    try{voice.source.stop(now+.09);}catch{}
  }
  function note(pitch,at,duration,volume=.035,channel='music',type='keys'){
    if(!audible()||settings[channel]<=0)return;
    const gain=ctx.createGain(),osc=ctx.createOscillator();osc.type=type==='bass'?'triangle':'sine';osc.frequency.setValueAtTime(midi(pitch),at);
    gain.gain.setValueAtTime(.0001,at);gain.gain.exponentialRampToValueAtTime(Math.max(.0002,volume),at+.012);gain.gain.exponentialRampToValueAtTime(.0001,at+duration);
    osc.connect(gain);gain.connect(channels[channel]);track(osc,gain,channel,at,at+duration+.015);
    if(type==='keys'){
      const overtone=ctx.createOscillator(),toneGain=ctx.createGain();overtone.type='sine';overtone.frequency.value=midi(pitch)*2.002;
      toneGain.gain.setValueAtTime(volume*.25,at);toneGain.gain.exponentialRampToValueAtTime(.0001,at+Math.min(.45,duration));overtone.connect(toneGain);toneGain.connect(channels[channel]);track(overtone,toneGain,channel,at,at+Math.min(.46,duration)+.02);
    }
  }
  function jingle(notes,{channel='effects',volume=.07,gap=.11}={}){if(!audible())return;notes.forEach((n,i)=>note(n,ctx.currentTime+.015+i*gap,.24,volume,channel));}
  function play(kind='tap',options={}){
    if(!audible())return;
    const now=ctx.currentTime,minGap=kind==='tap'?.055:kind==='error'?.3:.035;
    if(now-(lastEvent[kind]??-99)<minGap)return;lastEvent[kind]=now;
    if(kind==='success')return jingle([67,72,76],{volume:.045});
    if(kind==='tip')return jingle([76,79,84],{volume:.065,gap:.075});
    if(kind==='arrival')return jingle([74,81],{volume:.035,gap:.16});
    if(kind==='win')return jingle([62,65,69,72,77,81],{volume:.06,gap:.13});
    if(kind==='lose')return jingle([65,62,57],{volume:.04,gap:.19});
    if(kind==='error')return jingle([55,52],{volume:.028,gap:.09});
    if(kind==='patience-warning')return jingle(options.level>=3?[55,50,55]:[62,57],{volume:.032,gap:options.level>=3?.1:.14});
    const aliases={place:'glass',choice:'choice',paper:'garnish',coador:'metal'};
    playBuffer(aliases[kind]||kind,{volume:kind==='tap'?.16:kind==='wood'?.65:kind==='shake'?.7:kind==='strain'?.9:kind==='garnish'||kind==='paper'?.45:.55,...options});
  }
  function talk(person,text){
    if(!audible()||!text||!/[\p{L}\p{N}]/u.test(text)||ctx.currentTime-lastTalk<.095)return;
    lastTalk=ctx.currentTime;playBuffer('voice-'+person,{volume:.6,channel:'dialogue',rate:.96+random()*.08});
  }
  function ensureRoom(){
    if(audible()&&settings.ambience>0&&!roomVoice)roomVoice=playBuffer(recorded.has('crowd')?'crowd':'room',{loop:true,channel:'ambience',volume:recorded.has('crowd')?.17:.09});
    if((!audible()||settings.ambience===0)&&roomVoice){stopVoice(roomVoice);roomVoice=null;}
  }
  function stopMusic(){
    if(!musicVoice)return;
    musicOffset=(musicStartOffset+Math.max(0,ctx.currentTime-musicStarted))%musicVoice.source.buffer.duration;
    stopVoice(musicVoice);musicVoice=null;
  }
  function ensureMusic(){
    if(!audible()||settings.music===0){stopMusic();return;}
    const key='music-'+(musicIndex%2?'b':'a');if(musicVoice||!recorded.has(key))return;
    musicStartOffset=musicOffset;musicStarted=ctx.currentTime;
    musicVoice=playBuffer(key,{channel:'music',volume:.22,offset:musicOffset});
    if(musicVoice)musicVoice.onFinish=()=>{musicVoice=null;musicOffset=0;musicIndex=(musicIndex+1)%2;};
  }
  function stopActions(){if(pourVoice){stopVoice(pourVoice);pourVoice=null;}if(mixVoice){stopVoice(mixVoice);mixVoice=null;}pourKind=null;mixing=null;nextMix=0;}
  function stopAll(){stopActions();stopMusic();roomVoice=null;for(const voice of [...voices])stopVoice(voice);nextBeat=0;}
  function frame({pouring=false,pourKind:recipient='jigger',mixing:mix=false,tool='shaker',blocked=false,conversation=false,result=false}={}){
    const nextScene=conversation?'dialogue':blocked?'paused':result?'result':'bar';
    if(scene!==nextScene){scene=nextScene;applyGains();}
    if(!audible()||blocked||settings.effects===0){stopActions();return;}
    const nextPour=recipient==='glass'?'pour-glass':'pour';
    if(pourVoice&&(!pouring||pourKind!==nextPour||!pourVoice.recorded&&recorded.has(nextPour))){stopVoice(pourVoice);pourVoice=null;}
    if(pouring&&!pourVoice){pourKind=nextPour;pourVoice=playBuffer(nextPour,{loop:true,volume:recorded.has(nextPour)?.65:1});}
    const action=mix?(tool==='shaker'?'shake':'stir'):null;
    if(mixing!==action){if(mixVoice){stopVoice(mixVoice);mixVoice=null;}mixing=action;nextMix=ctx.currentTime;}
    if(mixing&&recorded.has(mixing)&&!mixVoice)mixVoice=playBuffer(mixing,{loop:true,volume:mixing==='shake'?.65:.7});
  }
  function schedule(){
    if(!audible())return;ensureRoom();ensureMusic();const now=ctx.currentTime;
    if(mixing&&!recorded.has(mixing)&&now>=nextMix){playBuffer(mixing,{volume:mixing==='shake'?.65:.8,rate:.92+random()*.16});nextMix=now+(mixing==='shake'?.18:.32);}
    if(settings.ambience>0&&now>=nextRoom){playBuffer('glass',{channel:'ambience',volume:.035,rate:.8+random()*.3});nextRoom=now+4+random()*7;}
    if(settings.music>0&&!recorded.has('music-a')&&!recorded.has('music-b')){
      const beat=60/78,chords=[[50,53,57,60,64],[43,53,59,62,69],[48,52,55,59,62],[45,55,61,64,70],[41,53,57,60,64],[46,56,62,65,69],[40,52,55,59,62],[45,55,61,64,67]];
      if(nextBeat<now-.3)nextBeat=now+.07;
      while(nextBeat<now+.18){
        const bar=Math.floor(musicBeat/4)%chords.length,position=musicBeat%4,chord=chords[bar];
        if(position===0||position===2)chord.slice(1).forEach((n,i)=>note(n,nextBeat+i*.018,1.25,.018,'music'));
        note(chord[0]-12+(position===2?7:0),nextBeat,.48,.045,'music','bass');
        if(position===1||position===3){playBuffer('salt',{channel:'music',volume:.06,at:nextBeat,rate:.7});if(bar%2===0)note(chord[2]+12,nextBeat+.17,.35,.016,'music');}
        nextBeat+=beat;musicBeat++;
      }
    }
    if($('audio-dialog').open){const level=Math.min(100,measure()*800);$('audio-meter').style.width=level+'%';}
  }
  async function unlock(){
    if(!settings.enabled||!supported)return false;
    if(resuming)return resuming;
    if(!build())return false;
    unlocked=true;paused=document.hidden;
    resuming=Promise.resolve().then(async()=>{if(!paused&&ctx.state!=='running')await ctx.resume();applyGains();ensureRoom();ensureMusic();renderControls();return ctx.state==='running';}).catch(()=>false).finally(()=>{resuming=null;});return resuming;
  }
  function setEnabled(enabled){settings.enabled=!!enabled;remember();if(!enabled){applyGains();stopAll();}else void unlock();renderControls();}
  function setVolume(channel,value){if(!['master','music','ambience','effects','dialogue'].includes(channel)||!Number.isFinite(value))return;settings[channel]=clamp(value);remember();applyGains();ensureRoom();ensureMusic();if(channel==='effects'&&settings.effects===0)stopActions();renderControls();}
  function measure(){if(!analyser||!audible())return 0;const values=new Float32Array(analyser.fftSize);analyser.getFloatTimeDomainData(values);let sum=0;for(const v of values)sum+=v*v;return Math.sqrt(sum/values.length);}
  function suspend(){paused=true;stopAll();applyGains();$('audio-meter').style.width='0%';if(ctx&&ctx.state==='running')void ctx.suspend().catch(()=>{});}
  function resume(){paused=document.hidden;if(!paused&&unlocked&&settings.enabled)void unlock();}
  function renderControls(){
    const active=settings.enabled&&unlocked,button=$('sound');button.setAttribute('aria-pressed',String(active));button.title=!supported?'Som indisponível':active?'Silenciar o jogo':settings.enabled?'Ativar o som':'Ligar o som';
    button.classList.toggle('is-muted',!active);button.querySelector('.sound-text').textContent=active?'Som ligado':settings.enabled?'Ativar som':'Som desligado';button.setAttribute('aria-label',button.title);
    $('audio-enabled').checked=settings.enabled;$('audio-preview').disabled=!settings.enabled||!supported;
    for(const key of ['master','music','ambience','effects','dialogue']){$('volume-'+key).value=String(Math.round(settings[key]*100));$('value-'+key).textContent=Math.round(settings[key]*100)+'%';}
    $('audio-unavailable').hidden=supported;if(!supported){button.disabled=true;$('audio-enabled').disabled=true;}
    if(!active||settings.master===0)$('audio-meter').style.width='0%';
  }
  $('sound').addEventListener('click',async()=>{if(!unlocked&&settings.enabled){if(await unlock())play('glass');}else setEnabled(!settings.enabled);});
  $('sound-settings').addEventListener('click',()=>{if(!$('audio-dialog').open)$('audio-dialog').showModal();document.dispatchEvent(new CustomEvent('bar-audio-panel',{detail:{open:true}}));if(settings.enabled)void unlock();});
  $('audio-close').addEventListener('click',()=>$('audio-dialog').close());
  $('audio-dialog').addEventListener('close',()=>document.dispatchEvent(new CustomEvent('bar-audio-panel',{detail:{open:false}})));
  $('audio-enabled').addEventListener('change',e=>setEnabled(e.target.checked));
  for(const key of ['master','music','ambience','effects','dialogue'])$('volume-'+key).addEventListener('input',e=>setVolume(key,Number(e.target.value)/100));
  $('audio-preview').addEventListener('click',async()=>{if(await unlock()){play('glass');setTimeout(()=>play('ice'),180);setTimeout(()=>play('pour-dose'),430);}});
  const gesture=e=>{if(window.BarBoot&&!BarBoot.playing||!e.isTrusted||e.repeat||e.target.closest?.('#sound,#sound-settings,#audio-dialog'))return;if(settings.enabled&&(!unlocked||ctx?.state==='suspended'))void unlock();};
  document.addEventListener('pointerdown',gesture,{capture:true,passive:true});document.addEventListener('keydown',gesture,true);
  window.addEventListener('blur',suspend);window.addEventListener('focus',resume);document.addEventListener('visibilitychange',()=>document.hidden?suspend():resume());
  const scheduler=setInterval(schedule,50);window.addEventListener('pagehide',()=>{clearInterval(scheduler);stopAll();if(ctx)void ctx.close().catch(()=>{});});
  window.BarAudio={play,talk,frame,unlock,preload,setEnabled,setVolume,measure,stopActions,getState:()=>({supported,unlocked,paused,context:ctx?.state||'locked',settings:{...settings},scene,pouring:!!pourVoice,mixing,voices:voices.size,recordings:{status:recordingStatus,loaded:[...recorded.keys()],failed:[...recordingFailures]},referenceVoices:[...voices].filter(v=>v.recorded&&!v.stopping).map(v=>({key:v.key,channel:v.channel,loop:v.source.loop})),musicTrack:musicVoice?.key||null,musicOffset:musicVoice?musicStartOffset+Math.max(0,ctx.currentTime-musicStarted):musicOffset})};
  renderControls();
})();
