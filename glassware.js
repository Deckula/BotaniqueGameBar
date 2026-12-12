/* Vidro, gelo e líquidos desenhados em camadas. As capacidades e regras ficam no engine. */
(() => {
  'use strict';
  const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
  let serial=0;
  const shapes={
    coupe:{shape:'M21 53Q23 99 65 101Q107 99 109 53Z',top:53,bottom:99,left:21,right:109,stem:true},
    balloon:{shape:'M35 27Q15 74 32 99Q65 126 98 99Q115 74 95 27Z',top:27,bottom:110,left:35,right:95,stem:true},
    aperol:{shape:'M35 27Q15 74 32 99Q65 126 98 99Q115 74 95 27Z',top:27,bottom:110,left:35,right:95,stem:true},
    high:{shape:'M36 24H94L90 157Q65 165 40 157Z',top:24,bottom:157,left:36,right:94},
    low:{shape:'M26 71H104L99 154Q65 165 31 154Z',top:71,bottom:157,left:26,right:104},
    mug:{shape:'M26 71H104L99 154Q65 165 31 154Z',top:71,bottom:157,left:26,right:104}
  };
  shapes.mixing={shape:'M36 24H94L90 157Q65 165 40 157Z',top:24,bottom:157,left:36,right:94};
  const raster=window.BAR_RASTER;
  for(const [name,art] of Object.entries(raster?.glasses||{}))Object.assign(shapes[name],art);
  const profiles=[
    [/cranberry/i,'#b12854',2.6,.77], [/cafe|café|expresso/i,'#32170e',1.8,.95],
    [/concentrado de manga/i,'#e8ac3e',1,.93], [/vermouth/i,'#b34124',1.25,.82],
    [/whisky|licor 43/i,'#b77d2e',1.15,.55], [/tangerina/i,'#ed9c30',1.4,.85],
    [/melao|melão/i,'#a4c45b',1.2,.7], [/limao|limão|limone/i,'#e1e4b1',.8,.58],
    [/gengibre/i,'#d1ba76',1,.65], [/bitter/i,'#8c3620',2.5,.85],
    [/rum verve/i,'#bf8a42',.8,.45], [/albumina/i,'#f2ebd7',.7,.48]
  ];
  const norm=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const contentName=name=>norm(name).replace(/^(?:pre-batch|preshh)\s*[—–-]\s*/,'').trim();
  const houseProfiles=new Map((window.BAR_LIQUID_PROFILES||[]).flatMap(p=>[p.name,...(p.aliases||[])].map(name=>[contentName(name),p])));
  function profile(name){
    const house=houseProfiles.get(contentName(name));
    if(house)return {...house,density:1};
    const fallback=profiles.find(([test])=>test.test(norm(name)))||[null,'#edf1df',.25,.08];
    return {name,color:fallback[1],density:fallback[2],opacity:fallback[3]};
  }
  function fluid(amounts={}){
    let total=0,opacity=0,absorption=[0,0,0];
    for(const [name,amount] of Object.entries(amounts)){
      if(!(amount>0))continue;
      const p=profile(name),color=p.color.slice(1).match(/../g).map(x=>parseInt(x,16)),weight=amount;
      total+=weight;opacity+=p.opacity*weight;
      color.forEach((v,i)=>absorption[i]+=-Math.log(Math.max(10,v)/255)*p.density*weight);
    }
    const rgb=absorption.map(v=>Math.round(255*Math.exp(-v/(total||1))));
    return {color:`rgb(${rgb.join(',')})`,deep:`rgb(${rgb.map(v=>Math.round(v*.54)).join(',')})`,light:`rgb(${rgb.map(v=>Math.round(v+(255-v)*.37)).join(',')})`,opacity:total?clamp(opacity/total+.07,.12,.96):0,carbonated:Object.keys(amounts).some(n=>/tonica|agua com gas/.test(norm(n))&&amounts[n]>0)};
  }
  function radius(type,t){
    const g=shapes[type]||shapes.low,r=(g.right-g.left)/2;
    if(type==='coupe')return r*Math.sqrt(Math.max(.012,1-t*t));
    if(type==='balloon'||type==='aperol')return r+13*Math.sin(Math.PI*t)-(r-4)*t*t*t;
    return r-2*t;
  }
  function level(type,ratio){
    const shape=shapes[type]||shapes.low,steps=80,weights=[];let volume=0;
    for(let i=0;i<steps;i++){const w=radius(type,(i+.5)/steps)**2;weights.push(w);volume+=w;}
    let filled=0,t=1;
    for(let i=steps-1;i>=0;i--){if(filled+weights[i]>=volume*ratio){t=(i+1-(volume*ratio-filled)/weights[i])/steps;break;}filled+=weights[i];}
    return shape.top+(shape.bottom-shape.top)*t;
  }
  function image(asset,box,classes='',registration=null,stretch=false){
    if(!asset)return '';
    const [bx,by,br,bb]=(registration||asset).bounds,w=br-bx,h=bb-by;
    const sx=stretch?box.width/w:Math.min(box.width/w,box.height/h),sy=stretch?box.height/h:sx;
    const x=box.x+(box.width-w*sx)/2-bx*sx,y=box.y+(box.height-h*sy)/2-by*sy;
    return `<image class="${classes}" data-png-asset="${asset.file}" href="${new URL(asset.file,raster.base).href}" x="${x}" y="${y}" width="${asset.width*sx}" height="${asset.height*sy}" preserveAspectRatio="none"/>`;
  }
  function cube(id,large=false,index=0){
    return image(large?raster.ice.large:raster.ice[index%2?'cube-b':'cube-a'],{x:0,y:0,width:35,height:37},'ice-cube raster-ice');
  }
  function iceLayout(type,large){
    const s=shapes[type]||shapes.low;
    if(large){const size=Math.min((s.right-s.left)*.76,(s.bottom-s.top)*.82);return [{x:65-size/2,y:s.bottom-size*1.03,size,angle:-5}];}
    const layouts={
      low:[[35,130,27,-20],[65,129,26,17],[45,109,28,13],[72,105,25,-24],[29,91,24,-17],[56,85,26,23]],
      high:[[42,132,23,-18],[65,130,23,22],[40,108,24,16],[66,106,23,-24],[43,84,24,-21],[65,84,24,19],[42,59,24,21],[66,59,23,-17]],
      coupe:[[36,71,20,-16],[56,77,21,8],[75,66,20,-11],[54,60,20,13]],
      balloon:[[43,87,25,-20],[67,85,25,23],[31,64,25,17],[56,62,27,-23],[79,65,24,27],[35,41,25,-18],[59,38,26,24],[79,39,22,-22],[50,23,24,19]]
    };
    const original={low:[26,104,71,157],mug:[26,104,71,157],high:[36,94,24,157],mixing:[36,94,24,157],coupe:[21,109,53,99],balloon:[35,95,27,110],aperol:[35,95,27,110]}[type]||[26,104,71,157];
    const sx=(s.right-s.left)/(original[1]-original[0]),sy=(s.bottom-s.top)/(original[3]-original[2]);
    return (layouts[type==='mug'?'low':type==='aperol'?'balloon':type==='mixing'?'high':type]||layouts.low).map(([x,y,size,angle])=>({x:s.left+(x-original[0])*sx,y:s.top+(y-original[2])*sy,size:size*Math.min(sx,sy),angle}));
  }
  function icePack(id,type,large){return `<g class="ice-pack" data-ice-mode="${large?'large':'cubes'}">${iceLayout(type,large).map((p,i)=>`<g class="ice-fall" data-ice-index="${i}"><g class="ice-piece" transform="translate(${p.x} ${p.y}) rotate(${p.angle} ${p.size/2} ${p.size/2}) scale(${p.size/35})">${cube(id,large,i)}</g></g>`).join('')}</g>`;}
  function limePack(type,amounts,muddles,ice,front){
    const units=Number(amounts['Limão'])||0;if(units<=0)return '';
    const s=shapes[type]||shapes.low,w=s.right-s.left,h=s.bottom-s.top,squash=clamp(muddles/6,0,1),count=Math.min(12,Math.max(1,Math.round(units*6)));
    const poses=[[.24,.78,-28],[.7,.75,26],[.47,.59,-3],[.28,.86,18],[.72,.85,-22],[.51,ice ? .48 : .71,14]];
    const pieces=Array.from({length:count},(_,i)=>{
      if((i%6>=3)!==front)return '';
      const [px,py,angle]=poses[i%6],size=Math.min(29,w*.38)*(1-squash*.1),height=size*.6*(1-squash*.25);
      const cx=s.left+w*px+(i>=6?3:0)+(i%2?1:-1)*squash*1.5,cy=s.top+h*py+squash*2-(i>=6?8:0);
      return `<g class="lime-piece" data-lime-piece="${i}" transform="translate(${cx} ${cy}) rotate(${angle+(i%2?12:-12)*squash}) scale(${i%2?-1:1} 1)"><g class="lime-texture">${image(raster.garnishes['lime-wedge'],{x:-size/2,y:-height/2,width:size,height},'ingredient-lime-png',null,true)}</g></g>`;
    }).join('');
    return `<g class="lime-pack" data-lime-layer="${front?'front':'back'}" data-muddled="${squash>0}">${pieces}</g>`;
  }
  function render(type='low',options={},decorate=()=> ''){
    const {id='glassware'+serial++,filled=false,total=0,capacity=240,ice=false,large=false,chilled=false,amounts={},muddles=0,material=true,onBench=false}=options;
    const g=shapes[type]||shapes.low,{shape,top,bottom,left,right,stem}=g;
    const ratio=filled&&total>0?clamp((total+(ice?(large?65:capacity*.32):0))/capacity,0,.9):0;
    const fillY=level(type,ratio),rim=`M${left} ${top}Q65 ${top+6} ${right} ${top}`,f=fluid(amounts);
    const box=g.frame?{x:g.frame[0],y:g.frame[1],width:g.frame[2],height:g.frame[3]}:null;
    const back=material&&g.back?image(g.back,box,'glass-png glass-png-back'):'';
    const front=material&&g.front?image(g.front,box,'glass-png glass-png-front',g.back):'';
    let base=169;
    if(onBench&&box&&g.back){
      const [x,y,right,bottom]=g.back.bounds;
      const height=Math.min(box.height,box.width*(bottom-y)/(right-x));
      base=box.y+(box.height+height)/2;
    }
    const viewport=onBench?`viewBox="0 ${base-180} 130 180" preserveAspectRatio="xMidYMax meet"`:'viewBox="0 0 130 180"';
    const bubbles=Array.from({length:14},(_,i)=>`<circle class="fluid-bubble" cx="${left+4+i*19%(right-left-8)}" cy="${bottom-7-i*17%(bottom-top-9)}" r="${.35+i%3*.19}" style="--bubble-delay:-${i*.53}s;--bubble-time:${2.2+i%4*.45}s"/>`).join('');
    const dew=chilled?`<g class="glass-condensation" clip-path="url(#${id}clip)" fill="#ddf7ed" fill-opacity=".3" stroke="#f3fff4" stroke-opacity=".2" stroke-width=".25">${Array.from({length:17},(_,i)=>{const y=top+5+i*13%(bottom-top-8),t=(y-top)/(bottom-top),x=65+(i%2?1:-1)*radius(type,t)*(.62+i%3*.09);return `<ellipse cx="${x}" cy="${y}" rx="${.45+i%3*.18}" ry="${.8+i%3*.25}"/>`;}).join('')}</g>`:'';
    return `<svg ${viewport} aria-hidden="true" class="glassware raster-glass${chilled?' glass-chilled':''}${ratio&&f.carbonated?' has-carbonation':''}" data-glass-type="${type}" data-glass-id="${id}" data-muddles="${muddles}" data-lime-state="${[amounts['Limão']||0,muddles,ice].join('/')}" style="--fluid-color:${f.color};--fluid-light:${f.light};--fluid-deep:${f.deep};--fill-y:${fillY}px;--liquid-opacity:${ratio?f.opacity:0};--bubble-opacity:${ratio&&f.carbonated?1:0}"><defs><clipPath id="${id}clip"><path d="${shape}"/></clipPath><clipPath id="${id}-underwater"><rect class="underwater-mask" x="10" y="${fillY}" width="110" height="180"/></clipPath><linearGradient id="${id}-liquid" x1="0" y1="0" x2=".38" y2="1"><stop class="fluid-stop light" stop-color="${f.light}"/><stop class="fluid-stop color" offset=".22" stop-color="${f.color}"/><stop class="fluid-stop deep" offset="1" stop-color="${f.deep}"/></linearGradient></defs><ellipse class="glass-contact-shadow" cx="65" cy="${base}" rx="${stem?27:33}" ry="3" fill="#000" opacity=".25"/>${back}<g class="glass-interior" clip-path="url(#${id}clip)"><g class="fluid-motion"><rect class="glass-liquid" data-top="${top}" data-bottom="${bottom}" x="12" y="${fillY}" width="110" height="${bottom-fillY+7}" fill="url(#${id}-liquid)"/><ellipse class="glass-liquid-surface" cx="65" cy="${fillY}" rx="${radius(type,(fillY-top)/(bottom-top))}" ry="2.5" fill="${f.light}"/><g class="fluid-ripples" transform="translate(65 ${fillY})"><ellipse rx="12" ry="2.2"/><ellipse rx="22" ry="3.3"/></g></g><g class="ingredient-back">${limePack(type,amounts,muddles,ice,false)}</g>${ice?icePack(id,type,large):''}<g class="ingredient-front">${limePack(type,amounts,muddles,ice,true)}</g><g class="fluid-refraction" clip-path="url(#${id}-underwater)"><rect class="ice-submersion" x="12" y="${top}" width="110" height="180"/><g class="carbonation" fill="#f5fff0" fill-opacity=".6">${bubbles}</g></g></g>${front}${dew}${decorate({id,type,top,bottom,left,right,rim,shape,fillY})}</svg>`;
  }
  function garnishIcon(name){
    const asset=raster.garnishes[name],flat=name.includes('foam')||name==='salt'||name==='bitter-drop';
    return `<svg viewBox="0 0 90 90" aria-hidden="true" class="garnish-drawing raster-garnish">${image(asset,{x:8,y:flat?29:8,width:74,height:flat?32:74},'garnish-png')}</svg>`;
  }
  function garnishes({id,type,top,bottom,left,right,shape,fillY,garnishes:list=[]}){
    const surface=Math.max(top+3,Math.min(bottom-7,fillY)),order=name=>name.includes('foam')?0:name==='cherry'?1:name==='bitter-drop'?3:2;
    return [...list].sort((a,b)=>order(a)-order(b)).map(name=>{
      let box;
      if(name==='orange'||name==='lemon')box={x:right-20,y:top-13,width:30,height:31};
      else if(name==='lime-wedge')box={x:left-9,y:top-9,width:32,height:27};
      else if(name==='leaf')box={x:left-3,y:top-28,width:31,height:40};
      else if(name.includes('peel'))box={x:right-48,y:top-10,width:44,height:30};
      else if(name==='cherry')box={x:50,y:surface-22,width:30,height:31};
      else if(name==='strawberry')box={x:right-19,y:top-10,width:30,height:37};
      else if(name==='salt')box={x:left-2,y:top-3,width:right-left+4,height:9};
      else if(name==='bitter-drop')box={x:53,y:surface-4,width:24,height:11};
      else if(name==='orange-aroma')box={x:left+1,y:top-13,width:29,height:23};
      else if(name.includes('foam')){
        const span=radius(type,(surface-top)/(bottom-top))*2;
        box={x:65-span/2,y:surface-9,width:span,height:17};
      }
      if(!box)return '';
      const art=image(raster.garnishes[name],box,'garnish-png',null,name.includes('foam')||name==='salt');
      const group=`<g class="glass-garnish" data-glass-garnish="${name}">${art}</g>`;
      if(!name.includes('foam'))return group;
      return `<g clip-path="url(#${id}-foam)"><defs><clipPath id="${id}-foam"><path d="${shape}"/><rect x="${left-3}" y="${top-20}" width="${right-left+6}" height="20"/></clipPath></defs>${group}</g>`;
    }).join('');
  }
  function update(root,options){
    const svg=root.matches?.('svg.glassware')?root:root.querySelector('svg.glassware');if(!svg)return;
    const {total=0,capacity=240,ice=false,large=false,amounts={},muddles=Number(svg.dataset.muddles)||0}=options,type=svg.dataset.glassType,g=shapes[type]||shapes.low;
    const ratio=total>0?clamp((total+(ice?(large?65:capacity*.32):0))/capacity,0,.9):0,y=level(type,ratio),f=fluid(amounts);
    svg.style.setProperty('--fill-y',y+'px');svg.style.setProperty('--liquid-opacity',ratio?f.opacity:0);svg.style.setProperty('--bubble-opacity',ratio&&f.carbonated?1:0);svg.classList.toggle('has-carbonation',!!(ratio&&f.carbonated));
    for(const key of ['color','light','deep']){svg.style.setProperty('--fluid-'+key,f[key]);svg.querySelector('.fluid-stop.'+key)?.setAttribute('stop-color',f[key]);}
    const liquid=svg.querySelector('.glass-liquid');liquid.setAttribute('y',y);liquid.setAttribute('height',g.bottom-y+7);
    const surface=svg.querySelector('.glass-liquid-surface');surface.setAttribute('cy',y);surface.setAttribute('rx',radius(type,(y-g.top)/(g.bottom-g.top)));surface.setAttribute('fill',f.light);
    svg.querySelector('.fluid-ripples').setAttribute('transform',`translate(65 ${y})`);svg.querySelector('.underwater-mask').setAttribute('y',y);
    const limeState=[amounts['Limão']||0,muddles,ice].join('/');
    if(svg.dataset.limeState!==limeState){
      svg.querySelector('.ingredient-back').innerHTML=limePack(type,amounts,muddles,ice,false);
      svg.querySelector('.ingredient-front').innerHTML=limePack(type,amounts,muddles,ice,true);
      svg.dataset.limeState=limeState;svg.dataset.muddles=muddles;
    }
  }
  const motion=new WeakMap();
  function tick(root,now,{pouring=false,stirring=false}={}){
    const svg=root.querySelector('svg.glassware');if(!svg)return;
    const target=pouring?Math.sin(now/110)*1.5:stirring?Math.sin(now/140)*2:0,current=motion.get(svg)||0,next=current+(target-current)*.13;
    if(Math.abs(next)>.01||Math.abs(current)>.01){svg.style.setProperty('--surface-tilt',next.toFixed(3)+'deg');svg.style.setProperty('--ice-rock',(next*.6).toFixed(3)+'deg');}motion.set(svg,next);
    svg.classList.toggle('fluid-active',pouring||stirring);
  }
  function react(root,{ice=false,large=false,lime=false,muddle=false}={}){
    const svg=root.querySelector('svg.glassware');
    if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    svg?.querySelectorAll('.fluid-ripples ellipse').forEach((ring,i)=>ring.animate([{opacity:0,transform:'scale(.25)'},{opacity:.6,offset:.2},{opacity:0,transform:'scale(1.8)'}],{duration:750,delay:i*90}));
    if(lime||muddle)svg?.querySelectorAll('.lime-texture').forEach((piece,i)=>piece.animate(lime?[{transform:'translateY(-32px)',opacity:0},{transform:'translateY(0)',opacity:1}]:[{transform:'translateY(2px) scale(1.08,.82)'},{transform:'translateY(0) scale(1,1)'}],{duration:lime?320:190,delay:lime?i*24:0,easing:'ease-out'}));
    if(!ice)return;
    const pieces=svg?.querySelectorAll('.ice-fall')||[];
    pieces.forEach((piece,i)=>piece.animate([{transform:'translateY(-27px)',opacity:0},{transform:'translateY(3px)',opacity:.95,offset:.7},{transform:'translateY(0)',opacity:1}],{duration:460,delay:i*43,fill:'backwards',easing:'cubic-bezier(.3,.05,.7,1)'}));
    const matrix=svg?.getScreenCTM(),rect=root.getBoundingClientRect();
    const rim=matrix&&svg.closest('.real-mixing')
      ? new DOMPoint(65,46).matrixTransform(matrix)
      : rimPoint(root)||{x:rect.x+rect.width/2,y:rect.y+rect.height*.4};
    const unit=matrix?Math.hypot(matrix.a,matrix.b):rect.width/130;
    const count=large?1:pieces.length?Math.min(6,pieces.length):6;
    window.BarParticles?.ice(root,rim,large);
    for(let i=0;i<count;i++){
      const id='falling-ice'+serial++,flight=document.createElement('div'),size=(large?43:19)*unit;
      flight.className='ice-flight';flight.innerHTML=`<svg viewBox="0 0 35 37"><defs></defs>${cube(id,large,i)}</svg>`;
      flight.style.cssText=`left:${rim.x-size/2+(i%3-1)*size*.55}px;top:${rim.y-size}px;width:${size}px;height:${size}px`;
      document.body.append(flight);const dispose=setTimeout(()=>flight.remove(),1200+i*43);const done=()=>{clearTimeout(dispose);flight.remove();};flight.animate([{transform:`translate(${(i%2?1:-1)*size*.5}px,-${size*1.8}px) rotate(${-25+i*13}deg)`,opacity:0},{opacity:1,offset:.2},{transform:`translate(0,${size*.4}px) rotate(${i*17}deg)`,opacity:0}],{duration:390,delay:i*43,fill:'both',easing:'cubic-bezier(.45,0,.85,.6)'}).finished.then(done,done);
    }
  }
  function iceAsset(large=false){
    if(large)return `<svg viewBox="0 0 90 100" aria-hidden="true">${image(raster.ice.large,{x:14,y:17,width:63,height:65},'ice-cube raster-ice')}</svg>`;
    const scoop=window.BAR_UTENSILS?.['ice-scoop'];
    if(scoop){const [x,y,right,bottom]=scoop.bounds;return `<svg viewBox="0 0 90 100" aria-hidden="true" class="utensil-art"><svg x="25" y="2" width="45" height="96" viewBox="${x} ${y} ${right-x} ${bottom-y}"><image href="assets/utensils/${scoop.file}" width="${scoop.width}" height="${scoop.height}"/></svg>${[[29,49,-13],[46,45,17],[37,64,-9],[48,65,12]].map(([cx,cy,a],i)=>`<g transform="translate(${cx} ${cy}) rotate(${a} 11 11) scale(.58)">${cube('scoop'+serial++,false,i)}</g>`).join('')}</svg>`;}
    return `<svg viewBox="0 0 90 100" aria-hidden="true"><defs><linearGradient id="scoop-${serial}"><stop stop-color="#60685e"/><stop offset=".4" stop-color="#e5dfc8"/><stop offset="1" stop-color="#9bafa0"/></linearGradient></defs><path d="M20 43Q43 20 70 38L73 63Q58 78 29 69Z" fill="url(#scoop-${serial})"/><path d="M65 65L83 91" stroke="#acb7a4" stroke-width="5"/>${[[22,24,-13],[43,18,17],[36,38,-9],[55,34,12]].map(([x,y,a],i)=>`<g transform="translate(${x} ${y}) rotate(${a} 11 11) scale(.68)">${cube('scoop'+serial,false,i)}</g>`).join('')}<path d="M22 46Q38 64 71 46L70 59Q52 73 29 62Z" fill="url(#scoop-${serial++})" fill-opacity=".8" stroke="#edf4de" stroke-opacity=".45"/></svg>`;
  }
  function rimPoint(root){
    const svg=root.querySelector('svg.glassware'),matrix=svg?.getScreenCTM();
    if(matrix)return new DOMPoint(65,shapes[svg.dataset.glassType].top).matrixTransform(matrix);
    const shaker=root.querySelector('.shaker-body');
    if(!shaker)return null;
    const art=BAR_TOOL_ART[shaker.src.endsWith('/shaker-closed.png')?'shaker-closed':'shaker-open'];
    const r=shaker.getBoundingClientRect(),scale=Math.min(r.width/art.width,r.height/art.height);
    return {x:r.left+r.width/2,y:r.top+(r.height-art.height*scale)/2+art.bounds[1]*scale};
  }
  window.BarGlassware={render,update,tick,react,iceAsset,fluid,profile,garnishes,garnishIcon,rimPoint};
})();
