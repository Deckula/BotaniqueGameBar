/* Conversas ramificadas: o jogador escolhe como conhecer e atender cada pessoa. */
(() => {
  'use strict';
  const LORE={
    camila:{story:'Fui promovida hoje. Passei a tarde ensaiando como contar para os meus amigos… e acabei vindo brindar comigo primeiro.',kind:'Obrigada. Eu precisava ouvir isso. Às vezes a gente esquece de comemorar o próprio esforço.',curt:'Tudo bem. Não quero atrapalhar. Só achei que dava para dividir uma notícia boa.',taste:'Gosto de sentir os sabores em equilíbrio. Pode fazer a versão da casa, sem inventar moda para me impressionar.',after:'Pode ter certeza de que vou lembrar deste balcão quando contar como foi a minha noite.'},
    davi:{story:'Terminei um plantão longo. Hoje eu só queria sentar em algum lugar onde ninguém me perguntasse por uma planilha.',kind:'Só de você ouvir sem olhar para um relógio já ajuda. Obrigado. Vou tentar desacelerar por aqui.',curt:'Entendi… hoje o dia está corrido para todo mundo. Vou ficar quieto no meu canto.',taste:'Quero reconhecer o drink que pedi. Capricho no equilíbrio vale mais para mim do que um monte de coisa extra.',after:'Meu dia começou corrido e terminou com um brinde. Gosto dessa mudança de roteiro.'},
    helena:{story:'Eu já cuidei de um bar pequeno. Depois que passei o ponto, prometi conhecer os balcões da cidade pelo lado de cá.',kind:'Você entende o que faz uma casa ser boa. Não é só a garrafa bonita: é lembrar de quem está na sua frente.',curt:'Sei como um balcão pode ficar cheio. Mas uma frase dessas também fica na memória de um cliente.',taste:'Prefiro a receita da casa bem executada. Um bom drink não precisa esconder a própria identidade.',after:'Vou contar aos meus antigos clientes que encontrei um balcão que vale conhecer.'},
    rafa:{story:'Estou conhecendo a cidade a pé. Uma amiga disse: “Se passar pelo Botanique, sente no balcão”. Resolvi confiar no conselho.',kind:'Então já valeu o caminho. Os melhores lugares viram uma história para levar para casa.',curt:'Sem problema. Talvez eu tenha escolhido uma hora ruim para puxar conversa.',taste:'Quero experimentar o drink como vocês costumam servir. Vim justamente para conhecer o jeito daqui.',after:'Vou mandar mensagem para a minha amiga. Ela acertou na indicação.'},
    marcos:{story:'Eu e meu irmão costumávamos encerrar nossas viagens com um brinde. Ele mora longe agora, mas mantivemos o costume por mensagem.',kind:'Pois é. Tem uma foto de um copo de cada lado da conversa. Às vezes é um jeito simples de diminuir a distância.',curt:'Certo. Não precisava ter contado tudo isso. Vamos ficar só com o pedido.',taste:'Gosto da receita sem exageros. Um drink bem cuidado combina mais comigo do que uma surpresa no copo.',after:'Vou mandar uma foto desse brinde. Acho que meu irmão vai gostar de conhecer a casa também.'}
  };
  for(const guest of window.BAR_CRITICAL_GUESTS||[])LORE[guest.id]=guest.lore;
  for(const guest of window.BAR_REGULAR_GUESTS||[])LORE[guest.id]=guest.lore;
  for(const guest of window.BAR_RAMON_GUESTS||[])LORE[guest.id]=guest.lore;
  class Conversation {
    constructor(person,recipe){this.person=person;this.recipe=recipe;this.node='greeting';this.rapport=0;this.finished=false;this.history=[{speaker:person.name,line:person.request(recipe.name)}];this.lastChoice='';this.choicesMade=new Set();}
    view(){
      const lore=this.person.lore||LORE[this.person.id];
      let line=this.node==='greeting'?this.person.request(this.recipe.name):this.node==='waiting'?(lore.waiting||'Claro. Vou ficar por aqui esperando '+this.recipe.name+'.'):this.node==='story'?lore.story:this.node==='kind'?lore.kind:this.node==='curt'?lore.curt:this.node==='taste'?lore.taste:'Combinado. Fico esperando meu pedido por aqui.';
      let choices=this.finished?[]:['greeting','waiting'].includes(this.node)?[{id:'accept',label:'Pode deixar. Já preparo.'},{id:'story',label:'O que te trouxe ao Botanique?'},{id:'taste',label:'Como você gosta desse drink?'}]:this.node==='story'?[{id:'kind',label:'Então esse brinde merece cuidado.'},{id:'curt',label:'Hoje está cheio. Vou precisar que espere.'},{id:'accept',label:'Entendi. Vamos ao seu pedido.'}]:[{id:'accept',label:'Combinado. Já preparo seu drink.'},{id:this.node==='taste'?'story':'taste',label:this.node==='taste'?'Me conta um pouco da sua noite.':'E como você gosta desse drink?'},{id:'leave',label:'Vou organizar a bancada. Já volto.'}];
      if(this.person.recurring){const view=BarRegulars.dialogue(this.person,this.node,this.recipe);line=view.line;choices=this.finished?[]:view.choices;}
      for(const choice of choices)if(lore.labels?.[choice.id])choice.label=lore.labels[choice.id];
      return {key:this.node+':'+this.history.length,speaker:this.person.name,line,choices,lastChoice:this.lastChoice,rapport:this.rapport,finished:this.finished};
    }
    choose(id){
      if(this.finished)return null;
      const view=this.view(),choice=view.choices.find(c=>c.id===id);if(!choice)return null;
      this.history.push({speaker:'Você',line:choice.label});this.lastChoice=choice.label;
      if(id==='accept'){this.finished=true;this.node='accepted';}
      else if(id==='leave')this.node='waiting';
      else {
        this.node=id;
        if((id==='kind'||id==='curt')&&!this.choicesMade.has(id)){this.rapport=Math.max(-1,Math.min(1,this.rapport+(id==='kind'?1:-1)));this.choicesMade.add(id);}
      }
      const next=this.view();this.history.push({speaker:this.person.name,line:next.line});
      return {accepted:id==='accept',closed:id==='leave',rapport:this.rapport,view:next};
    }
  }
  function epilogue(person,result,receipt){
    if(typeof person.epilogue==='function')return person.epilogue(result,receipt);
    if(person.recurring)return BarRegulars.epilogue(person,result,receipt);
    if(receipt.timeout)return [{id:'farewell',label:'Entendo. Sinto pela demora.',reply:person.id==='jean'?'Alright. Fica para outra noite. Na próxima, vamos colocar esse atendimento no ritmo?':'Fica para outra noite. Espero encontrar um atendimento mais tranquilo quando voltar.'}];
    if(person.critical){
      if(receipt.satisfied)return [{id:'toast',label:'Foi bom preparar com essa atenção.',reply:LORE[person.id].after},{id:'return',label:'Qual detalhe você levaria para a próxima?',reply:person.id==='jean'?"Alright! Mantenha essa disposição de conferir. Repetir um bom resultado vale tanto quanto acertar uma vez. Rock'n'roll!":'Esse cuidado com o começo e o fim do atendimento. Eu voltaria para descobrir como ele aparece nos outros drinks.'}];
      return [{id:'listen',label:'Quero entender o que faltou.',reply:BarCriticalGuests.observation(result,person)+(person.id==='jean'?' Confira essa etapa antes da próxima entrega, combinado? É um bom ponto para começar.':' Quero perceber esse cuidado no próximo pedido também.')},{id:'apology',label:'Obrigado por apontar. Vou rever o preparo.',reply:person.id==='jean'?'Alright, boa postura. Observe a etapa que faltou e tente de novo com a mesma atenção, combinado?':'Ser ouvido faz diferença. Espero encontrar esse cuidado no próximo pedido também.'}];
    }
    if(receipt.satisfied)return [
      {id:'toast',label:'Esse brinde é por sua conta.',reply:LORE[person.id].after},
      {id:'return',label:'Volte para conhecer os outros drinks.',reply:receipt.rapport>0?'Vou voltar. Gostei do drink e da conversa também.':'Combinado. Ainda tem bastante coisa nesse cardápio para conhecer.'}
    ];
    return [
      {id:'listen',label:'Posso saber o que não ficou bom?',reply:result.empty?'Eu vim tomar um drink, e o copo chegou sem bebida. Acho que a gente se perdeu no preparo.':result.extras.length?'Eu pedi '+receipt.recipe.name+', mas senti outro sabor no copo. Preferia a receita que estava na comanda.':'O equilíbrio não ficou como eu esperava. Talvez valha conferir as medidas e o cuidado no preparo.'},
      {id:'apology',label:'Entendo. Vou cuidar melhor na próxima.',reply:receipt.rapport<0?'Espero que sim. Tanto o drink quanto o atendimento podem fazer diferença.':'Obrigado por ouvir. Espero que a próxima noite seja melhor para nós dois.'}
    ];
  }
  window.BarConversations={Conversation,epilogue};
})();
