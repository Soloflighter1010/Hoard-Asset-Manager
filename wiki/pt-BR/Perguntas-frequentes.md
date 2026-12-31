<!-- Translated from FAQ (English 2900ebc37a33). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="FAQ">English</a> · <a href="よくある質問">日本語</a> · <a href="자주-묻는-질문">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

## O Hoard é gratuito?

Sim. Ele é de código aberto, com a [licença MIT](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/LICENSE), sem contas, anúncios ou
rastreamento. Se ele for útil para você, dá para deixar uma gorjeta: Configurações, **Apoiar o Hoard**, **Dar uma gorjeta no Ko-fi**.

## Onde posso fazer uma pergunta?

No [Discord](https://discord.gg/psNsAGj75Q) do Hoard (ele está no alto das páginas do Hoard, e no rodapé do site e deste wiki), ou em uma
[issue](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues) do GitHub (**Relatar um problema**, no alto das páginas do Hoard, ou no **Menu** dele em uma janela
estreita). Um problema de segurança é relatado em particular, como diz o [SECURITY.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/SECURITY.md) (em inglês).

## O Hoard vê as senhas das minhas lojas?

Não. Você entra na página de cada loja, na janela do Hoard, e o Hoard só guarda o passe de "continuar conectado" que a loja entrega, criptografado pelo seu sistema operacional. Veja
[Segurança e privacidade](Segurança-e-privacidade).

## Isso é permitido?

O Hoard lê as suas próprias compras, com o seu login, como o seu navegador faria, e espera entre as páginas para não incomodar. Ele não é oficial: não é ligado a nenhuma das lojas nem apoiado por
elas. Baixar não muda o que você pode fazer com um asset, então siga a licença de cada criador e os termos de cada loja.

## Funciona no Mac ou no Linux?

Sim. Há um pacote para o macOS 11 ou mais novo (Apple Silicon e Intel) e um Flatpak para Linux (x86_64), cada um abrindo na janela do próprio Hoard: veja [Como instalar o Hoard](Como-instalar-o-Hoard#macos). Ele também
roda pelo código-fonte em qualquer lugar com Python 3.10 ou mais novo. O Hoard for Unity funciona onde o Unity 2022.3 funciona.

## Ele vai baixar o mesmo arquivo duas vezes?

Não. O Hoard anota o que baixou e onde, e só baixa o que é novo, mais os arquivos que o criador atualizou. Veja [Seus downloads](Seus-downloads).

## Com quais lojas o Hoard funciona?

Booth, Gumroad, Payhip e itch.io. O Hoard lista o que você tem em todas, e baixa de todas menos do Payhip, em que você mesmo baixa os arquivos na página de download de cada produto. Veja [Lojas](Lojas).

## E o Jinxxy?

Desde a 5.2.1, o Hoard não acessa mais o Jinxxy: o Jinxxy não permite que aplicativos entrem nas contas dos clientes, leiam o que há nelas ou baixem delas. O que você tem do Jinxxy continua na sua biblioteca, e as compras novas você
adiciona à mão: baixe-as no Jinxxy, no seu próprio navegador, e depois adicione os arquivos ao Local. Veja [Jinxxy](Lojas#jinxxy).

## Posso escolher quais arquivos de um produto baixar?

Sim. Antes de baixar um produto, o Hoard pergunta **Quais arquivos você quer salvar?**: **Baixar tudo**, ou **Escolher arquivos** para desmarcar o que não quer (uma versão para Quest, por exemplo, ou os PSDs). Ele lembra o que
você deixou de fora e pergunta de novo na próxima vez, e regras em **Configurações** (**Arquivos para deixar de fora**) tiram um tipo de arquivo de todos os downloads. Veja [Seus downloads](Seus-downloads#quais-arquivos-salvar).

## O Hoard pode colocar os meus assets nos meus projetos do Unity?

Sim. **Projetos** lista os mesmos projetos que o ALCOM e o VRChat Creator Companion: ele cria novos, adiciona pacotes VPM e coloca produtos da sua biblioteca (um `.unitypackage` entra sem abrir o Unity), com o que eles precisam. O Hoard for
Unity, um pacote no projeto, mostra quais dos seus produtos ele usa, com os créditos deles. Veja [Projetos](Projetos) e [Como usar o Hoard for Unity](Como-usar-o-Hoard-for-Unity).

## O que são conjuntos e listas de desejos?

Um conjunto reúne produtos que você usa juntos (um avatar e as roupas dele, por exemplo), para baixar, colocar em um projeto ou compartilhar por um link curto que só quem tem o link consegue abrir. Uma lista de desejos é um conjunto do que você gostaria de
ter: lida das listas de desejos das suas lojas ou adicionada pelo link de um produto, com o preço, e o Hoard avisa quando um fica mais barato. Veja [Conjuntos](Conjuntos).

## Removi um produto. Ele vai voltar?

Não. Um produto removido fica fora da sua biblioteca, e de todo download e sincronização, depois de cada recarga, mesmo quando a loja muda o nome dele. A visão **Removidos** os lista, para você colocar de volta quando quiser. Veja
[Sua biblioteca](Sua-biblioteca#arquivados-removidos-e-ocultos).

## Para onde vão os meus arquivos?

Para uma pasta `Hoard` nos seus Documentos, em pastas `<Store>/<Creator>/<Product>`, a não ser que você escolha outra pasta em [Configurações](Configurações).

## Posso mudar a minha pasta de downloads de lugar?

Sim. Mova a pasta inteira (os registros do Hoard que estão nela vão junto), e depois escolha o lugar novo em [Configurações](Configurações). Mudar só a configuração não move nenhum arquivo.

## Dois computadores podem usar a mesma pasta de downloads?

Sim, em um NAS, por exemplo: copie o `integrity.key` de um para o outro. Veja [Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas#uma-pasta-de-downloads-dois-computadores).

## Posso usar o Hoard no celular?

Você pode ver a sua biblioteca e os seus downloads em outro aparelho, depois de configurar isso no computador em que o Hoard roda: veja [O Hoard em outros aparelhos](O-Hoard-em-outros-aparelhos).

## O Hoard se atualiza sozinho?

Quando você pede. Em **Configurações**, **Atualizações do Hoard**: **Verificar agora** pergunta ao GitHub se há uma versão mais nova, e no aplicativo instalado do Windows **Atualizar para** a baixa, confere, fecha o Hoard, instala e abre o Hoard de
novo. Com **Procurar atualizações automaticamente** ligado, o Hoard verifica em segundo plano cada vez que abre e uma vez por dia enquanto está aberto, e mostra **Atualizar para** no alto da página, ao lado da versão do Hoard, quando há uma versão nova. Desde a 5.1, isso já vem
ligado em um Hoard novo (um que você já tinha mantém a sua escolha). Veja [Como instalar o Hoard](Como-instalar-o-Hoard#como-atualizar).

## O Hoard pode me avisar de novidades no celular?

Sim, pelo Apprise: em **Configurações**, **Notificações pelo Apprise**, adicione um endereço do Discord, do Telegram, do ntfy, de e-mail ou de muitos outros, e depois marque o que enviar. As notícias sobre a sua biblioteca dizem quantos, nunca o nome de um produto. Uma queda de preço nas
suas listas de desejos diz o nome do produto, com o preço e a imagem, a não ser que você marque **Só quantidades**. Veja [Configurações](Configurações).

## Por que o meu antivírus ou o Windows avisa sobre o Hoard?

O Windows avisa sobre programas de um fornecedor que ele ainda não conhece bem, e o Hoard controla um navegador de verdade e baixa arquivos, o que alguns programas de segurança vigiam de perto. O Hoard tem assinatura de código e código aberto, e cada versão passa pelo VirusTotal antes de ser
publicada. Veja [Solução de problemas](Solução-de-problemas#um-programa-de-segurança-barra-o-hoard-ou-o-navegador-dele).

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.mp4)

## A biblioteca oculta é criptografada?

Não. Ela é uma tela de privacidade para o Hoard: os itens ocultos ficam fora de vista em todo o Hoard até você desbloqueá-los, mas os arquivos no seu disco são arquivos comuns. Veja [Sua biblioteca](Sua-biblioteca#a-biblioteca-oculta).

## O Hoard usa IA?

O próprio Hoard não, e os seus dados nunca vão para uma. A maior parte do código, do design e da documentação foi escrita por um assistente de IA, com a direção e os testes de quem mantém o Hoard:
[AI-DISCLOSURE.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/AI-DISCLOSURE.md) (em inglês) explica o que isso quer dizer para você.
