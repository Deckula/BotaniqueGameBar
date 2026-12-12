/* Deivid é um personagem de ficção. A memória pertence às visitas reais do jogo. */
(() => {
  'use strict';
  const KEY='botanique-deivid-v1';
  const CHAPTERS=[
    {title:'A bandeja impossível',tease:'Hoje eu salvei um brinde inteiro.',story:'Desci a rua num carrinho de feira, alcancei uma bandeja que estava caindo e devolvi oito taças sem derramar uma gota. O garçom me deu um guardanapo de medalha.',proof:'Guardei o guardanapo. A assinatura borrou porque eu também estava segurando uma fonte de chocolate.',doubt:'O carrinho tinha freio? Claro. Só descobri depois da descida.',next:'Amanhã eu conto por que uma escola de samba ficou me devendo um favor.'},
    {title:'O desfile de uma colher só',tease:'A história da bandeja ficou pequena.',story:'Lembra das oito taças? Hoje um carro alegórico perdeu a direção. Usei uma bailarina como volante e terminei o desfile sem derrubar uma pena. Ganhei o guardanapo oficial da bateria.',proof:'A bateria assinou. Todos os instrumentos. O reco-reco tem uma caligrafia difícil.',doubt:'Ontem era um carrinho, eu sei. Hoje tinha patrocinador.',next:'O pessoal do trem já me chamou para resolver um problema maior.'},
    {title:'O trem que pegou carona',tease:'Dessa vez o atraso do trem foi culpa minha.',story:'O trem ficou sem ponte e o desfile estava passando embaixo. Fiz o maquinista pegar carona no carro alegórico. Chegamos antes do horário; só a estação desembarcou no lugar errado.',proof:'Está no bilhete: destino Botanique. A locomotiva carimbou meu guardanapo.',doubt:'Não aumentei a história do desfile. Acrescentei transporte público.',next:'Agora preciso explicar como o navio foi parar nessa conversa.'},
    {title:'O navio no bolso',tease:'Hoje trouxe um problema que nem cabia na estação.',story:'O trem me deixou no porto. Um navio inteiro estava preso na maré baixa. Fiz uma alavanca com a bailarina, levantei o cais e soltei o navio. Guardei a âncora no bolso para não perder.',proof:'A âncora está no outro bolso. Este aqui só aguenta o farol.',doubt:'O trem continua na história. Foi ele que segurou minha jaqueta.',next:'O capitão disse que conhece um vulcão precisando de gelo.'},
    {title:'O vulcão geladinho',tease:'Hoje eu precisei pedir um gelão emprestado.',story:'O capitão me levou a um vulcão em erupção. Coloquei um gelão na cratera e mexi com a bailarina. A lava virou uma pedra só. O gelo? Trouxe de volta; ainda dá mais uma rodada.',proof:'O vulcão assinou meu guardanapo. A letra saiu quente.',doubt:'Um gelão só, sim. A diferença está na qualidade do gelo.',next:'A fumaça chamou a atenção de uma aurora que estava passando.'},
    {title:'A aurora engarrafada',tease:'O vulcão esfriou, mas acendeu um problema no céu.',story:'A fumaça do vulcão amarrou a aurora num poste. Subi pelo arco-íris, soltei as cores e engarrafei a luz que sobrou. Devolvi antes do amanhecer para o céu não notar a falta.',proof:'A garrafa ficou transparente. Ela só acende quando ninguém está olhando.',doubt:'O poste tinha a altura normal. Quem cresceu foi o arco-íris.',next:'Com aquela luz, deu para enxergar uma carona até a Lua.'},
    {title:'Uma carona até a Lua',tease:'O céu ficou me devendo uma corrida.',story:'Usei a aurora como estrada e fui levar gelo à Lua. A nave era uma coqueteleira emprestada. Voltei antes da primeira batida; o astronauta pediu para guardar o lugar dele no balcão.',proof:'Ele deixou o capacete no meu guardanapo. Dobrei os dois para caber.',doubt:'A coqueteleira era pequena por fora. Por dentro tinha janela.',next:'O astronauta me passou um serviço nos anéis de Saturno.'},
    {title:'Os anéis no ponto',tease:'A Lua era só a escala da viagem.',story:'Saturno estava com os anéis atravessados. Alinhei tudo com a bailarina e usei uma casca de laranja de nível. O planeta girou tão bonito que me deram uma constelação de gorjeta.',proof:'A constelação está no guardanapo. As estrelas menores são a assinatura.',doubt:'Na Lua eu fui de carona. Em Saturno já reconheceram meu trabalho.',next:'Um cometa viu o serviço e quis apostar corrida.'},
    {title:'A corrida com o cometa',tease:'Hoje eu cheguei mais rápido do que a própria história.',story:'Ganhei do cometa por uma cauda. Ele quase atravessou o Botanique, mas coei o sujeito na peneira fina. A parte que ficou virou gelo; a outra está dando a volta para pedir revanche.',proof:'É aquele gelo brilhando. Se ele assobiar, devolve para o balde.',doubt:'Claro que houve foto da chegada. A luz chegou em segundo.',next:'A corrida bagunçou os relógios. Vou ter que conversar com o tempo.'},
    {title:'O minuto que pediu intervalo',tease:'Precisei devolver uns minutos que sobraram ontem.',story:'O cometa atrasou o tempo. Mexi o relógio ao contrário até ontem virar uma terça de novo. Sobrou uma hora no guardanapo; usei metade para chegar cedo e a outra para sair depois.',proof:'Olha o relógio. Quando você terminar de olhar, eu já provei o drink.',doubt:'Eu sei que ontem não era terça. Foi justamente o que precisei corrigir.',next:'Um buraco negro ficou esperando a própria vez. Não gostou.'},
    {title:'O buraco negro de folga',tease:'Hoje eu precisei segurar um lugar no universo.',story:'O buraco negro tentou furar a fila do tempo. Tampei com o strainer, sentei na borda e esperei ele se acalmar. Depois dobrei o horizonte no guardanapo. Não amasse: tem uma galáxia dentro.',proof:'Se o guardanapo parecer maior por dentro, está funcionando.',doubt:'O tempo não desapareceu. Pedi para ele esperar do lado de fora.',next:'A galáxia disse que o universo inteiro queria conhecer o bar.'},
    {title:'O universo em uma rodada',tease:'A conversa de ontem chegou longe demais.',story:'O universo inteiro apareceu sem reserva. Estiquei o balcão com a bailarina, servi uma rodada para cada galáxia e dobrei tudo no guardanapo antes de você abrir. Ficou uma estrela de troco.',proof:'A estrela é aquela ali. Se não estiver vendo, deve ter ido buscar a carteira.',doubt:'Não é exagero. Eu nem contei o pessoal que ficou do lado de fora.',next:'Da próxima vez vou precisar de um guardanapo maior.'}
  ];
  let fallback={completed:0,active:null,lastOutcome:null},sequence=0,storageAvailable=true;
  const valid=n=>Number.isSafeInteger(n)&&n>=0&&n<Number.MAX_SAFE_INTEGER;
  function normalize(value){
    const completed=valid(value?.completed)?value.completed:0;
    const active=value?.active&&value.active.visit===completed+1&&typeof value.active.token==='string'&&value.active.token.length?{visit:value.active.visit,token:value.active.token}:null;
    const previous=value?.lastOutcome;
    return {completed,active,lastOutcome:previous&&typeof previous.satisfied==='boolean'?{satisfied:previous.satisfied,timeout:!!previous.timeout}:null};
  }
  function read(){if(storageAvailable)try{const raw=localStorage.getItem(KEY);if(raw)fallback=normalize(JSON.parse(raw));}catch{storageAvailable=false;}return normalize(fallback);}
  function write(value){fallback=normalize(value);if(storageAvailable)try{localStorage.setItem(KEY,JSON.stringify(fallback));}catch{storageAvailable=false;}return normalize(fallback);}
  function chapter(number=1){
    const visit=valid(number)&&number>0?number:1;
    if(visit<=CHAPTERS.length)return {...CHAPTERS[visit-1],number:visit};
    const volume=visit-CHAPTERS.length,amount=(BigInt(volume+1)**3n*1000n).toLocaleString('pt-BR');
    const tasks=['resgatar','pôr em órbita','tirar da fila','servir de uma vez'],verb=tasks[(volume-1)%tasks.length];
    return {number:visit,title:'Além do guardanapo · '+volume,tease:'O guardanapo de ontem ficou pequeno outra vez.',story:'Depois daquela rodada para o universo, me chamaram para '+verb+' '+amount+' universos inteiros. Usei a bailarina e o guardanapo. Só demorei porque todos quiseram dividir a conta.',proof:'Trouxe '+amount+' assinaturas no guardanapo. As letras pequenas são dos universos que chegaram por último.',doubt:'Da última vez eram menos universos. É o que eu tento explicar: a história continua crescendo.',next:'Na próxima visita eu conto quantos universos ficaram esperando uma mesa.'};
  }
  const identity={id:'deivid',name:'Deivid',vibe:'Cliente da casa · Causo 1',recurring:true,patience:1.15,image:'assets/customers/deivid.png'};
  function personFor(context={visit:1,token:null,previous:null}){
    const visit=valid(context.visit)&&context.visit>0?context.visit:1,c=chapter(visit),previous=context.previous;
    const intro=visit===1?'Boa noite! Trouxe um causo para acompanhar o brinde.':previous?.timeout?'Voltei. Dessa vez quero terminar a história antes de ir embora.':previous?.satisfied?'Voltei pelo drink e trouxe uma história maior.':'Olha eu aqui de novo. O causo ficou ainda maior.';
    return {...identity,visit,chapter:c,encounter:{visit,token:context.token||null,previous},vibe:'Cliente da casa · Causo '+visit,
      request:n=>intro+' Vou de '+n+'. '+c.tease,
      happy:'Esse drink está à altura do causo. E olha que eu caprichei na história!',okay:'O brinde valeu. Agora deixa eu guardar o guardanapo antes que a história escape.',bad:'O drink ainda pode melhorar. Na história eu invento; na comanda eu confio em você.',leave:'Vou buscar a prova dessa história. Quando eu voltar, ela provavelmente vai estar maior.',
      lore:{story:c.story,proof:c.proof,doubt:c.doubt,
        kind:'Eu sabia que este balcão entenderia! Só não pendura meu guardanapo: ainda estou usando ele como documento.',
        curt:'Você pode duvidar. O importante é não contar a versão pequena quando eu sair.',
        taste:'O drink pode seguir a receita da casa. Quem precisa exagerar por aqui sou eu. Deixe espaço para a guarnição e para a próxima história.',
        waiting:'Organize a bancada. Vou tentando lembrar onde deixei a prova dessa aventura.',after:c.next,
        labels:{accept:'Pode deixar. Já preparo seu drink.',story:'Qual é o causo de hoje?',taste:'E como vai querer seu drink?',kind:'Essa história merece um brinde.',curt:'Essa já passou dos limites.',proof:'E a prova dessa aventura?',doubt:visit>1?'Mas a história de ontem não era outra?':'E o carrinho tinha freio?',leave:'Vou organizar a bancada. Já volto.'}}
    };
  }
  function beginVisit(){
    const state=read();
    if(!state.active){state.active={visit:state.completed+1,token:'deivid-'+Date.now().toString(36)+'-'+(++sequence)};write(state);}
    return {visit:state.active.visit,token:state.active.token,previous:state.lastOutcome};
  }
  function completeVisit(context,receipt){
    const state=read();
    if(!context?.token||!state.active||context.token!==state.active.token||context.visit!==state.active.visit||context.visit!==state.completed+1)return false;
    write({completed:context.visit,active:null,lastOutcome:{satisfied:!!receipt.satisfied,timeout:!!receipt.timeout}});return true;
  }
  function dialogue(person,node,recipe){
    const l=person.lore,choice=id=>({id,label:l.labels[id]});
    const line=node==='greeting'?person.request(recipe.name):node==='waiting'?l.waiting:node==='accepted'?'Combinado. O causo fica por minha conta; o drink, por sua.':l[node]||l.story;
    const ids=['greeting','waiting'].includes(node)?['accept','story','taste']:node==='story'?['kind','proof','curt']:node==='proof'?['doubt','kind','accept']:node==='doubt'?['kind','taste','accept']:['accept',node==='taste'?'story':'taste','leave'];
    return {line,choices:ids.map(choice)};
  }
  function epilogue(person,result,receipt){
    if(receipt.timeout)return [{id:'farewell',label:'Na próxima eu sirvo o drink e ouço o resto.',reply:'Combinado. Vou buscar a prova. Se ela crescer no caminho, eu conto tudo quando voltar.'}];
    if(receipt.satisfied)return [{id:'toast',label:'Um brinde a essa aventura.',reply:'E a quem preparou o drink! '+person.chapter.next},{id:'proof',label:'Vai trazer a prova na próxima?',reply:person.chapter.proof+' Na próxima eu tento trazer uma testemunha também.'}];
    return [{id:'listen',label:'O que eu posso melhorar no drink?',reply:result.empty?'Primeiro, colocar a bebida no copo. O único exagero que veio desta vez foi a minha história.':result.extras?.length?'Entrou '+result.extras[0]+' fora do pedido. A aventura pode mudar; eu queria reconhecer o drink da comanda.':'Confira as medidas e o preparo. Eu volto com outra história, e você tenta um novo brinde.'},{id:'return',label:'Volte para mais uma história e um drink melhor.',reply:'Eu volto. E já vou avisando: '+person.chapter.next.toLowerCase()}];
  }
  window.BAR_REGULAR_GUESTS=[personFor()];
  window.BarRegulars={key:KEY,chapters:CHAPTERS.map((c,i)=>chapter(i+1)),chapter,personFor,beginVisit,completeVisit,dialogue,epilogue,getProgress:()=>{const s=read();return {completed:s.completed,nextVisit:s.active?.visit||s.completed+1,active:s.active?{...s.active}:null,lastOutcome:s.lastOutcome?{...s.lastOutcome}:null};}};
})();
