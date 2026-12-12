/* Ramon: um pedido com whisky e uma preferência que o drink nunca muda. */
(() => {
  'use strict';
  const ramon={
    id:'ramon',name:'Ramon',vibe:'Whisky no pedido, Patanegra no coração',patience:1.1,image:'assets/customers/ramon-v2.png',
    acceptsRecipe:recipe=>recipe.ing.some(([name])=>/^whisk(?:y|ey)\b/.test(BarEngine.norm(name))),
    request:name=>'Boa noite! Hoje vou de '+name+'. Quando é para experimentar um drink, eu escolho um com whisky.',
    happy:'Esse drink ficou excelente, você caprichou! Mas vou ser sincero: ainda prefiro o Chopp Patanegra.',
    okay:'Ficou bom esse drink, gostei! Mas o meu preferido ainda é o Chopp Patanegra.',
    bad:'Valeu pelo drink, ele tem seu valor! Mas o meu coração continua com o Chopp Patanegra.',
    leave:'Hoje não deu para provar o drink. Vou atrás de um Chopp Patanegra e volto outra hora.',
    reaction(result){
      if(result.empty)return 'O copo está bonito, mas faltou o drink! Assim eu continuo preferindo o Chopp Patanegra.';
      return result.score>=95?this.happy:result.score>=65?this.okay:this.bad;
    },
    epilogue(result,receipt){
      if(receipt.timeout)return [{id:'farewell',label:'Na próxima eu sirvo seu drink a tempo.',reply:'Combinado! Na próxima volto pelo whisky. Hoje vou resolver a espera com um Chopp Patanegra.'}];
      if(result.empty)return [
        {id:'listen',label:'Na próxima vai ter bebida no copo.',reply:'Aí eu provo de verdade! Por enquanto, o Chopp Patanegra ganhou sem nem entrar na disputa.'},
        {id:'return',label:'Volte para experimentar o drink completo.',reply:'Eu volto. Whisky no pedido e Chopp Patanegra no coração, você já sabe.'}
      ];
      if(receipt.satisfied)return [
        {id:'toast',label:'Um dia o whisky ganha essa disputa.',reply:'Continue assim, porque o drink ficou ótimo! Mas o Chopp Patanegra ainda é o dono do meu coração.'},
        {id:'return',label:'Então na próxima vai de Patanegra?',reply:'Não prometo nada: seu drink está muito bom. Mas, se for para escolher, ainda prefiro o Chopp Patanegra!'}
      ];
      return [
        {id:'listen',label:'O que você ajustaria no drink?',reply:'O drink tem seu valor! Eu conferiria as medidas e o preparo da comanda. E, mesmo acertando tudo, já sabe: ainda prefiro o Chopp Patanegra.'},
        {id:'return',label:'Volte para mais uma rodada com whisky.',reply:'Eu volto, gostei da ideia do drink! Só não prometo trocar meu favorito: o Chopp Patanegra.'}
      ];
    },
    lore:{
      story:'Eu sempre digo que vou passar só para um Chopp Patanegra. Aí vejo um drink com whisky e penso: só para comparar. A comparação já virou tradição.',
      kind:'Agora você entendeu! Vamos dar uma chance ao whisky. Mas já aviso que a concorrência com o Patanegra é forte.',
      curt:'Tudo bem, eu espero o drink. Só não me peça para abandonar o Chopp Patanegra antes da degustação.',
      taste:'Pode seguir a receita da casa, com as doses e o preparo certinhos. Gosto dos drinks com whisky. A preferência pelo Patanegra eu guardo para o final.',
      after:'O drink ficou ótimo, gostei do capricho! Mas vou ser sincero: ainda prefiro o Chopp Patanegra.',
      waiting:'Pode organizar a bancada. Eu espero meu drink com whisky, sem esquecer do Patanegra.',
      labels:{accept:'Um drink com whisky saindo.',story:'Você veio pelo whisky ou pelo chopp?',taste:'Como você gosta do seu drink?',kind:'Vamos dar uma chance ao whisky.',curt:'Então era melhor ter ido tomar chopp.',leave:'Vou preparar a bancada. Já volto.'}
    }
  };
  window.BAR_RAMON_GUESTS=[ramon];
})();
