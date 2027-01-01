<!-- Translated from Hoard-for-Unity (English f988d6aba198). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Hoard-for-Unity">English</a> · <a href="Hoard-for-Unityの使い方">日本語</a> · <a href="Hoard-for-Unity-사용법">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O **Hoard for Unity** traz o que o Hoard baixou para o editor do Unity, para você importar um asset sem procurá-lo nem baixá-lo de novo. A janela dele é em inglês, então os botões aparecem aqui como você os vê lá.

## O que ele faz

Abra **Hoard › Open Hoard** (o Hoard tem um menu próprio na barra de menus do Unity, desde a 0.7.0; antes, era **Window › Hoard**) para:

- **Ver e buscar** tudo o que o Hoard baixou, por nome, criador, loja ou tag, com miniaturas. As animadas (GIFs) se mexem, desde a 0.3.0. **Pause GIFs** as deixa paradas (0.7.0).
- **O visual do aplicativo** (0.7.0): as cores e o logo do Hoard, uma aba para cada loja, os produtos em quadros (um controle deslizante muda o tamanho, as setas passam de um a outro, **/** busca), e os detalhes do escolhido ao lado.
- **Ver o que já está neste projeto.** Ele lê os GUIDs dos assets dentro de cada `.unitypackage`, sem extrair nada, e marca os produtos como **In this project** (neste projeto) ou **Partly in project** (em parte no projeto). Só conta o que está em `Assets/`: a cópia que um pacote traz de algo que o VCC instala em `Packages/` (o
  Poiyomi, por exemplo) não conta, desde a 0.5.1. Só contam arquivos, não as pastas em que um pacote os coloca, desde a 0.5.2: a pasta de um criador é a pasta de todos os produtos dele. Desde a 0.5.3, um produto só conta pelos arquivos que são só dele: um shader ou uma textura que vários produtos trazem (os arquivos que um criador usa em vários, ou um
  pacote e o produto vendido sozinho) não deixa os outros como **Partly in project**. Desde a 0.8.1, as pastas `OptimizedShaders` do Poiyomi (escritas quando um material é trancado, apagadas quando é destrancado) também não contam, e a janela só refaz essa conta quando uma mudança pode alterá-la. Um produto sem nada só dele (o mesmo pacote de outra
  loja) ainda conta por todos os arquivos. Desde a 0.10.0, um ou dois arquivos perdidos de um pacote grande não contam (outro produto pode tê-los trazido): uma parte dele só conta quando há arquivos próprios suficientes, e quase todos os arquivos de um grande (faltando uma cena de exemplo ou um leia-me que você apagou) contam como **In this
  project**. **Select** encontra os assets deles na janela Project.
- **Take it out of this project...** (tirar deste projeto; 0.10.0), nos detalhes de um produto que está no projeto: apaga o que os pacotes dele colocaram em `Assets/` (para a lixeira do seu sistema, onde o Unity consegue) e as pastas que ficam vazias com isso, mas não um arquivo que outro produto do projeto também usa (o shader que um criador usa em vários, por
  exemplo). Ele lista o que sai e pergunta antes. Desde a 0.12.0, uma ferramenta que o produto traz (o lilToon em `Assets/lilToon`, por exemplo: uma pasta com o `package.json` da própria ferramenta) fica, porque outras coisas do projeto podem usá-la, e ele diz quantos arquivos do produto estão na pasta dela; **Take it out, with lilToon** tira esses também.
- **Importar sem baixar de novo.** **Import** abre a janela de importação do próprio Unity com a cópia que o Hoard já baixou, então você escolhe exatamente o que entra. Outros arquivos (texturas, compactados) abrem no Explorador de Arquivos.
- **Pacotes que vieram em um .zip** (0.8.0). Muitos produtos, principalmente no Booth, vêm como um `.zip` com o `.unitypackage` dentro. Cada pacote desses é listado embaixo do `.zip` dele ("Hoodie.zip › Hoodie/Hoodie_v2.unitypackage"), conta para **In this project** como qualquer outro, e **Import** descompacta só aquele pacote na pasta `Library/Hoard/Unzipped` do projeto (nunca
  em `Assets`), conferindo-o com a soma de verificação do zip, e depois abre a janela de importação do Unity. Uma cópia descompactada é usada de novo enquanto o `.zip` não muda, e as antigas somem depois de um dia. Um `.zip` trancado com senha fica de fora: descompacte-o você mesmo.
- **Import set** (importar conjunto; 0.8.0, com o Hoard 4.0). O botão **Sets** (que aparece depois que você cria um [conjunto](Conjuntos) no Hoard) mostra os produtos baixados de um conjunto, com **Import set**: os pacotes deles são importados um depois do outro, cada um pela janela de importação do Unity (**Cancel** pula um), em ordem de nome (com o Hoard 4.0.0 a 4.0.2, o que
  é preciso primeiro). Pacotes que já estão inteiros no projeto ficam de fora, e ele diz de quais ferramentas (o lilToon, por exemplo) o conjunto ainda precisa. A importação continua quando os scripts de um pacote fazem o editor recarregar; **Stop** a encerra. Desde a 0.8.2, ele importa só a versão mais nova de cada pacote de um produto (pela versão no nome dele, ou no do zip,
  ou então pelo download mais recente), e deixa de fora complementos de rastreamento facial (com nomes como `FaceTracking`, `FT`, `VRCFT`, `Unified Expressions` e parecidos), cujas animações têm os mesmos nomes das do próprio avatar, a não ser que você escolha **Import with face tracking**. Um produto que é só rastreamento facial mantém os pacotes dele.
- **Do que ele precisa** (0.8.0, com o Hoard 4.0). Um produto cujos pacotes usam algo que não está neste projeto (um shader como o lilToon ou o Poiyomi Toon 8.1, o Modular Avatar ou o VRCFury) diz isso nos detalhes, com **Get it** (o site da própria ferramenta). **Import** pergunta antes quando falta algo, porque sem isso partes do produto podem ficar rosa ou sumir. O Hoard descobre
  do que cada produto precisa (veja [Seus downloads](Seus-downloads#a-página-downloads)); a janela confere se este projeto já tem.
- **Código em um pacote** (0.11.0, com o Hoard 5.2.0). Antes de importar um produto cujos pacotes têm scripts ou DLLs, que o Unity roda depois de importados, **Import** diz isso no mesmo aviso: quantos, quantos rodam no editor, quais são de uma ferramenta que o Hoard conhece, e para onde vai o resto; depois, **Import** ou **Cancel**. **Import set** diz quais produtos do conjunto têm código. Um
  produto sem nenhum, ou um que o Hoard ainda não leu, não diz nada. O Hoard só diz o que há; ele não julga se é seguro. (Ver o conteúdo, em Downloads, no Hoard, lista cada arquivo.)
- **Uma ferramenta que o projeto já tem** (0.12.0). Muitos produtos trazem uma cópia própria de um shader ou de uma ferramenta (lilToon, Poiyomi Toon, Modular Avatar, VRCFury). Quando este projeto já a tem na mesma versão ou em uma mais nova, pelo VCC ou em `Assets`, **Import** e **Import set** deixam a cópia do produto de fora, e a janela diz isso ("lilToon 1.7.3 in Rusk.unitypackage was
  left out because this project already has 1.10.3."). A janela de importação do Unity oferece o resto do pacote, a partir de uma cópia na pasta `Library/Hoard/Trimmed` do projeto (nunca em `Assets`). Importar a cópia antiga por cima da nova, ou ao lado da do VCC, fazia o Unity e a ferramenta darem avisos. Uma ferramenta que o projeto não tem, ou tem em uma versão mais antiga, entra com o produto
  como antes. A cópia de uma ferramenta é reconhecida pelo `package.json` dela, então uma sem ele (um Poiyomi antigo, por exemplo) é oferecida como antes. Um arquivo do próprio criador na pasta da ferramenta que o projeto não tem (uma predefinição ou um material, por exemplo) entra mesmo assim, e a janela diz o nome dele; os scripts e shaders mais antigos da ferramenta, nunca. Olhar um pacote e
  fazer a cópia mostram o progresso, e **Cancel** para a importação; um pacote em que o Hoard não encontrou nenhum `package.json` não é olhado de novo. Um pacote em um `.zip` é copiado direto dele. Se a cópia não puder ser feita (um disco cheio, por exemplo), o Hoard pergunta antes de oferecer o pacote inteiro.
- **A sua nota** (0.11.0, com o Hoard 5.2.0). Uma nota que você escreveu em um produto no Hoard (nos detalhes dele) aparece nos detalhes dele aqui.
- **Descobrir de qual produto veio um arquivo** (0.6.0). Selecione arquivos ou pastas na janela Project, clique com o botão direito e escolha **Hoard › Which Product Is This From?** (também no menu **Assets**). A janela lista os produtos cujos pacotes os trazem, com mais arquivos primeiro, com **Show** para encontrar cada um na lista. Ele olha até 20.000 arquivos de cada vez, e diz quando o Hoard
  ainda está lendo pacotes.
- **Importar atualizações** (0.6.0). Um produto neste projeto mostra **Update to import** quando o Hoard baixou um pacote dele mais novo do que o que você tem: um baixado mais de uma hora depois de um pacote que está inteiro no projeto, ou depois da última vez que você importou o produto pelo Hoard. Os detalhes dele têm **Import update**, que abre a janela de importação do Unity com ele. Um produto que
  o criador atualizou desde que o Hoard o baixou por último (o que o último **Procurar atualizações** do Hoard encontrou, em `asset-updates.json`, na pasta do próprio Hoard) mostra **Update in Hoard**: baixe a atualização no Hoard (**Downloads**, **Atualizações de assets**), e depois importe-a aqui. **Updates**, acima dos quadros, mostra só esses produtos.

As importações feitas assim são anotadas em `ProjectSettings/Hoard/imports.json`, então um projeto lembra de onde vieram os assets dele (desde a 0.5.2, também de um pacote com scripts, mesmo que o Unity recarregue os scripts no meio). Se o arquivo estiver danificado, ele é guardado ao lado do novo como `imports.json.unreadable-<time>`, em vez de ser escrito por cima.

Os produtos que o aplicativo do Hoard colocou no projeto ([Projetos](Projetos#como-gerenciar-um-projeto), 5.0) entram na mesma lista. Desde a 0.9.0, os detalhes de um produto os mostram em **Put in by Hoard**: quando, de qual arquivo, as pastas que ele adicionou (ou o pacote, em `Packages`), e quantos dos assets ficaram como estavam porque o projeto já os tinha, com **Select** para selecionar na janela Project o
que ele adicionou. O `Hoard imports.md` do projeto, ao lado de `Assets`, lista o mesmo para você ler.

## Créditos

Os criadores muitas vezes pedem para ser creditados quando você usa os assets deles. **Create Credits List** (criar lista de créditos), na barra da janela, lista os assets do Hoard que este projeto usa, prontos para colar na descrição de um avatar ou de um mundo, em uma publicação ou na página de uma loja:

- **O que entra nela:** cada produto que está inteiro no projeto, com todos os arquivos de um dos pacotes dele lá (0.3.1 e mais novo; a 0.3.0 também pegava produtos só em parte lá, ou importados pelo Hoard e removidos depois). Desmarque os que não quiser creditar. Assets que não vieram pelo Hoard podem ser adicionados à mão, com um link se você quiser.
- **Estilos:** uma lista (nome, criador, loja e link da loja), Markdown (os nomes com link para as páginas deles nas lojas), ou agrupada por criador (uma linha por criador, mesmo que o nome dele tenha maiúsculas diferentes em cada loja).
- **Links:** a página pública de cada produto na loja, a que qualquer pessoa pode abrir para vê-lo e comprá-lo (0.8.3 e mais novo, com o Hoard 4.3.3). Nunca uma página sua como comprador: o seu inventário do Jinxxy, ou uma página de download do Gumroad, que abre os arquivos para quem tiver o link. Quando o Hoard não conhece uma página pública de um produto, o link é o da página da loja do criador, ou
  nenhum.
- **Copy** a coloca na área de transferência. **Save as...** escreve um arquivo de texto, na pasta do próprio projeto, a não ser que você escolha outra; fora de `Assets`, ele nunca faz parte de um envio.

O que você muda (o título, o estilo, os assets desmarcados e os adicionados à mão) fica em `ProjectSettings/Hoard/credits.json`, ao lado do registro de importações, então vai junto com o projeto e o controle de versão dele. A lista é feita com o que está no seu computador; nada é enviado a lugar nenhum.

## Os projetos no Hoard

Cada projeto em que você abre a janela do Hoard aparece no Hoard em **Projetos** (no alto da página), desde a 0.4.0: junto com o projeto, quando ele está na lista de projetos que o Hoard divide com o ALCOM e o Creator Companion (veja [Projetos](Projetos)), ou abaixo dela quando não está. Para cada um, Projetos lista:

- cada produto seu que ele usa, e quanto dele: **No projeto**, **Em parte no projeto**, ou **Importado, não encontrado agora** (o Hoard o importou ali, mas os arquivos dele não são mais encontrados);
- quais deles têm uma atualização esperando (depois de **Procurar atualizações**, em Downloads), cada um com um link para o download dele;
- a lista de créditos dele, a mesma que **Create Credits List** faz no Unity, com o que você mudou lá, em qualquer um dos três estilos, pronta para copiar.

Em Downloads, um produto diz quais projetos o usam. A janela conta ao Hoard o que um projeto usa alguns segundos depois de qualquer mudança (uma importação, uma pasta apagada, as configurações dos créditos), escrevendo um relatório pequeno em `projects/`, na pasta do próprio Hoard. O Hoard não precisa estar aberto. **Esquecer**, em Projetos, tira um que não está na lista até você abrir a janela dele de novo.
**Criar um conjunto** (desde a 4.0.4) faz um [conjunto](Seus-downloads#conjuntos) com os produtos do projeto, inteiros ou em parte (não os importados uma vez e que já saíram), com o nome do projeto: para importá-los juntos em outro.

## A sua cena no quadro dele

Desde a 0.13.0, o quadro do projeto em **Projetos**, no Hoard, mostra a cena dele como você a viu por último (Hoard 6.0 beta 10 ou mais novo). Quando o Unity fecha, e quando você salva uma cena (no máximo uma vez por minuto), o Hoard for Unity tira uma imagem pequena do que a visão Scene mostra: a mesma vista, sem a grade, os ícones e os controles, e sem o que você escondeu com o olho da Hierarchy.

- Uma imagem que você [escolheu para o projeto](Projetos#a-lista) sempre vem primeiro.
- Ela fica na pasta do próprio Hoard (`project-scenes/`), nunca no projeto. Nunca é enviada a lugar nenhum, e a sua cena não muda.
- Sem nada à vista na visão Scene, ou no modo Play, nenhuma é tirada, e a última fica.
- **Hoard › Show the Scene in Hoard's Projects** desliga isso, em todos os projetos, e apaga a deste.

## Do que ele precisa

- O aplicativo do Hoard, 2.3.1 ou mais novo, com alguns downloads. O Hoard não precisa estar aberto.
- Unity 2022.3, a versão que o VRChat usa.
- Para assets do itch.io, de que o Hoard baixa desde a 2.5.0: a 0.1.3 do pacote ou mais nova. As anteriores os deixam de fora, porque só mostram as lojas que conhecem.
- Para os seus próprios pacotes (o **Local** do Hoard, desde a 3.0) e **Projetos**, no Hoard: a 0.4.0 ou mais nova, com o Hoard 3.0.
- Para produtos em outras pastas da biblioteca do Hoard (em outras unidades, desde a 3.0): a 0.5.0 ou mais nova. As versões anteriores dizem que o catálogo é de um Hoard mais novo enquanto houver algum produto em outra pasta.
- Para imagens animadas e a lista de créditos: a 0.3.0 ou mais nova. O Unity não consegue mostrar uma imagem que o Hoard salvou como WebP ou AVIF, então desde o Hoard 5.2.0 beta 11 o Hoard salva uma cópia em PNG ou JPEG ao lado dela na primeira vez que Downloads a mostra, e a janela mostra essa quando lê a biblioteca do Hoard de novo (ao abrir, ou com **Reload**). Até lá, ela usa uma das imagens do próprio
  produto, quando há uma.
- Para imagens que não piscam nem somem em uma lista longa: a 0.11.1 ou mais nova. Uma imagem é guardada no tamanho em que é desenhada, uma que está na tela nunca é descartada, e uma que não pôde ser lida é tentada de novo um pouco depois.
- Para deixar de fora, ao importar, uma ferramenta que o projeto já tem (lilToon, Poiyomi): a 0.12.0 ou mais nova.
- Para a página de um produto do Local em uma loja nos créditos de um projeto (Hoard 5.2 beta 13 ou mais novo): a 0.12.1 ou mais nova.
- Para a sua cena no quadro do projeto (Hoard 6.0 beta 10 ou mais novo): a 0.13.0 ou mais nova.

## Como instalar

**Com o VRChat Creator Companion (VCC):**

1. Abra o [site do Hoard](https://hoard.furryup.link/pt-br/#unity) e escolha **Adicionar ao VCC**. Ou, no VCC, vá em **Settings › Packages › Add Repository** e cole
   `https://hoard.furryup.link/index.json`.
2. Adicione o **Hoard** ao seu projeto, como qualquer outro pacote. O VCC oferece atualizações quando há uma versão nova.

**O VCC não conseguiu adicionar o repositório, ou parou de encontrar o Hoard?** O endereço da lista mudou em outubro de 2026. O antigo (`https://soloflighter1010.github.io/Hoard-Asset-Manager/index.json`) leva ao endereço do próprio site de um jeito que o VCC não segue. No VCC, remova o repositório antigo em **Settings › Packages**, e depois adicione
`https://hoard.furryup.link/index.json`.

**Sem o VCC:** baixe o `.unitypackage` de uma versão do Hoard for Unity (as tags delas começam com `unity-v`) na [página de versões](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases), e importe-o no seu projeto.

Ele encontra a pasta de downloads do Hoard do mesmo jeito que o aplicativo. Se a sua estiver em outro lugar, escolha **Folder...** na barra da janela.

## Seguro por natureza

- **Ele só lê a sua biblioteca do Hoard.** Ele lê o `catalog.json`, e desde a 0.6.0 o que o último Procurar atualizações do Hoard encontrou (`asset-updates.json`), e nunca muda, move ou apaga nada na sua pasta de downloads. As únicas coisas que ele escreve fora do projeto são para **Projetos**: o relatório pequeno, em `projects/`, na pasta do próprio Hoard (0.4.0), e a imagem da sua cena, em
  `project-scenes/`, na mesma pasta (0.13.0).
- **Ele confere o lacre do Hoard.** O Hoard lacra o `catalog.json`. Se outra coisa o editou, a importação pausa e os links das lojas ficam escondidos até o Hoard refazê-lo: escolha **Sincronizar** no Hoard, ou rode `hoard-cli verify`.
- **Ele confere cada item** com as regras documentadas do Hoard: só caminhos simples dentro da sua pasta de downloads, nunca por um link ou uma junção, e links só para a loja do próprio produto. As únicas exceções são um item do Local que você listou onde está, e um produto em outra das pastas da biblioteca do Hoard, cuja pasta só é usada quando o Hoard lacrou o catálogo neste computador.
- **Ele confere cada pacote que lê.** Um `.unitypackage` cujos cabeçalhos dizem tamanhos impossíveis é tratado como algo que não é um pacote, antes que qualquer coisa dele vá para a memória (0.1.2). Um `.zip` é lido com o leitor do próprio Hoard: cada tamanho e lugar que ele diz ter precisa caber dentro do arquivo, e um pacote descompactado precisa bater com a soma de verificação do zip.
- **Só no editor.** Nada deste pacote entra nos envios de avatares ou mundos, e ele não se conecta a ninguém.

Ele guarda na pasta `Library` do projeto o que há dentro de cada pacote, para não ler o mesmo pacote duas vezes.

## Se a janela disser...

- **"catalog.json was changed by something other than Hoard"** (algo que não é o Hoard mudou o catalog.json): veja a nota sobre o lacre, acima. Se você divide uma pasta de downloads entre computadores, copie o `integrity.key` como descrito em [Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas#uma-pasta-de-downloads-dois-computadores).
- **Nada para mostrar:** confira se a pasta (**Folder...**, na barra) é a sua pasta de downloads do Hoard, e se o Hoard baixou algo (a aba **Downloads** dele lista).

As notas do próprio pacote estão em [Packages/soloflighter.hoard/README.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/Packages/soloflighter.hoard/README.md), e as mudanças dele no
[CHANGELOG](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/Packages/soloflighter.hoard/CHANGELOG.md) (os dois em inglês).
