<!-- Translated from Projects (English 5b89b26c83c9). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Projects">English</a> · <a href="プロジェクト">日本語</a> · <a href="프로젝트">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

**Projetos** (no alto de qualquer página) são os seus projetos do Unity: crie um pronto para usar, com os pacotes e os produtos da sua
biblioteca de que ele precisa, abra-o no Unity e mude os pacotes dele. Ocupa a janela inteira, com as visões
em abas no alto: **Projetos**, **Repositórios**, **Backups**, **Unity e pastas** e **Logs**. As linhas alternam de cor, e a que
está embaixo do ponteiro fica contornada.

É a mesma lista de projetos do [ALCOM](https://vrc-get.anatawa12.com/en/alcom/) e do VRChat Creator Companion. Um projeto que você adiciona ou tira
em qualquer um dos três é adicionado ou tirado em todos, e o Hoard mantém as outras configurações do Creator Companion como estão. O Hoard faz o que o
ALCOM faz com o próprio código, então não precisa do ALCOM nem do Creator Companion instalados: escolhe as mesmas versões de pacotes, e cria os mesmos
projetos.

## A lista

![A lista de projetos](https://hoard.furryup.link/img/docs/projects-pt-BR.webp)

1. **Novo projeto** cria um.
2. **Adicionar um projeto...** lista um que você já tem.
3. Um projeto: escolha-o para ver os detalhes.
4. **Backups** dos seus projetos.

Cada projeto mostra o tipo (avatares ou mundos), a versão do Unity e quando você o abriu pela última vez, no quadro dele também (6.0.0 beta 15; pare o
ponteiro ali para ver a data); o que você abriu por último é marcado **Aberto pela última vez**. **★** faz dele um favorito, no alto da lista. Beta 2, um projeto também mostra o que há de novo para ele, de dois jeitos: quantos dos pacotes dele têm versões mais novas (contornado), e quantos produtos
da sua biblioteca nele têm atualizações (preenchido, pelo que o [Hoard for Unity](Como-usar-o-Hoard-for-Unity) informou dele).

### Os detalhes de um projeto

![Os detalhes de um projeto](https://hoard.furryup.link/img/docs/project-details-pt-BR.webp)

1. A imagem. Clique para escolher a sua.
2. **Abrir no Unity**.
3. Quantos pacotes têm versões mais novas. Clique para ver quais.
4. **Tornar favorito**, e ele fica no topo.

Escolha um projeto para abrir os detalhes ao lado da lista, como os de um produto se abrem ao lado da Biblioteca: as letras dele na cor do tipo,
onde ele está, o tamanho no disco, quando foi aberto pela última vez e criado, quantos pacotes e backups tem, e o que há de novo (cada um leva até lá: os
pacotes em **Gerenciar**, os produtos no que o Hoard for Unity informou). Depois **Abrir no Unity**, **Gerenciar** (os pacotes dele e mais) e **Mostrar na
pasta**; em **Organizar**, o favorito, **Fazer backup...**, **Renomear...** e **Tirar da lista**; a pasta e as tags dele, que você muda ali mesmo; o que ocupa o
espaço dele (os assets, os pacotes, o cache do Unity e todo o resto); os pacotes, cada um com a versão mais nova, se houver; o que o Hoard colocou nele da sua
biblioteca; e os backups, com **Fazer backup...** e **Ver backups**. O cache do Unity (as pastas `Library` e `Temp`) é refeito quando o projeto é aberto, e um backup o
deixa de fora. Escolha o projeto de novo, ou **×**, para fechar os detalhes. Um projeto cuja pasta sumiu (movida, ou em uma unidade que não está conectada) diz isso, com
**Tirar da lista** nos detalhes dele.

**Renomear...** renomeia a pasta do projeto onde ela está, e ele fica no mesmo lugar da lista, com o nome novo e com as anotações do Hoard sobre ele (o
favorito, a pasta e as tags, o que entrou da sua biblioteca). Isso é recusado enquanto o Unity está com o projeto aberto, e para um nome que já existe ao lado dele ou que uma
pasta não pode ter. A lista do Unity Hub e os backups do projeto mantêm o nome antigo: adicione-o ao Hub de novo se você o usa.

Os detalhes de um projeto o colocam em uma pasta sua (**Pasta**: uma que você tem, **Nova pasta...**, ou **Fora de pastas**) e dão a ele tags (**Tags**: digite uma e **Adicionar**, ou **×** para
tirar uma): palavras para encontrá-lo, como `quest` ou `poiyomi`. Elas são só do Hoard (o Creator Companion e o ALCOM só têm favorito). Quando há um projeto em uma pasta, as pastas aparecem em uma barra à
esquerda da lista (em uma linha acima dela, em uma janela estreita), cada uma com quantos projetos tem: escolha uma para ver só os dela, **Fora de pastas** para o resto, ou **Todos os projetos**.
Clique com o botão direito em uma pasta ali, ou no quadro dela, para **Renomear pasta...** (os projetos vão junto) ou **Tirar os projetos dela** (e ela some). Escolha uma tag nos detalhes de um projeto para ver os
que a têm, e escolha de novo, ou o **×** dela na barra, para ver todos. **Encontrar um projeto** também procura em pastas e tags. Ou arraste: solte um projeto em outro para fazer uma pasta com os
dois, com o nome dado na hora (em um que está em uma pasta, ele vai para aquela pasta), ou no quadro de uma pasta ou no nome dela na barra para colocá-lo lá. Uma cópia pequena do projeto segue o ponteiro enquanto você
arrasta, e o quadro de uma pasta se abre um pouco quando algo passa por cima.

### Quadros ou lista

**Lista** e **Quadros** (ao lado de **Adicionar um projeto...**) escolhem como a lista aparece, como a visão em grade do ALCOM e do Creator Companion, e o Hoard
lembra. Em quadros, cada projeto é um quadro na cor do tipo dele, duas vezes mais largo que alto, e (com todos os projetos à vista) cada pasta é um quadro desenhado como uma pasta
no dourado do Hoard, com metade da largura de um projeto, os primeiros projetos dela encaixados e quantos ela tem: escolha-a para vê-los.

### Imagens nos quadros

**Uma imagem para um projeto**: escolha a imagem no alto dos detalhes de um projeto (as letras na cor do tipo, até ele ter uma) para pegar uma do seu computador, ou solte uma
imagem ali, ou cole uma enquanto os detalhes estão abertos (Ctrl+V, ou Cmd+V no Mac). Ela aparece no quadro do projeto, sobre as letras, com a cor do tipo embaixo, e no papel dele no
quadro da pasta. **Tirar a imagem** volta às letras. Ela é reduzida (no máximo 640 pixels de largura) e guardada na pasta do próprio Hoard, nunca no projeto, e fica com o projeto quando ele é
renomeado.

**A cena dele, sozinha** (6.0 beta 10): um projeto com o [Hoard for Unity](Como-usar-o-Hoard-for-Unity#a-sua-cena-no-quadro-dele) 0.13.0 ou mais novo mostra a cena dele ali, como você a viu por último no
Unity, até você escolher uma imagem sua. Ela fica desfocada quando o projeto usa um produto para adultos, como a imagem do próprio produto, e fica de fora enquanto **Produtos para adultos** está
desligado. Enquanto a sua biblioteca oculta está bloqueada, a cena fica de fora em um projeto que usa um produto oculto, e em um sobre o qual o Hoard for Unity ainda não disse nada (ele diz quando
você abre a janela dele lá).

### Como adicionar projetos que você já tem

**Adicionar um projeto...** lista um que você já tem: na janela do próprio Hoard, abre o seletor de pastas do seu computador, na sua pasta de projetos (em um navegador, você digita o caminho completo da pasta). **Tirar da
lista** deixa a pasta dele como está; para apagar um projeto do seu computador, veja [Como gerenciar um projeto](#como-gerenciar-um-projeto).

Para adicionar muitos de uma vez, escolha a pasta em que eles estão. O Hoard olha nela e nas pastas dentro dela, até dois níveis, e lista os projetos do Unity que encontra, com as versões do Unity. Os que ainda não estão na
lista já vêm marcados, e os que já estão aparecem separados. O Hoard também diz quantas pastas dali não são projetos. Desmarque os que não quiser, e **Adicionar** lista o resto junto, cada um com a pasta onde está. Cada um é
conferido sozinho, então um que não pode ser adicionado (sumiu nesse meio-tempo, ou não era um projeto) não impede os outros: o Hoard diz quais foram adicionados, quais já estavam na lista e quais não puderam ser, e por quê.
Adicionar a mesma pasta de novo não repete nada. Pastas ocultas, links e as pastas dentro de um projeto não são olhados.

Projetos em que você abriu a janela do Hoard ([Hoard for Unity](Como-usar-o-Hoard-for-Unity)) e que não estão na lista aparecem abaixo dela, com o que usam e os créditos, e **Adicionar à lista**.

## Um novo projeto

![A página Novo projeto](https://hoard.furryup.link/img/docs/project-new-pt-BR.webp)

1. O nome dele.
2. De que ele parte: avatares, mundos, em branco, ou um modelo seu.
3. Os pacotes e produtos para colocar nele.
4. **Criar o projeto**.

**Novo projeto** cria um na sua pasta de projetos, a partir de:

- **Avatares do VRChat** ou **Mundos do VRChat**: os modelos do VRChat (os mesmos do ALCOM), para o Unity 2022.3.22f1 (a versão do próprio SDK do VRChat), 2022.3.6f1 ou 2019.4.31f1. O SDK do VRChat é instalado nele a partir do
  repositório do VRChat. Desde o Hoard 6, o Unity 6 (6000.0.67f1) também pode ser escolhido. Enquanto o SDK do VRChat para ele for um beta aberto, isso é dito, e um projeto novo nunca começa com ele: veja [Unity 6](#unity-6).
- **Em branco**: um projeto vazio, para qualquer Unity que você tenha.
- Um modelo do ALCOM (`.alcomtemplate`) que você tem, que o ALCOM guarda na pasta do Creator Companion, em `vrc-get/templates`.

Uma versão do Unity marcada com ✕ não está instalada neste computador: o projeto é criado do mesmo jeito, e o Unity Hub instala aquela versão para abri-lo. O nome é conferido enquanto você digita, como o ALCOM faz (um nome que o Windows não
pode usar em uma pasta, um que já existe ali).

O [Hoard for Unity](Como-usar-o-Hoard-for-Unity) já vem em um projeto novo (o repositório dele é adicionado para você, se ainda não tiver); clique nele para deixá-lo de fora. **Adicionar pacotes** abre uma visão própria: cada pacote VPM dos seus repositórios que
funciona no Unity do projeto, em grupos pelo repositório de que vem (o do VRChat primeiro, as suas pastas de pacotes por último; cada um se recolhe, e o que você busca abre o grupo), para marcar (com uma versão, se você preferir não ter a mais nova), e depois
**Adicionar os pacotes escolhidos**. **Mais usados nos seus projetos** vem primeiro: os pacotes que os seus projetos mais pedem, com quantos pedem cada um (não o SDK do próprio VRChat, que o modelo já traz). **Adicionar assets** abre Downloads no modo
**Selecionar**, para este projeto: marque os produtos que quiser, depois **Adicionar ao projeto**, e você volta ao projeto novo como o deixou, com eles nele (**Cancelar** volta sem eles). Um produto com vários pacotes (um para PC, um para Quest, algumas
variantes) pergunta de qual este projeto precisa. **Colocar um conjunto** coloca o que foi baixado de um dos seus [conjuntos](Conjuntos). O que você escolheu aparece como o quadro de cada produto na biblioteca, com **Deixar de fora** nele; um produto com
vários pacotes os lista no quadro, cada um com um × para deixar de fora só aquele.
O que os produtos precisam ([Do que precisa](Seus-downloads#a-página-downloads): lilToon, Poiyomi Toon, Modular Avatar, VRCFury, NDMF, Avatar Optimizer, o SDK do VRChat) é oferecido ao lado, para adicionar com um clique; o repositório de que vem é adicionado para você, a não
ser que um que você já tem o ofereça (um adicionado no ALCOM ou no Creator Companion também, seja como for que o endereço esteja escrito), e aí esse é usado, então nenhum repositório é adicionado duas vezes. O que o projeto já tem não é oferecido de novo: aparece como
**Já está no projeto**.

**Criar o projeto** o cria como uma tarefa (veja [As tarefas dos Projetos](#as-tarefas-dos-projetos)): o modelo, os pacotes dele e depois os seus produtos. Um `.unitypackage` vai direto para o projeto (como o ALCOM faz, sem abrir o Unity), um pacote VPM em um `.zip` vai para
`Packages`, e o que esses pacotes precisam é instalado com eles.

### De qualquer lugar da sua biblioteca

Os produtos não precisam ser escolhidos em Projetos. Na Biblioteca ou em Downloads, escolha alguns (marque-os, use Ctrl ou Shift com o clique, ou **Selecionar**) ou clique com o botão direito em um, e depois **Projetos**:

- **Colocar em um projeto...** escolhe um projeto da lista e mostra o que vai entrar, com o que os produtos precisam (que você pode deixar de fora desmarcando), antes de colocar. Nada que já está no projeto é substituído.
- **Novo projeto com estes...** abre **Novo projeto** já com eles.

Um produto com vários pacotes para escolher (um para PC e um para Quest, por exemplo) pergunta qual, em dois passos: primeiro os pacotes, cada um com o tamanho e a variante (PC ou Quest) marcada, com **Selecionar tudo** e **Limpar seleção**; depois, com
**Avançar**, o que ele precisa, antes de **Colocar estes**. Um que não está baixado, ou não tem um pacote do Unity ou VPM, fica de fora, e o Hoard diz qual.

### Predefinições

**Salvar como predefinição** guarda o modelo, a versão do Unity, os pacotes e os produtos como uma predefinição, para começar outro projeto com ela (**Começar com uma predefinição**): o seu avatar base de sempre, por exemplo. **Salvar também para o ALCOM** escreve a
predefinição como um modelo do ALCOM, para o ALCOM criar o mesmo projeto. O ALCOM não consegue abrir um pacote dentro de um `.zip`, então esses ficam fora dela (o Hoard diz quais).

## Como gerenciar um projeto

![A página de um projeto, com os pacotes dele](https://hoard.furryup.link/img/docs/project-manage-pt-BR.webp)

1. **Abrir no Unity**.
2. **Fazer backup** do projeto em um zip.
3. **Adicionar pacotes** dos seus repositórios.
4. **Da sua biblioteca**: o que o Hoard colocou nele, e mais para adicionar.
5. Atualizar todos os pacotes que têm uma versão mais nova.

**Gerenciar** mostra um projeto, com abas próprias: **Pacotes** (em colunas: cada pacote, a versão instalada, a atualização, se houver, e o repositório de que vem), **Adicionar pacotes**, **Da sua biblioteca** e, quando o
[Hoard for Unity](Como-usar-o-Hoard-for-Unity#os-projetos-no-hoard) informou sobre ele, o que ele encontrou. A partir dali:

### Pacotes

- **Adicionar pacotes** (a aba: marque-os, depois **Adicionar os pacotes escolhidos**), **Atualizar** um ou todos, ou **Remover** um (com o que só ele precisava).
- **Outra versão de um pacote**: escolha a versão de um pacote (o botão com o número) para ver todas as que funcionam no Unity do projeto, da mais nova à mais antiga, e instalar qualquer uma, uma mais antiga também. Os pacotes de que ele precisa mudam para combinar.
  **Adicionar pacotes** também pode escolher uma versão, em vez da mais nova.
- **Corrigir**, quando os pacotes do projeto não estão instalados como ele diz (depois de cloná-lo do Git, por exemplo).

Cada mudança nos pacotes é mostrada antes de ser feita: o que é instalado, o que é removido e por quê, e qualquer coisa antiga que os pacotes novos substituem (movida para `Replaced by packages`, na sua pasta de backups, nunca apagada). Ela é feita como uma tarefa (veja
[As tarefas dos Projetos](#as-tarefas-dos-projetos)); **Parar** põe tudo de volta como estava. Se o Unity estiver com o projeto aberto, o Hoard avisa: feche-o antes, para que nada que ele tem aberto seja substituído.

**Logs** diz a versão de cada pacote agora e a que ele recebe (`lilToon 2.4.0 -> 2.4.1`, ou **(new)**, **(again)** ou **(removed)**), e a tarefa também, quando termina. Depois da mudança, o Hoard lê o projeto de novo. Se a entrada de um pacote em `vpm-manifest.json`, ou a pasta dele em
`Packages`, não estiver na versão que deveria ter (o Unity pôs a antiga de volta enquanto estava com o projeto aberto, por exemplo), a tarefa falha e diz qual é, em vez de terminar como pronta. Feche o Unity e tente de novo.

O download de cada pacote é conferido com o SHA-256 que o repositório lista para ele, e os downloads ficam onde o ALCOM os guarda, então nenhum dos dois baixa um duas vezes.

### O que você colocou nele

![O que veio da sua biblioteca, na página de um projeto](https://hoard.furryup.link/img/docs/project-products-pt-BR.webp)

1. **Adicionar assets** da sua biblioteca.
2. **Mostrar a lista no projeto**, para o Hoard para Unity.
3. **Tirar...** o que um produto colocou nele.

- **Adicionar assets**, depois: Downloads se abre no modo **Selecionar** para este projeto, sem nada para fazer ali além de **Adicionar ao projeto** ou **Cancelar**. O que você escolheu aparece antes de entrar, com o que ele precisa. Nada que já está no projeto é
  substituído: um arquivo que já está lá (com o mesmo ID de asset, ou no mesmo caminho) fica como está. **Da sua biblioteca** mostra o que o Hoard colocou no projeto, cada produto como o quadro dele na biblioteca, com os arquivos que entraram e quando (pare o ponteiro em um
  arquivo para ver as pastas que ele adicionou); escolha um quadro para ver o produto na sua biblioteca.
- **Tirar um produto de novo**: **Tirar...** no quadro dele, ou com o botão direito. O Hoard diz antes quais arquivos apagaria: só os que colocou por aquele produto, pelo próprio registro deles, cada um com o arquivo `.meta`, e as pastas que ficam vazias com isso. Arquivos que
  você mudou depois são mantidos, a não ser que você marque **Apagar esses também**. Um backup é feito antes, a não ser que você desmarque isso, e a tarefa espera até o Unity fechar o projeto. As listas de importações do projeto dizem que ele foi tirado. Os pacotes que ele adicionou ficam
  (outra coisa pode precisar deles): remova-os em **Pacotes**. Um produto colocado antes de o Hoard guardar esse registro (antes da 5.2.0 beta 9) não pode ser tirado assim: apague as pastas dele no Unity.
- **O que entrou, e onde.** Cada vez que o Hoard coloca produtos em um projeto (ao criá-lo, ou depois), ele os acrescenta a `Hoard imports.md`, ao lado da pasta `Assets` do projeto: cada produto, o arquivo, quando, e as pastas que ele adicionou (ou o pacote, em `Packages`), com o que
  ficou como estava porque o projeto já tinha. O Unity não usa esse arquivo, e apagá-lo não muda nada. O Hoard também os acrescenta a `ProjectSettings/Hoard/imports.json`, a lista que o [Hoard for Unity](Como-usar-o-Hoard-for-Unity) guarda do que importou, então ele sabe que estão no projeto.

### Abrir, fazer backup ou apagar

![Os botões no alto da página de um projeto](https://hoard.furryup.link/img/docs/project-open-and-delete-pt-BR.webp)

1. **Abrir no Unity**.
2. **Fazer backup** do projeto inteiro.
3. **Tirar da lista**: o projeto em si fica.
4. **Apagar deste computador...**: o Hoard pergunta antes.

- **Abrir no Unity**, com a versão que o projeto usa; quando essa não está instalada, com outra que você tem (o que pode mudar o projeto para a versão dela).
- **Abrir pasta**, e **Fazer backup**: tudo no projeto, menos o que o Unity refaz sozinho (`Library`, `Temp`, `Logs`, `obj`), em um zip, na sua pasta de backups. Pacotes de repositórios podem ficar de fora, porque são baixados de novo.
- O que o [Hoard for Unity](Como-usar-o-Hoard-for-Unity#os-projetos-no-hoard) informa sobre ele: os produtos que usa, como os quadros deles na biblioteca (com como cada um está nele, e quais têm atualizações), e os créditos. Escolha um quadro para ver o produto na sua biblioteca.
- **Apagar deste computador...**: a pasta do projeto é apagada, e ele sai da lista. Antes, um backup dele vai para a sua pasta de backups, a não ser que você desmarque isso (sem um backup, ele não pode ser restaurado), e só depois que você digita o nome dele. O Hoard não apaga um projeto que
  o Unity está com aberto, nem um que contém as pastas do próprio Hoard (a pasta de downloads, ou a sua pasta de backups).

### Como manter um projeto atualizado

Nos detalhes de um projeto, **Manter este projeto atualizado** oferece **Desligado** (o padrão), **Só pacotes**, **Só assets** ou **Assets e pacotes**. O Hoard verifica de hora em hora enquanto está aberto. As tarefas que já existem têm prioridade, e as mudanças no projeto esperam até o Unity fechar. Os resultados e as falhas aparecem em Tarefas.

As atualizações de pacotes usam os seus repositórios e param se houver conflitos. As de assets procuram antes downloads mais novos e só substituem arquivos de pacotes do Unity cujo conteúdo e metadados ainda são iguais ao registro de importação do Hoard. As suas edições continuam suas. Desligar a opção também impede que as atualizações na fila mudem o projeto.

Importações mais antigas só são acompanhadas quando o asset e os metadados são exatamente iguais aos do pacote escolhido; arquivos diferentes precisam ser conferidos à mão. Atualizações com assets novos, nomes de arquivos de pacote mudados ou tipos de pacote sem suporte também precisam ser conferidas à mão; o Hoard não aplica pela metade um pacote com assets novos faltando.
Arquivos removidos de um pacote são mantidos. Guarde também backups dos projetos.

### Unity 6

O VRChat está passando para o Unity 6. O SDK dele para o Unity 6 é um **beta aberto**: coisas nele ainda podem mudar, e o que for enviado com ele pode quebrar quando sair uma versão posterior. O SDK para o Unity 2022 ainda é o que se deve usar para tudo o que importa para você.

![Passar para o Unity 6..., na página de um projeto](https://hoard.furryup.link/img/docs/project-unity-6-pt-BR.webp)

**Passar para o Unity 6...**, na página de um projeto do Unity 2022 com o SDK do VRChat, prepara o projeto para ele. O Hoard diz antes o que faria: a versão do SDK agora e a que ele recebe, e quais dos outros pacotes do projeto pedem outra versão do SDK (eles podem precisar de uma atualização de quem os
faz). Depois você escolhe:

- **Uma cópia** (o que sugerimos): uma cópia do projeto ao lado dele, com um nome que você escolhe, é que passa. O próprio projeto fica como está. A cópia deixa de fora o que o Unity refaz sozinho, o histórico do Git do projeto e links para pastas em outros lugares do seu computador (o Hoard diz quais, para
  você colocá-los de volta).
- **O próprio projeto**: antes, um backup dele vai para a sua pasta de backups. Se um arquivo não puder entrar no backup (algo o tem aberto, por exemplo), nada é mudado.

É uma tarefa, como qualquer outra em Projetos. Quando termina, escolha **Abrir no Unity**. O Unity 6000.0.67f1 atualiza o resto do projeto quando o abre pela primeira vez, o que demora um pouco (se ele perguntar se deve atualizar o projeto, diga que sim), e o Upgrade Wizard do próprio VRChat depois passa pelo que mudou.
Você precisa ter essa versão do Unity instalada: pegue-a com o Unity Hub.

Duas coisas para saber antes de enviar qualquer coisa:

- **É só de ida.** O Unity 2022 não consegue abrir um projeto que o Unity 6 atualizou.
- **Depois de enviar um avatar ou mundo com o Unity 6, não dá para enviá-lo com o Unity 2022 de novo.** Teste antes.

Um projeto no Unity 2019 precisa passar antes para o Unity 2022.3.22f1. O [guia do próprio VRChat](https://creators.vrchat.com/sdk/upgrade/unity-6000) (em inglês) diz mais sobre o que muda no Unity 6.

## Controle de versão (Git)

A aba **Controle de versão** de um projeto guarda o histórico dele com o Git: o que mudou, e quando, para olhar ou para voltar a um ponto. O Hoard usa o Git que você tem instalado (pegue-o em [git-scm.com](https://git-scm.com/downloads); o Hoard precisa do 2.28 ou mais novo), e não precisa de
conta: ter um repositório online é escolha sua.

![A aba Controle de versão de um projeto, com uma mudança](https://hoard.furryup.link/img/docs/project-git-pt-BR.webp)

1. A branch em que você está.
2. Marque o que mudou.
3. **Stage**, depois escreva o que mudou, embaixo, e **Commit**.

- **Configurar o Git...** mostra antes o que escreve: as regras do GitHub para o Unity em `.gitignore`, e as do VRChat em `Packages/.gitignore`, como [o VRChat recomenda](https://vcc.docs.vrchat.com/vpm/source-control/). Os arquivos do próprio projeto são guardados (os assets com os arquivos `.meta`, as configurações, os
  manifestos de pacotes e o resolver do VPM); o que o Unity refaz (`Library`, `Temp`, `Logs`, `obj`) e os pacotes VPM que o resolver restaura ficam de fora. Um arquivo de regras que já existe nunca é substituído: só as regras que faltam são acrescentadas no fim. Um projeto dentro de outro repositório só é configurado se você
  marcar que é isso mesmo que quer. Uma cópia dele feita pelo Git se abre sem os pacotes VPM: o resolver do Unity oferece restaurá-los.
- **Mudanças** lista o que é novo, mudado, apagado e renomeado. Escolha arquivos e **Stage** (nada vai para o stage sozinho), ou **Tirar do stage**; as **Mudanças** de um arquivo mostram as linhas adicionadas e tiradas (um arquivo binário, como uma textura, diz isso). Escreva o que mudou e **Commit**: o Git precisa de um nome e um
  e-mail para assinar os commits, pedidos na primeira vez se o Git não tiver. **Olhar de novo** lê as mudanças de novo (o Unity pode ter salvo algumas nesse meio-tempo).
- **Histórico** mostra os commits mais recentes: escolha um para ver os arquivos que ele mudou, e um arquivo para ver as mudanças.
- **Remotos**: **Adicionar um remoto...** (o endereço dele, sem senha nem token: entrar é com o próprio Git, com o Git Credential Manager ou a sua chave SSH, e o Hoard não guarda senhas do Git). Depois **Fetch** (só olha), **Pull** (traz os commits para os seus arquivos) e **Push** (envia os seus) rodam como tarefas dos Projetos,
  que **Parar** para; o quanto você está à frente ou atrás aparece ao lado da branch.
- **Branch**: escolha uma para mudar para ela, ou **Nova branch...**; outras branches podem ser apagadas depois que os commits delas estão em outra. Mudar de branch e fazer pull esperam o Unity fechar, e mudar de branch espera até as suas mudanças estarem em um commit.
- **Conflitos**: um pull que encontrou arquivos mudados aqui e no remoto os lista; resolva-os no seu app de Git, ou **Cancelar o merge...** para pôr os seus arquivos de volta como estavam.
- **Abrir no seu app de Git** abre o projeto no que você escolher (GitHub Desktop, Fork, SourceTree...). Um projeto que usa o Git LFS, sem o Git LFS instalado, diz isso.
- **Pegar de um endereço Git...** (acima da lista) copia um repositório para a sua pasta de projetos e o põe na lista.
- Os detalhes de um projeto dizem a branch e quantas mudanças ele tem. **Fazer backup...** deixa a pasta `.git` de fora, e pode incluir o histórico como um bundle do Git (`git-history.bundle` no zip; `git clone` nele traz o histórico de volta). Um bundle não leva arquivos do Git LFS, e um push online não é um backup do que não está em um
  commit. O backup feito antes de um projeto ser apagado mantém a pasta `.git`, então o histórico nunca se perde com ele.
- O Hoard nunca faz reset nem clean em um projeto, e só roda o Git em um projeto da lista, uma ação com nome de cada vez.
- **Configurações que rodam programas**: as configurações do Git de um repositório podem fazer o Git rodar um programa (um filtro quando os arquivos são lidos, um hook quando você faz um commit), e um projeto feito por outra pessoa pode trazê-las. Antes de o Git rodar em um projeto que o próprio Hoard não configurou nem pegou, o Hoard lê as
  configurações e os hooks dele (lê-los não roda nada). Se algum rodar um programa, a aba **Controle de versão** os mostra, e o Git não é usado ali até você escolher **Confiar...**; uma mudança neles pergunta de novo. O filtro e os hooks do próprio Git LFS não contam, e os detalhes de um projeto nunca rodam os hooks ou filtros de um repositório.

### Como aprender controle de versão

Abra **Controle de versão é novidade para você?**, na aba Controle de versão de um projeto, para um guia curto sobre pontos de retorno locais, arquivos no stage, commits, branches e sincronização com um remoto. Confira os arquivos, ponha no stage os que quiser, escreva uma mensagem e faça o commit. Push envia o histórico já em commits a um remoto configurado; só salvar um arquivo
não o envia. Use também os backups de projetos quando precisar de uma cópia de recuperação independente.

## As tarefas dos Projetos

Criar um projeto, mudar os pacotes, colocar produtos nele, fazer backup ou apagá-lo e recarregar os repositórios são tarefas dos Projetos, e elas rodam sozinhas, ao lado das outras do Hoard: uma mudança em um projeto nunca espera atrás de uma sincronização ou de um download, nem eles atrás dela. As tarefas dos Projetos esperam a vez umas das outras. O
que Projetos está fazendo aparece no alto dele, com **Parar**, e em **Tarefas**. **Parar** para uma tarefa no próximo passo, e põe de volta o que ela estava mudando; nunca fecha o navegador de uma loja que um download está usando.

## Repositórios

De onde vêm os pacotes: os do próprio VRChat (Official e Curated) e os que você adicionar, a mesma lista que o ALCOM e o Creator Companion usam. **Adicionar um repositório**, no alto, recebe o endereço dele; para um privado, **Para um repositório privado** recebe os cabeçalhos que ele pede, enviados só ao endereço dele. **Recarregar todos** busca a
lista mais nova de cada um.

![Repositórios, em Projetos](https://hoard.furryup.link/img/docs/project-repositories-pt-BR.webp)

1. Cole aqui o endereço de um repositório e clique em **Adicionar**.
2. **Recarregar todos**.

## Unity e pastas

As versões do Unity que o Hoard encontrou, do jeito que o ALCOM as encontra (as que o Unity Hub instalou ou conhece), e as pastas para onde vão os projetos novos e os backups. **Oferecer versões de pré-lançamento dos pacotes** lista também as de pré-lançamento. Isso fica guardado nas configurações do Creator Companion, então o ALCOM e o Creator Companion
também usam.

## Backups

**Backups** (ao lado de **Repositórios**) lista todos os backups de projetos da sua pasta de backups, do mais novo ao mais antigo, com o tamanho, e quanto espaço ainda há na unidade em que ela está. Um backup é **antigo** quando passa dos mais novos do projeto dele (3, a não ser que você escolha 1, 2, 5 ou 10) e tem mais de um mês (ou uma semana, 2 semanas, 3
ou 6 meses, ou um ano). **Apagar os antigos**, ou **Mover os antigos...** para uma pasta em outra unidade com mais espaço; ou marque os que quiser, e depois **Apagar selecionados** ou **Mover selecionados**.

![Os backups, do mais novo ao mais antigo](https://hoard.furryup.link/img/docs/project-backups-pt-BR.webp)

1. Quantos backups de cada projeto guardar.
2. **Apagar os antigos**.
3. Ou marque os que você quer.
4. **Novo projeto a partir deste...**

- Quando a unidade dos seus backups está com pouco espaço (menos de 10 GB livres, ou um décimo da unidade) e há backups antigos, o alto de Projetos diz isso, com **Apagar ou mover**.
- Mover copia cada backup, confere se a cópia está inteira, e só então o apaga de onde estava, como uma tarefa. Os que você moveu aparecem em **Movidos para**, para apagar depois também.
- Só zips com nome de backup (`<project>-<date>T<time>.zip`, como o Hoard e o ALCOM os chamam), diretamente na sua pasta de backups ou na pasta para onde você os moveu, são listados, apagados ou movidos. Qualquer outra coisa ali fica como está.
- **Novo projeto a partir deste...**, em cada backup, faz um projeto novo com ele: um nome (o do projeto, com a data do backup) e a pasta para onde vai, que você escolhe (desde a 6.0.0 beta 15 nada vem preenchido, para não confundir com a do original), e depois ele é descompactado ali como uma tarefa e posto na lista. Nunca vai por cima do projeto original
  nem de qualquer pasta que esteja lá. Um backup com o histórico do Git o recebe de volta, na branch em que estava, e os pacotes do projeto são instalados como ele os lista.

## Logs

**Logs** mostra o que o Hoard fez com os seus projetos, pacotes e repositórios desde que abriu, e o que deu errado, como a página Logs do ALCOM e a aba Logs do Creator Companion mostram os deles: a hora de cada registro, o nível (**Informações**, **Aviso** ou **Erro**) e o que aconteceu, com o mais novo embaixo. São todos os passos das tarefas dos Projetos e como cada
uma terminou; um projeto aberto no Unity, posto na lista ou tirado dela; um repositório adicionado ou removido, ou um que não pôde ser lido; **Unity e pastas** salvo; predefinições salvas ou apagadas; backups apagados; e qualquer coisa que Projetos não conseguiu fazer.

![O log do que o Hoard fez nos seus projetos](https://hoard.furryup.link/img/docs/project-logs-pt-BR.webp)

1. **Encontrar no log**.
2. Deixe de fora os tipos de que você não precisa.
3. **Abrir pasta de logs**.

- **Encontrar no log** acha registros pelas palavras. Desmarque **Informações**, **Avisos** ou **Erros** para deixá-los de fora (os que você mostra ficam lembrados, neste navegador).
- Registros novos chegam enquanto acontecem. **Acompanhar novos registros** mantém o mais novo à vista; desligue para ler os de trás sem ser levado de volta.
- Cada vez que o Hoard abre, o log dos Projetos é escrito em um arquivo próprio, `projects-<date>_<time>.log`, na pasta de logs do Hoard (**Abrir pasta de logs**), ao lado dos logs do próprio Hoard; os 30 mais novos são guardados, como o ALCOM faz com os dele. **Logs** mostra os desta vez; os das anteriores estão nesses arquivos.

O ALCOM e o Creator Companion guardam logs do que fazem: os do ALCOM em `vrc-get/gui-logs`, na pasta do Creator Companion, e os do Creator Companion na pasta `Logs` dele. O Hoard não mexe neles.

## Onde isso fica guardado

A lista de projetos, os repositórios e essas configurações são os do Creator Companion, na pasta dele: `%LOCALAPPDATA%\VRChatCreatorCompanion` no Windows, `~/.local/share/VRChatCreatorCompanion` no macOS e no Linux. O Hoard lê o banco de dados do Creator Companion ali (`vcc.liteDb`) e nunca escreve nele. Os favoritos, as pastas e as tags, quando você abriu um projeto
pelo Hoard e o que você colocou em cada um da sua biblioteca são do próprio Hoard, em `vpm-projects.json`, com quais backups contam como antigos e para onde você moveu alguns por último; as imagens que você escolheu para os quadros dos projetos ficam em `project-pictures`, e as das cenas deles em `project-scenes`; as predefinições ficam em `vpm-presets.json` (veja
[Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas)).
