<!-- Translated from Downloads (English a8f209a5f852). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Downloads">English</a> · <a href="ダウンロード">日本語</a> · <a href="다운로드">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O Hoard guarda cópias locais do que você tem no Booth, no Gumroad e no itch.io, e as mantém atualizadas quando os criadores
atualizam os arquivos. O Payhip é listado, não baixado: veja [Payhip](#payhip). O Hoard não acessa mais o
Jinxxy: seus downloads de lá ficam, e você adiciona os novos à mão (veja [Jinxxy](Lojas#jinxxy)).

## Como baixar

![O que o Hoard diz antes de sincronizar: quais lojas ele lê, e que depois baixa o que houver de novo](https://hoard.furryup.link/img/docs/downloads-sync-pt-BR.webp)

- **Sincronizar** (no alto à direita, na Biblioteca) lê o que você tem em cada loja que usa e depois baixa o que houver de novo, em
  uma tarefa só. Ele diz o que faz, e em quais lojas, e começa quando você escolhe **Começar**.
- **A verificação de rotina** (em **Configurações**: desligada, a não ser que você escolha a cada 6 ou 12 horas, uma vez por dia, por
  semana ou por mês) roda sozinha enquanto o Hoard está aberto: lê as suas lojas, confere os seus downloads (veja
  [Como verificar seus downloads](#como-verificar-seus-downloads)) e procura atualizações. Ela mesma não baixa nada: quando encontra algo novo
  ou atualizado, as duas páginas avisam, com **Escolha o que baixar** (a lista que **Baixar novidades** mostra) e **Agora não**. Ela deixa o
  Payhip de fora (o Payhip precisa de você ali para a verificação dele), espera qualquer outra tarefa terminar e, quando você está sem
  internet, tenta de novo 15 minutos depois, em vez de marcar suas lojas como fora do ar. O Hoard não a faz enquanto está fechado. Com o Hoard em segundo plano, uma notificação do seu sistema diz quantos produtos novos e atualizações ela encontrou (nunca os
  nomes): uma vez, e de novo só quando encontra mais. Desligue isso em [Configurações](Configurações).
- **Suas tarefas vêm primeiro.** Comece algo enquanto a verificação de rotina roda e ela para com segurança para dar lugar; Tarefas diz
  isso, e ela continua depois da sua. O que você começa também espera na frente das automáticas em Tarefas.
- **Baixar novidades** (no alto à direita, em Downloads, e no alto de **Lojas**) baixa sem recarregar antes a lista da Biblioteca, das lojas
  ligadas em [Configurações](Configurações). O botão **Baixar** de uma loja faz uma loja só. Cada um lista primeiro o que pegaria: o que está na
  sua biblioteca sem nada no disco ainda, e as atualizações que a última verificação encontrou. Desmarque o que você não quer desta vez; com
  tudo marcado, ele baixa tudo o que há de novo, como antes. Onde o Hoard sabe os arquivos de um produto antes de baixar (os arquivos novos e
  mudados de uma atualização, e os de um produto do Booth), **Escolher arquivos**, embaixo dele, os lista para desmarcar um por um; o que você
  deixa de fora aparece como pulado, e o Hoard lembra: fica fora dos downloads daquele produto dali em diante, inclusive de Sincronizar e
  da verificação de rotina, e já vem desmarcado nesta lista, para você marcar de novo quando quiser. Arquivos que as suas regras deixam de fora
  (**Arquivos para deixar de fora**, em [Configurações](Configurações): PSDs, por exemplo, ou arquivos com Quest no nome) também vêm desmarcados.
  **Sempre pular** deixa um produto fora de todo download e sincronização, inclusive os automáticos, até você escolher **Parar de pular** (em
  **Sempre pulados**, na mesma lista). **Atualizar todos** lista as atualizações do mesmo jeito.
- **Baixar**, nos detalhes de um item (na Biblioteca), baixa só aquele produto, e também **Atualizar**, em Downloads, e **Baixar** para vários
  produtos escolhidos na Biblioteca. Um produto que você sempre pula ainda é baixado quando você o escolhe assim. Para um produto só, o Hoard
  pergunta antes quais arquivos salvar: veja [Quais arquivos salvar](#quais-arquivos-salvar). No Gumroad, o Hoard vai direto a ele (à página de
  download). No Booth, ele ainda lê a lista da sua biblioteca (o Booth lista os arquivos ali), e no itch.io ele pergunta à API do itch.io.

O progresso aparece enquanto o Hoard trabalha. No fim, um resumo lista o que há de novo, o que foi atualizado, o que foi pulado e o que não pôde
ser baixado, com o motivo. Um arquivo que falha é tentado de novo antes (duas vezes, depois de uma espera curta; **Downloads que falharam**, em
[Configurações](Configurações)), a não ser que a loja diga que ele não está lá ou não é seu.

### Quais arquivos salvar

![O Hoard perguntando quais arquivos de um produto salvar](https://hoard.furryup.link/img/docs/downloads-which-files-pt-BR.webp)

1. Desmarque o que você não quer.
2. Baixe os que estão marcados.

Antes de baixar um produto (**Baixar** nos detalhes dele, **Atualizar** em Downloads), o Hoard pergunta **Quais arquivos você quer salvar?**. Ele diz o que o produto contém, como "2 pacotes do Unity, 1 projeto do Substance Painter e 3 arquivos compactados", e depois:

- Os arquivos dele, listados por tipo e todos marcados (abertos desde o começo, para você ver o que pode escolher), para
  desmarcar o que não quer desta vez; **Baixar estes** pega o resto.
- **Baixar tudo** pega tudo.

Onde a loja não lista os arquivos de um produto antes de baixar (Gumroad e itch.io, e o Booth quando a lista da sua biblioteca não os tem), o
Hoard olha primeiro a página de download, em uma tarefa curta só para isso (**Ver o que há nele**, em Tarefas). Nada é baixado. Beta 11, você pode baixar quando a lista inteira chega, para escolher entre tudo. Quando essa tarefa espera a vez atrás de outra (um download em
andamento), **Baixar tudo** já funciona enquanto isso, e também espera a vez.

O Hoard lembra o que você deixa de fora de cada produto, e pergunta de novo sempre que você baixa algo dele depois ou ele recebe uma atualização: o
que você deixou de fora antes, e o que as suas regras deixam de fora (**Arquivos para deixar de fora**, em [Configurações](Configurações)), já vem
desmarcado. Marque tudo e o Hoard esquece a escolha. **Baixar mais dele...**, nos detalhes de um produto baixado em Downloads, lista só os arquivos
dele que não estão no disco, para escolher do mesmo jeito. Para baixar direto, desligue **Perguntar quais arquivos salvar antes de baixar um
produto** em [Configurações](Configurações): o que as suas regras e escolhas anteriores deixam de fora continua de fora.

Uma procura por atualizações não lista um arquivo que você deixou de fora, novo na loja ou mudado: **Atualizar** também não o baixaria. Os detalhes de um produto baixado, em Downloads, também têm **Apagar** ao lado de cada arquivo, para apagar só aquele (depois de você confirmar;
as versões anteriores dele vão junto) enquanto o resto continua baixado. Ele fica fora do produto dali em diante, como se você o tivesse desmarcado, então
Sincronizar não o traz de volta. Os detalhes o listam em **Fica de fora**, com os outros que você deixou de fora, cada um com **Baixar** para pegar só ele de
novo.

### Uma coisa de cada vez

O Hoard faz uma tarefa grande por vez, mas você não precisa esperar por ela: comece uma sincronização, um download, uma recarga ou um login enquanto algo está
em andamento, e isso entra **na fila** e começa quando chega a vez. A mesma tarefa não entra na fila duas vezes.

![A janela Tarefas: uma em andamento, uma esperando e as que terminaram](https://hoard.furryup.link/img/docs/downloads-tasks-pt-BR.webp)

1. **Parar** a que está em andamento. O que já foi feito fica.
2. Tire da fila uma que está esperando.
3. **Progresso**: o que ela está fazendo, linha por linha.

**Tarefas** (ao lado da Biblioteca e dos Downloads) mostra o que está em andamento, com o progresso, o que espera e o que terminou, do mais novo ao mais antigo,
cada um com o resultado (**Pronto**, **Feito em parte** quando uma loja não pôde ser lida ou um arquivo não pôde ser baixado, **Falhou** ou **Parado**), quanto
demorou, os problemas e o progresso completo. Uma sincronização que não consegue ler nenhuma das suas lojas (sem internet, por exemplo, ou fora de todas elas)
falha e diz quais, sem tentar baixar. Uma loja que deixa de responder no meio (a sua conexão cai, ou a loja sai do ar) é parada depois que três downloads
seguidos dela falham e o Hoard não consegue acessá-la: a sincronização diz isso no alto dos problemas e segue para as suas outras lojas, o que veio antes fica, e
a próxima sincronização tenta o resto. Enquanto um download roda, o painel dele se recolhe depois de 10 segundos, para que **Parar** não fique
sempre embaixo da sua mão: o que está sendo baixado fica na barra, e escolher ali traz o painel de volta. O painel se fecha sozinho alguns segundos depois de uma
tarefa que deu certo; uma com problemas volta, e fica até você fechá-la. Tire uma tarefa da fila com o **×** dela, ou todas com **Limpar**; **Parar** para um
download ou uma sincronização em alguns segundos. **Forçar parada** encerra qualquer tarefa na hora (uma recarga ou um login também): fecha o navegador da loja, a
janela de login ou o download do navegador na mesma hora, e guarda o que terminou. O que está em andamento também aparece ao lado das abas das lojas; clique para
abrir Tarefas. A lista de tarefas terminadas fica guardada entre uma abertura e outra (as últimas 60), em `tasks.json`. Enquanto a sua biblioteca oculta está
bloqueada, os nomes dos produtos ocultos ficam fora dela.

**Tarefas lado a lado**. Uma tarefa pequena roda ao lado do que está em andamento quando as duas não usam a mesma coisa: ler a lista de arquivos de
um produto, adicionar ao Local (e verificar pastas ou tirar), trazer do KonoAsset, apagar arquivos baixados e verificar downloads. Cada uma aparece em Tarefas com o
próprio progresso, **Parar** e **Forçar parada**. Duas que usam a mesma coisa ainda esperam a vez: os arquivos de um produto são lidos ao lado de um download de outra
loja, não da mesma, e uma verificação dos seus downloads espera por um download, que ela leria pela metade. Uma configuração que uma tarefa em andamento usa também
espera por ela (a loja que está lendo, o navegador das lojas, a pasta de downloads), e o resto muda na hora: desligar uma loja que não é a do download, por exemplo. Os
preços de um conjunto são lidos ao lado do que estiver em andamento. Desde a 6.0.0 beta 5, ler uma loja (**Recarregar**, **Recarregar rápido** e as listas de desejos
dela) e entrar ou sair também rodam ao lado de um download, quando o download é de outra loja. Em Lojas, só os botões de uma loja em uso esperam.

**As mudanças que você faz aparecem na hora** (6.0.0 beta 5). Uma tag, uma nota, um tipo, arquivar, ocultar, remover, conjuntos e as pastas do Local aparecem no momento
em que você escolhe, e o Hoard salva por trás. Se uma não puder ser salva, ela volta a ser como era, e o Hoard diz por quê.

**Parar** pausa com segurança em alguns segundos, mesmo no meio de um arquivo grande. Um arquivo que o próprio Hoard baixa (Gumroad, itch.io, e o Booth, a não ser que
ele recuse o Hoard) continua de onde parou na próxima vez; um que o navegador baixa (o Booth, quando recusa) começa de novo. Tudo o que terminou fica registrado. Se o
navegador da loja parou de responder, e a tarefa não consegue notar o Parar, o Hoard fecha aquele navegador depois de 20 segundos e a tarefa termina; o registro do Hoard
anota onde ela estava esperando. Uma tarefa que passa 5 minutos sem progresso avisa, e o registro anota onde ela está (**Abrir pasta de logs**, em
[Configurações](Configurações); veja [Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas)).

Se o navegador de uma loja se fechar sozinho no meio do caminho (o Booth pelo navegador, por exemplo), o Hoard o abre de novo, tenta mais uma vez o produto em que estava e
segue em frente. Se ele continuar se fechando, o Hoard deixa o resto daquela loja para a próxima vez, com uma mensagem só dizendo isso, em vez de uma falha para cada
produto que sobrou.

### Como fechar o Hoard enquanto ele trabalha

Na janela do próprio Hoard, fechá-la minimiza o Hoard para a barra de tarefas (o Dock, no Mac), e o Hoard continua com o que estiver fazendo; clique nele ali para trazer a
janela de volta. **Encerrar o Hoard**, em Configurações, o encerra. Para que o botão de fechar encerre, desligue **Fechar a janela minimiza o Hoard para a barra de tarefas**
em [Configurações](Configurações).

Com isso desligado, fechar a janela do Hoard (ou **Encerrar o Hoard**, em Configurações) enquanto algo está em andamento, ou na fila, pergunta o que fazer:

- **Parar e depois fechar:** o que espera sai da fila, o que está em andamento é parado como em **Parar**, e o Hoard fecha assim que isso acontece.
- **Minimizar e continuar trabalhando** (na janela do próprio Hoard): a janela vai para a barra de tarefas e o Hoard continua.
- **Fechar agora:** o Hoard fecha na hora, encerrando qualquer navegador de loja que tenha aberto. Use se parar estiver demorando demais.

![O que o Hoard pergunta quando você o fecha enquanto ele trabalha](https://hoard.furryup.link/img/docs/downloads-closing-pt-BR.webp)

### Enquanto ele trabalha

Enquanto um arquivo é baixado, o painel de download e Tarefas mostram uma barra de progresso com quanto já chegou, em que velocidade e quanto falta (para um arquivo que vem
pelo navegador, quanto e em que velocidade: o navegador não diz o tamanho). Um download que para de chegar (a loja para de enviar, mas não desliga) é abandonado depois de 2
minutos sem nada novo, e tentado de novo como qualquer outro que falhou, para não segurar a tarefa, nem as que esperam depois dela.

Uma sincronização, uma recarga e uma recarga completa vão contando (os itens do Booth, as compras do Gumroad, as páginas de produto de cada loja), e o painel de download,
Tarefas e a tarefa na barra mostram essa contagem como uma barra, "7 de 40". Depois de alguns, também dizem mais ou menos quanto falta daquela contagem, pela velocidade até
ali. Cada loja, e cada etapa, é contada de novo desde o começo. Enquanto o Hoard espera (uma loja que pede para ele ir mais devagar, um arquivo grande chegando), nenhum tempo é
dito: a tarefa diz o que ela espera, e a barra fica apagada até a contagem andar de novo. Quando a tarefa termina, para ou falha, o tempo restante some com ela.

O Hoard espera um momento entre as páginas de uma loja (1 segundo do começo de uma ao da próxima, `request_delay` no
[`config.json`](Configurações#configurações-só-no-configjson)), por educação. As páginas dos próprios produtos (as tags dos criadores, e se são para adultos) são lidas de cada loja ao
lado das outras, porque são sites diferentes.

## A sua pasta de downloads

Os downloads vão para uma pasta `Hoard` nos seus Documentos, a não ser que você escolha outra em [Configurações](Configurações). Dentro dela, tudo fica organizado por loja, criador
e produto:

```
Hoard/
  Booth/
    Kitsu Studio/
      Rusk Avatar Base/
        Rusk.unitypackage
        _thumbnail.png
        asset.json
    _manifest.json
  Gumroad/  Jinxxy/  Itch/  Payhip/
  catalog.json
  tags.json
```

- Um produto mantém a pasta dele mesmo que mude de nome na loja.
- Dois produtos ou arquivos cujos nomes ficam iguais depois de limpos nunca dividem uma pasta nem se sobrescrevem.
- Os nomes são limpos antes de qualquer coisa ser salva, inclusive de caracteres invisíveis que poderiam fazer o nome de um programa parecer o de uma imagem.
- Os downloads só vão para dentro dessa pasta.

Os arquivos que o Hoard escreve ali (`catalog.json`, `tags.json`, `asset.json` e o `_manifest.json` de cada loja) são explicados em
[Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas).

### Pastas da biblioteca em outras unidades

Quando a unidade dos seus downloads ficar cheia, adicione uma pasta em outra unidade, em [Configurações](Configurações), em **Pastas da biblioteca** (até 10): na janela do Hoard,
**Adicionar uma pasta…** abre o seletor de pastas do seu sistema e adiciona a que você escolher; ou digite o caminho. Cada uma é organizada como a pasta de downloads, uma pasta
por loja, e o Hoard lê todas como uma biblioteca só: Downloads, o Hoard for Unity, as verificações de rotina e a sincronização cobrem todas.

- **Uma aba para cada pasta.** Depois que você adiciona uma, Downloads tem uma aba para cada pasta da biblioteca depois das abas das lojas, com o nome da pasta e da unidade
  ("Hoard (E:)") e quantos downloads ela tem. Escolha uma para ver só o que está naquela pasta; escolha de novo, ou **Tudo**, para ver todas. Uma pasta cuja unidade não está
  conectada mostra a aba apagada.

- **Downloads novos** vão para a pasta de downloads. Um produto que já está em outra pasta é atualizado lá.
- **Como mover produtos:** abra um em Downloads e, em **Pasta da biblioteca**, escolha para onde e **Mover para cá**; ou escolha vários (como na
  [Biblioteca](Sua-biblioteca#como-escolher-vários-de-uma-vez)) e use **Mover** na barra da seleção (cada mudança é uma tarefa própria). O Hoard copia os arquivos, confere cada um pelo
  tamanho e pela impressão digital, e só então os apaga de onde estavam; se algo der errado, o produto fica onde estava. Nada seu que esteja na pasta dele é movido. Acompanhe
  em Tarefas.
- **Uma unidade que não está conectada:** os produtos dela ficam fora de Downloads até ela voltar, e uma sincronização os pula em vez de baixá-los de novo. A verificação de rotina
  diz quais pastas não conseguiu conferir.
- **Remover uma pasta** em Configurações só faz o Hoard parar de lê-la; os arquivos ficam, e voltam quando você a adiciona de novo.
- Uma pasta da biblioteca não pode ficar dentro da pasta de downloads ou de outra pasta da biblioteca, nem em volta de uma, e não pode ser a pasta do próprio Hoard nem **Hoard
  Edits**.

## Atualizações dos criadores

![Atualizações de assets, em Downloads](https://hoard.furryup.link/img/docs/downloads-updates-pt-BR.webp)

1. **Atualizações de assets** mostra só o que tem arquivos mais novos na loja.
2. **Procurar atualizações** olha de novo.

Um arquivo conta como **atualizado** quando a loja oferece uma versão nova dele: um tamanho ou link de arquivo diferente no Gumroad ou no Booth, ou um nome ou tamanho novo para o
mesmo arquivo no itch.io. Arquivos atualizados são baixados de novo e listados como atualizados no resumo. (Quando a versão nova tem outro nome, o arquivo antigo também fica na
pasta; o Hoard nunca apaga os seus arquivos.)

### Conjuntos

Um conjunto junta produtos que você usa juntos: um avatar, as roupas e os cabelos dele, e os shaders de que eles precisam. **Conjuntos** é uma aba ao lado das lojas, aqui como na
Biblioteca: cada conjunto é um quadro grande, e abrir um mostra os produtos baixados dele nos quadros de sempre, e depois o resto (não baixado, ou que ainda não é seu). Um conjunto
pode ter produtos baixados ou não, e ser compartilhado como um link: veja [Conjuntos](Conjuntos). Escolher vários produtos e depois **Conjuntos** na barra da seleção (ou o botão direito) faz
um conjunto com eles ou os adiciona a um; os detalhes de um produto listam os conjuntos dele, com **Adicionar** e **×**. No Hoard for Unity, **Import set** importa de uma vez os
produtos baixados de um conjunto (veja [Hoard for Unity](Como-usar-o-Hoard-for-Unity)).

### Versões anteriores

Quando uma atualização substitui um arquivo (o mesmo nome, conteúdo novo), o antigo é guardado: vai para `_Previous versions/<date and time>/`, ao lado dele, na pasta do
próprio produto (ou na subpasta em que o arquivo está, como em alguns produtos do Gumroad; esses também são listados). Os detalhes de um produto, em Downloads, as
listam em **Versões anteriores**, com quando cada uma foi substituída e **Restaurar**, que a põe de volta como o arquivo atual e guarda ali, por sua vez, a que ela substitui, então você
pode mudar de ideia. O Hoard guarda a última de cada arquivo, a não ser que você escolha outra coisa em [Configurações](Configurações) (**Versões anteriores**: nenhuma, ou as últimas 1, 2, 3
ou 5); as mais antigas são apagadas. Elas ficam fora de todo o resto: os arquivos que o Hoard verifica, Espaço em disco e o Hoard for Unity só veem os arquivos atuais. **Apagar arquivos
baixados** apaga também as versões anteriores de um produto, e **Mover para** as leva junto.

### Como procurar atualizações sem baixar

**Procurar atualizações** (em Downloads, em **Atualizações de assets**, à esquerda) lê as suas lojas como um download faria, mas não baixa nada. Lista cada coisa que você baixou e que tem
arquivos mais novos na loja: arquivos que o criador **adicionou** depois que você baixou, e arquivos que **mudou**. Eles aparecem na visão **Atualizações de assets** (com esse nome
separada de **Atualizações do Hoard**, que são versões novas do próprio Hoard), e com um selo **Atualizar** no quadro. Escolha **Atualizar todos** ali, ou abra um e
escolha **Atualizar** para baixar só ele. Os detalhes de cada item também têm **Procurar atualizações**, para verificar só ele. Na Biblioteca, um item com atualizações diz
**Atualização disponível**, com um link para ele em Downloads.

O que conta como mudado depende do que cada loja mostra: um arquivo, tamanho ou link de arquivo novo no Booth e no Gumroad, a soma de verificação do itch.io (ou então o nome, o tamanho e a data
que ele mostra). Um arquivo que você apagou do seu computador não conta como atualização; **Baixar novidades** o pega de novo. O Payhip não é verificado, porque o Hoard não baixa dele, nem o
Jinxxy, que o Hoard não acessa mais.

## Como continuar um download

Um download que para no meio deixa um arquivo `.part`, e o próximo download continua de onde ele terminou. O Hoard só acrescenta a ele a parte seguinte do arquivo, e só põe o arquivo no lugar
quando está completo, então um arquivo nunca é montado com duas versões: se o criador o mudou nesse meio-tempo, ele é baixado de novo desde o começo. Ao lado do arquivo `.part`, o Hoard
guarda o que a loja disse sobre o arquivo quando começou (o ETag, a data e o tamanho, em `.part-info`), e só continua quando a loja diz que ainda é o mesmo arquivo.

## A página Downloads

![A página Downloads, com as partes numeradas](https://hoard.furryup.link/img/docs/downloads-pt-BR.webp)

1. **Atualizações de assets**: aquilo de que as lojas têm uma versão mais nova.
2. **Espaço em disco**: o que ocupa mais espaço.
3. **Tipos de arquivo**: só produtos com um `.unitypackage`, por exemplo.
4. **Adicionar os seus** pacotes e pastas ao [Local](Seus-próprios-pacotes).
5. **Baixar novidades** pega tudo o que você ainda não baixou.

- **Buscar** procura em nomes, criadores, tags e nomes de arquivo, com os prefixos da Biblioteca (`type:zip` é um tipo de arquivo aqui: veja
  [Como encontrar as coisas](Sua-biblioteca#como-encontrar-as-coisas)). Filtre por loja, criador, tag ou **Tipos de arquivo**, e ordene por nome, criador, loja, **Adicionados recentemente** ou **Maiores
  primeiro**. A ordem que você escolhe também é a da Biblioteca, e o Hoard a lembra na próxima vez que abre; **Maiores primeiro** só existe aqui, então a Biblioteca ordena por nome
  enquanto isso.
- Abra um produto para ver os arquivos, os tamanhos e a pasta dele. **Abrir pasta** a abre no Explorador (ou no Finder), **Mostrar na pasta** mostra um arquivo ali, e **Copiar caminho** copia
  o lugar da pasta.
- Um arquivo que foi movido ou apagado depois de baixado aparece como faltando. **Verificar pastas** (no **Menu**) confere a pasta de novo, por exemplo depois que você mesmo a arrumou. Um
  produto com algo errado (arquivos faltando ou mudados, um download que não terminou, uma pasta do Local que sumiu) tem uma marca no quadro, e a visão **Problemas** (enquanto houver
  algum) os lista: veja [Algo errado com um produto](Sua-biblioteca#algo-errado-com-um-produto).

![Os detalhes de um produto baixado, com os arquivos dele](https://hoard.furryup.link/img/docs/downloads-details-pt-BR.webp)

1. **Abrir pasta** mostra os arquivos dele no seu computador.
2. **Fazer uma cópia editável**, para mudar qualquer coisa nele.
3. **Ver o conteúdo** de um pacote sem importá-lo.
4. **Procurar atualizações** só deste produto.
5. **Baixar mais dele...**: os arquivos que você deixou de fora.

## Ver o conteúdo

**Ver o conteúdo** (ao lado de cada `.unitypackage` e `.zip`) mostra o que ele tem sem importar nada, e não tira nada até você escolher **Extrair** (abaixo). Os arquivos de um
pacote do Unity são listados nas pastas deles (cada uma se abre quando você a escolhe), com os tamanhos e as imagens de prévia que o Unity guarda dentro do pacote; **Buscar nele** encontra um
arquivo onde quer que esteja. Um `.zip` lista os arquivos dele, e o que cada pacote do Unity dentro dele tem. Um trancado com senha diz isso (a página da loja costuma dar a senha), e um que não é
o que o nome diz, ou está danificado, também. O Hoard guarda o que leu (na pasta `cache` dele) dos 40 arquivos que você viu por dentro mais recentemente, então olhar de novo é imediato: até
64 MB de imagens de prévia por arquivo (depois disso, o resto mostra o tipo), e 512 MB no total.

![Ver o conteúdo, aberto em um pacote de texturas](https://hoard.furryup.link/img/docs/look-inside-pt-BR.webp)

1. Busque no pacote.
2. Marque os arquivos ou as pastas que quiser.
3. Extraia os que marcou.
4. Ou **Extrair tudo**.

### Imagens das imagens dele

Uma imagem de que o Unity não deixou prévia também tem uma: o Hoard a faz quando você chega até ela, a partir dos arquivos
`.png`, `.jpg`, `.gif`, `.webp`, `.bmp`, `.tga` e `.psd` de um pacote ou soltos em um `.zip`. Aperte qualquer imagem para vê-la maior. O Hoard guarda as cópias pequenas com o resto do que leu, e
deixa de fora uma imagem com mais de 48 MB ou 72 milhões de pixels.

### O que há em um prefab

**O que há nele**, ao lado de um `.prefab`, lista as partes como você as veria no Unity: cada coisa visível, onde ela está, o modelo
de que vem, os materiais dela com uma imagem de cada, e se ela começa **Oculta**. O Hoard descobre isso como o avatar faz, pelos prefabs dentro dele, pelos animators e pelas opções do VRCFury e
do Modular Avatar. Ele também diz o que o prefab usa e que não está no download, como o avatar para o qual uma roupa foi feita. Para vê-lo em 3D, o
[Hoard for Blender](Guia-completo-do-Hoard-for-Blender#prefabs) o importa.

### Código nele

![Um pacote com código, em Ver o conteúdo](https://hoard.furryup.link/img/docs/look-inside-code-pt-BR.webp)

1. **Só código** mostra apenas esses arquivos.
2. O que o arquivo é: código de Editor roda dentro do próprio Unity.

O Unity compila e carrega os scripts de um pacote (`.cs`, e `.js` antigos) e as DLLs e outros plugins (`.dll`, `.so`, `.dylib`, `.bundle`)
assim que são importados, então Ver o conteúdo diz que código um pacote tem, acima dos arquivos: quantos de cada, quantos rodam no editor (em uma pasta `Editor`, em uma definição de assembly só
do editor, ou um plugin cujas configurações de importação o carregam ali), quais são de uma ferramenta que o Hoard conhece pelos GUIDs (lilToon, Poiyomi Toon, Modular Avatar, VRCFury, NDMF,
Avatar Optimizer, o SDK do VRChat), para que o resto se destaque, e para onde o resto vai. Cada um é marcado na lista (**Script** ou **DLL**, e **Editor**), e **Só código** lista só eles. Um
pacote sem nenhum diz "Nenhum script ou DLL". Em um `.zip`, o mesmo para cada pacote dentro dele, e para scripts e DLLs soltos nele. Um arquivo com código tem uma marca **Código** nos detalhes do
produto, que diz o que é quando você aponta para ela, depois que o Hoard o lê em segundo plano (como faz com aquilo de que ele precisa). É uma informação, não um veredito: o Hoard não julga se um
pacote é seguro, e não envia nada a lugar nenhum para ser conferido. A maior parte do código é o que um produto precisa (o do lilToon, o do Modular Avatar); vale saber o que há ali antes de
importar, de qualquer criador.

### Como tirar arquivos

![Dois arquivos marcados em Ver o conteúdo, prontos para sair](https://hoard.furryup.link/img/docs/look-inside-extract-pt-BR.webp)

1. Marque os arquivos ou pastas que você quer.
2. Tire os que você marcou.

**Extrair** (em **Ver o conteúdo**) tira arquivos de dentro. Marque os arquivos e as pastas que quiser (uma pasta traz tudo o que há nela, e buscar deixa você marcar o que
encontra), depois **Extrair os N arquivos escolhidos**, ou **Extrair tudo**. O Hoard os escreve em uma pasta nova com o nome do produto e do pacote, em **Extracted**, na sua pasta de cópias
editáveis (**Hoard Edits**, ao lado da pasta de downloads, ou a que `edits_root` diz), e a abre. Os arquivos de um pacote do Unity vão para onde os caminhos deles dizem (`Assets/...`); marque **Com
os arquivos .meta do Unity** para ter o `.meta` de cada um ao lado, o de uma pasta também, com o nome que o Unity procura mesmo quando um arquivo foi renomeado para " (2)" porque o nome já existia. Um material (`.mat`) traz as imagens que usa, onde quer que estejam no pacote, a não ser que você desmarque **Com as imagens que os materiais deles usam** (6.0 beta 10); ao lado, o Hoard
diz quantos arquivos a mais isso dá, e se alguns deles não estão no download. Os arquivos de um zip vão para onde os nomes deles dizem, e os de um pacote do Unity em um zip vão para uma pasta com o nome
daquele pacote, onde ele está no zip, então dois com o mesmo nome ficam separados. Nada é escrito fora dessa pasta, digam o que disserem os caminhos de um pacote, nada que já está lá é
sobrescrito, um nome que nenhum sistema permite é trocado por um que funciona, e os arquivos recebem as permissões de qualquer arquivo novo. O Hoard confere antes se há espaço, e para se o disco
encher. Um arquivo que ele não consegue escrever (um caminho longo demais para o seu sistema, ou um arquivo com o mesmo nome onde deveria ir uma pasta), um que um zip tranca com senha e um cujo caminho
leva para fora da pasta ficam de fora, e o Hoard diz quais e por quê; o resto ainda sai.

## Do que ele precisa

![Do que precisa, nos detalhes de um produto: lilToon, Modular Avatar, o VRChat SDK e o avatar para o qual foi feito, cada um com um jeito de conseguir](https://hoard.furryup.link/img/docs/what-it-needs-pt-BR.webp)

**Do que precisa** (nos detalhes de um produto) lista o que os pacotes dele usam e que não está neles: ferramentas como lilToon, Poiyomi Toon (com a versão em que os materiais foram
feitos), Modular Avatar, VRCFury, NDMF, Avatar Optimizer e o SDK do VRChat, cada uma com **Pegar** (o próprio site dela); e se ele também usa arquivos de outros produtos (muitas vezes um avatar base ou
um shader pago). O Hoard descobre isso lendo cada pacote uma vez, em segundo plano, quando nada mais está em andamento, e de novo só quando ele muda: o Unity dá um ID a tudo o que um asset usa, então
os IDs que os materiais e prefabs de um pacote citam, menos os dele próprio, são o que ele precisa de outro lugar. O Hoard conhece os IDs das ferramentas pelos lançamentos publicados por elas mesmas. O Hoard for Unity usa a mesma lista para avisar você antes de importar.

## Como verificar seus downloads

Quando você escolhe **Verificar agora**, e na verificação de rotina se você a ligou em Configurações, o Hoard confere se os seus downloads estão como ele os baixou: cada arquivo no lugar, com o tamanho
que tinha ao ser baixado, e sem mudanças desde então. A primeira verificação lê cada arquivo inteiro e guarda a impressão digital dele (SHA-256) nos registros do Hoard; as seguintes só leem um arquivo
de novo se o tamanho ou a data de modificação mudou, então são rápidas. Um arquivo baixado depois da última verificação só é lido na próxima: ele foi conferido ao chegar. Ela também confere o lacre dos
registros do próprio Hoard.

![O que a verificação encontrou: dois arquivos mudados e um faltando](https://hoard.furryup.link/img/docs/downloads-checking-pt-BR.webp)

1. **Baixar de novo** traz de volta o arquivo da loja.
2. **Manter como está**, se foi você que mudou.
3. **Esquecer**, se você não quer mais o arquivo que falta.

A barra lateral de Downloads diz quando foi a última verificação e o que ela encontrou, com **Verificar agora**. Quando encontra arquivos mudados ou faltando, **Ver o que encontrou** os lista por
produto, cada um com o que você pode fazer:

- **Baixar de novo** o pega como a loja o tem. Um arquivo mudado vai antes para a pasta `_Previous versions` do produto, então nada seu se perde. Vários de uma vez vão em uma tarefa só.
- **Manter como está** (um arquivo mudado): pode ser uma edição sua. O Hoard tira a impressão digital dele de novo, então ele passa a estar certo dali em diante.
- **Esquecer** (um arquivo faltando): o Hoard deixa de esperar por ele, e o deixa fora dos downloads daquele produto dali em diante, então uma sincronização não o traz de volta. Marque-o de novo quando o
  Hoard perguntar quais arquivos salvar, para tê-lo de volta.
- **Mostrar na pasta** (um arquivo mudado) abre a pasta dele.

Produtos que você removeu não são verificados: os arquivos deles são seus para guardar ou apagar. **Manter todas as mudanças** e **Baixar todos de novo** fazem o mesmo com todos eles. A verificação é uma
tarefa como uma sincronização, então Tarefas também a lista, com o registro dela. Um arquivo que mudou pode ser uma edição sua; veja na próxima seção como editar com segurança.

## Espaço em disco

**Espaço em disco** (ao lado de Downloads, Atualizações e o resto) lista cada download, do maior ao menor, com quanto ocupa, e quanto todos ocupam juntos. Você também pode ordenar de outro
jeito ali. Essa ordem é só de Espaço em disco: a que você escolheu para o resto de Downloads fica como estava.

![O espaço em disco num resumo: o que ocupa espaço, o que está livre na unidade e o que dá para liberar](https://hoard.furryup.link/img/docs/downloads-disk-space-pt-BR.webp)

**Resumo**, acima dos downloads, conta os mesmos downloads de quatro jeitos. Os totais dele são os dos downloads abaixo.

- **O que ocupa espaço:** os maiores tipos de arquivo, lojas ou criadores, em barras, do maior ao menor. Escolha qual com as abas acima do gráfico (ou com as setas, quando uma está em foco). Pacotes do
  Unity, modelos 3D, imagens em camadas e o resto são os tipos que a escolha de arquivos usa. Depois do oitavo, o resto é somado embaixo do gráfico.
- **Unidades:** cada unidade em que há uma pasta da biblioteca, com o que os downloads do Hoard ocupam nela, o que todo o resto ocupa e o que está livre. Duas pastas da biblioteca em uma unidade são uma
  unidade só aqui. Uma pasta da biblioteca cuja unidade não está conectada diz isso.
- **O que dá para liberar:** cada opção com o espaço que liberaria e **Mostrar**, que mostra abaixo só aqueles downloads (como fazem as escolhas embaixo da barra):
  - o mesmo arquivo guardado duas vezes;
  - produtos de mais de uma loja, se você ficasse com a maior cópia de cada;
  - downloads que não estão em nenhum projeto do Unity;
  - produtos arquivados.
- **Como cresceu:** o que os downloads daqui ocupam agora, por quando o Hoard viu cada um pela primeira vez. O que você apagou não conta. Um download de antes de o Hoard anotar a data fica de fora, e o
  gráfico diz quantos são.

Todo gráfico tem **Os números** embaixo, os valores dele em uma tabela. **Ocultar** recolhe tudo, e o Hoard lembra disso na próxima vez.

Jeitos de filtrar os downloads:

- **Mesmo arquivo guardado duas vezes:** arquivos de 1 MB ou mais que você tem mais de uma vez: em dois produtos (um pacote e o produto também vendido sozinho, o mesmo pacote comprado em duas lojas) ou em duas
  pastas da biblioteca. Ele diz quanto você liberaria ficando com um de cada. Abra um produto para ver quais arquivos dele estão em outro lugar, e onde. Isso usa as impressões digitais que
  [Como verificar seus downloads](#como-verificar-seus-downloads) guarda, então não lê nada: um arquivo de que a verificação ainda não tirou a impressão digital, ou que mudou depois, não é comparado, e a página
  diz quantos são, com **Verificar agora**.
- **De mais de uma loja**: produtos que você tem de várias lojas, cada um baixado (cópias de um produto, como o Hoard as agrupa: o mesmo nome do mesmo criador, ou a mesma imagem). Escolha a cópia
  de qual loja cada um mantém, um por um ou todos de uma vez (**Manter a cópia do**, com uma loja, **Em todos**), depois **Remover**: as outras cópias saem da sua biblioteca, para que uma sincronização
  não as baixe de novo, e os arquivos baixados delas são apagados (qualquer coisa sua nas pastas delas fica). **Restaurar**, em **Removidos**, na [Biblioteca](Sua-biblioteca), traz uma de volta, para ser baixada
  de novo. Nada é removido até você escolher e confirmar. Uma cópia é removida pela chave do produto (a loja e o nome dela sem versões nem etiquetas, como as tags usam), então uma que tem a mesma chave da
  cópia que você mantém, ou de outro dos seus produtos ("Hair Pack 1" e "Hair Pack 2" do Booth), não é oferecida para remover: isso levaria o outro junto.
- **Em nenhum projeto do Unity:** downloads que nenhum dos seus projetos usa, como o Hoard for Unity informa (veja [Projetos](Como-usar-o-Hoard-for-Unity#os-projetos-no-hoard)).
- **Arquivado**: downloads do que você arquivou na Biblioteca. Os arquivos deles ainda estão no disco.

Escolha vários (marque as caixas, use Ctrl ou Shift com o clique, ou **Selecionar** em uma tela de toque) e depois use a barra da seleção ou o botão direito: **Tags**, **Conjuntos**, **Projetos** (colocá-los
em um projeto do Unity, ou começar um novo com eles: veja [Projetos](Projetos#de-qualquer-lugar-da-sua-biblioteca)), **Mover** (para outra pasta da biblioteca) e, em **Mais**, **Arquivar** (como na Biblioteca; os
arquivos ficam) ou **Apagar arquivos baixados** (depois de você confirmar; qualquer coisa sua nas pastas deles fica, e o que está na sua biblioteca pode ser baixado de novo). Para os seus, no Local, há também
**Remover do Local** ali: veja [Seus próprios pacotes](Seus-próprios-pacotes). Isso funciona em todas as visões, não só nesta. Suas próprias pastas listadas no Local onde estão não são contadas: não cabe ao
Hoard liberá-las.

## Como mudar um download: faça uma cópia editável

O Hoard mantém a pasta de downloads como as lojas a enviaram: uma sincronização substitui um arquivo que foi mudado ali, então edições feitas nela se perdem. Para mudar uma textura ou qualquer outra coisa,
abra o produto e escolha **Fazer uma cópia editável**. O Hoard copia os arquivos dele para uma pasta própria, em **Hoard Edits**, ao lado da pasta de downloads (ou na pasta que `edits_root` diz no
`config.json`). A cópia é adicionada ao **Local**, listada onde está, como "<name> (editable copy)", e os detalhes dela se abrem ali; antes, o Hoard abria a pasta. Um leia-me ali diz o que ela é.

![O que o Hoard diz antes de fazer uma cópia editável](https://hoard.furryup.link/img/docs/downloads-editable-copy-pt-BR.webp)

- O Hoard nunca verifica, atualiza ou substitui a cópia, e cada cópia é uma pasta nova (`Rusk (2)` ao lado de uma anterior), então as suas edições continuam suas.
- Só são copiados arquivos que ainda são iguais ao que o Hoard baixou. Um que foi mudado ou substituído depois fica de fora, e o leia-me o cita, para que um arquivo que outra pessoa mudou não seja passado
  adiante como o da loja.
- O que você acrescentar à cópia depois (uma textura de um site, uma ferramenta que alguém mandou) não foi conferido pelo Hoard. Tenha com isso o mesmo cuidado que com qualquer download.

## Payhip

O Hoard não baixa do Payhip: a verificação dele contra navegadores automatizados deixava isso instável. As suas compras do Payhip estão na Biblioteca, cada uma com **Abrir no Payhip**, onde você baixa os
arquivos. **Sincronizar** e os botões de baixar deixam o Payhip de fora. O que versões anteriores do Hoard baixaram do Payhip fica na pasta `Payhip`, e nesta página. Veja [Lojas](Lojas#payhip).

## itch.io

Os arquivos do itch.io vão para a pasta `Itch`. Builds de jogos (arquivos marcados para Windows, macOS, Linux ou Android) são pulados, a não ser que você desligue **Pular builds de jogos** em
[Configurações](Configurações), e arquivos guardados em outros sites também; os dois são listados no resumo. Veja [Lojas](Lojas#itchio).
