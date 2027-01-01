<!-- Translated from Hoard-for-Blender-Guide (English 58661e911d63). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Hoard-for-Blender-Guide">English</a> · <a href="Hoard-for-Blender詳しいガイド">日本語</a> · <a href="Hoard-for-Blender-자세한-안내">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

Este é o [Hoard for Blender](Como-usar-o-Hoard-for-Blender) inteiro, uma parte de cada vez: cada botão, cada configuração, o que cada importação faz com o seu arquivo, e o que as mensagens querem dizer. Para uma olhada rápida no que ele faz, a página [Como usar o Hoard for Blender](Como-usar-o-Hoard-for-Blender) é mais curta.

O que é novo é marcado com a versão em que veio: **Novo na 0.14.0**, ou **Novo na 0.13.0**.

## Nesta página

- [Novidades da 0.20.0](#novidades-da-0200)
- [Novidades da 0.19.0](#novidades-da-0190)
- [Novidades da 0.18.0](#novidades-da-0180)
- [Novidades da 0.17.0](#novidades-da-0170)
- [Novidades da 0.16.0](#novidades-da-0160)
- [Novidades da 0.15.0](#novidades-da-0150)
- [Novidades da 0.14.0](#novidades-da-0140)
- [Novidades da 0.13.0](#novidades-da-0130)
- [Novidades da 0.12.0](#novidades-da-0120)
- [Novidades da 0.11.0](#novidades-da-0110)
- [Novidades da 0.10.0](#novidades-da-0100)
- [Novidades da 0.9.0](#novidades-da-090)
- [Novidades da 0.8.0](#novidades-da-080)
- [Do que você precisa](#do-que-você-precisa)
- [Como instalar e atualizar](#como-instalar-e-atualizar)
- [Como ele encontra a sua biblioteca](#como-ele-encontra-a-sua-biblioteca)
- [A aba do Hoard](#a-aba-do-hoard)
- [O produto escolhido](#o-produto-escolhido)
- [Como olhar dentro de um download](#como-olhar-dentro-de-um-download)
- [Como importar um modelo](#como-importar-um-modelo)
- [Vários modelos de uma vez](#vários-modelos-de-uma-vez)
- [Arquivos do Blender](#arquivos-do-blender)
- [Imagens](#imagens)
- [Materiais do Unity](#materiais-do-unity)
- [Como arrastar um material para uma parte](#como-arrastar-um-material-para-uma-parte)
- [Prefabs](#prefabs)
- [Roupas no seu avatar](#roupas-no-seu-avatar)
- [Opções](#opções)
- [Controles de pose](#controles-de-pose)
- [Partículas](#partículas)
- [Restrições](#restrições)
- [Chaves de formato](#chaves-de-formato)
- [Cenas](#cenas)
- [Configurações de importação](#configurações-de-importação)
- [Os seus projetos do Unity](#os-seus-projetos-do-unity)
- [Enviar para o Unity](#enviar-para-o-unity)
- [Neste arquivo e os seus créditos](#neste-arquivo-e-os-seus-créditos)
- [O Navegador de Recursos](#o-navegador-de-recursos)
- [Imagens dos seus próprios arquivos](#imagens-dos-seus-próprios-arquivos)
- [As preferências do add-on](#as-preferências-do-add-on)
- [O que ele lê, escreve e roda](#o-que-ele-lê-escreve-e-roda)
- [Onde ele guarda as coisas](#onde-ele-guarda-as-coisas)
- [O que a mensagem da importação quer dizer](#o-que-a-mensagem-da-importação-quer-dizer)
- [Solução de problemas](#solução-de-problemas)
- [Perguntas frequentes](#perguntas-frequentes)

## Novidades da 0.20.0

- **A aba é dividida em seções** que se fecham, com os **Controles de pose** acima das **Opções**. Veja [A aba do Hoard](#a-aba-do-hoard).
- **Só os controles aparecem enquanto você faz uma pose.** Os outros ossos do avatar ficam fora do caminho até você pedir. Veja [O que aparece enquanto você faz uma pose](#o-que-aparece-enquanto-você-faz-uma-pose).
- **Trabalhe em uma malha sem os modificadores de máscara dela,** e nenhuma opção os adiciona de novo. Veja [Trabalhar nas malhas](#trabalhar-nas-malhas).
- **Escolher um controle, Cabelo, orelhas e roupas, e Keyframes e IK/FK saíram:** eles deixavam a aba difícil de usar. Um avatar que tem controles no cabelo fica com eles até você removê-los. Veja [Sobre todos eles](#sobre-todos-eles).

## Novidades da 0.19.0

- **Olhos que olham para alguma coisa.** Mova uma bola na frente do rosto, e os dois olhos a seguem, e a cabeça também, se você quiser. Veja [Olhos](#olhos).
- **Um só controle enrola uma cauda,** e ela pode ficar onde está enquanto o quadril se move. Veja [Caudas](#caudas).
- **Gire o corpo em volta do meio dele,** para um salto mortal ou uma queda, e não do quadril. Veja [O corpo](#o-corpo).
- **A mesma pose do outro lado,** como num espelho, com o **Paste Pose Flipped** do próprio Blender. Veja [A mesma pose do outro lado](#a-mesma-pose-do-outro-lado).

## Novidades da 0.18.0

- **Uma mão que fica onde você a põe.** Escolha o que uma mão, um pé, um cotovelo, um joelho ou a cabeça acompanha: o quadril, o peito, o chão ou nada. Veja [O que um controle acompanha](#o-que-um-controle-acompanha).
- **O anel no peito também gira.** Veja [O corpo](#o-corpo).
- **Círculos no lugar de ossos** para o que você gira (FK), fáceis de distinguir dos anéis que você move (IK).

## Novidades da 0.17.0

- **Dedos.** Feche uma mão com um controle deslizante, dobre um dedo só, ou escolha uma de seis poses de mão. Veja [Mãos](#mãos).
- **Pés que rolam.** Um controle no calcanhar levanta o pé sobre os dedos, ou o apoia no calcanhar. Os dedos dos pés também têm controles. Veja [Pés](#pés).
- **Os ombros vão junto.** Levante uma mão, e o ombro dela sobe um pouco. Veja [Quanto vai junto](#quanto-vai-junto).

## Novidades da 0.16.0

- **O pescoço, o peito e os antebraços vão junto.** Gire a cabeça, e o pescoço acompanha metade. Torça uma mão, e o antebraço dela também se torce. Você decide quanto. Veja [Quanto vai junto](#quanto-vai-junto).
- **Um círculo no chão** move e gira o avatar inteiro, com as mãos e os pés. Veja [O corpo](#o-corpo).
- **Fazer poses ficou mais suave.** Os anéis ficam embaixo do mouse, e o Blender não atrasa com a aba do Hoard aberta.
- **Em português do Brasil,** quando o Blender está nele.

## Novidades da 0.15.0

- **Um controle para a cabeça e um para o quadril.** Mova o anel em volta da cabeça, e o pescoço acompanha. Mova o quadrado em volta do quadril, e o corpo inteiro vai junto. Veja [O corpo](#o-corpo).
- **O Auto IK do Blender funciona** nos braços, nas pernas, nas costas, na cabeça e na cauda de um avatar. Veja [Auto IK](#auto-ik).
- **IK, FK e Desligado** para cada braço, perna e cauda. Veja [Braços e pernas](#braços-e-pernas).
- **As opções que trocam um material** colocam o outro com as imagens dele, onde a parte podia ficar em branco.
- **Materiais de um shader que o Hoard não conhece** entram pelo nome que as imagens e cores deles têm, e não brancos. Veja [Materiais do Unity](#materiais-do-unity).

## Novidades da 0.14.0

- **A mascote mostra até onde uma importação foi.** Ela é montada como um avatar enquanto você espera, no lugar de uma barra. Veja [Como importar um modelo](#como-importar-um-modelo).
- **Todos os menus de um avatar, recolhidos.** Cada menu se abre e fecha, há uma pesquisa, uma estrela marca o que vem ligado, e o que faltava em alguns menus está lá. Veja [Como se achar nos menus dele](#como-se-achar-nos-menus-dele).
- **Decalques.** Os decalques do Poiyomi, e a segunda e a terceira cor do lilToon, vêm com o material. Veja [Materiais do Unity](#materiais-do-unity).
- **Um avatar com muitos materiais** não trava mais o Blender, nem o faz ser fechado. Veja [Avatares com muitos materiais](#avatares-com-muitos-materiais).
- **As partículas ficam certas em qualquer quadro,** e continuam viradas para você depois que um arquivo é salvo e aberto de novo. Veja [Partículas](#partículas).

## Novidades da 0.13.0

- **O menu inteiro de um avatar.** As opções e os controles deslizantes dele se combinam, como no VRChat, e também mudam o tamanho de ossos, os movem e giram, e mudam as cores, o brilho e a transparência de um material. Veja [Opções](#opções).
- **Curve as costas pelo peito.** Mova o anel no peito de um avatar, e as costas se curvam do quadril para cima. Veja [O corpo](#o-corpo).
- **Os ossos de torção são seus para posar.** Um osso que uma das restrições do avatar gira também pode ser posado à mão. Veja [Restrições](#restrições).

## Novidades da 0.12.0

- **Controles de pose que se ligam.** O corpo de um avatar ganha ossos que vão de junta a junta, do quadril à cabeça, com uma linha até cada ombro, perna e cauda. Veja [Controles de pose](#controles-de-pose).
- **Caudas.** Mova a ponta de uma cauda, e a cauda acompanha (IK), ou gire-a osso por osso (FK). Veja [Caudas](#caudas).
- **As partículas são do próprio Blender.** Os sistemas de partículas do Unity viram emissores de partículas do Blender, em vez de nós de geometria, então as configurações de **Partículas** do Blender funcionam neles, eles são mais leves, e ficam mais perto de como são no Unity. Veja [Partículas](#partículas).

## Novidades da 0.11.0

- **A iluminação gravada de uma cena.** Uma cena do Unity entra iluminada como foi gravada no Unity. A aba do Hoard desliga e liga isso, e define a força. Veja [Iluminação gravada](#iluminação-gravada).

## Novidades da 0.10.0

- **Sistemas de partículas.** O fogo, as faíscas, a fumaça e a chuva de um prefab ou de uma cena também entram, e tocam com a linha do tempo. A aba do Hoard os lista, para mostrar ou esconder. Veja [Partículas](#partículas).

## Novidades da 0.9.0

- **Os avatares têm uma lista própria,** separada das roupas e dos acessórios, em um download e nos seus projetos do Unity. Veja [Como olhar dentro de um download](#como-olhar-dentro-de-um-download).
- **Uma barra impossível de não ver** diz até onde uma importação foi. Veja [Como importar um modelo](#como-importar-um-modelo).
- **Controles de pose.** Mova a mão ou o pé de um avatar, e o braço ou a perna acompanha. Veja [Controles de pose](#controles-de-pose).

## Novidades da 0.8.0

- **Cenas.** Importe uma cena inteira do Unity, com cada modelo e prefab dela onde a cena o tem. Veja [Cenas](#cenas).
- **Instale de um jeito que receba atualizações.** Adicione o repositório do Hoard ao Blender, e instale por ali. Uma cópia instalada arrastando o `.zip` nunca se atualiza. Veja [Como instalar e atualizar](#como-instalar-e-atualizar).
- **Pacotes, `.zip`s e Assets se destacam** nas pastas, cada um com um ícone próprio. Veja [Pastas](#pastas).
- **Arraste um material pela imagem,** e não só pelo nome. Veja [Como arrastar um material para uma parte](#como-arrastar-um-material-para-uma-parte).
- **Prefabs grandes não param mais com "Singular matrix".** Veja [Prefabs](#prefabs).
- **As chaves de formato que um prefab define entram como ele as define,** onde algumas entravam em 0. Veja [Chaves de formato](#chaves-de-formato).
- **Os seus projetos do Unity são listados com qualquer Hoard,** não só com o Hoard 6.0 beta 10 e mais novo, e um projeto que o Creator Companion ou o ALCOM escreveu com `/` ou com uma barra no fim não fica mais de fora. Veja [Os seus projetos do Unity](#os-seus-projetos-do-unity).
- **Configurações antes de cada importação:** o tamanho, o lugar e o que vem junto, lembrados de uma importação para a outra. Veja [Configurações de importação](#configurações-de-importação).

## Do que você precisa

- **Blender 4.0 ou mais novo.** Um download só funciona em todos: como um complemento no Blender 4.0 e 4.1, e como uma extensão a partir do 4.2.
- **O aplicativo do Hoard,** 2.3.1 ou mais novo, com alguns downloads. O Hoard não precisa estar aberto enquanto você usa o Blender. **Abrir no Hoard** precisa do Hoard 6.0 ou mais novo.
- **Para avatares `.vrm`,** vale a pena ter o [add-on VRM](https://extensions.blender.org/add-ons/vrm/). Com ele, o Blender também traz as expressões, as molas e os materiais de um `.vrm`. Sem ele, o importador de glTF do próprio Blender traz o modelo, os ossos e as texturas.
- **Não é preciso uma placa de vídeo.** As imagens que ele desenha são desenhadas no processador.
- **O complemento de FBX do próprio Blender** precisa estar ligado para trazer prefabs e cenas, e para enviar um modelo para o Unity. Ele já vem ligado, a não ser que você o tenha desligado.

## Como instalar e atualizar

### Blender 4.2 ou mais novo

Instale-o pelo repositório do Hoard, para o Blender oferecer a você cada versão nova:

1. Em **Editar › Preferências › Get Extensions**, abra **Repositories**, escolha **+ › Add Remote Repository...** e cole
   `https://hoard.furryup.link/blender/index.json`. Ou arraste o próprio botão **Hoard for Blender** do
   [site do Hoard](https://hoard.furryup.link/pt-br/#blender) para a janela do Blender: escolha **Add Repository...**, depois arraste-o de novo e escolha **OK**.
2. Instale o **Hoard** pela lista dali. Na primeira vez, o Blender pede para acessar a internet: escolha **Allow Online Access**.

Dali em diante, o Blender oferece cada versão nova com as atualizações das suas outras extensões. Para procurar uma agora, escolha **Check for Updates** em **Get Extensions**.

### Blender 4.0 ou 4.1

O Blender 4.0 e o 4.1 não têm repositórios de extensões. Baixe `hoard-for-blender-<version>.zip` com o botão **Hoard for Blender** no [site do Hoard](https://hoard.furryup.link/pt-br/#blender), e não o descompacte. Escolha **Editar › Preferências › Complementos › Instalar...** (Edit › Preferences › Add-ons › Install...), escolha o `.zip`, e depois marque **Hoard**. Instale cada versão nova do mesmo jeito.

### Por que um `.zip` arrastado não se atualiza

Quando você arrasta o `.zip` para o Blender 4.2 ou mais novo, o Blender guarda essa cópia no repositório **Local** dele. O **Local** não tem de onde receber atualizações, então o Blender nunca oferece uma, mesmo depois que o repositório do Hoard é adicionado. **Novo na 0.8.0:** o site, este wiki e as notas de cada versão falam do repositório primeiro.

Para trocar uma cópia que você instalou pelo `.zip`:

1. Adicione o repositório do Hoard, como acima.
2. Remova o **Hoard** onde diz **Local** (em **Get Extensions**, ou em **Complementos**).
3. Instale o **Hoard** pelo repositório do Hoard.
4. Se você tinha escolhido a pasta da sua biblioteca nas preferências dele, escolha-a de novo.

### Como desligá-lo

Desmarque **Hoard** em **Complementos**, ou remova-o em **Get Extensions**. O que ele estava lendo para, e a aba dele some. O que você importou continua nos seus arquivos.

## Como ele encontra a sua biblioteca

O Hoard for Blender lê a sua biblioteca onde o Hoard a guarda: a pasta de downloads escolhida em **Configurações**, no Hoard, ou a padrão do próprio Hoard quando você não escolheu nenhuma. Você não precisa dizer nada a ele.

Se a sua biblioteca está em outro lugar (em outra unidade, por exemplo, de outro computador), abra as preferências do add-on e escolha **Pasta de downloads do Hoard**: a pasta que tem o `catalog.json`. Deixe vazio para voltar à pasta escolhida no Hoard. Quando o painel não consegue encontrar uma biblioteca, ele mostra **Escolher pasta...** para a mesma coisa.

**Recarregar**, a seta redonda ao lado da pesquisa, lê a sua biblioteca de novo. Escolha-a depois que o Hoard baixou algo, ou depois de **Sincronizar**.

### O lacre do Hoard

O Hoard lacra o catálogo dele, para o Blender saber que foi o Hoard que o escreveu. Se algo que não é o Hoard o mudou, o painel diz isso, nada é importado dele, e os links das lojas ficam escondidos. Escolha **Sincronizar** no Hoard, que o escreve de novo, e depois **Recarregar** no Blender.

Um produto também fica de fora quando o item dele quebra uma das promessas do Hoard: texto que não é simples, um caminho que leva para fora da sua biblioteca, ou um link para um site que não é o da loja dele.

## A aba do Hoard

Na vista 3D, aperte **N** para abrir a barra lateral, e escolha a aba **Hoard**.

Ela é dividida em seções (0.20.0). Clique no nome de uma para abrir ou fechar, e arraste-a pelos pontos à direita para mudá-la de lugar. No começo, só a **Biblioteca** fica aberta:

- **Biblioteca:** os seus produtos, para importar. O que você escolhe aparece nela, em **Produto escolhido**. Veja [O produto escolhido](#o-produto-escolhido).
- **Controles de pose:** anéis e outros controles para fazer poses com o avatar que você selecionou. Veja [Controles de pose](#controles-de-pose).
- **Opções:** as opções do avatar que você selecionou, depois que você importou um que tem algumas. Veja [Opções](#opções).
- **Materiais e efeitos:** materiais simplificados, partículas e a iluminação gravada de uma cena, quando há algum. Veja [Avatares com muitos materiais](#avatares-com-muitos-materiais), [Partículas](#partículas) e [Iluminação gravada](#iluminação-gravada).
- **Enviar para o Unity:** para enviar um modelo para um projeto do Unity. Aparece quando o Hoard tem um projeto para onde enviar. Veja [Enviar para o Unity](#enviar-para-o-unity).
- **Neste arquivo:** o que o seu arquivo `.blend` usa, com a lista de créditos. Veja [Neste arquivo e os seus créditos](#neste-arquivo-e-os-seus-créditos).

![A aba do Hoard: a biblioteca aberta, e uma seção fechada para cada uma das outras partes](https://hoard.furryup.link/img/docs/blender-tab-pt-BR.webp)

1. O que é listado: os seus downloads, ou os seus projetos do Unity.
2. Pesquise por nome, criador, loja ou tag.
3. Imagens grandes ou uma lista, e o tamanho das imagens.
4. Clique no nome de um produto para escolhê-lo.
5. Esconde os produtos que não têm nada para o Blender.

Mais sobre a **Biblioteca**:

- **Downloads** e **Projetos do Unity** escolhem o que é listado: o que o Hoard baixou (com os seus próprios arquivos, no **Local**), ou os [projetos do Unity](#os-seus-projetos-do-unity) que o Hoard tem.
- **Pesquisar** encontra um produto por qualquer palavra do nome, do criador, da loja ou das tags. Todas as palavras que você digita precisam corresponder. Em **Projetos do Unity**, procura nos nomes deles.
- **Recarregar** lê a sua biblioteca de novo.
- **Todas as lojas** mostra os produtos de uma loja.
- **Todos os conjuntos** mostra os produtos de um dos [conjuntos](Conjuntos) que você criou no Hoard. Aparece quando você tem um.
- **Imagens** e **Lista** mostram os seus produtos como imagens grandes, uma página de cada vez, ou como uma lista com o criador de cada um. O Blender lembra o que você prefere, em todos os arquivos.
- As lupas com **-** e **+** colocam mais imagens lado a lado, ou menos. Quando uma imagem já ocupa a largura da barra lateral, arraste a borda da barra para aumentar as duas. Pare o ponteiro em uma para ver o nome inteiro do produto e o criador.
- As setas embaixo das imagens passam para a próxima página ou a anterior, e dizem qual você está vendo.
- **Só o que o Blender pode abrir** (ligado no começo) esconde os produtos que não têm nenhum modelo, arquivo `.blend` ou arquivo compactado nos downloads. O número ao lado é quantos estão listados.

A aba fala inglês, japonês, coreano e português do Brasil, conforme o idioma do Blender.

## O produto escolhido

Escolha um produto, pelo nome da imagem ou pela linha dele na lista, e **Produto escolhido** mostra:

- **O nome dele,** e o criador e a loja. Para um dos seus projetos do Unity, onde o projeto está.
- **A nota dele, e a sua,** cada uma em uma caixa: o que a loja diz sobre ele, e a nota que você escreveu para ele no Hoard.
- **Fazer a imagem dele,** para algo do **Local**. Veja [Imagens dos seus próprios arquivos](#imagens-dos-seus-próprios-arquivos).
- **Página da loja** abre a página dele na loja, no seu navegador.
- **Pasta** abre a pasta dele na sua biblioteca.
- **Abrir no Hoard** o mostra no aplicativo do Hoard (6.0 ou mais novo), nos detalhes: as atualizações, as tags e a nota.
- **O que há nele,** depois que os downloads foram lidos. Um pacote grande leva um momento na primeira vez: **Olhando dentro...** diz até onde foi.

## Como olhar dentro de um download

O Hoard for Blender lê o que há em cada download sem descompactá-lo: um `.zip`, um `.unitypackage`, ou um `.unitypackage` dentro de um `.zip`. O que há em cada arquivo compactado é lembrado, então na próxima vez é na hora, e é lido de novo quando o arquivo muda.

Os botões acima dos arquivos são os tipos que ele encontrou, cada um com quantos:

| Botão | O que ele lista |
|---|---|
| **Avatares** | Prefabs do Unity (`.prefab`) com o Avatar Descriptor do VRChat, e os feitos a partir de um (as variantes dele). **Novo na 0.9.0.** Veja [Prefabs](#prefabs) |
| **Prefabs** | Todos os outros prefabs do Unity: uma roupa ou um acessório como está configurado no Unity, com os materiais. Veja [Prefabs](#prefabs) |
| **Cenas** | Cenas do Unity (`.unity`). **Novo na 0.8.0.** Veja [Cenas](#cenas) |
| **Modelos** | `.fbx`, `.obj`, `.glb`, `.gltf`, `.vrm`, `.stl`, `.ply`, `.usd` (`.usda`, `.usdc`, `.usdz`), `.abc` e `.dae` |
| **Arquivos do Blender** | Os arquivos `.blend` do próprio Blender |
| **Materiais** | Materiais do Unity (`.mat`), transformados em materiais do Blender |
| **Imagens** | `.png`, `.jpg`, `.tga`, `.tif`, `.bmp`, `.psd`, `.exr`, `.hdr` e `.webp` |

Prefabs, cenas e materiais são listados de pacotes do Unity e dos seus projetos do Unity, onde o Unity guarda o que é preciso para lê-los.

### Pesquisar

Quando um produto tem mais de 12 arquivos, há uma caixa de pesquisa acima deles. Digite palavras do nome de um arquivo, ou do nome de uma pasta em que ele está. A pesquisa olha em todas as pastas, e os números nos botões acima mostram quantos de cada tipo correspondem.

### Pastas

Quando há mais de 12 arquivos, você os vê nas pastas em que estão, uma pasta de cada vez, com quantos arquivos há em cada uma. Clique em uma pasta para abri-la, e na linha acima deles para voltar. Uma pasta que só tem outra dentro é aberta direto. O botão de pasta ao lado da pesquisa desliga isso, para uma lista longa só.

**Novo na 0.8.0:** o lugar de onde os arquivos vieram tem um ícone próprio. Um pacote do Unity tem uma caixa, um `.zip` um zip, e as pastas **Assets** e **Packages** em que um projeto ou um pacote guarda os arquivos uma unidade, com cada pacote na pasta **Packages** de um projeto também como uma caixa. A pasta em que todos estão fica em uma moldura no alto, e parar o ponteiro em uma diz o que ela é.

### Imagens dos arquivos

Cada arquivo tem uma imagem: a que o Unity guarda dele no pacote. Uma imagem que o Unity não guardou, ou uma em um `.zip`, ganha uma feita dela quando você rola até lá. As cópias pequenas ficam na pasta do próprio add-on, então na próxima vez é mais rápido. Em um projeto do Unity, os prefabs, modelos e materiais são desenhados para você (veja [Os seus projetos do Unity](#os-seus-projetos-do-unity)). Um arquivo sem imagem mostra o ícone do tipo dele.

**Imagens** e **Lista**, acima dos arquivos, funcionam como para os seus produtos: imagens grandes, uma página de cada vez, ou uma linha para cada um, com a imagem do escolhido embaixo de **Importar**. As lupas aumentam e diminuem as imagens, até a largura toda da barra lateral. As imagens do próprio Unity têm 128 pixels de largura, então uma imagem desenhada maior que isso é lida do próprio download para ficar nítida. Modelos, materiais e prefabs só têm as do Unity.

Nas imagens, clique no nome de um arquivo para escolhê-lo. Quando uma imagem é grande o bastante, o botão ao lado do nome o importa direto. Pare o ponteiro em um nome para vê-lo inteiro, e onde o arquivo está.

### O que não pôde ser lido

Um arquivo compactado que não pôde ser lido aparece embaixo dos arquivos, com o motivo: danificado, trancado com uma senha, compactado de um jeito que o Blender não lê, ou um arquivo compactado dentro de outro. Veja [Solução de problemas](#solução-de-problemas).

## Como importar um modelo

Escolha um modelo e **Importar**. O Hoard for Blender:

1. Tira só aquele arquivo do arquivo compactado, para a pasta temporária do próprio Blender. Um arquivo que não está em um compactado é lido onde está.
2. Importa-o com o importador do próprio Blender para o tipo dele: para `.fbx`, o mais rápido do Blender 4.5 onde ele existe, ou então o clássico.
3. Coloca-o em uma coleção com o nome do produto, criada uma vez na sua cena e usada para tudo o mais que você importar daquele produto.
4. Apaga o que tirou.

As [configurações de importação](#configurações-de-importação) dele, que **Importar** mostra antes, são:

- **Com as texturas** (ligado no começo) dá ao modelo as texturas do download dele. Para um modelo de um pacote do Unity, são as imagens que os materiais do Unity dele usam: a imagem, a cor e o mapa de normais, quando o Blender sozinho o traria cinza. Para qualquer modelo, são as imagens que ele cita, encontradas no download pelo nome, a mais próxima dele. Um `.gltf` ou `.obj` em um `.zip` recebe os arquivos que cita ao lado dele (o `.bin`, as imagens, o `.mtl`). Efeitos de shader como os contornos e os brilhos do lilToon ou do Poiyomi são do Unity: eles não vêm junto.
- **Manter as chaves de formato no limite** (para um `.fbx`, ligado no começo). Veja [Chaves de formato](#chaves-de-formato).
- **Escala** e **No cursor 3D:** o tamanho com que ele entra, e onde. Veja [Configurações de importação](#configurações-de-importação).

Alguns tipos precisam de mais:

- **`.vrm`:** com o add-on VRM, as expressões, as molas e os materiais também vêm. Sem ele, o painel diz o que você teria com ele.
- **`.abc` e `.usd` com animação:** o Blender lê a animação do arquivo enquanto ela toca. Esse arquivo é mantido até o Blender fechar, e aí a animação some. Para ficar com ela, descompacte você mesmo o download e importe de lá.
- **`.dae`:** só nos Blenders que ainda têm o Collada.
- **Um tipo que o seu Blender não abre:** o painel diz **Este Blender não abre arquivos .x.** O importador dele está desligado, ou não existe mais. Ligue-o em **Editar › Preferências › Complementos**.

As imagens são empacotadas no seu arquivo `.blend`, então ele as tem onde quer que você o leve. Uma imagem que dois modelos usam fica no seu arquivo uma vez.

**Novo na 0.14.0:** a mascote do Hoard mostra até onde uma importação foi, perto da parte de baixo de cada vista 3D. Ela começa vazia e cinza, ganha a armação osso por osso, e depois as cores, dos pés para cima. Quando tudo entrou, ela abre os olhos, dá um pulo e acena, e vai embora. Ao lado dela ficam o que está entrando, o que o Hoard está fazendo agora, e quanto de tudo já foi feito, da leitura à última textura. A mascote também fica no alto da aba do Hoard, com um **X** para parar a importação. **Esc** também para. Depois que o Blender começou a trazer algo, o **X** espera, e é **Esc** que para.

Uma importação roda de cada vez: enquanto uma está em andamento, outra espera por ela. Uma importação é desfeita como qualquer outra coisa no Blender, em um passo só.

## Vários modelos de uma vez

Quando um produto tem mais de um modelo, cada um tem uma caixa para marcar.

- Marque os que quiser, ou escolha **Marcar tudo** para todos os modelos à vista que o seu Blender pode abrir. **Desmarcar tudo** limpa.
- Arraste pelas caixas para marcar muitos.
- O que você marca continua marcado quando você abre outras pastas, ou pesquisa.
- Embaixo deles, aparece quantos estão marcados e o tamanho deles, e **Importar 3 modelos** traz todos, com as [configurações de importação](#configurações-de-importação) mostradas uma vez para todos.

Cada um entra em uma coleção própria dentro da do produto, com o nome do modelo, então dá para esconder um sem os outros. O arquivo compactado é lido uma vez para todos. Ao lado da mascote aparece em qual está, e **Esc** para entre dois deles: os que já entraram ficam. Um que está danificado não para os outros; a mensagem diz qual não entrou. Tudo é um passo só para desfazer.

## Arquivos do Blender

Escolha um arquivo `.blend` e **Escolher o que importar...**. Uma janela lista as coleções dele que têm algo, e os objetos que não estão em nenhuma, todos marcados. Desmarque o que não quiser, e **Importar**. Um arquivo com mais de 40 deles mostra os 40 primeiros, e traz também o resto.

- **Só vincular** usa o que você escolheu a partir da sua biblioteca, sem copiá-lo para o seu arquivo. Ele não pode ser editado no seu arquivo, e se perde se o Hoard mover ou substituir o download. Só aparece para um arquivo `.blend` que não está dentro de um compactado, porque um arquivo tirado de um é apagado depois.
- **Scripts não são rodados.** Quando o arquivo tem scripts ou texto, a janela diz quantos. O Hoard for Blender nunca liga **Executar scripts Python automaticamente** (Auto Run Python Scripts).
- O que você traz também recebe do download as texturas que faltam, como um modelo, a não ser que seja vinculado.

## Imagens

Escolha uma imagem:

- **Adicionar imagem** a coloca no seu arquivo. Nada a usa ainda, então o Blender a guarda para você: encontre-a onde o Blender pede uma imagem, como em um nó Textura de imagem (Image Texture).
- **Como material** faz um material que a mostra, e o coloca no objeto que você selecionou, no compartimento de material escolhido dele. Sem nada selecionado, o material é feito e guardado no seu arquivo para você usar.

## Materiais do Unity

Escolha um material e **Importar** (as [configurações de importação](#configurações-de-importação) dele são **Com matcaps** e **Com brilho**) para fazer um material do Blender parecido com o do Unity, com as texturas. Ele vai para o objeto que você selecionou, no compartimento de material escolhido dele. Sem nada selecionado, é feito e guardado no seu arquivo.

Ele lê materiais feitos para o shader Standard do próprio Unity, o Lit do URP, o lilToon e o Poiyomi. O material do Blender é um BSDF Pré-fundamentado (Principled BSDF) com:

- a imagem principal e a cor dela, repetida e movida como o material diz;
- as partes transparentes, quando elas importam;
- o mapa de normais;
- quanto ele é metálico e quanto é áspero;
- o que brilha, e com que força;
- os matcaps: os quatro do Poiyomi e os dois do lilToon, com as máscaras, as cores e o modo como se misturam. Cada um fica em uma moldura com o nome dele no Editor de Sombreador (Shader Editor);
- os decalques (**novo na 0.14.0**): os quatro do Poiyomi, e a segunda e a terceira cor do lilToon. Cada um fica onde o shader dele o põe, com o tamanho, o giro, o espelhamento, o mapa UV, as máscaras, a cor, a mistura e o brilho, em uma moldura própria no Editor de Sombreador. Um decalque que se mexe sozinho fica parado.

**Um shader que o Hoard não conhece** (**novo na 0.15.0**) não diz para que servem as configurações dele, então o Hoard se guia pelos nomes: a imagem ou a cor mais provável é a principal. Camadas que têm cada uma uma chave de ligar, uma imagem e uma cor entram uma sobre a outra. Pode ficar mais simples do que no Unity.

Contornos, brilhos, dissoluções e outros efeitos de shader ficam no Unity. Um material que é uma variante de outro pega desse o que não define sozinho. Quando uma imagem que ele usa não está no download, a mensagem diz quantas não foram encontradas.

## Como arrastar um material para uma parte

Você pode colocar um material direto na parte de algo onde quer que ele fique.

1. Aperte no nome do material, ou, **novo na 0.8.0**, na imagem dele.
2. Leve o ponteiro para fora da aba do Hoard, até a vista 3D. Um cartão com a imagem e o nome dele acompanha o ponteiro.
3. As faces em que ele ficaria se acendem quando você passa por elas, e o cartão diz que parte é aquela.
4. Solte, e ele é importado para aquela parte: para o compartimento de material da face em que você soltou. Ele entra com as [configurações de importação](#configurações-de-importação) como estão, sem perguntar.

**Esc**, ou um clique com o botão direito, para isso. Apertar sem mover só escolhe o material.

## Prefabs

Os prefabs de um pacote do Unity são os avatares e as roupas dele como quem os fez, ou você, os configurou. Escolha **Avatares** ou **Prefabs** na lista de um produto, escolha um, e **Importar**. O Hoard for Blender o monta como ele é no Unity: cada modelo que ele usa, cada parte onde o Unity a tem, com os materiais do Unity e as chaves de formato como estão definidas.

### O que há nele

**O que há nele**, embaixo de **Importar**, lista as partes de um prefab sem importá-lo: o que está dentro do quê, os materiais de cada parte, e quais começam escondidas. Diz se é um avatar inteiro, quantas partes ele tem, e quantos arquivos ele usa que não estão no download. Com mais de 12 partes, dá para pesquisar nelas, pelo nome de uma parte ou do material dela. Mostra até 60 partes.

### As configurações de importação dele

**Importar** mostra estas antes (veja [Configurações de importação](#configurações-de-importação) para saber como):

| Configuração | Ligada no começo | O que ela faz |
|---|---|---|
| **Juntar armações** | Sim | Os ossos de uma roupa viram os do próprio avatar, como quando o avatar é montado no Unity. Desligada, cada roupa mantém a própria armação, que vai para onde o avatar vai mas não acompanha a pose dele |
| **Colocar no avatar** | Sim | O prefab só de uma roupa vai para o avatar que já está no seu arquivo. Veja [Roupas no seu avatar](#roupas-no-seu-avatar). Só com **Juntar armações** ligada |
| **Com as restrições** | Sim | As restrições do VRChat, e as do próprio Unity, viram as do Blender. Veja [Restrições](#restrições) |
| **Manter as chaves de formato no limite** | Sim | Nenhuma chave de formato passa do que o Unity mostra. Veja [Chaves de formato](#chaves-de-formato) |
| **Esconder o que o Unity esconde** | Sim | O que está desligado no Unity fica escondido aqui também. Desligada, aparece |
| **Preparar as opções dele** | Sim | As opções dele vão para [Opções](#opções). Desligada, nenhuma é guardada |
| **Com os sistemas de partículas** | Sim | Os sistemas de partículas do Unity viram os do Blender. Veja [Partículas](#partículas) |
| **Com os materiais do Unity** | Sim | Cada parte recebe os materiais do Unity dela, transformados em materiais do Blender. Desligada, cada uma mantém os com que o modelo veio, e as texturas principais deles |
| **Com matcaps** | Sim | Os matcaps dos materiais do Unity dele. Só com **Com os materiais do Unity** ligada |
| **Com brilho** | Sim | O que brilha nos materiais do Unity dele. Só com **Com os materiais do Unity** ligada |
| **Escala** | 1 | O tamanho com que ele entra, a partir do tamanho do Unity |
| **No cursor 3D** | Não | Ele entra onde o cursor 3D está |

Uma roupa colocada em um avatar que está no seu arquivo fica do tamanho do avatar, no avatar, digam **Escala** e **No cursor 3D** o que disserem.

### Ele começa como o avatar no jogo

Um prefab pode ter dez roupas, todas ligadas no Unity, sem as quais o avatar começa. O Hoard for Blender descobre como o avatar começa, pelo animator do próprio avatar, pelo VRCFury e pelo Modular Avatar, com cada configuração no padrão.

- **O que começa desligado está no seu arquivo, mas escondido.** Ligue em [Opções](#opções), ou clique no olho dele no Esquematizador (Outliner). Para que tudo apareça, desmarque **Esconder o que o Unity esconde** nas [configurações de importação](#configurações-de-importação).
- **As partes que um shader não desenha** (o descarte por blocos de UV do Poiyomi e do lilToon) ficam de fora por um modificador **Mask** (Máscara) chamado **Hidden in Unity**. Para vê-las, desligue-o ou remova-o. Veja [Trabalhar nas malhas](#trabalhar-nas-malhas).
- **Roupas sozinhas aparecem,** mesmo quando a opção delas começa desligada.

### Ossos e materiais

- **Coleções de ossos.** Os ossos do avatar ficam em uma coleção de ossos para cada armação de que ele é feito, com o nome que ela tem no Unity.
- **Materiais** dos shaders do próprio Unity, do lilToon e do Poiyomi viram materiais do Blender, como um [material do Unity](#materiais-do-unity). Uma parte à qual o Unity não dá nenhum mantém o material do modelo, com as texturas encontradas para ele.
- **As malhas do próprio Unity,** cubos, esferas e planos, entram do tamanho que o Unity as tem.

### O que não vem

PhysBones, contacts, luzes, sons e animações ficam no Unity. O animator do avatar só é lido para descobrir como ele começa.

### Quando ele usa arquivos de outro lugar

Um prefab feito com arquivos de outro download (um avatar montado no seu próprio projeto, por exemplo) entra sem eles, e a mensagem diz quantos não encontrou. Se você mesmo exportar um prefab do Unity, deixe **Include dependencies** marcado, para que tudo o que ele usa esteja no pacote.

### Prefabs grandes

Um prefab com muitas partes demora um pouco. Ao lado da mascote aparece em qual modelo está, e **Esc** para. Um prefab é tudo ou nada: parado no meio, ou quando um dos modelos dele não abre, nada dele fica no seu arquivo.

**Novo na 0.8.0:** um prefab grande não para mais com "Singular matrix". Isso acontecia quando o primeiro osso em que a malha de uma roupa está tinha escala zero no Unity, como costuma ser em partes desligadas. Agora esses pontos são ajustados pelos outros ossos em que estão, ou o melhor que o Hoard consegue, o resto entra como antes, e a mensagem diz o nome das partes.

### Avatares com muitos materiais

**Novo na 0.14.0.** Uma imagem ocupa muitas vezes o tamanho do arquivo dela quando o Blender a mostra, na memória do seu computador e na placa de vídeo. Um avatar com muitos materiais podia travar o Blender por minutos, ou fazê-lo ser fechado.

- **Um material de cada vez.** Em uma vista 3D que mostra materiais, os que têm muitas imagens são carregados um de cada vez, ao lado da mascote. **Esc** para ali, e o resto fica em uma cor lisa.
- **Só o que cabe.** O Hoard soma o que as imagens vão ocupar, e deixa simplificados os materiais que não cabem, primeiro os de partes escondidas. A mensagem da importação diz quantos.
- **Carregue-os quando quiser.** **Materiais simplificados**, na aba do Hoard, aparece quando há alguns. **Carregar nos selecionados** carrega os dos objetos que você selecionou, e **Carregar todos** continua até a memória ficar curta, ou até você apertar **Esc**.
- **Uma opção que mostra uma parte escondida** carrega os materiais daquela parte, quando cabem.
- **Nada se perde.** Um material simplificado ainda tem todas as texturas e configurações no Editor de Sombreador (Shader Editor).
- **Se a memória ficar curta enquanto um prefab entra,** o Hoard o para antes que o Windows ou o Linux feche o Blender, o tira de volta, e diz isso, como faz com as cenas.

Para ter menos o que carregar, desmarque **Com matcaps**, ou **Com os materiais do Unity**, nas [configurações de importação](#configurações-de-importação).

## Roupas no seu avatar

Uma roupa fica nos ossos do próprio avatar, então fazer uma pose com o avatar também mexe as roupas.

- **Em um prefab só:** quando o prefab de um avatar tem as roupas dele dentro, elas vão para os ossos dele quando ele é montado. As configurações do VRCFury e do Modular Avatar dizem em qual osso cada uma fica. Para uma roupa sem nenhum dos dois, os nomes dos ossos dizem, mesmo quando quem a fez colocou algo antes ou depois de cada um ("Hips_Jacket").
- **O prefab só de uma roupa** vai para o avatar que já está no seu arquivo: o que você selecionou (ou cuja malha você selecionou), ou o único que há. Não importa se você moveu, mudou o tamanho ou fez uma pose com o avatar depois, ou se o trouxe de outro jeito: a roupa é colocada sobre ele por onde estão os ossos que os dois têm. Desmarque **Colocar no avatar** para trazê-la sozinha.
- **Os ossos que o avatar não tem** (os de uma saia, de uma cauda, dos cordões de uma jaqueta) são adicionados a ele.
- **Algo sem ossos próprios,** um chapéu ou óculos, vai para o osso a que pertence, como a cabeça.
- **Chaves de formato que seguem o corpo.** Onde as chaves de formato de uma roupa seguem as do corpo no Unity (o Blendshape Link do VRCFury), elas seguem no Blender: cada uma tem um controlador (driver), então mover a do corpo move a da roupa. **Novo na 0.8.0:** uma chave de formato que o prefab da própria roupa define de outro jeito fica como ele a define, e não segue.
- **Um personagem inteiro não é colocado em outro.** Algo com olhos que se mexem ou uma boca que fala é alguém, não algo para vestir.

Quando não há um avatar em que colocá-la, ou não dá para saber em qual, ela entra sozinha. A mensagem diz **Jacket colocado em Avatar** quando ela foi para um.

## Opções

Selecione um avatar que você importou, ou qualquer parte dele, e abra **Opções**. As opções dele estão listadas, nos menus em que ficam: os toggles e botões do menu do próprio avatar no VRChat, descobertos pelos animators dele, e os feitos com o VRCFury ou o Modular Avatar.

![As opções de um avatar na aba do Hoard: o chapéu de festa ligado, e o laço desligado](https://hoard.furryup.link/img/docs/blender-toggles-pt-BR.webp)

1. Azul é ligado: o chapéu de festa aparece.
2. Cinza é desligado: o laço está escondido. Clique em uma para mudá-la.
3. Efeitos também podem ter opções, como estes brilhos.

- Cada uma mostra ou esconde o que faz no VRChat, e muda as mesmas chaves de formato, então o corpo embaixo de uma jaqueta fica escondido com a jaqueta vestida.
- O que duas opções mudam fica como a última que está ligada quer, e como estava antes de todas quando nenhuma está.
- As opções de um seletor de roupas, que usam a mesma configuração do avatar, desligam umas às outras, como no VRChat.
- Desligar uma põe as chaves de formato dela de volta como estavam quando ele entrou.
- Elas ficam no seu arquivo `.blend`, no avatar, então funcionam sem o download, e depois que você muda nomes.
- Uma roupa que você coloca no avatar adiciona as dela.
- Uma opção é desfeita como qualquer outra coisa.

Um radial puppet no menu dele é um controle deslizante, com botões para 0, 25, 50, 75 e 100. Os animators do avatar são guardados com ele, então as opções e os controles deslizantes do menu se combinam, como no VRChat: o que um faz pode depender de outro, e um que só faz algo com outro ligado também é listado. Um two-axis puppet é um controle deslizante para cada direção em que ele se mexe, de -100 a 100.

### Como se achar nos menus dele

**Novo na 0.14.0.** Os menus de um avatar são como no VRChat, cada um no menu em que fica.

- **Clique no nome de um menu** para abri-lo ou fechá-lo. Ao lado fica quantas das opções dele estão ligadas, como 2 / 9. **Shift**-clique faz o mesmo com os menus dentro dele. Um avatar com mais de 14 opções começa com os menus fechados.
- **Pesquise** com a caixa no alto: uma parte do nome de uma opção, ou de um menu.
- **Uma estrela** fica ao lado de cada opção que já vem ligada.
- **Redefinir opções,** a seta que volta, põe cada opção e controle deslizante de volta como o avatar os tem por padrão.
- **O fantasma** lista também o que só funciona no VRChat, em cinza, para você ver que não falta nada.
- Até 120 aparecem de uma vez. Pesquise uma que não esteja entre elas.

Um avatar que entrou com uma versão anterior tem os menus e a pesquisa. Importe-o de novo para ter as estrelas, e as opções que faltavam.

### O que as opções e os controles deslizantes mudam

**Novo na 0.13.0**, menos a primeira linha:

| Eles mudam | Como fica no Blender |
|---|---|
| O que aparece, e as chaves de formato | Como no VRChat |
| O tamanho, o lugar e o giro de um osso ou de uma parte | Por cima da sua própria pose: gire você mesmo uma cauda, e um controle que a move continua dali. Limpe a pose do osso, e ele fica como o controle o tem a partir do próximo toque |
| As cores, o brilho, os matcaps e a transparência de um material, e quanto ele está dissolvido | A parte ganha uma cópia do material dela, chamada "(toggled)", enquanto não está como começou. O dela volta como você o mudou. Se você mesmo colocou outro material na parte, ele fica |
| Qual material uma parte tem | O outro, feito quando o avatar entrou |
| Quais blocos do mapa UV um material do Poiyomi ou do lilToon deixa de fora | Por um modificador **Mask** (Máscara), como faz uma opção de roupa em uma malha só |

- **Os ossos começam como os animators do avatar os têm,** não como estão no modelo dele: uma cauda pode já estar levantada.
- **Os ossos do próprio avatar que andam ou sentam** (braços, pernas, coluna, cabeça) só mudam de tamanho, porque no VRChat é o andar dele que decide como eles giram.
- **Mais coisas no menu do VRChat dele que o Hoard não consegue mostrar no Blender** conta o resto, que o fantasma lista: sons, efeitos que só uma câmera ou uma tela mostra, ou o que só liga o rastreamento facial de um headset. As chaves de formato do rastreamento facial estão na malha, para você definir. Um avatar cujos animators são grandes demais para guardar no seu arquivo só tem as opções que mostram, escondem ou mudam chaves de formato, e as outras também são contadas aqui.
- Desmarque **Com os materiais do Unity** nas [configurações de importação](#configurações-de-importação), e as opções deixam os materiais em paz.

### Trabalhar nas malhas

**Novo na 0.20.0.** Uma opção que deixa de fora parte de uma malha, como o corpo embaixo de uma jaqueta, faz isso com um modificador **Mask** (Máscara) chamado **Hidden in Unity**. Para trabalhar na malha sem ele:

- **Aperte Modificadores de máscara** em **Opções** para removê-los de todas as malhas do avatar. As opções não os adicionam de novo até você apertar outra vez, e continuam fazendo todo o resto. O botão aparece quando alguma opção deixa de fora parte de uma malha.
- **Ou remova um você mesmo,** como qualquer modificador. Ele continua fora, e **Adicionar de volta**, embaixo desse botão, o traz de volta.
- **Sem eles, a malha inteira aparece,** e vai inteira para o Unity com [Enviar para o Unity](#enviar-para-o-unity).

## Controles de pose

**Novo na 0.9.0.** Selecione um avatar que você importou, ou qualquer parte dele, e abra **Controles de pose**. **Adicionar controles de IK e FK** dá estes a ele, e deixa você no Modo de pose:

- **Um anel** em cada mão e pé. Mova-o, e o membro acompanha. Gire-o, e a mão ou o pé gira.
- **Uma bola pequena** atrás de cada cotovelo, e na frente de cada joelho. É para onde o cotovelo ou o joelho aponta.
- **Uma bola** na ponta da cauda, se ele tem uma (**novo na 0.12.0**). Mova-a, e a cauda se curva até ela.
- **Um quadrado no quadril** (**novo na 0.15.0**). Mova-o ou gire-o, e o corpo inteiro vai junto.
- **Um anel no peito** (**novo na 0.13.0**). Mova-o, e as costas se curvam. Gire-o, e o peito gira (**novo na 0.18.0**).
- **Um anel em volta da cabeça** (**novo na 0.15.0**). Gire-o, e a cabeça gira. Mova-o, e o pescoço acompanha.
- **Um círculo no chão** (**novo na 0.16.0**). Mova-o ou gire-o, e o avatar vai junto, com as mãos e os pés.
- **Ossos que se ligam** do quadril à cabeça, e aos ombros (**novo na 0.12.0**). Gire-os para girar o corpo. Cada um é um círculo fino com uma linha que passa por ele (0.18.0).
- **Um pino sobre cada dedo** (**novo na 0.17.0**), que o dobra, e um osso para cada junta dele. Veja [Mãos](#mãos).
- **Um arco atrás de cada calcanhar** (**novo na 0.17.0**), que rola o pé, e um na frente dos dedos. Veja [Pés](#pés).
- **Uma bola na frente do rosto** (**novo na 0.19.0**), para onde os olhos olham. Veja [Olhos](#olhos).

Só aparece o que pode ser movido. As linhas finas mostram aonde vai um membro, o pescoço ou uma cauda, e não podem ser selecionadas.

Laranja é a esquerda do avatar, azul a direita, e amarelo o meio. Adicioná-los não muda a pose, a não ser que um cotovelo ou joelho que estava um pouco dobrado para o lado errado vai para o lado de costume.

![Um avatar com controles de pose, com a mão esquerda levantada pelo anel](https://hoard.furryup.link/img/docs/blender-pose-pt-BR.webp)

1. O anel em uma mão: mova-o, e o braço acompanha.
2. O anel em um pé, para a perna. O arco atrás do calcanhar [rola o pé](#pés).
3. O corpo: o quadrado no quadril move tudo, o anel no peito curva as costas, e o que fica em volta da cabeça a gira. Você também pode girar os círculos finos entre eles.
4. O círculo no chão leva tudo junto.
5. Se o corpo segue os controles dele.
6. Quanto cada parte segue o controle dela. Um avatar com uma cauda também tem uma linha para ela.
7. **IK** e **FK**, e **Desligado** para cada membro.
8. O [Auto IK](#auto-ik) do próprio Blender.
9. Mostra ou esconde [os outros ossos do avatar](#o-que-aparece-enquanto-você-faz-uma-pose).
10. Tira os controles.
11. [O que o anel selecionado acompanha](#o-que-um-controle-acompanha).
12. [Quanto vai junto](#quanto-vai-junto) com ele.

### O que aparece enquanto você faz uma pose

**Novo na 0.20.0.** Um avatar pode ter centenas de ossos. Depois que ele ganha controles, só eles aparecem: os ossos do cabelo e das roupas, os de torção e todos os outros ficam escondidos.

- **Outros ossos**, embaixo em **Controles de pose**, mostra esses ossos de novo, e os esconde quando você termina. Eles também voltam quando você remove os controles.
- **Onde uma parte não tem controles, ou eles estão desligados,** aparecem os ossos do próprio avatar, para você girar. Os dos olhos sempre aparecem.
- **Para esconder alguns dos controles,** abra **Bone Collections** nas propriedades da armação: eles ficam em coleções com nomes como **Pose Controls: Arms**.
- **Para ver ossos comuns no lugar dos círculos,** desmarque **Formatos** (Shapes) em **Viewport Display**, nas propriedades da armação. Um controle em que você coloca um formato seu fica com ele.
- **Um avatar que ganhou os controles antes da 0.20.0** ainda mostra todos os ossos. Aperte **Outros ossos** uma vez para escondê-los.

### Braços e pernas

| Para cada membro | O que faz |
|---|---|
| **IK** | Ele segue o anel dele. Mova o quadril, e os pés ficam onde estão |
| **FK** | Você o gira osso por osso. Os ossos que você gira se ligam (**novo na 0.15.0**), e os do próprio avatar giram com eles |
| **Desligado** (**novo na 0.15.0**) | Você gira cada osso do próprio avatar, como sem controles |
| O controle deslizante | Qualquer ponto entre o IK e o outro, em que 1 é IK. Clique nele com o botão direito para inserir um keyframe |

- **Ele mantém a pose em que está** quando você passa de um para outro, e também o quanto está torcido (0.15.0).
- Com a **Inserção de chaves automática** (Auto Keying) do Blender ligada, passar de um para outro também ganha um keyframe: muda naquele quadro, e todos os anteriores ficam como estavam.
- Em **FK**, um membro gira com o corpo. Selecione o primeiro dos círculos dele e diminua **Girar com o corpo**, e ele continua apontando para onde estava (**novo na 0.18.0**).
- Um braço ou uma perna que já tem animação começa em **Desligado**, então a animação continua como está.

### O que um controle acompanha

**Novo na 0.18.0.** Mova o quadril, e uma mão em IK fica onde está: é assim que ela continua apoiada em uma parede. Para que fique apoiada no quadril, selecione o anel dela e escolha **Quadril** em **Acompanha**, em **Controle selecionado**, embaixo de **Controles de pose**.

| Controle | O que ele pode acompanhar | No começo |
|---|---|---|
| O anel em uma mão | **Nada**, **Círculo no chão**, **Quadril**, **Peito** ou **Cabeça** | **Círculo no chão** |
| O anel em um pé | **Nada**, **Círculo no chão** ou **Quadril** | **Círculo no chão** |
| A bola em um cotovelo | O mesmo que a mão, menos **Cabeça**; ou **Mão** | **Círculo no chão** |
| A bola em um joelho | O mesmo que o pé; ou **Pé** | **Círculo no chão** |
| O anel em volta da cabeça | **Círculo no chão** ou **Peito** | **Peito** |
| A bola na ponta de uma cauda (**novo na 0.19.0**) | **Nada**, **Círculo no chão** ou **Quadril** | **Quadril** |
| A bola para onde os olhos olham (**novo na 0.19.0**) | **Nada**, **Círculo no chão**, **Quadril**, **Peito** ou **Cabeça** | **Cabeça** |

- **Nada se move quando você escolhe.** Dá para mudar vários controles de uma vez: selecione todos antes.
- **Pode mudar no meio de uma animação:** a mão pega um copo, e dali em diante acompanha a cabeça. Se o controle tem animação, ou a **Inserção de chaves automática** (Auto Keying) do Blender está ligada, a mudança acontece no quadro em que você está. O que vem antes fica como estava, e em cada keyframe depois disso ele está onde estava.
- **Goes With** também é um número na barra lateral do Blender, em **Item**, **Propriedades**. Se você mudar por lá, o controle pula: use os botões.

### Mãos

**Novo na 0.17.0.** Um avatar com dedos que o Hoard reconhece tem **Mãos** embaixo de **Controles de pose**, com uma coluna para cada mão:

| Em cada coluna | O que faz |
|---|---|
| **Dedos** | **Ligado**, eles seguem os controles. **Desligado**, você gira os ossos do próprio avatar ali. A pose fica como está |
| **Punho** | Fecha os quatro dedos. Em 1, as pontas ou as garras ficam na palma, e não dentro dela: o Hoard mede isso no seu avatar |
| **Polegar** | Fecha o polegar sobre eles |
| **Abertura** | Acima de 0, os dedos se afastam, e abaixo de 0 ficam lado a lado |

- **Aberta, Relaxada, Punho, Apontar, Paz e amor** e **Joinha** colocam na pose as mãos escolhidas acima: a esquerda, a direita ou ambas. Com a **Inserção de chaves automática** (Auto Keying) do Blender ligada, elas ganham keyframes.
- **O pino sobre um dedo** dobra só aquele: selecione-o e aperte **R**, **X**, **X**. Girado em torno de Z, ele também vai para o lado.
- **Cada junta** tem um osso próprio para girar, por cima dos controles deslizantes e do pino.
- **Adicionar à biblioteca de poses** salva as seis como recursos de pose neste arquivo. A biblioteca de poses do próprio Blender pode então aplicar uma só em parte, ou em uma mão só. Elas saem quando você remove os controles, a não ser que você tenha usado uma.
- Dedos que já têm animação começam em **Desligado**.

### Pés

**Novo na 0.17.0.** Cada pé tem um arco atrás do calcanhar. Selecione-o e aperte **R**, **X**, **X**, e o pé rola, enquanto o anel dele fica onde está:

- **Para um lado,** o calcanhar sobe, e os dedos ficam retos no chão. Passando de 45°, o pé continua até ficar nas pontas dos dedos.
- **Para o outro lado,** os dedos sobem, e o pé se apoia no calcanhar, como no fim de um passo.
- **O arco na frente dos dedos** dobra todos eles. Quando há mais de um, cada um também tem um osso para girar.

O Hoard encontra o calcanhar e as pontas dos dedos nas malhas do próprio avatar. O pé rola enquanto a perna está em **IK**; os controles dos dedos também funcionam em **FK**. Um pé com dedos que já têm animação fica com ela, e não tem nenhum dos dois.

### O corpo

**Novo na 0.12.0.** O quadril, a coluna, o peito, o pescoço e a cabeça do próprio avatar muitas vezes terminam antes um do outro, ou apontam para outro lado: o Unity não usa o lugar onde um osso termina. Os ossos amarelos vão exatamente de junta a junta, com uma linha até cada ombro, perna e cauda, e os do próprio avatar giram com eles.

- **Gire-os** para girar o corpo.
- **Mova ou gire o quadrado no quadril** (**novo na 0.15.0**), e tudo vai junto: os pés ficam onde estão, e as mãos também, enquanto estão em IK. O círculo fino do quadril, girado sozinho, só gira o quadril e o que está nele.
- **O quadrado pode girar o corpo em volta do meio dele** (**novo na 0.19.0**), para um salto mortal, uma queda ou uma inclinação. Selecione-o e, em **Gira em volta de**, escolha **Meio do corpo** em vez de **Quadril**. Nada se move quando você escolhe, e dá para mudar no meio de uma animação, como em [Acompanha](#o-que-um-controle-acompanha).
- **Mova ou gire o círculo no chão** (**novo na 0.16.0**) para levar o avatar a outro lugar, com as mãos e os pés. O triângulo nele aponta para onde o avatar está virado.
- **Mova o anel no peito** (**novo na 0.13.0**), e as costas se curvam do quadril para cima. A cabeça e os ombros vão junto, e o quadril fica onde está. Para endireitar, limpe o lugar do anel (**Alt+G**).
- **Gire o anel no peito** (**novo na 0.18.0**), e o peito gira o mesmo tanto, com cada parte das costas girando uma parte igual. O anel fica em volta do peito quando você o move, e continua com o mouse além de onde as costas alcançam. Limpe o giro com **Alt+R**.
- **Os dois funcionam junto** com os círculos da coluna e do peito: gire-os por cima, para qualquer lado que as costas estejam curvadas.
- **Mova o anel em volta da cabeça** (**novo na 0.15.0**), e o pescoço acompanha. Gire-o, e a cabeça gira. O pescoço e o peito [vão junto](#quanto-vai-junto) um pouco.
- **Costas** e **Cabeça** também têm IK e FK. Em FK, o anel delas fica escondido, e você gira cada osso. Uma cabeça em IK mostra o anel dela no lugar dos ossos do pescoço e da cabeça.
- Enquanto isso, os ossos do próprio avatar ali ficam escondidos, porque atrapalhariam. Os ossos aparecem na frente das malhas, porque os controles estão dentro delas.
- **Corpo** tem dois botões, **Ligado** e **Desligado**. Desligado, os ossos amarelos ficam escondidos e você gira os do próprio avatar. Ele mantém a pose em que está, e recebe keyframes como um membro. O anel da cabeça se desliga junto (0.16.0).
- Um corpo que já tem animação começa com isso desligado.

### Olhos

**Novo na 0.19.0.** Um avatar cujos ossos dos olhos o Hoard conhece tem uma bola na frente do rosto. Mova-a, e os dois olhos olham para ela.

| Controle deslizante, com a bola selecionada | O que faz |
|---|---|
| **Olhos olham aqui** | Quanto os olhos seguem a bola: totalmente, no começo. Em 0, você gira os ossos dos olhos do próprio avatar |
| **Cabeça vira para cá** | Quanto a cabeça também vira para ela: nada, no começo |

- Os olhos giram até 25° para os lados e 15° para cima ou para baixo, e a cabeça até 70° e 45°, então uma bola atrás do avatar não vira os olhos dele do avesso.
- **Ela acompanha a cabeça** no começo. Escolha **Círculo no chão** ou **Nada** em **Acompanha**, e os olhos ficam em um ponto só enquanto o avatar se move.
- Olhos que já têm animação continuam como estão, até você aumentar **Olhos olham aqui**.
- Em muitos avatares, os olhos também se movem por chaves de formato (shape keys), ou só por elas. Elas ficam em [Chaves de formato](#chaves-de-formato).

### Quanto vai junto

**Novo na 0.16.0.** Quando você gira a cabeça, o seu pescoço também gira. Aqui também. Selecione o anel de uma mão, de um pé ou da cabeça, e os controles deslizantes dele aparecem em **Controle selecionado**, embaixo de **Controles de pose**:

| Controle deslizante | No anel de | O que ele faz |
|---|---|---|
| **Torção do antebraço** | uma mão | Quanto da torção da mão o antebraço acompanha: metade no começo, como no Unity |
| **Torção da canela** | um pé | O mesmo para a canela: um quarto no começo, porque mais do que isso vira o joelho para fora |
| **Parte do ombro** (**novo na 0.17.0**) | uma mão | Quanto o ombro acompanha a mão: para cima quando você a levanta, e para a frente quando ela se estende. Metade no começo |
| **Parte do pescoço** | a cabeça | Quanto do giro da cabeça o pescoço acompanha: metade no começo |
| **Inclinação do peito** | a cabeça | Quanto o peito se inclina para onde você move a cabeça: um quarto no começo |
| **Girar com o corpo** | a cabeça | Em 1, a cabeça gira com o corpo. Em 0, continua virada para o mesmo lado |

- Em 0, nada vai junto. Clique em um deles com o botão direito para inserir um keyframe.
- **Controles de pose** avisa quando o pescoço ou a cabeça está dobrado mais de 40°, mais do que a maioria dos pescoços dobra. Gire também o peito para ficar mais natural.

### Caudas

**Novo na 0.12.0.** Cada cauda no quadril de um avatar ganha uma bola na ponta.

- **IK:** mova a bola, e a cauda se curva até ela. A bola vai junto quando você move ou gira o quadril.
- **FK:** você a gira osso por osso, com ossos que se ligam. **Desligado** deixa você girar os da própria cauda. Ela mantém a pose em que está quando você passa de um para outro, e em IK ela se curva a partir dessa forma: para enrolar uma cauda do seu jeito, gire os ossos dela em FK, escolha IK, e depois mova a bola.
- **O arco na base** (**novo na 0.19.0**) enrola a cauda inteira em FK: selecione-o e aperte **R**, **X**, **X**. Cada osso gira uma parte igual, e a ponta gira o dobro do arco. Por cima disso, gire os ossos um por um.
- **Ela pode ficar onde está enquanto o quadril se move** (**novo na 0.19.0**). Em IK, selecione a bola e escolha **Círculo no chão** ou **Nada** em [Acompanha](#o-que-um-controle-acompanha). Em FK, selecione o primeiro círculo e diminua **Girar com o corpo**.
- Um avatar com várias caudas tem uma bola e uma linha para cada: **Cauda 1**, **Cauda 2** e assim por diante.
- Uma cauda é encontrada pelos nomes dos ossos: **Tail**, **tail_01**, **しっぽ**, **꼬리** e parecidos. Um rabo de cavalo não é uma, nem as abas de um casaco. Ela precisa de dois ossos ou mais.

### Keyframes

Selecione os controles que você moveu e aperte **I**, como com qualquer osso.

Para criar keyframes em todos eles, também de se seguem em IK ou FK e do que acompanham:

1. Em **Inserção de chaves** (Keying), na Linha do tempo, escolha **Whole Character (Selected Bones Only)** como conjunto de chaves. É do próprio Blender.
2. Aperte **A** sobre a vista 3D para selecionar todos os controles que aparecem.
3. Aperte **I**.

Ligue a **Inserção de chaves automática** (Auto Keying) do Blender antes de passar de IK para FK em uma animação, ou o contrário. Assim a mudança acontece naquele quadro. Sem ela, a mudança é aos poucos, de um keyframe ao outro, e o braço ou a perna escorrega.

### A mesma pose do outro lado

**Novo na 0.19.0.** O Blender consegue inverter uma pose, como num espelho: o que a mão esquerda fazia, a direita faz. Selecione todos os controles com **A**, aperte **Ctrl+C** e depois **Ctrl+Shift+V** (**Paste Pose Flipped**, no menu **Pose** do Blender), aqui ou em outro quadro. Funciona em IK e em FK, e também com os dedos, a cabeça, a cauda e os olhos. Só o que está visível recebe a pose, então mude cada parte para IK ou FK antes.

Se foi uma versão mais antiga do Hoard que deu os controles ao avatar, remova-os com **Remover controles** e adicione de novo antes.

### Auto IK

**Novo na 0.15.0.** O Blender tem um IK próprio, que não precisa de controles: com **Auto IK** (Cinemática inversa automática) ligado, puxe um osso, e os anteriores se curvam. Ele só passa por ossos que se ligam, o que os do próprio avatar raramente fazem. Os que você gira em **FK** se ligam, então funciona em todos eles.

1. Escolha **FK** para o membro ou a cauda, ou para **Cabeça**. As costas funcionam dos dois jeitos.
2. Aperte **Cinemática inversa automática** (Auto IK), embaixo em **Controles de pose**. É o botão do próprio Blender, que também fica em **Ferramentas** (Tool), na barra lateral.
3. Selecione um daqueles círculos e aperte **G**. Um braço ou uma perna se curva do ombro ou do quadril até o osso que você puxa, e a cabeça, o pescoço e as costas se curvam do quadril para cima. O que está mais perto do osso que você puxa se curva mais (0.16.0). **Page Up** e **Page Down** dizem quantos ossos vão junto.

- **Um dedo** se curva até onde você puxa a ponta dele, com o braço em IK ou em FK (0.17.0).
- **O primeiro osso** de um braço, de uma perna ou de uma cauda só gira: não há nada antes dele para se curvar.
- **O quadrado e o osso do quadril** são movidos, como sem isso.

### Sobre todos eles

- **Os ossos do próprio avatar ficam como estão:** os nomes deles, onde repousam, e aquilo em que as malhas se apoiam. Os adicionados ficam em coleções de ossos só deles, como **Pose Controls: Body**, e em **Pose Controls (workings)**, que fica escondida. Eles não vão com [Enviar para o Unity](#enviar-para-o-unity).
- **Remover controles** tira tudo isso. O avatar mantém a pose em que está.
- **Os controles de uma versão anterior** continuam como estão. **Adicionar os controles que faltam** adiciona o que é novo desde então: os do corpo e da cauda (0.12.0), o anel no peito (0.13.0), os da cabeça, do quadril e os ossos em FK dos membros (0.15.0), o círculo no chão e o que vai junto (0.16.0), os dos dedos, dos pés e dos ombros (0.17.0), o anel no peito que gira e o que cada controle acompanha (0.18.0), e a bola dos olhos, o arco de uma cauda e em volta de que o quadrado do quadril gira (0.19.0). Ele mantém a pose, e o que tem animação continua como está: nada vai junto com um anel animado até você mexer nos controles deslizantes dele, e, em um corpo animado, nenhum ombro acompanha a mão antes disso. O mesmo botão devolve os controles de um braço, de uma perna ou do corpo quando você apagou alguns deles.
- Funciona em qualquer armação cujo corpo, braços ou pernas o Hoard reconhece, não só na de um prefab: pelas configurações do próprio Unity para o avatar, ou pelos nomes dos ossos (**UpperArm_L**, **Left elbow**, **thigh.L** e parecidos). Um membro que ele não reconhece não tem controles.
- Ossos de torção não têm nenhum: mostre-os com [Outros ossos](#o-que-aparece-enquanto-você-faz-uma-pose) e gire-os.
- **Na 0.19.0, cabelo, orelhas e roupas podiam ter controles.** Um avatar que os tem continua se movendo por eles, e **Remover controles** os tira com os outros. Agora, para fazer uma pose com o cabelo ou uma saia, mostre os ossos deles com **Outros ossos** e gire-os.

## Partículas

**Novo na 0.10.0.** Com **Com os sistemas de partículas** marcado, os sistemas de partículas do Unity entram com o prefab ou a cena deles. Toque a linha do tempo para vê-los.

- **Eles ficam onde o Unity os tem.** Um em um avatar vai com o osso em que está. Um que está desligado no Unity começa escondido, e as [opções](#opções) do próprio avatar também mostram e escondem as partículas dele.
- **Eles são do próprio Blender** (**novo na 0.12.0**). Cada um é um objeto com um sistema de partículas, então o que você sabe das partículas do Blender vale para eles.
- **As partículas planas ficam de frente para você** quando você gira a vista. Em um render, ficam de frente para a câmera da cena.

### Toque, ou grave

**Novo na 0.14.0:** elas ficam onde deveriam em qualquer quadro para onde você vá. O Hoard faz o Blender calculá-las para a linha do tempo inteira quando entram. Mova ou faça uma pose com aquilo em que elas estão, ou mude uma das configurações delas, e isso é feito de novo quando você para de mexer por um momento.

O Blender sozinho as calcula um quadro depois do outro, e as esquece quando um arquivo é fechado. Então grave-as para um Blender que não tem o Hoard for Blender, ou que renderiza sem janela:

- **Antes de renderizar pela linha de comando, ou em uma render farm,** escolha **Gerar e gravar todas as físicas** (Bake All Physics) em **Partículas**, na aba do Hoard, e salve. Aí cada quadro também fica certo lá, em qualquer ordem.
- O **X** ao lado desfaz a gravação. Faça isso antes de mudar um sistema.
- **Gerar e gravar todas as físicas** é do próprio Blender, e grava tudo na cena que pode ser gravado: tecido e afins também.
- **Uma cena que começa no quadro 0 ou 1** já tem fumaça e chuva no ar desde o começo, porque o Blender pode calcular o que veio antes. Em uma que começa depois, elas começam com a cena.
- **Em uma linha do tempo com mais de 3.000 quadros,** ou com menos quadros e muitas partículas, o Hoard faz a primeira parte, e o resto fica certo conforme você toca.

### Como mostrar e esconder

**Partículas**, na aba do Hoard, lista os sistemas de partículas do avatar que você selecionou, ou todos os da cena:

![Confetes e brilhos em volta da mascote, e Partículas na aba do Hoard](https://hoard.furryup.link/img/docs/blender-particles-pt-BR.webp)

1. Mostre todos, ou esconda todos.
2. Mostre ou esconda um.
3. Toque um que só toca uma vez, a partir do quadro em que você está.
4. Grave-os, ou desfaça a gravação.

- **Mostrar tudo** e **Esconder tudo** ligam e desligam todos os listados, na vista e nos renders.
- O botão de cada um o mostra ou esconde.
- Um que só toca uma vez, como uma explosão, tem um botão de tocar ao lado: começa no quadro em que você está. Também começa quando uma das opções do avatar o liga. Se foi gravado, grave de novo.

### Como mudar um

Selecione-o, e abra a aba **Partículas** das Propriedades do Blender. Quantas são é o **Número** em **Emissão**, quanto duram o **Tempo de vida**, a velocidade delas **Normais** em **Velocidade**, e o tamanho delas a **Escala** em **Renderizar** (em inglês: Number, Emission, Lifetime, Normal, Velocity, Scale e Render). O material fica nas imagens que ele mostra, na coleção citada em **Renderizar**.

Um sistema com vários tipos de partícula, ou com rastros, tem vários sistemas de partículas naquela aba.

**Ajustar à cena** aparece quando a cena ficou mais longa do que quando eles entraram, começa em outro quadro, ou tem outra taxa de quadros. Ele os calcula de novo, como são no Unity, então o que você mudou nas configurações deles se perde.

**As partículas que entraram com a 0.12 ou a 0.13** não ficam mais de lado para você quando o arquivo delas é aberto de novo: o Hoard corrige isso ao abrir.

**As partículas que entraram antes da 0.12.0** ficam como estão, com o modificador **Geometry Nodes** delas, e ainda funcionam. Importe o prefab delas de novo para ter as do próprio Blender.

### O que fica como no Unity

| Vem | Não vem |
|---|---|
| Quantas há, de onde vêm, a velocidade delas e quanto duram | Partículas que outras partículas soltam. A mensagem diz quantos desses sistemas ficaram de fora |
| Gravidade, forças, arrasto, e as curvas de velocidade, tamanho, cor e giro | Bater em coisas, e a luz que as partículas dão |
| Imagens com vários quadros, malhas como partículas, as esticadas, e rastros que se curvam | Partículas que vão junto quando aquilo em que estão se move: as que já saíram ficam onde estão |
| Fitas, como um traço de cada partícula à próxima | Uma fita que é uma faixa lisa só |
| A imagem, a cor, a luz e a mistura do material | O que só o shader dele faz, como entortar o que está atrás |

- **Aonde cada uma vai** é calculado como o Unity faz, e a velocidade, a gravidade e o arrasto do Blender são definidos no que chega mais perto. A maioria termina a poucos centésimos do caminho que fizeram. As que andam em círculos vão em linha reta.
- **A turbulência** (o Noise do Unity) faz parte do caminho de cada uma, e do movimento aleatório do Blender. É parecida, não igual.
- A mensagem da importação diz o que um sistema faz no Unity que as partículas do Blender não fazem.
- O próprio Unity escolhe os números aleatórios dele, então nenhuma partícula fica onde o Unity a tinha. O efeito no conjunto é o mesmo.
- No máximo 5.000 partículas de um sistema existem de uma vez, e menos quando cada uma é uma malha detalhada. Na cena inteira são 100.000: em uma cena muito longa, um sistema denso solta menos de cada vez.
- O Visual Effect Graph do Unity não vem.
- Elas são feitas para o Blender, então [Enviar para o Unity](#enviar-para-o-unity) as deixa de fora: o seu projeto do Unity tem as de verdade.

### Elas ficam pretas em um render do Cycles

O Cycles só olha através de um certo número de coisas transparentes, uma atrás da outra, e desenha preto depois disso. O Blender permite 8, e fumaça ou fogo muitas vezes tem mais. O painel **Partículas** mostra então a configuração do Blender para isso. Mude para 32 ou mais.

## Restrições

Com **Com as restrições** marcado, as restrições do VRChat, e as mais antigas do próprio Unity, viram as do Blender nos mesmos ossos e partes: parent, position, rotation, scale, aim e look at.

- Nada se move quando ele entra. Dali em diante, tudo se move como no Unity.
- O que elas seguem fica em uma coleção de ossos escondida chamada **Constraints**: um osso para cada fonte, no lugar em que a parte presa está agora.
- **Você ainda pode posar um osso preso** (**novo na 0.13.0**), como um osso de torção: gire-o, mova-o ou mude o tamanho dele à mão, e isso vai por cima do que a restrição dele faz. A restrição do próprio osso se chama **Held**: diminua a **Influência** (Influence) dela para ter menos disso. Um avatar que você importou antes da 0.13.0 precisa entrar de novo para isso.
- Uma para a qual o Blender não tem equivalente não é definida, e a mensagem diz quantas houve.

Desmarque **Com as restrições** para deixar todas de fora.

## Chaves de formato

- **Elas entram como o Unity as tem.** Os importadores do Blender dão às chaves de formato o nome de outra parte do arquivo, diferente da que o Unity usa, e o Blender 4.4 e os mais antigos podiam perder todas as chaves depois de uma certa. O Hoard for Blender confere as chaves de formato de cada modelo com o arquivo dele, e as refaz, com os nomes que o Unity mostra, onde não são como as do Unity.
- **Como estão definidas.** As chaves de formato de um prefab ficam como o prefab as define, e como as opções dele começam.
- **Manter as chaves de formato no limite** (ligado no começo). Um arquivo pode dizer que uma chave de formato só está completa em 1000, dez vezes o que o Blender supõe. Com isso ligado, nenhuma passa do que o Unity mostra, e a mensagem diz quantas foram mantidas ali. Desligado, elas vão até onde estão definidas.

**Novo na 0.8.0:** uma chave de formato que você define em um prefab no Unity entra como você a definiu, em três casos em que entrava em 0:

- **Uma roupa ligada ao corpo.** Ela fica como o prefab da roupa a define, e as outras chaves de formato dela ainda seguem as do corpo.
- **O animator do avatar.** Um que começa uma chave de formato em outro valor, como um controle no menu dele que começa em 0, não muda mais uma que o prefab define. As opções do VRCFury e do Modular Avatar ainda mudam.
- **Uma parte que o Hoard não encontrou.** A configuração vai para a malha com ossos do modelo, quando ele só tem uma.

A mensagem diz quando manteve uma chave de formato como o prefab a define, ou não conseguiu colocar uma. O console do sistema do Blender (**Janela › Alternar o console de sistema**, Window › Toggle System Console, no Windows) lista cada uma, com o motivo.

## Cenas

**Novo na 0.8.0.** Uma cena do Unity (um arquivo `.unity`) é um lugar inteiro: um mundo, um showroom, um cenário de fotos. Escolha **Cenas** na lista de um produto, ou em um dos seus [projetos do Unity](#os-seus-projetos-do-unity), escolha uma, e **Importar**.

- **Tudo o que é modelo entra onde a cena o tem:** cada modelo e prefab, e os cubos, esferas e planos do próprio Unity, com os materiais do Unity e as chaves de formato. O que está desligado no Unity, ou é só para o editor, fica no seu arquivo, mas escondido.
- **Em coleções.** A cena ganha uma coleção dentro da do produto. Cada objeto do nível mais alto dela que tem mais de uma parte ganha uma coleção própria dentro dessa, com o nome que tem no Unity. Um que é uma parte só entra direto na da cena.
- **Um avatar em uma cena** é montado como o prefab dele seria: as roupas nos ossos dele, os toggles em [Opções](#opções), e as restrições, a não ser que você desmarque **Com as restrições**. Nada em uma cena vai para um avatar que já está no seu arquivo.
- **O mesmo modelo muitas vezes** (cem pedras, por exemplo) usa uma malha só no Blender, então uma cena grande continua leve. Edite um, e todos mudam. Escolha antes **Objeto › Relações › Tornar usuário único** (Object › Relations › Make Single User) para mudar só um.
- **O que não vem:** luzes, câmeras, terreno, sondas de reflexo e de luz, sons, sprites, linhas e rastros, texto 3D, UI, vídeos, zonas de vento, scripts e o céu e a névoa da cena. A mensagem diz quantos de cada ficaram de fora, e **O que há nele** diz isso antes de você importar.
- **Malhas que o Unity fez** (com o ProBuilder, por exemplo, ou um script) não estão em nenhum arquivo de modelo, então não podem vir. A mensagem diz o nome das partes que não conseguiu colocar.
- **Cenas grandes** demoram um pouco. A mascote mostra até onde foi, e **Esc** para e não deixa nada dela para trás. Uma cena em um projeto só é lida, onde está.
- **Se a memória ficar curta** (0.8.1), o Hoard para a cena antes que o Windows ou o Linux feche o Blender, a tira de volta, e diz isso, com espaço de sobra para o Blender poder desfazer. Feche outros programas, desmarque **Com os materiais do Unity** em **Configurações de importação**, ou importe os prefabs da cena um de cada vez.

As [configurações de importação](#configurações-de-importação) dela são as de um prefab, menos **Juntar armações** e **Colocar no avatar**, e com uma própria: **Com a iluminação gravada**.

### Iluminação gravada

**Novo na 0.11.0.** A maioria dos mundos tem a luz calculada no Unity antes, e guardada em imagens chamadas lightmaps. Com **Com a iluminação gravada** marcado, cada parte de uma cena recebe o próprio pedaço dessa luz, então a cena fica iluminada sem nenhuma luz no Blender.

![A mascote em uma sala iluminada pela luz que o Unity gravou para ela](https://hoard.furryup.link/img/docs/blender-lighting-pt-BR.webp)

1. Desliga e liga a luz gravada.
2. A força dela.

- **O que é lido:** o que o próprio Unity guarda com uma cena, e o que o Bakery guarda.
- **Iluminação gravada**, na aba do Hoard, a desliga e liga para tudo o que ela ilumina no seu arquivo, e define a **Força** dela. Desligada, as suas próprias luzes iluminam a cena.
- **Enquanto está ligada, as suas próprias luzes só acrescentam reflexos, e só iluminam metal.** O resto já tem a luz dele, então nada é iluminado duas vezes.
- **Algumas partes são iluminadas por igual,** e a mensagem diz quantas. Para um modelo com **Generate Lightmap UVs** marcado nas configurações, o próprio Unity descobre onde o lightmap fica, e guarda isso onde o Hoard não consegue ler. O mesmo vale para os cubos, esferas, cilindros e cápsulas do próprio Unity. Cada uma recebe a média da própria luz: tão clara quanto no Unity, sem sombras.
- **O que se move não é iluminado por ela.** No Unity, avatares e outras coisas que se movem recebem a luz de sondas de luz, que não vêm. Desligue-a, ou adicione luzes, para iluminá-los.
- **Só o que foi gravado:** luzes que eram ao vivo no Unity, e outros lightmaps para os quais os scripts de um mundo podem mudar, não estão nela.
- **Para as cores do Unity,** escolha **Padrão** (Standard) em **Transformação visual** (View Transform), em **Gerenciamento de cores** (Color Management), nas propriedades de renderização do Blender. A primeira opção do próprio Blender ali é feita para fotos, e fica mais cinza.

## Configurações de importação

**Novo na 0.8.0.** **Importar** mostra antes as configurações daquele tipo de arquivo, com **Importar** para continuar e **Cancelar** para não mudar nada. Elas ficam nas preferências do Blender, então cada importação começa com o que você escolheu por último, em todos os arquivos que você abre.

![As configurações que aparecem antes de uma importação](https://hoard.furryup.link/img/docs/blender-settings-pt-BR.webp)

1. Coloca uma roupa nos ossos do próprio avatar.
2. O que está desligado no Unity entra escondido.
3. Mantém as opções do avatar, para [Opções](#opções).
4. Faz materiais como os do Unity.
5. Maior ou menor do que no Unity.
6. Desmarque isto para importar direto da próxima vez.

| Configuração | Modelos | Prefabs | Cenas | Materiais do Unity | Ligada no começo |
|---|---|---|---|---|---|
| **Juntar armações** | | Sim | | | Sim |
| **Colocar no avatar** | | Sim | | | Sim |
| **Com as restrições** | | Sim | Sim | | Sim |
| **Manter as chaves de formato no limite** | `.fbx` | Sim | Sim | | Sim |
| **Esconder o que o Unity esconde** | | Sim | Sim | | Sim |
| **Preparar as opções dele** | | Sim | Sim | | Sim |
| **Com os sistemas de partículas** | | Sim | Sim | | Sim |
| **Com as texturas** | Sim | | | | Sim |
| **Com os materiais do Unity** | | Sim | Sim | | Sim |
| **Com matcaps** | | Sim | Sim | Sim | Sim |
| **Com brilho** | | Sim | Sim | Sim | Sim |
| **Com a iluminação gravada** | | | Sim | | Sim |
| **Escala** | Sim | Sim | Sim | | 1 |
| **No cursor 3D** | Sim | Sim | Sim | | Não |

Elas ficam em três grupos: **Montando**, **Materiais** e **Para onde vai**.

- **Os materiais dele.** Desmarque **Com os materiais do Unity**, e cada parte mantém os materiais com que o modelo veio, e as texturas principais deles, no lugar dos que o Unity dá. **Com matcaps** e **Com brilho** deixam isso fora do que é feito a partir de um material do Unity.
- **Esconder o que o Unity esconde.** Desmarque, e o que está desligado no Unity também aparece. Um nível de detalhe mais baixo, e o que um shader corta inteiro, continuam escondidos.
- **Preparar as opções dele.** Desmarque, e as opções dele não são guardadas em [Opções](#opções).
- **Com os sistemas de partículas.** Desmarque, e todos ficam de fora. Veja [Partículas](#partículas).
- **Com a iluminação gravada.** Desmarque, e uma cena entra sem a luz que o Unity gravou. Precisa de **Com os materiais do Unity** ligada. Veja [Iluminação gravada](#iluminação-gravada).
- **Para onde vai.** **Escala** o deixa maior ou menor, a partir do tamanho do Unity, e **No cursor 3D** o traz para onde o cursor 3D está, e não para onde está no arquivo dele. Uma roupa colocada em um avatar que está no seu arquivo fica do tamanho do avatar, no avatar.

### Como ir direto

- Desmarque **Perguntar antes de cada importação**, nas configurações ou nas preferências do add-on, para importar direto com o que você escolheu por último.
- A engrenagem ao lado de **Importar** ainda mostra as configurações, sem importar.
- **Shift**-clique em **Importar** faz o contrário, uma vez: com **Perguntar antes de cada importação** ligado, vai direto; com isso desligado, pergunta.
- **Cancelar** põe as configurações de volta como estavam.

Um arquivo `.blend` pergunta o que trazer (com **Só vincular**), e uma imagem tem os dois botões dela. Arrastar um material para uma parte o traz com as configurações como estão, sem perguntar. Um script, ou o Blender sem janela, nunca é perguntado.

## Os seus projetos do Unity

Escolha **Projetos do Unity**, no alto da aba, para importar dos projetos da página **Projetos** do Hoard, com as imagens que você escolheu para eles, com o que você abriu por último pelo Hoard primeiro. Escolha um para ver os prefabs, cenas, modelos, materiais e imagens na pasta **Assets** dele, e nos pacotes guardados na pasta **Packages**. Importar funciona como a partir de um download.

![Um projeto do Unity na aba do Hoard, com o avatar dentro](https://hoard.furryup.link/img/docs/blender-projects-pt-BR.webp)

1. Escolha **Projetos do Unity**.
2. Clique no nome de um projeto para escolhê-lo.
3. O que há nele, por tipo.
4. **Importar** traz o que você escolheu.

- **Importar não muda nada em um projeto.** Os arquivos são lidos onde estão, com o projeto aberto no Unity ou não. Arquivos e pastas cujos nomes começam com um ponto ou terminam com `~`, que o Unity ignora, ficam de fora, e também tudo o que passa por um link.
- **O seu arquivo `.blend` não diz de qual projeto algo veio,** nem onde ele está. As coisas de um projeto não entram na sua lista de créditos, porque não há quem creditar.
- **Imagens.** Um projeto não guarda imagens que possam ser lidas, então outro Blender desenha cada prefab, modelo e material em segundo plano quando você rola até ele. Isso leva alguns segundos, uma vez: a imagem é guardada até o arquivo mudar. Para desligar isso, desmarque **Desenhar imagens do que há nos seus projetos do Unity** nas preferências do add-on.
- **De onde vem a lista.** O Hoard 6.0 beta 10 ou mais novo diz quais projetos tem cada vez que você abre a página **Projetos** dele. Com um Hoard mais antigo, são os projetos da página **Projetos** do mesmo jeito, que ele divide com o Creator Companion e o ALCOM (**novo na 0.8.0**), e os que têm o [Hoard for Unity](Como-usar-o-Hoard-for-Unity). Um projeto que não existe mais fica de fora. Escolha **Recarregar** depois que a lista mudar.

Quando nenhum é listado, a aba diz para abrir **Projetos** no aplicativo do Hoard uma vez.

## Enviar para o Unity

Selecione um modelo e abra **Enviar para o Unity** para colocá-lo em um dos projetos da página **Projetos** do Hoard, como um `.fbx` na pasta **Assets** dele.

![A mascote selecionada, e Enviar para o Unity na aba do Hoard](https://hoard.furryup.link/img/docs/blender-send-pt-BR.webp)

1. O projeto para onde ele vai.
2. A pasta, e o nome do arquivo.
3. Se as imagens dele também vão no arquivo.
4. Envia o que você selecionou.

- **Projeto:** para qual ele vai.
- **Pasta:** onde no projeto, **Assets/From Blender** a não ser que você dê o nome de outra. Ela é criada se não existir. Precisa estar dentro de **Assets**, com nomes simples, sem passar por um link.
- **Nome:** como o arquivo se chama. Vazio, ele recebe o nome do seu modelo: a armação dele, ou o objeto que você escolheu por último.
- **Com as texturas** (desligado no começo) coloca também as imagens dele no arquivo. Deixe desligado para um modelo que já tem os materiais no Unity.
- **Enviar 1 objeto** o escreve.

O que acontece:

- **Ele chega como o Unity gosta:** no tamanho certo e em pé, com os ossos, os pesos e as chaves de formato, na forma em que foi feito e não na pose em que está agora. A armação de uma malha vai junto, então ela mantém os pesos. O que está escondido não pode ser selecionado, então não é enviado.
- **Envie de novo para atualizar.** Com o mesmo nome, o que o usa no Unity passa a ter o novo, porque o `.meta` dele fica como está. O Hoard pergunta antes de substituir um arquivo, e o antigo não pode ser trazido de volta.
- **Esse arquivo é tudo o que é escrito** no projeto. Ele é escrito inteiro antes de receber o nome, então o Unity nunca vê metade de um. Ele não diz onde o projeto está no seu computador, nem leva o que o add-on anotou nos seus objetos.

O Unity o recebe quando você volta a ele.

## Neste arquivo e os seus créditos

**Neste arquivo** lista os produtos que o seu arquivo `.blend` usa, com o criador de cada um:

![Neste arquivo, com o produto de que a mascote veio](https://hoard.furryup.link/img/docs/blender-credits-pt-BR.webp)

1. Seleciona tudo daquele produto.
2. Guarda-o no Navegador de Recursos.
3. Como a lista é escrita.
4. **Copiar créditos** a copia.

- A seta seleciona tudo daquele produto.
- O botão com livros o guarda no [Navegador de Recursos](#o-navegador-de-recursos).
- Diz quando o Hoard baixou uma versão mais nova desde que você o importou, ou quando há uma atualização dele esperando no Hoard.

Conta o que está em uso: os objetos nas suas cenas, os materiais e as imagens deles, e os materiais e imagens guardados sozinhos. Algo que você apagou fica até o arquivo ser salvo e aberto de novo. Até 30 são listados.

**Copiar créditos** copia a lista, para colar onde você compartilha o seu trabalho. Escolha antes como ela é escrita:

| Estilo | O que é cada linha |
|---|---|
| **Lista** | `- Name by Creator (Store) link` |
| **Markdown** | `- [Name](https://…) by Creator (Store)`, embaixo de um título |
| **Por criador** | `Creator: Name, Name` |

Cada link é o da página pública do produto na loja, nunca uma página sua como comprador. Os seus próprios arquivos do **Local** não têm loja no fim.

## O Navegador de Recursos

O botão com livros, ao lado de cada produto em **Neste arquivo**, guarda uma cópia do que você importou no **Navegador de Recursos** (Asset Browser) do Blender, em uma biblioteca chamada **Hoard**. De lá, você pode arrastá-la para qualquer arquivo.

- Ela tem a imagem e o criador do produto, e é organizada por loja e criador.
- É uma cópia de como ele está no seu arquivo agora. Guarde de novo para substituí-la.
- O Blender a adiciona como uma instância só. Para mexer nas partes, use **Objeto › Aplicar › Tornar as Instâncias Reais** (Object › Apply › Make Instances Real), ou escolha não instanciar na caixa que aparece quando você a solta.
- Uma parte que estava escondida continua escondida: o ícone de tela no Esquematizador (Outliner) a mostra.
- A sua lista de créditos sabe de onde ela veio em todos os arquivos para onde você a arrasta.
- As cópias ficam na pasta do próprio Blender para os seus arquivos (`datafiles/hoard_assets`). Apague uma ali para tirá-la.

## Imagens dos seus próprios arquivos

Algo no **Local** muitas vezes não tem imagem. Quando você o importa, o Hoard for Blender faz uma do que você importou: só aquilo, em um fundo liso, com os materiais. Você a vê aqui, no Hoard e no Hoard for Unity.

- Um segundo Blender a desenha em segundo plano, o que leva alguns segundos e não precisa de placa de vídeo. A sua cena, as configurações e o histórico de desfazer não são tocados.
- **Fazer a imagem dele**, com o produto escolhido, desenha uma nova com o que está no seu arquivo: faça uma pose, ou esconda uma parte, antes. Importe algo dele antes, porque a imagem é feita a partir do seu arquivo.
- Ela nunca substitui uma imagem que você escolheu no Hoard, nem uma que veio com os arquivos. Fica na pasta que o Hoard tem para o produto no **Local**, nunca em uma pasta sua.
- Para desligar isso, desmarque **Fazer uma imagem dos seus próprios arquivos quando você os importa** nas preferências do add-on.

## As preferências do add-on

Em **Editar › Preferências › Complementos** (Edit › Preferences › Add-ons), abra **Hoard**:

| Configuração | Ligada no começo | O que ela faz |
|---|---|---|
| **Pasta de downloads do Hoard** | Vazia | A pasta da sua biblioteca, quando não é onde o Hoard diz. Vazia, usa a pasta escolhida em Configurações, no Hoard |
| **Fazer uma imagem dos seus próprios arquivos quando você os importa** | Sim | Algo do **Local** sem imagem ganha uma do que você importou |
| **Desenhar imagens do que há nos seus projetos do Unity** | Sim | Os prefabs, modelos e materiais de um projeto ganham uma imagem quando você rola até eles |
| **Perguntar antes de cada importação** | Sim | **Importar** mostra antes as [configurações de importação](#configurações-de-importação). Desligada, importa com as que você escolheu por último |

Como você mostra os seus produtos e os arquivos deles (**Imagens** ou **Lista**, o tamanho, **Em pastas**), e as [configurações de importação](#configurações-de-importação), também ficam com elas, para todos os arquivos que você abre.

## O que ele lê, escreve e roda

- **Ele só lê a sua biblioteca do Hoard.** Nada nela é mudado, movido ou apagado. A única coisa que ele adiciona é uma imagem para [os seus próprios arquivos](#imagens-dos-seus-próprios-arquivos), na pasta do Hoard para eles.
- **Em um projeto do Unity, ele só escreve um modelo que você envia para lá.** Todo o resto é lido onde está.
- **O que ele tira de um arquivo compactado** vai para a pasta temporária do próprio Blender, e é apagado quando termina de importar.
- **Scripts não são rodados.** Um arquivo `.blend` pode ter scripts: o add-on diz isso, e nunca liga **Executar scripts Python automaticamente** (Auto Run Python Scripts). Ele nunca traz nem roda os scripts de um pacote do Unity. O único programa que ele abre é o próprio Blender, para desenhar uma imagem, com os scripts desligados ali também.
- **Ele confere cada arquivo que tira.** Um nome que leva para fora da pasta é recusado, e também um pacote que diz ter um tamanho impossível. Ele usa o mesmo código do **Ver o conteúdo** do próprio Hoard.
- **Ele confere o lacre do Hoard.** Veja [O lacre do Hoard](#o-lacre-do-hoard).
- **A sua biblioteca continua sua.** O seu arquivo `.blend` guarda o nome, o criador, a loja e a página pública do que você importou, para os créditos, e não o resto da sua biblioteca: nenhuma página de pedido, nenhuma nota, nenhuma pasta do seu computador. Qual produto está escolhido é salvo como um número, então um arquivo que você compartilha nunca leva a lista da sua biblioteca. Quando você importa de um arquivo `.blend`, ou uma animação de um arquivo `.abc` ou `.usd`, o próprio Blender anota onde esse arquivo está, como sempre faz.
- **Ele não se conecta a ninguém.** As únicas coisas que ele abre são a página de uma loja ou uma pasta que você pede, e o Hoard, com **Abrir no Hoard**.
- **O que ele pede ao Blender:** ler a sua biblioteca do Hoard e enviar modelos para os seus projetos do Unity, e a área de transferência, para os seus créditos.

Veja [Segurança e privacidade](Segurança-e-privacidade) para o Hoard como um todo.

## Onde ele guarda as coisas

| O quê | Onde |
|---|---|
| O que há em cada arquivo compactado, e as imagens do Unity disso, para a próxima vez ser na hora | A pasta do próprio add-on (a pasta de usuário de uma extensão, ou `datafiles/hoard_for_blender` quando está instalado como um complemento). Os mais antigos saem primeiro, quando há 400 arquivos ou 512 MB de imagens |
| Cópias pequenas de imagens, primeiros quadros de imagens animadas, imagens desenhadas dos arquivos de um projeto | Também a pasta do próprio add-on |
| Arquivos tirados para importar | A pasta temporária do Blender, apagados depois que entram |
| Cópias guardadas no Navegador de Recursos | `datafiles/hoard_assets`, na pasta do Blender para os seus arquivos |
| Uma imagem de algo do **Local** | A pasta que o Hoard mantém para aquele produto |
| O que você importou, as imagens e as opções dele | O seu arquivo `.blend` |

## O que a mensagem da importação quer dizer

Quando uma importação termina, o Blender diz como foi na barra de status, e guarda isso na **Janela de informações** (Info). Quando algo não entrou como devia, é um aviso. Ela pode dizer:

| Ela diz | O que quer dizer |
|---|---|
| **Name importado.** | Ele entrou, na coleção do produto |
| **Jacket colocado em Avatar.** | Uma roupa foi para o avatar que estava no seu arquivo |
| **3 modelos importados.** / **2 de 3 modelos importados.** | Quantos dos modelos marcados entraram. O nome dos outros vem depois |
| **Parado depois de 2 de 3 modelos.** | Você apertou **Esc**. Os que já entraram ficam |
| **Parado. Nada foi importado.** | Você apertou **Esc** antes de algo entrar |
| **Partes escondidas, como estão no Unity: 4.** | Elas começam desligadas no jogo. Ligue-as em [Opções](#opções) ou no Esquematizador (Outliner) |
| **As opções dele estão na aba do Hoard, em Opções.** | Ele tem opções: veja [Opções](#opções) |
| **Materiais simplificados, para o Blender continuar usável: 12.** | **Novo na 0.14.0.** Veja [Avatares com muitos materiais](#avatares-com-muitos-materiais) |
| **Os sistemas de partículas dele estão na aba do Hoard, em Partículas: 6.** | **Novo na 0.10.0.** Quantos entraram: veja [Partículas](#partículas) |
| **Sistemas de partículas que ficaram de fora, porque são emitidos por outras partículas: 1.** | **Novo na 0.10.0.** Eles só aparecem quando as partículas de outro sistema caem ou acabam, o que as do Blender não fazem |
| **O que elas fazem no Unity e as partículas do Blender não: colisões, luzes.** | **Novo na 0.12.0.** As partículas entraram sem isso: veja [O que fica como no Unity](#o-que-fica-como-no-unity) |
| **Com as restrições: 6.** | Quantas restrições foram definidas |
| **Restrições que não puderam ser definidas: 1.** | O Blender não tem equivalente para elas |
| **Chaves de formato mantidas no que o Unity mostra, que estavam acima disso: 2.** | **Manter as chaves de formato no limite** as manteve ali |
| **Chaves de formato acima do que o Unity mostra: 2.** | Elas vão até onde o arquivo as define, além do que o Unity mostra |
| **2 das texturas dele não foram encontradas.** | Imagens que os materiais dele usam e que não estão no download. Veja [Um modelo entrou cinza](#um-modelo-entrou-cinza) |
| **Arquivos que ele usa e que o Hoard não encontrou: 3.** | Modelos ou materiais de outro download. Veja [Quando ele usa arquivos de outro lugar](#quando-ele-usa-arquivos-de-outro-lugar) |
| **Partes que não puderam ser colocadas: Name.** | A malha delas não está em nenhum dos arquivos de modelo dele, como uma que o próprio Unity fez |
| **Não puderam ser lidos: Name.** | Um prefab ou material nele que não pôde ser lido |
| **Partes ajustadas aos ossos o melhor que o Hoard conseguiu...** | **Novo na 0.8.0.** Um osso em que estão tem escala zero no Unity. Confira como ficaram |
| **Chaves de formato mantidas como o prefab as define, embora o animator dele comece com outras: Name.** | **Novo na 0.8.0.** Veja [Chaves de formato](#chaves-de-formato) |
| **Chaves de formato que uma roupa mantém como o prefab dela as define, em vez de seguir as do corpo: Name.** | **Novo na 0.8.0.** Veja [Roupas no seu avatar](#roupas-no-seu-avatar) |
| **Chaves de formato que o prefab define e que a malha dele não tem: Name.** | **Novo na 0.8.0.** O modelo não tem uma chave de formato com esse nome |
| **Chaves de formato que o prefab define em partes que o Hoard não encontrou: Name.** | **Novo na 0.8.0.** A configuração é de uma parte que ele não encontrou, e o modelo tem mais de uma malha com ossos |
| **Showroom importado: 120 objetos.** | **Novo na 0.8.0.** Uma cena entrou, com quantos objetos |
| **Não trazidos: 3 luzes, 1 câmera.** | **Novo na 0.8.0.** O que uma cena tem que fica no Unity |
| **Partes iluminadas pela iluminação gravada: 120.** | **Novo na 0.11.0.** Quantas partes de uma cena têm a luz do Unity. Veja [Iluminação gravada](#iluminação-gravada) |
| **Dessas, iluminadas por igual...: 30.** | **Novo na 0.11.0.** Partes com a claridade certa, mas sem sombras. Veja [Iluminação gravada](#iluminação-gravada) |
| **O Hoard não encontrou ou não conseguiu ler a iluminação gravada.** | **Novo na 0.11.0.** A cena foi gravada, mas o arquivo com a iluminação dela não está no download nem no projeto, ou não pode ser lido |
| **A animação dele é lida do arquivo enquanto toca...** | Veja [Como importar um modelo](#como-importar-um-modelo) |

Uma mensagem cita os primeiros problemas, e o resto fica fora dela.

## Solução de problemas

### O painel diz...

- **"Nada aqui ainda":** escolha a sua pasta de downloads do Hoard (a que tem o `catalog.json`) com **Escolher pasta...**, ou baixe algo com o Hoard antes.
- **"O catalog.json dessa pasta não é do Hoard":** a pasta que você escolheu não é uma biblioteca do Hoard. Escolha a que o Hoard usa.
- **"Sua biblioteca é de um Hoard mais novo":** atualize o Hoard for Blender.
- **"Não foi possível ler o catálogo do Hoard":** escolha **Sincronizar** no Hoard para escrevê-lo de novo, e depois **Recarregar**.
- **"Algo que não é o Hoard mudou o seu catálogo":** veja [O lacre do Hoard](#o-lacre-do-hoard).
- **"Nada encontrado com isso":** nenhum produto, ou arquivo, tem todas as palavras que você pesquisou. Confira os menus de lojas e conjuntos, e **Só o que o Blender pode abrir**.
- **"Não há nada nele que o Blender possa abrir":** os downloads dele não têm nenhum modelo, arquivo `.blend`, imagem, nem prefab, cena ou material do Unity.
- **"Abra Projetos no app do Hoard uma vez":** nenhum projeto do Unity é conhecido ainda. Abra a página **Projetos** do Hoard, e depois **Recarregar**.

### Um arquivo compactado, ou um arquivo em um

- **"Está trancado com uma senha", "compactado de um jeito que o Blender não lê", ou "um arquivo compactado dentro de outro":** descompacte-o você mesmo, e adicione o que há nele ao [Local](Seus-próprios-pacotes) para tê-lo na lista. Um `.rar` ou `.7z` dentro de um `.zip` também não é lido.
- **"Não foi possível ler. Pode estar danificado":** baixe-o de novo no Hoard.
- **"Esse download mudou desde que o Blender olhou nele":** o Hoard o substituiu. Escolha **Recarregar**, e tente de novo.
- **"Esse arquivo não está mais na sua biblioteca":** escolha **Recarregar**.
- **"O nome dele leva para fora da pasta":** um arquivo com um nome feito para ser escrito em outro lugar. Ele é deixado onde está, para a sua segurança.
- **"Não há espaço para isso no disco":** a pasta temporária do Blender está em um disco cheio. Libere espaço.

### Ao importar

- **"Este Blender não abre arquivos .x":** o importador do Blender para ele está desligado ou não existe mais. Ligue-o em **Editar › Preferências › Complementos**.
- **"O Blender não conseguiu importar Name":** o importador do Blender parou nele. O que o importador disse vem depois. O arquivo pode estar danificado, ou feito para um Blender mais novo.
- **"O Blender não conseguiu abrir Name. Pode ser de um Blender mais novo, ou estar danificado":** um arquivo `.blend` de um Blender mais novo que o seu.
- **"Outra importação está em andamento":** espere, ou aperte **Esc** para pará-la.
- **"O complemento de FBX do próprio Blender está desligado":** ligue-o em **Editar › Preferências › Complementos**.
- **"Não há nada para ver em Name":** um prefab que só tem configurações, sons ou luzes, ou cujos modelos o Hoard não encontrou.
- **"Está salvo no formato binário do Unity":** no projeto do Unity, mude **Edit › Project Settings › Editor › Asset Serialization** para **Force Text**, e exporte o pacote de novo.
- **"Tem objetos demais", ou "prefabs demais uns dentro dos outros":** passa do que o Hoard lê, para manter o Blender seguro.
- **"O Blender estava ficando sem memória, então o Hoard parou a importação em 60%":** nada dela ficou para trás. Feche outros programas, desmarque **Com os materiais do Unity** nas [configurações de importação](#configurações-de-importação), ou, para uma cena, importe os prefabs dela um de cada vez.
- **"Não é um material que dê para ler aqui":** o `.mat` não é um dos materiais do Unity, ou é grande demais para ser um.

### Um modelo entrou cinza

Quando **Materiais simplificados** está na aba do Hoard, não havia espaço para todas as texturas dele: veja [Avatares com muitos materiais](#avatares-com-muitos-materiais). Se não:

O download dele pode não dizer quais texturas ele usa, ou elas não estão nele. Encontre-as em **Imagens**, selecione o objeto e escolha **Como material**. Ou arraste um material da lista para ele.

### Uma roupa não foi para o avatar

- Selecione o avatar, ou o corpo dele, antes de importar a roupa, quando há mais de um no seu arquivo.
- Confira se **Juntar armações** e **Colocar no avatar** estão marcados nas [configurações de importação](#configurações-de-importação).
- Uma roupa sem configurações do VRCFury nem do Modular Avatar vai pelos nomes dos ossos. Uma cujos ossos têm nomes que não se parecem em nada com os do avatar entra sozinha.

### Falta algo em um avatar

- Pode estar escondido, como no jogo: olhe em [Opções](#opções), ou procure o olho dele no Esquematizador (Outliner).
- Uma parte de uma malha pode ficar de fora pelo modificador Mask (Máscara) **Hidden in Unity**. Aperte **Modificadores de máscara** em [Opções](#trabalhar-nas-malhas), ou remova o modificador.
- Os ossos dele podem estar escondidos, como ficam depois que ele ganha controles de pose. Aperte [Outros ossos](#o-que-aparece-enquanto-você-faz-uma-pose).
- Desmarque **Esconder o que o Unity esconde** nas [configurações de importação](#configurações-de-importação) para trazê-lo com tudo à mostra.
- PhysBones, contacts, luzes, sons e animações não vêm.

### Projetos do Unity

- **Nenhum é listado:** abra a página **Projetos** do Hoard, e depois **Recarregar** no Blender.
- **Falta um:** ele não está na página **Projetos** do Hoard, ou a pasta dele não é mais um projeto do Unity.
- **"Esse projeto não está mais lá":** ele foi movido ou apagado. Escolha **Recarregar**.
- **Enviar para o Unity diz que a pasta "leva a outro lugar, ou é um arquivo", ou "não é uma pasta que o Unity possa usar":** dê uma pasta dentro de **Assets**, como **Assets/From Blender**.

### O Blender não oferece uma atualização

Ele foi instalado arrastando o `.zip`. Veja [Por que um `.zip` arrastado não se atualiza](#por-que-um-zip-arrastado-não-se-atualiza).

### Ainda não resolveu

Veja [Solução de problemas](Solução-de-problemas) para o Hoard como um todo, e **Relatar um problema** ali.

## Perguntas frequentes

### O Hoard precisa estar aberto?

Não. O Hoard for Blender lê a biblioteca que o Hoard deixa no seu disco. Só **Abrir no Hoard** abre o aplicativo.

### Ele baixa alguma coisa?

Não. Ele só lê o que o Hoard baixou, e não se conecta a ninguém.

### Importar muda a minha biblioteca ou o meu projeto do Unity?

Não. Os arquivos são lidos onde estão, ou tirados para a pasta temporária do Blender. As únicas coisas que ele escreve são uma imagem para os seus próprios arquivos do **Local**, e um modelo que você envia para um projeto.

### Por que um prefab fica diferente do Unity?

Efeitos de shader (contornos, brilhos, dissoluções) e PhysBones ficam no Unity. O material do Blender é o mais perto que um BSDF Pré-fundamentado (Principled BSDF) chega, com a imagem, a cor, os decalques, o mapa de normais, o metal, a aspereza, o brilho e os matcaps.

### Posso fazer poses com um avatar, ou animá-lo?

Sim. Os ossos dele são do Blender como os de qualquer outro, e os [Controles de pose](#controles-de-pose) deixam você movê-lo pelas mãos e pelos pés, enrolar a cauda dele, e criar keyframes em tudo. As animações dele ficam no Unity.

### Posso importar o menu inteiro de um avatar do VRChat?

Os toggles, botões, controles deslizantes e puppets do menu dele, e os do VRCFury e do Modular Avatar, ficam em [Opções](#opções). O painel diz quantos não podem ser mostrados no Blender, e o fantasma no alto dele os lista.

### Por que não consigo vincular um arquivo `.blend`?

**Só vincular** é só para um arquivo `.blend` que não está dentro de um compactado. Um arquivo tirado de um é apagado depois de importado, então não sobraria nada para vincular.

### Posso usá-lo com uma biblioteca em outro computador?

Sim, quando dá para acessar a pasta daquela biblioteca a partir deste. Escolha-a nas preferências do add-on. O lacre do Hoard é conferido com o Hoard deste computador, então um catálogo que ele não escreveu pode aparecer como mudado.

### Em quais idiomas ele está?

Inglês, japonês, coreano e português do Brasil, conforme o idioma do Blender.

### Ele é gratuito?

Sim, e de código aberto, com a licença MIT, como o Hoard.
