/* Correspondências diretas com as fotos de products. Não altera ingredientes ou receitas. */
window.BAR_PRODUCT_ASSETS = {
  'Vodka Verve': {key:'vodka-verve',src:'assets/products/vodka-verve.png',kind:'verve-refill',scale:.92,reference:'products/Vodka Verve.jpeg',bands:{top:'33%',left:'30.5%',width:'40%'}},
  'Gin Verve': {key:'gin-verve',src:'assets/products/gin-verve.png',kind:'verve-refill',scale:.92,reference:'products/Gin Verve.jpeg',bands:{top:'33%',left:'31%',width:'38%'}},
  'Whisky Verve': {key:'whisky-verve',src:'assets/products/whisky-verve.png',kind:'verve-refill',scale:.92,reference:'products/Whisky Verve.jpeg',bands:{top:'33%',left:'29.5%',width:'41%'}},
  'Rum Verve': {key:'rum-verve',src:'assets/products/rum-verve.png',kind:'verve-refill',scale:.92,reference:'products/Rum Verve.jpeg',bands:{top:'33%',left:'31%',width:'38%'}},
  'Rum Bacardi': {key:'rum-bacardi',src:'assets/immersive/rum-bacardi.png',kind:'spirit-bottle',scale:1,bands:{normalized:true,top:'23%',left:'32%',width:'36%'}},
  'Licor 43': {key:'licor-43',src:'assets/immersive/licor-43.png',kind:'spirit-bottle',scale:.82,bands:{normalized:true,top:'25%',left:'32%',width:'36%'}},
  'Xarope de Tangerina': {key:'syrup-tangerine',src:'assets/products/syrup-tangerine.png',kind:'fabbri-syrup',scale:.8,reference:'products/Xarope de Tangerina.jpeg',bands:{top:'36%',left:'34%',width:'32%'}},
  'Concentrado de Manga': {key:'mango-concentrate',src:'assets/products/mango-concentrate.png',kind:'small-bottle preshh-concentrate',scale:.72,reference:'products/Concentrado de Manga.jpeg',bands:{top:'40%',left:'31%',width:'38%'}},
  'Bitter': {key:'bitter-san-basile',src:'assets/products/bitter-san-basile.png',kind:'small-bottle',scale:.44,reference:'products/Bitter.png',description:'Bitter aromático San Basile · garrafinha de 150 ml',bands:{normalized:true,top:'28%',left:'22%',width:'56%'}},
  'Tequila blanco': {key:'tequila-el-jimador',src:'assets/products/tequila-el-jimador.png',kind:'spirit-bottle',scale:1,reference:'products/Tequila El Jimador.png',description:'Tequila El Jimador blanco',bands:{normalized:true,top:'26%',left:'31%',width:'38%'}},
  'Xarope de Cranberry': {key:'syrup-cranberry',src:'assets/products/syrup-cranberry.png',kind:'fabbri-syrup',scale:.8,reference:'products/Xarope de Cramberry.png',description:'Xarope Fabbri Mixybar Cranberry',bands:{normalized:true,top:'20%',left:'32%',width:'36%'}},
  'Xarope melão': {key:'syrup-melon',src:'assets/products/syrup-melon.png',kind:'fabbri-syrup',scale:.8,reference:'products/Xarope de Melão.png',description:'Xarope Fabbri Mixybar Melão',bands:{normalized:true,top:'20%',left:'32%',width:'36%'}},
  'Água com gás': {key:'sparkling-water',src:'assets/products/sparkling-water.png',kind:'small-bottle',scale:.67,reference:'products/Água com Gás.png',description:'Água com gás Fonte Life · garrafinha de 510 ml',bands:{normalized:true,top:'18%',left:'25%',width:'50%'}},
  'Tônica St. Pierre': {key:'pink-lemonade',src:'assets/products/pink-lemonade.png',kind:'small-can',scale:.52,reference:'products/Pink Lemonade.jpeg',description:'Pink Lemonade St. Pierre · lata de 270 ml',bands:{normalized:true,top:'15%',left:'18%',width:'64%'}},
  'Vermouth rosso': {key:'vermouth-rosso',src:'assets/products/vermouth-rosso.png',kind:'spirit-bottle',scale:.98,reference:'products/Vermouth Rosso.png',description:'Vermouth Cinzano Rosso',bands:{normalized:true,top:'24%',left:'32%',width:'36%'}},
  'Cachaça Giuseppe': {key:'cachaca-giuseppe',src:'assets/products/cachaca-giuseppe.png',kind:'spirit-bottle',scale:.98,reference:'products/Cachaça Giuseppe.png',description:'Cachaça Giuseppe de alambique',bands:{normalized:true,top:'29%',left:'30%',width:'40%'}},
  'Licor de laranja': {key:'orange-liqueur',src:'assets/products/orange-liqueur.png',kind:'spirit-bottle',scale:.98,reference:'products/Licor de Laranja.png',description:'Licor de Laranja Triple Sec San Basile',bands:{normalized:true,top:'22%',left:'30%',width:'40%'}},
  'Licor de café': {key:'coffee-liqueur',src:'assets/products/coffee-liqueur.png',kind:'spirit-bottle',scale:.98,reference:'products/Licor de Café.png',description:'Licor de Café San Basile · 700 ml',bands:{normalized:true,top:'28%',left:'31%',width:'38%'}},
  'Café expresso': {key:'espresso-cup',src:'assets/products/espresso-cup.png',kind:'espresso-cup',scale:.24,reference:'products/Café Espresso.png',description:'Café espresso · xícara de vidro',bands:{normalized:true,top:'77%',left:'46%',width:'28%'}}
};
/* Garrafas da casa: vidro em PNG e conteúdo dinâmico sob os reflexos e o rótulo. */
(() => {
  const names=new Set(window.BAR_RECIPES.flatMap(r=>r.ing.map(i=>i[0])));
  for(const name of names){
    const batch=/^(Pre-batch|Preshh)\s*[—–-]/i.test(name);
    if(!batch&&!['Xarope gengibre','Xarope simples','Limone','Suco de limão','Albumina'].includes(name))continue;
    window.BAR_PRODUCT_ASSETS[name]={key:batch?'house-prebatch':'house-base',src:'assets/products/house-bottle-front.png',kind:'house-preparation',scale:batch ? .96 : .9,dynamicLabel:true,dynamicLiquid:true,bands:{normalized:true,top:'52%',left:'8%',width:'84%'}};
  }
})();
