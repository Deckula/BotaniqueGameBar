/* Duas primeiras comandas: ajuda visual, sem executar ações pelo jogador. */
(() => {
  'use strict';
  const KEY='botanique-tutorial-v1';
  const attr=(name,value)=>'['+name+'='+JSON.stringify(value)+']';
  const prop=name=>attr('data-prop',name);
  const number=value=>(Math.round(value*10)/10).toLocaleString('pt-BR',{maximumFractionDigits:1});
  const short=name=>name.replace(/^(Pre-batch|Preshh)\s*[—–-]\s*/,'');
  const toolNames={shaker:'coqueteleira',mixing:'mixing glass',glass:'copo'};
  const inTool={shaker:'na coqueteleira',mixing:'no mixing glass',glass:'no copo'};
  const vessel=(g,type)=>type==='glass'?'#glass-object':g.tool===type?'#tool-object':'#'+type+'-rest';
  function eligible(c){return !!(c.enabled&&c.mode==='shift'&&c.night?.current&&c.night.current.position<2&&['waiting','serving'].includes(c.night.status));}
  function plan(c){
    if(!eligible(c))return null;
    const g=c.game,s=g.spec,h=c.hands||{},type=s.method,destination=vessel(g,type),amounts=g.vessel(type).amounts;
    const step=(key,text,selectors,stock=null)=>({key,text,selectors,stock,lesson:c.night.current.position+1});
    const stock=(kind,name)=>attr('data-'+kind,name);
    const glassIce=()=>step('service-ice',s.largeIce?'Leve o gelão iluminado ao copo.':'Leve o gelo iluminado ao copo.',[prop(s.largeIce?'big-ice':'ice'),'#glass-object',s.largeIce?'#large-ice':'#service-ice']);
    const needsIce=(s.servingIce||s.largeIce)&&(!g.glassIce||s.largeIce&&!g.largeIce);
    const chill=()=>step('chill','Leve a taça vazia ao gelo para resfriá-la.',['#glass-object',prop('ice'),'#chill-glass']);
    const salt=()=>step('salt','Aplique a meia borda de sal antes da bebida.',[prop('salt'),'#glass-object','#salt-rim']);
    if(c.night.status==='waiting'){
      const choices=c.conversation?.view().choices||[];
      const choice=choices.find(x=>x.id==='accept')||choices.find(x=>x.id==='kind')||choices[0];
      const greeting=!c.dialogueOpen?'Toque no cliente iluminado para conversar.':choice?.id==='accept'?'Aceite o pedido na resposta iluminada.':'Escolha a resposta iluminada para continuar a conversa.';
      return step('greeting-'+(choice?.id||'talk'),greeting,c.dialogueOpen&&choice?[attr('data-dialogue-choice',choice.id)]:['#talk-customer','#stage-next']);
    }
    if(g.stage==='setup'){
      if(g.glass!==s.glass){const name=BarEngine.GLASSES.find(x=>x.id===s.glass).name;return step('glass','Pegue '+name.toLowerCase()+' e leve ao tapete.',[stock('glass',s.glass),'#glass-object'],stock('glass',s.glass));}
      if(s.chill&&!g.chilled&&g.vesselTotal('glass')===0)return chill();
      if(s.garnish.includes('salt')&&!g.garnishes.includes('salt')&&g.vesselTotal('glass')===0)return salt();
      if(needsIce&&!s.muddle)return glassIce();
      return step('start','Copo pronto. Comece o preparo pelo botão iluminado.',['#stage-next']);
    }
    function dose(ingredient){
      const [name,q,unit]=ingredient,status=g.ingredientStatus(name,amounts),bottle=stock('bottle',name);
      if(q===null)return step('fill-'+name,'Mantenha '+short(name)+' sobre o copo até a marca.',[bottle,'#glass-object'],bottle);
      if(unit==='dash'){
        if(c.selected!==name)return step('bottle-'+name,'Pegue o bitter: ele vai direto no recipiente.',[bottle,destination],bottle);
        return step('dash-'+name,'Pingue um dash '+inTool[type]+'. Faltam '+number(q-status.actual)+'.',[bottle,'#bottle-rest',destination,'#add-dash']);
      }
      const contents=Object.entries(c.jiggerAmounts||{}).filter(([,q])=>q>0);
      if(c.jigger>0&&contents.some(([n])=>!s.ingredients.some(([expected])=>n===expected||g.alternativeFor(expected)===n)))return step('discard','Essa dose tem outro ingrediente. Descarte e tente de novo.',['#empty-dose']);
      const target=Math.min(c.jiggerSize||60,Math.max(0,q-status.actual)),margin=Math.min(2,status.tolerance);
      if(c.jigger>target+status.tolerance&&contents.length===1)return step('overdose','Passou da dose. Você pode descartar e tentar de novo.',['#empty-dose']);
      if(c.jigger>0&&(contents.length>1||c.jigger>=target-margin||c.jigger>=(c.jiggerSize||60)-.5))return step('transfer-'+name,'Vire a dose '+inTool[type]+'.',['#jigger-touch',destination,'#transfer-dose']);
      if(!c.selected||c.selected!==name&&g.alternativeFor(name)!==c.selected)return step('bottle-'+name,'Pegue '+short(name)+' para preparar a próxima dose.',[bottle,'#jigger-touch'],bottle);
      return step('pour-'+name,'Segure a garrafa sobre o dosador até '+number(target)+' ml.',[bottle,'#bottle-rest','#jigger-touch','#hold-pour']);
    }
    const pending=ingredient=>{const status=g.ingredientStatus(ingredient[0],amounts);return !status.complete&&!status.over;};
    if(g.stage==='measure'){
      if(c.jigger>0){
        const contents=Object.entries(c.jiggerAmounts||{}).filter(([,q])=>q>0);
        const expectedFor=name=>s.ingredients.find(([expected])=>name===expected||g.alternativeFor(expected)===name);
        if(contents.some(([name])=>!expectedFor(name)))return step('discard','Essa dose tem outro ingrediente. Descarte e tente de novo.',['#empty-dose']);
        if(contents.length&&contents.every(([name])=>{const status=g.ingredientStatus(expectedFor(name)[0],amounts);return status.complete||status.over;}))return step('extra-dose','Essa medida já está na receita. Descarte o que sobrou.',['#empty-dose']);
      }
      if(s.chill&&!g.chilled&&g.vesselTotal('glass')===0)return chill();
      if(s.garnish.includes('salt')&&!g.garnishes.includes('salt')&&g.vesselTotal('glass')===0)return salt();
      if(type==='shaker'&&g.vessel('shaker').closed&&s.ingredients.some(pending))return step('open-dose','Retire a tampa antes de colocar doses ou gelo.',['#lid-object','#toggle-lid']);
      if(s.muddle){
        if(!(amounts['Limão']>0))return step('lime','Leve um limão cortado ao copo.',[prop('lime'),'#glass-object','#add-lime']);
        if((amounts[BarEngine.SUGAR]||0)<s.sugarTarget)return step('sugar','Coloque '+number(s.sugarTarget-(amounts[BarEngine.SUGAR]||0))+' bailarinas de açúcar no copo.',[prop('sugar'),'#glass-object','#add-sugar']);
        const syrup=s.ingredients.find(i=>i[0]==='Xarope simples');if(syrup&&pending(syrup))return dose(syrup);
        if(g.vessel('glass').muddles<6)return step('muddle','Pressione e levante o macerador: faltam '+(6-g.vessel('glass').muddles)+'.',[h.muddlerPlaced?'#muddler-object':prop('muddler'),'#glass-object','#muddle']);
      }
      if(needsIce&&(type==='glass'||s.muddle))return glassIce();
      const ingredient=s.ingredients.find(i=>!['Limão',BarEngine.SUGAR].includes(i[0])&&pending(i));
      if(ingredient)return dose(ingredient);
      if(c.jigger>0)return step('transfer-last','Vire a dose que ficou no dosador.',['#jigger-touch',destination,'#transfer-dose']);
      if(type!=='glass'&&!g.dryPhase&&!g.vessel(type).prepIce){
        if(type==='shaker'&&g.vessel(type).closed)return step('open-ice','Abra a coqueteleira para colocar o gelo.',['#lid-object','#toggle-lid']);
        return step('prep-ice','Coloque gelo '+inTool[type]+'.',[prop('ice'),destination,'#prep-ice']);
      }
      if(type==='shaker'&&!g.vessel(type).closed)return step('close','Encaixe a tampa na coqueteleira.',['#lid-object',destination,'#toggle-lid']);
      return step('begin-mix',g.duration?'Doses prontas. Vamos misturar.':'Montagem pronta. Siga para a guarnição.',['#stage-next']);
    }
    if(g.stage==='mix'&&!g.ready){
      if(type==='shaker'){
        if(!g.dryPhase&&!g.prepIce){
          if(g.closed)return step('open-second','Primeira batida pronta. Abra para colocar gelo.',['#lid-object','#toggle-lid']);
          return step('second-ice','Agora coloque gelo na coqueteleira.',[prop('ice'),destination,'#prep-ice']);
        }
        if(!g.closed)return step('close-mix','Encaixe a tampa antes de bater.',['#lid-object',destination,'#toggle-lid']);
        return step(g.dryPhase?'dry-shake':'shake',g.dryPhase?'Bata de um lado para o outro, ainda sem gelo.':'Balance a coqueteleira de um lado para o outro.',[destination,'#hold-mix']);
      }
      if(!h.spoonPlaced&&!c.accessibleMix)return step('spoon','Leve a bailarina ao '+toolNames[type]+' iluminado.',[prop('spoon'),destination,'#hold-mix']);
      return step('stir','Segure a bailarina e faça círculos no guia.',['#spoon-object','.stir-orbit','#hold-mix']);
    }
    if(g.stage==='strain'||g.stage==='mix'&&g.ready){
      if(g.tool==='shaker'&&g.closed)return step('open-strain','Retire a tampa para preparar a coagem.',['#lid-object','#toggle-lid']);
      if(s.chill&&!g.chilled&&g.vesselTotal('glass')===0)return chill();
      if(needsIce)return glassIce();
      if(!h.strainerPlaced)return step('strainer','Encaixe o strainer no utensílio iluminado.',[prop('strainer'),vessel(g,g.tool)]);
      if(g.requiredStrainer==='double'&&!h.sievePlaced)return step('sieve','Leve a peneira fina para cima do copo.',[prop('sieve'),'#glass-object']);
      return step('strain','Incline o utensílio sobre o copo para coar.',[vessel(g,g.tool),'#glass-object','#stage-next']);
    }
    if(g.stage==='finish'){
      if(needsIce)return glassIce();
      const garnish=s.garnish.find(id=>!g.garnishes.includes(id));
      if(garnish){const name=BarEngine.GARNISHES.find(x=>x.id===garnish).name;return step('garnish-'+garnish,'Finalize com '+name.toLowerCase()+'.',[stock('garnish',garnish),'#glass-object'],stock('garnish',garnish));}
      return step('serve','Deslize o copo até Servir para entregar o drink.',['#glass-object','#serve-zone','#stage-next']);
    }
    return null;
  }
  function create(hooks){
    let enabled=true;try{enabled=localStorage.getItem(KEY)!=='false';}catch{}
    let lastSync=0,lastStock='',wasActive=false,noticeUntil=0,noticeText='',normalText=document.getElementById('feedback-text').textContent,normalError=false;
    let highlighted=new Set(),artwork=new Set(),primaryArt=null;
    const feedback=document.getElementById('feedback'),text=document.getElementById('feedback-text'),icon=feedback.querySelector('.feedback-icon'),layout=document.querySelector('.layout');
    const skip=document.createElement('button');skip.id='tutorial-skip';skip.className='tutorial-skip';skip.textContent='×';skip.title='Dispensar o guia inicial';skip.setAttribute('aria-label','Dispensar o tutorial e jogar sem guia');skip.hidden=true;feedback.append(skip);
    const defs=document.createElementNS('http://www.w3.org/2000/svg','svg');defs.classList.add('tutorial-effect-defs');defs.setAttribute('aria-hidden','true');defs.setAttribute('focusable','false');
    defs.innerHTML='<defs><filter id="tutorial-object-edge" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feMorphology in="SourceAlpha" operator="dilate" radius=".75" result="expanded"/><feComposite in="expanded" in2="SourceAlpha" operator="out" result="edge"/><feFlood flood-color="#f7e0a5" flood-opacity=".72" result="gold"/><feComposite in="gold" in2="edge" operator="in" result="outline"/><feGaussianBlur in="outline" stdDeviation=".55" result="soft"/><feMerge><feMergeNode in="soft"/><feMergeNode in="outline"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>';document.body.append(defs);
    const sparkles=document.createElement('div');sparkles.className='tutorial-sparkles';sparkles.setAttribute('aria-hidden','true');sparkles.hidden=true;sparkles.innerHTML='<i class="tutorial-sparkle"></i><i class="tutorial-sparkle"></i>';document.body.append(sparkles);
    function context(){return {...hooks.state(),enabled};}
    function clear(){highlighted.forEach(el=>el.classList.remove('tutorial-glow','tutorial-control'));artwork.forEach(el=>el.classList.remove('tutorial-object','tutorial-primary'));highlighted=new Set();artwork=new Set();primaryArt=null;sparkles.hidden=true;}
    function visual(target){
      if(!target.matches('[data-bottle],[data-glass],[data-garnish],[data-prop],#glass-object,#tool-object,#shaker-rest,#mixing-rest,#bottle-rest,#jigger-touch,#lid-object,#spoon-object,#muddler-object'))return null;
      return target.querySelector('.bottle-photo')||target.querySelector('.bottle-sprite,.garnish-drawing,.real-tool,.real-jigger,.spoon-visual,svg,img');
    }
    function sparklePoints(art){
      const r=art.getBoundingClientRect(),bottle=art.matches('.bottle-photo,.bottle-sprite');
      const glass=art.matches('svg.glassware')?art:art.querySelector('svg.glassware'),shape=window.BAR_RASTER?.glasses[glass?.dataset.glassType],matrix=glass?.getScreenCTM();
      if(shape&&matrix)return [[shape.left,shape.top+2],[shape.right,shape.top+2]].map(([x,y])=>new DOMPoint(x,y).matrixTransform(matrix));
      if(art.closest('#spoon-object,[data-prop=spoon],[data-prop=sugar]'))return [[.5,.22],[.5,.84]].map(([x,y])=>({x:r.left+r.width*x,y:r.top+r.height*y}));
      const image=art.matches('img')?art:art.querySelector('img.shaker-body,img'),key=image?.getAttribute('src')?.split('/').pop().replace(/\.png$/,''),asset=window.BAR_TOOL_ART?.[key];
      if(asset&&image){
        const box=image.getBoundingClientRect(),fit=getComputedStyle(image).objectFit;
        let sx=box.width/asset.width,sy=box.height/asset.height;
        if(fit==='contain'||fit==='cover'){const scale=(fit==='contain'?Math.min:Math.max)(sx,sy);sx=sy=scale;}
        const x=box.left+(box.width-asset.width*sx)/2+asset.bounds[0]*sx,y=box.top+(box.height-asset.height*sy)/2+asset.bounds[1]*sy,w=(asset.bounds[2]-asset.bounds[0])*sx,h=(asset.bounds[3]-asset.bounds[1])*sy;
        const points=key.startsWith('jigger')?[[.12,.09],[.86,.16]]:key==='shaker-lid'?[[.12,.34],[.88,.62]]:[[.07,.57],[.9,.8]];
        return points.map(([px,py])=>({x:x+w*px,y:y+h*py}));
      }
      return (bottle?[[.06,.28],[.95,.63]]:[[.24,.33],[.78,.64]]).map(([x,y])=>({x:r.left+r.width*x,y:r.top+r.height*y}));
    }
    function updateArtwork(targets,view,dragging){
      const pairs=[...targets].map(target=>({target,art:visual(target)})),next=new Set(pairs.map(pair=>pair.art).filter(Boolean));
      artwork.forEach(el=>{if(!next.has(el))el.classList.remove('tutorial-object','tutorial-primary');});
      for(const pair of pairs){pair.target.classList.toggle('tutorial-control',!pair.art&&pair.target.matches('button,summary,input'));if(pair.art&&!artwork.has(pair.art))pair.art.classList.add('tutorial-object');}
      const held=/^(pour-|dash-)/.test(view.key)?pairs.find(pair=>pair.target.id==='bottle-rest'&&pair.art):null;
      const chosen=held?.art||pairs.find(pair=>pair.art)?.art||null;
      if(primaryArt!==chosen){primaryArt?.classList.remove('tutorial-primary');primaryArt=chosen;}
      next.forEach(el=>el.classList.toggle('tutorial-primary',el===primaryArt&&!dragging));artwork=next;
      sparkles.hidden=!primaryArt||dragging||primaryArt.matches('img');if(sparkles.hidden)return;
      let left=0,top=0,right=innerWidth,bottom=innerHeight;
      for(let parent=primaryArt.parentElement;parent&&parent!==document.body;parent=parent.parentElement){
        const style=getComputedStyle(parent),box=parent.getBoundingClientRect();
        if(/hidden|clip|auto|scroll/.test(style.overflowX)){left=Math.max(left,box.left);right=Math.min(right,box.right);}
        if(/hidden|clip|auto|scroll/.test(style.overflowY)){top=Math.max(top,box.top);bottom=Math.min(bottom,box.bottom);}
      }
      const points=sparklePoints(primaryArt);
      [...sparkles.children].forEach((star,i)=>{const {x,y}=points[i];star.style.left=x+'px';star.style.top=y+'px';star.hidden=x<left||x>right||y<top||y>bottom;});
    }
    function visibleTarget(element){
      if(!element)return null;
      for(let p=element.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS'&&!p.open)element=p.querySelector(':scope > summary');
      return element&&element.getClientRects().length&&element.getBoundingClientRect().width?element:null;
    }
    function sync(force=false){
      const now=performance.now();if(!force&&now-lastSync<80)return;lastSync=now;
      const c=context(),view=plan(c),active=!!view;
      layout.dataset.tutorial=active?'active':'off';skip.hidden=!active;feedback.dataset.guided=String(active);
      if(!active){clear();delete feedback.dataset.guideStep;if(wasActive){text.textContent=normalText;text.removeAttribute('title');feedback.classList.toggle('error',normalError);icon.textContent='✦';icon.removeAttribute('aria-label');}wasActive=false;lastStock='';return;}
      feedback.dataset.guideStep=view.key;
      wasActive=true;const badge=view.lesson+'/2',label='Pedido guiado '+view.lesson+' de 2';if(icon.textContent!==badge)icon.textContent=badge;if(icon.getAttribute('aria-label')!==label)icon.setAttribute('aria-label',label);
      let message=view.text,selectors=view.selectors;
      if(view.stock&&!document.querySelector(view.stock)&&document.getElementById('stock-search').value){message='Limpe a busca para encontrar o item do pedido.';selectors=['#stock-search'];}
      if(text.textContent!==(now<noticeUntil?noticeText:message))text.textContent=now<noticeUntil?noticeText:message;
      text.title=text.textContent;feedback.classList.toggle('error',now<noticeUntil);
      const next=new Set();
      if(!c.blocked)for(const selector of selectors)for(const element of document.querySelectorAll(selector)){const target=visibleTarget(element);if(target)next.add(target);}
      highlighted.forEach(el=>{if(!next.has(el))el.classList.remove('tutorial-glow','tutorial-control');});next.forEach(el=>{if(!highlighted.has(el))el.classList.add('tutorial-glow');});highlighted=next;
      updateArtwork(next,view,!!c.hands?.dragging||!!c.accessibleMix||!!c.pouring);
      if(view.stock!==lastStock&&!c.hands?.dragging&&!c.pouring){
        const item=document.querySelector(view.stock||'.no-tutorial-stock'),shelf=document.getElementById('stock-shelf');
        if(item){const r=item.getBoundingClientRect(),s=shelf.getBoundingClientRect();if(r.left<s.left||r.right>s.right)shelf.scrollTo({left:shelf.scrollLeft+r.left-s.left-(shelf.clientWidth-r.width)/2,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}
        lastStock=view.stock;
      }
    }
    function setEnabled(value){enabled=!!value;try{localStorage.setItem(KEY,String(enabled));}catch{}noticeUntil=0;sync(true);hooks.onChange?.();}
    skip.addEventListener('click',()=>setEnabled(false));
    return {get enabled(){return enabled;},get active(){return eligible(context());},sync,setEnabled,
      notice(message,error){normalText=message;normalError=error;if(error){noticeText=message;noticeUntil=performance.now()+1800;}sync(true);}};
  }
  window.BarTutorial={KEY,eligible,plan,create};
})();
