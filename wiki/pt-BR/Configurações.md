<!-- Translated from Settings (English bb3af87fd3a8). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Settings">English</a> · <a href="設定">日本語</a> · <a href="설정">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

As escolhas do dia a dia estão em **Configurações** (no **Menu**, no alto à direita; ou busque uma com `settings:`). Algumas mais raras só existem no `config.json`.

Configurações é uma página própria, a janela inteira abaixo da barra, como [Projetos](Projetos). As configurações ficam em
cartões, cada um com uma linha que diz para que serve: **Pastas**, **Lojas**, **Como o Hoard baixa**, **Notificações**, **Visual e
uso**, **Recursos**, **O próprio Hoard** e **Ajuda**. Eles são listados ao lado, para ir direto a um, ou no alto em uma janela estreita. **Buscar
configuração**, acima da lista, mostra só as que têm as palavras que você digita: no nome, no que dizem ou no nome das caixas (maiúsculas ou
minúsculas). **×** ou Esc a fecha. Cada mudança é **salva na hora**: uma caixa ou uma lista imediatamente, uma pasta ou as lojas do Payhip
quando você sai do campo. A barra do título diz **Salvo**.

![A página Configurações](https://hoard.furryup.link/img/docs/settings-pt-BR.webp)

1. Busque uma configuração por uma palavra.
2. As partes dela: escolha uma para ir até lá.
3. Onde os seus downloads são salvos.

Enquanto o Hoard está recarregando ou baixando, a pasta de downloads, o navegador, as lojas e as lojas do Payhip não podem mudar (a tarefa está usando tudo isso): uma mudança em um deles é desfeita, e você pode fazê-la de novo quando a tarefa terminar. Todo o resto muda na hora.

## Pastas

![Pastas, em Configurações](https://hoard.furryup.link/img/docs/settings-folders-pt-BR.webp)

1. A sua pasta de downloads.
2. **Adicionar uma pasta…** em outra unidade.

- **Pasta de downloads:** onde os arquivos baixados são salvos. Uma pasta `Hoard` nos seus Documentos, a não ser que você escolha outra: **Procurar…**
  abre o seletor de pastas do seu sistema (na janela do próprio Hoard), ou digite o caminho. **Padrão** volta à original. Mudar a pasta não move os arquivos
  que você já baixou, então mova-os você mesmo se quiser que fiquem no lugar novo.
- **Pastas da biblioteca:** a sua pasta de downloads e as pastas em outras unidades (um disco externo, por exemplo) que o Hoard lê como parte da sua
  biblioteca, cada uma com quantos downloads tem e o espaço livre na unidade dela (ou o aviso de que a unidade não está conectada), e **Abrir**. **Adicionar
  uma pasta…** escolhe uma e a adiciona (na janela do Hoard), ou digite um caminho e escolha **Adicionar**. **Remover** só faz o Hoard parar de ler uma pasta: os
  arquivos ficam. Cada pasta ganha uma aba em Downloads. Veja [Seus downloads](Seus-downloads#pastas-da-biblioteca-em-outras-unidades).
- **Pastas do Hoard:** todas as pastas que o Hoard usa, para que serve cada uma e onde fica, cada uma com **Abrir**: a pasta de downloads e as pastas da
  biblioteca, as cópias editáveis (e o que Ver o conteúdo extrai), a pasta do próprio Hoard (as suas configurações, a lista da biblioteca, as tags e os
  conjuntos), logs, backups, relatórios de suporte, logins das lojas (os perfis de navegador do próprio Hoard: nunca compartilhe o que há ali), e as dos Projetos (a
  pasta do Creator Companion, onde são criados os projetos novos, e os backups de projetos). Uma que ainda não existe diz isso; as do próprio Hoard são criadas quando
  você as abre. Veja [Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas).
- **Mudar...**, ao lado de cada uma, a coloca em outro lugar (digitado, ou com **Procurar…**), ou **Voltar para onde estava no começo**. O Hoard diz o que vai fazer
  antes de qualquer mudança:
  - **Pasta de downloads:** os downloads novos vão para a pasta nova; a antiga continua como uma pasta da biblioteca, então tudo nela ainda é encontrado. Nada é copiado.
  - **Cópias editáveis, Backups, Relatórios de suporte:** o Hoard usa a pasta nova dali em diante, e também move o que está lá se você marcar isso (como uma tarefa).
  - **A pasta do próprio Hoard, Logs, Logins das lojas:** elas estão em uso enquanto o Hoard roda, então são movidas na próxima vez que ele abrir: encerre o Hoard e abra-o de
    novo. O Hoard as copia, confere se cada arquivo chegou e depois apaga a cópia antiga; se não conseguir, deixa-as onde estavam e diz isso aqui. Nunca para uma unidade de rede, e os
    logins das lojas só dentro da sua própria pasta de usuário, onde só você pode lê-los.
  - **A pasta do Creator Companion:** nunca é movida (é do Creator Companion e do ALCOM), só passa a apontar para outra pasta do Creator Companion.
  - **Projetos novos, Backups de projetos:** o mesmo que **Unity e pastas**, em Projetos.
  Uma unidade de rede é recusada para a pasta do próprio Hoard, os logs e os logins dele, e gera um aviso para as outras.

### A pasta de sincronização do Local

**Pasta de sincronização do Local**: uma pasta neste computador cujo conteúdo é adicionado ao Local sozinho, cada coisa como um quadro próprio: uma pasta dentro dela é listada onde
está, um arquivo dentro dela é copiado. **Criar uma…** explica como funciona e pode criar uma, como **Criar uma pasta de sincronização**, no Local. Um arquivo com mais de 800 MB, ou uma pasta ou um
arquivo compactado (como um .zip ou um .unitypackage) com mais de 8 GB, não é adicionado (antes, 100 MB e 1 GB); o que não foi, e por quê, aparece aqui. Um arquivo com mais de 100 MB é copiado em
uma tarefa própria, mostrada em Tarefas, e algo que ainda está sendo copiado para a pasta espera até terminar. Ela fica desligada até você escolher uma, e uma unidade de rede ou um NAS não pode ser.
O Hoard a olha quando abre e a cada dois minutos, mais ou menos, lendo só o que é novo, e na hora quando você escolhe **Recarregar pasta de sincronização**, no Local.
Algo tirado dela é marcado **Não está mais na pasta de sincronização**, e continua no Local (com as tags e os lugares em conjuntos) até você escolher **Remover do Local**. Veja
[Seus próprios pacotes](Seus-próprios-pacotes).
- **Mostrar no Explorador de Arquivos** (Windows, ligado a não ser que você desligue): o ícone do Hoard na pasta de sincronização, e o Hoard no menu do botão direito do Explorador de Arquivos.
  **Adicionar ao Hoard**, em qualquer arquivo ou pasta, copia um arquivo para a pasta de sincronização (nunca por cima de um que já está lá) ou lista uma pasta no Local onde ela está; na pasta de
  sincronização, **Sincronizar com o Hoard agora** e **Abrir no Hoard** também estão ali. No Windows 11, ficam em **Mostrar mais opções**. Desinstalar o Hoard os retira.
- **Mostrar no Finder** (em um Mac) ou **Mostrar no seu gerenciador de arquivos** (Linux: GNOME Files, Dolphin, Nemo): o mesmo, com as opções do Hoard como Ações Rápidas no Finder, em
  **Scripts** no GNOME Files, e com as opções do próprio gerenciador no Dolphin e no Nemo. No Flatpak, só o Dolphin mostra o ícone da pasta. Depois que o Hoard é desinstalado, as opções dele se retiram
  sozinhas na próxima vez que você escolhe uma.

## Lojas

![Quais lojas o Hoard lê, em Configurações](https://hoard.furryup.link/img/docs/settings-stores-pt-BR.webp)

- **Lojas:** quais lojas o Hoard mostra e lê, com algumas opções:
  - Booth: **Incluir presentes** e **Incluir downloads gratuitos**.
  - Gumroad: **Incluir compras arquivadas**.
  - itch.io: **Pular builds de jogos** (ligado a não ser que você desligue): arquivos que o criador marcou como um programa para Windows, macOS, Linux ou Android não são baixados. Veja [Lojas](Lojas#itchio).
- **Lojas do Payhip:** as lojas em que você comprou no Payhip, uma por linha, como `myshop.store` ou `payhip.com/ShopName`. Importar a página salva de uma loja a adiciona para você. O Hoard lista o que você comprou
  ali, e você mesmo baixa do Payhip. Veja [Lojas](Lojas#payhip).
- **Tags das lojas:** **Ler as tags que os criadores dão aos produtos** (ligado a não ser que você desligue): no Booth e no itch.io, as páginas públicas de alguns produtos cada vez que uma loja é lida. Veja
  [Suas tags](Suas-tags).
- **Navegador para entrar nas lojas:** **Automático** (o Microsoft Edge no Windows, o navegador do próprio Hoard nos outros), **Microsoft Edge**, **Google Chrome**, **Brave**, **Vivaldi**, **Opera** ou **Opera GX** (cada um oferecido onde está instalado), **Outro navegador Chromium…**, ou **Navegador próprio do Hoard**. Outro navegador Chromium é um que você escolhe pelo programa
  (**Procurar…**, ou digite o caminho): o `.exe` dele no Windows, o `.app` no Mac, como o Arc ou o Thorium. Ele precisa ser feito com o Chromium, porque o Hoard o controla como controla o Edge e o Chrome: o Firefox e o Safari não servem. Seja qual for, ele mantém os próprios logins, separados do navegador em que você navega (mesmo que seja o mesmo). Uma loja em que você já entrou fica com o
  navegador com que você entrou, porque um navegador nem sempre pode usar os logins de outro: o Hoard lê aquela loja e sai dela com aquele navegador enquanto ele estiver instalado. Entrar na loja de novo a passa para o navegador que você escolheu: o Hoard sai com o antigo antes, para o novo começar do zero. O Vivaldi lê as suas lojas como a janela simples do Chromium (aberta com
  `--disable-vivaldi`), porque a interface dele não abre quando o Hoard o controla; para entrar, ele é o Vivaldi que você conhece. O assistente de configuração também oferece os do seu computador.

## Como o Hoard baixa

![Como o Hoard baixa, em Configurações](https://hoard.furryup.link/img/docs/settings-downloading-pt-BR.webp)

- **Sem internet:** **Salvar as imagens dos produtos, para a biblioteca funcionar sem internet**.
- **Perguntar quais arquivos salvar antes de baixar um produto** (ligado a não ser que você desligue): **Baixar**, nos detalhes de um item, **Atualizar** e **Baixar mais dele...** perguntam antes **Quais arquivos
  você quer salvar?**. Veja [Seus downloads](Seus-downloads#quais-arquivos-salvar).
- **Arquivos para deixar de fora**: arquivos que ficam fora de todo download, de todas as lojas ou de uma: um tipo de arquivo (**Pacotes do Unity**, **Arquivos compactados**, **Imagens em camadas**, como PSDs,
  **Imagens e texturas**, **Arquivos do Blender**, **Projetos do Substance Painter**, **Projetos do PawPaint**, **Modelos 3D**, **Som**, **Vídeo** ou **Documentos**), ou arquivos cujos nomes têm palavras que você escolhe
  (como `quest, android`). Sincronizar, Baixar novidades e a verificação de rotina seguem isso; um arquivo que você marca na lista de Baixar novidades, ou quando o Hoard pergunta quais salvar, é baixado mesmo assim. Veja
  [Seus downloads](Seus-downloads#quais-arquivos-salvar).
- **Novidades na sua biblioteca:** por quanto tempo algo que apareceu na sua biblioteca depois de uma recarga mantém o selo **Novo**: um dia, 3 dias, uma semana (a não ser que você escolha outra coisa), 2 semanas ou um mês, ou
  nunca. Veja [Sua biblioteca](Sua-biblioteca#como-encontrar-as-coisas).
- **Downloads que falharam:** o download de um arquivo que falha (uma conexão que caiu, um servidor ocupado) é tentado de novo depois de uma espera curta: duas vezes, a não ser que você escolha outra coisa, uma, 3 vezes, ou nenhuma. Se
  a loja diz que o arquivo não está lá, ou não é seu, não há nova tentativa.
- **Versões anteriores**: quantas cópias antigas de um arquivo guardar quando uma atualização o substitui: a última, a não ser que você escolha outra coisa, nenhuma, ou as últimas 2, 3 ou 5. Veja
  [Seus downloads](Seus-downloads#versões-anteriores).
- **Verificação de rotina:** **Desligado** (só quando você pede), a não ser que você escolha a cada 6 horas, a cada 12 horas, uma vez por dia, uma vez por semana ou uma vez por mês, enquanto o Hoard está aberto. Ela lê as suas lojas (não o
  Payhip), confere os seus downloads e procura atualizações, e depois pergunta o que baixar do que encontrou. Ela substitui **Sync automatically** e **Check your downloads**, das versões antigas: uma sincronização que você tinha ligado mantém a frequência. Veja
  [Seus downloads](Seus-downloads#como-baixar).

## Notificações

### Neste dispositivo

![Notificações neste dispositivo, em Configurações](https://hoard.furryup.link/img/docs/settings-notifications-pt-BR.webp)

**Notificações neste dispositivo:** enquanto o aplicativo do Hoard está aberto, o próprio sistema pode mostrar as notícias, sem nenhum endereço do Apprise: marque cada tipo que quiser (os mesmos do Apprise, abaixo). Produtos novos e atualizações que a
verificação de rotina encontra já vêm marcados, como era **Tell me when it finds something to download**. Cada uma diz no título o que aconteceu: "Galaxy Fit dropped to $20.13", com "Was $20.15 USD. Down $0.02 (0.10%)." embaixo, ou "Download
partly done", com o que terminou e o que fazer depois. Elas aparecem no idioma do Hoard, e as configurações de notificações do seu sistema (horário de silêncio, tela de bloqueio) continuam valendo. **Mostrar um exemplo de queda de preço** e **Mostrar um exemplo de
download em parte** mostram uma agora. Se as notificações estiverem desligadas no Windows, nenhuma aparece, de nenhum aplicativo: o Hoard diz isso aqui, com **Abrir as configurações do Windows** para ligá-las. **Só quantidades** diz apenas quantos, aqui e pelo Apprise: sem
nomes de produtos, preços, links ou imagens, para uma tela de bloqueio ou um canal que outras pessoas leem. Em um navegador, as notificações do sistema vêm do aplicativo do Hoard.

### Pelo Apprise

**Notificações pelo Apprise**: envie as notícias que você escolher para o Discord, o Telegram, o ntfy, o e-mail e [muitos outros](https://appriseit.com/services/), pelo Apprise. **Adicionar um endereço**: escolha o serviço (Discord, Telegram, ntfy, e-mail,
Pushover, Slack, Matrix, Gotify ou um webhook), preencha com o que ele fornece e escolha **Adicionar**. Cada serviço tem um link para a página dele na documentação do Apprise. Já tem endereços? **Ou cole endereços**, um por linha, e **Adicionar estes**. Cada endereço leva o token do
serviço, então o Hoard os guarda como guarda chaves de API (veja [Segurança e privacidade](Segurança-e-privacidade)), nunca no config.json.
Configurações lista cada endereço separado, pelo serviço e pelo que o distingue (o número de um webhook do Discord, um tópico do ntfy, um endereço de e-mail), nunca o token: **Enviar um teste** para conferir se chega, **Mudar...** para pôr um endereço novo no lugar, ou
**Remover**. **Enviar um teste a todos** e **Esquecer todos** fazem isso com todos de uma vez. Depois marque o que enviar: produtos novos e atualizações que a verificação de rotina encontra, produtos das suas listas de desejos que ficaram mais baratos, tarefas que terminam ou falham, a
verificação de rotina quando termina, e outras notícias (uma versão nova do Hoard, arquivos que a verificação dos seus downloads encontrou mudados ou faltando). Nada é enviado se você não marcar. O que é enviado diz quantos, nunca o nome de um produto da sua biblioteca.
As mensagens ficam boas de ler onde chegam: no Discord, um cartão no dourado do Hoard, com o nome e o ícone dele e um link; em serviços que mostram formatação, negrito e links; nos outros, texto simples. Produtos das suas listas de desejos que ficaram mais baratos são
citados pelo nome, cada um com o preço antigo riscado, o novo e um link para a página dele na loja (os cinco primeiros, e depois quantos mais), com a imagem do primeiro onde o serviço mostra imagens (no Discord, dentro do cartão). Uma versão nova do Hoard leva à página de versões
dele. Uma tarefa terminada diz quantos: produtos adicionados ao Local e quantos já estavam lá, listas de desejos lidas e produtos mais baratos, arquivos movidos ou apagados, e assim por diante.
O título de cada mensagem diz o que aconteceu: o preço novo de um produto ("Galaxy Fit dropped to $20.13"), ou uma tarefa e como ela terminou ("Download partly done"), nunca só "uma tarefa terminou". No Discord, produtos que ficaram mais baratos vêm em um cartão cada: o nome com link para a página
dele na loja, o preço antigo riscado, o novo, quanto a menos ("↓ Down $0.02 (0.10%)") e a imagem dele, grande, embaixo; o ícone do Hoard é o de quem envia. Um serviço que só mostra texto recebe o mesmo em palavras, e um webhook em JSON, formulário ou XML também recebe o tipo da notícia e as contagens em
campos próprios. **Enviar um exemplo de queda de preço** e **Enviar um exemplo de download em parte** enviam um a todos os endereços.
O [assistente de configuração](Primeiros-passos) também tem um passo para isso.

### Quando as notícias chegam

![Quando as notícias chegam, em Configurações](https://hoard.furryup.link/img/docs/settings-news-pt-BR.webp)

Cada lugar para onde o Hoard envia as notícias, este dispositivo e cada endereço do Apprise, as recebe **Na hora**, **No resumo diário** (uma mensagem por dia com tudo desde a última, na hora que você escolher: 09:00 no começo, pelo relógio deste computador; um resumo cuja
hora passou com o Hoard fechado chega logo depois que ele abre), ou fica **Desligado**. Enquanto um usa o resumo, Configurações diz quantas notificações estão esperando por ele, e **Enviar agora** o envia. Embaixo, escolha quais quedas de preço das suas listas de desejos são notícia: **Qualquer queda**, **Quedas
de pelo menos** uma porcentagem que você escolhe (10% no começo), ou **Só produtos que chegam ao preço-alvo que defini**. Defina o preço-alvo de um produto com **Alvo**, no quadro dele em uma lista de desejos (veja [Conjuntos](Conjuntos)): um produto que chega a ele, vindo de um preço maior, é sempre notícia, e a
mensagem diz isso.

## Visual e uso

![Aparência, em Configurações: o idioma, claro ou escuro, o tema e o estilo](https://hoard.furryup.link/img/docs/settings-look-pt-BR.webp)

- **Idioma**: **Igual ao do meu computador**, **English** (inglês), **日本語** (japonês), **한국어** (coreano) ou **Português (Brasil)** (desde a 6.0). Igual ao do meu computador usa o primeiro destes que o seu sistema ou navegador pede, e inglês se não pedir nenhum. A página é recarregada no idioma que
  você escolhe. Os nomes dos seus produtos, criadores, tags e arquivos nunca são traduzidos. O log das tarefas e o Hoard for Unity estão em inglês. O site está nos quatro idiomas, na lista que o botão da barra dele abre. O japonês, o coreano e o português foram feitos com ajuda de IA, então alguma frase pode soar estranha:
  [conte para nós](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml) quando algo parecer errado.
- **Igual ao do meu computador**, **Claro** ou **Escuro**: o Hoard segue o modo claro ou escuro do seu computador, ou fica no que você escolher.

### Estilo

**Estilo**: como o Hoard organiza tudo, à parte das cores. **Padrão** tem quadros com uma imagem de cada produto, e a cor da loja embaixo. **Tesouro** mostra imagens maiores, cada uma em uma moldura na cor da loja, com o nome dela, com botões e abas redondos, e os detalhes de um produto com a imagem grande e uma linha do que ele é.
**Bancada** transforma a Biblioteca, os Downloads e os conjuntos em listas compactas (uma imagem pequena, o nome e o criador, a loja, se está baixado ou o que há nele, e quando chegou), na fonte do seu próprio computador, com cantos retos e barras, painéis e tabelas mais baixos: mais coisas de uma vez. Um estilo aparece assim que você o escolhe,
nas duas páginas, e fica com as suas outras configurações, então continua quando o Hoard abre de novo ou é atualizado (e em um backup). Todos os temas, o claro e o escuro e as opções de **Acessibilidade** funcionam com os três. O Hoard for Unity e a página dos conjuntos compartilhados mantêm o próprio visual.

### Temas

**Um tema**, cada um em uma versão clara e uma escura. Configurações os mostra em abas, cada tema um cartão com uma imagem pequena do Hoard nas cores dele, no modo que você vai ver, e a aba dele marcada com um ponto enquanto ele é o seu:
- **Clássicos**: **Hoard** (a caverna e o ouro dela), **Meia-Noite e Papel** (preto de verdade, para telas OLED, e branco) e **Alto contraste**.
- **Natureza**: **Fogo de Dragão**, **Caverna de Gelo**, **Geodo**, **Ruínas com Musgo** e **Sakura**.
- **Neon**: **Synthwave**, **Circuito Neon** (amarelo elétrico no preto, com linhas ciano; papel amarelo de dia) e **Linha Vermelha** (letras e linhas vermelhas em um preto azulado, com ciano no que você pode apertar; de dia, vermelho-escuro em um cinza-azulado claro, com azul). Circuito Neon e Linha Vermelha
  também têm formas próprias: cantos cortados, as abas do alto em maiúsculas e as linhas leves de uma tela, a não ser que **Brilho colorido atrás da página** esteja desligado.
- **Opostos** (6.0): **Catacumba** (gótico: cinzas frios, linhas pretas que escorrem como delineador, caveiras nas marcas, lápides na chuva e uma mascote que está sentindo tudo isso) e **Patinhas e Laços** (rosa no rosa, com renda embaixo da barra, patinhas nas marcas, orelhas nas imagens, um gato e um cachorro no rodapé e uma
  mascote com orelhas e um laço). O que é desenhado não recebe cliques, fica longe das palavras e some quando o seu computador pede mais contraste; o desenho leve atrás da página também some com **Brilho colorido atrás da página** desligado.
- **De época**: **Hoard de Primavera** (folhas novas e narcisos), **Hoard de Verão** (um mar azul-escuro embaixo de um sol coral), **Hoard de Outono** (folhas secas; em outubro, ele vira o **Hoard Assombrado** para o Halloween, laranja-abóbora em um roxo de fim de tarde) e **Hoard de Inverno** (neve e céus de noite, com
  vermelho de azevinho).

Em um tema cuja cor de destaque é parecida com a de uma loja, a cor daquela loja muda um pouco, para as duas não serem confundidas. **Cores das lojas** (abaixo) continua valendo em todos os temas.

### Segredos da estação

**Segredos de época**: com um dos temas das estações, enquanto o Hoard está em segundo plano, a página dele vai juntando coisas nas bordas: flores e pétalas (primavera), o calor do sol e areia (verão), folhas secas (outono), poeira e teias (assombrado, em outubro) ou neve e gelo (inverno). Mexa o mouse para limpar, ou troque
de aba para limpar de uma vez. Isso fica nas bordas e nunca atrapalha um clique. Fica desligado com **Reduzir movimento**, e você pode desligá-lo aqui.

## Os seus próprios temas

**Seus próprios temas** (6.0.0 beta 3): faça um no [criador de temas](https://hoard.furryup.link/pt-br/theme-builder.html) do site do Hoard, aperte **Salvar arquivo do tema** ali, depois **Importar um tema...**, embaixo dos cartões dos temas, e escolha o arquivo. Ele é adicionado a uma aba **Seus** e escolhido. Importar um tema com o
mesmo nome de um dos seus o atualiza, então você pode voltar ao criador, mudá-lo e importar de novo. O Hoard guarda até 40 dos seus.

![O criador de temas no site do Hoard](https://hoard.furryup.link/img/docs/site-theme-pt-BR.webp)

1. Comece com um dos temas do Hoard.
2. Ou deixe que o tema inteiro seja feito a partir de uma cor de que você gosta.
3. Cada cor, para o escuro e para o claro: aperte o quadrado, ou digite.
4. Como o Hoard fica com ele, enquanto você mexe.
5. **Corrigir para mim** muda as cores que seriam difíceis de ler, quando há alguma.
6. **Salvar arquivo do tema**, para importar no Hoard.
7. **Copiar um link para ele**, para compartilhar.

- **Salvar este tema como arquivo** salva o tema escolhido (seu, ou um dos do Hoard para usar de base) em Documentos › Hoard themes. Abra-o no criador de temas com **Abrir um arquivo de tema**, ou compartilhe.
- **Copiar um link para ele**, no criador de temas, copia um link curto para o seu tema (6.0), guardado por um ano no servidor de compartilhamento do Hoard, trancado para que só o link o abra. Quem o abre vê o seu tema ali, e pode salvá-lo. Quando não dá para acessar o servidor de compartilhamento, o link leva o tema inteiro, e
  funciona do mesmo jeito.
- **Remover este tema** tira um dos seus de Configurações; o tema do próprio Hoard fica no lugar.
- Um arquivo de tema só tem um nome, uma linha sobre ele e cores. O Hoard confere cada valor antes de guardá-lo, então um tema não pode rodar nada nem carregar nada da internet. Se algumas cores dele forem difíceis de ler sobre outras, o Hoard o importa mesmo assim e avisa; o criador de temas mostra quais.

## Acessibilidade

![Acessibilidade, em Configurações](https://hoard.furryup.link/img/docs/settings-accessibility-pt-BR.webp)

- **Tamanho do texto:** **Normal**, **Um pouco maior**, **Grande** ou **Muito grande**. Tudo na página cresce com o texto.
- **Fonte:** **Padrão**, ou **OpenDyslexic, para dislexia**: uma letra mais pesada embaixo e com formas bem diferentes entre si (b, d, p e q), que muitas pessoas com dislexia acham mais fácil de ler. Vale para letras latinas; o japonês e o coreano mantêm as fontes do próprio Hoard.
- **Mais espaço entre letras, palavras e linhas**: também facilita a leitura para muita gente, com ou sem a OpenDyslexic.
- **Dar um contorno e um fundo leve aos cartões dos produtos**: o cartão de cada produto se destaca da página, com um contorno tão claro quanto o texto discreto, em todo lugar em que há cartões (a Biblioteca, os Downloads, conjuntos, listas de desejos, Projetos), em todos os estilos e temas.
- **Pausar imagens animadas:** as imagens animadas dos produtos (GIFs e parecidos) aparecem paradas no primeiro quadro. Desligue e elas voltam a se mexer.
- **Desfocar as imagens de produtos para adultos (18+)** (ligado a não ser que você desligue): veja [Produtos para adultos](Sua-biblioteca#produtos-para-adultos). Desligado, as imagens deles aparecem como as de qualquer outro; a marca 18+ fica.
- **Reduzir movimento:** nada de painéis que deslizam, quadros que se levantam ou progresso animado. O Hoard também faz isso quando as configurações do seu próprio computador pedem menos movimento.
- **Brilho colorido atrás da página:** as cores das lojas subindo da parte de baixo da janela. Desligue para um fundo liso. O que está escrito onde ele aparece (a barra lateral, o rodapé, os nomes dos quadros) fica sobre a cor da própria página, então se lê tão bem com o brilho quanto sem ele, em todos os temas.
- **Cores das lojas:** **Padrão**; **Mais fáceis de distinguir (daltonismo)**, um conjunto de cores escolhidas para continuarem diferentes com os tipos comuns de daltonismo, claras em fundos claros e escuros; ou **As minhas**, uma cor para cada loja (e para o Local) que você escolhe. Escolha **Padrão** de novo para voltar.

Isso vale nas duas visões na hora.

## Recursos

![Recursos, em Configurações, cada um com a sua chave](https://hoard.furryup.link/img/docs/settings-features-pt-BR.webp)

**Recursos** desliga as partes do Hoard que você não usa, para elas saírem do seu caminho. Uma parte desligada sai da barra, das abas das visões, do Menu e do menu do botão direito, e o que é só dela sai das listas. Nada do que ela guarda é apagado: ligada de novo, está tudo como você deixou. A escolha é lembrada. Um link, ou um arquivo solto na janela, que precisa de uma parte desligada diz isso, e a
liga se você quiser.

- **Local:** seus próprios pacotes, texturas e materiais ([Seus próprios pacotes](Seus-próprios-pacotes)): a aba do Local, os produtos dele em Downloads, **Adicionar os seus** e a opção **Pasta de sincronização do Local**. A pasta de sincronização fica como está, e o Hoard não olha nela até o Local ser ligado de novo; **Adicionar ao Hoard** (no Explorador de Arquivos, no Finder ou no seu gerenciador de arquivos) não adiciona nada
  enquanto isso. Os provisórios de um conjunto ficam: eles não são produtos do Local.
- **Conjuntos e listas de desejos:** os [conjuntos](Conjuntos), com as suas listas de desejos: a aba deles, o grupo **Conjuntos** no menu do botão direito, os **Conjuntos** de um produto nos detalhes dele, e arrastar um produto para outro para criar um conjunto. **Listas de desejos** e **Preços** fazem parte disso, então ficam desligados junto.
- **Listas de desejos:** só as listas de desejos, então os seus conjuntos ficam. O Hoard não lê mais listas de desejos das suas lojas, e uma recarga rápida lê só as suas bibliotecas.
- **Preços:** os preços das listas de desejos, a faixa e o total deles, o que ficou mais barato e a notificação disso.
- **Projetos:** os [Projetos](Projetos): a aba deles, e **Colocar em um projeto...** e **Novo projeto com estes...** no menu do botão direito.
- **Notificações:** as notificações do seu sistema e as notícias enviadas pelo Apprise, e o cartão **Notificações**.
- **Produtos para adultos:** produtos marcados como 18+, na Biblioteca, nos Downloads e nos conjuntos, e no que você busca, um conjunto que tem um, e um que ficou mais barato nas suas notificações; **Marcar como 18+** e a opção de desfoque. Um link para um pergunta se deve ligar isso de novo.

## O próprio Hoard

![Atualizações do Hoard, em Configurações](https://hoard.furryup.link/img/docs/settings-updates-pt-BR.webp)

1. **Verificar agora** se há um Hoard mais novo.

- **Fechar a janela minimiza o Hoard para a barra de tarefas** (na janela do próprio Hoard; ligado a não ser que você desligue): o botão de fechar minimiza a janela para a barra de tarefas (o Dock, no Mac), e os downloads, as sincronizações e a verificação de rotina continuam. Clique nele ali, ou abra o Hoard de novo, para trazer a janela de volta. Em uma área de trabalho Linux com Wayland, onde um
  programa não pode trazer de volta uma janela que minimizou, a janela é escondida: abra o Hoard de novo para trazê-la de volta. Desligue e o botão de fechar encerra (perguntando antes se algo está em andamento). Em um Mac, **Command-Q** sempre encerra, como **Encerrar o Hoard**.
- **Atualizações:** **Procurar atualizações automaticamente** (ligado a não ser que você desligue; um Hoard que você já tinha antes mantém a sua escolha): cada vez que o Hoard abre, e uma vez por dia enquanto está aberto, ele pergunta ao GitHub, em segundo plano, se há uma versão mais nova. **Verificar agora** pergunta na hora, e **Atualizar para**
  a instala (no aplicativo instalado com o `Hoard-Setup`). Veja [Como instalar o Hoard](Como-instalar-o-Hoard#como-atualizar). Enquanto uma atualização está esperando, o logo do Hoard no alto brilha (e treme de vez em quando, a não ser com o movimento reduzido): escolha-o para vir direto para cá. **Receber atualizações beta** (desligado a não ser que
  você ligue) é para quem testa: os betas da próxima versão também contam como atualizações, e a versão final é oferecida a você quando sai. Betas podem ter problemas. Um beta tem uma versão para Mac quando o GitHub tem um Mac livre para fazê-la (desde a 6.0 beta 11); um que não tem não é oferecido em um Mac. **Novidades do Hoard** mostra as mudanças, versão por versão, com a que você
  usa marcada; marque **Incluir atualizações beta** ali para ver também as dos betas.
- **Contagens anônimas:** **Compartilhar contagens anônimas** (desligado a não ser que você ligue) deixa o Hoard enviar três números uma vez por dia para a página [O Hoard em números](https://hoard.furryup.link/pt-br/stats.html) do site: a versão dele, o mês em que foi instalado e de quantos assets ele cuida, arredondado para a dezena mais próxima. Não há ID, nome, loja ou produto nisso, então
  os números de um dia não podem ser ligados aos do seguinte, e o contador do Hoard só guarda totais por dia. **Mostrar o que é enviado** mostra exatamente o que iria, e para onde. O Hoard pergunta uma vez, em uma janela pequena, na primeira vez que abre depois da atualização que traz isso; **Não compartilhar** ou fechá-la deixa isto desligado, e você pode mudar aqui quando quiser. Só as versões
  feitas pelo próprio projeto enviam (e perguntam), nunca uma cópia rodada pelo código-fonte. A [política de privacidade](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/PRIVACY.md#anonymous-counts) (em inglês) tem os detalhes.

- **Backup**: **Fazer um backup** salva o que você configurou no Hoard em um arquivo nos seus Documentos, em `Hoard backups`: as configurações (a pasta de downloads e as outras pastas da biblioteca como lugares), as tags, os conjuntos, o que você arquivou e removeu, e a lista da sua biblioteca sem os links de download. Itens ocultos, com o PIN e as palavras de recuperação que os escondem
  (como hashes lentos, nunca as palavras ou o PIN), só entram enquanto a sua biblioteca oculta está desbloqueada. Ele nunca leva os logins das lojas, a sua chave do itch.io, a chave com que o Hoard lacra os registros dele, os [links curtos](Conjuntos#links-curtos) dos seus conjuntos (uma restauração mantém os deste computador) nem nada que você baixou: em um computador novo, copie você mesmo a pasta de
  downloads e entre nas suas lojas de novo. **Restaurar um backup...** pergunta o que usar do que há no arquivo, salva antes um backup de como as coisas estão agora (marcado "before restoring"), e depois coloca no lugar as configurações, as tags, os conjuntos e as escolhas do arquivo, cada um conferido como se você o tivesse feito aqui. Uma pasta que não existe neste computador fica como está, e também
  uma pasta de downloads que seja uma unidade inteira, a sua pasta pessoal ou a pasta de dados do próprio Hoard. A lista da biblioteca só preenche lojas que ainda não têm nada listado. Um backup com itens ocultos só substitui os seus depois que a sua biblioteca oculta é desbloqueada. Um backup feito enquanto ela está bloqueada não cita nenhum produto oculto em lugar nenhum, e restaurá-lo
  deixa as tags, os conjuntos e as escolhas dos seus produtos ocultos como estão.
- **Trazer de outra ferramenta**: **Trazer do KonoAsset...** traz a biblioteca do KonoAsset: o que você tem é reconhecido pelo item do BOOTH, e o resto entra como produtos do Local, deixados onde estão, com as tags e os memos. Nada na pasta do KonoAsset é mudado. **Trazer do BB's Library Manager...** faz o mesmo com a biblioteca dele. Veja
  [O Hoard e outras ferramentas](O-Hoard-e-outras-ferramentas).

![Backup, em Configurações: Fazer um backup e Restaurar um backup...](https://hoard.furryup.link/img/docs/settings-backup-pt-BR.webp)

## Ajuda

- **Configurar o Hoard de novo:** o assistente de configuração, passo a passo. Veja [Primeiros passos](Primeiros-passos).
- **Fazer o tour:** o que o Hoard pode fazer, mostrado na sua própria biblioteca. Veja [Primeiros passos](Primeiros-passos#o-tour).
- **Encerrar o Hoard:** para o Hoard. Enquanto algo está em andamento (ou na fila), ele pergunta antes, como ao fechar a janela: veja [Como fechar o Hoard enquanto ele trabalha](Seus-downloads#como-fechar-o-hoard-enquanto-ele-trabalha).
- **Apoiar o Hoard**: **Dar uma gorjeta no Ko-fi** abre a página do Hoard no Ko-fi no seu navegador, para deixar uma gorjeta se o Hoard for útil para você. O próprio Hoard não envia nada.
- **Agradecimentos**: tudo o que o Hoard usa ou traz (o navegador que ele controla, as fontes, os pacotes do Python e o que monta os aplicativos), com a licença de cada um. Escolha um para ler a licença, onde o Hoard tem uma cópia; os outros levam às deles. A página [Agradecimentos](https://hoard.furryup.link/pt-br/acknowledgements.html) do site lista o mesmo.

## Configurações só no config.json

O `config.json` fica na pasta de dados do Hoard: `%LOCALAPPDATA%\Hoard` no Windows, `~/Library/Application Support/Hoard` no macOS, `~/.local/share/Hoard` no Linux. Encerre o Hoard antes de editá-lo, e mantenha-o como JSON válido.

| Configuração | Padrão | O que significa |
|---|---|---|
| `allow_unprotected_signins` | `false` | Só no Linux sem chaveiro: manter os logins protegidos apenas pelas permissões da pasta |
| `automated_sign_in` | `false` | Entrar nas lojas em uma janela que o Hoard controla, como antes da 2.11, em vez da janela do próprio navegador. O Google, o Discord e o X se recusam a entrar ali, então use isso só se a janela do próprio navegador der problema |
| `profile_dir` com `advanced_signin_location` | `""`, `false` | Guardar os logins em um lugar diferente da pasta particular do Hoard. Usado só quando `advanced_signin_location` é `true`, nunca em um compartilhamento de rede; o quanto ficam protegidos depende então daquela unidade |
| `routine_hours` | `null` | Horas entre as verificações de rotina enquanto o Hoard está aberto: `0` (desligado), `6`, `12`, `24`, `168` ou `720` (**Verificação de rotina**, em Configurações). `null` até você escolher: aí vale `auto_sync_hours`, se você tinha ligado isso, ou `0` (desligado) |
| `auto_sync_hours`, `integrity_check_days` | | De antes da 3.0: a frequência para sincronizar sozinho, e para verificar os seus downloads. `auto_sync_hours` só é lido para definir a primeira frequência da verificação de rotina |
| `display.text_size` | `100` | O tamanho do texto em porcentagem: `100`, `115`, `130` ou `150` (**Acessibilidade**, em Configurações) |
| `download_skip` | `[]` | Produtos para sempre pular ao baixar, pela chave de tag (**Sempre pular**, na lista que **Baixar novidades** mostra; veja [Seus downloads](Seus-downloads)) |
| `display.font` | `"standard"` | `"standard"` ou `"dyslexic"` (OpenDyslexic; **Fonte** em Configurações, **Acessibilidade**) |
| `display.spacing` | `false` | Mais espaço entre letras, palavras e linhas (**Acessibilidade**, em Configurações) |
| `display.card_outlines` | `false` | Cartões de produtos com contorno e um fundo leve (**Acessibilidade**, em Configurações) |
| `display.glow` | `true` | O brilho colorido atrás da página (**Acessibilidade**, em Configurações) |
| `display.seasonal` | `true` | Os Segredos de época, nos temas das estações (**Aparência**, em Configurações) |
| `display.colours` | `"standard"` | As cores das lojas: `"standard"`, `"colourblind"` ou `"custom"` (**Cores das lojas**, em Configurações) |
| `display.theme` | `"hoard"` | O tema: `hoard`, `dragonfire`, `frost`, `geode`, `moss`, `synthwave`, `neon`, `redline`, `catacomb`, `paws`, `sakura`, `midnight`, `contrast`, `spring`, `summer`, `spooky` (Hoard de Outono, e Hoard Assombrado em outubro) ou `winter`, ou um dos seus (`my-` e o nome dele) (**Aparência**, em Configurações) |
| `display.my_themes` | `{}` | Os seus próprios temas, por ID: cada um com o nome, a linha e as cores de um arquivo de tema, conferidos de novo ao serem lidos (**Importar um tema...**, em Configurações) |
| `display.mode` | `"system"` | `"system"` (igual ao do seu computador), `"light"` ou `"dark"` (**Aparência**, em Configurações) |
| `display.style` | `"standard"` | O estilo: `"standard"`, `"treasure"` ou `"workbench"` (**Aparência**, em Configurações) |
| `display.language` | `"system"` | `"system"` (igual ao do seu computador), `"en"`, `"ja"`, `"ko"` ou `"pt-BR"` (**Aparência**, em Configurações) |
| `display.custom_colours` | `{}` | As suas próprias cores para as lojas, como `#rrggbb` por loja (`booth`, `gumroad`, `jinxxy`, `payhip`, `itch`, `local`), usadas quando `colours` é `"custom"` |
| `check_for_updates` | `true` | Perguntar ao GitHub, em segundo plano, cada vez que o Hoard abre e uma vez por dia enquanto está aberto, se há uma versão mais nova (a caixa **Procurar atualizações automaticamente**, em **Atualizações do Hoard**, em Configurações) |
| `beta_updates` | `false` | Contar também os betas (pré-lançamentos com a tag `v<version>-beta.<n>`) como atualizações (**Receber atualizações beta**, em Configurações) |
| `share_counts` | `false` | Enviar ao contador do Hoard três números uma vez por dia para a página **O Hoard em números** do site: a versão, o mês em que o Hoard foi instalado e de quantos assets ele cuida, arredondado para dezenas, sem ID (**Compartilhar contagens anônimas**, em **Contagens anônimas**, em Configurações). Só as versões feitas pelo próprio projeto os enviam. Veja a [política de privacidade](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/PRIVACY.md#anonymous-counts) (em inglês) |
| `close_to_taskbar` | `true` | Fechar a janela do Hoard a minimiza para a barra de tarefas, e o Hoard continua (**Fechar a janela minimiza o Hoard para a barra de tarefas**, em Configurações) |
| `local_copy` | `false` | Se **Adicionar os seus** oferece deixar os arquivos onde estão (`false`) ou copiá-los para o Hoard (`true`). Definido pela sua última escolha |
| `edits_root` | `""` | Onde **Fazer uma cópia editável** coloca as cópias; vazio quer dizer **Hoard Edits**, ao lado da sua pasta de downloads. Nunca dentro da pasta de downloads. Veja [Como mudar um download](Seus-downloads#como-mudar-um-download-faça-uma-cópia-editável) |
| `request_delay` | `1.0` | Segundos entre as páginas carregadas em uma loja |
| `new_days` | `7` | Dias em que algo novo na sua biblioteca fica marcado como **Novo**: `0` (nunca), `1`, `3`, `7`, `14` ou `30` (**Novidades na sua biblioteca**, em Configurações) |
| `keep_previous` | `1` | Quantas versões anteriores de cada arquivo que uma atualização substitui são guardadas: `0`, `1`, `2`, `3` ou `5` em Configurações (**Versões anteriores**), até `10` aqui |
| `download_retries` | `2` | Quantas vezes mais o download de um arquivo que falhou é tentado: de `0` a `3` em Configurações (**Downloads que falharam**), até `5` aqui |
| `payhip.bot_check_wait` | `180` | Segundos para esperar você completar a verificação do Payhip contra robôs |
| `jinxxy.item_link_pattern` | | Quais links da página do inventário do Jinxxy são os seus itens |
| `tags.min_count`, `tags.max_share` | `3`, `0.4` | Quando uma palavra vira uma tag sugerida: em pelo menos tantos nomes, e em não mais que esta parte deles |
| `tags.blocklist` | `[]` | Palavras para nunca sugerir (**Ocultar**, no painel Tags, faz o mesmo) |

O `--config <file>` da linha de comando usa outro arquivo de configurações. Veja [Linha de comando](Linha-de-comando).
