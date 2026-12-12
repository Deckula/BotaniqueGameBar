/* Regras do jogo. As receitas originais são preservadas em recipes.js. */
(() => {
  'use strict';
  const norm = text => String(text).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const SUGAR='Açúcar cristal branco';
  const citrusAlternatives={'Suco de limão':'Limone','Limone':'Suco de limão'};
  const unitLabel=(unit,amount)=>unit==='bailarina'&&amount!==1?'bailarinas':unit;
  const GLASSES = [
    {id:'low', name:'Baixo liso', capacity:240}, {id:'coupe', name:'Taça coupe', capacity:180},
    {id:'high', name:'Longo liso', capacity:330}, {id:'balloon', name:'Taça bojuda', capacity:420},
    {id:'aperol', name:'Taça Aperol', capacity:450}, {id:'mug', name:'Caneca Verve', capacity:300}
  ];
  const GARNISHES = [
    ['orange-peel','Casca de laranja'],['lemon','Limão desidratado'],['cherry','Cereja amarena'],
    ['orange','Fatia de laranja'],['ginger-foam','Espuma de gengibre'],['salt','Meia borda de sal'],
    ['bitter-drop','Gota de bitter'],['lime-wedge','Gomo de limão'],['leaf','Folha de limão'],
    ['orange-aroma','Aroma de casca de laranja'],['sicilian-peel','Casca de limão siciliano'],
    ['strawberry','Morango'],['berry-foam','Espuma de frutas vermelhas']
  ].map(([id,name]) => ({id,name}));
  function spec(recipe) {
    const text=norm(recipe.prep), name=norm(recipe.name);
    const method=/coqueteleira/.test(text)?'shaker':/mixing|mixin/.test(text)?'mixing':'glass';
    const dry=method==='shaker'&&/sem gelo/.test(text), muddle=/macere/.test(text);
    const glass=/caneca/.test(norm(recipe.cup))?'mug':/coupe/.test(norm(recipe.cup))?'coupe':/aperol/.test(norm(recipe.cup))?'aperol':/bojuda/.test(norm(recipe.cup))?'balloon':/longo/.test(norm(recipe.cup))?'high':'low';
    let garnish=[];
    if(name==='old fashioned') garnish=['orange-peel','cherry'];
    else if(name==='moscow mule') garnish=['ginger-foam','lemon'];
    else if(name==='mar-intimo') garnish=['bitter-drop','orange-aroma'];
    else {
      const g=norm(recipe.garnish);
      if(/borda de sal/.test(g)) garnish.push('salt');
      if(/casca de laranja/.test(g)) garnish.push('orange-peel');
      if(/casca de limao siciliano/.test(g)) garnish.push('sicilian-peel');
      if(/cereja/.test(g)) garnish.push('cherry');
      if(/fatia de laranja/.test(g)) garnish.push('orange');
      if(/gomo de limao/.test(g)) garnish.push('lime-wedge');
      if(/folha de limao/.test(g)) garnish.push('leaf');
      if(/gota de bitter/.test(g)) garnish.push('bitter-drop');
      if(/morango/.test(g)) garnish.push('strawberry');
      if(/espuma f.v./.test(g)) garnish.push('berry-foam');
      if(g==='limao') garnish.push('lemon');
    }
    const chill=/previamente gelada/.test(text), servingIce=/copo com gelo|gelo no copo|gelo na taca|gelo na caneca/.test(text)||muddle;
    const largeIce=recipe.ing.some(i=>/gelo/.test(norm(i[0])));
    const lightStir=method==='glass'&&/mexa/.test(text);
    const batchName=name=>/^(pre-batch|preshh)/.test(norm(name));
    const fillBatch=method==='glass'&&recipe.ing.some(i=>batchName(i[0]))&&(/preshh/.test(text)&&/respeitando o limite|deixando um dedo/.test(text)||recipe.ing.some(i=>batchName(i[0])&&i[1]===null));
    const ingredients=recipe.ing.filter(i=>!/^gelo/.test(norm(i[0]))).map(i=>fillBatch&&/^(pre-batch|preshh)/.test(norm(i[0]))?[i[0],null,'','Completar no copo']:i.slice());
    return {method,dry,muddle,glass,garnish,chill,servingIce,largeIce,fillBatch,sugarTarget:ingredients.find(i=>i[0]===SUGAR)?.[1]||0,doubleStrain:method==='shaker',
      seconds:dry?8:method==='shaker'?12:method==='mixing'?Number(text.match(/mexa por (\d+)/)?.[1]||15):lightStir?3:0,
      lightStir,ingredients};
  }
  class DrinkGame {
    constructor(recipe) {
      this.recipe=recipe; this.spec=spec(recipe); this.stage='setup'; this.glass=null; this.tool=this.spec.method==='glass'?'glass':'shaker';
      this.amounts={}; this.garnishes=[]; this.glassIce=false; this.largeIce=false; this.chilled=false;
      this.prepIce=false; this.closed=false; this.mixTime=0; this.dryTime=0; this.muddles=0;this.stirDuration=0;
      this.strainer=null; this.usedShaker=false; this.spilled=0; this.rimBefore=false; this.prepIceBeforeMix=false;
      this.mistakes=new Set();
      this.served=false;
      this.vessels=Object.fromEntries(['glass','shaker','mixing'].map(type=>[type,{amounts:{},prepIce:false,closed:false,mixTime:0,dryTime:0,stirDuration:0,strainer:null,usedShaker:false,muddles:0,stage:'measure'}]));
    }
    get total() { return Object.entries(this.amounts).reduce((sum,[name,q])=>sum+(this.unit(name)==='ml'?q:0),0); }
    unit(name) { return this.recipe.ing.find(i=>i[0]===name)?.[2]||(name===SUGAR?'bailarina':norm(name)==='limao'?'unidade':/bitter/i.test(name)?'dash':'ml'); }
    get duration() { return this.spec.seconds||(this.tool==='shaker'?12:this.tool==='mixing'?15:this.stirDuration); }
    get requiredStrainer() { return this.usedShaker||this.tool==='shaker'?'double':this.tool==='mixing'?'single':null; }
    preparation(){return Object.fromEntries(['amounts','prepIce','closed','mixTime','dryTime','stirDuration','strainer','usedShaker','muddles','stage'].map(key=>[key,this[key]]));}
    vessel(type){
      if(type==='glass'&&this.served)return {...this.vessels.glass,amounts:this.amounts};
      return !this.served&&type===this.tool?this.preparation():this.vessels[type];
    }
    vesselTotal(type){return Object.entries(this.vessel(type).amounts).reduce((sum,[name,q])=>sum+(this.unit(name)==='ml'?q:0),0);}
    selectTool(type) {
      if(!['shaker','mixing','glass'].includes(type))return false;
      if(type===this.tool&&!this.served)return true;
      const setup=this.stage==='setup';
      if(!this.served)this.vessels[this.tool]={...this.preparation(),stage:setup?'measure':this.stage};
      this.tool=type;this.served=false;Object.assign(this,this.vessels[type]);
      if(setup)this.stage='setup';
      return true;
    }
    pourInto(type,{retainIce=false}={}){
      if(!this.vessels[type]||type===this.tool||this.served)return false;
      const sourceType=this.tool,source=this.preparation(),target=this.vessel(type);
      for(const [name,q]of Object.entries(source.amounts))target.amounts[name]=(target.amounts[name]||0)+q;
      target.usedShaker=target.usedShaker||source.usedShaker||sourceType==='shaker'&&Object.keys(source.amounts).length>0;
      if(!retainIce&&source.prepIce){if(type==='glass')this.glassIce=true;else target.prepIce=true;}
      Object.assign(target,{stage:'measure',mixTime:0,dryTime:0,strainer:null});
      Object.assign(this,{amounts:{},prepIce:retainIce&&source.prepIce,mixTime:0,dryTime:0,stirDuration:0,strainer:null,usedShaker:false,muddles:0,stage:'measure'});
      this.vessels[sourceType]=this.preparation();this.vessels[type]=target;this.selectTool(type);return true;
    }
    note(mistake) { this.mistakes.add(mistake); }
    addPrepIce() { if(this.dryPhase)this.note('dry-shake-ice'); this.prepIce=true; }
    chill() { if(this.vesselTotal('glass')>0)this.note('late-chill');this.chilled=true; }
    get capacity() { return GLASSES.find(g=>g.id===this.glass)?.capacity||240; }
    get fillTarget() { return this.capacity*.9-(this.glassIce?this.largeIce?65:this.capacity*.32:0); }
    alternativeFor(name) {
      const alternate=citrusAlternatives[name];
      return alternate&&!this.spec.ingredients.some(i=>i[0]===alternate)?alternate:null;
    }
    ingredientDose(name,amounts=this.amounts) { return (amounts[name]||0)+(amounts[this.alternativeFor(name)]||0); }
    ingredientStatus(name,amounts=this.amounts) {
      const ingredient=this.spec.ingredients.find(i=>i[0]===name);if(!ingredient)return null;
      const [,q,unit]=ingredient,actual=this.ingredientDose(name,amounts),target=q===null?this.fillTarget:q;
      const tolerance=q===null?this.capacity*.08:unit==='ml'?(this.recipe.note.includes('aproximada')?q*.1:Math.max(2,q*.05)):0;
      const measured=q===null?Object.entries(amounts).reduce((sum,[n,q])=>sum+(this.unit(n)==='ml'?q:0),0):actual,diff=Math.abs(measured-target);
      return {actual,target,tolerance,diff,complete:actual>0&&diff<=tolerance+1e-7,over:measured>target+tolerance+1e-7};
    }
    get missing() { return this.spec.ingredients.filter(i=>!(this.ingredientDose(i[0])>0)); }
    get muddleReady() { return this.amounts['Limão']>0&&this.amounts['Xarope simples']>0&&(!this.spec.sugarTarget||(this.amounts[SUGAR]||0)>=this.spec.sugarTarget); }
    add(name,q) {
      if(!(q>0&&Number.isFinite(q)))return;
      if(this.spec.muddle){
        if(name==='Cachaça Giuseppe'&&(this.muddles<6||!this.glassIce))this.note('caipirinha-order');
        if(this.muddles>0&&['Limão',SUGAR,'Xarope simples'].includes(name))this.note('caipirinha-order');
      }
      this.amounts[name]=(this.amounts[name]||0)+q;if(this.tool==='shaker')this.usedShaker=true;
    }
    addServingIce(large=false) {
      if(this.spec.muddle&&(this.muddles<6||!this.muddleReady))this.note('caipirinha-order');
      this.glassIce=true;this.largeIce=large;
    }
    addGarnish(id) {
      if(!this.garnishes.includes(id)) this.garnishes.push(id);
      if(id==='salt'&&this.vesselTotal('glass')===0) this.rimBefore=true;
    }
    start() { if(!this.glass) return 'Escolha um copo no estoque.'; this.stage='measure'; return null; }
    beginStir() {
      if(this.tool==='shaker')return 'Use a bailarina no copo ou no mixing glass.';
      if(this.tool==='glass'&&!this.spec.seconds)this.stirDuration=3;
      return this.beginMix();
    }
    beginMix() {
      if(this.spec.muddle&&(this.muddles<6||!this.glassIce||!this.amounts['Cachaça Giuseppe']))this.note('caipirinha-order');
      if(this.tool==='shaker')this.usedShaker=true;
      this.stage=this.duration?'mix':'finish';
      return null;
    }
    muddle() {
      if(!this.muddleReady)this.note('muddle-empty');
      if(this.glassIce||this.amounts['Cachaça Giuseppe'])this.note('muddle-order');
      if(!this.spec.muddle)this.note('unneeded-muddle');
      this.muddles=Math.min(6,this.muddles+1); return null;
    }
    get dryPhase() { return this.spec.dry&&this.dryTime<this.spec.seconds; }
    get ready() { return this.mixTime>=this.duration&&(!this.spec.dry||this.dryTime>=this.spec.seconds); }
    spillLiquid(quantity) {
      if(!(quantity>0&&Number.isFinite(quantity)))return 0;
      const total=this.total,lost=Math.min(total,Math.max(0,quantity));if(!lost)return 0;
      const remaining=1-lost/total;
      for(const [name,amount] of Object.entries(this.amounts))if(['ml','dash'].includes(this.unit(name))){
        const next=amount*remaining;if(next<1e-8)delete this.amounts[name];else this.amounts[name]=next;
      }
      this.spilled+=lost;return lost;
    }
    tick(seconds) {
      if(this.stage!=='mix') return false;
      const dt=Number.isFinite(seconds)?Math.min(.15,Math.max(0,seconds)):0;
      if(!dt)return false;
      if(this.tool==='shaker'&&!this.closed){
        this.note('open-shaker');this.spillLiquid(dt*8);
      }
      if(this.tool!=='glass') {
        if(this.dryPhase&&this.prepIce)this.note('dry-shake-ice');
        if(!this.dryPhase&&!this.prepIce)this.note('mix-without-ice');
      }
      if(this.dryPhase) this.dryTime=Math.min(this.spec.seconds,this.dryTime+dt);
      else this.mixTime=Math.min(this.duration,this.mixTime+dt);
      return true;
    }
    finishMix() {
      this.stage=this.tool==='glass'?'finish':'strain';if(this.tool==='glass'){this.vessels.glass=this.preparation();this.served=true;}return null;
    }
    strain(type) {
      const method=this.tool,prepared=this.preparation();
      if(method!=='glass')this.pourInto('glass',{retainIce:true});
      const amounts=this.amounts,usedShaker=this.usedShaker||prepared.usedShaker;
      this.vessels.glass={...this.preparation(),amounts,usedShaker,strainer:type,stage:'finish'};
      Object.assign(this,prepared,{amounts,usedShaker,strainer:type,stage:'finish'});this.tool=method;this.served=true;
    }
    evaluate() {
      let dosage=0; const details=[],substitutions=[];
      for(const [name,q,unit] of this.spec.ingredients) {
        const actual=this.ingredientDose(name),alternate=this.alternativeFor(name),replaced=alternate?this.amounts[alternate]||0:0;
        const {diff,tolerance,complete}=this.ingredientStatus(name);
        if(replaced>0)substitutions.push({requested:name,used:alternate,amount:replaced,penalty:2});
        const source=replaced>0?' ('+Math.round(replaced*10)/10+' ml de '+alternate+')':'';
        if(q===null) {
          dosage+=actual>0?Math.max(0,1-Math.max(0,diff-tolerance)/Math.max(30,this.fillTarget*.4)):0;
          details.push({name,target:'Completar até a marca',actual:Math.round(actual)+' ml'+source,ok:complete});
        } else {
          dosage+=actual>0?Math.max(0,1-Math.max(0,diff-tolerance)/Math.max(q*.5,1)):0;
          details.push({name,target:q+' '+unitLabel(unit,q),actual:(Math.round(actual*10)/10)+' '+unitLabel(unit,actual)+source,ok:complete});
        }
      }
      const expected=new Set(this.spec.ingredients.map(i=>i[0]));
      const extras=Object.keys(this.amounts).filter(n=>!expected.has(n)&&!substitutions.some(s=>s.used===n));
      const checks=[
        [this.glass===this.spec.glass,'Copo correto'],[this.tool===this.spec.method,'Utensílio correto'],
        [!this.spec.chill||this.chilled&&!this.mistakes.has('late-chill'),'Taça previamente gelada'],
        [!this.spec.servingIce||this.glassIce,'Gelo de serviço'],
        [!this.spec.largeIce||this.largeIce,'Gelão translúcido'],
        [this.spec.servingIce||this.spec.largeIce||!this.glassIce,'Gelo de serviço apenas quando pedido'],
        [!this.largeIce||this.spec.largeIce,'Tamanho do gelo de serviço'],
        [this.spec.method==='glass'||this.prepIce&&!this.mistakes.has('mix-without-ice'),'Gelo no preparo'],
        [!(this.spec.seconds||this.stirDuration)||this.ready,'Tempo de preparo completo'],
        [!this.spec.muddle||this.muddles>=6&&!this.mistakes.has('muddle-empty')&&!this.mistakes.has('muddle-order'),'Maceração'],
        [!this.requiredStrainer||(this.requiredStrainer==='double'?this.strainer==='double':['single','double'].includes(this.strainer)),'Coagem correta'],
        [!this.spec.garnish.includes('salt')||this.rimBefore,'Meia borda de sal antes do líquido'],
        [!this.spec.dry||!this.mistakes.has('dry-shake-ice'),'Primeira batida sem gelo'],
        [!this.mistakes.has('open-shaker'),'Tampa fechada durante a batida'],
        [!this.mistakes.has('closed-transfer'),'Dose transferida com o recipiente aberto'],
        [!this.mistakes.has('unneeded-muddle'),'Maceração apenas quando pedida']
      ];
      if(this.spec.muddle)checks.push([!this.mistakes.has('caipirinha-order'),'Ordem da caipirinha']);
      const garnishHits=this.spec.garnish.filter(id=>this.garnishes.includes(id)).length;
      const garnishExtras=this.garnishes.filter(id=>!this.spec.garnish.includes(id)).length;
      const garnishScore=this.spec.garnish.length?Math.max(0,(garnishHits-garnishExtras)/this.spec.garnish.length):(this.garnishes.length?0:1);
      const score=this.total<=0?0:Math.max(0,Math.round(dosage/this.spec.ingredients.length*55+checks.filter(c=>c[0]).length/checks.length*30+garnishScore*15-extras.length*8-substitutions.reduce((sum,s)=>sum+s.penalty,0)-Math.min(10,this.spilled*.15)));
      const labels={'muddle-empty':'Maceração sem limão, 3 bailarinas de açúcar cristal branco e xarope no copo','muddle-order':'Maceração depois do gelo ou da cachaça','caipirinha-order':'Na caipirinha, macere limão, açúcar e xarope; depois coloque gelo, cachaça e mexa','unneeded-muddle':'Maceração não pedida na receita','dry-shake-ice':'Gelo colocado na etapa de batida sem gelo','mix-without-ice':'Mistura feita sem gelo de preparo','open-shaker':'Coqueteleira batida aberta','closed-transfer':'Dose despejada sobre a tampa fechada','late-chill':'Copo resfriado depois de receber o drink'};
      return {score,details,checks,extras,substitutions,mistakes:[...this.mistakes].map(m=>labels[m]).filter(Boolean),missingGarnishes:this.spec.garnish.filter(id=>!this.garnishes.includes(id)),extraGarnishes:this.garnishes.filter(id=>!this.spec.garnish.includes(id)),spilled:this.spilled};
    }
  }
  window.BarEngine={DrinkGame,spec,GLASSES,GARNISHES,SUGAR,unitLabel,norm};
})();
