<!-- Translated from Troubleshooting (English d0c7be80ed1d). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Troubleshooting">English</a> · <a href="トラブルシューティング">日本語</a> · <a href="문제-해결">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

Procure a mensagem que você está vendo. Se ela não estiver aqui, veja [Como relatar um problema](#como-relatar-um-problema). As mensagens que aparecem no log das tarefas estão em inglês, então aqui elas estão em
inglês, com o que querem dizer.

## Ao abrir o Hoard

### "O Hoard não reconheceu esta página"

A página não tem a chave de acesso desta vez. Isso acontece com um favorito antigo, um endereço copiado antes de o Hoard reiniciar, ou um link de uso único aberto duas vezes. Abra o Hoard de novo pelo menu Iniciar (ele traz a
janela para a frente), ou, se você o abriu como um servidor, abra o endereço que ele mostrou. Veja [O Hoard em outros aparelhos](O-Hoard-em-outros-aparelhos#a-chave-de-acesso).

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-unrecognised-page-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-unrecognised-page-en-landscape.mp4)

### "O Hoard já está aberto, mas não responde"

Outra cópia do Hoard está aberta mas não responde, ou um comando do Hoard está rodando (um `sync` agendado, por exemplo): o Hoard não abre ao lado de um comando que muda a sua biblioteca, então deixe-o terminar. Se não for isso, feche-o (no Gerenciador de
Tarefas, finalize **Hoard**; no Linux, finalize **hoard-server** no monitor do sistema), ou reinicie o computador, e depois abra o Hoard de novo.

### A janela do Hoard fica em branco, trava ou fecha sozinha (Linux)

Alguns drivers de vídeo (os da NVIDIA, e algumas áreas de trabalho com Wayland) não conseguem desenhar a janela do Hoard com a placa de vídeo. O próprio Hoard resolve isso: na primeira vez que a página dele para enquanto é desenhada com a placa de vídeo, o Hoard abre a página de
novo e a desenha sem a placa. Ele continua desenhando assim nas próximas vezes, o que é um pouco mais lento, mas estável. O arquivo `plain-drawing.txt`, na pasta do Hoard (`~/.local/share/Hoard`), diz isso. Para tentar a placa de vídeo de novo, apague esse arquivo.

Se a página continuar parando mesmo assim, o Hoard diz isso, com o lugar do log dele, e encerra, para abrir de novo na próxima vez. O log do Hoard (em `~/.local/share/Hoard/logs`) diz com que a janela é desenhada: a versão do WebKitGTK, a sessão da área de trabalho e os drivers de
vídeo. Ele também anota cada vez que a página parou ou deixou de responder. Anexe-o quando você [relatar o problema](#como-relatar-um-problema).

Se você abre o Hoard por um terminal: `HOARD_PLAIN_DRAWING=1` antes dele desenha sem a placa de vídeo desde o começo, e `HOARD_PLAIN_DRAWING=0` tenta a placa de novo. O AppImage também deixa desligados os buffers da placa de vídeo (DMA-BUF); `WEBKIT_DISABLE_DMABUF_RENDERER=0` antes dele os liga
de novo.

### "A janela do Hoard não abriu neste PC"

A janela do Hoard precisa do Microsoft Edge WebView2, a parte do Windows que mostra páginas da web dentro de aplicativos. Sem ele, o Hoard abre no seu navegador, e tudo funciona ali; para encerrá-lo, vá em **Configurações** e escolha **Encerrar o Hoard**. Para ter a janela de volta, instale o WebView2 Runtime
da Microsoft, e depois abra o Hoard de novo.

### "O Hoard não está aberto. Abra de novo."

A página perdeu o servidor do Hoard: ele foi encerrado ou fechado. Abra o Hoard de novo.

### "O Windows protegeu o computador"

O Windows diz isso de qualquer programa que pouca gente baixou ainda, como cada versão nova do Hoard por um tempo depois que sai. Isso não quer dizer que algo foi encontrado no arquivo. Escolha **Mais informações**: o Hoard tem assinatura de código, então o fornecedor aparece como quem mantém o Hoard. Depois escolha **Executar
assim mesmo**. Se o fornecedor aparecer como **Fornecedor desconhecido**, não execute: baixe o Hoard de novo pela página da versão. Veja [Como instalar o Hoard](Como-instalar-o-Hoard#se-o-windows-disser-que-protegeu-o-computador).

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.mp4)

### Controle Inteligente de Aplicativos, Integridade da memória e TPM (Windows 11)

- **Integridade da memória** (Isolamento do núcleo, na Segurança do Windows) pode ficar ligada. Ela barra drivers que não são seguros, e o Hoard não instala nenhum driver: os programas dele, o navegador e a janela (Microsoft Edge WebView2) são aplicativos comuns.
- **Controle Inteligente de Aplicativos** também pode ficar ligado. Os programas do Hoard e o instalador têm assinatura de código, e o Python, o navegador do Playwright e o Edge WebView2 levam as assinaturas de quem os faz; algumas das bibliotecas menores que vêm com o Hoard não têm nenhuma. Se um dia ele barrar uma parte do
  Hoard, o Windows diz o nome do arquivo que barrou: por favor, [relate isso](#como-relatar-um-problema) com esse nome (um relatório de suporte diz se o Controle Inteligente de Aplicativos e a Integridade da memória estão ligados). Desligá-lo não pode ser desfeito sem reinstalar o Windows, então relate em vez de desligar.
- **Não é preciso um TPM.** Os seus logins das lojas e as chaves de API são protegidos pela sua conta do Windows (DPAPI), que funciona igual com ou sem um TPM, e quer o BitLocker ou o Windows Hello usem um ou não.

### Um programa de segurança barra o Hoard, ou o navegador dele

Alguns programas de segurança (a proteção da web de um antivírus, uma regra de firewall, a lista de bloqueio de uma VPN) barram o navegador do Hoard ou as conexões dele, como fazem com outros programas novos que baixam arquivos. O Hoard então diz "Something on this computer stopped Hoard connecting to ..." (algo neste computador impediu o
Hoard de se conectar). Permita o Hoard, e o navegador que ele instala, nesse programa, ou relate isso a quem o faz como um falso positivo. O Hoard tem assinatura de código e código aberto, e cada versão passa pelo VirusTotal antes de ser publicada.

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-windows-warning-en-landscape.mp4)

## Ao entrar nas lojas

### Entrar com o Google, o Discord ou o X não funciona

Funciona: a janela de login é a do próprio navegador, que o Google e os outros aceitam. Se um deles ainda recusar (ou se você definiu `"automated_sign_in": true` no `config.json`), defina uma senha para a sua conta da loja no seu navegador de sempre, e depois entre com ela na janela do Hoard. Veja
[Primeiros passos](Primeiros-passos#como-entrar-sem-as-suas-senhas-salvas) para encontrar senhas salvas.

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-social-signin-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-social-signin-en-landscape.mp4)

### "Você não entrou no Booth", ou "A sessão expirou"

A loja encerrou o login do Hoard, como as lojas fazem de tempos em tempos. Em **Lojas**, escolha **Entrar** naquela loja de novo.

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-booth-signed-out-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-booth-signed-out-en-landscape.mp4)

### "A outra ferramenta do Hoard está usando seu login do ... agora"

Só um programa de cada vez pode usar o login de uma loja: uma segunda cópia do Hoard, ou um comando `hoard-cli`, está usando. Espere terminar, ou feche-o.

### Os logins não são salvos (Linux)

O Hoard só guarda logins que consegue proteger, e isso precisa de um chaveiro: GNOME Keyring, KeePassXC com o Secret Service ligado, ou KWallet. Instale e desbloqueie um, e depois entre de novo. Veja [Lojas](Lojas#como-entrar).

### "O navegador do Hoard ainda não está instalado"

Entrar em uma loja baixa antes o navegador do Hoard, quando é preciso (cerca de 150 MB, uma vez). Para qualquer outra coisa que precise dele: abra **Configurações**, escolha **Configurar o Hoard de novo**, e escolha **Instalar o navegador do Hoard**. Se a mensagem citar um navegador que você escolheu em **Configurações**, escolha outro ali. No
Linux, se o navegador ainda não abrir, podem faltar bibliotecas de que ele precisa, como libnss3 e libgbm1. Com o AppImage ou o .deb, instale-as com o gerenciador de pacotes do seu sistema, ou instale o Google Chrome, o Microsoft Edge ou o Brave (cujos pacotes as trazem) e escolha-o em **Configurações**. Pelo código-fonte, rode
`.venv/bin/python -m playwright install-deps chromium` na pasta do Hoard.

## Lojas

### Uma loja não é lida direito

As lojas mudam os sites delas, e um leitor pode parar de funcionar até o Hoard ser atualizado.

1. Confira se você está na [versão mais nova](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest).
2. Enquanto isso, você quase sempre pode importar páginas que você mesmo salvou: veja [Lojas](Lojas#como-importar-páginas-salvas).
3. Escolha **Criar relatório**, ao lado da mensagem da loja em **Lojas**, e envie-o para nós como diz [Como relatar um problema](#como-relatar-um-problema).

### O Payhip fica mostrando uma verificação contra robôs

Complete-a na janela em que o Payhip abre, e o Hoard continua (ele espera até 3 minutos). Se a verificação não deixar você passar ali, ou se você fechou a janela, escolha **Entrar** na linha do Payhip em **Lojas**: essa janela é a do seu próprio navegador, que nada controla, então passe pela verificação ali (e entre, se pedir), depois feche a janela, e o
Hoard lê o Payhip na hora. Se ainda assim ela não deixar você passar, escolha um navegador que você usa (Microsoft Edge, Chrome...) em **Configurações**, em **Navegador para entrar nas lojas**, e entre de novo. Ou salve a página da biblioteca de cada loja no seu navegador de sempre e importe todas. Veja [Lojas](Lojas#payhip).

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-payhip-check-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-payhip-check-en-landscape.mp4)

### O Payhip diz "Sorry, you have been blocked"

Essa é a página de bloqueio da Cloudflare, não uma verificação: não há nada nela para passar, então o Hoard diz isso na hora em vez de esperar. É o site do Payhip que decide quem bloqueia, e o Hoard não tenta contornar isso. Importe as suas compras: salve a página da biblioteca de cada loja no seu navegador de sempre e escolha **Importar páginas**, em **Lojas**
(veja [Lojas](Lojas#como-importar-páginas-salvas)). Se o seu navegador de sempre mostrar a mesma página, o bloqueio é da sua conexão (muitas vezes por causa de uma VPN ou um proxy): tente sem isso, ou pergunte ao suporte do Payhip, com o Ray ID que aparece na página.

### O Payhip não mostra nada, ou só uma parte do que comprei

O Payhip guarda as compras em cada loja, cada uma em páginas de 15, então o Hoard só vê as lojas que você adicionou, ou as páginas que você importou. Importe todas as páginas da biblioteca de cada loja (**Importar uma pasta** pega todas de uma vez), ou adicione as suas lojas em **Configurações**, em **Lojas do Payhip**, e recarregue.

### "Hoard doesn't download from Payhip"

É isso mesmo (o Hoard não baixa do Payhip): ele lista o que você comprou no Payhip, e você baixa de lá. Abra o produto na sua biblioteca e escolha **Abrir no Payhip**. Veja [Lojas](Lojas#payhip).

### Algumas páginas não foram importadas

Quando a importação termina, o Hoard lista cada página que não pôde usar, e por quê:

- **"não deu para saber de que loja é esta página":** a página não foi salva da biblioteca de uma loja, ou foi salva só como texto. Salve a própria página da biblioteca como **Página da Web, arquivo único**, ou importe-a pela linha daquela loja em **Lojas** (**Importar páginas**), o que diz ao Hoard qual é a loja.
- **"nenhum item ... nessa página":** a página foi salva antes de terminar de carregar. Role até o fim antes, e salve de novo.
- **Uma loja do Payhip que você não adicionou:** o Hoard só adiciona uma loja quando você confirma. Importe a página de novo e escolha **OK** quando o Hoard perguntar, ou adicione a loja em **Configurações**.

### itch.io: "O itch.io não aceitou a chave de API"

A chave foi digitada errada ou cortada ao ser copiada, ou foi apagada no itch.io. Crie uma nova no itch.io (Settings, API keys), e depois escolha **Trocar chave de API** na linha do itch.io em **Lojas**. Veja [Lojas](Lojas#itchio).

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-itch-key-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-itch-key-en-landscape.mp4)

### itch.io: "Something on this computer stopped Hoard connecting to itch.io"

Não foi o itch.io que recusou: foi um programa de segurança, uma regra de firewall ou uma VPN neste computador (algo nele impediu o Hoard de se conectar). Permita o Hoard ali (veja [Um programa de segurança barra o Hoard](#um-programa-de-segurança-barra-o-hoard-ou-o-navegador-dele)), e depois salve a chave de novo.

### O itch.io pula alguns dos meus arquivos

Arquivos que o criador marcou como um programa para Windows, macOS, Linux ou Android são builds de jogos, pulados a não ser que você desligue **Pular builds de jogos**, no itch.io, em **Configurações**. Arquivos guardados em outro site (o resumo diz isso) são baixados de lá, por você. Um projeto de um pacote (bundle) só conta depois que você o resgatou no itch.io.

### "Booth turned the direct download away"

Não é preciso fazer nada (o Booth recusou o download direto): o Hoard baixa esse arquivo pelo navegador dele, sozinho (e o resto dessa vez, se o Booth fizer isso de novo).

### "Couldn't reach booth.pm, so Booth wasn't refreshed"

Não deu para acessar o booth.pm, então o Booth não foi recarregado: você está sem internet, ou a loja está fora do ar. A sua biblioteca salva e os seus downloads não mudaram; tente de novo mais tarde.

## Downloads

### "The download stopped at ... bytes; the next sync resumes it"

A conexão terminou antes de o arquivo estar completo. Nada se perde: a próxima sincronização continua de onde ele parou.

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-download-fails-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-download-fails-en-landscape.mp4)

### Um download continua falhando, ou é pulado

O resumo no fim de cada download diz o motivo de tudo o que falhou ou foi pulado. No Gumroad, "no download page" (sem página de download) quer dizer um reembolso ou uma assinatura que acabou, e arquivos que o Gumroad só transmite não podem ser baixados. Produtos que você removeu da sua biblioteca são pulados de propósito.

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-download-fails-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-download-fails-en-landscape.mp4)

### Um registro "was changed by something other than Hoard"

Algo que não é o Hoard editou um dos registros dele. O Hoard guardou uma cópia do arquivo mudado, parou de confiar nos links dele, e os busca na loja de novo na próxima sincronização. Escolha **Verificar agora**, na barra lateral de Downloads, para conferir tudo. Se você divide a pasta de downloads entre computadores, copie o `integrity.key`: veja
[Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas#uma-pasta-de-downloads-dois-computadores).

### "Hoard's saved list was saved by Hoard on another computer"

A lista da sua biblioteca veio do Hoard de outro computador (uma pasta de dados copiada, por exemplo). Os links e as imagens dela ficam escondidos até você recarregar as suas lojas. Para mantê-los, copie também o `integrity.key` daquele computador.

### Um arquivo "is damaged" e foi "kept as ...damaged-..."

O Hoard não conseguiu ler aquele arquivo (está danificado), guardou-o à parte em vez de escrever por cima, e continuou. Uma recarga ou sincronização refaz o que ele tinha.

### A verificação dos meus downloads encontrou arquivos mudados ou faltando

Escolha **Ver o que encontrou**, ao lado do resumo em Downloads: cada arquivo aparece com **Baixar de novo**, **Manter como está** (uma edição sua, por exemplo) ou **Esquecer**. Veja [Seus downloads](Seus-downloads#como-verificar-seus-downloads).

### Uma tarefa não para

**Parar** para um download ou uma sincronização com segurança em alguns segundos. Quando uma tarefa não responde (uma recarga ou um login preso em uma página), **Forçar parada**, em **Tarefas**, a encerra na hora: fecha o navegador da loja ou a janela de login, e mantém o que terminou.

### Um produto que removi voltou

Um produto removido continua removido, mesmo quando a loja muda o nome dele. Se um voltar mesmo assim, remova-o de novo, e o Hoard também o lembra pelo número da própria loja para ele.

## Notificações

### As notificações pelo Apprise não chegam

Escolha **Enviar um teste**, em **Configurações**. Se ele disser que um serviço não a aceitou, diz o que o serviço respondeu (401 é um token errado, 404 é um endereço que não existe): confira esse endereço com a página do serviço na [documentação do Apprise](https://appriseit.com/services/), e se dá para acessar o serviço deste computador. Se Configurações disser que o
Apprise não faz parte desta cópia do Hoard (rodando o Hoard pelo código-fonte), rode `Setup.bat` (no Windows) ou `setup.sh` de novo na pasta do Hoard. O log do Hoard anota cada notificação: para que era, quais serviços a aceitaram, e por que um não aceitou, sem o endereço dele.

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-notifications-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-notifications-en-landscape.mp4)

## A biblioteca oculta

- **Esqueceu seu PIN?** Escolha **Esqueceu seu PIN?** e digite as suas 6 palavras de recuperação para definir um novo. Nada se perde.
- **Perdeu as palavras também?** A única saída apaga os itens ocultos da lista do Hoard, sem mostrá-los.
- **"Muitas tentativas erradas. Tente de novo em ... segundos."** Depois de cinco tentativas erradas, cada nova tentativa espera mais (30 segundos, dobrando, até uma hora), mesmo que o Hoard reinicie.

Veja [Sua biblioteca](Sua-biblioteca#a-biblioteca-oculta).

[![Vídeo: como resolver (em menos de um minuto; em inglês)](https://hoard.furryup.link/videos/hoard-help-hidden-pin-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-hidden-pin-en-landscape.mp4)

## Como relatar um problema

Quando algo dá errado, a caixa dourada ao lado do logo do Hoard fica vermelha com um "!". Escolha-a para ver o que deu errado desde que o Hoard abriu, do mais novo ao mais antigo, e **Criar um relatório de suporte** dali.

![Criar um relatório de suporte: o que entra nele e o que fica de fora](https://hoard.furryup.link/img/docs/support-report-pt-BR.webp)

Deixe o Hoard juntar o que precisamos para corrigir:

1. Faça de novo o que deu errado, se puder.
2. Escolha **Relatar um problema**, no alto da página do Hoard ou no **Menu**. (**Criar relatório**, ao lado de uma loja ou de um download que falhou, e **Criar relatório de suporte**, em **Configurações**, abrem a mesma coisa.)
3. Escolha **Criar relatório**, e leia o que ele mostra. O Hoard faz o relatório, um arquivo ZIP, no seu computador, sem os seus dados pessoais, e não envia nada sozinho.
4. Escolha **Abrir relato de bug no GitHub**, diga o que aconteceu, e anexe o ZIP. As issues do GitHub são públicas, então olhe você mesmo o ZIP antes de anexá-lo.

Quando a biblioteca de uma loja não pôde ser lida (a página dela não era como o Hoard conhece) ou veio vazia, o relatório também leva a estrutura daquela página: cada tag e os nomes que a própria loja dá a elas, com cada palavra, número, endereço e valor trocado (letras por x, algarismos por 0), então ele não diz o que você comprou nem quem você é. É disso que uma correção
precisa quando uma loja muda a página dela. Isso fica no seu computador até aquela loja ser lida direito de novo ou você sair dela.

Encontrou um problema de segurança? Relate-o em particular: veja [Segurança e privacidade](Segurança-e-privacidade#como-relatar-um-problema-de-segurança).
