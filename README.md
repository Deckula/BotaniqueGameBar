# Botanique · Game Bar

**Jogar online:** [Botanique Game Bar](https://deckula.github.io/BotaniqueGameBar/index.html). A publicação usa GitHub Pages a partir da raiz da branch `main`; `.nojekyll` mantém os arquivos estáticos sem processamento pelo Jekyll.

Abra **index.html** no Chrome, Edge ou Firefox. O jogo funciona sem servidor, internet ou instalação. Mantenha os arquivos JavaScript, CSS e a pasta `assets` junto do HTML.

As 28 receitas, as cores de identificação das garrafas e 26 fotos foram extraídas de `Guia_Drinks_Bar.html`. A caipirinha e o preparo do Moscow Mule foram atualizados conforme as orientações do usuário. O guia original não está nesta distribuição e não é necessário para jogar. Os clientes podem pedir qualquer clássico ou autoral; o seletor fica disponível no modo opcional **Praticar**.

A marca do cabeçalho usa o logo fornecido em `products/Botanique Logo.png`, restaurado com imagegen integrado em PNG transparente de 2178×722 pixels, mantendo o verde e o desenho das letras. A versão aplicada está em `assets/brand/botanique-logo.png`; referência e prompt estão em `assets/brand/manifest.json`. O enquadramento é feito no próprio HTML e o tamanho se adapta às telas de computador e celular, sem alterar o arquivo original. As capturas de conferência ficam em `qa/output/logo-1280.png`, `logo-768.png`, `logo-390.png` e `logo-320.png`.

## Entrar no bar

Ao abrir `index.html`, uma tela de carregamento com a marca e progresso real prepara os recursos antes de iniciar a partida. O catálogo é montado a partir dos registros do jogo: ambiente, garrafas, duas camadas dos copos, gelo, guarnições, utensílios, fotos das receitas, nove clientes e suas expressões, além dos sons e das fontes. Atualmente são **128 itens de preparação**, sem URLs duplicadas. As imagens são carregadas e decodificadas com uma fila de cinco por vez. As oito gravações e os efeitos gerados ficam preparados em silêncio; o som só é liberado na entrada e respeita a preferência de volume e silêncio salva.

Quando o carregamento termina, **Entrar em tela cheia** abre o jogo e solicita fullscreen no mesmo clique. O navegador exige um gesto do jogador para permitir essa mudança; não pode ser forçado automaticamente pela abertura de uma aba. **Jogar na janela** oferece a entrada normal. O botão **⛶** no cabeçalho alterna a tela cheia durante a partida, e **Esc** permite sair dela sem reiniciar o turno. Em navegadores sem fullscreen, a entrada aparece como **Entrar no Botanique**. Uma recusa do navegador mantém o jogo utilizável na janela.

Nenhum cliente, relógio ou gesto de preparo começa durante o loading. Uma imagem indisponível oferece **Tentar novamente**, recarregando apenas os itens que falharam, ou **Entrar mesmo assim**. Se faltar um módulo do jogo ou uma folha de estilo, a tela oferece **Recarregar o bar**. O jogo continua funcionando diretamente por `file://`, sem buscar arquivos com `fetch` e sem exigir servidor.

## Um turno no Botanique

O jogo abre com um cliente no balcão, retrato e conversa no estilo RPG. O elenco tem nove personagens: Marina, Davi, Helena, Rafa e Marcos, mais Jean, Camila · Paladar crítico, Deivid e Ramon. Cada um tem história, preferências e respostas próprias. Cinco deles aparecem em cada turno. Escolha uma resposta clicando ou usando **1, 2 e 3**. A fala aparece aos poucos; a seta revela o texto inteiro. Você pode aceitar o pedido diretamente, conhecer a história do cliente ou perguntar sobre o drink. Ao sair da conversa antes de aceitar, clique no retrato para conversar novamente.

Acolher ou apressar o cliente muda a afinidade, sua paciência e a gorjeta possível. Repetir as mesmas respostas não acumula vantagens. Nos pedidos livres, o relógio começa quando o pedido é aceito ou o preparo é iniciado. Dicas e consultas ficam opcionais; o jogador continua livre para errar e avançar no preparo.

A meta do turno é atender **cinco clientes e conquistar R$ 35 em gorjetas**, mantendo a reputação. Os clientes originais ficam satisfeitos a partir de 65 pontos; Jean exige 80 e Camila · Paladar crítico, 85. A exigência aparece antes de aceitar o pedido. Bom preparo, agilidade, afinidade e atendimentos consecutivos rendem gorjetas. Um cliente insatisfeito ou que perde a paciência custa uma das três chances da casa. Depois da degustação, escolha sua resposta ao comentário do cliente; ele retoma a conversa sem repetir a recompensa.

O turno termina ao atender os cinco clientes ou perder as três chances. O fechamento mostra gorjetas, meta, histórico, melhor sequência e recorde salvo no navegador. A pausa, o guia e a aba oculta suspendem o relógio. Recomeçar o drink mantém o tempo restante do mesmo cliente. **Praticar** permite escolher qualquer receita sem relógio ou impacto no turno.

### Paciência e expressões

Quando aprova o drink, o cliente comemora com um pequeno aceno animado e corações e brilhos ao redor do retrato. A comemoração acontece uma única vez na entrega, usando a satisfação real de cada personagem, inclusive as exigências de Jean e Camila. Drinks reprovados e pedidos que expiram não disparam o efeito. Com movimento reduzido, ficam o sorriso e a indicação de aprovação, sem movimento ou partículas.

A barra de paciência acompanha o tempo real: **verde** acima de 65%, **amarelo** até 38%, **laranja** até 18% e **vermelho** no fim. Ela tem marcas de referência, brilho e contagem regressiva mais visível. No vermelho, pulsa; nos últimos 10%, o ritmo aumenta. Dois avisos sonoros curtos sinalizam a entrada nas faixas laranja e vermelha, uma única vez por cliente. Pausa, consultas, som desativado e tutorial são respeitados. Com movimento reduzido, a cor e o texto comunicam a urgência sem pulsar.

Os nove clientes têm microexpressões de atenção, impaciência e espera no limite, acompanhadas por falas próprias. Na entrega, o rosto muda para aprovação entusiasmada, sorriso discreto ou decepção conforme a avaliação real; os críticos mantêm suas exigências. Um bom drink ainda pode conquistar um cliente impaciente. O tutorial mantém o olhar tranquilo e a barra cheia; o modo Praticar continua sem relógio.

As **54 variações de expressão** foram geradas com imagegen integrado, usando os nove retratos do jogo como referência e preservando os PNGs originais. Estão em `assets/customers/expressions/`, em nove folhas PNG transparentes de seis quadros. O manifesto nessa pasta registra prompts completos, referências, transparência e hashes. O navegador recorta os quadros por fundo, mantendo as proporções e isolando os retratos vizinhos sem alterar os arquivos. Não depende de propriedades experimentais de recorte de imagem. Cada folha é carregada uma vez ao chegar o respectivo cliente; falhas de imagem preservam o retrato original.

Abra **assets/customers/expressions/index.html** para experimentar o tempo de espera e as reações dos nove clientes fora de uma partida.

### Aprender nas duas primeiras comandas

Os **dois primeiros atendimentos de cada turno** têm tutorial com contorno fino que acompanha a silhueta das artes transparentes e instruções curtas junto da bancada. O objeto a pegar cintila em dourado, com dois pequenos reflexos junto das bordas; o destino recebe um contorno discreto. O destaque usa o alfa dos PNGs e SVGs, acompanhando copos, garrafas, dosador, tampa e utensílios sem desenhar caixas ao redor deles. O guia se adapta ao pedido sorteado e acompanha conversa, escolha do copo, resfriamento, borda de sal, garrafas, dosador, destino das doses, gelo, mistura, coagem, guarnição e entrega. A prateleira aproxima o próximo item esperado sem esconder as escolhas erradas.

O primeiro e o segundo pedidos aparecem como **1/2** e **2/2** no guia. Enquanto ele está ativo, a paciência fica pausada para aprender sem pressa. A partir do terceiro cliente, os brilhos desaparecem e o relógio funciona normalmente. A avaliação e as consequências dos erros continuam valendo em todos os pedidos; o tutorial não executa ações nem bloqueia o avanço do jogador.

O guia diferencia montagem no copo, coqueteleira, mixing glass, batida seca seguida de gelo, maceração, medidas de açúcar, bitter em dashes e pré-batches de completar. O botão **×** junto da orientação dispensa o tutorial; a escolha fica salva no navegador. Em **Como jogar**, é possível reativá-lo para os dois primeiros pedidos. A preferência de movimento reduzido mantém o contorno estático e oculta as cintilações. Os reflexos se recolhem durante o arraste, a dosagem e a mistura e acompanham a posição real dos objetos quando estão na bancada. O modo Praticar continua livre.

Os nove retratos estão em `assets/customers/`, em PNG transparente, com prompts completos em `assets/customers/manifest.json`. Jean, Camila · Paladar crítico, Deivid e Ramon foram criados com imagegen integrado a partir de `Jean.jpeg`, `Camila.jpeg`, `Deivid.jpeg` e `Ramon.jpeg`, mantendo as fotos fornecidas e os cinco retratos anteriores. As histórias são ficcionais.

As fotos pessoais de referência ficam somente na cópia local, fora do versionamento; os retratos gerados usados pelo jogo acompanham o repositório. Perfis do navegador e resultados temporários em `qa/output/` também ficam fora da publicação.

Abra **assets/customers/index.html** para ver os dois novos retratos, experimentar as falas e iniciar um turno com Jean ou Camila como primeiro cliente. Os roteiros completos estão em `assets/customers/roteiros.md`; a fonte das ramificações fica em `critical-guests.js`. Eles também participam do sorteio normal dos turnos. Jean comenta dosagem e técnica; Camila prioriza guarnição, apresentação e equilíbrio. As críticas citam erros reais do preparo. Boa conversa ajuda na paciência e na gorjeta, mas não reduz a nota mínima. Um resultado a partir de 95 rende R$ 2 extras para esses clientes, uma única vez por pedido.

### Ramon: whisky e Chopp Patanegra

Ramon entra no sorteio normal dos turnos e pode abrir o bar. Ele sempre pede uma receita que tenha whisky cadastrado como ingrediente: **Old Fashioned, Manhattan, Whisky Sour ou Mark Twain**. Os pedidos com preferência são reservados antes de distribuir as outras receitas, mantendo os cinco clientes e os cinco pedidos distintos. Nenhuma composição de pré-batch foi inferida. No modo Praticar, Ramon também só aparece em prévias compatíveis com sua preferência.

Ele conversa sobre dar uma chance ao whisky, elogia o drink ao final e admite que ainda prefere o **Chopp Patanegra**. O jogador pode responder à comparação. A simpatia do personagem não muda a nota, as gorjetas ou a perda de reputação por erros; se o copo estiver vazio ou o atendimento atrasar, a fala reconhece que a degustação não aconteceu. A piada não adiciona uma receita de chopp ao cardápio.

Abra **assets/customers/ramon.html** para conhecer o retrato, experimentar as falas e iniciar um encontro com ele primeiro; o acesso direto ao jogo é **index.html?cliente=ramon**. Os roteiros estão em `assets/customers/ramon-roteiros.md` e a fonte em `ramon.js`. O retrato revisado `assets/customers/ramon-v2.png` tem 1024×1536 pixels, com transparência real, e foi criado com imagegen integrado em 06/12/2026 a partir das quatro fotos de frente e de perfil fornecidas. As referências ficam em `assets/customers/references/`; o prompt e a lista das imagens estão em `assets/customers/ramon-generation.json` e no manifesto dos retratos. O primeiro retrato e seu prompt foram preservados em `ramon.png` e `ramon-generation-v1.json`.

### Os causos do Deivid

Deivid é cliente da casa: aparece uma vez em cada turno de cinco pedidos, em uma posição sorteada entre os três primeiros atendimentos, inclusive na abertura. Se o sorteio o colocar mais tarde, ele é antecipado para o terceiro atendimento para chegar antes de um possível encerramento por três falhas. Os outros quatro continuam sorteados, sem repetir personagens no turno. Abra **index.html?cliente=deivid** para garantir que ele seja o primeiro cliente.

Cada atendimento encerrado libera uma história maior na próxima visita. São **doze causos escritos**, de uma bandeja salva em um carrinho de feira a uma rodada para o universo inteiro, ligados por uma bailarina e um guardanapo que viram provas cada vez menos convincentes. Depois do décimo segundo, a escala das aventuras continua crescendo. Há escolhas próprias para ouvir, pedir provas, questionar a versão ou entrar na brincadeira. Perguntas curiosas não tiram afinidade; acolher ou cortar o assunto tem as consequências habituais do diálogo.

O progresso fica salvo no navegador, em `botanique-deivid-v1`. A visita avança uma única vez ao servir o pedido ou quando ele vai embora por demora. Reabrir a conversa, aceitar o pedido, recomeçar o drink, recarregar ou abandonar o turno mantém o causo pendente. Praticar e navegar na prévia não avançam as visitas. Ao voltar, ele também lembra se gostou do último drink ou se saiu antes de recebê-lo. Se o navegador bloquear o armazenamento, a sequência continua durante a sessão aberta.

Abra **assets/customers/deivid.html** para ver o retrato, percorrer as histórias e iniciar um encontro. Os roteiros completos estão em `assets/customers/deivid-roteiros.md`, com os doze capítulos também em `deivid-stories.json`. O novo `deivid.png` tem 1024×1536 pixels e transparência real; foi gerado com imagegen integrado em 15/11/2026, baseado em `Deivid.jpeg`. O prompt completo e a referência estão em `assets/customers/deivid-generation.json` e no manifesto dos retratos.

A bancada se organiza em cinco etapas: **copo → doses → mistura → coagem → toque final**. Começa com a cristalaria; na dosagem, o estoque completo fica em uma prateleira horizontal compacta. Mistura e coagem recolhem a prateleira e o dosador, liberando a bancada. A finalização mostra as guarnições. As receitas montadas no copo seguem apenas as etapas necessárias.

A garrafa selecionada aparece ampliada ao lado do dosador, com a base dos dois alinhada à bancada. O par tem espaço próprio na etapa de doses; a altura se adapta ao espaço da tela e mantém as proporções de cada embalagem. Ao pegar uma garrafa grande da bancada, sua escala é preservada durante o arraste.

**Copo, coqueteleira e mixing glass ficam disponíveis juntos no cenário**, sem clicar para selecionar um modo. Vire o dosador diretamente em qualquer um dos três. Cada recipiente conserva seus próprios ingredientes, gelo, tampa e progresso; usar outro não move a bebida automaticamente. Leve a bailarina ao copo ou ao mixing glass, encaixe a tampa na coqueteleira e pegue seu corpo para bater. Para transferir a bebida entre utensílios, pegue pela lateral e incline sobre o destino. A avaliação considera o conteúdo efetivamente servido no copo.

A receita fica **sempre visível durante o preparo**, com o copo, os ingredientes, suas quantidades e a guarnição original. A comanda ocupa a lateral no desktop e fica compacta acima da bancada no celular, sem abrir uma janela sobre os utensílios. **Uma espiada na receita** continua disponível para consultar o modo de preparo completo. As instruções e os controles alternativos ficam em **Usar botões como alternativa**. O jogador decide quando avançar, mesmo faltando ingredientes, gelo ou tempo de mistura. A bandeja de utensílios acompanha a etapa e oferece escolhas além das pedidas na receita. **Só as do pedido** é uma ajuda opcional para filtrar garrafas e guarnições.

A comanda só marca a dose como concluída quando a quantidade entra na margem aceita pela avaliação. Doses incompletas aparecem em tom âmbar; excessos, em vermelho. Passar o mouse sobre a linha mostra quanto já foi servido. Nos pré-batches de completar, a marcação depende do nível correto no copo. O dosador também reconhece a troca leve entre suco de limão e Limone e soma as duas bases ao informar o que falta.

Adicionar gelo de serviço mantém o utensílio, o conteúdo e o progresso do preparo, inclusive depois de coar. Abrir ajuda, receitas, pausa ou ajustes de som interrompe os gestos e a dosagem em andamento. Restaurar o jogo pelo histórico do navegador retoma as animações e os controles, sem continuar automaticamente a ação que estava sendo segurada.

É possível usar a garrafa, o copo, o utensílio ou a guarnição errados, dosar demais ou de menos, esquecer ingredientes, macerar fora de ordem, colocar gelo no dry shake, bater a coqueteleira aberta e verter sem coador. O jogo registra o preparo e explica os erros ao servir, com desconto na nota. O estoque, as etapas e os gestos continuam disponíveis; nenhuma comanda exige acertar para chegar à avaliação. Um copo sem bebida recebe zero.

**Suco de limão e Limone têm uma tolerância especial no jogo:** trocar um pelo outro desconta somente **2 pontos**, sem somar as penalidades de ingrediente ausente e garrafa extra. A dosagem continua valendo: se ambos forem usados, seus volumes são somados para avaliar a quantidade de base cítrica. Falta ou excesso de líquido ainda reduz a nota. O jogo conserva os ingredientes realmente servidos e informa a troca na avaliação; a receita exibida mantém o ingrediente e a medida originais. Acrescentar uma dessas bases a um drink que não pede nenhuma delas continua sendo ingrediente extra.

O dosador conserva a quantidade real de cada ingrediente, inclusive ao trocar de garrafa antes da transferência. Virar a dose sobre a tampa fechada derrama o conteúdo. Uma dose deixada no dosador ao servir conta como desperdício. Drinks montados no copo aguardam a decisão do jogador de finalizar, permitindo alterar a dosagem e acrescentar ingredientes.

Bater a coqueteleira aberta retira o líquido derramado da mistura, mantendo as proporções dos ingredientes que restam. O volume mostrado, as doses avaliadas e o desperdício passam a refletir essa perda real. Fechar a tampa impede novas perdas; trocar de recipiente não recupera o que caiu fora.

As 13 guarnições aparecem no copo escolhido, incluindo combinações de guarnições, espumas e gotas. Cascas, cítricos, folhas e sal ficam na borda; cerejas, espumas e gotas acompanham o nível da bebida. A espuma respeita as laterais do copo. A coqueteleira fechada usa uma imagem inteira, com tampa e corpo movendo-se juntos no shake. A tampa continua arrastável para abrir, encaixar novamente e fazer a coagem.

## Artes a partir das fotos

Foram recriadas **32 embalagens e recipientes** com imagegen integrado a partir das fotos de `products`, em PNG transparente. As imagens estão em `assets/products/`; a comparação com os originais fica em **assets/products/index.html** e as referências e prompts registrados em `assets/products/manifest.json`. As dez artes mais recentes e seus prompts também estão em `assets/products/additions.json`.

Dezessete artes estão aplicadas ao jogo: Vodka, Gin, Whisky e Rum Verve, Tangerina, Manga, Bitter San Basile, Tequila El Jimador, Cranberry Fabbri, Melão Fabbri, Água com gás Fonte Life, Pink Lemonade St. Pierre em lata, Vermouth Cinzano Rosso, Cachaça Giuseppe, Licores de Laranja e de Café San Basile e café espresso em xícara de vidro. Por indicação do usuário, a lata de Pink Lemonade é a arte do ingrediente Tônica St. Pierre. Bacardi e Licor 43 reutilizam suas imagens de `assets/immersive/`, agora com o enquadramento proporcional dos demais produtos.

As imagens são enquadradas pelo conteúdo visível, com as mesmas proporções na prateleira, bancada e durante o arraste. Bitter tem 44% da altura de referência, manga 72%, água 67%, lata 52%, xícara 24%, Licor 43 82% e xaropes Fabbri 80% (Tangerina, Cranberry e Melão); a Bacardi tem a mesma altura da tequila (100%), próxima à cachaça (98%). São proporções visuais do jogo. As faixas preservam as cores e a ordem da visualização de esquema. Fotos originais e assets anteriores foram preservados; `assets/products/geometry.js` registra os limites alfa para enquadramento em CSS, sem editar os PNGs.

Os 14 pré-batches e Preshh usam a mesma escala de 96% da altura de referência, com a base alinhada às outras garrafas. Cinco bases da casa usam 90%. O novo `assets/products/house-bottle-front.png`, gerado com imagegen integrado, preserva o rótulo opaco e deixa o interior do vidro transparente. Vidro e líquido são desenhados no mesmo SVG, com as mesmas coordenadas e recorte, sem receber as dimensões genéricas dos desenhos da prateleira. A cor muda sem tingir o papel, o bico ou os reflexos. Referência e prompt completo estão em `assets/products/house-bottle-manifest.json`.

`assets/products/liquid-profiles.js` registra as 19 cores informadas para os pré-batches, xaropes, limone, suco de limão e albumina. As cores do conteúdo são independentes das faixas de identificação dos rótulos. A mesma paleta acompanha a garrafa, o fio de líquido, o dosador e o recipiente de preparo, respondendo às quantidades realmente usadas quando há mistura. “Sunser” corresponde ao Sunset existente no jogo. A comparação visual fica em `qa/output/batch-colors-catalog.png`.

Foram produzidos **14 assets com o gerador de imagens integrado**: o ambiente, 10 garrafas e 3 utensílios. Eles estão em `assets/immersive/`; os prompts completos e a relação dos arquivos estão em `assets/immersive/manifest.json`. As garrafas de pré-batch e xarope recebem o nome exato do ingrediente sobre o rótulo. As fitas preservam a identificação do guia. A coqueteleira tem tampa móvel; o mixing glass mostra a mistura e o gelo; a garrafa é levada ao dosador para servir a dose, e o dosador cheio é arrastado até o recipiente para transferi-la.

## Novas imagens dos utensílios

A coqueteleira usa três PNGs registrados no mesmo enquadramento: fechada, corpo aberto e tampa. Durante a batida, uma fotografia completa se move junto da área de pega da tampa, sem separar a arte. Abrir troca para a imagem com interior visível e deixa a tampa solta. Os dosadores de 30 e 60 ml têm imagens próprias com a medida correspondente voltada para cima. O líquido aparece somente na boca do dosador, mantendo o corpo de aço opaco; segurar, soltar e transferir continuam controlando a dose real.

O mixing glass recebeu duas novas camadas PNG, com líquido e gelo entre elas. Bailarina, macerador, strainer, peneira, pá e prato de sal mantêm os PNGs já integrados em `assets/utensils/`. As sete novas artes estão em `assets/realistic/tools/`; `manifest.json` guarda os prompts e referências. Abra **assets/realistic/tools/index.html** para conferir e baixar os utensílios. As imagens anteriores foram preservadas.

## Como jogar

As garrafas estão agrupadas em **Destilados, Licores & bitters, Pré-batches, Xaropes, Sucos & bases e Complementos**, bem próximas na prateleira. Ao passar o mouse ou navegar com Tab, a garrafa sobe à frente das vizinhas e exibe seu nome e categoria. A busca aceita também o nome da categoria; o filtro do pedido mantém os grupos correspondentes.

O mixing glass começa **vazio e sem bailarina**, com duas camadas PNG transparentes, como a cristalaria. O minigame da bailarina funciona tanto no **mixing glass quanto no próprio copo de serviço**, incluindo taças e canecas. Leve a bailarina da bandeja ao recipiente para abrir o desafio: segure o cabo e desenhe círculos seguindo o guia. Mesmo nas montagens sem tempo de mistura definido, arrastar a bailarina ao copo abre o desafio de 3 segundos. O traçado mostra a volta em andamento, conta as voltas completas e libera o progresso enquanto você continua circulando. Parar, soltar, cruzar o centro ou fazer movimentos retos interrompe o avanço. É possível girar em qualquer sentido; mantenha o sentido durante cada volta. O vidro permanece firme no balcão, e o guia acompanha o recipiente escolhido.

A bailarina entra suavemente no recipiente e acompanha os círculos com uma órbita curta, inclinação, giro do cabo e variação discreta dos reflexos. A ponta fica dentro do vidro, tanto no copo quanto no mixing glass. Ao soltar ou parar o gesto, ela pousa na posição de descanso. O controle alternativo de segurar para mexer também mostra a animação; a preferência de movimento reduzido diminui o deslocamento e retira a variação dos reflexos.

Foram gerados **oito PNGs com imagegen integrado**, com transparência alfa: duas camadas do mixing glass, bailarina, macerador, coador Hawthorne, peneira fina, prato de sal e pá de gelo. Estão em `assets/utensils/`, com os prompts completos em `assets/utensils/manifest.json` e a verificação de transparência em `assets/utensils/alpha-info.json`. As imagens originais foram preservadas sem edição raster; o jogo faz o enquadramento pelo conteúdo e desenha gelo e líquido entre as camadas do vidro.

Os objetos da bancada agora são os controles principais. Mouse, caneta e toque usam os mesmos gestos.

1. Na cristalaria, arraste o copo até o tapete. O preparo começa quando o copo é colocado. Para resfriar, leve o copo vazio ao balde de gelo. Os três recipientes recebem as doses e o gelo diretamente, sem seleção prévia. É possível manter bebidas distintas na coqueteleira, no mixing glass e no copo; a transferência acontece ao verter um no outro. A passagem de uma bebida pela coqueteleira mantém a exigência de coagem dupla para essa bebida, inclusive se ela for transferida ao mixing glass.
2. Pegue uma garrafa na prateleira ou a garrafa já separada ao lado do dosador. Leve-a sobre o dosador e mantenha nessa posição para servir a 20 ml por segundo. Afaste ou solte para parar. Ingredientes com instrução **Completar** são servidos diretamente no copo, a 32 ml por segundo. Nos pré-batches prontos, o copo recebe primeiro o gelo; depois a garrafa completa o drink até a marca.
3. Pegue o dosador cheio, leve-o até o recipiente e solte para virar a dose. As receitas montadas no copo já começam com o próprio copo de serviço como recipiente, incluindo Moscow Mule e Mania de Você. No Moscow Mule, vire as doses de vodka, suco de limão e xarope de gengibre diretamente na caneca com gelo; complete com água com gás e leve a bailarina à mesma caneca para mexer em círculos antes da finalização, sem etapa de coagem. Ao soltar fora do recipiente, o dosador volta ao lugar sem perder a dose. Para doses maiores, repita as transferências. Os dosadores de 30 e 60 ml continuam disponíveis na alternativa por botões.
4. Arraste a pá de gelo ou o gelão da bandeja para o copo ou para o utensílio aberto. O gelo comum leva uma porção de vários cubos; o gelão é uma única peça grande. O gelo de serviço e o gelo de preparo são separados. Arraste o sal para o copo vazio quando a receita pedir meia borda.
5. Encaixe a tampa arrastando-a sobre a coqueteleira. Pegue pelo corpo e balance de um lado para o outro. O utensílio segue a mão com inclinação e amortecimento; ao soltar, pousa no balcão e o tempo para. Para abrir, puxe a tampa para fora.
6. No mixing glass, leve a colher ao recipiente e arraste o cabo em círculos. Somente a colher e a mistura se movimentam; o vidro permanece no lugar. Nos drinks montados no copo, a colher aparece no próprio copo de serviço.
7. A caipirinha começa no copo: coloque o limão, **3 bailarinas de açúcar cristal branco** e **20 ml de xarope de açúcar** (xarope simples). Cada arraste da bailarina de açúcar acrescenta uma medida; a bandeja conta de 0/3 a 3/3. Leve o macerador ao copo e pressione para baixo e levante seis vezes. Então adicione gelo, **50 ml de Cachaça Giuseppe** e mexa em círculos com a bailarina. O açúcar é contado em bailarinas, sem conversão para mililitros, e a avaliação verifica a quantidade e a ordem do preparo. Nas receitas com dry shake, complete a primeira batida sem gelo; abra, coloque gelo, tampe e faça a segunda batida.
8. Tudo que passar pela coqueteleira pede **coagem dupla: strainer no utensílio + peneira fina sobre o copo**. No mixing glass, apenas o strainer é suficiente. Leve o utensílio preparado ao copo e incline para servir. O botão de servir também usa os coadores realmente encaixados. É possível servir sem as peças corretas, com desconto na avaliação.
9. Arraste as guarnições do estoque para o copo. Deslize o drink até a marca **servir** para entregá-lo e receber a avaliação.

**Jogar um turno** recebe pedidos dos clientes; **Praticar** permite selecionar livremente uma receita. Os modos ficam na comanda. Pontos, recordes e quantidade servida ficam salvos no navegador.

Para jogar sem arrastar, abra **Usar botões como alternativa**. Todas as ações continuam disponíveis por botões; Tab navega e Espaço/Enter aciona os controles. Segure a tecla nos controles de dosagem e mistura. Escape cancela o objeto na mão. As instruções aparecem conforme a etapa do preparo.

## Vidro, gelo e líquidos

Na caipirinha, adicionar um limão cortado coloca seis pedaços visíveis dentro do copo, usando o PNG realista de limão já existente. Os pedaços caem no fundo, ficam mais comprimidos durante os seis movimentos de maceração e permanecem visíveis entre o líquido e os cubos de gelo até a entrega. As camadas respeitam o recorte interno do vidro e o conteúdo do próprio recipiente.

Os seis modelos de copo usam **duas fotografias geradas em PNG transparente**: uma atrás e outra à frente do líquido. A frente preserva os reflexos do vidro e tem o centro transparente. Entre as imagens, o jogo desenha o líquido com nível variável, recortado no interior de cada copo. A borda, a base, a haste e a alça vêm das imagens realistas; as imagens não se deformam quando o volume muda.

Foram produzidos **27 PNGs com imagegen integrado**: 12 camadas dos copos, dois cubos de gelo, um gelão e 12 guarnições. A casca usada para o aroma de laranja reutiliza a imagem da casca de laranja, totalizando as 13 opções do jogo. Todos os arquivos estão em `assets/realistic/`, com transparência alfa verificada; referências, prompts completos e dimensões ficam em `assets/realistic/manifest.json`. As artes anteriores foram preservadas. Abra **assets/realistic/index.html** para comparar os copos, ajustar o nível, trocar a cor do líquido, ocultar cada camada e baixar os PNGs.

O gelo comum aparece como uma porção de 4 a 9 cubos, conforme o formato do copo; o gelão permanece uma peça grande. A pá carrega vários cubos e, ao soltá-la, eles caem e se acomodam dentro do recipiente. A pá, a queda e o gelo dentro do copo usam os mesmos PNGs, alternando os dois cubos para variar as faces. As guarnições em PNG aparecem no estoque, na mão, no copo e na entrega. A condensação e as ondulações são sobreposições discretas do jogo.

O nível do líquido acompanha o volume e o formato da taça. A cor e a transparência respondem aos ingredientes realmente usados, inclusive no dosador e no fio de líquido. Essas cores são aproximações visuais, sem alterar as receitas ou inferir a composição dos pré-batches. Líquidos reagem à dosagem e à colher com ondulações; água com gás e tônica exibem bolhas finas. O mixing glass usa as mesmas camadas de gelo e líquido. A entrega preserva o copo, o gelo e as guarnições escolhidos.

As quantidades desenhadas de cubos são uma representação visual da porção de gelo existente no jogo. Capacidades, deslocamento pelo gelo e avaliação continuam definidos em `engine.js`. A preferência de movimento reduzido é respeitada.

## Pré-batches completados no copo

**Aperol Spritz, Pammy, Tropical, Pomar da Serra, Amor e Amora, Sunset e Brisa da Serra** são preparados diretamente no copo. O jogo já seleciona esse utensílio nesses pedidos. Arraste o gelo, leve a garrafa até o copo e mantenha para completar, deixando espaço da borda. Não é preciso usar o dosador. Sunset e Brisa da Serra ainda pedem mistura leve com a colher; depois entra a guarnição.

A avaliação desses pedidos considera o nível de enchimento, o gelo, a mistura quando pedida e a guarnição. Servir pouco, encher demais ou escolher outra técnica continua possível e afeta a nota. As quantidades aproximadas originais continuam no guia e em `recipes.js`; o comportamento de completar é derivado das instruções de respeitar o limite ou deixar um dedo da borda. Pré-batches que entram na coqueteleira ou no mixing glass, como Old Mate, Bossa Rosa e Mangaço, continuam usando suas doses medidas.

## Som do bar

O som começa no primeiro clique, toque ou uso do teclado. O ícone de alto-falante liga ou silencia o jogo; o botão ao lado abre os ajustes de **volume geral, música, ambiente, bancada e diálogos**. As preferências ficam salvas no navegador, inclusive a opção de deixar o jogo silenciado.

`bar.mp3` e `bar2.mp3`, fornecidos pelo usuário em `assets/sounds/`, se alternam como música de fundo, em volume baixo. O controle de música começa em 18%, e a gravação usa um ganho adicional discreto. `people taliking.mp3` compõe o ambiente de conversas, em canal separado. Nas conversas com clientes, a música abaixa e os personagens mantêm os efeitos de voz no estilo RPG.

`enchendo.mp3` acompanha a dosagem no dosador; `enchendo copo.mp3` acompanha o líquido servido no copo e as transferências. `bitter.mp3` é usado em cada dash; `shaking.mp3` na coqueteleira; `mixing glass.mp3` na mistura com colher. As gravações de ações contínuas começam com o gesto e param ao soltar, pausar ou silenciar. Os demais objetos e sinais do jogo mantêm seus efeitos sintetizados.

As oito gravações originais foram preservadas. `assets/sounds/prepared/` contém versões com volumes equilibrados e trechos de ações sem os silêncios iniciais; as duas músicas mantêm a duração completa. `recordings.js` incorpora esses MP3s para funcionar offline ao abrir `index.html`, sem servidor ou requisições de rede. Referências, trechos, durações e hashes ficam em `assets/sounds/manifest.json`; `qa/build_sound_assets.py` recria os arquivos preparados. A troca de aba ou janela suspende o áudio; voltar ao jogo retoma a posição da música. Ajustar os volumes pausa o relógio do cliente e cancela gestos em andamento. O botão **Ouvir a bancada** permite testar o volume sem continuar o preparo. Navegadores sem Web Audio continuam executando o jogo com o som indisponível.

## Avaliação e adaptações do jogo

- Dosagem: 55 pontos. Técnica: 30. Guarnição: 15. Ingredientes extras e desperdício geram descontos.
- Tolerância das doses medidas em ml: ±2 ml ou ±5%, o que for maior; medidas aproximadas usam ±10%. Nos prontos completados diretamente, vale o nível no copo, com margem de 8% da capacidade. Dash e unidades precisam coincidir.
- **Completar** mantém a instrução do guia, sem atribuir ml à receita. A marca visual usa a capacidade ilustrativa do copo e o espaço ocupado pelo gelo. As capacidades são parâmetros de simulação, não especificações do guia.
- Misturas leves sem duração no guia usam 3 segundos ativos. A maceração usa 6 movimentos. São desafios de jogo.
- Os tempos indicados no guia foram mantidos: 12 segundos de batida, 8 + 8 segundos nos dry shakes e 10 ou 15 segundos no mixing glass.
- Pré-batches são preservados como ingredientes prontos. Nenhuma composição foi inferida.
- A foto do resultado é uma referência do guia. O desenho na bancada reflete o copo, gelo e guarnições escolhidos.

## Arquivos

- `index.html` e `style.css`: interface responsiva e bancada.
- `immersive.css`: cenário, prateleira, assets fotográficos e controles de jogo.
- `recipes.js`: dados extraídos do guia.
- `engine.js`: regras, estados e avaliação.
- `customers.js` e `customers.css`: clientes, paciência, gorjetas, reputação e encerramento do turno.
- `conversations.js` e `conversations.css`: diálogos de RPG, escolhas, histórias, afinidade e respostas após a degustação.
- `critical-guests.js`: Jean, Camila · Paladar crítico, roteiros, preferências e críticas relacionadas ao preparo real.
- `regular-guests.js`: Deivid, causos progressivos, escolhas de conversa e memória das visitas.
- `ramon.js`: preferência por receitas com whisky, conversas e comparação com o Chopp Patanegra após a degustação.
- `assets/customers/deivid.html`: prévia interativa dos causos, retrato e acesso direto ao encontro.
- `generated-tools.css` e `assets/realistic/tools/runtime.js`: novas artes dos utensílios, registro das camadas e boca do dosador.
- `boot.js` e o estilo inicial de `index.html`: carregamento real, fila de imagens, sons silenciosos, recuperação de falhas, início único e tela cheia por gesto.
- `game.js`: dosagem, estoque, interface e integração com as regras e os sons.
- `audio.js` e `audio.css`: trilha original, ambiente, efeitos dos utensílios, vozes de RPG, sincronização e ajustes de volume persistentes.
- `glassware.js` e `glassware.css`: composição das camadas PNG, cubos de gelo, guarnições, queda da porção, cor dos ingredientes, nível e movimento dos líquidos.
- `assets/realistic/runtime.js`: registro dos PNGs, posicionamento compartilhado das duas camadas e máscaras do interior dos copos.
- `interactions.js` e `interactions.css`: objetos arrastáveis, encaixes, gestos, retorno ao balcão e indicadores de preparo.
- `stages.css`: organização da bancada por etapa e estoque compacto.
- `recipe-comfort.css`: receita permanente durante o preparo, comanda compacta no celular e aviso de substituição leve.
- `customer-emotions.js` e `customer-emotions.css`: graus de paciência, sinais de urgência, recorte dos retratos e expressões ligadas à avaliação.
- `tutorial.js` e `tutorial.css`: duas primeiras comandas guiadas, planejamento dos gestos, contorno pela silhueta, cintilações, relógio de aprendizagem e opção de dispensar o guia.
- `bar-details.css`: grupos compactos de garrafas, destaque e identificação por hover/foco, utensílios e guia circular.
- `assets/utensils/runtime.js`: registro das oito imagens transparentes e geometria do mixing glass.
- `assets/products/game-assets.js`: correspondências entre fotos reais e ingredientes do jogo.
- `qa/boot_test.py`: carregamento antes da partida, progresso, 128 recursos, imagens e áudios preparados, fullscreen real, recusa, navegadores sem suporte, tentativa de recuperar arquivos, falha de módulos e telas de 320 a 1280 pixels.
- `qa/browser_test.py`: regressão das 28 receitas, alternativa por botões e layout.
- `qa/hands_test.py`: verificação de gestos reais de mouse e toque: dosagem, transferência, tampa, gelo, batida, colher, maceração, coagem, guarnição e entrega. Ambos usam Chrome headless sem dependências Python externas.
- `qa/stages_test.py`: fluxo das cinco etapas, garrafas do pedido, faixas, limites da tela em 1280×720, 390×844 e 768×844 e catálogo de artes.
- `qa/mistakes_test.py`: partidas com erros reais de ingredientes, dosagem, copo, utensílio, tempo, coagem, guarnição e ordem; composição do dosador e consequências na avaliação.
- `qa/visuals_test.py`: visibilidade das 13 guarnições nos seis copos; encaixe, abertura e movimento conjunto da coqueteleira em quatro tamanhos de tela, com mouse, toque e botão alternativo.
- `qa/customers_test.py`: turno real com cliente satisfeito, erro, abandono por demora, gorjetas, reputação e fechamento.
- `qa/conversations_test.py`: ramificações dos nove personagens, respostas por teclado, texto progressivo, afinidade, retomada da conversa e diálogo depois de servir.
- `qa/audio_test.py`: saída real de áudio, primeiro gesto, canais independentes, sincronização da dosagem e mistura, pausa, persistência, silêncio e telas menores.
- `qa/glassware_test.py`: seis copos, porções de gelo e gelão, materiais durante o arraste, queda dos cubos, líquido em movimento, carbonatação, entrega, celular e movimento reduzido. A captura `qa/output/glassware-materials.png` mostra os materiais ampliados.
- `qa/raster_test.py`: transparência real dos 27 PNGs, registro das camadas, catálogo interativo, sete pré-batches completados no copo, erros de enchimento e partidas de Brisa da Serra e Amor e Amora.
- `qa/bar_details_test.py`: categorias, busca, hover e foco, imagens dos utensílios, mixing glass vazio e minigame por círculos reais com mouse e toque, rejeição de movimentos retos, pausa e conclusão.
- `qa/scene_vessels_test.py`: três recipientes físicos simultâneos, ausência de modo de seleção, dose direta no mixing glass, conservação do conteúdo ao usar outro utensílio e telas de 320 a 1280 pixels.
- `qa/balloon_layout_test.py`: regressão da taça bojuda encolhida no preparo direto no copo; tamanho, alinhamento e posições entre gelo, dosagem, mistura e finalização, em telas de 320 a 1920 pixels.
- `qa/products_straining_test.py`: regras de coagem pela passagem real na coqueteleira, 28 receitas, novas referências, proporções de garrafas/lata/xícara, dosagem com a xícara e coagem por arraste.
- `qa/caipirinha_test.py`: receita corrigida, medidas de açúcar, erros de ordem, maceração, dosagem e mistura por gestos reais, resultado com nota máxima e bandeja em telas de 320 e 390 pixels.
- `qa/built_drinks_test.py`: receitas montadas no copo, Moscow Mule completo com dosagem e mistura na caneca, nota máxima, recipientes vazios, retorno de dose inválida e transferência por toque no celular.
- `qa/direct_vessels_test.py`: três destinos simultâneos para o dosador, ingredientes e gelo independentes, uso direto da tampa e bailarina, transferência entre utensílios, coagem dupla e toque no copo e no mixing glass.
- `qa/batch_colors_test.py`: 19 cores, transparência do vidro, rótulos opacos, proporções dos pré-batches, recorte e alinhamento do líquido no vidro, arraste, dosador, fio e copo, além de telas pequenas e comparação visual das cores.
- `qa/critical_guests_test.py`: retratos, nove identidades, ramificações, afinidade, exigências de 80/85, gorjetas e encontros reais com os dois críticos.
- `qa/ramon_test.py`: nove nomes únicos, sorteios com whisky obrigatório, reserva de receitas sem repetição, diálogos, Old Fashioned com nota máxima, elogio e preferência por Patanegra, copo vazio, demora e telas de 320 a 1280 pixels.
- `qa/deivid_test.py`: recorrência em turnos reais, causos progressivos, provas e contradições, memória após recarregar, proteção contra avanço duplicado, prévia, armazenamento indisponível e telas de 320 a 1280 pixels.
- `qa/recipe_comfort_test.py`: 28 receitas com nota máxima, troca entre limão e Limone nos dois sentidos, dosagem combinada, preservação dos ingredientes, aviso real na entrega e comanda visível nas cinco etapas em telas de 320 a 1280 pixels.
- `qa/reliability_test.py`: margens da comanda, aviso de troca cítrica, conservação do líquido derramado, interrupção dos gestos, retomada de página restaurada, gelo depois da coagem e as 28 receitas em telas de 320, 390 e 1280 pixels.
- `qa/emotions_test.py`: nove folhas transparentes, preservação dos retratos, fases da paciência, avisos, pausa, movimento reduzido, entrega real com aprovação/decepção, abandono e telas menores.
- `qa/register_customer_expressions.py`: cópia e registro das expressões geradas, sem editar pixels dos PNGs.
- `qa/tutorial_test.py`: sequência guiada das 28 receitas, gestos reais, coqueteleira, bailarina, bitter, dry shake, coadores, guarnições, nota máxima, relógio dos dois primeiros pedidos, terceiro livre, dispensa persistente e telas menores.
- `qa/generated_tools_test.py`: transparência dos novos PNGs, dosadores de 30/60 ml, transferência da dose, partes registradas da coqueteleira e movimento real sem separar a tampa.
- `qa/register_critical_guests.py` e `qa/register_generated_tools.py`: registro das novas imagens sem editar os PNGs ou as fotos originais.
- `qa/register_deivid.py`: registro do retrato do Deivid, transparência, referência e exportação dos roteiros.
- `qa/register_ramon.py`: registro do retrato do Ramon, transparência e hash da referência preservada.
- `qa/png_info.py` e `qa/build_raster_manifest.py`: leitura do canal alfa e registro dos assets, sem modificar as imagens.

Execute as verificações com `python qa/browser_test.py`, `python qa/hands_test.py`, `python qa/stages_test.py`, `python qa/mistakes_test.py`, `python qa/visuals_test.py`, `python qa/customers_test.py`, `python qa/conversations_test.py`, `python qa/audio_test.py`, `python qa/glassware_test.py`, `python qa/raster_test.py`, `python qa/critical_guests_test.py`, `python qa/generated_tools_test.py`, `python qa/deivid_test.py`, `python qa/recipe_comfort_test.py`, `python qa/ramon_test.py`, `python qa/reliability_test.py`, `python qa/tutorial_test.py`, `python qa/emotions_test.py` e `python qa/boot_test.py`. Relatórios e capturas ficam em `qa/output/`.
