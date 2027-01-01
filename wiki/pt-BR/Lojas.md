<!-- Translated from Stores (English 4f5090810fe6). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Stores">English</a> · <a href="ストア">日本語</a> · <a href="스토어">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O Hoard lê suas compras do **Booth**, do **Gumroad**, do **Payhip** e do **itch.io**, com o seu login ou a partir de páginas que
você mesmo salva, e guarda cópias dos seus arquivos de todos eles, menos do Payhip. O Hoard não acessa mais o
**Jinxxy**: o que você compra lá, você adiciona à mão (veja [Jinxxy](#jinxxy)). Tudo aqui acontece no painel **Lojas** (no
**Menu**, no alto à direita).

## O painel Lojas

![O painel Lojas, com uma linha para cada loja](https://hoard.furryup.link/img/docs/stores-pt-BR.webp)

1. **Entrar**, uma vez em cada loja.
2. **Recarregar** lê o que você tem lá.
3. **Importar páginas** adiciona páginas que você mesmo salvou, sem entrar na loja.
4. **Recarregar todas as lojas** lê todas elas.

Cada loja que você usa tem uma linha:

- **Entrar** abre a página de login da loja na janela do próprio Hoard. Entre como de costume e feche a janela.
- **Recarregar** lê o que você comprou. Nada é baixado.
- **Baixar** guarda cópias locais de tudo o que há de novo daquela loja. Veja [Seus downloads](Seus-downloads). O Payhip não tem esse
  botão: o Hoard lista o que você comprou lá, e você baixa do Payhip (veja [Payhip](#payhip)).
- **Importar páginas** (Booth, Payhip e itch.io) adiciona páginas da biblioteca que você salvou no seu navegador de sempre, quantas
  quiser de uma vez: para quando uma loja bloqueia a leitura automática, ou você prefere não entrar. Veja
  [Como importar páginas salvas](#como-importar-páginas-salvas).
- **Sair** encerra o seu login naquela loja no Hoard.

**Adicionar uma loja** tem as lojas que você ainda não disse que usa. Escolha uma para adicioná-la e entrar nela.

No alto, **Recarregar todas as lojas** e **Baixar novidades** fazem todas as lojas de uma vez. **Sincronizar** (no alto à direita, na
Biblioteca, fora do painel) faz os dois de uma vez só: lê o que você tem e depois baixa o que houver de novo.

**Recarregar rápido** procura o que há de novo sem ler todas as páginas. Ele lê só o começo de cada biblioteca: as 2
primeiras páginas ou os 50 primeiros produtos, o que for menor. Cada lista conta sozinha, como os presentes do Booth ou cada loja do
Payhip. Depois ele lê, do mesmo jeito, o começo das listas de desejos que você mantém dessas lojas. Uma loja cujas listas de desejos
você nunca leu não é começada. O que ele não alcança fica como estava, então ele nunca tira um produto da sua biblioteca ou de uma
lista de desejos: só **Recarregar** faz isso, quando um produto saiu da loja. Ele é uma tarefa própria em Tarefas, **Recarregar
rápido**.

A linha de cada loja também tem um **Recarregar rápido** próprio, ao lado de **Recarregar**: o começo da biblioteca daquela loja
e depois das listas de desejos que você mantém dela. Uma lista de desejos tem um só para ela, na página dela: veja
[Listas de desejos](Conjuntos#listas-de-desejos).

O Hoard só mostra e lê as lojas que você usa. Ligue ou desligue lojas em [Configurações](Configurações).

## Como entrar

Você entra em cada loja uma vez, em uma janela de navegador que é só do Hoard, nunca no seu navegador do dia a dia. A Biblioteca e os
Downloads usam os mesmos logins.

**Entrar com Google, Discord ou X funciona.** A janela de login é a do próprio navegador, e não uma que o Hoard controla,
então o Google e os outros a aceitam (eles recusam navegadores controlados por um programa). Entre do jeito que você costuma entrar
naquela loja e feche a janela (no Mac, encerre o navegador com Command-Q); o Hoard então lê a loja. Se essa janela algum dia der
problema, `"automated_sign_in": true` no `config.json` traz de volta a janela que o Hoard controla, como antes da 2.11 (sem o login do
Google).

- **O Hoard nunca vê a sua senha.** Você a digita na página da própria loja. O Hoard só guarda o passe de "continuar conectado" que a
  loja entrega, o mesmo que o seu navegador guarda. Para achar suas senhas salvas, veja
  [Primeiros passos](Primeiros-passos#como-entrar-sem-as-suas-senhas-salvas).
- **Cada loja fica separada,** em uma pasta própria, e criptografada pelo seu sistema operacional: a sua conta do Windows, as Chaves do
  Mac ou o chaveiro do Linux. Copiar os arquivos do Hoard para outro computador não dá acesso a ninguém.
- **Um programa por vez** pode usar o login de uma loja. Se o Hoard estiver ocupado com uma loja (ou a linha de comando a estiver usando),
  espere terminar.
- **Linux sem chaveiro:** o Hoard só salva logins se puder protegê-los. Instale e desbloqueie o GNOME Keyring, o KeePassXC (com o Serviço
  de Segredos ligado) ou o KWallet e entre de novo. Em um computador sem área de trabalho nenhuma, como um NAS, você pode permitir com
  `"allow_unprotected_signins": true` no `config.json` do Hoard; a única proteção passa a ser que só a sua conta de usuário consegue
  lê-los.

## Como sair

**Sair** pede à loja que encerre a sessão, quando o Hoard consegue, apaga o login salvo daquela loja, confere que não sobrou nenhuma
cópia dele e diz o que fez. Os itens daquela loja também saem da sua biblioteca, para que a próxima pessoa a entrar neste computador
nunca veja o que você comprou. Os arquivos que você baixou ficam onde estão.

![O que o Hoard pergunta antes de sair de uma loja](https://hoard.furryup.link/img/docs/signing-out-pt-BR.webp)

**Sair de todas as lojas** faz o mesmo com todas elas.

O Hoard pergunta antes de sair, e diz quantos produtos vão deixar a lista da sua biblioteca. Sair de uma loja guarda um backup de logo
antes: para trazer os produtos de volta, entre naquela loja de novo e escolha **Configurações → Backup → Restaurar um backup...**
(enquanto você está fora dela, o Hoard remove ao iniciar uma lista que não pode ler de novo). Sair de todas as lojas não guarda backup,
então nada seu fica para trás.

Para ler uma loja com outro navegador, escolha **Entrar de novo** na linha dela. Não é preciso sair antes, e a lista da sua biblioteca
fica como está.

## Booth

![A linha do Booth na janela Lojas](https://hoard.furryup.link/img/docs/store-booth-pt-BR.webp)

1. **Recarregar** lê a sua biblioteca inteira.
2. **Recarregar rápido** só procura o que há de novo.
3. **Baixar** pega o que você ainda não baixou.
4. **Sair** do Booth.

- O Hoard lê a sua biblioteca, os seus presentes e os seus downloads gratuitos. Presentes e downloads gratuitos podem ser desligados em
  [Configurações](Configurações).
- Os arquivos vêm dos botões de download de cada item. Se o Booth recusar o download direto do Hoard, o Hoard baixa aquele arquivo pelo
  navegador dele, sozinho, e, depois da segunda vez, o resto daquela rodada também. Uma conexão que cai no meio não é o Booth recusando:
  o arquivo é tentado de novo e continua de onde parou.
- Seus downloads gratuitos são listados sem os arquivos, então, para eles, o Hoard abre a página do próprio item e pega os botões de
  download dali.
- Uma compra que aparece na biblioteca sem arquivos tem os arquivos lidos da página do pedido: quando nada dela foi baixado ainda, ou
  quando você a escolheu (para baixar, ou para ver os arquivos antes de baixar). Ele os lê seja qual for o nome que o Booth der aos botões.
- O Booth faz o login pelo pixiv.

## Gumroad

![A linha do Gumroad na janela Lojas, antes de você entrar](https://hoard.furryup.link/img/docs/store-gumroad-pt-BR.webp)

1. Primeiro, **Entrar**, uma vez só.
2. Depois, **Recarregar** lê a sua biblioteca.
3. **Baixar** pega o que você ainda não baixou.

- O Hoard lê a sua biblioteca, incluindo as compras que você arquivou no Gumroad. Essas começam em **Arquivados** (veja
  [Sua biblioteca](Sua-biblioteca#arquivados-removidos-e-ocultos)); dá para deixá-las de fora de vez em [Configurações](Configurações).
- A página de cada produto (para a qual um [conjunto que você compartilha](Conjuntos#como-compartilhar-um-conjunto) e os créditos do Hoard for Unity levam) vem
  da página de download da compra, porque a biblioteca do Gumroad só diz o criador: uma recarga lê a página de download de cada compra
  cuja página ainda não foi encontrada, no máximo 150 por recarga, com a pausa de sempre entre as páginas, e guarda o que encontra. Até lá, o produto leva à página do criador.
- Uma compra sem página de download (reembolsada, ou uma assinatura que terminou) é pulada e listada no resumo. Também os arquivos que o
  Gumroad só transmite.
- Alguns criadores colocam o produto na própria página de download, como imagens (um conjunto de texturas PNG, por exemplo), sem listar
  arquivos. Quando uma página de download não lista nenhum arquivo, o Hoard salva as imagens dela em uma pasta **Page images**, na ordem da
  página. (Ao lado de arquivos de verdade, as imagens da página são prévias e instruções, e não são baixadas.)

## Jinxxy

O Hoard não acessa mais o Jinxxy de jeito nenhum. Quando pedimos permissão, o Jinxxy disse que o acesso automatizado às
contas dos clientes, o que inclui ler o inventário, verificações agendadas e downloads automáticos, não é permitido no Jinxxy. Então o
Hoard não entra nele, não lê o seu inventário, seus presentes ou suas listas de desejos, não lê a página nem a imagem de um produto, e não
baixa nem verifica arquivos lá, seja pelo aplicativo, pela linha de comando ou pela verificação de rotina. O login do Jinxxy que o Hoard
tinha salvo é apagado do seu computador quando a 5.2.1 abre pela primeira vez. O próprio Jinxxy não é avisado, então saia no site dele se
quiser encerrar essa sessão também.

![A linha do Jinxxy na janela Lojas](https://hoard.furryup.link/img/docs/store-jinxxy-pt-BR.webp)

1. O site do Jinxxy, no seu navegador de sempre: é lá que você baixa agora.
2. Traga de volta uma lista do Jinxxy a partir de um backup.

O que você tem do Jinxxy fica como estava: os produtos na sua biblioteca, os arquivos baixados, suas tags, conjuntos e projetos, e as
imagens que o Hoard salvou. Em **Lojas**, a linha do Jinxxy diz **Você mesmo cuida**, com **Abrir Jinxxy** para ir ao seu inventário no seu
próprio navegador.

A própria 5.2.1 tirou essa lista da sua biblioteca na vez seguinte em que o Hoard abriu: ela confundiu o login que tinha apagado com um
"sair" e removeu todos os produtos do Jinxxy, com a imagem salva de cada um. Os arquivos baixados ficaram. A 5.2.2 nunca faz isso, e traz a
lista de volta de um backup feito antes (**Configurações** › **Backup** faz um, em Documentos › Hoard backups): na linha do Jinxxy em
**Lojas**, escolha **Trazer de volta de um backup…** e o arquivo. Só os produtos do Jinxxy voltam, ao lado do que está listado agora, e nada
mais do backup é usado. Um produto que você baixou recebe a imagem da pasta dele nos seus downloads; um que você nunca baixou mostra as
iniciais.

Para adicionar algo novo do Jinxxy:

1. Baixe em [jinxxy.com](https://jinxxy.com/my/inventory), no seu navegador de sempre.
2. Adicione os arquivos ao **Local** (**Adicionar os seus**, ou solte-os na pasta de sincronização do Local: veja
   [Seus próprios pacotes](Seus-próprios-pacotes)).

O Hoard então guarda isso com todo o resto, nos seus projetos também. Ele não procura atualizações no Jinxxy: baixe uma versão mais nova do
mesmo jeito quando um criador avisar que há uma.

## Payhip

O Hoard **lista** o que você comprou no Payhip, e não baixa: a verificação do Payhip contra navegadores automatizados deixava os downloads
instáveis. Abra um produto na sua biblioteca e escolha **Abrir no Payhip** para pegar os arquivos no Payhip. (Os arquivos que versões
anteriores do Hoard baixaram do Payhip ficam onde estão, em [Downloads](Seus-downloads).)

![A linha do Payhip na janela Lojas](https://hoard.furryup.link/img/docs/store-payhip-pt-BR.webp)

1. **Entrar**, para o próprio Hoard ler as suas lojas.
2. **Recarregar** lê tudo de novo.
3. Ou **Importar páginas** que você salvou no seu navegador.

O Payhip não tem uma biblioteca só: suas compras ficam em cada loja em que você comprou, na página da biblioteca daquela loja
(`<shop>/b-account`), e uma página mostra 15 produtos por vez. Há dois jeitos de lê-las:

- **Importar as páginas** (o jeito fácil). No seu navegador de sempre, abra a página da biblioteca de cada loja (o endereço da loja seguido
  de `/b-account`, como `myshop.store/b-account`), entre se ela pedir e salve a página:
  - **Com o favorito Save for Hoard** (o mais rápido). Adicione-o ao seu navegador de sempre na
    [página dele](https://hoard.furryup.link/pt-br/save-for-hoard.html), arrastando-o para a barra de favoritos. Em **Lojas**, em **Importar
    páginas salvas**, **pegue na página dele** abre essa página no seu navegador (não dá para arrastar um link para fora da janela do
    Hoard); ou escolha **copie**, crie um favorito novo e cole como endereço dele. Na página da biblioteca de uma loja, escolha o favorito:
    ele lê todas as páginas da biblioteca daquela loja, como você, e as salva em um arquivo só, `Payhip library - <shop>.html`, nos seus
    downloads. Ele só lê as páginas da biblioteca daquela loja, e não envia nada a lugar nenhum. Faça o mesmo em cada loja.
  - **À mão:** aperte **Ctrl+S** e salve como **Página da Web, arquivo único**, e cada uma das páginas, se houver mais de uma.

  Depois escolha **Importar páginas** na linha do Payhip e selecione todos os arquivos de uma vez, ou **Importar uma pasta** com todos eles
  dentro. Veja [Como importar páginas salvas](#como-importar-páginas-salvas). Uma loja que ainda não está na sua lista é adicionada quando você a
  confirma: o Hoard pergunta uma vez por todas, mostrando cada endereço.
- **Entrar e recarregar.** Adicione suas lojas em **Configurações**, em **Lojas do Payhip**, uma por linha: o endereço de uma loja é o
  domínio dela (`myshop.store`) ou `payhip.com/ShopName`. **Entrar** então abre primeiro a página de login do próprio Payhip e depois uma aba
  para cada loja: entre em payhip.com também, porque uma loja com endereço próprio pergunta ao payhip.com, a cada visita, se você está
  conectado ao Payhip. (Entrou antes de adicionar alguma loja? Tudo bem: o Hoard avisa, e lê o Payhip depois que você as adiciona e escolhe
  **Recarregar**.) O Payhip verifica se o navegador é automatizado, então a recarga acontece em uma janela visível: se aparecer uma
  verificação, resolva-a ali e o Hoard continua. Ele espera até 3 minutos.

**Uma loja que não pode ser lida não impede as outras.** Se o site de uma loja falhar ou você não estiver conectado nela, o Hoard lê as
outras lojas, mantém o que já tinha daquela e diz na linha do Payhip qual loja não conseguiu ler e por quê. Se ele disser que **o Payhip
ficou mandando a página de um lado para o outro entre a loja e a verificação de login dela**, a loja perguntou ao payhip.com se você está
conectado ao Payhip e nunca ouviu que sim: escolha **Entrar** na linha do Payhip, entre na página do próprio payhip.com (a primeira aba) e
recarregue. O registro do Hoard diz cada endereço por onde a página passou, para um relatório de suporte.

Se você também vende no Payhip, a página da biblioteca da sua própria loja lista tudo o que você comprou no Payhip, de todas as lojas, sem
dizer quem fez cada produto. O Hoard mostra esses como **Criador desconhecido**, em vez de creditá-los a você.

Uma loja em payhip.com lista suas compras de todas as lojas, então muitas vezes uma basta. Mas o Hoard só abre os links das lojas da sua
lista, então uma compra de uma loja com endereço próprio que você não adicionou não tem **Abrir no Payhip**: os detalhes dela dizem isso, com
**Adicionar esta loja**. Lojas com domínio próprio que aparecem na sua biblioteca também são oferecidas em **Lojas**: escolha **Conferir** para
adicionar todas. Depois recarregue o Payhip para receber os links delas.

## itch.io

![Onde vai a chave de API do itch.io](https://hoard.furryup.link/img/docs/store-itch-pt-BR.webp)

1. Cole a chave aqui.
2. **Salvar chave**. O Hoard testa a chave e lê a sua biblioteca.

- Se você configurou o Hoard antes da 2.5.0, ligue primeiro o itch.io em [Configurações](Configurações): o Hoard mantém as lojas que
  você escolheu, então ele começa desligado.
- **O itch.io usa uma chave de API,** não a sua senha: o site dele não deixa navegadores automatizados entrarem (mostra uma verificação que
  nunca os deixa passar), então o Hoard usa a API que o aplicativo do próprio itch.io usa.
  1. Na linha do itch.io, em **Lojas**, escolha **Adicionar chave de API**.
  2. Abra o link **API keys** que aparece (as configurações do seu itch.io, no seu navegador de sempre), escolha **Generate new API key** e
     copie-a.
  3. Cole no Hoard e escolha **Salvar chave**. O Hoard confere a chave com o itch.io e depois lê a sua biblioteca.

  A chave fica protegida pelo seu sistema operacional (a sua conta do Windows, as Chaves do Mac ou o chaveiro do Linux), só é enviada à API do
  itch.io e nunca mais é mostrada. **Sair** a apaga do Hoard; ela continua funcionando até você apagá-la também no itch.io, então faça isso se
  não for mais usá-la. Pela linha de comando: `hoard-cli login itch`.
- O Hoard lê a sua biblioteca do itch.io: o que você comprou, e o que resgatou de pacotes ou de projetos de "pague quanto quiser". Os
  projetos de um pacote só contam depois que você os resgata no itch.io.
- Os arquivos de cada projeto são baixados pela API, continuam se forem interrompidos e são conferidos com a soma de verificação do itch.io. Um
  arquivo é baixado de novo quando o itch.io mostra uma versão nova dele.
- **Builds de jogos são pulados:** arquivos que o criador marcou como um programa para Windows, macOS, Linux ou Android. Isso evita que os
  jogos da sua biblioteca encham o seu disco, e assets do VRChat quase nunca são marcados assim. Para baixá-los também, desligue **Pular
  builds de jogos**, em itch.io, em [Configurações](Configurações). Arquivos que um criador deixa em outro site (um link do Google Drive, por
  exemplo) também são pulados e listados no resumo.

## Como importar páginas salvas

Em vez de entrar, ou quando uma loja bloqueia a leitura automática:

1. Abra a sua biblioteca no site da loja, no seu navegador de sempre.
2. Role até o fim, para tudo carregar.
3. Aperte **Ctrl+S** e salve como **Página da Web, arquivo único** (`.mhtml`), ou como página da web (`.html`). Se a sua biblioteca tiver
   mais páginas (ou, no Payhip, mais lojas), salve cada uma. No Payhip, o favorito **Save for Hoard** salva todas as páginas de uma loja de
   uma vez: veja [Payhip](#payhip).
4. Em **Lojas**, escolha **Importar páginas** e selecione todas, ou **Importar uma pasta** e a pasta em que você as salvou. Você também pode
   soltar os arquivos, ou a pasta deles, na janela do Hoard.

O Hoard lê todas juntas e mostra o que saiu de cada página: quantos itens encontrou, e por que uma página não pôde ser lida (uma página de
outro lugar, por exemplo), sem que isso impeça o resto. Importar só acrescenta ao que já existe, então importar uma página de novo, ou as
páginas em qualquer ordem, não tem problema.

![Importar páginas salvas, no fim da janela Lojas](https://hoard.furryup.link/img/docs/saved-pages-pt-BR.webp)

1. **Importar páginas**: escolha os arquivos que você salvou.
2. **Importar uma pasta** com todos eles.
3. Um botão para o seu navegador que salva as páginas de uma loja de uma vez.

As páginas importadas são lidas com os scripts desligados e sem nada poder carregar, então uma página salva não pode fazer nada no seu
computador. Uma loja do Payhip citada em uma página importada só é adicionada às suas lojas depois que você confirma o endereço exato dela.

Pela linha de comando: `hoard-cli import <files or folders>`, como em [Linha de comando](Linha-de-comando).

## Quando não dá para acessar uma loja

O Hoard avisa ("Não foi possível acessar booth.pm, então o Booth não foi recarregado") e deixa a sua biblioteca salva e os seus downloads
exatamente como estavam. Tente de novo quando tiver conexão.

As lojas mudam seus sites de vez em quando, e a leitura de uma delas pode parar de funcionar até o Hoard ser atualizado. Se uma não for lida
direito, veja [Solução de problemas](Solução-de-problemas#uma-loja-não-é-lida-direito).
