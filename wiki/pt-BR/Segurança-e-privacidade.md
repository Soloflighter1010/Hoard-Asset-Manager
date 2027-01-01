<!-- Translated from Security-and-Privacy (English f4a1a37759b8). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Security-and-Privacy">English</a> · <a href="セキュリティとプライバシー">日本語</a> · <a href="보안과-개인정보">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

Em palavras simples, isto é o que protege você. Os detalhes técnicos estão em
[SECURITY.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/SECURITY.md), e o que o Hoard guarda está em
[PRIVACY.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/PRIVACY.md) (os dois em inglês).

## As suas contas nas lojas

- **O Hoard nunca vê as suas senhas.** Você entra na página da própria loja. O Hoard só guarda o passe de "continuar conectado" que a loja entrega, o mesmo que o seu navegador
  guarda.
- **Esse passe é trancado pelo seu computador.** Ele é criptografado com a sua conta do Windows, as Chaves do seu Mac ou o seu chaveiro do Linux, então copiar os arquivos do Hoard
  para outro computador não dá acesso a ninguém.
- **Cada loja fica separada.** O seu login do Booth e o do Gumroad nunca se misturam.
- **Sair é sair de verdade**, e os itens daquela loja deixam a sua biblioteca. Veja [Lojas](Lojas#como-sair).

## O seu computador

- **Só a janela do próprio Hoard pode usar o Hoard.** Todo pedido da sua biblioteca, de downloads, de imagens ou de uma ação precisa de uma chave que é nova cada vez que o Hoard abre, mesmo
  vindo do seu próprio computador, então outros programas e as contas de outras pessoas em um computador compartilhado não podem usá-lo. O Hoard abre a janela dele com um link de uso único que a
  página troca pela chave, então a chave nunca aparece onde outro programa poderia lê-la.
- **As proteções do próprio Windows continuam ligadas.** O Hoard não instala nenhum driver, então funciona com a Integridade da memória (Isolamento do núcleo) ligada; os programas dele são assinados
  para o Controle Inteligente de Aplicativos; e ele não precisa de um TPM: os logins e as chaves ficam protegidos pela sua conta do Windows de qualquer jeito. Veja
  [Solução de problemas](Solução-de-problemas#controle-inteligente-de-aplicativos-integridade-da-memória-e-tpm-windows-11).
- **Compartilhar com os seus outros aparelhos fica desligado** até você ligar, e aí precisa de uma conexão segura e da chave. Veja [O Hoard em outros aparelhos](O-Hoard-em-outros-aparelhos).
- **Sites não podem usar o Hoard contra você.** Outros sites não conseguem ler as páginas do Hoard, apertar os botões dele nem mostrá-lo dentro das páginas deles.
- **Nada de uma loja pode rodar no seu computador.** Nomes, links e imagens das lojas são mostrados como texto simples e imagens comuns, nunca como código. As páginas salvas que você importa são lidas com
  os scripts desligados.
- **Os downloads só vão para onde devem.** Cada pedido a uma loja é conferido em cada passo: só conexões seguras, nunca para o seu computador ou a sua rede de casa, e o seu login de uma loja só vai para
  aquela loja, nunca para os servidores que hospedam os arquivos dela.

## Os seus arquivos

- **Os downloads ficam na sua pasta de downloads,** seja o que for que uma loja envie ou um registro diga.
- **Nomes de arquivo não podem fingir ser outra coisa.** Caracteres invisíveis que poderiam fazer o nome de um programa parecer o de uma imagem são removidos.
- **Os botões das lojas só levam à loja de verdade.** Um botão **Abrir no Booth** só pode abrir booth.pm.
- **Adulteração é percebida.** O Hoard lacra cada registro que escreve. Veja [Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas#lacres).
- **Um download pela metade nunca é emendado no arquivo errado.** Veja [Seus downloads](Seus-downloads#como-continuar-um-download).

## O próprio Hoard

- **O que é instalado é conferido.** Cada pacote é comparado com uma impressão digital registrada antes.
- **As versões são feitas às claras,** pelo GitHub, a partir do código-fonte, com somas de verificação e um registro assinado de como foram feitas. Veja [Como instalar o Hoard](Como-instalar-o-Hoard#como-conferir-um-download).
- **Cada mudança passa por testes de segurança** automáticos antes de ser lançada.

## A sua privacidade

- **Nada é enviado a quem desenvolve o Hoard,** a não ser que você queira. Sem contas, sem rastreamento, sem anúncios e sem estatísticas, a não ser que você ligue **Compartilhar contagens anônimas** em Configurações: uma
  vez por dia, três números (a versão, o mês em que o Hoard foi instalado e de quantos assets ele cuida, arredondado para dezenas), sem ID, para a página [O Hoard em números](https://hoard.furryup.link/pt-br/stats.html) do
  site. O Hoard só fala com as lojas que você usa, os servidores que hospedam as imagens delas, o GitHub quando procura atualizações (quando você pede, e cada vez que abre e uma vez por dia enquanto está aberto, a não ser que
  você desligue isso), a página de um produto em uma loja quando você adiciona um produto a um conjunto ou lista de desejos pelo link (como qualquer pessoa a vê, sem o seu login), um site de fotos quando você adiciona uma
  [foto](Conjuntos#fotos) de um conjunto pela página dela lá, e o servidor de compartilhamento do Hoard quando você cria ou abre um [link curto](Conjuntos#links-curtos) de um conjunto, que ele não consegue ler: o conjunto é trancado antes
  no seu computador. O criador de temas do site também fala com ele, só quando você copia um link para o seu tema ou abre um (6.0), e o tema é trancado antes na página, do mesmo jeito.
- **As notificações pelo Apprise só vão para onde você diz** (5.2.0, desligadas até você adicionar um endereço em Configurações). O Hoard envia as notícias que você marca aos serviços cujos endereços você deu, diretamente (ao seu
  próprio ntfy na sua rede também). Os endereços levam os tokens desses serviços, então são guardados como as chaves de API: o Windows os criptografa com a sua conta, o macOS os guarda nas suas Chaves, o Linux no seu
  chaveiro. As notícias sobre a sua biblioteca dizem quantos (3 produtos novos, uma tarefa pronta), nunca o nome de um produto. Uma queda de preço nas suas listas de desejos diz o nome do produto, com os preços, a imagem e o link da
  loja, a não ser que você marque **Só quantidades**, que envia apenas quantos.
- **As atualizações são conferidas antes de instalar.** A janela do Hoard só instala uma atualização cuja assinatura corresponde à chave que vem nela, com a qual só o processo de lançamento do Hoard pode assinar.
- **Ele funciona sem internet** para tudo, menos recarregar, entrar e baixar.
- **O Hoard não usa IA,** e os seus dados nunca vão para uma. (Ele foi escrito em grande parte com um assistente de IA: veja [AI-DISCLOSURE.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/AI-DISCLOSURE.md), em
  inglês.)

## Do que nenhum aplicativo pode proteger você

- **Um vírus que já está no seu computador.** Um vírus rodando como você poderia usar as lojas em que você entrou como você mesmo. Mantenha o seu computador atualizado e verificado.
- **Alguém com acesso de administrador** ao seu computador.
- **Problemas nos sites das próprias lojas.**

A biblioteca oculta é uma tela de privacidade para o Hoard, não criptografia: veja [Sua biblioteca](Sua-biblioteca#a-biblioteca-oculta).

## Como relatar um problema de segurança

Por favor, não abra uma issue pública. Na [aba Security](https://github.com/Soloflighter1010/Hoard-Asset-Manager/security) do repositório, escolha **Report a vulnerability**: só quem mantém o Hoard a vê. Como as revisões anteriores foram
tratadas está em [docs/security-review-2.3.1-response.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/security-review-2.3.1-response.md) (em inglês).
