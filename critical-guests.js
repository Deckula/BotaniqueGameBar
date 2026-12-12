/* Personagens de ficção baseados nos retratos fornecidos; roteiros próprios do jogo. */
(() => {
  'use strict';
  const names=result=>(result.missingGarnishes||[]).map(id=>window.BarEngine.GARNISHES.find(g=>g.id===id)?.name||id).join(' e ');
  function describeFault(result,person){
    if(result.empty)return person.id==='jean'?'O copo chegou vazio. Antes de falar em equilíbrio, precisamos ter um drink para provar.':'A apresentação começou pelo copo, mas a bebida não veio. Meu pedido ficou pelo caminho.';
    if(result.extras?.length)return person.id==='jean'?'Entrou '+result.extras[0]+' fora da comanda. Uma mudança assim altera o equilíbrio do pedido.':'Senti uma proposta diferente: '+result.extras[0]+' não fazia parte do que pedi. Eu queria experimentar a receita da casa.';
    const garnish=names(result);
    if(garnish&&person.id==='camila-critica')return 'Faltou '+garnish+'. O aroma e a apresentação também fazem parte do primeiro gole.';
    const dose=result.details?.find(d=>!d.ok);
    if(dose)return /completar/i.test(dose.target)?(person.id==='jean'?'O nível no copo ficou fora da marca. Esse pré-batch pede atenção ao espaço da borda.':'O enchimento ficou diferente do pedido. Gelo, bebida e espaço da borda precisam conversar.'):(person.id==='jean'?'Reparei na dose de '+dose.name+': foram '+dose.actual+'; a comanda pedia '+dose.target+'. Esse detalhe muda o conjunto.':'A proporção de '+dose.name+' ficou em '+dose.actual+', em vez de '+dose.target+'. Isso pesou no equilíbrio que eu esperava.');
    const errors=(result.checks||[]).filter(c=>!c[0]).map(c=>c[1]);
    const specific={
      'Copo correto':'O copo escolhido é diferente do pedido. Ele muda a temperatura e a forma de perceber o aroma.',
      'Utensílio correto':'O utensílio usado mudou o preparo. Eu estava esperando a técnica da receita.',
      'Taça previamente gelada':'A taça precisava chegar fria antes de receber a bebida.',
      'Gelo de serviço':'Faltou gelo no copo de serviço. O primeiro gole já chega com outra temperatura.',
      'Gelão translúcido':'Esse pedido era com gelão. O tamanho do gelo muda como o drink evolui no copo.',
      'Tamanho do gelo de serviço':'O tamanho do gelo ficou diferente do pedido. A diluição merece esse cuidado.',
      'Gelo de serviço apenas quando pedido':'Essa receita chegaria sem gelo no copo. O gelo extra muda o resultado.',
      'Gelo no preparo':'Faltou gelo durante o preparo. A textura e o resfriamento ficaram comprometidos.',
      'Tempo de preparo completo':'A mistura foi encerrada cedo. Faltou tempo para o drink ganhar textura e temperatura.',
      'Coagem correta':'A coagem ficou diferente do pedido. Dá para cuidar melhor da textura que chega ao copo.',
      'Maceração':'A maceração ficou incompleta ou fora de ordem. O limão precisava desse cuidado antes do resto.',
      'Meia borda de sal antes do líquido':'A meia borda de sal precisava ser preparada antes de colocar a bebida.',
      'Primeira batida sem gelo':'O gelo entrou na primeira batida, que deveria ser seca.',
      'Tampa fechada durante a batida':'Vi a coqueteleira ser batida aberta. Parte da dose se perdeu no balcão.',
      'Dose transferida com o recipiente aberto':'A dose encontrou a tampa fechada e derramou. Essa parte não chegou ao drink.',
      'Ordem da caipirinha':'Na caipirinha, a ordem do limão, do açúcar, do gelo e da bebida faz diferença.'
    };
    for(const label of errors)if(specific[label])return specific[label];
    if(garnish)return 'Faltou '+garnish+'. A finalização também precisa acompanhar a comanda.';
    if(result.extraGarnishes?.length)return 'A guarnição extra mudou o aroma do pedido. Eu queria a finalização que estava na comanda.';
    if(result.mistakes?.length)return 'Observei um detalhe no preparo: '+result.mistakes[0].replace(/\.$/,'').toLowerCase()+'. Vale rever essa etapa.';
    if(result.spilled>0)return 'Houve desperdício durante o preparo. Uma dose perdida também muda o que chega ao copo.';
    return person.id==='jean'?'O conjunto ainda precisa de mais precisão. Quero reconhecer a receita do primeiro ao último gole.':'Ainda falta harmonia entre sabor, temperatura e apresentação para esse pedido me convencer.';
  }
  function observation(result,person){
    const detail=describeFault(result,person);
    return person.id==='jean'?'Alright, vamos conferir? '+detail:detail;
  }
  const guests=[
    {id:'jean',name:'Jean',vibe:'Olho clínico para o preparo',critical:true,qualityTarget:80,tipBonus:2,patience:1.05,
      request:n=>`Alright! Vou de ${n}. Medida, gelo e acabamento no ponto, combinado?`,
      acknowledge:"Alright, pode caprichar! Rock'n'roll!",
      happy:"Rock'n'roll! Agora sim: preciso, bem cuidado e com identidade. Esse eu indicaria sem pensar duas vezes.",okay:'Alright, está bem executado. Ainda vejo um detalhe para lapidar, mas o pedido se sustenta.',bad:'Alright, hoje faltou precisão para o conjunto funcionar. Vamos acertar esse preparo?',leave:'Alright, eu esperava cuidado, mas o pedido não chegou. Fica para outro turno, combinado?',
      lore:{
        story:"Passei muito tempo do outro lado de balcões, ajudando amigos a acertar suas receitas. Peguei o costume de observar a mão de quem prepara. Quando tudo encaixa, eu faço questão de reconhecer. Rock'n'roll!",
        kind:'Alright! Quem aceita olhar para os detalhes já começa bem. Vamos caprichar nesse drink?',
        curt:'Alright, confiança ajuda. Conferir o preparo também, certo? Vamos ver o que chega no copo.',
        taste:'Alright, quero a receita que você prometeu. Gelo no momento certo, proporções cuidadas e a textura do preparo. Consegue conferir cada etapa antes de servir?',
        after:"Você aceitou o desafio e entregou um bom resultado. É assim que um balcão ganha respeito. Rock'n'roll!",
        waiting:'Alright, pode organizar a bancada. Vou esperar meu pedido e observar o cuidado no preparo.',
        labels:{accept:'Pode deixar. Vou cuidar de cada etapa.',story:'Você costuma observar o preparo?',taste:'O que faz esse drink te convencer?',kind:'Pode observar. Vou conferir os detalhes.',curt:'Eu já sei fazer. Não preciso conferir.',leave:'Vou organizar a bancada e já volto.'}
      }},
    {id:'camila-critica',name:'Camila',vibe:'Paladar crítico',critical:true,qualityTarget:85,tipBonus:2,patience:1,
      request:n=>`Hoje escolhi ${n}. Eu reparo no primeiro aroma, no equilíbrio e na forma como o drink chega. Quero conhecer o cuidado da casa.`,
      happy:'Que bom encontrar tudo no lugar. Aroma, equilíbrio e apresentação fizeram esse brinde valer a visita.',okay:'Está bem cuidado. Eu ajustaria um detalhe, mas reconheço a atenção que você teve.',bad:'Ainda não encontrei o equilíbrio e o cuidado que esperava nesse pedido.',leave:'Faltou transformar a espera em atendimento. Vou procurar meu brinde em outra noite.',
      lore:{
        story:'Eu guardo pequenas lembranças dos lugares que visito. Uma boa recepção, um aroma que surpreende, um copo servido com cuidado. Estou procurando um balcão que mereça entrar nesse caderno.',
        kind:'Gosto de ouvir isso. Capricho não precisa virar espetáculo; ele aparece nos detalhes e na forma de tratar quem está aqui.',
        curt:'O meu pedido continua sendo o mesmo. Espero que a pressa não escolha os detalhes por você.',
        taste:'Quero reconhecer o drink que pedi. A temperatura, a borda do copo e a guarnição preparam o primeiro gole. Depois, o sabor precisa sustentar a boa impressão.',
        after:'Esse merece entrar no meu caderno. Vou lembrar tanto do drink quanto do cuidado em servir.',
        waiting:'Tudo bem. Vou esperar meu pedido. Ainda estou curiosa para conhecer o cuidado da casa.',
        labels:{accept:'Vou cuidar do seu pedido do início ao fim.',story:'O que faz você voltar a um bar?',taste:'O que você observa no primeiro gole?',kind:'Quero que você lembre deste atendimento.',curt:'Vai ter que aceitar do jeito que sair.',leave:'Vou preparar a bancada. Já volto com atenção.'}
      }}
  ];
  window.BAR_CRITICAL_GUESTS=guests;
  window.BarCriticalGuests={observation};
})();
