# Ramon · Whisky no pedido, Patanegra no coração

Personagem de ficção baseado nas quatro fotos fornecidas. O retrato transparente revisado, `ramon-v2.png`, foi criado com imagegen integrado usando as vistas de frente e de perfil. As quatro referências estão preservadas em `references/ramon-*.jpeg`, além da referência inicial `Ramon.jpeg` na raiz do projeto. O prompt e a lista de referências estão em `ramon-generation.json`.

Ramon participa dos turnos e só pede receitas cujo ingrediente cadastrado é whisky: **Old Fashioned, Manhattan, Whisky Sour e Mark Twain**. A escolha varia, sem repetir receitas dentro do mesmo turno. A composição de pré-batches não é presumida. O link `index.html?cliente=ramon` inicia um turno com ele primeiro.

## Chegada e conversa

**Ramon:** “Boa noite! Hoje vou de [drink]. Quando é para experimentar um drink, eu escolho um com whisky.”

**Você:** “Você veio pelo whisky ou pelo chopp?”

**Ramon:** “Eu sempre digo que vou passar só para um Chopp Patanegra. Aí vejo um drink com whisky e penso: só para comparar. A comparação já virou tradição.”

- **“Vamos dar uma chance ao whisky.”** Ele entra na brincadeira, e a afinidade aumenta uma vez.
- **“Então era melhor ter ido tomar chopp.”** Ele mantém o pedido, mas a afinidade diminui uma vez.
- **“Como você gosta do seu drink?”** Ele pede a receita da casa, com as medidas e o preparo da comanda.
- **“Um drink com whisky saindo.”** Começa o atendimento.
- **“Vou preparar a bancada. Já volto.”** Permite retomar a conversa sem reiniciar o pedido.

## Depois da degustação

**Resultado excelente:** “Esse drink ficou excelente, você caprichou! Mas vou ser sincero: ainda prefiro o Chopp Patanegra.”

**Resultado satisfatório:** “Ficou bom esse drink, gostei! Mas o meu preferido ainda é o Chopp Patanegra.”

**Resultado abaixo da meta:** “Valeu pelo drink, ele tem seu valor! Mas o meu coração continua com o Chopp Patanegra.” A simpatia não evita a perda de reputação nem concede gorjeta por um preparo ruim.

**Copo vazio:** “O copo está bonito, mas faltou o drink! Assim eu continuo preferindo o Chopp Patanegra.” Não há degustação nem recompensa.

**Saída por demora:** “Hoje não deu para provar o drink. Vou atrás de um Chopp Patanegra e volto outra hora.”

## Respostas ao comentário

**Você:** “Um dia o whisky ganha essa disputa.”

**Ramon:** “Continue assim, porque o drink ficou ótimo! Mas o Chopp Patanegra ainda é o dono do meu coração.”

**Você:** “Então na próxima vai de Patanegra?”

**Ramon:** “Não prometo nada: seu drink está muito bom. Mas, se for para escolher, ainda prefiro o Chopp Patanegra!”

Em um resultado ruim, perguntar o que ajustar leva às medidas e ao preparo; Ramon também retoma a piada. Os retornos de conversa não repetem gorjetas ou alteram a nota. Não foi adicionada uma receita de chopp ao jogo.
