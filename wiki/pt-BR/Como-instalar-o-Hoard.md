<!-- Translated from Installing-Hoard (English 71d51ad8d2b2). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Installing-Hoard">English</a> · <a href="Hoardのインストール">日本語</a> · <a href="Hoard-설치">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O Hoard é um aplicativo para Windows, macOS e Linux (um AppImage, um .deb ou um Flatpak). Ele também roda a partir do
código-fonte nos três.

Baixe-o nas [versões do Hoard no GitHub](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest),
ou com os botões de download do [site do Hoard](https://hoard.furryup.link/pt-br/#download), que levam aos mesmos arquivos.
Esses são os únicos lugares em que o Hoard é publicado.

## Windows

1. Baixe **`Hoard-<version>-windows-setup.exe`** da
   [versão mais recente](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) e execute-o.
   Ele instala só para você, sem pedir permissão de administrador, na pasta de aplicativos da sua própria conta (`%LOCALAPPDATA%\Hoard`,
   que normalmente é `C:\Users\<your name>\AppData\Local\Hoard`), e põe o Hoard no menu Iniciar. Só a sua conta pode mudar
   essa pasta, o que protege os seus logins das lojas.
2. O Windows pode mostrar uma caixa azul que diz **"O Windows protegeu o computador"**, só com um botão **Não executar**. Isso é
   esperado em um aplicativo novo, e você pode seguir em frente: veja
   [Se o Windows disser que protegeu o computador](#se-o-windows-disser-que-protegeu-o-computador).
3. Abra o **Hoard** pelo menu Iniciar. Ele abre em uma janela própria, e um assistente de configuração curto acompanha você no
   resto: veja [Primeiros passos](Primeiros-passos).

Fechar a janela encerra o Hoard. Se ele estiver baixando algo, pergunta primeiro: parar e fechar, continuar em segundo plano, ou
fechar na hora (um download interrompido no meio continua de onde parou na próxima vez).

A janela do Hoard é desenhada pelo Microsoft Edge WebView2, a parte do Windows que mostra páginas da web dentro de aplicativos. Ele
vem com o Windows 11 e se mantém atualizado no Windows 10, então não há nada para instalar.

### Se o Windows disser que protegeu o computador

**Como é o aviso:** uma caixa azul, "O Windows protegeu o computador. O Microsoft Defender SmartScreen impediu a inicialização de
um aplicativo não reconhecido", com um botão **Não executar**.

**Por que ele aparece:** o SmartScreen avisa sobre qualquer programa que pouca gente baixou ainda, e cada versão nova do Hoard é
nova para ele por um tempo depois que sai. Não quer dizer que algo foi encontrado no arquivo.

**Como seguir em frente:** escolha **Mais informações**. A caixa então mostra o fornecedor: o Hoard tem assinatura de código, então
aparece o nome de quem mantém o Hoard. Escolha **Executar assim mesmo**.

**Como conferir se é mesmo o Hoard:** se a caixa disser **Fornecedor: Fornecedor desconhecido**, não execute: o instalador do próprio
Hoard sempre leva a assinatura de quem o mantém. Baixe de novo da
[versão mais recente](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest). Para outros jeitos de conferir um
arquivo, veja [Como conferir um download](#como-conferir-um-download).

### Como atualizar

Em **Configurações**, em **Atualizações do Hoard**, escolha **Verificar agora**. Quando houver uma versão mais nova, escolha
**Atualizar para** ela: o Hoard fecha (um download em andamento continua na próxima vez), baixa o instalador da versão nova,
instala e abre de novo. O instalador só é aceito se levar a assinatura da chave do próprio Hoard, que vem dentro do Hoard, então
nada mais pode ser instalado no lugar dele. O Hoard não se atualiza no meio de uma recarga ou de um download: espere terminar, ou
use **Parar**.

**Procurar atualizações automaticamente** (ligado, a menos que você desligue) faz o Hoard perguntar ao GitHub, em segundo plano,
cada vez que ele abre e uma vez por dia enquanto está aberto; uma versão mais nova aparece então como **Atualizar para** no alto
da página, ao lado da versão do Hoard. Essa consulta não envia nada ao GitHub além do próprio pedido: veja
[Segurança e privacidade](Segurança-e-privacidade).

Você também pode executar o instalador mais novo por conta própria, por cima deste. Uma atualização troca os arquivos do
programa, então nada da versão antiga fica para trás.

Suas configurações, sua biblioteca, seus logins e suas tags ficam na mesma pasta do programa, e seus arquivos, na sua pasta de
downloads, mas instalar, atualizar e desinstalar só mexem nos arquivos do próprio programa.

### Como desinstalar

Use **Configurações › Aplicativos** no Windows, como em qualquer outro aplicativo. Isso remove só o programa (a opção dele de apagar os
dados do aplicativo remove só o cache da janela). Para remover tudo o que o Hoard guarda, veja
[Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas#como-apagar-tudo).

### Como conferir um download

Você não precisa fazer nada disto para usar o Hoard. Está aqui para quem quer ter certeza de que um arquivo é o que quem mantém o
Hoard publicou, sem alterações.

- **O jeito mais simples:** baixe só das
  [versões do Hoard no GitHub](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) ou com os botões de
  download do [site do Hoard](https://hoard.furryup.link/pt-br/#download). No Windows, o fornecedor do instalador (no aviso acima, ou nas
  **Propriedades** do arquivo, na aba **Assinaturas Digitais**) é quem mantém o Hoard.
- **Uma verificação de vírus:** todo arquivo passa pelo VirusTotal antes de uma versão ser publicada, e as notas da versão têm o
  link do relatório de cada arquivo. O aplicativo do Hoard para Mac não é assinado pela Apple, e um programa recém-assinado ainda
  tem pouca reputação, então um ou dois antivírus podem marcar algum por engano de vez em quando; o relatório mostra quais, e cada
  versão é conferida à mão antes de ser publicada mesmo assim.
- **A impressão digital do arquivo:** cada versão lista uma impressão digital SHA-256 de cada arquivo, uma sequência longa de letras
  e números que muda se um único byte do arquivo mudar. Elas estão na página da versão, em
  `SHA256SUMS-windows-x86_64.txt` (o instalador do Windows), `SHA256SUMS-macos-apple-silicon.txt` e
  `SHA256SUMS-macos-intel.txt` (os arquivos para Mac), `SHA256SUMS-linux-x86_64.txt` (o AppImage e o .deb),
  `SHA256SUMS-flatpak.txt` (o Flatpak) e `SHA256SUMS.txt` (o zip do código-fonte). Para ver a do seu arquivo: no Windows, abra o
  **PowerShell** pelo menu Iniciar, digite `Get-FileHash ` (com um espaço no fim), arraste o arquivo baixado para a janela e
  aperte Enter; no Mac, abra o **Terminal**, digite `shasum -a 256 ` e arraste o arquivo; no Linux, use `sha256sum` do mesmo
  jeito. A sequência que aparece deve ser a listada para aquele arquivo (com letras maiúsculas ou não).
- **Como ele foi feito:** toda versão é montada pelo GitHub Actions direto deste repositório, com um registro assinado de como. Com
  o [GitHub CLI](https://cli.github.com/),
  `gh attestation verify <file> -R Soloflighter1010/Hoard-Asset-Manager` confere um arquivo com esse registro.

## macOS

O Hoard roda no macOS 11 (Big Sur) ou mais novo.

1. Baixe a imagem de disco para o seu Mac da
   [versão mais recente](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest):
   **`Hoard-<version>-macos-apple-silicon.dmg`** para um Mac com chip da série M, ou
   **`Hoard-<version>-macos-intel.dmg`** para um Mac Intel. (Menu Apple › **Sobre Este Mac** diz qual: "Chip Apple
   M…" ou "Processador … Intel".)
2. Abra-a e arraste o **Hoard** para **Aplicativos**.
3. Abra o Hoard em Aplicativos. Na primeira vez, o macOS o impede de abrir. Isso é esperado, e você pode seguir em frente: veja
   [Se o macOS disser que o Hoard não pode ser aberto](#se-o-macos-disser-que-o-hoard-não-pode-ser-aberto). Depois disso, ele abre em uma
   janela própria, e um assistente de configuração curto acompanha você no resto: veja [Primeiros passos](Primeiros-passos).

Na primeira vez que o navegador do Hoard entra em uma loja, o macOS pergunta se ele pode usar as Chaves (onde o Mac guarda
senhas). Escolha **Sempre Permitir**. O navegador do Hoard (Chromium, cerca de 150 MB) é baixado uma vez só, em
`~/Library/Caches/ms-playwright`.

### Se o macOS disser que o Hoard não pode ser aberto

**Como é o aviso:** uma caixa que diz **"Hoard" Não Foi Aberto**, ou que a Apple **não pôde verificar** se o Hoard está livre de
malware, com **OK** e **Mover para o Lixo**.

**Por que ele aparece:** o macOS diz isso de todo aplicativo que não é assinado pela Apple. O Hoard ainda não é (a Apple cobra por
isso todo ano). Não quer dizer que algo foi encontrado no aplicativo.

**Como seguir em frente:** escolha **OK** (não Mover para o Lixo). Abra **Ajustes do Sistema › Privacidade e Segurança**, role até a
mensagem sobre o Hoard e escolha **Abrir Mesmo Assim**; confirme se o macOS perguntar. Ele não vai mais impedir esta versão.

**Como conferir se é mesmo o Hoard:** baixe-o só da
[versão mais recente](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) ou do
[site do Hoard](https://hoard.furryup.link/pt-br/#download). Para saber mais, veja [Como conferir um download](#como-conferir-um-download).

**Como atualizar:** **Configurações › Atualizações do Hoard** e depois **Atualizar para** a versão mais nova, como no Windows: o
Hoard a baixa, só a aceita se levar a assinatura do Hoard, troca o aplicativo em Aplicativos e o abre de novo.
**Como desinstalar:** arraste o **Hoard** de Aplicativos para o Lixo. Suas configurações, sua biblioteca, seus logins e suas tags ficam em
`~/Library/Application Support/Hoard`, e continuam lá até você apagar (veja
[Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas#como-apagar-tudo)).

## Linux

O Hoard para Linux é para computadores x86_64 (Intel e AMD), de três jeitos:

- **O AppImage** (`Hoard-<version>-linux-x86_64.AppImage`): um arquivo só, que roda na maioria dos sistemas Linux. Nas
  **Propriedades** do arquivo, permita que ele seja executado como programa e depois abra-o. Ele se atualiza sozinho.
- **O .deb** (`Hoard-<version>-linux-amd64.deb`), para Debian, Ubuntu e parentes: abra-o com a sua central de programas. Ele se
  atualiza sozinho, pedindo a sua senha para instalar a atualização.
- **O Flatpak** (`Hoard-<version>-linux-x86_64.flatpak`), abaixo: fica separado do resto do seu sistema (em uma área isolada).

A janela do Hoard usa o WebKitGTK (a parte das áreas de trabalho Linux que mostra páginas da web dentro de aplicativos), que o .deb
instala junto, o AppImage carrega dentro de si e o Flatpak recebe com o runtime dele. Cada um guarda configurações, biblioteca,
logins e tags em `~/.local/share/Hoard`, como todo Hoard para Linux, então a biblioteca de um passa para o outro, e o Hoard for
Unity a encontra.

Seus logins precisam de um chaveiro, o lugar em que a sua área de trabalho guarda senhas: o GNOME Keyring, o KeePassXC com o
Serviço de Segredos (Secret Service) ligado, ou o KWallet. A maioria das áreas de trabalho já tem um.

### O Flatpak

A maioria dos sistemas Linux para computador já tem o Flatpak; se o seu não tiver, veja
[flatpak.org/setup](https://flatpak.org/setup/).

1. Baixe **`Hoard-<version>-linux-x86_64.flatpak`** da
   [versão mais recente](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest).
2. Abra-o com a sua central de programas (GNOME Programas, KDE Discover), ou instale-o por um terminal:

   ```
   flatpak install --user Hoard-<version>-linux-x86_64.flatpak
   ```

   O Hoard roda no runtime do GNOME, que o Flatpak busca no [Flathub](https://flathub.org/). Se ele disser que não encontra
   `org.gnome.Platform`, adicione o Flathub uma vez e tente de novo:
   `flatpak remote-add --if-not-exists --user flathub https://dl.flathub.org/repo/flathub.flatpakrepo`
3. Abra o **Hoard** pelo menu de aplicativos. Ele abre em uma janela própria, e um assistente de configuração curto acompanha você
   no resto: veja [Primeiros passos](Primeiros-passos).

O Flatpak pode usar a rede, mostrar a janela dele, o seu chaveiro (para os logins), a sua pasta pessoal e as unidades removíveis (para
a pasta de downloads), e mais nada. O navegador do Hoard (Chromium, cerca de 150 MB) é baixado uma vez só, em
`~/.var/app/io.github.soloflighter1010.Hoard/cache`.

**Como atualizar:** quando **Configurações › Atualizações do Hoard** disser que há uma versão mais nova, baixe o `.flatpak` dela e
abra-o como acima; ele substitui o antigo. **Como desinstalar:** remova o Hoard na sua central de programas. Isso deixa suas
configurações e sua biblioteca; veja [Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas#como-apagar-tudo) para remover
também essas.

## A partir do código-fonte (Windows, macOS, Linux)

1. Instale o [Python 3.10 ou mais novo](https://www.python.org/downloads/).
2. Baixe `Hoard-<version>.zip` da
   [versão mais recente](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) e extraia-o em um lugar seu.
3. Execute `Hoard.bat` (Windows) ou `./run.sh` (macOS e Linux).

A primeira execução cria um ambiente Python particular nessa pasta, conferindo cada pacote com uma impressão digital registrada
antes, então um pacote adulterado não é instalado. No Windows, a configuração também faz com que só a sua conta possa mudar a
pasta.

A partir do código-fonte, o Hoard abre no seu navegador, e não em uma janela própria. Encerre-o em **Configurações**, com
**Encerrar o Hoard**, ou só feche as páginas dele: ele para sozinho alguns minutos depois que a última fecha.

Os logins das lojas usam o Microsoft Edge no Windows, e o navegador do próprio Hoard nos outros sistemas ou sem o Edge: uma cópia
do Chromium em uma versão fixa, com cerca de 150 MB, baixada uma vez só.

- O **macOS** pergunta uma vez se o navegador do Hoard pode usar as Chaves. Escolha **Sempre Permitir**.
- O **Linux** precisa de um chaveiro para proteger os seus logins: o GNOME Keyring, o KeePassXC com o Serviço de Segredos (Secret
  Service) ligado, ou o KWallet. Veja [Lojas](Lojas#como-entrar) para computadores sem área de trabalho. Se o navegador não abrir,
  execute `.venv/bin/python -m playwright install-deps chromium` na pasta do Hoard.

## Como passar para o novo Hoard

Só para quem tem o Hoard 5.1, ou uma beta da 5.2.0 anterior à beta 6. Esses Hoards foram feitos de outro jeito e não conseguem se
atualizar para o Hoard de hoje, então o antigo precisa sair primeiro, ou você ficaria com dois Hoards. Um Hoard mais novo se atualiza
sozinho.

1. Desinstale o Hoard que você tem:
   - **Windows:** Configurações do Windows › Aplicativos › Aplicativos instalados › Hoard › Desinstalar.
   - **macOS:** encerre o Hoard e mova-o de Aplicativos para o Lixo.
   - **Linux (Flatpak):** nada para desinstalar: o novo Flatpak é instalado por cima do antigo (para o Flatpak, é o mesmo
     aplicativo). Se preferir o AppImage ou o .deb, remova antes o Flatpak na sua central de programas.
   - **A partir do código-fonte:** não há nada para desinstalar.
2. Baixe o novo Hoard para o seu computador da
   [versão mais recente](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest) e instale-o como acima.

Sua biblioteca, suas configurações, seus logins e seus downloads ficam onde estão: desinstalar remove só o programa, e o novo Hoard
os encontra como o antigo encontrava.

![O aviso no alto do Hoard sobre passar para o novo Hoard](https://hoard.furryup.link/img/docs/moving-note-pt-BR.webp)

1. **Como** abre esta página.
2. **Entendi** guarda o aviso.

## Quem vem do Hoard 1.x

Seus logins e suas tags passam sozinhos. A etapa **Já usou o Hoard antes?** do assistente de configuração traz a sua lista da biblioteca e
a pasta de downloads: escolha a pasta de onde você rodava a 1.x. Também há um comando para isso: veja
[Linha de comando](Linha-de-comando).
