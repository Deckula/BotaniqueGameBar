/* Manipulação direta da bancada. Mouse, caneta e toque usam os mesmos gestos. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
  const reduced=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
  function propArt(type) {
    if(type==='sugar'){
      const spoon=window.BAR_UTENSILS.spoon,[left,top,right,bottom]=spoon.bounds,w=right-left,h=bottom-top,cx=(left+right)/2,cy=bottom-h*.064;
      const grains=Array.from({length:24},(_,i)=>`<rect x="${cx-39+i%6*13}" y="${cy-17+Math.floor(i/6)*10}" width="${8+i%3}" height="7" rx="1" transform="rotate(${i%2?18:-13} ${cx} ${cy})"/>`).join('');
      return `<svg class="utensil-art sugar-spoon" viewBox="${left-8} ${bottom-h*.27} ${w+16} ${h*.28}" aria-hidden="true"><image href="assets/utensils/${spoon.file}" width="${spoon.width}" height="${spoon.height}"/><g fill="#fffdf5" stroke="#dbd9ce" stroke-width="1">${grains}</g></svg>`;
    }
    const asset=window.BAR_UTENSILS?.[type];
    if(asset){const [x,y,right,bottom]=asset.bounds;return `<svg class="utensil-art" viewBox="${x} ${y} ${right-x} ${bottom-y}" aria-hidden="true"><image href="assets/utensils/${asset.file}" width="${asset.width}" height="${asset.height}"/></svg>`;}
    if(type==='ice'||type==='big-ice')return BarGlassware.iceAsset(type==='big-ice');
    if(type==='lime')return BarGlassware.garnishIcon('lime-wedge');
    return '';
  }
  window.BarHands={create(hooks) {
    let drag=null,lastGame=null,lastTool=null,spoonPlaced=false,muddlerPlaced=false,strainerPlaced=false,sievePlaced=false,suppressClickUntil=0,ghostSerial=0;
    let shakeX=0,shakeY=0,shakeAngle=0,poseX=0,poseY=0,poseAngle=0,spoonAngle=0,spoonPose=0,spoonMotion=0,spoonRadius=12,lastHud=0,transferring=false,stirTurns=0,stirCredit=0;
    const state=()=>hooks.state(),tool=$('tool-object'),glass=$('glass-object'),jigger=$('jigger-touch');
    const shakerBay=document.querySelector('[data-vessel=shaker]');
    const lidArt=BAR_TOOL_ART['shaker-lid'];
    const [lidLeft,lidTop,lidRight,lidBottom]=lidArt.bounds;
    const lidWidth=lidRight-lidLeft,lidHeight=lidBottom-lidTop;
    const assembly=document.createElement('div');assembly.id='tool-assembly';assembly.className='tool-assembly';tool.before(assembly);assembly.append(tool);
    function resetShakerPose(){
      shakeX=shakeY=shakeAngle=poseX=poseY=poseAngle=0;
      assembly.style.removeProperty('transform');
    }
    const tray=document.createElement('div');tray.className='hands-tray';tray.setAttribute('aria-label','Utensílios para pegar e arrastar');
    tray.innerHTML=[['ice','Gelo'],['big-ice','Gelão'],['spoon','Bailarina'],['lime','Limão'],['sugar','Açúcar'],['muddler','Macerador'],['strainer','Strainer'],['sieve','Peneira'],['salt','Sal']].map(([id,name])=>`<button class="hand-prop" data-prop="${id}" aria-label="Arrastar ${name.toLowerCase()}" title="${name} · arraste para usar">${propArt(id)}<span>${name}</span></button>`).join('');
    document.querySelector('.bar-panel').append(tray);
    const lid=document.createElement('button');lid.id='lid-object';lid.className='lid-object';lid.setAttribute('aria-label','Pegar tampa da coqueteleira');lid.innerHTML='<img src="assets/realistic/tools/shaker-lid.png" alt="" draggable="false">';$('gesture-zone').append(lid);
    const spoon=document.createElement('button');spoon.id='spoon-object';spoon.className='spoon-object';spoon.setAttribute('aria-label','Mexer com a colher em círculos');spoon.innerHTML='<span class="spoon-visual">'+propArt('spoon')+'</span>';$('gesture-zone').append(spoon);
    const muddler=document.createElement('button');muddler.id='muddler-object';muddler.className='muddler-object';muddler.setAttribute('aria-label','Pressione e levante o macerador');muddler.innerHTML=propArt('muddler');document.querySelector('.glass-station').append(muddler);
    const ring=document.createElement('div');ring.className='stir-orbit';ring.setAttribute('aria-hidden','true');ring.innerHTML='<svg viewBox="0 0 100 100"><circle class="stir-track" cx="50" cy="50" r="48"/><circle class="stir-trace" cx="50" cy="50" r="48" pathLength="100"/><circle class="stir-cursor" cx="98" cy="50" r="4"/></svg>';$('gesture-zone').append(ring);
    const stirGuide=document.createElement('div');stirGuide.className='stir-minigame';stirGuide.innerHTML='<strong>Desenhe círculos no guia</strong><small>Segure a bailarina e complete uma volta</small>';$('gesture-zone').append(stirGuide);
    function orbitGeometry(){
      const r=recipient().getBoundingClientRect();return {cx:r.x+r.width/2,cy:r.top+r.height*.61,radius:clamp(r.width*.34,34,62)};
    }
    function positionOrbit(){
      if(ring.hidden)return;
      const o=orbitGeometry(),p=ring.parentElement.getBoundingClientRect();
      ring.style.setProperty('--orbit-size',o.radius*2+'px');ring.style.setProperty('--orbit-left',o.cx-p.x-o.radius+'px');ring.style.setProperty('--orbit-top',o.cy-p.y-o.radius+'px');
    }
    function positionSpoon(){
      if(spoon.hidden)return;
      const vessel=recipient(),svg=vessel.querySelector('svg.glassware'),liquid=svg?.querySelector('.glass-liquid'),matrix=svg?.getScreenCTM();
      const r=vessel.getBoundingClientRect(),p=spoon.parentElement.getBoundingClientRect();
      const top=Number(liquid?.dataset.top),bottom=Number(liquid?.dataset.bottom);
      const bowl=matrix&&Number.isFinite(top)&&Number.isFinite(bottom)?new DOMPoint(65,top+(bottom-top)*.8).matrixTransform(matrix):{x:r.x+r.width/2,y:r.y+r.height*.8};
      spoon.style.left=(bowl.x-p.x-spoon.offsetWidth/2)+'px';spoon.style.top=(bowl.y-p.y-spoon.offsetHeight*.936)+'px';spoon.style.bottom='auto';
      spoonRadius=clamp(r.width*.1,7,18);
    }
    function sizeLid(element,scale,sideways=false){
      const width=(sideways?lidHeight:lidWidth)*scale;
      const height=(sideways?lidWidth:lidHeight)*scale;
      Object.assign(element.style,{width:width+'px',height:height+'px'});
      const transform=sideways
        ? `translate(${-lidTop*scale}px,${lidRight*scale}px) rotate(-90deg)`
        : `translate(${-lidLeft*scale}px,${-lidTop*scale}px)`;
      Object.assign(element.querySelector('img').style,{
        width:lidArt.width*scale+'px',
        height:lidArt.height*scale+'px',
        transform
      });
      return width;
    }
    function positionLid(){
      if(lid.hidden)return;
      const closed=state().game.vessel('shaker').closed;
      const source=vesselObject('shaker');
      const attached=closed&&source===tool;
      const parent=attached?assembly:shakerBay;
      if(lid.parentElement!==parent)parent.append(lid);
      const w=source.offsetWidth,h=source.offsetHeight;
      const scale=Math.min(w/lidArt.width,h/lidArt.height);
      if(!scale)return;
      lid.querySelector('img').style.visibility=closed?'hidden':'visible';
      if(closed){
        sizeLid(lid,scale);
        const body=BAR_TOOL_ART['shaker-closed'];
        const left=(attached?w:parent.clientWidth)/2+(lidLeft-body.width/2)*scale;
        const top=(attached?0:source.offsetTop)+h-(body.bounds[3]-lidTop)*scale;
        Object.assign(lid.style,{left:left+'px',top:top+'px',bottom:'auto'});
        return;
      }
      const body=BAR_TOOL_ART['shaker-open'];
      const bodyWidth=(body.bounds[2]-body.bounds[0])*scale;
      const width=sizeLid(lid,scale*(shakerBay.clientWidth<95?.86:1),true);
      const left=(shakerBay.clientWidth-bodyWidth)/2-width-4;
      Object.assign(lid.style,{left:left+'px',top:'auto',bottom:'var(--bench-foot)'});
    }
    const stirSize=new ResizeObserver(()=>{positionOrbit();positionSpoon();positionLid();positionStrainers();});
    for(const element of [glass,tool,shakerBay,$('shaker-rest')])stirSize.observe(element);
    function updateStirGuide(){
      const g=state().game;if(stirGuide.hidden)return;
      const sweep=drag?.kind==='stir'?drag.sweep:0;
      ring.style.setProperty('--circle-progress',Math.min(100,sweep/(Math.PI*2)*100).toFixed(1));
      const cursor=ring.querySelector('.stir-cursor');cursor.setAttribute('cx',50+48*Math.cos(spoonAngle+Math.PI/2));cursor.setAttribute('cy',50+48*Math.sin(spoonAngle+Math.PI/2));
      stirGuide.querySelector('strong').textContent=g.ready?'Mistura no ponto!':stirTurns?stirTurns+' '+(stirTurns===1?'volta completa':'voltas completas'):'Desenhe círculos no guia';
      stirGuide.querySelector('small').textContent=g.ready?'Encaixe o coador para servir':ring.dataset.quality==='outside'?'Acompanhe o círculo, sem cruzar o centro':drag?.kind==='stir'?(stirCredit>0?'Bom ritmo! Continue no mesmo sentido':'Complete a volta para misturar'):'Segure a bailarina · qualquer sentido';
    }
    const strainer=document.createElement('div');strainer.className='placed-strainer';strainer.innerHTML=propArt('strainer');strainer.setAttribute('aria-hidden','true');$('gesture-zone').append(strainer);
    const sieve=document.createElement('div');sieve.className='placed-sieve';sieve.innerHTML=propArt('sieve');sieve.setAttribute('aria-hidden','true');document.querySelector('.glass-station').append(sieve);
    function positionStrainers(){
      function seat(part,rim,bowlCenter){
        if(!rim)return;
        const parent=part.parentElement.getBoundingClientRect();
        Object.assign(part.style,{
          left:(rim.x-parent.left-part.offsetWidth/2)+'px',
          top:(rim.y-parent.top-part.offsetHeight*bowlCenter)+'px',
          bottom:'auto',
          transformOrigin:`50% ${bowlCenter*100}%`
        });
      }
      if(!sieve.hidden)seat(sieve,BarGlassware.rimPoint(glass),.23);
      if(strainer.hidden)return;
      const shaker=tool.querySelector('.shaker-body');
      if(!shaker){seat(strainer,BarGlassware.rimPoint(tool),.25);return;}
      const r=shaker.getBoundingClientRect(),art=BAR_TOOL_ART['shaker-open'];
      const scale=Math.min(r.width/art.width,r.height/art.height);
      const rimY=r.top+(r.height-art.height*scale)/2+(art.bounds[1]+12)*scale;
      seat(strainer,{x:r.left+r.width/2,y:rimY},.25);
    }
    const serve=document.createElement('button');serve.id='serve-zone';serve.className='serve-zone';serve.innerHTML='<span>✦</span> Deslize o copo para servir';serve.addEventListener('click',()=>{if(state().game.stage==='finish')hooks.serve();});document.querySelector('.bar-panel').append(serve);
    const accessories=document.createElement('div');accessories.className='bench-accessories';accessories.append(tray,serve);document.querySelector('.bar-panel').append(accessories);
    const hud=document.createElement('div');hud.id='hands-hud';hud.className='hands-hud';hud.innerHTML='<span class="hands-hud-label"></span><strong></strong><div class="hands-meter"><i></i><b></b></div><small></small>';$('bar-scene').append(hud);
    const stream=document.createElement('div');stream.className='hands-pour-stream';stream.hidden=true;document.body.append(stream);
    const status=document.createElement('div');status.className='hands-rhythm';status.setAttribute('aria-live','polite');$('gesture-zone').append(status);
    const bottleRest=document.createElement('button');bottleRest.id='bottle-rest';bottleRest.className='bottle-rest';bottleRest.setAttribute('aria-label','Pegar a garrafa selecionada para dosar');document.querySelector('.jigger-station').append(bottleRest);
    const cleanupTargets=()=>document.querySelectorAll('.drop-target,.drop-ready').forEach(e=>e.classList.remove('drop-target','drop-ready'));
    const center=e=>{const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};};
    const within=(element,x,y,pad=22)=>{if(!element||element.hidden)return false;const r=element.getBoundingClientRect();return r.width>0&&x>=r.left-pad&&x<=r.right+pad&&y>=r.top-pad&&y<=r.bottom+pad;};
    const recipient=()=>state().game.tool==='glass'?glass:tool;
    const vesselObject=type=>type==='glass'?glass:state().game.tool===type&&!$('gesture-zone').hidden?tool:$(type+'-rest');
    const vesselType=element=>element===glass?'glass':element?.dataset.tool;
    const vessels=()=>['glass','shaker','mixing'].map(vesselObject);
    function vesselAt(x,y,pad=20,allowed=['glass','shaker','mixing']){
      return allowed.map(vesselObject).filter(e=>within(e,x,y,pad)).sort((a,b)=>{
        const hitA=within(a,x,y,0)?0:1,hitB=within(b,x,y,0)?0:1,ac=center(a),bc=center(b);
        return hitA-hitB||Math.hypot(ac.x-x,ac.y-y)-Math.hypot(bc.x-x,bc.y-y);
      })[0]||null;
    }
    function markTargets(kind,name) {
      cleanupTargets();
      const targets=kind==='bottle'?(state().game.unit(name||state().selected)==='dash'?vessels():[state().direct?glass:jigger]):kind==='dose'?vessels():kind==='glass-stock'?[glass,tray.querySelector('[data-prop=ice]')]:kind==='chill-glass'?[tray.querySelector('[data-prop=ice]')]:kind==='serve'?[serve]:kind==='strain'?vessels().filter(e=>vesselType(e)!==state().game.tool):kind==='lid'?[vesselObject('shaker')]:kind==='garnish'?[glass]:kind==='ice'||kind==='big-ice'?vessels():['salt','muddler','lime','sugar','sieve'].includes(kind)?[glass]:[vesselObject('mixing'),glass];
      targets.filter(Boolean).forEach(el=>el.classList.add('drop-target'));
    }
    function currentTarget(d,x,y) {
      if(d.kind==='bottle'){if(state().game.unit(d.name)==='dash')return vesselAt(x,y);const target=state().direct?glass:jigger;return within(target,x,y,35)?target:null;}
      if(d.kind==='dose')return vesselAt(x,y);
      if(d.kind==='glass-stock'||d.kind==='chill-glass'){
        const bucket=tray.querySelector('[data-prop=ice]');
        if(within(bucket,x,y,12))return bucket;
        return d.kind==='glass-stock'&&within(glass,x,y,55)?glass:null;
      }
      if(d.kind==='serve')return within(serve,x,y,28)?serve:null;
      if(d.kind==='strain')return vesselAt(x,y,24,['glass','shaker','mixing'].filter(type=>type!==state().game.tool));
      if(d.kind==='lid'){const shaker=vesselObject('shaker');return within(shaker,x,y,28)?shaker:null;}
      if(d.kind==='garnish'||d.kind==='salt'||d.kind==='muddler'||d.kind==='lime'||d.kind==='sugar')return within(glass,x,y,30)?glass:null;
      if(d.kind==='sieve')return within(glass,x,y,32)?glass:null;
      return vesselAt(x,y,18,d.kind==='spoon'?['glass','mixing']:['glass','shaker','mixing']);
    }
    function ghostFor(d) {
      const ghost=document.createElement('div');ghost.className='hand-ghost '+d.kind;
      if(d.kind==='bottle')ghost.innerHTML=hooks.bottleArt(d.name,true);
      else if(d.kind==='garnish'||d.kind==='glass-stock')ghost.innerHTML=d.source.querySelector('svg')?.outerHTML||'';
      else if(d.kind==='lid'){ghost.innerHTML=lid.innerHTML;ghost.querySelector('img').style.visibility='visible';}
      else if(d.kind==='dose')ghost.innerHTML=$('jigger-art').innerHTML;
      else if(d.kind==='serve'||d.kind==='chill-glass')ghost.innerHTML=glass.innerHTML;
      else if(d.kind==='strain')ghost.innerHTML=tool.innerHTML+(strainerPlaced?`<span class="ghost-strainer">${propArt('strainer')}</span>`:'');
      else ghost.innerHTML=propArt(d.kind);
      const prefix='hand-'+(++ghostSerial)+'-',ids=new Map();
      ghost.querySelectorAll('[id]').forEach(e=>{ids.set(e.id,prefix+e.id);e.id=prefix+e.id;});
      ghost.querySelectorAll('*').forEach(e=>{for(const attr of [...e.attributes]){if(attr.name==='id')continue;let value=attr.value.replace(/url\(#([^)]+)\)/g,(all,id)=>ids.has(id)?'url(#'+ids.get(id)+')':all);if((attr.name==='href'||attr.name==='xlink:href')&&ids.has(value.slice(1)))value='#'+ids.get(value.slice(1));if(value!==attr.value)e.setAttribute(attr.name,value);}});
      if(d.kind==='lid')sizeLid(ghost,lid.offsetWidth/(d.wasClosed?lidWidth:lidHeight));
      ghost.setAttribute('aria-hidden','true');document.body.append(ghost);d.ghost=ghost;
      if(d.kind==='bottle'&&d.source===bottleRest){
        const box=ghost.getBoundingClientRect(),height=Math.max(box.height,bottleRest.clientHeight);
        ghost.style.width=box.width*height/box.height+'px';ghost.style.height=height+'px';
        const art=ghost.querySelector('.bottle-sprite');art.style.width='100%';art.style.height='100%';
      }
    }
    function placeGhost(d,x,y) {
      if(!d.ghost)return;
      d.ghost.style.left=x+'px';d.ghost.style.top=y+'px';
      d.ghost.style.setProperty('--grip-angle',d.kind==='dose'&&d.target?'-105deg':d.kind==='strain'&&d.target?'-55deg':d.kind==='lid'?'-15deg':'0deg');
    }
    function beginObjectDrag(d,e) {
      d.moved=true;ghostFor(d);document.body.classList.add('hands-dragging');
      if(['dose','serve','strain','lid','chill-glass'].includes(d.kind))d.source.classList.add('object-in-hand');
      if(d.kind==='lid'&&d.wasClosed){
        d.shakerBody=vesselObject('shaker').querySelector('.shaker-body');
        if(d.shakerBody)d.shakerBody.src='assets/realistic/tools/shaker-open.png';
      }
      if(d.kind==='strain')strainer.classList.add('object-in-hand');
      if(d.kind==='bottle'&&!hooks.selectBottle(d.name)){finishDrag(true);return false;}
      if(d.kind==='bottle')stream.style.setProperty('--stream-color',BarGlassware.fluid({[d.name]:1}).color);
      markTargets(d.kind,d.name);
      placeGhost(d,e.clientX,e.clientY);return true;
    }
    function releaseVisual(d) {
      d.source?.classList.remove('object-in-hand');strainer.classList.remove('object-in-hand');cleanupTargets();document.body.classList.remove('hands-dragging','hands-bottle-pour');stream.hidden=true;
      if(d.shakerBody?.isConnected)d.shakerBody.src='assets/realistic/tools/shaker-closed.png';
      if(d.ghost){d.ghost.remove();d.ghost=null;}
    }
    function springBack(d) {
      if(!d.ghost)return;
      const p=center(d.source),ghost=d.ghost;d.ghost=null;
      if(reduced()){ghost.remove();return;}
      ghost.animate([{left:ghost.style.left,top:ghost.style.top,opacity:1},{left:p.x+'px',top:p.y+'px',opacity:0}],{duration:220,easing:'cubic-bezier(.2,.8,.2,1)'}).finished.then(()=>ghost.remove()).catch(()=>ghost.remove());
    }
    function handleDrop(d) {
      const s=state();
      if(d.kind==='bottle'){hooks.stopPour();if(d.target&&s.game.unit(d.name)==='dash')hooks.dash(d.name,vesselType(d.target));return;}
      if(d.kind==='lid') {hooks.lid(d.moved?vesselType(d.target)==='shaker':!d.wasClosed);return;}
      if(!d.target){springBack(d);return;}
      if(d.kind==='glass-stock'){hooks.glass(d.name,d.target.dataset.prop==='ice');return;}
      if(d.kind==='chill-glass'){hooks.chill();emit(glass,'ice');return;}
      if(d.kind==='garnish'){hooks.garnish(d.name);return;}
      if(d.kind==='dose') {
        if(s.jigger<=0)return;
        const snapshot=s.game;transferring=true;const target=d.target,destination=vesselType(target);
        target.classList.add('receiving-liquid');emit(target,'gold');
        if(d.ghost){const ghost=d.ghost;d.ghost=null;ghost.classList.add('ghost-pouring');setTimeout(()=>ghost.remove(),reduced()?0:260);}
        setTimeout(()=>{transferring=false;target.classList.remove('receiving-liquid');if(state().game===snapshot)hooks.transfer(destination);},reduced()?0:230);return;
      }
      if(d.kind==='ice'||d.kind==='big-ice'){hooks.ice(vesselType(d.target),d.kind==='big-ice');return;}
      if(d.kind==='salt'){hooks.garnish('salt');emit(glass,'salt');return;}
      if(d.kind==='lime'){hooks.lime();emit(glass,'gold');return;}
      if(d.kind==='sugar'){hooks.sugar();emit(glass,'salt');return;}
      if(d.kind==='spoon'){
        if(!hooks.useTool(vesselType(d.target)))return;
        if(hooks.prepareMix(true)){const entering=!spoonPlaced;spoonPlaced=true;sync();if(entering&&!reduced())spoon.querySelector('.spoon-visual').animate([{opacity:0,translate:'0 -28px'},{opacity:1,translate:'0 0'}],{duration:340,easing:'cubic-bezier(.2,.7,.3,1)'});hooks.cue('metal');hooks.feedback('Segure a bailarina e desenhe voltas completas no círculo.');}return;
      }
      if(d.kind==='muddler'){hooks.useTool('glass',true);if(hooks.canMuddle()){muddlerPlaced=true;sync();hooks.cue('wood');hooks.feedback('Pressione o macerador para baixo e levante para repetir.');}return;}
      if(d.kind==='strainer'||d.kind==='sieve'){
        if(d.kind==='strainer')hooks.useTool(vesselType(d.target));
        if(!hooks.prepareStrain())return;
        if(d.kind==='strainer')strainerPlaced=true;else sievePlaced=true;hooks.placedToolsChanged?.();
        sync();hooks.cue('metal');hooks.feedback(d.kind==='strainer'?(state().game.requiredStrainer==='double'&&!sievePlaced?'Strainer encaixado. Leve também a peneira ao copo para a coagem dupla.':'Strainer encaixado. Incline o utensílio sobre o copo.'):(strainerPlaced?'Peneira e strainer prontos. Incline o utensílio sobre o copo.':'Peneira posicionada. Encaixe também o strainer no utensílio.'));return;
      }
      if(d.kind==='strain'){
        const type=strainerPlaced?(sievePlaced?'double':'single'):sievePlaced?'sieve':'none';
        emit(d.target,'gold');if(d.target===glass)hooks.strain(type);else hooks.pourTo(vesselType(d.target),type!=='none');return;
      }
      if(d.kind==='serve'){emit(serve,'gold');hooks.serve();}
    }
    function finishDrag(cancelled=false) {
      if(!drag)return;const d=drag;drag=null;
      if(d.kind==='shake'||d.kind==='stir'||d.kind==='press'){
        if(d.kind==='stir'){stirCredit=0;ring.dataset.quality='idle';updateStirGuide();}
        if(d.kind==='shake'){shakeX=0;shakeY=0;shakeAngle=0;}
        if(d.kind==='press')muddler.style.removeProperty('--press');
      }else {
        if(d.kind==='bottle')hooks.stopPour();
        if(!cancelled&&(d.moved||d.kind==='lid'))handleDrop(d);else springBack(d);
      }
      releaseVisual(d);
      if(d.moved)suppressClickUntil=performance.now()+350;
      try{d.source?.releasePointerCapture(d.id);}catch{}
    }
    function emit(target,type) {
      if(reduced())return;
      const p=center(target);
      for(let i=0;i<7;i++){
        const dot=document.createElement('i');dot.className='bar-particle '+type;dot.style.left=p.x+'px';dot.style.top=(p.y-25)+'px';document.body.append(dot);
        dot.animate([{transform:'translate(0,0)',opacity:.9},{transform:`translate(${(Math.random()-.5)*75}px,${25+Math.random()*50}px) rotate(${Math.random()*90}deg)`,opacity:0}],{duration:450+Math.random()*200,easing:'ease-out'}).finished.then(()=>dot.remove()).catch(()=>dot.remove());
      }
    }
    function startMixGesture(kind,source,e) {
      if(!hooks.prepareMix(kind==='stir'))return null;
      if(!hooks.canMix())return null;
      const o=orbitGeometry();
      return {kind,source,id:e.pointerId,startX:e.clientX,startY:e.clientY,x:e.clientX,y:e.clientY,last:performance.now(),activity:0,moved:false,...o,angle:null,sweep:0,direction:0,turnX:e.clientX,reversals:0,path:0};
    }
    function pointerDown(e) {
      if(e.button!==0||drag||transferring||$('info-dialog').open||$('result-dialog').open||$('audio-dialog').open)return;
      const source=e.target.closest('[data-bottle],[data-glass],[data-garnish],[data-prop],.idle-vessel,#bottle-rest,#lid-object,#spoon-object,#muddler-object,#jigger-touch,#tool-object,#glass-object');
      if(!source)return;const s=state();let d=null;
      if(source===spoon)d=startMixGesture('stir',source,e);
      else if(source===muddler){if(!hooks.canMuddle())return;d={kind:'press',source,id:e.pointerId,startY:e.clientY,pressed:false,moved:false};}
      else if(source===lid)d={kind:'lid',wasClosed:s.game.vessel('shaker').closed,source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};
      else if(source===tool||source.matches('.idle-vessel')){if(s.game.stage==='setup')return;d={kind:'vessel-pending',vessel:vesselType(source),source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};}
      else if(source===jigger){if(s.game.stage!=='measure')return;if(s.jigger<=0){hooks.feedback('Pegue uma garrafa e mantenha-a sobre o dosador.');return;}d={kind:'dose',source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};}
      else if(source===glass){if(s.game.stage==='finish')d={kind:'serve',source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};else if(s.game.glass)d={kind:'chill-glass',source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};else return;}
      else if(source.dataset.bottle||source===bottleRest){if(s.game.stage!=='measure')return;d={kind:'bottle',name:source.dataset.bottle||s.selected,source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};}
      else if(source.dataset.glass){if(s.game.stage!=='setup')return;d={kind:'glass-stock',name:source.dataset.glass,source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};}
      else if(source.dataset.garnish)d={kind:'garnish',name:source.dataset.garnish,source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};
      else if(source.dataset.prop)d={kind:source.dataset.prop,source,id:e.pointerId,startX:e.clientX,startY:e.clientY,moved:false};
      if(!d)return;
      drag=d;
      if(!['bottle','glass-stock','garnish'].includes(d.kind)){e.preventDefault();e.stopImmediatePropagation();}
      try{source.setPointerCapture(e.pointerId);}catch{}
    }
    function pointerMove(e) {
      const d=drag;if(!d||d.id!==e.pointerId)return;
      const now=performance.now();
      if(d.kind==='vessel-pending'){
        if(Math.hypot(e.clientX-d.startX,e.clientY-d.startY)<=8)return;
        hooks.useTool(d.vessel);
        if(d.vessel==='shaker'&&state().game.stage!=='strain'&&!state().game.ready)drag=startMixGesture('shake',tool,{pointerId:d.id,clientX:d.startX,clientY:d.startY});
        else {if(!hooks.prepareStrain()){finishDrag(true);return;}drag={kind:'strain',source:tool,id:d.id,startX:d.startX,startY:d.startY,moved:false};}
        try{tool.setPointerCapture(d.id);}catch{}
        if(drag)pointerMove(e);return;
      }
      if(d.kind==='shake'){
        e.preventDefault();const dx=e.clientX-d.x,dy=e.clientY-d.y,elapsed=Math.max(1,now-d.last),speed=Math.hypot(dx,dy)/elapsed*1000;
        const direction=Math.sign(dx),span=Math.abs(e.clientX-d.turnX);
        if(direction&&direction!==d.direction&&span>=35){d.reversals++;d.turnX=e.clientX;d.direction=direction;}
        if(!d.direction)d.direction=direction;
        d.path+=Math.hypot(dx,dy);d.moved=d.path>12;
        if(speed>75&&speed<4500&&d.path>20)d.activity=now+Math.min(95,elapsed+22);
        shakeX=clamp(e.clientX-d.startX,-150,150);shakeY=clamp(e.clientY-d.startY,-85,65);shakeAngle=clamp(dx/elapsed*8,-26,26);
        status.textContent=d.reversals>=2?'Bom ritmo!':d.moved?'Vai e volta. Sinta o gelo.':'';
        d.x=e.clientX;d.y=e.clientY;d.last=now;return;
      }
      if(d.kind==='stir'){
        e.preventDefault();const angle=Math.atan2(e.clientY-d.cy,e.clientX-d.cx);let delta=d.angle===null?0:angle-d.angle;if(delta>Math.PI)delta-=Math.PI*2;if(delta<-Math.PI)delta+=Math.PI*2;
        const radius=Math.hypot(e.clientX-d.cx,e.clientY-d.cy);
        const onTrack=radius>=d.radius*.5&&radius<=d.radius*1.65;
        if(!onTrack||Math.abs(delta)>.85){d.sweep=0;d.activity=0;stirCredit=0;ring.dataset.quality='outside';}
        else if(Math.abs(delta)>.008){
          const direction=Math.sign(delta);
          if(d.direction&&direction!==d.direction){d.sweep=0;stirCredit=0;d.activity=0;}
          d.direction=direction;d.sweep+=Math.abs(delta);d.moved=true;spoonAngle=angle;
          if(d.sweep>=Math.PI*2){d.sweep-=Math.PI*2;stirTurns++;stirCredit=Math.min(1.25,stirCredit+1.15);hooks.cue('tap');}
          if(stirCredit>0)d.activity=now+85;
          ring.dataset.quality='good';
        }
        updateStirGuide();
        d.angle=angle;d.last=now;return;
      }
      if(d.kind==='press'){
        e.preventDefault();const depth=clamp(e.clientY-d.startY,0,38);muddler.style.setProperty('--press',depth+'px');
        if(depth>=23&&!d.pressed){d.pressed=true;d.moved=true;if(hooks.muddle()){emit(glass,'gold');}}
        else if(depth<=8)d.pressed=false;return;
      }
      if(!d.moved){
        const dx=e.clientX-d.startX,dy=e.clientY-d.startY;
        if(Math.hypot(dx,dy)<9)return;
        // A rolagem horizontal da prateleira continua livre no toque.
        if(e.pointerType==='touch'&&d.source.closest('#stock-shelf')&&Math.abs(dx)>Math.abs(dy)*1.5&&['bottle','glass-stock','garnish'].includes(d.kind)&&Math.abs(dy)<15){finishDrag(true);return;}
        if(!beginObjectDrag(d,e))return;
      }
      e.preventDefault();e.stopImmediatePropagation();
      const previous=d.target;d.target=currentTarget(d,e.clientX,e.clientY);
      document.querySelectorAll('.drop-ready').forEach(el=>el.classList.remove('drop-ready'));d.target?.classList.add('drop-ready');
      placeGhost(d,e.clientX,e.clientY);
      if(d.kind==='bottle'){
        if(d.target&&state().game.unit(d.name)!=='dash'){
          if(!state().pouring)hooks.startPour();
          if(state().pouring){
            const r=d.target.getBoundingClientRect();
            const opening=jigger.querySelector('clipPath ellipse');
            const matrix=opening?.getScreenCTM();
            const rim=state().direct
              ? BarGlassware.rimPoint(glass)?.y??r.top+r.height*.3
              : matrix?new DOMPoint(opening.cx.baseVal.value,opening.cy.baseVal.value).matrixTransform(matrix).y:r.top+r.height*.1;
            if(!d.pourOrigin){
              const photo=d.ghost.querySelector('.bottle-photo').getBoundingClientRect(),ghost=d.ghost.getBoundingClientRect();
              d.ghost.style.setProperty('--pour-origin',clamp((photo.top-ghost.top+photo.height*.08)/ghost.height*100,0,95)+'%');
              d.ghost.style.setProperty('--pour-origin-x',d.ghost.querySelector('.espresso-cup')?'80%':'50%');d.pourOrigin=true;
            }
            d.ghost.classList.add('bottle-pouring');d.ghost.style.left=(r.x+r.width/2)+'px';d.ghost.style.top=(rim-35)+'px';
            document.body.classList.add('hands-bottle-pour');stream.hidden=false;stream.style.left=(r.x+r.width/2)+'px';stream.style.top=(rim-26)+'px';stream.style.height='30px';
          }
        }else {if(state().pouring)hooks.stopPour();d.ghost.classList.remove('bottle-pouring');document.body.classList.remove('hands-bottle-pour');stream.hidden=true;}
      }
      if(d.target&&previous!==d.target)hooks.cue('tap',{volume:.07});
    }
    function keyboard(e) {
      if(e.key==='Escape'&&drag){e.preventDefault();finishDrag(true);return;}
      if(state().blocked)return;
      if(!['Enter',' '].includes(e.key)||e.repeat)return;
      if(e.target===lid){e.preventDefault();hooks.lid(!state().game.closed);}
      if(e.target===muddler){e.preventDefault();hooks.muddle();}
      if(e.target.dataset.prop==='sugar'){e.preventDefault();hooks.sugar();}
    }
    document.addEventListener('pointerdown',pointerDown,true);
    document.addEventListener('pointermove',pointerMove,{capture:true,passive:false});
    document.addEventListener('pointerup',e=>{if(drag&&drag.id===e.pointerId)finishDrag(false);},true);
    document.addEventListener('pointercancel',e=>{if(drag&&drag.id===e.pointerId)finishDrag(true);},true);
    document.addEventListener('click',e=>{if(e.detail&&performance.now()<suppressClickUntil){e.preventDefault();e.stopImmediatePropagation();}},true);
    document.addEventListener('keydown',keyboard,true);
    window.addEventListener('blur',()=>finishDrag(true));document.addEventListener('visibilitychange',()=>{if(document.hidden)finishDrag(true);});
    const hintFor=s=>{
      const g=s.game;
      if(g.stage==='setup')return 'Arraste um copo da cristalaria para o tapete. Copo, coqueteleira e mixing glass recebem as doses diretamente, sem selecionar antes.';
      if(g.stage==='measure'){
        if(g.unit(s.selected)==='dash')return 'Leve o bitter ao recipiente e solte para um dash. Repita se a receita pedir mais.';
        if(s.jigger>0)return 'Pegue o dosador cheio e vire no copo, na coqueteleira ou no mixing glass. Cada recipiente mantém seu próprio conteúdo.';
        if(g.spec.muddle){
          if(!g.amounts['Limão'])return 'Leve o limão ao copo. Depois, coloque 3 bailarinas de açúcar cristal branco e 20 ml de xarope de açúcar.';
          if((g.amounts[BarEngine.SUGAR]||0)<g.spec.sugarTarget)return 'Arraste a bailarina de açúcar ao copo, uma medida por vez · '+(g.amounts[BarEngine.SUGAR]||0)+'/'+g.spec.sugarTarget+'.';
          if(!g.amounts['Xarope simples'])return 'Dose 20 ml de xarope de açúcar e vire no copo, junto do limão e do açúcar cristal.';
          if(g.muddles<6)return 'Macere o limão com o açúcar e o xarope. Pressione e levante seis vezes, ainda sem gelo e sem cachaça.';
          if(!g.glassIce)return 'Maceração pronta. Agora adicione gelo no copo.';
          if(!g.amounts['Cachaça Giuseppe'])return 'Com o gelo no copo, dose e acrescente 50 ml de cachaça.';
          return 'Leve a bailarina ao copo e mexa em círculos para finalizar a caipirinha.';
        }
        if(!g.missing.length)return g.tool==='shaker'?(g.dryPhase?'Encaixe a tampa e balance, ainda sem gelo.':'Leve gelo à coqueteleira, encaixe a tampa e balance.'):'Leve a colher ao recipiente e mexa em círculos.';
        return 'Pegue uma garrafa e leve ao dosador. Mantenha sobre ele para servir a dose; afaste para parar.';
      }
      if(g.stage==='mix'&&g.ready)return g.requiredStrainer==='double'?(g.tool==='shaker'?'Abra a coqueteleira. Encaixe o strainer e leve a peneira ao copo para a coagem dupla.':'O drink passou pela coqueteleira. Encaixe o strainer no mixing glass e a peneira no copo para a coagem dupla.'):'Encaixe o strainer no mixing glass e vire sobre o copo.';
      if(g.stage==='mix')return g.tool==='shaker'?(g.dryPhase?'Tampa encaixada? Pegue pelo corpo e faça vai e volta. Sem gelo nesta primeira batida.':!g.prepIce?'Abra a tampa e leve gelo ao utensílio. Depois encaixe e balance.':'Pegue pelo corpo. Balance de um lado para o outro; solte para pousar.'):'Pegue a colher e faça círculos. O vidro fica firme no balcão.';
      if(g.stage==='strain'){
        if(g.requiredStrainer==='double')return strainerPlaced?(sievePlaced?'Coagem dupla pronta. Incline o utensílio sobre o copo.':'Strainer encaixado. Leve a peneira ao copo para completar a coagem dupla.'):(sievePlaced?'Encaixe o strainer no utensílio. A peneira já está no copo.':'O drink passou pela coqueteleira. Encaixe o strainer no utensílio e leve a peneira ao copo para a coagem dupla.');
        return strainerPlaced?'Incline o mixing glass sobre o copo. O strainer é suficiente.':'Encaixe o strainer no mixing glass para servir.';
      }
      return 'Arraste as guarnições até o copo. Depois deslize o drink até a marca de servir.';
    };
    function sync() {
      const s=state(),g=s.game;
      if(g!==lastGame){finishDrag(true);spoonPlaced=false;muddlerPlaced=false;strainerPlaced=false;sievePlaced=false;stirTurns=stirCredit=0;spoonAngle=spoonPose=spoonMotion=0;ring.dataset.quality='idle';lastGame=g;resetShakerPose();}
      if(g.tool!==lastTool){if(drag&&['shake','stir','press'].includes(drag.kind))finishDrag(true);spoonPlaced=false;strainerPlaced=false;sievePlaced=false;stirTurns=stirCredit=0;spoonAngle=spoonPose=spoonMotion=0;ring.dataset.quality='idle';resetShakerPose();lastTool=g.tool;}
      document.body.classList.add('natural-controls');document.querySelector('.layout').classList.toggle('hands-ready',g.ready&&g.stage==='mix');
      const focus=g.stage==='mix'&&g.ready?'strain':g.stage;
      const shakerClosed=g.vessel('shaker').closed;
      lid.hidden=g.stage==='setup';lid.classList.toggle('lid-closed',shakerClosed);lid.classList.toggle('lid-open',!shakerClosed);lid.title=shakerClosed?'Puxe a tampa para abrir':'Arraste a tampa para encaixar';
      lid.setAttribute('aria-pressed',String(shakerClosed));positionLid();
      spoon.hidden=!spoonPlaced||g.tool==='shaker'||g.stage!=='mix'||g.ready;ring.hidden=spoon.hidden;stirGuide.hidden=ring.hidden;
      const spoonStation=g.tool==='glass'?document.querySelector('.glass-station'):$('gesture-zone');
      for(const part of [spoon,ring,status,stirGuide])if(part.parentElement!==spoonStation)spoonStation.append(part);
      document.querySelector('[data-vessel=mixing]').classList.toggle('stirring-station',!spoon.hidden&&g.tool==='mixing');
      positionOrbit();positionSpoon();updateStirGuide();
      muddler.hidden=!muddlerPlaced||g.stage!=='measure'||g.muddles>=6;
      strainer.hidden=!strainerPlaced||g.stage==='finish';sieve.hidden=!sievePlaced||g.stage==='finish';
      positionStrainers();
      serve.hidden=g.stage!=='finish';bottleRest.hidden=!s.selected||g.stage!=='measure';
      bottleRest.setAttribute('aria-label',s.selected==='Café expresso'?'Pegar a xícara de café para dosar':'Pegar o ingrediente selecionado para dosar');
      if(s.selected&&bottleRest.dataset.name!==s.selected){bottleRest.innerHTML=hooks.bottleArt(s.selected,true);bottleRest.dataset.name=s.selected;}
      const visibleProps={
        ice:['setup','measure','mix','strain'].includes(focus),
        'big-ice':['setup','measure','strain'].includes(focus),
        spoon:['measure','mix'].includes(focus),
        lime:focus==='measure',
        sugar:focus==='measure'&&g.spec.sugarTarget>0,
        muddler:focus==='measure'&&g.muddles<6,
        strainer:focus==='strain',sieve:focus==='strain',
        salt:['setup','measure'].includes(focus)
      };
      tray.classList.toggle('caipirinha-tray',g.spec.sugarTarget>0);
      const sugar=tray.querySelector('[data-prop=sugar]');
      sugar.dataset.count=(g.amounts[BarEngine.SUGAR]||0)+'/'+g.spec.sugarTarget;
      sugar.title='Açúcar cristal branco · uma bailarina por arraste · '+sugar.dataset.count;
      sugar.setAttribute('aria-label','Adicionar uma bailarina de açúcar cristal branco · '+sugar.dataset.count);
      tray.querySelectorAll('[data-prop]').forEach(p=>p.hidden=!visibleProps[p.dataset.prop]);
      tray.hidden=!Object.values(visibleProps).some(Boolean);
      accessories.hidden=tray.hidden&&serve.hidden;
      $('hands-instruction').textContent=hintFor(s);
      if(g.stage==='strain')$('stage-next').textContent=strainerPlaced?(sievePlaced?'Servir com strainer e peneira →':'Servir com strainer →'):sievePlaced?'Servir só com peneira →':'Verter direto, sem coador →';
      $('gesture-hint').textContent=focus==='setup'?'Escolha como vai preparar':focus==='strain'?(g.closed?'Retire a tampa para coar':'Encaixe o coador para servir'):focus==='mix'?(g.tool==='shaker'?'Pegue pelo corpo e balance':'Pegue a colher e faça círculos'):g.tool==='shaker'?(g.closed?'Tampa encaixada':'Pegue a tampa para fechar'):'Adicione as doses. Depois, leve a bailarina.';
      if(g.stage!=='mix')status.textContent='';
      updateHud();
    }
    function updateHud() {
      const s=state(),g=s.game;hud.hidden=!['measure','mix','strain'].includes(g.stage);
      const label=hud.querySelector('.hands-hud-label'),value=hud.querySelector('strong'),fill=hud.querySelector('i'),target=hud.querySelector('b'),note=hud.querySelector('small');
      if(g.stage==='measure'){
        if(g.unit(s.selected)==='dash'){
          const count=g.amounts[s.selected]||0,wanted=g.spec.ingredients.find(i=>i[0]===s.selected)?.[1]||1;
          label.textContent='Direto na mistura';value.textContent=count+' dash';fill.style.width=clamp(count/wanted*100,0,100)+'%';target.hidden=true;note.textContent='Leve a garrafa ao recipiente para um dash';return;
        }
        label.textContent=s.direct?'No copo':'No dosador';value.textContent=hooks.format(s.direct?g.amounts[s.selected]||0:s.jigger)+' ml';
        const capacity=s.direct?g.fillTarget:s.jiggerSize,current=s.direct?g.total:s.jigger;
        const goal=s.direct?capacity:Math.min(s.jiggerSize,s.remaining??s.jiggerSize);
        fill.style.width=clamp(current/capacity*100,0,100)+'%';target.hidden=false;target.style.left=clamp(goal/capacity*100,0,100)+'%';
        fill.classList.toggle('dose-perfect',Math.abs(current-goal)<=2&&current>0);
        note.textContent=s.jigger>0?'Arraste para virar a dose':s.remaining===null?'Escolha a garrafa':s.remaining>0?'Faltam '+hooks.format(s.remaining)+' ml na receita':'Medida adicionada';
      }else{
        const time=g.dryPhase?g.dryTime:g.mixTime;label.textContent=g.ready?'No ponto':g.dryPhase?'Sem gelo':'Em preparo';value.textContent=hooks.format(time)+' / '+g.duration+' s';fill.style.width=clamp(time/g.duration*100,0,100)+'%';target.hidden=true;note.textContent=g.ready?'Encaixe o coador para servir':drag?.kind==='shake'?'Vai e volta. Solte para pousar.':spoonPlaced?'Siga a volta da colher':'O movimento faz o drink';
      }
    }
    function tick(now,dt) {
      const ease=1-Math.exp(-dt*19);poseX+=(shakeX-poseX)*ease;poseY+=(shakeY-poseY)*ease;poseAngle+=(shakeAngle-poseAngle)*ease;
      if(drag?.kind==='shake'||Math.abs(poseX)+Math.abs(poseY)+Math.abs(poseAngle)>.2)assembly.style.transform=`translate(${poseX}px,${poseY}px) rotate(${poseAngle}deg)`;
      else if(!transferring)assembly.style.transform='';
      const s=state(),lowMotion=reduced(),keyboardStir=s.accessibleMix&&s.game.tool!=='shaker';
      const moving=!spoon.hidden&&(keyboardStir||drag?.kind==='stir'&&drag.moved&&now-drag.last<110&&ring.dataset.quality==='good');
      if(keyboardStir)spoonAngle+=dt*4.8;
      let delta=(spoonAngle-spoonPose)%(Math.PI*2);if(delta>Math.PI)delta-=Math.PI*2;if(delta<-Math.PI)delta+=Math.PI*2;
      spoonPose+=delta*(1-Math.exp(-dt*22));spoonMotion+=((moving?(lowMotion ? .24 : 1):0)-spoonMotion)*(1-Math.exp(-dt*15));if(spoonMotion<.002)spoonMotion=0;
      spoon.classList.toggle('spoon-stirring',moving);
      spoon.style.setProperty('--stir-x',(Math.cos(spoonPose)*spoonRadius*spoonMotion).toFixed(2)+'px');spoon.style.setProperty('--stir-y',(Math.sin(spoonPose)*3*spoonMotion).toFixed(2)+'px');spoon.style.setProperty('--stir-angle',(-3+Math.cos(spoonPose+.5)*7*spoonMotion).toFixed(2)+'deg');
      spoon.style.setProperty('--spoon-roll',(1-(1-Math.abs(Math.cos(spoonPose)))*.24*spoonMotion).toFixed(3));spoon.style.setProperty('--spoon-light',lowMotion?'1':(1+(.1+Math.sin(spoonPose)*.13)*spoonMotion).toFixed(3));
      $('gesture-zone').style.setProperty('--swirl-angle',spoonAngle*180/Math.PI+'deg');
      if(now-lastHud>80){updateHud();positionOrbit();positionSpoon();updateStirGuide();lastHud=now;}
      if(drag?.moved&&!['shake','stir','press'].includes(drag.kind)){
        // Rolagem suave ao levar um objeto entre a prateleira e a bancada no celular.
        if(innerWidth<=1000&&drag.ghost){const y=parseFloat(drag.ghost.style.top);if(y>innerHeight-90)scrollBy(0,Math.min(9,(y-innerHeight+90)*.1));else if(y<80)scrollBy(0,-Math.min(9,(80-y)*.1));}
      }
    }
    return {motionElement:assembly,sync,tick,active:now=>!!drag&&['shake','stir'].includes(drag.kind)&&drag.activity>now,
      guidance:()=>({spoonPlaced,muddlerPlaced,strainerPlaced,sievePlaced,dragging:!!drag}),
      strainingType:()=>strainerPlaced?(sievePlaced?'double':'single'):sievePlaced?'sieve':'none',
      mixStep(now,dt){if(!drag||drag.activity<=now)return 0;if(drag.kind==='shake')return dt;if(drag.kind!=='stir')return 0;const step=Math.min(dt,stirCredit);stirCredit-=step;return step;},
      stopMix(){if(drag&&['shake','stir'].includes(drag.kind))finishDrag(true);resetShakerPose();status.textContent='';},
      cancel(){finishDrag(true);},emit};
  }};
})();
