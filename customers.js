/* Clientes fictícios e regras de um turno. As receitas continuam vindo do guia. */
(() => {
  'use strict';
  const PEOPLE=[
    {id:'camila',name:'Marina',vibe:'Veio comemorar',patience:1.05,request:n=>`Hoje tem motivo para brindar. Vou de ${n}!`,happy:'Era exatamente o que eu queria! Você ganhou uma cliente.',okay:'Gostei. Tem um detalhe diferente, mas o brinde valeu.',bad:'Hum… não era bem o drink que eu estava esperando.',leave:'Esperei um bocado… vou procurar outro lugar para brindar.'},
    {id:'davi',name:'Davi',vibe:'Depois de um dia longo',patience:1.15,request:n=>`Dia longo por aqui. Prepara ${n} para mim, por favor?`,happy:'Agora sim. Esse drink salvou a minha noite!',okay:'Boa! Dá para sentir que você caprichou.',bad:'Acho que hoje a receita não saiu como a gente queria.',leave:'Preciso ir. Acabei ficando sem o meu drink hoje.'},
    {id:'helena',name:'Helena',vibe:'Conhece um bom balcão',patience:.95,request:n=>`Boa noite. Meu pedido é ${n}. Quero conhecer o seu bar.`,happy:'Bem equilibrado, bem servido. Vou recomendar a casa.',okay:'Um bom começo. Tem espaço para acertar o equilíbrio.',bad:'Esse preparo ficou longe do pedido. Vamos deixar para outra noite.',leave:'O atendimento demorou demais. Vou fechar a minha noite por aqui.'},
    {id:'rafa',name:'Rafa',vibe:'Em busca de um favorito',patience:1,request:n=>`Me falaram bem daqui! Hoje quero experimentar ${n}.`,happy:'Pronto, achei meu novo favorito! Essa gorjeta é sua.',okay:'Curti! Quero voltar para experimentar os outros.',bad:'Eu tinha imaginado outro sabor para esse pedido…',leave:'O pessoal está me esperando. Vou ter que ir sem o drink.'},
    {id:'marcos',name:'Marcos',vibe:'Um último brinde',patience:1.1,request:n=>`Para fechar a noite: ${n}, por favor. Sem mistério, com cuidado.`,happy:'Esse merece um brinde a quem está atrás do balcão.',okay:'Está bom. O cuidado no preparo faz diferença.',bad:'Hoje esse drink não me convenceu. Fica para a próxima.',leave:'Já ficou tarde para mim. Vou embora sem pedir outro.'}
  ].concat(window.BAR_CRITICAL_GUESTS||[],window.BAR_REGULAR_GUESTS||[],window.BAR_RAMON_GUESTS||[]).map(p=>({...p,image:p.image||'assets/customers/'+p.id+'.png'}));
  const shuffle=(items,random)=>{const out=[...items];for(let i=out.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[out[i],out[j]]=[out[j],out[i]];}return out;};
  const qualityTarget=person=>Number.isFinite(person.qualityTarget)?Math.max(65,Math.min(100,person.qualityTarget)):65;
  const reaction=(person,result)=>typeof person.reaction==='function'?person.reaction(result):person.critical?(result.empty||result.score<qualityTarget(person)?BarCriticalGuests.observation(result,person):result.score>=95?person.happy:person.okay):result.empty?'Você me trouxe um copo vazio? Eu estava esperando um drink.':result.score>=95?person.happy:result.score>=80?person.okay:result.score>=65?'Não ficou perfeito, mas foi um bom atendimento. Obrigado pelo cuidado.':result.extras?.length?'Acho que entrou outro sabor aqui… não foi isso que eu pedi.':person.bad;
  class NightShift {
    constructor(recipes,{random=Math.random,size=5,goal=35,maxFailures=3,firstCustomerId=null}={}){
      const eligiblePeople=PEOPLE.filter(p=>!p.acceptsRecipe||recipes.some(recipe=>p.acceptsRecipe(recipe)));
      this.recipes=recipes;this.size=Math.min(size,recipes.length,eligiblePeople.length);this.goal=goal;this.maxFailures=maxFailures;
      const pool=shuffle(eligiblePeople,random),first=pool.find(p=>p.id===firstCustomerId);
      const arrivals=first?[first,...pool.filter(p=>p!==first)]:pool;
      this.people=arrivals.slice(0,this.size);const orderPool=shuffle(recipes.map((_,i)=>i),random);
      const regular=arrivals.find(p=>p.recurring);
      if(regular&&this.size>=3){
        // Preserve o primeiro cliente sorteado e traga Deivid antes de três possíveis falhas.
        const position=Math.min(2,arrivals.indexOf(regular));
        const others=arrivals.filter(p=>p!==regular).slice(0,this.size-1);
        others.splice(position,0,regular);this.people=others;
      }
      // Reserve primeiro os pedidos que respeitam preferências, sem repetir receitas.
      const usedOrders=new Set();this.orders=new Array(this.size);
      this.people.forEach((person,position)=>{
        if(!person.acceptsRecipe)return;
        const index=orderPool.find(i=>!usedOrders.has(i)&&person.acceptsRecipe(recipes[i]));
        this.orders[position]=index;usedOrders.add(index);
      });
      this.people.forEach((_,position)=>{
        if(this.orders[position]!==undefined)return;
        const index=orderPool.find(i=>!usedOrders.has(i));this.orders[position]=index;usedOrders.add(index);
      });
      this.results=[];this.tips=0;this.failures=0;this.combo=0;this.bestCombo=0;this.current=null;this.receipt=null;this.status='between';
    }
    get finished(){return this.results.length>=this.size||this.failures>=this.maxFailures;}
    get won(){return this.finished&&this.failures<this.maxFailures&&this.tips>=this.goal;}
    get lives(){return Math.max(0,this.maxFailures-this.failures);}
    next(){
      if(this.finished||this.status==='waiting'||this.status==='serving')return null;
      const position=this.results.length,person=this.people[position],recipeIndex=this.orders[position],recipe=this.recipes[recipeIndex];
      const spec=window.BarEngine.spec(recipe);
      const seconds=Math.round((100+spec.ingredients.length*14+spec.seconds*3+(spec.dry?24:0)+(spec.muddle?25:0))*person.patience);
      this.current={position,person,recipe,recipeIndex,baseSeconds:seconds,seconds,remaining:seconds,rapport:0};this.receipt=null;this.status='waiting';return this.current;
    }
    setRapport(value){if(this.status!=='waiting'||!Number.isFinite(value))return;this.current.rapport=Math.max(-1,Math.min(1,value));this.current.seconds=this.current.baseSeconds+this.current.rapport*15;this.current.remaining=this.current.seconds;}
    accept(){if(this.status!=='waiting')return false;this.status='serving';return true;}
    tick(seconds){
      if(this.status!=='serving'||!Number.isFinite(seconds)||seconds<=0)return null;
      this.current.remaining=Math.max(0,this.current.remaining-seconds);
      return this.current.remaining===0?this.resolve({score:0},{timeout:true}):null;
    }
    resolve(result,{timeout=false}={}){
      if(this.receipt)return this.receipt;
      if(!this.current||!['waiting','serving'].includes(this.status))return null;
      const target=qualityTarget(this.current.person),satisfied=!timeout&&!result.empty&&result.score>=target,pace=this.current.remaining/this.current.seconds;
      this.combo=satisfied?this.combo+1:0;this.bestCombo=Math.max(this.bestCombo,this.combo);
      if(!satisfied)this.failures++;
      const base=result.score>=95?10:result.score>=80?7:result.score>=65?4:0;
      const speed=pace>=.5?2:pace>=.2?1:0,streak=Math.min(3,Math.max(0,this.combo-1));
      const bonus=result.score>=95?(this.current.person.tipBonus||0):0;
      const tip=satisfied?Math.max(0,base+speed+streak+this.current.rapport+bonus):0;this.tips+=tip;
      this.receipt={person:this.current.person,recipe:this.current.recipe,score:timeout?0:result.score,qualityTarget:target,tip,satisfied,timeout,combo:this.combo,rapport:this.current.rapport,
        mood:timeout?'left':!satisfied?'disappointed':result.score>=(this.current.person.critical?95:80)?'happy':'okay',speech:timeout?this.current.person.leave:reaction(this.current.person,result)};
      this.results.push(this.receipt);this.status='resolved';return this.receipt;
    }
    summary(){return {won:this.won,tips:this.tips,goal:this.goal,served:this.results.filter(r=>!r.timeout).length,satisfied:this.results.filter(r=>r.satisfied).length,customers:this.results.length,size:this.size,bestCombo:this.bestCombo,lives:this.lives};}
  }
  window.BarCustomers={PEOPLE,NightShift,reaction,qualityTarget};
})();
