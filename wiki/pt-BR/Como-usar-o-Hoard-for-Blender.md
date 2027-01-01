<!-- Translated from Hoard-for-Blender (English 3eabc4a11cd4). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Hoard-for-Blender">English</a> · <a href="Hoard-for-Blenderの使い方">日本語</a> · <a href="Hoard-for-Blender-사용법">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O **Hoard for Blender** traz o que o Hoard baixou para o Blender, para você importar um modelo sem procurá-lo, descompactá-lo nem baixá-lo de novo. Ele é para o Blender 4.0 e mais novo.

Esta página é uma olhada rápida. O [guia completo do Hoard for Blender](Guia-completo-do-Hoard-for-Blender) passa por tudo o que ele faz, uma parte de cada vez, e [o que cada versão trouxe](Novidades-do-Hoard-for-Blender) tem uma página própria.

## O que ele faz

Na vista 3D, abra a barra lateral (aperte **N**) e escolha a aba **Hoard**.

![A aba do Hoard ao lado da vista 3D, com a mascote importada](https://hoard.furryup.link/img/docs/blender-tab-pt-BR.webp)

1. O que é listado: os seus downloads, ou os seus projetos do Unity.
2. Pesquise por nome, criador, loja ou tag.
3. Imagens grandes ou uma lista, e o tamanho das imagens.
4. Clique no nome de um produto para escolhê-lo.
5. Esconde os produtos que não têm nada para o Blender.

- **[Encontre um produto](Guia-completo-do-Hoard-for-Blender#a-aba-do-hoard).** Tudo o que o Hoard baixou, com a imagem. Pesquise por nome, criador, loja ou tag, ou mostre um dos seus [conjuntos](Conjuntos).
- **[Veja o que há nele](Guia-completo-do-Hoard-for-Blender#como-olhar-dentro-de-um-download)** antes de importar: os avatares, modelos, materiais e imagens, inclusive os de dentro de um `.zip` ou de um `.unitypackage`. Nada é descompactado para olhar.
- **[Importe um modelo](Guia-completo-do-Hoard-for-Blender#como-importar-um-modelo)** com as texturas dele, ou [vários de uma vez](Guia-completo-do-Hoard-for-Blender#vários-modelos-de-uma-vez).
- **[Traga um avatar inteiro](Guia-completo-do-Hoard-for-Blender#prefabs)** como ele é no Unity: cada modelo, material e chave de formato, com as roupas nos ossos dele.
- **[Use o menu dele](Guia-completo-do-Hoard-for-Blender#opções):** as opções e os controles deslizantes que ele tem no VRChat.
- **[Faça poses](Guia-completo-do-Hoard-for-Blender#controles-de-pose)** pelas mãos, pés, cabeça, quadril e cauda (IK e FK).
- **[Transforme materiais do Unity em materiais do Blender](Guia-completo-do-Hoard-for-Blender#materiais-do-unity),** e [arraste um para uma parte](Guia-completo-do-Hoard-for-Blender#como-arrastar-um-material-para-uma-parte).
- **[Veja as partículas dele](Guia-completo-do-Hoard-for-Blender#partículas),** e [traga cenas inteiras](Guia-completo-do-Hoard-for-Blender#cenas) com a iluminação que foi calculada no Unity.
- **[Trabalhe com os seus projetos do Unity](Guia-completo-do-Hoard-for-Blender#os-seus-projetos-do-unity):** importe deles, ou [envie um modelo para um](Guia-completo-do-Hoard-for-Blender#enviar-para-o-unity).
- **[Dê crédito aos criadores](Guia-completo-do-Hoard-for-Blender#neste-arquivo-e-os-seus-créditos)** do que o seu arquivo usa.

Ele fala inglês, japonês, coreano e português do Brasil, conforme o idioma do Blender.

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

Ele encontra a sua biblioteca do mesmo jeito que o aplicativo. Se a sua estiver em outro lugar, escolha a pasta nas preferências do add-on.

## Seguro por natureza

- **Ele só lê a sua biblioteca do Hoard.** Nada nela é mudado, movido ou apagado. A única coisa que ele adiciona é uma imagem para [os seus próprios arquivos](Guia-completo-do-Hoard-for-Blender#imagens-dos-seus-próprios-arquivos), na pasta do Hoard para eles. Em um projeto do Unity, ele só escreve [um modelo que você envia para lá](Guia-completo-do-Hoard-for-Blender#enviar-para-o-unity). O que ele tira de um arquivo compactado vai para a pasta temporária do próprio Blender e é apagado quando termina de importar. As imagens ficam no seu arquivo `.blend`, então ele as tem onde quer que você o compartilhe.
- **Scripts não são rodados.** Um arquivo `.blend` pode ter scripts. O add-on diz isso, e nunca liga **Executar scripts Python automaticamente** (Auto Run Python Scripts) do Blender. Ele nunca traz nem roda os scripts de um pacote do Unity. O único programa que ele abre é o próprio Blender, para desenhar uma imagem, com os scripts desligados ali também.
- **Ele confere o lacre do Hoard.** O Hoard lacra o catálogo dele. Se outra coisa o mudou, nada é importado dele e os links das lojas ficam escondidos até o Hoard escrevê-lo de novo: escolha **Sincronizar** no Hoard, e depois **Recarregar** no Blender.
- **Ele confere cada arquivo que tira:** nomes que levam para fora da pasta são recusados, e também pacotes que dizem ter tamanhos impossíveis. Ele usa o mesmo código do **Ver o conteúdo** do próprio Hoard.
- **A sua biblioteca continua sua.** O seu arquivo `.blend` guarda o nome, o criador, a loja e a página pública do que você importou, para os créditos, e não o resto da sua biblioteca. Quando você importa de um arquivo `.blend`, ou uma animação de um arquivo `.abc` ou `.usd`, o próprio Blender anota onde esse arquivo está no seu computador, como sempre faz. O add-on não se conecta a ninguém.
