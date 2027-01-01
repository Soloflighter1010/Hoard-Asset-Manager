<!-- Translated from Hoard-for-Blender (English 49db171ef94a). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Hoard-for-Blender">English</a> · <a href="Hoard-for-Blenderの使い方">日本語</a> · <a href="Hoard-for-Blender-사용법">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O **Hoard for Blender** traz o que o Hoard baixou para o Blender, para você importar um modelo sem procurá-lo, descompactá-lo nem baixá-lo de novo. Ele é para o Blender 4.0 e mais novo.

Esta página é uma olhada rápida. O [guia completo do Hoard for Blender](Guia-completo-do-Hoard-for-Blender) passa por tudo o que ele faz, cada botão e configuração, e o que as mensagens querem dizer.

## O que ele faz

Na vista 3D, abra a barra lateral (aperte **N**) e escolha a aba **Hoard**.

![A aba do Hoard ao lado da vista 3D, com a mascote importada](https://hoard.furryup.link/img/docs/blender-tab-pt-BR.webp)

1. O que é listado: os seus downloads, ou os seus projetos do Unity.
2. Pesquise por nome, criador, loja ou tag.
3. Imagens grandes ou uma lista, e o tamanho das imagens.
4. Clique no nome de um produto para escolhê-lo.
5. Esconde os produtos que não têm nada para o Blender.

- **Encontre um produto:** tudo o que o Hoard baixou, com a imagem. Pesquise por nome, criador, loja ou tag, ou mostre uma loja ou um dos seus [conjuntos](Conjuntos). **Só o que o Blender pode abrir** esconde os produtos que não têm nenhum modelo, arquivo `.blend` ou arquivo compactado.
- **Do tamanho que você quiser.** Os seus produtos são imagens grandes, uma página de cada vez. As lupas com **+** e **-** as aumentam e diminuem. Quando uma já ocupa a largura da barra lateral, arraste a borda da barra: ela cresce junto. **Imagens** e **Lista**, ao lado, alternam entre imagens e uma lista, e o Blender lembra como você prefere.
- **Veja o que há nele.** Escolha um produto, e o Hoard lista os avatares, prefabs, cenas, modelos, arquivos `.blend`, materiais e imagens dos downloads dele, também os que estão dentro de um `.zip`, de um `.unitypackage`, ou de um `.unitypackage` em um `.zip`. Nada é descompactado para olhar, e o que há em um arquivo compactado é lembrado, então na próxima vez é na hora.
- **Um avatar inteiro, como ele é no Unity.** Importe um **prefab** do Unity, e o Hoard o monta: cada modelo que ele usa, cada parte onde o Unity a tem, com os materiais do Unity e as chaves de formato como estão definidas. As roupas ficam nos ossos do próprio avatar, então fazer uma pose com o avatar também mexe as roupas. Veja [Prefabs](#prefabs).
- **Faça poses pelas mãos, pelos pés e pela cauda** (0.9.0). Dê controles a um avatar, mova uma mão, um pé ou a ponta da cauda, e o resto acompanha. O corpo gira por ossos que se ligam, do quadril à cabeça (0.12.0), as costas se curvam pelo peito (0.13.0), e há um controle para a cabeça e um para o quadril (0.15.0). O pescoço, o peito e os antebraços vão junto, como os seus (0.16.0), as mãos se fecham e os pés rolam (0.17.0), e uma mão pode ficar apoiada no quadril (0.18.0). Os olhos olham para onde você disser, e o cabelo, as orelhas e a saia se enrolam (0.19.0). Veja [Controles de pose](#controles-de-pose).
- **Fogo, faíscas, fumaça e chuva** (0.10.0). Os sistemas de partículas de um prefab ou de uma cena também entram, como os do próprio Blender (0.12.0), e tocam com a linha do tempo. Mostre e esconda-os na aba do Hoard. Veja [Partículas](#partículas).
- **Uma cena inteira** (0.8.0). Importe uma **cena** do Unity, e cada modelo e prefab dela entra onde a cena o tem, iluminado como foi gravado no Unity (0.11.0). Veja [Cenas](#cenas).
- **Materiais do Unity:** importe um `.mat` para ter um material do Blender parecido com ele, com as texturas, no objeto selecionado. Ou aperte no nome dele e arraste-o para uma parte de algo na vista 3D (0.7.0). A imagem dele acompanha o ponteiro, e as faces em que ele ficaria se acendem (0.7.1). Entre as imagens, dá para arrastar um também pela imagem.
- **Importe** um modelo: `.fbx`, `.obj`, `.glb`, `.gltf`, `.vrm`, `.stl`, `.ply`, `.usd` e `.abc` (e `.dae`, nos Blenders que ainda o abrem), com os importadores do próprio Blender. Só o arquivo que você escolheu é tirado do arquivo compactado. Ele entra em uma coleção com o nome do produto.
- **Vários de uma vez:** marque os modelos que quiser, ou escolha **Marcar tudo**, e importe-os juntos. Arraste pelas caixas para marcar muitos. Cada um entra em uma coleção própria dentro da do produto, então dá para esconder um sem os outros.
- **Configurações antes de cada importação** (0.8.0): o tamanho, o lugar e o que vem junto. Veja [Configurações de importação](#configurações-de-importação).
- **Com as texturas.** Um modelo de um pacote do Unity entra com as imagens que os materiais do Unity dele usam, a cor e o mapa de normais, quando o Blender sozinho o traria cinza. Um modelo que cita as texturas recebe as de mesmo nome do download. Desmarque **Com as texturas** para só o modelo. Efeitos de shader (contornos do lilToon ou do Poiyomi, brilhos e afins) são do Unity: eles não vêm junto.
- **De um arquivo `.blend`,** escolha quais coleções, e objetos que não estão em nenhuma, trazer, ou **Só vincular**, para usá-los da sua biblioteca sem copiá-los para o seu arquivo.
- **Imagens:** **Adicionar imagem** coloca uma no seu arquivo, e **Como material** faz um material que a mostra, no objeto selecionado.
- **Credite os criadores.** **Neste arquivo** lista os produtos que o seu arquivo usa, e **Copiar créditos** copia essa lista, como lista, em Markdown ou por criador, para colar onde você o compartilha. O link de cada produto é o da página pública dele, nunca uma página sua como comprador. Também diz quando o Hoard baixou uma versão mais nova desde que você o importou, ou quando há uma atualização esperando no Hoard.
- **Página da loja** e **Pasta** abrem a página do produto na loja, e a pasta dele na sua biblioteca. **Abrir no Hoard** o mostra no aplicativo do Hoard (6.0 ou mais novo).

Um pacote grande leva um momento para ser lido. A mascote do Hoard mostra até onde a importação foi (0.14.0): ela é montada como um avatar sobre a vista 3D, de um contorno vazio à armação e às cores, e ganha vida quando tudo entrou. Ela também fica no alto da aba do Hoard, com um botão para parar a importação. **Esc** também para: de vários modelos, os que já entraram ficam. Só uma importação roda de cada vez. Uma importação pode ser desfeita como qualquer outra coisa no Blender, vários modelos em um passo só.

Ele fala inglês, japonês, coreano e português do Brasil, conforme o idioma do Blender.

## Como ver o que há em um download

![Um produto escolhido, com os arquivos do download dele](https://hoard.furryup.link/img/docs/blender-product-pt-BR.webp)

1. O que há no download, por tipo.
2. Clique no nome de um arquivo para escolhê-lo. O botão ao lado o importa.
3. **Importar** traz o escolhido.
4. A engrenagem mostra as [configurações de importação](#configurações-de-importação).
5. **O que há nele** lista as partes, sem importar.

- **Nas pastas deles** (0.7.0). Quando há mais do que alguns arquivos, você os vê nas pastas em que estão. Clique em uma pasta para abri-la, e na linha acima da lista para voltar. O botão de pasta ao lado da pesquisa desliga isso, para uma lista longa só. O lugar de onde os arquivos vieram tem um ícone próprio: uma caixa para um pacote do Unity, um zip para um `.zip`, e uma unidade para as pastas **Assets** e **Packages** em que um projeto ou um pacote os guarda, com os pacotes em **Packages** também como caixas. A pasta em que todos estão fica em uma moldura no alto.
- **Pesquisar** (0.7.0). Digite palavras do nome de um arquivo, ou do nome de uma pasta em que ele está. A pesquisa olha em todas as pastas, e os números ao lado de **Prefabs**, **Modelos** e dos outros mostram quantos correspondem.
- **Cada arquivo tem uma imagem** (0.5.0): a que o Unity guarda dele no pacote. Uma imagem que o Unity não guardou, ou uma em um `.zip`, ganha uma feita dela quando você rola até lá. As cópias pequenas ficam na pasta do próprio add-on, então na próxima vez é mais rápido. Um arquivo sem imagem mostra o ícone do tipo dele.
- **Do tamanho que você quiser** (0.5.0). As lupas com **+** e **-** acima dos arquivos aumentam e diminuem as imagens deles, como as dos seus produtos, até a largura toda da barra lateral. Clique no nome de um arquivo para escolhê-lo, ou no botão ao lado para importá-lo. **Lista** mostra uma linha para cada um, com a imagem do escolhido embaixo de **Importar**. As imagens do Unity são pequenas (128 pixels), então uma imagem desenhada maior que isso é lida do download para ficar nítida; modelos, materiais e prefabs só têm as do Unity.
- **O que há nele** (0.5.0), embaixo do **Importar** de um prefab, lista as partes dele sem importá-lo: o que está dentro do quê, os materiais de cada parte, e quais começam escondidas. Também diz quantos arquivos ele usa que não estão no download. Em uma lista longa dá para pesquisar, pelo nome de uma parte ou do material dela (0.7.0).

## Os seus projetos do Unity

**Projetos do Unity**, no alto da aba (0.5.0), lista os projetos da página **Projetos** do Hoard, com as imagens que você escolheu para eles. Escolha um para ver os prefabs, cenas, modelos, materiais e imagens na pasta **Assets** dele, e nos pacotes guardados na pasta **Packages**. Importar funciona como a partir de um download: um prefab ou uma cena entra como está configurado, e um modelo com os materiais do Unity dele.

- **Importar não muda nada em um projeto.** Os arquivos são lidos onde estão, com o projeto aberto no Unity ou não. O seu arquivo `.blend` não diz de qual projeto algo veio, nem onde ele está.
- **Os prefabs, modelos e materiais dele têm imagens** (0.7.0). Um projeto não guarda nenhuma que possa ser lida, então outro Blender desenha cada uma em segundo plano quando você rola até ela. Isso leva alguns segundos, uma vez: a imagem é guardada até o arquivo mudar. Um que não tem nada para ver, como um som, mostra o ícone do tipo dele. Para desligar isso, desmarque **Desenhar imagens do que há nos seus projetos do Unity** nas preferências do add-on.
- **Eles vêm do Hoard.** O Hoard (6.0 beta 10 ou mais novo) diz quais projetos tem cada vez que você abre a página **Projetos** dele. Com um Hoard mais antigo (0.8.0), são os projetos da página **Projetos** do mesmo jeito, que ele divide com o Creator Companion e o ALCOM, e os que têm o [Hoard for Unity](Como-usar-o-Hoard-for-Unity). Escolha **Recarregar** depois que a lista mudar.

## Como enviar um modelo para o Unity

Selecione um modelo e abra **Enviar para o Unity** (0.6.0) para colocá-lo em um dos projetos da página **Projetos** do Hoard. Ele entra na pasta **Assets** do projeto como um `.fbx`, em **Assets/From Blender**, a não ser que você dê o nome de outra pasta.

- **Ele chega como o Unity gosta:** no tamanho certo e em pé, com os ossos, os pesos e as chaves de formato, na forma em que foi feito e não na pose em que está agora. A armação de uma malha vai junto. O que está escondido não pode ser selecionado, então não é enviado.
- **Envie de novo para atualizar.** Com o mesmo nome, o que o usa no Unity passa a ter o novo. O Hoard pergunta antes de substituir um arquivo, e o antigo não pode ser trazido de volta.
- **Com as texturas** coloca também as imagens dele no arquivo. Deixe desligado para um modelo que já tem os materiais no Unity.
- Esse arquivo é tudo o que é escrito no projeto. Ele não diz onde o projeto está no seu computador, nem leva o que o add-on anotou nos seus objetos.

O Unity o recebe quando você volta a ele.

## Como guardar coisas no Navegador de Recursos

O botão com livros, ao lado de cada produto em **Neste arquivo** (0.6.0), guarda uma cópia do que você importou no **Navegador de Recursos** (Asset Browser) do Blender, em uma biblioteca chamada **Hoard**. De lá, você pode arrastá-la para qualquer arquivo.

- Ela tem a imagem e o criador do produto, e é organizada por loja e criador.
- É uma cópia de como ele está no seu arquivo agora. Guarde de novo para substituí-la.
- O Blender a adiciona como uma instância só. Para mexer nas partes, use **Objeto › Aplicar › Tornar as Instâncias Reais** (Object › Apply › Make Instances Real), ou escolha não instanciar na caixa que aparece quando você a solta.
- Uma parte que estava escondida continua escondida: o ícone de tela no Esquematizador (Outliner) a mostra.
- A sua lista de créditos sabe de onde ela veio em todos os arquivos para onde você a arrasta.
- As cópias ficam na pasta do próprio Blender para os seus arquivos (`datafiles/hoard_assets`). Apague uma ali para tirá-la.

## Imagens dos seus próprios arquivos

Algo no **Local** muitas vezes não tem imagem. Quando você o importa, o Hoard for Blender faz uma do que você importou (0.5.0): só aquilo, em um fundo liso, com os materiais. Você a vê aqui, no Hoard e no Hoard for Unity.

- Um segundo Blender a desenha em segundo plano, o que leva alguns segundos e não precisa de placa de vídeo. A sua cena, as configurações e o histórico de desfazer não são tocados.
- **Fazer a imagem dele**, com o produto escolhido, desenha uma nova com o que está no seu arquivo: faça uma pose, ou esconda uma parte, antes.
- Ela nunca substitui uma imagem que você escolheu no Hoard, nem uma que veio com os arquivos. Fica na pasta que o Hoard tem para o produto no Local, nunca em uma pasta sua.
- Para desligar isso, abra as preferências do add-on e desmarque **Fazer uma imagem dos seus próprios arquivos quando você os importa**.

## Configurações de importação

**Importar** mostra antes as configurações daquele tipo de arquivo (0.8.0), com **Importar** para continuar e **Cancelar** para não mudar nada. Cada importação começa com o que você escolheu por último, em todos os arquivos que você abre: isso fica com as preferências do Blender.

- **Modelos:** **Com as texturas**, **Manter as chaves de formato no limite** (para um `.fbx`), e para onde vai.
- **Prefabs:** **Juntar armações**, **Colocar no avatar**, **Com as restrições**, **Manter as chaves de formato no limite**, **Esconder o que o Unity esconde**, **Preparar as opções dele**, **Com os sistemas de partículas**, os materiais, e para onde vai.
- **Cenas:** as mesmas de um prefab, menos as duas sobre um avatar que já está no seu arquivo, e **Com a iluminação gravada**.
- **Materiais do Unity:** **Com matcaps** e **Com brilho**.
- **Os materiais dele.** Desmarque **Com os materiais do Unity**, e cada parte mantém os materiais com que o modelo veio, e as texturas principais deles, no lugar dos que o Unity dá. **Com matcaps** e **Com brilho** deixam isso fora do que é feito a partir de um material do Unity.
- **Esconder o que o Unity esconde.** Desmarque, e o que está desligado no Unity também aparece. Um nível de detalhe mais baixo, e o que um shader corta inteiro, continuam escondidos.
- **Preparar as opções dele.** Desmarque, e as opções dele não são guardadas em [Opções](#opções).
- **Com os sistemas de partículas.** Desmarque, e eles ficam de fora. Veja [Partículas](#partículas).
- **Com a iluminação gravada.** Desmarque, e uma cena entra sem a luz que o Unity gravou. Veja [Cenas](#cenas).
- **Para onde vai.** **Escala** o deixa maior ou menor, a partir do tamanho do Unity, e **No cursor 3D** o traz para onde o cursor 3D está. Uma roupa colocada em um avatar que está no seu arquivo fica do tamanho do avatar, no avatar.

Para importar direto, desmarque **Perguntar antes de cada importação** ali, ou nas preferências do add-on. A engrenagem ao lado de **Importar** ainda mostra as configurações, e **Shift**-clique em **Importar** pergunta uma vez. Com **Perguntar antes de cada importação** ligado, **Shift**-clique vai direto, uma vez. Um arquivo `.blend` pergunta o que trazer, e uma imagem tem os dois botões dela. Arrastar um material para uma parte o traz com as configurações como estão, sem perguntar.

## Prefabs

Os prefabs de um pacote do Unity são os avatares e as roupas dele como quem os fez, ou você, os configurou. Os avatares têm uma lista própria (0.9.0): escolha **Avatares** na lista de um produto, ou em um dos seus projetos do Unity, para ver cada prefab com o Avatar Descriptor do VRChat, e cada um feito a partir de um prefab assim. Roupas e acessórios ficam em **Prefabs**. Importe um:

- **Ele começa como o avatar no jogo.** O que os toggles e os animators dele deixam desligado está no seu arquivo, mas escondido: ligue em [Opções](#opções), ou clique no olho dele no Esquematizador (Outliner). Isso é lido do animator do próprio avatar, e do VRCFury e do Modular Avatar. Partes de uma malha que o Poiyomi ou o lilToon não desenham (o descarte por blocos de UV deles) ficam de fora por um modificador **Mask** (Máscara), **Hidden in Unity**, que você pode desligar.
- **As roupas ficam no avatar.** As configurações do VRCFury e do Modular Avatar dizem em qual osso cada uma fica, e para uma roupa sem nenhum dos dois, os nomes dos ossos dizem. Ossos que o avatar não tem (os de uma saia, os de uma cauda) são adicionados a ele. Onde as chaves de formato de uma roupa seguem as do corpo no Unity, elas seguem aqui.
- **O prefab só de uma roupa** vai para o avatar que já está no seu arquivo: o que você selecionou, ou o único que há. Não importa se você moveu, mudou o tamanho ou fez uma pose com o avatar depois. Desmarque **Colocar no avatar** para trazê-la sozinha.
- **Juntar armações** (0.7.0) é o que as coloca nos ossos do próprio avatar. Desmarque nas [configurações de importação](#configurações-de-importação), e cada roupa mantém a própria armação, que vai para onde o avatar vai mas não acompanha a pose dele.
- **Coleções de ossos** (0.7.0). Os ossos do avatar ficam em uma para cada armação de que ele é feito, com o nome que ela tem no Unity.
- **Materiais** dos shaders do próprio Unity, do lilToon e do Poiyomi viram materiais do Blender: a imagem, a cor, as partes transparentes, o mapa de normais, o metal, a aspereza, o brilho e os matcaps (0.7.0). Cada matcap fica em uma moldura com o nome dele no Editor de Sombreador (Shader Editor), e também cada decalque do Poiyomi, e a segunda e a terceira cor do lilToon (0.14.0). Contornos, brilhos e outros efeitos ficam no Unity. Um material de um shader que o Hoard não conhece entra pelo nome que as imagens e cores dele têm (0.15.0).
- **Restrições** (0.7.0), as do VRChat e as do próprio Unity, viram as do Blender nos mesmos ossos e partes. O que elas seguem fica em uma coleção de ossos escondida, **Constraints**. Um osso preso por uma, como um osso de torção, ainda pode ser posado à mão, por cima (0.13.0). Uma para a qual o Blender não tem equivalente não é definida, e o Hoard diz quantas houve. Desmarque **Com as restrições** para deixar todas de fora.
- **As chaves de formato ficam no limite** (0.7.0). Uma que passa do que o Unity mostra fica no máximo que o Unity mostra. Desmarque **Manter as chaves de formato no limite** para tê-la como está definida.
- **O que não vem:** PhysBones, contacts, luzes, sons e animações.
- **Roupas sozinhas aparecem,** mesmo quando a opção delas começa desligada (0.6.0).

Um prefab feito com arquivos de outro download (um avatar montado no seu próprio projeto, por exemplo) entra sem eles, e o Hoard diz quantos não encontrou. Se você mesmo exportar um prefab do Unity, deixe **Include dependencies** marcado, para que tudo o que ele usa esteja no pacote.

### Avatares com muitos materiais

O Blender podia travar em um, ou ser fechado. Agora os materiais são carregados um de cada vez, e os que não cabem ficam em uma cor lisa (0.14.0). **Esc** para isso. **Materiais simplificados**, na aba do Hoard, carrega o resto, ou só os do que você selecionou. [O guia](Guia-completo-do-Hoard-for-Blender#avatares-com-muitos-materiais) diz mais.

### Opções

Selecione um avatar que você importou, ou qualquer parte dele, e abra **Opções** (0.6.0). As opções dele estão ali, nos menus em que ficam: os toggles e botões do menu do próprio avatar no VRChat, descobertos pelos animators dele, e os feitos com o VRCFury ou o Modular Avatar. Cada uma mostra ou esconde o que faz no VRChat, e muda as mesmas chaves de formato, então o corpo embaixo de uma jaqueta fica escondido com a jaqueta vestida.

- **Os menus se abrem e fecham** (0.14.0), com uma pesquisa, uma estrela no que vem ligado, e **Redefinir opções** para voltar a isso.
- Elas ficam no seu arquivo `.blend`, então funcionam sem o download, e depois que você muda nomes.
- Uma roupa que você coloca no avatar adiciona as dela.
- Desligar uma põe as chaves de formato dela de volta como estavam quando ele entrou.
- As opções de um seletor de roupas, que usam a mesma configuração do avatar, desligam umas às outras, como no VRChat.
- Um radial puppet no menu dele é um controle deslizante, com botões de 0 a 100. As opções do menu se combinam, como no VRChat.
- Um two-axis puppet é um controle deslizante para cada direção em que ele se mexe. As opções podem trocar o material de uma parte, ou deixar de fora blocos do mapa UV de um material do Poiyomi ou do lilToon.
- Elas também mudam o tamanho de ossos e partes, os movem e giram, e mudam as cores, o brilho, os matcaps e a transparência de um material (0.13.0). A sua própria pose e as suas próprias mudanças em um material são mantidas. O que não pode ser mostrado no Blender é contado embaixo delas, e o fantasma no alto lista.

### Controles de pose

Selecione um avatar que você importou, ou qualquer parte dele, e abra **Controles de pose** (0.9.0). **Adicionar controles de IK e FK** dá a ele um anel em cada mão e pé, uma bola para onde cada cotovelo e joelho aponta, e uma bola na ponta da cauda (0.12.0). Você já fica no Modo de pose, pronto para movê-los.

- **IK:** mova ou gire um anel, e o braço ou a perna o segue. Mova o quadril, e os pés ficam onde estão. Mova a bola na ponta da cauda, e a cauda se curva até ela.
- **FK:** você gira osso por osso, com ossos que se ligam (0.15.0). **Desligado** deixa você girar os do próprio avatar. Cada braço, perna e cauda tem um botão para cada um, e mantém a pose em que está quando você muda. O controle deslizante ao lado pode ter keyframes, e fica em um ponto entre os dois.
- **O corpo** (0.12.0) ganha ossos amarelos que se ligam do quadril à cabeça, para girar. Mova o quadrado no quadril, e tudo vai junto (0.15.0). Mova o anel no peito (0.13.0), e as costas se curvam; gire-o, e o peito gira (0.18.0). Mova ou gire o anel em volta da cabeça (0.15.0), e o pescoço e a cabeça acompanham. Desligue **Corpo** para usar ali os ossos do próprio avatar.
- **O círculo no chão** (0.16.0) move e gira o avatar inteiro, com as mãos e os pés.
- **O que vai junto** (0.16.0): o pescoço acompanha metade do giro da cabeça, um antebraço metade da torção da mão, e o peito se inclina um pouco. Um ombro acompanha a mão dele (0.17.0). Selecione o anel de uma mão, de um pé ou da cabeça, e os controles deslizantes dele aparecem em **Controles de pose**.
- **Mãos** (0.17.0): um controle deslizante fecha cada mão, com as pontas dos dedos na palma. Há seis poses de mão para escolher, e cada dedo tem um controle para dobrá-lo.
- **Pés** (0.17.0): gire o arco atrás de um calcanhar, e o pé rola sobre os dedos, ou para trás sobre o calcanhar.
- **O que um controle acompanha** (0.18.0): selecione o anel de uma mão e escolha **Quadril** em **Acompanha** para que ela fique apoiada ali, ou **Nada** para que fique em uma parede. Vale também para os pés, os cotovelos, os joelhos e a cabeça.
- **Olhos** (0.19.0): mova a bola na frente do rosto, e os olhos olham para ela. A cabeça também pode virar para lá.
- **Cabelo, orelhas e roupas** (0.19.0) dá a cada mecha de cabelo, orelha ou lado de uma saia um controle que a enrola. O Hoard os encontra pelo que os faz balançar no VRChat. Em FK, uma cauda também tem um.
- **Keyframes e IK/FK** (0.19.0) cria keyframes em todos os controles de uma vez, e muda um braço, uma perna, a cabeça, as costas ou uma cauda de IK para FK, ou o contrário, em muitos quadros.
- **Escolher um controle** (0.18.0) é uma pequena figura em que você seleciona um controle, e que esconde as partes de que não precisa.
- **Auto IK** (0.15.0), a cinemática inversa automática do próprio Blender, funciona no que está em FK: puxe um osso, e os anteriores se curvam.
- **Os ossos do próprio avatar ficam como estão:** os nomes deles, e aquilo em que as malhas se apoiam. Os ossos adicionados não são enviados para o Unity.
- **Remover controles** tira tudo isso, e o avatar mantém a pose.

Isso funciona em qualquer armação cujos ossos do corpo, dos braços ou das pernas o Hoard reconhece pelas configurações do Unity ou pelos nomes, não só na de um prefab.

### Partículas

Os sistemas de partículas do Unity entram com o prefab ou a cena deles (0.10.0), e acompanham o osso ou a parte em que estão. Toque a linha do tempo para vê-los. Cada um é um objeto com as partículas do próprio Blender (0.12.0).

- **Partículas**, na aba do Hoard, lista as do avatar que você selecionou, ou todas da cena. Mostre ou esconda cada uma, ou todas de uma vez. Uma que só toca uma vez tem um botão de tocar.
- O que está desligado no Unity começa escondido, e as [opções](#opções) do próprio avatar também mostram e escondem as partículas dele.
- **Para mudar uma,** selecione-a e abra a aba **Partículas** das Propriedades do Blender: tudo ali funciona nela.
- **Elas ficam certas em qualquer quadro** para onde você vá (0.14.0). Para renderizar pela linha de comando ou em uma render farm, escolha antes **Gerar e gravar todas as físicas** (Bake All Physics), em **Partículas**, na aba do Hoard.
- No conjunto, elas se parecem com as do Unity, mas nenhuma partícula fica exatamente onde o Unity a tinha. Partículas que outras partículas soltam, colisões e a luz que elas dão não vêm, e as que já saíram ficam para trás quando aquilo em que estão se move.
- **Pretas em um render do Cycles?** Mude o número que **Partículas** mostra nesse caso para 32 ou mais.

[O guia](Guia-completo-do-Hoard-for-Blender#partículas) diz exatamente o que vem e o que não vem.

## Cenas

Uma cena do Unity (um arquivo `.unity`) é um lugar inteiro: um mundo, um showroom, um cenário de fotos. Escolha **Cenas** na lista de um produto, ou em um dos seus [projetos do Unity](#os-seus-projetos-do-unity), e importe uma (0.8.0):

- **Tudo o que é modelo entra onde a cena o tem:** cada modelo e prefab, e os cubos, esferas e planos do próprio Unity, com os materiais do Unity e as chaves de formato. O que está desligado no Unity, ou é só para o editor, fica no seu arquivo, mas escondido.
- **Em coleções.** A cena ganha uma coleção dentro da do produto. Cada objeto do nível mais alto dela que tem mais de uma parte ganha uma coleção própria dentro dessa, com o nome que tem no Unity. Um que é uma parte só entra direto na da cena.
- **Um avatar em uma cena** é montado como o prefab dele seria: as roupas nos ossos dele, os toggles em [Opções](#opções), e as restrições, a não ser que você desmarque **Com as restrições**. Nada em uma cena vai para um avatar que já está no seu arquivo.
- **O mesmo modelo muitas vezes** (cem pedras, por exemplo) usa uma malha só no Blender, então uma cena grande continua leve. Edite um, e todos mudam; escolha antes **Objeto › Relações › Tornar usuário único** (Object › Relations › Make Single User) para mudar só um.
- **Iluminada como era no Unity** (0.11.0). A luz que o Unity, ou o Bakery, gravou na cena vem com ela. **Iluminação gravada**, na aba do Hoard, a desliga e liga, e define a força dela. Enquanto está ligada, as suas próprias luzes só acrescentam reflexos. Algumas partes são iluminadas por igual, sem sombras: [o guia](Guia-completo-do-Hoard-for-Blender#iluminação-gravada) diz por quê.
- **O que não vem:** luzes, câmeras, terreno, sondas de reflexo e de luz, sons, sprites, linhas e rastros, UI, vídeos, scripts e o céu e a névoa da cena. O Hoard diz quantos de cada deixou de fora, e **O que há nele** diz isso antes de você importar.
- **Malhas que o Unity fez** (com o ProBuilder, por exemplo, ou um script) não estão em nenhum arquivo de modelo, então não podem vir. O Hoard diz o nome das partes que não conseguiu colocar.
- **Cenas grandes** demoram um pouco. A mascote mostra até onde foi, e **Esc** para e não deixa nada dela para trás. Uma cena em um projeto só é lida, onde está.
- **Se a memória ficar curta** (0.8.1), o Hoard para a cena antes que o Windows ou o Linux feche o Blender, a tira de volta, e diz isso, com espaço de sobra para o Blender poder desfazer. Feche outros programas, desmarque **Com os materiais do Unity** em **Configurações de importação**, ou importe os prefabs da cena um de cada vez.

## Do que ele precisa

- Blender 4.0 ou mais novo.
- O aplicativo do Hoard, 2.3.1 ou mais novo, com alguns downloads. O Hoard não precisa estar aberto.
- Para avatares `.vrm`, vale a pena ter o [add-on VRM](https://extensions.blender.org/add-ons/vrm/): com ele, o Blender também traz as expressões, as molas e os materiais deles. Sem ele, você recebe o modelo, os ossos e as texturas.

## Como instalar

**Blender 4.2 ou mais novo**, para o Blender oferecer as atualizações dele:

1. Em **Editar › Preferências › Get Extensions**, abra **Repositories**, escolha **+ › Add Remote Repository...** e cole
   `https://hoard.furryup.link/blender/index.json`. (Ou arraste o próprio botão **Hoard for Blender** do
   [site do Hoard](https://hoard.furryup.link/pt-br/#blender) para a janela do Blender: escolha **Add Repository...**, depois arraste-o de novo e escolha **OK**.)
2. Instale o **Hoard** pela lista dali. O Blender pede para acessar a internet na primeira vez: escolha **Allow Online Access**.

O Blender então oferece cada versão nova com as atualizações das suas outras extensões. Para procurar agora, escolha **Check for Updates** em **Get Extensions**.

**Blender 4.0 ou 4.1:** baixe `hoard-for-blender-<version>.zip` com o botão **Hoard for Blender** (não o descompacte), escolha **Editar › Preferências › Complementos › Instalar...** (Edit › Preferences › Add-ons › Install...), escolha o `.zip`, e depois marque **Hoard**. Instale cada versão nova do mesmo jeito.

**Instalou arrastando o `.zip`?** Essa cópia fica no repositório **Local** do próprio Blender, que nunca recebe atualizações, mesmo com o repositório do Hoard adicionado. Para trocá-la, adicione o repositório como acima, remova o **Hoard** onde diz **Local** (em **Get Extensions**, ou em **Complementos**), e depois instale-o pelo repositório do Hoard. Se você tinha escolhido a pasta da sua biblioteca nas preferências dele, escolha-a de novo.

Ele encontra a sua biblioteca do mesmo jeito que o aplicativo. Se a sua estiver em outro lugar, escolha a pasta nas preferências do add-on.

## Seguro por natureza

- **Ele só lê a sua biblioteca do Hoard.** Nada nela é mudado, movido ou apagado. A única coisa que ele adiciona é uma imagem para [os seus próprios arquivos](#imagens-dos-seus-próprios-arquivos), na pasta do Hoard para eles. Em um projeto do Unity, ele só escreve [um modelo que você envia para lá](#como-enviar-um-modelo-para-o-unity). O que ele tira de um arquivo compactado vai para a pasta temporária do próprio Blender e é apagado quando termina de importar. As imagens ficam no seu arquivo `.blend`, então ele as tem onde quer que você o compartilhe.
- **Scripts não são rodados.** Um arquivo `.blend` pode ter scripts. O add-on diz isso, e nunca liga **Executar scripts Python automaticamente** (Auto Run Python Scripts) do Blender. Ele nunca traz nem roda os scripts de um pacote do Unity. O único programa que ele abre é o próprio Blender, para desenhar uma imagem, com os scripts desligados ali também.
- **Ele confere o lacre do Hoard.** O Hoard lacra o catálogo dele. Se outra coisa o mudou, nada é importado dele e os links das lojas ficam escondidos até o Hoard escrevê-lo de novo: escolha **Sincronizar** no Hoard, e depois **Recarregar** no Blender.
- **Ele confere cada arquivo que tira:** nomes que levam para fora da pasta são recusados, e também pacotes que dizem ter tamanhos impossíveis. Ele usa o mesmo código do **Ver o conteúdo** do próprio Hoard.
- **A sua biblioteca continua sua.** O seu arquivo `.blend` guarda o nome, o criador, a loja e a página pública do que você importou, para os créditos, e não o resto da sua biblioteca. Quando você importa de um arquivo `.blend`, ou uma animação de um arquivo `.abc` ou `.usd`, o próprio Blender anota onde esse arquivo está no seu computador, como sempre faz. O add-on não se conecta a ninguém.

## Se o painel disser...

- **"Nada aqui ainda":** escolha a sua pasta de downloads do Hoard (a que tem o `catalog.json`) com **Escolher pasta...**, ou baixe algo com o Hoard antes.
- **"Algo que não é o Hoard mudou o seu catálogo":** veja a nota sobre o lacre, acima.
- **"Está trancado com uma senha", ou "um arquivo compactado dentro de outro":** descompacte-o você mesmo, e adicione o que há nele ao [Local](Seus-próprios-pacotes) para tê-lo na lista.
- **"Este Blender não abre arquivos .vrm"** (ou outro tipo): o importador do Blender para ele está desligado ou não existe mais. Ligue-o em **Editar › Preferências › Complementos**.
- **"Está salvo no formato binário do Unity":** no projeto do Unity, mude **Edit › Project Settings › Editor › Asset Serialization** para **Force Text**, e exporte o pacote de novo.
- **Um modelo entrou cinza:** o download dele pode não dizer quais texturas ele usa. Encontre-as em **Imagens**, selecione o objeto e escolha **Como material**.
