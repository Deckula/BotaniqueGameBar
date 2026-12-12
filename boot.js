/* Entrada do bar: recursos preparados antes do primeiro cliente e fullscreen por gesto. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id),root=document.documentElement;
  let phase='loading',startHandler=null,started=false,critical=false,running=false,noticeTimer=0,fullscreenError=null;
  let items=[],failures=[],faults=[];const warmImages=new Set();
  let resolveReady;let ready=new Promise(resolve=>{resolveReady=resolve;});
  const gameRoots=()=>document.querySelectorAll('.topbar,.layout,.mobile-nav,body>dialog');
  const currentFullscreen=()=>document.fullscreenElement||document.webkitFullscreenElement;
  const canFullscreen=()=>!!(root.requestFullscreen||root.webkitRequestFullscreen)&&document.fullscreenEnabled!==false&&document.webkitFullscreenEnabled!==false;
  function notice(text){$('fullscreen-notice').textContent=text;$('fullscreen-notice').hidden=false;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>{$('fullscreen-notice').hidden=true;},4500);}
  function syncFullscreen(){
    const active=!!currentFullscreen(),available=canFullscreen();
    document.querySelectorAll('[data-fullscreen-toggle]').forEach(button=>{
      button.hidden=!available;button.setAttribute('aria-pressed',String(active));button.title=active?'Sair da tela cheia':'Entrar em tela cheia';button.setAttribute('aria-label',button.title);
      const path=button.querySelector('path');if(path)path.setAttribute('d',active?'M9 3V9H3M15 3V9H21M9 21V15H3M15 21V15H21':'M3 9V3H9M15 3H21V9M21 15V21H15M9 21H3V15');
    });
  }
  function enterFullscreen(){
    if(currentFullscreen())return Promise.resolve(true);if(!canFullscreen())return Promise.resolve(false);fullscreenError=null;
    try{
      const result=root.requestFullscreen?root.requestFullscreen({navigationUI:'hide'}):root.webkitRequestFullscreen();
      return Promise.resolve(result).then(()=>{syncFullscreen();return true;}).catch(error=>{fullscreenError=error.name+': '+error.message;notice('O jogo abriu na janela. Use o botão de tela cheia para tentar novamente.');syncFullscreen();return false;});
    }catch(error){fullscreenError=error.name+': '+error.message;notice('O jogo abriu na janela. A tela cheia continua disponível no cabeçalho.');return Promise.resolve(false);}
  }
  function toggleFullscreen(){
    if(!currentFullscreen())return enterFullscreen();
    try{const exit=document.exitFullscreen||document.webkitExitFullscreen;return Promise.resolve(exit.call(document)).catch(()=>{});}catch{return Promise.resolve(false);}
  }
  function render(){
    const loaded=items.filter(i=>['ready','fallback'].includes(i.status)).length,total=items.length,percent=total?Math.floor(loaded/total*100):0;
    $('boot-percent').textContent=percent+'%';$('boot-fill').style.width=percent+'%';$('boot-progress').setAttribute('aria-valuenow',String(percent));
    root.dataset.boot=phase;
    const isReady=phase==='ready',failed=phase==='failed';
    $('boot-start').disabled=!isReady&&!failed;$('boot-retry').hidden=!failed||critical;
    $('boot-windowed').hidden=(!isReady&&!failed)||critical||!canFullscreen();
    $('boot-start').textContent=critical?'Recarregar o bar':failed?'Entrar mesmo assim':canFullscreen()?'Entrar em tela cheia':'Entrar no Botanique';
    $('boot-title').textContent=critical?'O bar não conseguiu abrir.':failed?'Faltaram alguns detalhes.':isReady?'O bar está pronto.':'Uma noite no Botanique.';
    const caption=critical?'Recarregue a página para preparar o jogo novamente.':failed?'Algumas artes não carregaram. Você pode tentar novamente ou entrar assim mesmo.':isReady?'Sua bancada, seus clientes, suas histórias.':percent<35?'Organizando as garrafas e preparando a bancada…':percent<75?'Cuidando dos copos, do gelo e dos detalhes…':'Preparando o ambiente e os sons do bar…';
    if($('boot-caption').textContent!==caption)$('boot-caption').textContent=caption;
    $('boot-screen').setAttribute('aria-busy',String(phase==='loading'));
  }
  function gather(){
    const urls=new Map(),add=(source,base=document.baseURI)=>{
      if(!source||typeof source!=='string')return;
      const url=new URL(source,base).href;if(!urls.has(url))urls.set(url,{id:url,src:url,type:'image',status:'pending'});
    };
    const walk=(value,base)=>{if(!value||typeof value!=='object')return;if(value.file)add(value.file,base);Object.values(value).forEach(child=>{if(child&&typeof child==='object')walk(child,base);});};
    add('assets/brand/botanique-logo.png');add('assets/immersive/bar-room.png');
    for(const name of ['vodka-verve','gin-verve','whisky-verve','rum-bacardi','rum-verve','tequila','licor-43','bitter','syrup','prebatch','shaker','mixing-glass','jigger'])add('assets/immersive/'+name+'.png');
    Object.values(window.BAR_PRODUCT_ASSETS||{}).forEach(asset=>add(asset.src));
    (window.BAR_RECIPES||[]).forEach(recipe=>{if(recipe.photo)add(recipe.photo);});
    (window.BarCustomers?.PEOPLE||[]).forEach(person=>add(person.image));
    Object.values(window.BarEmotions?.atlases||{}).forEach(addSource=>add(addSource));
    walk(window.BAR_RASTER,window.BAR_RASTER?.base||document.baseURI);
    walk(window.BAR_TOOL_ART,window.BAR_TOOL_ART?.base||document.baseURI);
    walk(window.BAR_UTENSILS,new URL('assets/utensils/',document.baseURI).href);
    document.querySelectorAll('img[src],svg image[href]').forEach(image=>add(image.getAttribute('src')||image.getAttribute('href')));
    return [...urls.values(),...Object.keys(window.BAR_RECORDINGS||{}).map(key=>({id:key,type:'sound',status:'pending'})),{id:'fonts',type:'fonts',status:'pending'}];
  }
  function imageReady(item){
    return new Promise((resolve,reject)=>{
      const image=new Image();let settled=false;
      const finish=error=>{if(settled)return;settled=true;clearTimeout(timer);image.onload=image.onerror=null;if(error)reject(error);else{warmImages.add(image);resolve();}};
      const timer=setTimeout(()=>finish(Error('Image timeout')),20000);
      image.decoding='async';image.onload=()=>{if(image.decode)image.decode().then(()=>finish()).catch(finish);else finish();};image.onerror=()=>finish(Error('Image unavailable'));image.src=item.src;
    });
  }
  function audit(){
    const functions=[window.BarEngine?.DrinkGame,window.BarCustomers?.NightShift,window.BarConversations?.Conversation,window.BarHands?.create,window.BarGlassware?.render,window.BarParticles?.splash,window.BarTutorial?.create,window.BarEmotions?.paint,window.BarAudio?.preload];
    return !!startHandler&&Array.isArray(window.BAR_RECIPES)&&BAR_RECIPES.length>0&&functions.every(f=>typeof f==='function')&&!!window.BAR_PRODUCT_ASSETS&&!!window.BAR_RASTER&&!!window.BAR_TOOL_ART&&!!window.BAR_RECORDINGS&&[...document.querySelectorAll('link[rel=stylesheet]')].every(link=>!!link.sheet)&&!faults.length;
  }
  async function load(retry=false){
    if(running||started)return;running=true;phase='loading';
    if(retry)ready=new Promise(resolve=>{resolveReady=resolve;});
    if(!audit()){critical=true;phase='failed';running=false;render();resolveReady(false);return;}
    if(!retry)items=gather();else items.forEach(item=>{if(item.status==='failed')item.status='pending';});
    failures=[];render();
    const mark=(item,status)=>{item.status=status;render();};
    const images=items.filter(item=>item.type==='image'&&item.status==='pending');let next=0;
    const workers=Array.from({length:Math.min(5,images.length)},async()=>{
      while(next<images.length){const item=images[next++];try{await imageReady(item);mark(item,'ready');}catch{failures.push(item.id);mark(item,'failed');}}
    });
    const soundItems=items.filter(item=>item.type==='sound'&&item.status==='pending');
    const soundJob=(async()=>{
      if(!soundItems.length)return;
      try{await BarAudio.preload(({key,ok})=>{const item=soundItems.find(i=>i.id===key);if(item)mark(item,ok?'ready':'fallback');});}catch{}
      soundItems.forEach(item=>{if(item.status==='pending')mark(item,'fallback');});
    })();
    const fontItem=items.find(item=>item.type==='fonts');
    const fontJob=(async()=>{if(fontItem.status!=='pending')return;try{await Promise.race([document.fonts?.ready||Promise.resolve(),new Promise(resolve=>setTimeout(resolve,5000))]);mark(fontItem,'ready');}catch{mark(fontItem,'fallback');}})();
    await Promise.all([...workers,soundJob,fontJob]);
    phase=failures.length?'failed':'ready';running=false;render();resolveReady(!failures.length);
    if(phase==='ready'&&(!document.activeElement||document.activeElement===document.body||$('boot-screen').contains(document.activeElement)))$('boot-start').focus({preventScroll:true});
  }
  function start({fullscreen=true,audio=true}={}){
    if(started||running||critical||!['ready','failed'].includes(phase)||!startHandler)return false;
    // A solicitação ocorre no próprio clique, antes de qualquer await perder a ativação.
    if(fullscreen)void enterFullscreen();
    root.dataset.boot='playing';
    try{startHandler();}catch(error){faults.push(error.message);critical=true;phase='failed';render();return false;}
    started=true;phase='playing';root.dataset.boot='playing';$('boot-screen').hidden=true;warmImages.clear();gameRoots().forEach(element=>{element.inert=false;});
    if(audio)void window.BarAudio?.unlock();syncFullscreen();
    document.dispatchEvent(new CustomEvent('bar-started'));
    (document.querySelector('.rpg-choice')||$('stage-next'))?.focus({preventScroll:true});return true;
  }
  window.BarBoot={get ready(){return ready;},start,onStart(fn){startHandler=fn;},get playing(){return started;},getState:()=>({phase,total:items.length,loaded:items.filter(i=>i.status==='ready'||i.status==='fallback').length,failed:[...failures],critical,faults:[...faults],items:items.map(({id,type,status})=>({id,type,status})),fullscreen:!!currentFullscreen(),fullscreenError}),enterFullscreen,toggleFullscreen};
  window.addEventListener('error',event=>{if(!started&&(event.error||event.target?.tagName==='SCRIPT'))faults.push(event.message||event.target.src);},true);
  document.addEventListener('fullscreenchange',syncFullscreen);document.addEventListener('webkitfullscreenchange',syncFullscreen);
  document.addEventListener('click',event=>{if(event.target.closest('[data-fullscreen-toggle]'))void toggleFullscreen();});
  $('boot-start').addEventListener('click',()=>critical?location.reload():start());
  $('boot-windowed').addEventListener('click',()=>start({fullscreen:false}));$('boot-retry').addEventListener('click',()=>load(true));
  gameRoots().forEach(element=>{element.inert=true;});syncFullscreen();
  document.addEventListener('DOMContentLoaded',()=>{void load();},{once:true});
})();
