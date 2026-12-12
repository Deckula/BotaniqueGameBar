(() => {
  'use strict';
  const {DrinkGame,GLASSES,GARNISHES,SUGAR,unitLabel,norm}=window.BarEngine;
  const recipes=window.BAR_RECIPES, $=id=>document.getElementById(id);
  const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const format=n=>(Math.round(n*10)/10).toLocaleString('pt-BR',{maximumFractionDigits:1});
  const measure=(amount,unit)=>format(amount)+' '+unitLabel(unit,amount).replace('unidade','un.');
  const toolNames={shaker:'Coqueteleira',mixing:'Mixing glass',glass:'Montagem no copo'};
  // Mesma paleta da visualização de esquema do guia, sem alterar os tons das fitas.
  const palette={'amarelo queimado':'#c18c26','bordo':'#7d243e','bordeaux':'#7d243e','marrom avermelhado':'#974b3f','azul':'#4f86c6','vermelho':'#c94c4c','vemelho':'#c94c4c','verde':'#5c9b62','verde claro':'#9acb83','laranja':'#e8893a','marrom escuro':'#5b3b2e','marrom':'#7a5747','amarelo':'#e2c149','roxo':'#7a5aa6','rosa':'#db8ca5','branco':'#f3f1ec','preto':'#171717','cinza':'#87929f','dourado':'#c5a157','transparente':'#b8ccd8'};
  const firstBottles=['Vodka Verve','Gin Verve','Whisky Verve','Rum Bacardi','Rum Verve','Tequila blanco','Licor 43','Bitter'];
  const bottles=[...new Set(recipes.flatMap(r=>r.ing.filter(i=>['ml','dash'].includes(i[2])||i[1]===null).map(i=>i[0])))].sort((a,b)=>{
    const ai=firstBottles.indexOf(a),bi=firstBottles.indexOf(b);
    return (ai<0?99:ai)-(bi<0?99:bi)||a.localeCompare(b,'pt-BR');
  });
  const bottleCategories=[
    {id:'spirits',name:'Destilados',description:'Vodka, gin, whisky, rum, tequila e cachaça',test:/vodka|gin |whisky|^rum |tequila|cachaca/},
    {id:'liqueurs',name:'Licores & bitters',description:'Licores, bitter e vermouth',test:/licor|bitter|vermouth/},
    {id:'batches',name:'Pré-batches',description:'Preparos da casa e drinks prontos para completar',test:/^(pre-batch|preshh)/},
    {id:'syrups',name:'Xaropes',description:'Xaropes para adoçar e aromatizar',test:/^xarope/},
    {id:'bases',name:'Sucos & bases',description:'Sucos, concentrados, limone e café',test:/suco|concentrado|limone|cafe/},
    {id:'extras',name:'Complementos',description:'Água com gás, tônica e albumina',test:/.*/}
  ];
  const categoryFor=name=>bottleCategories.find(c=>c.test.test(norm(name))&&(!/^(pre-batch|preshh)/.test(norm(name))||c.id==='batches'));
  const stockTooltip=document.createElement('div');stockTooltip.id='stock-tooltip';stockTooltip.className='stock-tooltip';stockTooltip.role='tooltip';stockTooltip.hidden=true;document.body.append(stockTooltip);
  function hideStockTooltip(){stockTooltip.hidden=true;}
  function showStockTooltip(item){
    if(!item?.dataset.bottle)return hideStockTooltip();
    const name=item.dataset.bottle,category=categoryFor(name),r=item.getBoundingClientRect();
    stockTooltip.innerHTML=`<strong>${esc(name)}</strong>${window.BAR_PRODUCT_ASSETS?.[name]?.description?`<span>${esc(window.BAR_PRODUCT_ASSETS[name].description)}</span>`:''}<span>${esc(category.name)} · ${name==='Café expresso'?'pegue a xícara para dosar':'pegue e arraste para dosar'}</span>`;
    stockTooltip.hidden=false;
    const box=stockTooltip.getBoundingClientRect();
    stockTooltip.style.left=Math.max(8,Math.min(innerWidth-box.width-8,r.x+r.width/2-box.width/2))+'px';
    stockTooltip.style.top=Math.max(8,r.top-box.height-9)+'px';
  }
  $('stock-shelf').addEventListener('pointerover',e=>{if(e.pointerType!=='touch')showStockTooltip(e.target.closest('[data-bottle]'));});
  $('stock-shelf').addEventListener('pointerleave',hideStockTooltip);
  $('stock-shelf').addEventListener('focusin',e=>showStockTooltip(e.target.closest('[data-bottle]')));
  $('stock-shelf').addEventListener('focusout',hideStockTooltip);
  $('stock-shelf').addEventListener('scroll',hideStockTooltip);
  document.addEventListener('pointerdown',hideStockTooltip);
  window.addEventListener('resize',hideStockTooltip);
  let game,recipeIndex=0,tab='glasses',onlyRecipe=false,mode='shift',selected=null,jigger=0,jiggerSize=60,jiggerAmounts={};
  let night=null,customerReceipt=null,lastCustomerHud=0,clockPaused=false,bestNight=0,tutorial=null;
  const customerCues=BarEmotions.createCueTracker(level=>sound('patience-warning',{level}));
  let openingGuest=new URLSearchParams(location.search).get('cliente');
  let conversation=null,conversationOrder=null,dialogueOpen=false,renderedDialogueKey='',dialogueText='',dialogueShown=0,dialogueStarted=0;
  try{bestNight=Number(localStorage.getItem('botanique-night-best-v1'))||0;}catch{}
  let pour=null,accessibleMix=false,lastFrame=0,frame=0,lastSpillHud=0,mixtureDirty=false,uid=0;
  let session={served:0,best:0,points:0,order:1};
  try{Object.assign(session,JSON.parse(localStorage.getItem('botanique-session-v1')||'{}'));}catch{}
  let resultRecorded=false,hands=null,lastFocus=null,started=false;
  document.querySelector('.stock-toolbar').prepend($('stock-label'));
  document.querySelector('.stock-toolbar').append($('stock-filter'));
  document.querySelector('.stock-info').hidden=true;
  document.querySelector('.ticket').prepend(document.querySelector('.mode-switch'));
  document.querySelector('.button-fallback').insertBefore($('bar-hints'),$('action-content'));
  const focusStage=()=>game.stage==='mix'&&game.ready?'strain':game.stage;
  const money=n=>'R$ '+n.toLocaleString('pt-BR');
  function renderConversation(){
    if(mode==='shift'&&night.current!==conversationOrder){conversationOrder=night.current;conversation=new BarConversations.Conversation(night.current.person,night.current.recipe);dialogueOpen=true;renderedDialogueKey='';}
    if(mode!=='shift'||night.status!=='waiting')dialogueOpen=false;
    $('rpg-conversation').hidden=!dialogueOpen;document.querySelector('.layout').dataset.dialogue=dialogueOpen?'open':'closed';
    const modeSwitch=document.querySelector('.mode-switch'),modeParent=document.querySelector(dialogueOpen?'.order-panel':'.ticket');
    if(modeSwitch.parentElement!==modeParent){if(dialogueOpen)modeParent.append(modeSwitch);else modeParent.prepend(modeSwitch);}
    $('talk-customer').disabled=mode!=='shift'||night.status!=='waiting';
    $('customer-quote').setAttribute('aria-live',dialogueOpen?'off':'polite');
    if(!dialogueOpen||!conversation)return;
    const view=conversation.view();
    if(view.key===renderedDialogueKey)return;renderedDialogueKey=view.key;
    $('rpg-speaker').textContent=view.speaker;BarEmotions.paint($('rpg-portrait'),conversation.person);$('rpg-portrait').alt=view.speaker;
    $('rpg-affinity').textContent=(view.rapport>0?'✦ Boa conexão':view.rapport<0?'◈ Clima tenso':conversation.person.recurring?'Cliente da casa':'Primeiro encontro')+(conversation.person.recurring?' · Causo '+conversation.person.visit:'')+(conversation.person.critical?' · Exige '+BarCustomers.qualityTarget(conversation.person)+'/100':'');
    $('rpg-player-line').hidden=!view.lastChoice;$('rpg-player-line').textContent=view.lastChoice?'Você: “'+view.lastChoice+'”':'';
    dialogueText=view.line;dialogueShown=0;dialogueStarted=performance.now();$('rpg-line').textContent='';$('rpg-full-line').textContent=view.speaker+': '+view.line;
    $('rpg-choices').innerHTML=view.choices.map((choice,i)=>`<button class="rpg-choice" data-dialogue-choice="${choice.id}"><span>${i+1}</span>${esc(choice.label)}</button>`).join('');
    $('dialogue-skip').hidden=false;tickConversation(performance.now());
  }
  function tickConversation(now){
    if(!dialogueOpen)return;
    const shown=matchMedia('(prefers-reduced-motion: reduce)').matches?dialogueText.length:Math.min(dialogueText.length,Math.max(dialogueShown,Math.floor((now-dialogueStarted)/18)));
    if(shown!==dialogueShown){if(!$('audio-dialog').open&&!$('info-dialog').open)window.BarAudio?.talk(conversation.person.id,dialogueText.slice(dialogueShown,shown));dialogueShown=shown;$('rpg-line').textContent=dialogueText.slice(0,shown);}
    $('dialogue-skip').hidden=dialogueShown>=dialogueText.length;
  }
  function chooseDialogue(id){
    if(!dialogueOpen||!conversation)return;
    const choice=conversation.choose(id);if(!choice)return;
    night.setRapport(choice.rapport);sound('choice');
    if(choice.accepted){dialogueOpen=false;acceptCustomer();}
    else if(choice.closed){dialogueOpen=false;renderedDialogueKey='';renderConversation();}
    else renderConversation();
    renderCustomer();
  }
  function renderCustomer(){
    const person=currentPerson();
    if(!person)return;
    const active=mode==='shift',guided=tutorial?.active&&night.status==='serving';
    const feeling=BarEmotions.state({mode,status:night?.status,remaining:night?.current?.remaining,seconds:night?.current?.seconds,guided,paused:actionsBlocked(),receipt:customerReceipt});
    const speech=customerReceipt?.speech||BarEmotions.quote(person,feeling)||person.request(game.recipe.name);
    document.body.dataset.mode=mode;document.querySelector('.layout').dataset.mode=mode;
    document.querySelector('.layout').dataset.customerMood=customerReceipt?.mood||(feeling.level>=2?'impatient':'waiting');
    document.querySelector('.layout').dataset.patienceState=feeling.key;
    $('customer-name').textContent=person.name;$('customer-vibe').textContent=person.vibe+(person.critical?' · '+BarCustomers.qualityTarget(person)+'/100':'');
    if($('customer-quote').textContent!==speech)$('customer-quote').textContent=speech;
    for(const id of ['customer-actor','customer-portrait'])BarEmotions.paint($(id),person,feeling.expression);
    $('customer-portrait').alt=person.name+', '+feeling.label.toLowerCase();
    const patience=$('customer-patience');patience.dataset.urgency=feeling.level>=2?'low':'normal';patience.dataset.state=feeling.key;patience.dataset.running=String(feeling.running);patience.dataset.alarm=String(feeling.alarm);
    patience.style.setProperty('--patience-color',feeling.color);patience.style.setProperty('--patience-beat',feeling.alarm?'.85s':'1.4s');
    $('patience-label').textContent=feeling.label;
    const seconds=active?Math.ceil(night.current.remaining):0;
    $('patience-time').textContent=active?(night.status==='waiting'?'':guided?'Sem pressa':Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0')):'Sem relógio';
    $('patience-fill').style.width=feeling.ratio*100+'%';
    $('patience-meter').setAttribute('aria-valuenow',String(feeling.percent));$('patience-meter').setAttribute('aria-valuetext',feeling.label+(feeling.running?' · '+seconds+' segundos restantes':''));
    if($('patience-status').dataset.state!==person.id+':'+feeling.key){$('patience-status').dataset.state=person.id+':'+feeling.key;$('patience-status').textContent=person.name+': '+feeling.label;}
    customerCues.update(active?night.current:null,feeling);
    document.querySelectorAll('[data-night-progress]').forEach(e=>e.textContent=active?'Cliente '+Math.min(night.results.length+(night.status==='resolved'?0:1),night.size)+'/'+night.size:'Balcão livre');
    document.querySelectorAll('[data-night-lives]').forEach(e=>{e.textContent=active?'♥ '.repeat(night.lives)+'♡ '.repeat(night.maxFailures-night.lives):'∞';e.setAttribute('aria-label',active?night.lives+' chances restantes':'Sem limite');});
    document.querySelectorAll('[data-night-tips]').forEach(e=>e.textContent=active?money(night.tips):'Prática');
    document.querySelectorAll('[data-night-goal]').forEach(e=>e.textContent=active?'meta '+money(night.goal):'sem pressa');
    $('recipe-picker').disabled=active;$('bar-hints').hidden=active;$('pause').hidden=!active;
    $('training').setAttribute('aria-pressed',String(!active));$('shift').setAttribute('aria-pressed',String(active));
    if($('serve-zone')){$('serve-zone').innerHTML='<span>✦</span> Servir para '+esc(person.name);$('serve-zone').setAttribute('aria-label','Deslizar o copo para servir a '+person.name);}
    renderConversation();
  }
  function acceptCustomer(){
    if(mode==='shift'&&night?.accept()){dialogueOpen=false;renderCustomer();renderStage();sound('paper');feedback(personName()+': “'+(currentPerson().acknowledge||'Pode caprichar!')+'”');return true;}
    return false;
  }
  function currentPerson(){
    if(mode==='shift')return night?.current?.person;
    const people=BarCustomers.PEOPLE.filter(person=>!person.acceptsRecipe||person.acceptsRecipe(game.recipe));
    return people[recipeIndex%people.length];
  }
  function personName(){return currentPerson().name;}
  function prepareArrival(){
    if(night.current.person.recurring)night.current.person=BarRegulars.personFor(BarRegulars.beginVisit());
  }
  function startNight(){
    mode='shift';night=new BarCustomers.NightShift(recipes,{firstCustomerId:openingGuest});openingGuest=null;night.next();prepareArrival();customerReceipt=null;reset(night.current.recipeIndex);
    sound('arrival');
    feedback('O bar abriu. Cinco clientes, '+money(night.goal)+' em gorjetas e três chances. '+personName()+' está no balcão.');
  }
  function nextCustomer(){
    if(night.finished)return showNightSummary();
    const next=night.next();if(!next)return;prepareArrival();customerReceipt=null;reset(next.recipeIndex);sound('arrival');
    feedback(next.person.name+' chegou ao balcão e fez um novo pedido.');
  }
  function showNightSummary(){
    const summary=night.summary();bestNight=Math.max(bestNight,summary.tips);try{localStorage.setItem('botanique-night-best-v1',String(bestNight));}catch{}
    $('result-content').innerHTML=`<div class="night-summary ${summary.won?'won':'lost'}"><span class="eyebrow">AS LUZES ESTÃO BAIXANDO</span><div class="night-emblem">${summary.won?'✦':'☾'}</div><h2>${summary.won?'O bar virou assunto.':summary.lives?'Foi uma noite de aprendizado.':'Hoje o balcão não engrenou.'}</h2><p>${summary.won?'A clientela saiu feliz e sua meta de gorjetas foi batida.':summary.lives?'Você chegou ao fim do turno. Na próxima noite, cada detalhe pode render um novo brinde.':'Três clientes saíram insatisfeitos. É hora de respirar e tentar outro turno.'}</p><div class="night-final-money">${money(summary.tips)}<small>de ${money(summary.goal)} em gorjetas</small></div><div class="night-goal-meter"><i style="width:${Math.min(100,summary.tips/summary.goal*100)}%"></i></div><div class="night-summary-stats"><span><b>${summary.satisfied}/${summary.size}</b> clientes satisfeitos</span><span><b>${summary.bestCombo}</b> melhor sequência</span><span><b>${money(bestNight)}</b> recorde de gorjetas</span></div><div class="night-history">${night.results.map(r=>`<div><span>${esc(r.person.name)}<small>${esc(r.recipe.name)}</small></span><strong>${r.timeout?'Foi embora':money(r.tip)}</strong></div>`).join('')}</div><div class="result-actions">${button('practice-after-night','Praticar no balcão','secondary-button')}${button('new-night','Abrir outro turno →','primary-button')}</div></div>`;
    act('new-night',startNight);act('practice-after-night',()=>{$('result-dialog').close();mode='training';customerReceipt=null;reset(recipeIndex);});
    if(!$('result-dialog').open)$('result-dialog').showModal();
    sound(summary.won?'win':'lose');
  }
  function sound(kind='tap',options) {window.BarAudio?.play(kind,options);}
  function feedback(message,error=false) { $('feedback-text').textContent=message;$('feedback').classList.toggle('error',error);if(error)sound('error');tutorial?.notice(message,error); }
  function svg(body,box='0 0 130 180',cls='') {return `<svg viewBox="${box}" aria-hidden="true" class="${cls}">${body}</svg>`;}
  function bottleArt(name,large=false) {
    const product=window.BAR_PRODUCT_ASSETS?.[name];
    const exact={'Vodka Verve':'vodka-verve','Gin Verve':'gin-verve','Whisky Verve':'whisky-verve','Rum Bacardi':'rum-bacardi','Rum Verve':'rum-verve','Tequila blanco':'tequila','Licor 43':'licor-43','Bitter':'bitter'};
    const key=product?.key||exact[name]||(/xarope|suco|limone|agua|tonica|albumina/.test(norm(name))?'syrup':'prebatch');
    const pair=window.BAR_COLORS[name]||[],colors=pair.map(c=>({name:c,color:/^#[0-9a-f]{6}$/i.test(c.trim())?c.trim():palette[norm(c.trim())]})).filter(c=>c.color);
    const custom=product?.dynamicLabel||!exact[name]&&!product,label=name.replace(/^(Pre-batch|Preshh)\s*[\u2014\u2013-]\s*/, '');
    const tone=product?' reference-product '+product.kind:/cafe|vermouth/.test(norm(name))?' dark-liquid':/agua|tonica|albumina/.test(norm(name))?' clear-liquid':'';
    const bands=colors.length?`<span class="bottle-bands" role="img" aria-label="Faixas: ${esc(colors.map(c=>c.name).join(' e '))}" style="--band-count:${colors.length}">${colors.map(c=>`<span class="bottle-band" style="background-color:${esc(c.color)}"></span>`).join('')}</span>`:'';
    const geometry=product&&window.BAR_PRODUCT_GEOMETRY?.[product.src.split('/').pop()],styles=[];
    if(geometry){
      const [x,y,right,bottom]=geometry.bounds,w=right-x,h=bottom-y;
      styles.push('--product-scale:'+(product.scale??1),'--product-aspect:'+w/h,'--product-left:'+(-x/w*100)+'%','--product-top:'+(-y/h*100)+'%','--product-width:'+(geometry.width/w*100)+'%','--product-height:'+(geometry.height/h*100)+'%');
      if(product.bands){
        const b=product.bands;
        styles.push('--band-top:'+(b.normalized?b.top:(parseFloat(b.top)/100*geometry.height-y)/h*100+'%'),'--band-left:'+(b.normalized?b.left:(parseFloat(b.left)/100*geometry.width-x)/w*100+'%'),'--band-width:'+(b.normalized?b.width:parseFloat(b.width)/100*geometry.width/w*100+'%'));
      }
    }else if(product?.bands)styles.push('--band-top:'+product.bands.top,'--band-left:'+product.bands.left,'--band-width:'+product.bands.width);
    const placement=styles.length?` style="${esc(styles.join(';'))}"`:'';
    const content=product?.dynamicLiquid&&geometry?bottleLiquid(name,geometry,product.src):`<img src="${product?esc(product.src):'assets/immersive/'+key+'.png'}" alt="" draggable="false" decoding="async">`;
    return `<span class="bottle-sprite ${key}${tone}${geometry?' sized-product':''}${large?' selected-bottle':''}"${placement}><span class="bottle-photo">${content}${bands}${custom?`<span class="bottle-paper">${esc(label)}</span>`:''}</span></span>`;
  }
  function bottleLiquid(name,geometry,src){
    const id='bottle-liquid'+uid++,f=BarGlassware.fluid({[name]:1}),p=BarGlassware.profile(name),[x,y,right,bottom]=geometry.bounds;
    return `<svg class="bottle-liquid" viewBox="${x} ${y} ${right-x} ${bottom-y}" aria-hidden="true" data-content="${esc(p.name)}" data-liquid-color="${p.color}"><defs><clipPath id="${id}-inside"><path d="M452 332H564L570 526Q573 551 613 581Q661 612 662 658V1377Q658 1408 510 1408Q361 1408 357 1377V658Q358 612 406 581Q444 551 446 526Z"/></clipPath><linearGradient id="${id}-color"><stop stop-color="${f.deep}"/><stop offset=".28" stop-color="${f.color}"/><stop offset=".48" stop-color="${f.light}"/><stop offset=".7" stop-color="${f.color}"/><stop offset="1" stop-color="${f.deep}"/></linearGradient></defs><g clip-path="url(#${id}-inside)" opacity="${f.opacity}"><path d="M350 552Q510 558 670 552V1410H350Z" fill="url(#${id}-color)"/><ellipse cx="510" cy="552" rx="76" ry="4" fill="${f.light}" opacity=".75"/></g><image class="bottle-glass-front" href="${esc(src)}" x="0" y="0" width="${geometry.width}" height="${geometry.height}"/></svg>`;
  }
  function glassGarnishes(options) {return BarGlassware.garnishes(options);}
  function glassArt(type='low',{filled=false,ice=false,chilled=false,garnishes=[],contents=filled?game?.vessel('glass').amounts||{}:{},muddles=game?.vessel('glass').muddles||0,onBench=false}={}) {
    const total=Object.entries(contents).reduce((sum,[name,q])=>sum+(game.unit(name)==='ml'?q:0),0);
    return BarGlassware.render(type,{id:'glass'+uid++,filled,total,capacity:game?.capacity||240,ice,large:!!game?.largeIce,chilled,amounts:contents,muddles,onBench},geometry=>glassGarnishes({...geometry,garnishes}));
  }
  function toolArt(type=game.tool,empty=false) {
    if(type==='glass')return glassArt(game.glass||'low',{filled:game.total>0,ice:game.glassIce,garnishes:game.garnishes});
    const state=game.vessel(type),total=game.vesselTotal(type);
    if(type==='mixing')return `<span class="real-tool real-mixing">${BarGlassware.render('mixing',{id:'mixing'+uid++,filled:total>0,total,capacity:500,ice:state.prepIce,amounts:state.amounts,muddles:state.muddles,onBench:true})}</span>`;
    const art=BAR_TOOL_ART[state.closed?'shaker-closed':'shaker-open'];
    return `<span class="real-tool real-shaker ${state.closed?'closed':'open'}" style="--base-from-center:${art.bounds[3]/art.height-.5}"><img class="shaker-body" src="assets/realistic/${art.file}" alt="" draggable="false"></span>`;
  }
  function jiggerArt() {
    const id='dose'+uid++,f=BarGlassware.fluid(jiggerAmounts),rx=jiggerSize===30?23:40;
    const art=BAR_TOOL_ART['jigger-'+jiggerSize];
    return `<span class="real-jigger" style="--base-from-center:${art.bounds[3]/art.height-.5}"><img src="assets/realistic/${art.file}" alt="" draggable="false">${svg(`<defs><clipPath id="${id}-clip"><ellipse cx="65" cy="21" rx="${rx}" ry="5"/></clipPath><linearGradient id="${id}-fluid" x1="0" y1="0" x2="0" y2="1"><stop class="jigger-fluid-stop light" stop-color="${f.light}"/><stop class="jigger-fluid-stop color" offset=".3" stop-color="${f.color}"/><stop class="jigger-fluid-stop deep" offset="1" stop-color="${f.deep}"/></linearGradient></defs><g clip-path="url(#${id}-clip)"><rect id="jigger-liquid" class="jigger-liquid-real" x="15" y="27" width="100" height="0" fill="url(#${id}-fluid)" opacity=".85"/><ellipse id="jigger-surface" cx="65" cy="26" rx="${rx-1}" ry="2" fill="${f.light}" opacity="0"/></g><path class="pour-stream" d="M65 -35V20" stroke="#e2efd7" stroke-width="2" stroke-linecap="round"/>`)}</span>`;
  }
  function garnishArt(id) {return BarGlassware.garnishIcon(id);}
  function renderStock() {
    hideStockTooltip();
    const query=norm($('stock-search').value);
    document.querySelectorAll('[data-tab]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.tab===tab)));
    $('stock-filter').hidden=tab==='glasses';
    $('stock-filter').setAttribute('aria-pressed',String(onlyRecipe));
    $('stock-filter').textContent=onlyRecipe?(tab==='garnishes'?'Ver todas as guarnições':'Ver todas as garrafas'):'Só as do pedido';
    $('stock-label').textContent=tab==='bottles'?(onlyRecipe?'AS GARRAFAS DESTE DRINK':'O ESTOQUE COMPLETO'):tab==='glasses'?'ESCOLHA UM COPO E LEVE AO TAPETE':'ESCOLHA O TOQUE FINAL';
    let items=[];
    if(tab==='bottles'){
      const visible=bottles.filter(n=>(!onlyRecipe||game.spec.ingredients.some(i=>i[0]===n))&&norm(n+' '+categoryFor(n).name).includes(query));
      items=bottleCategories.map(category=>{
        const group=visible.filter(name=>categoryFor(name)===category);if(!group.length)return '';
        return `<section class="bottle-category" data-category="${category.id}" aria-label="${esc(category.name)}"><h3 class="bottle-category-label" title="${esc(category.description)}">${esc(category.name)}<small>${group.length}</small></h3><div class="bottle-cluster">${group.map(name=>`<button class="stock-item" data-bottle="${esc(name)}" aria-label="${esc(name+' · '+category.name)}" aria-describedby="stock-tooltip" aria-pressed="${selected===name}">${bottleArt(name)}<span class="item-name">${esc(name)}</span></button>`).join('')}</div></section>`;
      }).filter(Boolean);
    }
    else if(tab==='glasses')items=GLASSES.filter(g=>norm(g.name).includes(query)).map(g=>`<button class="stock-item" data-glass="${g.id}" aria-pressed="${game.glass===g.id}">${glassArt(g.id)}<span class="item-name">${g.name}</span></button>`);
    else items=GARNISHES.filter(g=>(!onlyRecipe||game.spec.garnish.includes(g.id))&&norm(g.name).includes(query)).map(g=>`<button class="stock-item" data-garnish="${g.id}" aria-pressed="${game.garnishes.includes(g.id)}">${garnishArt(g.id)}<span class="item-name">${g.name}</span></button>`);
    $('stock-shelf').innerHTML=items.join('')||'<p class="empty-stock">Nenhum item encontrado no estoque.</p>';
    document.querySelector('.layout').dataset.stock=tab;
    document.querySelector('.layout').dataset.stockMode=onlyRecipe?'recipe':'all';
  }
  function renderOrder() {
    document.querySelector('.layout').dataset.stage=game.stage;
    $('recipe-name').textContent=game.recipe.name;$('order-summary').textContent=game.recipe.name;$('recipe-category').textContent=game.recipe.cat;
    $('recipe-glass').textContent=game.recipe.cup;
    $('recipe-ingredients').innerHTML=game.recipe.ing.map(([name,q,unit,instruction])=>{
      const status=game.ingredientStatus(name),done=status?status.complete:/^Gelo/.test(name)&&game.largeIce;
      const state=done?'done':status?.over?'over':status?.actual>0?'partial':'';
      const target=game.spec.ingredients.find(i=>i[0]===name)?.[1]===null?'Completar no copo':q===null?instruction:measure(q,unit);
      const progress=status?measure(status.actual,unit||'ml')+' servidos · '+(done?'Medida no ponto':status.over?'Acima da medida':'Dose incompleta'):done?'Gelo adicionado':'Gelo ainda não adicionado';
      return `<div class="recipe-row ${state}" title="${esc(progress)}"><span>${esc(name)}</span><span class="quantity">${esc(target)}</span></div>`;
    }).join('');
    $('recipe-garnish').textContent=game.spec.garnish.map(id=>GARNISHES.find(g=>g.id===id).name).join(' + ')||'Sem guarnição';
    $('order-number').textContent=String(session.order).padStart(2,'0');
    $('served-count').textContent=session.served;$('best-score').textContent=session.best||'—';$('total-points').textContent=session.points;
    const stage=['setup','measure','mix','strain','finish'].indexOf(focusStage()),steps=['O copo','As doses','A mistura','A coagem','O toque final'];
    $('journey').innerHTML=steps.map((s,i)=>`<div class="journey-step ${i<stage?'complete':i===stage?'active':''}" ${i===stage?'aria-current="step"':''}><span class="step-number">${i<stage?'✓':String(i+1).padStart(2,'0')}</span><span>${s}</span></div>`).join('');
    $('stage-badge').textContent=['Prepare a bancada','Acerte a dose','Encontre seu ritmo','Hora de coar','O toque final'][stage];
    renderCustomer();
  }
  function renderScene() {
    document.querySelector('.layout').dataset.tool=game.tool;
    delete document.querySelector('.layout').dataset.canChooseTool;
    $('glass-object').innerHTML=glassArt(game.glass||'low',{filled:game.vesselTotal('glass')>0,ice:game.glassIce,chilled:game.chilled,garnishes:game.garnishes,contents:game.vessel('glass').amounts,onBench:true});
    $('glass-object').style.opacity=game.glass?'1':'.3';
    $('glass-object').dataset.volume=String(game.vesselTotal('glass'));
    $('glass-object').setAttribute('aria-label',game.glass?GLASSES.find(g=>g.id===game.glass).name+(game.garnishes.length?' com '+game.garnishes.map(id=>GARNISHES.find(g=>g.id===id).name).join(', '):' sem guarnição'):'Escolher copo');
    $('glass-caption').textContent=game.glass?GLASSES.find(g=>g.id===game.glass).name+(game.chilled?' · gelado':'')+(game.glassIce?game.largeIce?' · gelão':' · gelo':''):'Toque para escolher';
    const activeBay=document.querySelector('[data-vessel="'+(game.tool==='mixing'?'mixing':'shaker')+'"]');
    if($('gesture-zone').parentElement!==activeBay)activeBay.insertBefore($('gesture-zone'),activeBay.querySelector('.vessel-name'));
    $('gesture-zone').hidden=game.tool==='glass';
    document.querySelectorAll('[data-vessel]').forEach(bay=>{
      const active=bay.dataset.vessel===game.tool;
      bay.classList.toggle('tool-station',active);bay.classList.remove('vessel-active');
      const rest=bay.querySelector('.idle-vessel');rest.hidden=active;
      rest.innerHTML=toolArt(bay.dataset.vessel,true);
    });
    updateVesselVolumes();
    $('glass-object').closest('.station').classList.remove('vessel-active');
    $('tool-object').dataset.tool=game.tool;
    $('tool-object').setAttribute('aria-label',toolNames[game.tool]+' · arraste para preparar o drink');
    $('tool-object').innerHTML=game.tool==='glass'?'':toolArt();$('jigger-art').innerHTML=jiggerArt();
    $('held-bottle').innerHTML=selected?bottleArt(selected,true):'';
    $('gesture-hint').textContent=game.stage==='mix'?(game.tool==='shaker'?'← Arraste de um lado para o outro →':'↻ Faça círculos com a colher'):'Cada receita tem seu ritual.';
    $('scene-message').textContent={setup:'Um copo, uma ideia. Vamos começar?',measure:'Segure o dosador. Solte na hora certa.',mix:game.dryPhase?'Primeiro, uma batida sem gelo.':'Agora é com você. Dê ritmo ao drink.',strain:'Do preparo para o copo.',finish:'Falta só aquele toque seu.'}[game.stage];
    document.querySelectorAll('.workbench button[data-tool]').forEach(b=>{
      b.removeAttribute('aria-pressed');
      b.title=b.dataset.tool==='glass'?'Solte o dosador aqui para servir no copo':b.dataset.tool==='mixing'?'Recebe doses, gelo e a bailarina':'Recebe doses e gelo; encaixe a tampa e balance';
    });
    updateJigger();
    hands?.sync();
  }
  function renderMixture() {
    $('mixture-location').textContent=game.served?'No copo':toolNames[game.tool];
    $('mixture-total').textContent=format(game.total)+' ml';
    $('mixture-list').innerHTML=Object.entries(game.amounts).map(([n,q])=>`<div class="mixture-row"><span>${esc(n)}</span><span>${measure(q,game.unit(n))}</span></div>`).join('')||'<p class="muted">Seu drink começa aqui.</p>';
  }
  function updateVesselVolumes(){
    document.querySelectorAll('[data-vessel]').forEach(bay=>{
      const amount=game.vesselTotal(bay.dataset.vessel);bay.dataset.volume=String(amount);
      bay.querySelector('.vessel-name').innerHTML=toolNames[bay.dataset.vessel]+(amount?'<small class="vessel-amount">'+format(amount)+' ml</small>':'');
    });
  }
  const button=(id,text,cls='secondary-button',disabled=false)=>`<button id="${id}" class="${cls}" ${disabled?'disabled':''}>${text}</button>`;
  function serviceControls() {
    const state=[game.glassIce?(game.largeIce?'gelão':'gelo'):'',game.chilled?'copo gelado':'',game.garnishes.includes('salt')?'borda de sal':''].filter(Boolean).join(' · ');
    return `<details class="service-tools"><summary>${state||'Gelo, copo gelado e borda de sal'}</summary><div class="button-row">${button('service-ice',game.glassIce?(game.largeIce?'✓ Gelão':'✓ Gelo'):'Colocar gelo','minor-button')}${button('chill-glass',game.chilled?'✓ Geladinho':'Gelar o copo','minor-button')}</div><div class="button-row">${button('large-ice','Um gelão','minor-button',game.largeIce)}${button('salt-rim',game.garnishes.includes('salt')?'✓ Com sal':'Meia borda de sal','minor-button',game.garnishes.includes('salt'))}</div></details>`;
  }
  function currentIngredient() {return game.spec.ingredients.find(i=>i[0]===selected)||game.spec.ingredients.find(i=>game.alternativeFor(i[0])===selected);}
  function remainingTarget() {
    const ing=currentIngredient();
    return ing?.[1]===null?Math.max(0,game.fillTarget-game.total):ing?Math.max(0,ing[1]-game.ingredientDose(ing[0])):null;
  }
  function renderMeasure() {
    const ingredient=currentIngredient(),isDash=selected&&game.unit(selected)==='dash',isTop=ingredient?.[1]===null;
    let html=`<div class="selection-card">${selected?bottleArt(selected,true):garnishArt('leaf')}<div><strong>${esc(selected||'Pegue uma garrafa')}</strong></div></div>`;
    if(isDash)html+=`<div class="measure-display">${format(game.amounts[selected]||0)}<small>dash</small></div>${button('add-dash','+ 1 dash de bitter','primary-button')}<p class="hold-note">Um toque = um dash. A comanda mostra a quantidade.</p>`;
    else {
      html+=isTop?'<div class="phase-tag">DIRETO NO COPO</div>':`<div class="button-row"><button data-size="30" class="minor-button ${jiggerSize===30?'active':''}">30 ml</button><button data-size="60" class="minor-button ${jiggerSize===60?'active':''}">60 ml</button></div>`;
      html+=`<div class="measure-display"><span id="dose-value">${format(isTop?game.amounts[selected]||0:jigger)}</span><small>ml</small></div><div class="meter"><div id="dose-meter" class="meter-fill"></div><span id="dose-target" class="meter-target"></span></div><div class="meter-labels"><span>${isTop?'Vazio':'0 ml'}</span><span>${isTop?'Até aqui':jiggerSize+' ml'}</span></div><p class="selected-target" id="target-text"></p>${button('hold-pour',isTop?'Segure para completar':'Segure para servir a dose','primary-button hold-button',!selected)}<p class="hold-note">${isTop?'Leve a garrafa ao copo e sirva até a marca.':'Ou segure o dosador na bancada.'}</p>`;
      if(!isTop)html+=`<div class="button-row">${button('transfer-dose','Virar a dose ↓','minor-button',jigger<=0)}${button('empty-dose','Descartar','minor-button',jigger<=0)}</div>`;
    }
    html+=`${button('add-lime','+ 1 limão cortado','secondary-button')}${game.spec.sugarTarget?button('add-sugar','+ 1 bailarina de açúcar · '+(game.amounts[SUGAR]||0)+'/'+game.spec.sugarTarget,'secondary-button'):''}${button('muddle','Macerar · '+game.muddles+'/6','secondary-button',game.muddles>=6)}`;
    html+=`${serviceControls()}${button('begin-mix',game.duration?'Vamos misturar →':'Dar o toque final →','primary-button')}`;
    return html;
  }
  function renderMix() {
    const dry=game.dryPhase,seconds=dry?game.dryTime:game.mixTime;
    return `<div class="phase-tag" id="mix-phase">${dry?'BATIDA SEM GELO · 1/2':game.spec.dry?'BATIDA COM GELO · 2/2':game.tool==='shaker'?'BATIDA COM GELO':'MISTURA E RESFRIAMENTO'}</div><div class="progress-ring" id="mix-progress"><span><b id="mix-seconds">${format(seconds)}</b><small>/ ${game.duration}s</small></span></div><p class="hold-note" id="mix-instruction">${game.tool==='shaker'?'Feche a coqueteleira e arraste-a de um lado para o outro.':'Arraste a colher em círculos ao redor do utensílio.'}<br>O tempo só avança enquanto há movimento.</p>${game.tool==='shaker'?button('toggle-lid',game.closed?'Abrir coqueteleira':'Fechar coqueteleira','secondary-button'):''}${game.tool!=='glass'?button('prep-ice',game.prepIce?'✓ Gelo adicionado':'Adicionar gelo de preparo','secondary-button',game.prepIce):''}${button('hold-mix','Segure para '+(game.tool==='shaker'?'bater':'mexer'),'secondary-button hold-button')}<p class="hold-note">Alternativa ao gesto com mouse, toque ou teclado.</p>${button('finish-mix',game.tool==='glass'?'Finalizar mistura →':'Pronto para coar →','primary-button')}${serviceControls()}`;
  }
  function renderAction() {
    renderStage();
    const titles={setup:'O bar é seu.',measure:'Nem mais, nem menos.',mix:game.tool==='shaker'?'Pode caprichar.':'Devagar se vai longe.',strain:'Sirva com cuidado.',finish:'Um toque de charme.'};
    const descriptions={setup:'Pegue um copo e escolha com o que vai preparar. O pedido está na comanda.',measure:'Pegue a garrafa. Segure para dosar, solte e vire a dose.',mix:game.tool==='shaker'?'Feche e balance de um lado para o outro.':'Mexa em círculos, como quem já conhece o bar.',strain:'Escolha o coador. O gelo do preparo fica por aqui.',finish:'Escolha a guarnição na prateleira. Pronto para o primeiro gole?'};
    $('action-title').textContent=titles[focusStage()];$('action-description').textContent=descriptions[focusStage()];
    const tips={setup:'As cores nas garrafas seguem o guia original. Pré-batches são usados como cadastrados, sem separar seus ingredientes.',measure:'O dosador tem capacidade limitada. Para 90 ml, você pode transferir 60 ml + 30 ml. Tudo que entrar no dosador será transferido junto.',mix:game.spec.dry?'Complete a batida sem gelo. Abra a coqueteleira, adicione gelo, feche e faça a segunda batida.':'Movimentos muito pequenos não contam. Use um gesto amplo e contínuo. A alternativa por botão usa o mesmo tempo ativo.',strain:'Prepare o gelo de serviço e gele a taça quando a receita pedir. O gelo do utensílio fica retido no coador.',finish:'A meia borda de sal deve ser feita antes do líquido. Algumas guarnições estão no texto do preparo, além do campo de finalização.'};
    $('tip-text').textContent=tips[game.stage];
    let html='';
    if(game.stage==='setup')html=`${button('choose-glass',game.glass?'Trocar o copo':'Pegar um copo','secondary-button')}${serviceControls()}${button('start-drink','Começar o drink →','primary-button',!game.glass)}`;
    if(game.stage==='measure')html=renderMeasure();
    if(game.stage==='mix')html=renderMix();
    if(game.stage==='strain'){
      const double=game.requiredStrainer==='double';
      html=`<p class="strain-rule">${double?'Coagem dupla: strainer + peneira fina. O drink passou pela coqueteleira.':'Mixing glass: apenas o strainer é suficiente.'}</p>${button(double?'strain-double':'strain-single',double?'Strainer + peneira fina':'Usar o strainer','primary-button')}${button(double?'strain-single':'strain-double',double?'Somente o strainer':'Strainer + peneira fina','secondary-button')}${button('strain-none','Verter sem coador','secondary-button')}${serviceControls()}`;
    }
    if(game.stage==='finish')html=`<div class="complete-art">${glassArt(game.glass,{filled:true,ice:game.glassIce,chilled:game.chilled,garnishes:game.garnishes})}</div>${button('choose-garnish','Abrir estoque de guarnições','secondary-button')}<div class="garnish-tags">${game.garnishes.map(id=>`<span>${GARNISHES.find(g=>g.id===id).name}</span>`).join('')||'<p class="muted">Ainda sem guarnição.</p>'}</div>${button('clear-garnish','Remover guarnições','text-button',!game.garnishes.length)}${serviceControls()}${button('serve-drink','Entregar drink ✦','primary-button')}`;
    $('action-content').innerHTML=html;
    bindAction();updateMeters();hands?.sync();
  }
  function renderStage() {
    const focus=focusStage(),layout=document.querySelector('.layout');
    layout.dataset.focus=focus;
    if(focus!==lastFocus){
      BarParticles.clear();
      lastFocus=focus;
      tab=focus==='setup'?'glasses':focus==='finish'?'garnishes':'bottles';
      $('stock-search').value='';$('stock-shelf').scrollLeft=0;renderStock();
    }
    const measured=game.spec.ingredients.filter(([name])=>game.ingredientStatus(name).complete);
    $('ingredient-progress').hidden=focus!=='measure';
    $('ingredient-progress').innerHTML=focus==='measure'?game.spec.ingredients.map(([n,q,u])=>`<div class="ingredient-step ${measured.some(i=>i[0]===n)?'complete':''} ${n===selected?'current':''}"><span>${measured.some(i=>i[0]===n)?'✓':'○'}</span><span>${esc(n)}</span><small>${q===null?'Completar':measure(q,u)}</small></div>`).join(''):'';
    const next=$('stage-next');next.hidden=false;next.disabled=false;
    if(focus==='setup'){next.textContent=mode==='shift'&&night.status==='waiting'?'Pode deixar! →':game.glass?'Começar o preparo →':'Escolha seu copo';next.disabled=!(mode==='shift'&&night.status==='waiting')&&!game.glass;}
    else if(focus==='measure'){
      next.textContent=game.duration?'Vamos misturar →':'Finalizar montagem →';
    }else if(focus==='mix')next.textContent=game.tool==='glass'?'Finalizar mistura →':'Passar ao serviço →';
    else if(focus==='strain'){
      const type=hands?.strainingType()||'none';
      next.textContent=game.stage==='mix'?'Preparar o serviço →':type==='double'?'Coar com strainer e peneira →':type==='single'?'Coar com strainer →':type==='sieve'?'Coar com peneira →':'Verter direto, sem coador →';
    }
    else if(focus==='finish')next.textContent='Servir para '+personName()+' ✦';
  }
  function render() {renderOrder();renderScene();renderMixture();renderStock();renderAction();tutorial?.sync(true);}
  function stockTab(next) {tab=next;$('stock-search').value='';renderStock();}
  function act(id,fn) {$(id)?.addEventListener('click',fn);}
  function changeStage(error,success) {if(error)return feedback(error,true);feedback(success);render();}
  function bindAction() {
    const focusShelf=()=>{if(innerWidth<=1000)document.querySelector('.stock-toolbar').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});};
    act('choose-glass',()=>{stockTab('glasses');focusShelf();});act('choose-garnish',()=>{stockTab('garnishes');focusShelf();});
    act('start-drink',()=>{const error=game.start();if(!error){acceptCustomer();selected=null;stockTab('bottles');}changeStage(error,'Estação pronta. O pedido de '+personName()+' é com você.');});
    act('service-ice',()=>addServiceIce(false));act('large-ice',()=>addServiceIce(true));
    act('chill-glass',()=>{
      if(!game.glass)return feedback('Escolha o copo antes de gelar.',true);
      if(game.chilled)game.chilled=false;else game.chill();
      renderScene();renderAction();sound('ice');
      if(game.chilled)BarParticles.chill($('glass-object'));
      feedback(game.chilled?'Copo resfriado.':'Copo sem resfriamento.');
    });
    act('salt-rim',()=>applyGarnish('salt'));
    act('add-sugar',addSugar);
    act('add-lime',()=>{useTool('glass',true);game.add('Limão',1);render();BarGlassware.react($('glass-object'),{lime:true});sound('garnish');feedback('Um limão cortado em fatias adicionado ao copo.');});
    act('muddle',()=>{useTool('glass',true);game.muddle();$('bar-scene').classList.remove('muddling');void $('bar-scene').offsetWidth;$('bar-scene').classList.add('muddling');renderScene();renderAction();BarGlassware.react($('glass-object'),{muddle:true});sound('wood');feedback(game.muddles>=6?'Maceração encerrada.':'Movimento do macerador · '+game.muddles+'/6.');});
    act('add-dash',()=>{game.add(selected,1);renderOrder();renderMixture();renderAction();sound('dash');feedback('Um dash de '+selected+' adicionado.');});
    act('transfer-dose',transferDose);
    act('empty-dose',()=>{game.spilled+=jigger;jigger=0;jiggerAmounts={};renderAction();updateJigger();sound('spill');feedback('Dosador esvaziado.');});
    document.querySelectorAll('[data-size]').forEach(b=>b.addEventListener('click',()=>{if(jigger>0)return feedback('Transfira ou esvazie a dose antes de trocar de dosador.',true);jiggerSize=Number(b.dataset.size);renderScene();renderAction();}));
    bindHold($('hold-pour'),()=>startPour(),stopPour);
    act('begin-mix',()=>{stopPour();const error=game.beginMix();if(!error&&game.stage==='finish')stockTab('garnishes');changeStage(error,game.stage==='mix'?'É sua hora de misturar. Você decide quando passar ao serviço.':'Montagem encerrada. Escolha a finalização.');});
    act('toggle-lid',()=>{stopMix();game.closed=!game.closed;renderScene();renderAction();sound(game.closed?'lid-close':'lid-open');feedback(game.closed?'Coqueteleira fechada.':'Coqueteleira aberta.');});
    act('prep-ice',()=>{if(game.closed)return feedback('Abra a coqueteleira para adicionar gelo.',true);game.addPrepIce();renderScene();renderAction();sound('ice');BarGlassware.react($('tool-object'),{ice:true});feedback('Gelo de preparo adicionado.');});
    bindHold($('hold-mix'),()=>{if(canMix()){accessibleMix=true;$('hold-mix')?.classList.add('holding');}},stopMix);
    act('finish-mix',()=>{stopMix();const error=game.finishMix();if(!error&&game.stage==='finish')stockTab('garnishes');changeStage(error,'Mistura encerrada. Hora do serviço.');});
    act('strain-single',()=>strain('single'));act('strain-double',()=>strain('double'));
    act('strain-none',()=>strain('none'));
    act('clear-garnish',()=>{game.garnishes=[];game.rimBefore=false;render();feedback('Guarnições removidas.');});
    act('serve-drink',serveDrink);
  }
  function addServiceIce(large) {
    if(!game.glass)return feedback('Escolha o copo antes de adicionar gelo.',true);
    game.addServingIce(large);renderOrder();renderScene();renderAction();
    sound(large?'big-ice':'ice');BarGlassware.react($('glass-object'),{ice:true,large});
    feedback(large?'Um gelão translúcido no copo de serviço.':'Gelo adicionado ao copo de serviço.');
  }
  function addSugar(){
    useTool('glass',true);
    if(game.stage!=='measure'||!game.glass)return feedback('Leve um copo ao tapete antes de adicionar o açúcar.',true);
    game.add(SUGAR,1);renderOrder();renderScene();renderMixture();renderAction();sound('salt');
    feedback(measure(game.amounts[SUGAR],'bailarina')+' de açúcar cristal branco no copo · receita: '+game.spec.sugarTarget+'.');
    return true;
  }
  function applyGarnish(id) {
    if(!game.glass)return feedback('Escolha o copo antes da guarnição.',true);
    if(id!=='salt'&&game.stage!=='finish')return feedback('A guarnição entra depois do preparo e da coagem.',true);
    if(game.garnishes.includes(id))return feedback('Essa guarnição já foi aplicada.');
    game.addGarnish(id);render();sound(id==='salt'?'salt':'garnish');
    BarParticles.garnish($('glass-object'),id);
    feedback(GARNISHES.find(g=>g.id===id).name+' aplicada'+(id==='salt'&&game.total>0?' depois do líquido. A ordem será considerada na avaliação.':'.'));
  }
  function strain(type){
    const volume=game.vesselTotal(game.tool),color=BarGlassware.fluid(game.amounts).color;
    game.strain(type);stockTab('garnishes');render();sound('strain');
    const glass=$('glass-object');
    BarGlassware.react(glass);
    if(volume>0)BarParticles.splash(glass,color);
    feedback((type==='none'?'Drink vertido direto no copo, sem coador.':type==='double'?'Drink servido com strainer e peneira.':'Drink servido com strainer.')+(game.requiredStrainer==='double'&&type!=='double'?' A coqueteleira pede coagem dupla; isso entra na avaliação.':''));
  }
  function transferDose(destination=game.tool){
    if(jigger<=0)return;
    if(typeof destination!=='string')destination=game.tool;
    if(!useTool(destination,true))return;
    const amount=jigger,closed=game.tool==='shaker'&&game.closed;
    const color=BarGlassware.fluid(jiggerAmounts).color;
    if(closed){game.note('closed-transfer');game.spilled+=amount;}
    else for(const [name,q]of Object.entries(jiggerAmounts))game.add(name,q);
    jigger=0;jiggerAmounts={};render();
    sound(closed?'spill':'pour-dose');
    if(!closed){
      const target=game.tool==='glass'?$('glass-object'):$('tool-object');
      BarGlassware.react(target);
      BarParticles.splash(target,color);
    }
    feedback(closed?'A dose caiu sobre a tampa e derramou.':format(amount)+' ml transferidos para '+(game.tool==='glass'?'o copo de serviço':game.tool==='mixing'?'o mixing glass':'a coqueteleira')+'.');
  }
  function bindHold(element,start,stop) {
    if(!element)return;
    element.addEventListener('pointerdown',e=>{if(e.button!==0)return;e.preventDefault();element.focus();element.setPointerCapture(e.pointerId);start();});
    element.addEventListener('pointerup',stop);element.addEventListener('pointercancel',stop);element.addEventListener('lostpointercapture',stop);
    element.addEventListener('keydown',e=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();if(!e.repeat)start();}});
    element.addEventListener('keyup',e=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();stop();}});
    element.addEventListener('blur',stop);
    element.addEventListener('contextmenu',e=>e.preventDefault());
  }
  function startPour() {
    if(actionsBlocked()||pour||!selected||game.stage!=='measure')return;
    if(game.unit(selected)==='dash')return feedback('O bitter vai direto, um dash por vez.');
    const ing=currentIngredient();
    if(ing?.[1]===null&&!useTool('glass',true))return;
    const direct=ing?.[1]===null;
    pour={name:selected,direct,startAmount:direct?game.total:jigger};
    $('hold-pour')?.classList.add('holding');$('bar-scene').classList.add('is-pouring');
  }
  function stopPour() {
    if(!pour)return;
    window.BarAudio?.stopActions();
    const {name,direct,startAmount}=pour;
    pour=null;$('hold-pour')?.classList.remove('holding');$('bar-scene').classList.remove('is-pouring');
    if(direct){
      renderOrder();renderMixture();renderScene();
      if(!actionsBlocked()&&game.total>startAmount+.1)BarParticles.splash($('glass-object'),BarGlassware.fluid({[name]:1}).color);
      feedback('Pronto. Deixe um espaço da borda para o drink respirar.');
    }else{
      const transfer=$('transfer-dose'),empty=$('empty-dose');
      if(transfer)transfer.disabled=jigger<=0;
      if(empty)empty.disabled=jigger<=0;
      const ingredient=currentIngredient();
      const pureDose=jiggerAmounts[name]>0&&Object.keys(jiggerAmounts).length===1;
      if(!actionsBlocked()&&ingredient&&pureDose&&jigger>startAmount+.1){
        const withDose={...game.amounts,[name]:(game.amounts[name]||0)+jigger};
        if(game.ingredientStatus(ingredient[0],withDose)?.complete)BarParticles.measure($('jigger-touch'));
      }
      feedback('Dosador com '+format(jigger)+' ml. Vire a dose na mistura quando estiver pronta.');
    }
    renderStage();hands?.sync();
  }
  function updateJigger() {
    const rect=$('jigger-liquid');if(rect){const ratio=jigger/jiggerSize,h=jigger>0?2+ratio*5:0,y=25-h,f=BarGlassware.fluid(jiggerAmounts);rect.setAttribute('y',String(y));rect.setAttribute('height',String(h));for(const key of ['light','color','deep'])$('jigger-art').querySelector('.jigger-fluid-stop.'+key)?.setAttribute('stop-color',f[key]);const surface=$('jigger-surface');surface.setAttribute('cy',y);surface.setAttribute('fill',f.light);surface.setAttribute('opacity',jigger>0?'.7':'0');}
    $('jigger-caption').textContent=jigger>0?format(jigger)+' ml · '+(Object.keys(jiggerAmounts).length>1?'mistura de '+Object.keys(jiggerAmounts).length+' ingredientes':'pronto para virar'):game.stage==='measure'?(currentIngredient()?.[1]===null?'Sirva direto no copo':'Segure aqui para dosar'):'Dosador · '+jiggerSize+' ml';
  }
  function updateMeters() {
    if(game.stage==='measure'&&$('dose-value')){
      const direct=currentIngredient()?.[1]===null,amount=direct?(game.amounts[selected]||0):jigger,max=direct?game.fillTarget:jiggerSize;
      $('dose-value').textContent=format(amount);$('dose-meter').style.width=Math.min(100,(direct?game.total:amount)/max*100)+'%';
      const target=remainingTarget(),targetInJigger=direct?game.fillTarget:Math.min(jiggerSize,target??jiggerSize);
      $('dose-target').style.left=Math.min(100,targetInJigger/max*100)+'%';
      const ingredient=currentIngredient(),status=ingredient?game.ingredientStatus(ingredient[0]):null;
      const substitution=ingredient&&ingredient[0]!==selected?'Troca leve: '+selected+' por '+ingredient[0]+' · ':'';
      $('target-text').textContent=substitution+(direct?'Complete até a marca · deixe espaço da borda':target===null?'Ingrediente fora da comanda':status.over?format(status.actual-status.target)+' ml além da receita':status.complete?'Medida da comanda já adicionada':'Faltam '+format(target)+' ml na receita'+(target>jiggerSize?' · faça mais de uma dose':''));
      $('dose-meter').style.background=status?.over?'#c96c4d':Math.abs((direct?game.total:amount)-targetInJigger)<=2?'#b8d59d':'var(--gold)';
    }
    if(game.stage==='mix'&&$('mix-seconds')){
      const seconds=game.dryPhase?game.dryTime:game.mixTime;
      $('mix-seconds').textContent=format(seconds);$('mix-progress').style.setProperty('--progress',seconds/game.duration*100+'%');
      $('finish-mix').disabled=false;
    }
  }
  function canMix() {
    if(actionsBlocked()||game.stage!=='mix'||game.ready)return false;
    return true;
  }
  function refreshMixtureHud(){if(mixtureDirty){renderMixture();renderOrder();updateVesselVolumes();mixtureDirty=false;}}
  function stopMix(){accessibleMix=false;$('hold-mix')?.classList.remove('holding');hands?.stopMix();window.BarAudio?.stopActions();(hands?.motionElement||$('tool-object')).style.transform='';refreshMixtureHud();}
  function actionsBlocked(){return !started||clockPaused||document.hidden||$('info-dialog').open||$('result-dialog').open||$('audio-dialog').open;}
  function stopInteractions(){hands?.cancel();stopPour();stopMix();BarParticles.clear();}
  function animate(timestamp){
    if(!started)return;
    const dt=lastFrame?Math.min(.08,(timestamp-lastFrame)/1000):0;lastFrame=timestamp;
    if(pour&&!actionsBlocked()){
      const increment=dt*(pour.direct?32:20);
      if(pour.direct){const room=Math.max(0,game.capacity-game.total-(game.glassIce?(game.largeIce?65:game.capacity*.32):0));const added=Math.min(room,increment);game.add(pour.name,added);game.spilled+=increment-added;}
      else {const added=Math.min(jiggerSize-jigger,increment);jigger+=added;if(added>0)jiggerAmounts[pour.name]=(jiggerAmounts[pour.name]||0)+added;game.spilled+=increment-added;}
      updateJigger();updateMeters();
      if(pour.direct){
        const holder=$('glass-object');
        if(!holder.querySelector('.glass-liquid'))holder.innerHTML=glassArt(game.glass,{filled:true,ice:game.glassIce,chilled:game.chilled,garnishes:game.garnishes,onBench:true});
        BarGlassware.update(holder,{total:game.total,capacity:game.capacity,ice:game.glassIce,large:game.largeIce,amounts:game.amounts});
      }
    }
    hands?.tick(timestamp,dt);
    if(!actionsBlocked()&&game.stage==='mix'&&(accessibleMix||hands?.active(timestamp))){
      const wasDry=game.dryPhase,before=game.total;game.tick(accessibleMix?dt:hands.mixStep(timestamp,dt));updateMeters();
      if(game.total<before){mixtureDirty=true;if(timestamp-lastSpillHud>100||game.ready||game.total===0){refreshMixtureHud();lastSpillHud=timestamp;}}
      if(accessibleMix&&game.tool==='shaker')(hands?.motionElement||$('tool-object')).style.transform=`translateX(${Math.sin(timestamp/65)*17}px) rotate(${Math.sin(timestamp/65)*5}deg)`;
      if(wasDry&&!game.dryPhase){stopMix();renderScene();renderAction();feedback('Batida sem gelo concluída. Abra a coqueteleira, adicione gelo e feche para a segunda batida.');}
      else if(game.ready){stopMix();if(game.tool==='glass'){game.finishMix();stockTab('garnishes');}renderOrder();renderScene();renderAction();feedback(game.tool==='glass'?'Mistura pronta. Arraste a guarnição até o copo.':game.tool==='mixing'?'Mistura no ponto. Encaixe o coador e sirva.':'No ponto. Retire a tampa, encaixe o coador e sirva.');sound('success');}
    }
    if(mixtureDirty&&!accessibleMix&&!hands?.active(timestamp))refreshMixtureHud();
    if(mode==='shift'&&night.status==='serving'&&!tutorial?.active&&!clockPaused&&!document.hidden&&!$('info-dialog').open&&!$('result-dialog').open&&!$('audio-dialog').open){
      const receipt=night.tick(dt);if(receipt)serveDrink({timeout:true,receipt});
    }
    if(timestamp-lastCustomerHud>250){renderCustomer();lastCustomerHud=timestamp;}
    BarGlassware.tick($('glass-object'),timestamp,{pouring:!!pour?.direct,stirring:game.tool==='glass'&&(accessibleMix||!!hands?.active(timestamp))});
    if(game.tool==='mixing')BarGlassware.tick($('tool-object'),timestamp,{stirring:accessibleMix||!!hands?.active(timestamp)});
    tickConversation(timestamp);
    window.BarAudio?.frame({pouring:!!pour,pourKind:pour?.direct?'glass':'jigger',mixing:game.stage==='mix'&&(accessibleMix||!!hands?.active(timestamp)),tool:game.tool,blocked:clockPaused||document.hidden||$('info-dialog').open||$('audio-dialog').open,conversation:dialogueOpen,result:$('result-dialog').open});
    tutorial?.sync();
    frame=requestAnimationFrame(animate);
  }
  function installHands() {
    const redraw=()=>{renderOrder();renderScene();renderMixture();renderAction();};
    hands=window.BarHands.create({
      state:()=>({game,selected,jigger,jiggerSize,pouring:!!pour,accessibleMix,blocked:actionsBlocked(),direct:currentIngredient()?.[1]===null,remaining:remainingTarget()}),
      bottleArt,format,feedback,cue:sound,startPour,stopPour,useTool,
      selectBottle(name){
        if(game.stage!=='measure')return false;
        selected=name;renderScene();renderAction();sound('bottle');
        document.querySelectorAll('[data-bottle]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.bottle===name)));
        return true;
      },
      glass(id,chilled=false){
        if(game.stage!=='setup')return;
        game.glass=id;game.glassIce=false;game.largeIce=false;game.chilled=chilled;game.garnishes=[];game.rimBefore=false;
        game.start();acceptCustomer();selected=null;
        stockTab('bottles');render();sound('glass');feedback('Copo no tapete. Pegue sua primeira garrafa.');
      },
      transfer:transferDose,
      chill(){game.chill();redraw();sound('ice');BarParticles.chill($('glass-object'));feedback('Copo resfriado.');},
      lime(){useTool('glass',true);game.add('Limão',1);redraw();BarGlassware.react($('glass-object'),{lime:true});sound('garnish');feedback('Limão em fatias no copo.');},
      sugar:addSugar,
      lid(closed){
        if(!useTool('shaker'))return;
        stopMix();game.closed=closed;renderScene();renderAction();sound(closed?'lid-close':'lid-open');feedback(closed?'Tampa encaixada. Pegue pelo corpo para bater.':'Tampa pousada no tapete.');
      },
      ice(target,large){
        if(target==='tool')target=game.tool;
        if(target==='glass'){
          if(!game.glass){feedback('Primeiro, leve um copo ao tapete.',true);return false;}
          addServiceIce(large);return true;
        }
        if(!useTool(target))return false;
        if(!['measure','mix'].includes(game.stage)){feedback('O gelo entra no utensílio durante o preparo.',true);return false;}
        if(game.tool==='glass')return this.ice('glass',large);
        if(game.tool==='shaker'&&game.closed){feedback('Retire a tampa para colocar o gelo.',true);return false;}
        game.addPrepIce();redraw();sound('ice');BarGlassware.react($('tool-object'),{ice:true});feedback('Gelo no utensílio.');return true;
      },
      garnish:applyGarnish,
      dash(name,type=game.tool){useTool(type,true);game.add(name,1);redraw();sound('dash');feedback('Um dash na mistura.');},
      canMuddle(){
        return !!game.glass&&game.stage==='measure';
      },
      muddle(){game.muddle();redraw();BarGlassware.react($('glass-object'),{muddle:true});sound('wood');feedback(game.muddles>=6?'Maceração encerrada.':'Pressione e levante · '+game.muddles+'/6.');return true;},
      prepareMix(stir=false){
        if(['strain','finish'].includes(game.stage)||game.stage==='mix'&&game.ready){game.stage='measure';game.mixTime=0;game.dryTime=0;game.strainer=null;}
        if(game.stage==='measure'){
          const error=stir?game.beginStir():game.beginMix();if(error){feedback(error,true);return false;}
          if(game.stage==='finish'){stockTab('garnishes');render();feedback('Montagem pronta. Arraste as guarnições para o copo.');return false;}
          redraw();
        }
        return game.stage==='mix';
      },
      canMix,
      placedToolsChanged:renderStage,
      prepareStrain(){
        if(['measure','mix'].includes(game.stage)){game.finishMix();redraw();}
        if(game.stage!=='strain')return false;
        if(game.tool==='shaker'&&game.closed){feedback('Retire a tampa antes de colocar o coador.',true);return false;}
        return true;
      },
      strain,serve:serveDrink,
      pourTo(type,retainIce){
        const source=toolNames[game.tool],volume=game.vesselTotal(game.tool);
        const color=BarGlassware.fluid(game.amounts).color;
        const poured=game.pourInto(type,{retainIce});
        render();sound('pour-dose');
        if(poured&&volume>0)BarParticles.splash(type==='glass'?$('glass-object'):$('tool-object'),color);
        feedback(source+' vertido para '+toolNames[type]+'.');
      }
    });
    hands.sync();
  }
  function reset(index=recipeIndex) {
    stopInteractions();recipeIndex=index;game=new DrinkGame(recipes[index]);jigger=0;jiggerAmounts={};jiggerSize=60;selected=null;resultRecorded=false;lastFocus=null;onlyRecipe=false;customerReceipt=null;
    $('recipe-picker').value=String(index);$('stock-search').value='';$('result-dialog').open&&$('result-dialog').close();render();
    feedback(personName()+' pediu '+game.recipe.name+'. O balcão é seu.');
  }
  function confirmReset(fn) {
    if(game.stage==='setup'&&!game.glass)return fn();
    showInfo(`<div class="eyebrow">RECOMEÇAR PREPARO</div><h2>Uma nova tentativa?</h2><p>O drink em preparo será descartado. Os pontos dos drinks já servidos continuam salvos.</p><div class="button-row">${button('cancel-reset','Continuar preparo','secondary-button')}${button('confirm-reset','Descartar e continuar','primary-button')}</div>`);
    act('cancel-reset',()=>$('info-dialog').close());act('confirm-reset',()=>{$('info-dialog').close();fn();});
  }
  function serveDrink(options={}){
    if(resultRecorded)return;
    const timeout=options.timeout===true;
    if(timeout)game.stage='finish';
    stopPour();stopMix();hands?.cancel();
    BarParticles.clear();
    if(jigger>0){game.spilled+=jigger;jigger=0;jiggerAmounts={};}
    const result={...game.evaluate(),empty:game.total<=0};if(timeout)result.score=0;
    const person=currentPerson();
    customerReceipt=mode==='shift'?(options.receipt||night.resolve(result,{timeout})):{person,recipe:game.recipe,rapport:0,score:result.score,tip:0,satisfied:result.score>=BarCustomers.qualityTarget(person),mood:result.score<BarCustomers.qualityTarget(person)?'disappointed':result.score>=(person.critical?95:80)?'happy':'okay',speech:BarCustomers.reaction(person,result)};
    if(mode==='shift'&&person.recurring)BarRegulars.completeVisit(person.encounter,customerReceipt);
    if(!timeout){session.served++;session.best=Math.max(session.best,result.score);session.points+=result.score;session.order++;}
    resultRecorded=true;try{localStorage.setItem('botanique-session-v1',JSON.stringify(session));}catch{}
    renderOrder();
    const receipt=customerReceipt,faults=result.checks.filter(c=>!c[0]).map(c=>c[1]);
    const extra=[...result.extras.map(n=>'Ingrediente extra: '+n),...result.missingGarnishes.map(id=>'Faltou: '+GARNISHES.find(g=>g.id===id).name),...result.extraGarnishes.map(id=>'Guarnição extra: '+GARNISHES.find(g=>g.id===id).name)];
    const hitCount=result.details.filter(d=>d.ok).length;
    const review=[...result.details.filter(d=>!d.ok).map(d=>d.name+': '+d.actual+' · pedido '+d.target),...result.mistakes,...faults.map(s=>'Rever: '+s),...extra];
    const reviewHtml=review.length?`<div class="result-errors"><h3>O que aconteceu no preparo</h3><ul>${[...new Set(review)].map(s=>`<li>${esc(s)}</li>`).join('')}</ul></div>`:'';
    $('result-content').innerHTML=`<div class="eyebrow">${timeout?'O CLIENTE FOI EMBORA':mode==='shift'?'MAIS UM ENCONTRO NO BALCÃO':'BALCÃO LIVRE'}</div><div class="patron-reaction" data-mood="${receipt.mood}"><div class="reaction-avatar"><img class="reaction-portrait" src="${esc(person.image)}" alt="${esc(person.name)}"></div><div class="reaction-speech"><h2>${esc(person.name)}</h2><blockquote>“${esc(receipt.speech)}”</blockquote></div><div class="served-drink">${glassArt(game.glass||'low',{filled:game.total>0,ice:game.glassIce,chilled:game.chilled,garnishes:game.garnishes})}</div></div><div class="delivery-rewards"><div><span class="result-score">${result.score}<small>/100</small></span><small>qualidade do drink</small></div><div class="tip-award"><strong>${mode==='shift'?(receipt.tip?'+'+money(receipt.tip):'Sem gorjeta'):'Prática livre'}</strong><small>${mode==='shift'?(receipt.satisfied?'Bom atendimento rende bons encontros.':'Uma chance a menos para a casa.'):'Sem afetar um turno.'}</small></div></div>${receipt.combo>=2?`<p class="streak-ribbon">✦ ${receipt.combo} clientes satisfeitos em sequência!</p>`:''}<div class="result-metrics"><span>${esc(game.recipe.name)}</span><span>${mode==='shift'?money(night.tips)+' / '+money(night.goal)+' no turno':'Você pode repetir este pedido'}</span></div><details class="result-details"><summary>Conferir o preparo</summary>${reviewHtml}<p>${hitCount} de ${result.details.length} medidas no ponto.</p><table class="result-table"><thead><tr><th>Ingrediente</th><th>Receita</th><th>Sua dose</th></tr></thead><tbody>${result.details.map(d=>`<tr><td>${esc(d.name)}</td><td>${esc(d.target)}</td><td class="${d.ok?'good':'bad'}">${d.ok?'✓':'✕'} ${esc(d.actual)}</td></tr>`).join('')}</tbody></table>${result.checks.map(([ok,text])=>`<p class="${ok?'':'bad'}">${ok?'✓':'✕'} ${text}</p>`).join('')}${extra.map(t=>`<p class="bad">✕ ${esc(t)}</p>`).join('')}<p>${result.spilled>0?'Descarte / derramamento: '+format(result.spilled)+' ml.':'✓ Sem desperdício.'}</p><p>Dosagem: 55 pontos · Preparo: 30 · Guarnição: 15. As doses aceitam uma margem de ±2 ml ou 5%; medidas aproximadas, ±10%.</p></details><div class="result-actions">${button('retry-drink',mode==='shift'?'Ver preparo':'Mais uma tentativa','secondary-button')}${button('next-drink',mode==='shift'?(night.finished?'Fechar o turno →':'Próximo cliente →'):'Outro pedido →','primary-button')}</div>`;
    const emotion=BarEmotions.state({receipt});
    BarEmotions.paint($('result-content').querySelector('.reaction-portrait'),person,emotion.expression);
    const expressionLabel=document.createElement('span');expressionLabel.className='reaction-expression';expressionLabel.textContent=emotion.label;
    $('result-content').querySelector('.reaction-speech').prepend(expressionLabel);
    if(result.substitutions.length){
      const note=document.createElement('p');note.className='result-substitutions';
      note.textContent=result.substitutions.map(s=>'Troca leve: '+s.used+' no lugar de '+s.requested+' (−'+s.penalty+' pontos).').join(' ');
      $('result-content').querySelector('.result-metrics').after(note);
    }
    act('retry-drink',()=>{if(mode==='training')return reset();const details=$('result-content').querySelector('.result-details');details.open=!details.open;});
    if(mode==='shift'){
      const replies=BarConversations.epilogue(person,result,receipt),box=document.createElement('div');box.className='rpg-result-choices';box.setAttribute('aria-label','Sua resposta ao cliente');
      box.innerHTML=replies.map((reply,i)=>`<button class="rpg-choice" data-npc-reply="${i}"><span>↳</span>${esc(reply.label)}</button>`).join('');
      $('result-content').querySelector('.patron-reaction').after(box);
      box.addEventListener('click',e=>{const target=e.target.closest('[data-npc-reply]');if(!target||receipt.followUp)return;const reply=replies[Number(target.dataset.npcReply)];receipt.followUp={player:reply.label,reply:reply.reply};const speech=$('result-content').querySelector('.reaction-speech');const player=document.createElement('p');player.className='rpg-player-line';player.textContent='Você: “'+reply.label+'”';speech.querySelector('blockquote').before(player);speech.querySelector('blockquote').textContent='“'+reply.reply+'”';box.remove();sound('choice');window.BarAudio?.talk(person.id,reply.reply);});
    }
    act('next-drink',()=>mode==='shift'?nextCustomer():reset(nextRecipe()));
    if(!$('result-dialog').open)$('result-dialog').showModal();sound(receipt.satisfied?(mode==='shift'?'tip':'success'):timeout?'lose':'error');
    renderCustomer();
    for(const portrait of [$('result-content').querySelector('.reaction-portrait'),$('customer-actor'),$('customer-portrait')])BarEmotions.celebrate(portrait,receipt);
  }
  function nextRecipe(){let next;do{next=Math.floor(Math.random()*recipes.length);}while(next===recipeIndex);return next;}
  function showInfo(html){stopInteractions();$('info-content').innerHTML=html;if(!$('info-dialog').open)$('info-dialog').showModal();renderCustomer();}
  function showRecipe(){showInfo(`<div class="eyebrow">CADERNO DO BAR · ${esc(game.recipe.cat)}</div><h2>${esc(game.recipe.name)}</h2>${game.recipe.photo?`<img class="recipe-photo" src="${esc(game.recipe.photo)}" alt="${esc(game.recipe.name)} no guia">`:''}<p>${esc(game.recipe.cup)} · ${toolNames[game.spec.method]}</p><p class="recipe-note">Coagem da casa: toda passagem pela coqueteleira pede strainer + peneira fina. No mixing glass, apenas o strainer é suficiente.</p><ol>${game.recipe.prep.split('\n').filter(Boolean).map(s=>`<li>${esc(s.replace(/^\d+\.\s*/,''))}</li>`).join('')}</ol>${game.recipe.note?`<p class="recipe-note">${esc(game.recipe.note)}</p>`:''}<p class="recipe-note">${game.spec.lightStir?'O guia pede mistura leve, sem tempo definido. No jogo, o desafio dura 3 segundos. ':''}${game.spec.muddle?'Os 6 movimentos de maceração são uma regra do jogo. ':''}${game.spec.ingredients.some(i=>i[1]===null)?'“Completar” continua sem medida fixa na receita. A marca de enchimento é uma referência visual do jogo. ':''}A receita mantém os pré-batches conforme o guia.</p>`);}
  $('stock-shelf').addEventListener('click',e=>{
    const bottle=e.target.closest('[data-bottle]'),glass=e.target.closest('[data-glass]'),garnish=e.target.closest('[data-garnish]');
    if(bottle){if(pour)return;if(game.stage!=='measure')return feedback('Os ingredientes são usados na etapa de dosagem.',true);selected=bottle.dataset.bottle;renderStock();renderScene();renderAction();sound(selected==='Café expresso'?'glass':'bottle');feedback((selected==='Café expresso'?'Xícara selecionada: ':'Ingrediente selecionado: ')+selected+'.');}
    if(glass){if(game.stage!=='setup')return feedback('O copo é escolhido no início do preparo. Recomece para trocar.',true);game.glass=glass.dataset.glass;acceptCustomer();game.glassIce=false;game.largeIce=false;game.chilled=false;game.garnishes=[];game.rimBefore=false;render();sound('glass');feedback(GLASSES.find(g=>g.id===game.glass).name+' retirado do estoque.');}
    if(garnish)applyGarnish(garnish.dataset.garnish);
  });
  document.querySelectorAll('[data-tab]').forEach(b=>b.addEventListener('click',()=>stockTab(b.dataset.tab)));
  document.querySelectorAll('[data-jump]').forEach(b=>b.addEventListener('click',()=>document.querySelector('.'+b.dataset.jump).scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'})));
  function useTool(type,measure=false){
    if($('result-dialog').open)return false;
    if(type===game.tool&&!game.served){if(measure&&game.stage!=='setup')game.stage='measure';return true;}
    stopMix();
    if(!game.selectTool(type))return false;
    if(measure&&game.stage!=='setup')game.stage='measure';
    render();return true;
  }
  document.querySelector('.workbench').addEventListener('click',e=>{const object=e.target.closest('button[data-tool]');if(object&&jigger>0)transferDose(object.dataset.tool);});
  $('stock-search').addEventListener('input',renderStock);$('stock-filter').addEventListener('click',()=>{onlyRecipe=!onlyRecipe;renderStock();});
  $('stage-next').addEventListener('click',()=>{
    if(mode==='shift'&&night.status==='waiting'){acceptCustomer();return;}
    if(game.stage==='setup')$('start-drink')?.click();
    else if(game.stage==='measure')$('begin-mix')?.click();
    else if(game.stage==='mix')$('finish-mix')?.click();
    else if(game.stage==='strain')strain(hands?.strainingType()||'none');
    else if(game.stage==='finish')serveDrink();
  });
  document.addEventListener('click',e=>{if(e.target.closest('[data-tab],#stage-next,#shelf-previous,#shelf-next,#talk-customer,#dialogue-skip,#close-info'))sound('tap');});
  $('shelf-previous').addEventListener('click',()=>$('stock-shelf').scrollBy({left:-300,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'}));
  $('shelf-next').addEventListener('click',()=>$('stock-shelf').scrollBy({left:300,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'}));
  $('glass-object').addEventListener('click',()=>{if(game.stage==='setup'){stockTab('glasses');feedback('Escolha um copo na prateleira.');}else if(game.stage==='finish')stockTab('garnishes');});
  // O dosador ? arrastado para transferir. Dosagem por bot?o permanece na alternativa acess?vel.
  $('recipe-picker').innerHTML=['Clássicos','Autorais'].map(cat=>`<optgroup label="${cat}">${recipes.map((r,i)=>r.cat===cat?`<option value="${i}">${esc(r.name)}</option>`:'').join('')}</optgroup>`).join('');
  $('recipe-picker').addEventListener('change',e=>{const next=Number(e.target.value);$('recipe-picker').value=String(recipeIndex);if(mode==='shift')return;confirmReset(()=>reset(next));});
  $('restart').addEventListener('click',()=>confirmReset(()=>reset()));
  function setMode(next){
    if(next===mode)return;
    confirmReset(()=>{mode=next;customerReceipt=null;if(mode==='shift')startNight();else{night=null;reset(recipeIndex);feedback('Balcão livre. Escolha uma receita e experimente sem relógio.');}});
  }
  $('training').addEventListener('click',()=>setMode('training'));$('shift').addEventListener('click',()=>setMode('shift'));
  $('pause').addEventListener('click',()=>{
    showInfo(`<div class="eyebrow">O BALCÃO PODE ESPERAR</div><h2>Turno pausado.</h2><p>${money(night.tips)} em gorjetas · ${night.lives} chances restantes.</p><div class="button-row">${button('resume-night','Voltar ao balcão','primary-button')}${button('restart-night','Recomeçar turno','secondary-button')}</div>`);
    act('resume-night',()=>$('info-dialog').close());act('restart-night',()=>{$('info-dialog').close();startNight();});
  });
  $('rpg-choices').addEventListener('click',e=>{const choice=e.target.closest('[data-dialogue-choice]');if(choice)chooseDialogue(choice.dataset.dialogueChoice);});
  $('dialogue-skip').addEventListener('click',()=>{dialogueShown=dialogueText.length;$('rpg-line').textContent=dialogueText;$('dialogue-skip').hidden=true;});
  $('talk-customer').addEventListener('click',()=>{if(mode!=='shift'||night.status!=='waiting')return;dialogueOpen=true;renderedDialogueKey='';renderConversation();});
  document.addEventListener('keydown',e=>{if(!dialogueOpen||$('info-dialog').open||$('result-dialog').open||$('audio-dialog').open||e.repeat)return;if(/^[123]$/.test(e.key)){const choice=$('rpg-choices').children[Number(e.key)-1];if(choice){e.preventDefault();chooseDialogue(choice.dataset.dialogueChoice);}}});
  document.addEventListener('bar-audio-panel',e=>{if(e.detail.open)stopInteractions();});
  $('help').addEventListener('click',()=>showInfo(`<div class="eyebrow">ATRÁS DO BALCÃO</div><h2>Uma noite no Botanique.</h2><p>Converse com os clientes usando as opções na tela ou as teclas 1, 2 e 3. Você tem cinco pedidos para conquistar R$ 35 em gorjetas, com três chances de manter a reputação da casa. Depois do tutorial inicial, o relógio começa ao aceitar o pedido. Dicas, pausa e caderno estão disponíveis quando precisar.</p><p>Os objetos da bancada são o seu controle. Mouse e toque funcionam do mesmo jeito: pegue, leve até o lugar e solte. Você decide quando avançar: pode esquecer ingredientes, trocar as garrafas, misturar pouco ou servir sem coar. A avaliação mostra o que aconteceu; a comanda e o filtro do pedido são ajudas opcionais.</p><div class="help-grid"><div><strong>Um copo no tapete</strong><p>Abra a cristalaria e arraste o copo para o tapete. Para gelar, passe-o pelo balde de gelo. O copo, a coqueteleira e o mixing glass recebem as doses diretamente; não é preciso selecionar antes.</p></div><div><strong>A dose na mão</strong><p>Leve a garrafa até o dosador e mantenha sobre ele para servir. Afaste ou solte para parar. Depois pegue o dosador cheio e vire diretamente no copo, na coqueteleira ou no mixing glass. Cada recipiente mantém seu próprio conteúdo. Para completar, sirva direto no copo. Levar bitter ao recipiente vale um dash.</p></div><div><strong>O ritmo é seu</strong><p>Arraste gelo para o utensílio aberto. Encaixe a tampa e balance a coqueteleira pelo corpo, com movimentos de vai e volta. Para abrir, puxe a tampa. No mixing glass, leve a colher até o vidro e faça círculos: o copo fica no lugar.</p></div><div><strong>Do preparo ao primeiro gole</strong><p>Na coqueteleira, use sempre strainer no utensílio e peneira fina sobre o copo. No mixing glass, apenas o strainer é suficiente. Incline o utensílio sobre o copo, arraste as guarnições e deslize o drink para a marca de servir.</p></div></div><h3>Os detalhes contam.</h3><p>Na caipirinha, coloque no copo o limão, 3 bailarinas de açúcar cristal branco e 20 ml de xarope de açúcar. Cada arraste da bailarina de açúcar vale uma medida. Macere com seis movimentos; depois adicione gelo, 50 ml de Cachaça Giuseppe e mexa em círculos. Nas batidas em duas etapas, bata sem gelo primeiro; abra, coloque gelo, tampe e bata novamente. A borda de sal é aplicada arrastando o sal para o copo vazio.</p><p>Uma dose largada fora do recipiente volta ao lugar. Soltar o utensílio pausa o preparo. Gelo do utensílio e gelo do copo são separados. Consulte a comanda quando precisar. Os tempos das 28 receitas continuam os do guia.</p><h3>Outra maneira de jogar</h3><p>Abra “Usar botões como alternativa” para acessar todas as ações sem arrastar. Tab navega; Espaço ou Enter aciona os botões. Segure a tecla nos controles de dosagem e mistura. Escape devolve um objeto que estiver na sua mão.</p>`));
  $('show-recipe').addEventListener('click',showRecipe);$('close-info').addEventListener('click',()=>$('info-dialog').close());
  $('help').addEventListener('click',()=>{
    const section=document.createElement('section');section.className='tutorial-settings';
    const explanation=document.createElement('p');explanation.textContent='Os dois primeiros pedidos têm brilho nos objetos esperados e relógio pausado. Do terceiro em diante, o turno é livre.';
    const toggle=document.createElement('button');toggle.id='tutorial-toggle';toggle.className='secondary-button';toggle.textContent=tutorial.enabled?'Jogar sem guia inicial':'Reativar guia nos dois primeiros pedidos';
    toggle.addEventListener('click',()=>{tutorial.setEnabled(!tutorial.enabled);$('info-dialog').close();renderCustomer();});section.append(explanation,toggle);$('info-content').querySelector('.help-grid').before(section);
  });
  $('result-dialog').addEventListener('cancel',e=>e.preventDefault());
  window.addEventListener('blur',()=>{clockPaused=true;stopInteractions();});
  window.addEventListener('focus',()=>{clockPaused=false;});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stopInteractions();});
  window.addEventListener('pagehide',()=>{stopInteractions();cancelAnimationFrame(frame);frame=0;lastFrame=0;});
  window.addEventListener('pageshow',()=>{if(started&&!frame){clockPaused=document.hidden||!document.hasFocus();lastFrame=0;frame=requestAnimationFrame(animate);}});
  function beginGame(){
    if(started)return;started=true;clockPaused=document.hidden;lastFrame=0;
    startNight();installHands();
    tutorial=BarTutorial.create({state:()=>({game,mode,night,selected,jigger,jiggerSize,jiggerAmounts,accessibleMix,pouring:!!pour,conversation,dialogueOpen,blocked:actionsBlocked(),hands:hands.guidance()}),onChange:renderCustomer});
    tutorial.sync(true);renderCustomer();frame=requestAnimationFrame(animate);
  }
  if(window.BarBoot)BarBoot.onStart(beginGame);else beginGame();
})();
