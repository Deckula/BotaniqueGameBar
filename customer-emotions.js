/* Paciência visível e microexpressões dos retratos, sem mudar as regras do turno. */
(() => {
  'use strict';
  const frames={watchful:0,impatient:1,critical:2,delighted:3,content:4,disappointed:5};
  const atlases=Object.fromEntries(['camila','davi','helena','rafa','marcos','jean','camila-critica','deivid','ramon'].map(id=>[id,'assets/customers/expressions/'+id+'.png']));
  const phases={
    calm:{level:0,color:'#88dba5',label:'Paciência · tranquilo',expression:'calm'},
    watchful:{level:1,color:'#e8d473',label:'Já está de olho no pedido…',expression:'watchful'},
    impatient:{level:2,color:'#f4a363',label:'Está ficando impaciente',expression:'impatient'},
    critical:{level:3,color:'#f16e73',label:'A paciência está acabando!',expression:'critical'}
  };
  const waitingLines={
    camila:['Já estou imaginando esse brinde. Como vai o drink?','Meu brinde ainda sai hoje?','Eu queria comemorar aqui… meu pedido está vindo?'],
    davi:['Dia longo… estou precisando daquele drink.','Já faz um tempinho, né?','Eu precisava relaxar, mas vou ter que ir…'],
    helena:['Como está o andamento do meu pedido?','Estou esperando um pouco mais do que imaginei.','Meu tempo está acabando. O pedido vai sair?'],
    rafa:['Estou curioso para experimentar. Falta muito?','O pessoal já está perguntando pelo meu drink…','Se demorar mais, vou ter que encontrar o pessoal.'],
    marcos:['Está tudo certo com aquele último brinde?','A noite está passando… meu pedido está perto?','Já está tarde. Acho que vou precisar ir.'],
    jean:['Alright, estou acompanhando o preparo. Como está o pedido?',"Rock'n'roll no preparo, mas como está o tempo? A demora começa a pesar.",'Alright... o tempo de atendimento também conta. Meu pedido vai sair?'],
    'camila-critica':['Quero provar com calma. Como está o preparo?','O atendimento está tomando mais tempo do que esperava.','A experiência começa antes do primeiro gole…'],
    deivid:['Enquanto isso eu conto a parte do helicóptero…','Até o helicóptero da história já teria chegado.','Se eu ficar mais, vou ter que inventar outro final…'],
    ramon:['Estou esperando aquele whisky caprichado.','O whisky ainda vem? O Patanegra já estaria na mesa.','Se demorar mais, vou acabar pedindo um chopp…']
  };
  const bounded=(value,fallback=0)=>Number.isFinite(value)?Math.max(0,Math.min(1,value)):fallback;
  function state({mode='shift',status='waiting',remaining=0,seconds=1,guided=false,paused=false,receipt=null}={}){
    const ratio=bounded(seconds>0?remaining/seconds:0),base={ratio,percent:Math.round(ratio*100),running:false,alarm:false,level:0,color:phases.calm.color,expression:'calm'};
    if(receipt){
      const expression=receipt.timeout||!receipt.satisfied?'disappointed':receipt.score>=95?'delighted':'content';
      return {...base,key:receipt.timeout?'left':expression,expression,color:expression==='disappointed'?'#bba38b':'#88dba5',label:receipt.timeout?'Foi embora sem o drink':expression==='delighted'?'Adorou o drink!':expression==='content'?'Gostou do drink':'O drink não convenceu'};
    }
    if(mode!=='shift')return {...base,key:'free',ratio:1,percent:100,label:'Balcão livre'};
    if(status!=='serving')return {...base,key:'waiting',ratio:1,percent:100,label:status==='resolved'?'Pedido encerrado':'Esperando seu atendimento'};
    if(guided)return {...base,key:'guided',ratio:1,percent:100,label:'Tutorial · aprenda sem pressa'};
    const key=ratio>.65?'calm':ratio>.38?'watchful':ratio>.18?'impatient':'critical';
    return {...base,...phases[key],key,running:!paused,alarm:!paused&&ratio<=.1,label:paused?'Atendimento pausado':ratio<=.1?'Últimos segundos!':phases[key].label};
  }
  function quote(person,feeling){return feeling.level?waitingLines[person.id]?.[feeling.level-1]||'Meu pedido ainda vai sair?':null;}
  function createCueTracker(play){
    let order=null,level=0;
    return {update(current,feeling){
      if(order!==current){order=current;level=0;}
      if(!feeling.running||feeling.level<=level)return false;
      level=feeling.level;if(level<2)return false;play(level);return true;
    }};
  }
  const cache=new Map(),requests=new WeakMap(),backgrounds=new WeakMap(),celebrations=new WeakMap();
  function stopCelebration(element){celebrations.get(element)?.();}
  function celebrate(element,receipt){
    if(!element)return false;
    stopCelebration(element);
    if(!receipt?.satisfied||receipt.timeout)return false;
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    let burst=null,timer;
    const stop=()=>{clearTimeout(timer);element.classList.remove('customer-celebrating');burst?.remove();celebrations.delete(element);};
    if(!reduced&&element.parentElement?.classList.contains('reaction-avatar')){
      burst=document.createElement('span');burst.className='customer-joy';burst.setAttribute('aria-hidden','true');
      for(const [i,[x,y]] of [[-32,-26],[3,-43],[35,-22],[-40,8],[43,14],[16,-53]].entries()){
        const spark=document.createElement('i');spark.textContent=i%2?'✦':'♥';
        spark.style.setProperty('--joy-x',x+'px');spark.style.setProperty('--joy-y',y+'px');spark.style.setProperty('--joy-delay',i*65+'ms');
        burst.append(spark);
      }
      element.parentElement.append(burst);
    }
    element.classList.add('customer-celebrating');celebrations.set(element,stop);
    timer=setTimeout(stop,1700);
    return true;
  }
  // O recorte inclui as folgas de contain: nenhum retrato vizinho invade a bancada.
  const resize=typeof ResizeObserver==='function'?new ResizeObserver(entries=>entries.forEach(({target})=>positionBackground(target))):null;
  function positionBackground(element){
    const data=backgrounds.get(element);if(!data)return;
    if(!element.isConnected){resize?.unobserve(element);return;}
    const {atlas,frame,position,background}=data,style=getComputedStyle(element),w=element.clientWidth,h=element.clientHeight,cw=atlas.image.naturalWidth/3,ch=atlas.image.naturalHeight/2;
    const scale=(style.objectFit==='cover'?Math.max:Math.min)(w/cw,h/ch),width=cw*scale,height=ch*scale;
    const p=position.split(' '),factor=value=>value==='top'||value==='left'?0:value==='bottom'||value==='right'?1:value==='center'?.5:parseFloat(value)/100;
    const left=(w-width)*(factor(p[0])||0),top=(h-height)*(factor(p[1]||p[0])||0),x=left-(frame%3)*width,y=top-Math.floor(frame/3)*height;
    element.style.backgroundImage='url("'+atlas.src+'")'+(background==='none'?'':','+background);
    element.style.backgroundSize=width*3+'px '+height*2+'px'+(background==='none'?'':',100% 100%');
    element.style.backgroundPosition=x+'px '+y+'px'+(background==='none'?'':',center');
    element.style.backgroundRepeat='no-repeat';element.style.objectPosition='9999px 9999px';
    element.style.clipPath='inset('+[top,w-left-width,h-top-height,left].map(v=>Math.max(0,v)+'px').join(' ')+' round '+style.borderRadius+')';
  }
  function clearBackground(element){
    if(!backgrounds.has(element))return;resize?.unobserve(element);backgrounds.delete(element);
    for(const property of ['background-image','background-size','background-position','background-repeat','object-position','clip-path'])element.style.removeProperty(property);
  }
  function preload(person){
    const src=atlases[person.id];if(!src)return Promise.resolve(null);
    if(!cache.has(src)){
      const image=new Image();image.src=src;
      cache.set(src,image.decode().then(()=>({image,src})).catch(()=>null));
    }
    return cache.get(src);
  }
  function paint(element,person,expression='calm'){
    if(!element||!person)return;
    const key=person.id+':'+expression;if(requests.get(element)===key)return;
    const changed=element.dataset.person!==person.id;
    if(changed||!['content','delighted'].includes(expression))stopCelebration(element);
    requests.set(element,key);element.dataset.person=person.id;element.dataset.expression=expression;
    const useOriginal=()=>{clearBackground(element);element.src=person.image;element.style.removeProperty('object-view-box');element.dataset.displayExpression='calm';};
    if(changed||expression==='calm'||!(expression in frames))useOriginal();
    const ready=preload(person);if(expression==='calm'||!(expression in frames))return;
    ready.then(atlas=>{
      if(requests.get(element)!==key)return;
      if(!atlas){useOriginal();return;}
      const frame=frames[expression],existing=backgrounds.get(element),style=getComputedStyle(element);
      backgrounds.set(element,{atlas,frame,position:existing?.position||style.objectPosition,background:existing?.background||style.backgroundImage});
      positionBackground(element);resize?.observe(element);
      element.dataset.displayExpression=expression;
    });
  }
  window.BarEmotions={state,quote,paint,preload,celebrate,createCueTracker,frames,atlases};
})();
