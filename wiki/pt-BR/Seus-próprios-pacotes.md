<!-- Translated from Your-Own-Packages (English f0eaa66f72ce). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Your-Own-Packages">English</a> · <a href="自分のパッケージ">日本語</a> · <a href="내-패키지">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O Hoard guarda o que você faz ao lado do que você compra. Pacotes que você monta para levar texturas e materiais de um projeto a outro,
ou para entregar às pessoas para quem você cria, ficam em **Local**: com tags, na busca e importados no Unity como os seus downloads.

## Como adicionar algo

Abra **Local**, na barra do alto ou como uma aba em Downloads:

![Local, com os dois botões e uma pasta numerados](https://hoard.furryup.link/img/docs/local-pt-BR.webp)

1. **Adicionar os seus** adiciona uma pasta ou um arquivo que você já tem.
2. **Criar uma pasta de sincronização** faz uma pasta cujo conteúdo é adicionado sozinho. Depois que você tem uma, este botão é
   **Recarregar pasta de sincronização**. Veja [A pasta de sincronização do Local](#a-pasta-de-sincronização-do-local).
3. Uma pasta no Local, com o que você guarda nela. Veja [Pastas](#pastas).

Escolha **Adicionar os seus** e depois **Escolher uma pasta** ou **Escolher um arquivo**. Você também pode soltar na janela, ou colar o caminho
completo (por exemplo, `D:\Packages\My Textures`). Em um navegador, em vez da janela do próprio Hoard, não há como escolher pastas, então cole o
caminho. O Hoard olha dentro e diz o que encontrou:

![O que o Hoard encontrou em uma pasta, com cada escolha numerada](https://hoard.furryup.link/img/docs/local-add-pt-BR.webp)

1. **Escolher outro**, se não era esse.
2. Como adicionar: um produto só, ou cada pasta dentro dela como um produto separado. O Hoard escolhe o que combina com a pasta, e lista o que
   adicionaria.
3. Se os arquivos ficam onde estão ou são copiados para o Hoard. O Hoard oferece o que você escolheu da última vez.
4. Mais, se quiser: o nome (senão, o da pasta), quem fez (senão, **Você**), para quem ou para que é (uma encomenda, um projeto, um amigo) e uma
   [pasta](#pastas) no Local para guardá-lo.
5. **Adicionar ao Local**. Isso roda como uma tarefa, então Tarefas mostra até onde chegou.

| | **Deixar onde estão** | **Copiar para o Hoard** |
|---|---|---|
| Onde os arquivos ficam | Onde já estão | Uma cópia em `Local`, dentro da sua pasta de downloads |
| Se você mudar o original depois | É ele que o Hoard lista: o Hoard lê a pasta de novo a cada poucos minutos, então os arquivos que você adiciona, muda ou remove aparecem sozinhos (**Verificar pastas** faz isso na hora) | A cópia não muda |
| Verificações de rotina ([Como verificar seus downloads](Seus-downloads#como-verificar-seus-downloads)) | Ficam de fora: é a sua pasta de trabalho | Verificada como um download |
| O que o Hoard escreve ali | Nada, nunca | A cópia, e um `asset.json` ao lado dela |
| **Remover do Local** | Só esquece; nada na pasta é tocado | Apaga a cópia do Hoard (só os arquivos que ele copiou) |
| A imagem dele | Uma que você escolhe, senão uma cópia de uma das imagens dele em `Local`, refeita em **Verificar pastas** | Uma que você escolhe, senão uma das imagens dele (antes, uma com nome de prévia) |
| Espaço em disco | Só essa imagem | Ocupa o mesmo tanto outra vez |

Para tirar vários de uma vez, selecione-os em Downloads e escolha **Remover do Local**, em **Mais**, na barra da seleção, ou com o botão direito. O Hoard
pergunta uma vez por todos. O resto do que você selecionou fica como está.

Uma pasta que já está no Local não é adicionada duas vezes: o Hoard diz isso, e **Verificar agora** a lê de novo.

Um arquivo sozinho só pode ser copiado; para deixar algo onde está, escolha a pasta dele. Links (atalhos) dentro de uma pasta ficam de fora, e uma pasta que é
ela mesma um link não pode ser listada. Uma pasta que tem a sua pasta de downloads dentro (a sua pasta Documentos inteira, por exemplo) não pode ser adicionada:
isso traria os downloads do próprio Hoard para o Local. Um arquivo cujo nome o seu sistema não aceita fica de fora, e os outros são adicionados mesmo assim. Se a
unidade encher durante a cópia (ou um arquivo não puder ser escrito), nada é adicionado: o que já foi copiado é apagado de novo, e o Hoard diz por quê, para você
nunca ficar só com parte de um produto achando que está tudo ali.

**Muitos pacotes soltos em uma pasta só?** Adicionados como um produto, eles dividem um quadro. Para um quadro cada, faça dela a sua pasta de sincronização: o Hoard
oferece isso quando encontra mais de um.

### Como soltar arquivos na janela do Hoard

Arraste arquivos do Explorador de Arquivos, do Finder ou do seu gerenciador de arquivos para a janela do Hoard, na Biblioteca ou em Downloads. O `.zip` de um produto ou um
`.unitypackage` funciona, e qualquer outro arquivo seu também. O Hoard pergunta antes de adicionar:

![Dois arquivos soltos na janela do Hoard](https://hoard.furryup.link/img/docs/local-dropped-pt-BR.webp)

1. Mude o nome, se quiser.
2. **Adicionar ao Local**.

- Cada arquivo vira um produto próprio, com o nome do arquivo. Mude o nome se quiser, e cole a página dele em uma loja (Booth, Gumroad, Payhip ou itch.io; uma página do Jinxxy pode
  ficar guardada como link, mas o Hoard não consegue lê-la), se ele tiver uma: **Preencher pela página dele** pode então trazer a imagem e as tags do criador.
- **Feito por** e **Nota** valem para todos. Tire um arquivo da lista com o **×** dele.
- **Adicionar ao Local** envia cada arquivo para o Hoard, mostrando até onde chegou, e depois os adiciona como uma tarefa. **Cancelar**, a qualquer momento, não adiciona nada, e o que foi
  enviado é apagado.

O Hoard guarda a própria cópia, como em **Copiar para o Hoard**: os arquivos que você soltou ficam onde estão, sem mudanças. Isso funciona com ou sem uma pasta de sincronização. O arquivo JSON de um
conjunto ou de uma lista de desejos ainda entra como um conjunto, e páginas salvas das lojas, soltas na Biblioteca, ainda são importadas. Uma pasta que você solta é ligada em vez de copiada, como a
próxima parte diz.

### Como soltar uma pasta

Arraste uma pasta para a janela do Hoard, na Biblioteca ou em Downloads, e **Adicionar os seus** se abre com ela, com as mesmas escolhas. O Hoard não adiciona nada antes de você escolher **Adicionar ao
Local**. Uma pasta de pastas fica junta: em **Criador, nota e pasta**, **Guardar nesta pasta do Local** já vem com o nome da pasta solta. Deixe vazio para nenhuma.

**As mudanças aparecem sozinhas.** A cada poucos minutos, enquanto roda, o Hoard lê de novo as pastas listadas no Local: um arquivo que você adicionou aparece, um que mudou fica como está agora, e um que
removeu some. Adicione a mesma pasta de novo para verificá-la na hora. Em uma pasta de produtos, só as pastas novas dentro dela são adicionadas, e as que já estão listadas são verificadas; uma que você
moveu para outra pasta do Local fica lá. Uma pasta movida, renomeada ou apagada não é esquecida: o quadro dela diz que a pasta não está lá, com as tags e os conjuntos mantidos, até você escolher **Remover do
Local**. Uma em uma unidade que não está conectada fica como estava até a unidade voltar.

**Onde o Hoard a encontra.** Uma página da web nunca fica sabendo onde uma pasta solta está no seu computador. A janela do próprio Hoard fica, e diz ao Hoard: no Windows, e quando você roda o Hoard pelo
código-fonte. Nos outros casos (os aplicativos do Hoard no Mac ou no Linux, ou o Hoard em um navegador), o Hoard pede que você escolha a pasta, onde dá para escolher, ou cole onde ela está. Uma pasta que já
está no Local como uma cópia no Hoard não é listada também: tire a cópia antes.

### A pasta de sincronização do Local

Uma pasta de sincronização é uma pasta neste computador que o Hoard acompanha: o que você coloca nela é adicionado aqui sozinho, cada coisa como um quadro próprio. Uma pasta dentro dela é listada onde está, e um
arquivo dentro dela é copiado.

Ainda não tem uma? Escolha **Criar uma pasta de sincronização**, no Local. O Hoard explica como funciona e pergunta antes de criar qualquer coisa:

![Como criar uma pasta de sincronização, com cada escolha numerada](https://hoard.furryup.link/img/docs/local-sync-pt-BR.webp)

1. **Adicionar ao Hoard**, no menu do botão direito do seu computador, para você enviar qualquer arquivo ou pasta ao Hoard por ali. Desmarque se preferir não ter.
2. Onde a pasta fica. O Hoard sugere uma nova, chamada `Hoard Sync`. Você pode escolher uma pasta que já tem: o que está nela também é adicionado.
3. Se ela deve ser aberta quando estiver pronta, para você colocar coisas nela.
4. **Usar esta pasta** a cria, se ela ainda não existir, e o Hoard a acompanha dali em diante. **Agora não** não cria nem muda nada.

O Hoard olha a pasta a cada dois minutos, mais ou menos, enquanto está rodando. **Recarregar pasta de sincronização**, no Local, faz com que ele olhe na hora e diga o que adicionou. Ao lado está onde a pasta fica (aperte para
abri-la), e o que há nela que não pôde ser adicionado, com o motivo. Você pode trocar a pasta ou desligá-la em [Configurações](Configurações), em **Pasta de sincronização do Local**.

Um arquivo com mais de 800 MB, ou uma pasta ou um arquivo compactado (como um .zip ou um .unitypackage) com mais de 8 GB, não é adicionado. Um arquivo com mais de 100 MB é copiado em uma tarefa própria (em Tarefas). A pasta precisa
estar em uma unidade deste computador: não em uma unidade de rede nem em um NAS. Tire algo da pasta de sincronização e o quadro dele diz isso; ele só sai do Local quando você escolhe **Remover do Local**.

No Windows, a pasta de sincronização tem o ícone do próprio Hoard no Explorador de Arquivos, e clicar com o botão direito em qualquer arquivo ou pasta oferece **Adicionar ao Hoard** (no Windows 11, em **Mostrar mais opções**): um
arquivo é copiado para a pasta de sincronização, uma pasta é listada aqui onde está. Clique com o botão direito na pasta de sincronização para **Sincronizar com o Hoard agora** ou **Abrir no Hoard**. **Mostrar no Explorador de
Arquivos**, em Configurações, desliga tudo isso.

Em um Mac, é igual no Finder: a pasta de sincronização tem o ícone do Hoard, e **Adicionar ao Hoard**, **Sincronizar com o Hoard agora** e **Abrir no Hoard** são Ações Rápidas, em **Ações Rápidas** quando você clica com o botão
direito. No Linux, o Hoard põe o ícone na pasta no GNOME Files, no Dolphin e no Nemo, e as opções nos que você tiver: no GNOME Files elas ficam em **Scripts**, e o Dolphin e o Nemo as mostram com as deles. No Flatpak, só o Dolphin
mostra o ícone (o isolamento impede o Hoard de chegar aonde o GNOME Files e o Nemo guardam o ícone de uma pasta). **Mostrar no Finder** ou **Mostrar no seu gerenciador de arquivos**, em Configurações, desliga tudo isso. Se o Hoard for
desinstalado, as opções dele se retiram sozinhas na próxima vez que você escolher uma.

### Fazer um pacote do Unity

![Fazer um pacote do Unity, nos detalhes de um item do Local](https://hoard.furryup.link/img/docs/local-package-pt-BR.webp)

1. **Fazer um pacote do Unity**. É uma tarefa, e o pacote fica pronto quando ela termina.

**Fazer um pacote do Unity**, nos detalhes de um item do Local, faz um `.unitypackage` dele sem abrir o Unity, em **Unity packages**, na sua pasta de cópias editáveis, e o mostra na pasta. Os arquivos vão para `Assets/<its name>/`. Um
arquivo com o próprio `.meta` ao lado (copiado de um projeto do Unity) o mantém, então o que se refere a ele ainda o encontra; um sem ele recebe um ID novo, e o Unity dá a ele as configurações de importação de sempre. O Hoard diz quais
receberam um ID novo, e o que deixou de fora (arquivos ocultos, os que terminam em `~` e arquivos `.meta` soltos). Nada é escrito na pasta do próprio item. Mais em
[as notas por trás disso](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/UNITYPACKAGE-FROM-LOCAL.md) (em inglês).

### Uma pasta de pastas

Já guarda as suas coisas em pastas, por exemplo uma por criador, com uma pasta por produto dentro? Em **Adicionar como**, escolha **Cada pasta dentro dela como um produto separado**, ou dois ou três níveis abaixo (**Meus produtos estão mais
abaixo**, quando o Hoard não oferece isso sozinho). Cada pasta nesse nível vira um produto próprio, com o nome da pasta; a partir de dois níveis abaixo, a pasta acima dela é quem o fez (digite um nome em **Feito por** para usá-lo em todos). O Hoard
lista o que adicionaria antes de você escolher **Adicionar ao Local**. Arquivos nas pastas de cima ficam de fora (a lista diz quantos), e a pasta de downloads do próprio Hoard nunca é uma delas. Elas são copiadas ou listadas juntas, como você escolher, e
**Para quem ou para que é** vale para todas. Deixadas onde estão, pode haver qualquer número delas. Mais de 500 pode demorar, e o Hoard avisa antes: você pode continuar a usá-lo enquanto isso, e parar em **Tarefas**. Copiadas, são até 500 por vez. Adicionar a mesma
pasta de novo depois só adiciona as pastas novas: as que já estão no Local são marcadas na lista e ficam como estão. (Pacotes adicionados com um beta da 3.0, antes do beta 6, não são reconhecidos assim.)

### Do KonoAsset

Está vindo do [KonoAsset](https://github.com/siloneco/KonoAsset)? Escolha **Trazer do KonoAsset...** em Configurações, em Trazer de outra ferramenta (ou, na primeira vez, no último passo do assistente de configuração), e escolha a pasta de dados do
KonoAsset: a que tem `metadata`, `data` e `images` dentro (as configurações do KonoAsset dizem onde ela fica). O KonoAsset não precisa estar aberto, nem instalado. Antes de qualquer mudança, o Hoard diz o que vai acontecer; depois, **Trazer** ou **Cancelar**.

![Onde a biblioteca do KonoAsset entra, em Configurações](https://hoard.furryup.link/img/docs/bring-in-konoasset-pt-BR.webp)

1. **Trazer do KonoAsset...**

- Um asset cujo item do BOOTH está na sua biblioteca do Hoard é ligado àquele produto. O resto vira produtos do Local, listados onde estão: os arquivos ficam na pasta `data` do KonoAsset, e a imagem do KonoAsset é a escolhida para cada um.
- As tags dele viram suas tags, e também a categoria e os avatares em que uma peça serve. Um avatar é marcado como avatar, e um objeto de mundo como mundo, a não ser que você já tenha dito o que ele é.
- O memo dele vira a nota do produto (veja [Sua biblioteca](Sua-biblioteca#os-detalhes-de-um-item)), com o que ele precisa listado depois ("Needs: ..."), e a página do BOOTH de um produto do Local. Uma nota que você já escreveu fica.
- Um asset sem arquivos que não está na sua biblioteca fica de fora, e o nome dele é dito.

O Hoard só lê a pasta do KonoAsset: nada nela é escrito, movido ou apagado. Ele lembra o que trouxe (`konoasset.json`, na pasta de dados dele), então trazer de novo depois só adiciona o que é novo. Ele lê as listas do KonoAsset como o KonoAsset 1.0 e mais novos as escrevem.

### Do BB's Library Manager

Está vindo do [BB's Library Manager](https://github.com/BunBnnuy/BBLM)? Escolha **Trazer do BB's Library Manager...** em Configurações, em Trazer de outra ferramenta, e escolha a pasta raiz dele: a que tem uma pasta para cada produto dentro, cada uma com o `meta.json`
dela (as configurações dele dizem onde fica). Ele não precisa estar aberto, nem instalado. Antes de qualquer mudança, o Hoard diz o que vai acontecer; depois, **Trazer** ou **Cancelar**.

![Onde a biblioteca do BB's Library Manager entra, em Configurações](https://hoard.furryup.link/img/docs/bring-in-bblm-pt-BR.webp)

1. **Trazer do BB's Library Manager...**

- Um produto cujo item do BOOTH está na sua biblioteca do Hoard é ligado àquele produto, e um cuja pasta já está no Local (adicionada com **Adicionar os seus**, por exemplo), a esse. O resto vira produtos do Local, listados onde estão: os arquivos ficam na pasta dele, o
  `thumbnail.png` é a imagem escolhida para cada um, e a página de que cada um veio é a página dele em uma loja (veja [Como mudar um item](#como-mudar-um-item)). O `meta.json` e a imagem do próprio BB's Library Manager não ficam entre os arquivos. Um com o nome de um produto do Local recebe
  "BBLM" e o ID dele depois do nome.
- As tags dele viram suas tags, e um produto que ele marca para adultos é marcado como 18+, a não ser que você tenha dito que não é (**Não é para adultos**: a sua palavra vale mais).
- Um produto que ainda está sendo baixado nele, um sem arquivos que não está na sua biblioteca e um que não pode ser listado (com o motivo) ficam de fora, e os nomes deles são ditos.

O Hoard só lê a pasta dele: nada nela é escrito, movido ou apagado. Ele lembra o que trouxe (`bblm.json`, na pasta de dados dele), então trazer de novo depois só adiciona o que é novo; um produto tirado do Local, ou cuja pasta mudou de lugar com a raiz, entra de novo. **Parar**, em Tarefas, para entre
um produto e outro, e nada é trazido.

## A imagem dele

O quadro de um item mostra uma das imagens dele mesmo para começar. Para mostrar outra, abra-o e escolha **Escolher uma imagem...**: qualquer PNG, JPEG, WebP ou GIF do seu computador, com no máximo 640 pixels de largura (uma imagem parada, salva como PNG ou JPEG). O Hoard a guarda em `local-pictures`, na
pasta de dados dele, e a copia, como `_thumbnail.png` ou `.jpg`, para a pasta que ele mesmo tem para o item: ao lado da cópia, ou em `Local/_linked/...` para um listado onde está, então nada é escrito na sua pasta. O Hoard for Unity também a mostra. **Verificar pastas** a mantém. **Tirar a imagem** (ou, para um
item listado onde está, **Usar uma das imagens dele**) volta a uma das dele. Um item com uma imagem `_thumbnail` própria mostra essa: mude aquele arquivo.

## Como mudar um item

![Os botões nos detalhes de um item do Local](https://hoard.furryup.link/img/docs/local-details-pt-BR.webp)

1. **Editar...** o nome, a nota e a página.
2. **Escolher uma imagem...** para o cartão.
3. **Fazer um pacote do Unity** com ele.
4. **Remover do Local**.

**Editar...**, nos detalhes de um item, muda o nome, quem fez, a nota e a página dele em uma loja: a página de um produto no Booth, no Gumroad, no Jinxxy, no Payhip ou no itch.io, como um item gratuito do BOOTH que você mesmo baixou. Quando você o renomeia, as tags, a nota, as suas escolhas para ele
(oculto, 18+) e os lugares dele nos seus conjuntos vão junto. Os arquivos e a pasta dele não são tocados. Os detalhes dele então abrem aquela página (**Abrir no Booth**, ou na loja dele). Cada item do Local tem um nome só dele: um que outro item já tem é recusado.

![Editar algo no Local](https://hoard.furryup.link/img/docs/local-edit-pt-BR.webp)

1. O nome.
2. A nota, só para você.
3. A página dele numa loja, se tiver.

Com uma página, **Preencher pela página dele** a lê, como qualquer pessoa pode vê-la, e preenche o nome, quem fez, as tags que o criador deu (como sugestões) e a imagem. Um produto que a loja marca para adultos é marcado como 18+. O Hoard pergunta se deve fazer isso assim que você dá uma página a um item.

## Pastas

![Pastas no Local](https://hoard.furryup.link/img/docs/local-folders-pt-BR.webp)

1. Clique numa pasta para abrir.
2. O que não está em pastas vem depois delas.

Guarde as suas próprias coisas juntas em pastas, como Projetos guarda os projetos. Escolha alguns no Local (clique com Ctrl, ou **Selecionar**), clique com o botão direito em um e, em **Pasta**, escolha **Nova pasta...**, ou **Mover para** uma pasta que você tem. Você também pode arrastá-los para uma pasta. As pastas do Local
aparecem no alto dos filtros dele, cada uma com quantos tem, com **Tudo no Local** e **Fora de pastas**. Escolha uma para ver só o que está nela. Enquanto o Local inteiro aparece, sem busca nem filtro, cada pasta também é um quadro no começo da lista, como em Projetos, com as imagens dos primeiros produtos encaixadas nela: o que está em uma
pasta está no quadro dela, não ao lado. Clique em um quadro para abrir a pasta, solte produtos nele para guardá-los, ou clique com o botão direito para renomeá-la. A busca também encontra um produto pelo nome da pasta dele.

Uma pasta só mantém as coisas juntas. O que está nela fica onde sempre esteve: uma cópia fica na pasta Local do Hoard, e algo listado onde está fica na sua pasta. Clique com o botão direito em uma pasta para **Renomear pasta...** (com o nome de outra, as duas viram uma), ou **Tirar o que há nela**, que desfaz a pasta e deixa tudo no
Local, fora de pastas. Para tirar um produto só, escolha-o e use **Tirar da pasta**. As pastas ficam guardadas com os registros do Local, então continuam lá depois de reiniciar.

## Como usar

- Os itens do Local ficam em Downloads, em **Local**, com as suas tags, a busca e **Fazer uma cópia editável**. Depois que um tem uma página em uma loja, o Local tem uma aba para cada loja, e uma para os que não têm página.
- O **Hoard for Unity** os lista em **Local** (0.4.0 e mais novos), e importa os arquivos `.unitypackage` deles como qualquer download. A lista de créditos dele os inclui quando estão no projeto.
- Um item listado onde está só é confiável pelos registros lacrados do próprio Hoard neste computador: se `Local/_manifest.json` for mudado por qualquer outra coisa, o Hoard e o Hoard for Unity deixam de usar as pastas que ele cita até você adicioná-las de novo.
