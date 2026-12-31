<!-- Translated from Hoard-and-Other-Tools (English 3dd11bbc96cd). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Hoard-and-Other-Tools">English</a> · <a href="Hoardとほかのツール">日本語</a> · <a href="Hoard와-다른-도구">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O Hoard não é a única ferramenta que os criadores do VRChat usam. Três outras são as mais citadas: o **Creator Companion** (VCC), do próprio VRChat, o **ALCOM** e o
**KonoAsset**. Cada uma faz um trabalho diferente, e muita gente usa mais de uma:

- **O Creator Companion** é a ferramenta oficial do VRChat para projetos do Unity e os pacotes deles (o SDK do VRChat, e pacotes de repositórios de outras pessoas).
- **O ALCOM** é uma alternativa rápida e de código aberto ao Creator Companion, para Windows, macOS e Linux.
- **O KonoAsset** organiza os assets do VRChat que você já baixou, por tipo, categoria, tag e o avatar em que servem.
- **O Hoard** organiza os assets nas pastas que você já tem, cuida dos seus projetos do Unity, e pode listar, baixar e atualizar o que você comprou nas lojas.

Eles funcionam juntos. Os Projetos do Hoard mantêm a mesma lista do Creator Companion e do ALCOM, então um projeto criado em um aparece nos outros.

## Lado a lado

O que cada um faz, segundo a própria documentação, em novembro de 2026. As ferramentas mudam, então confira as páginas delas, no fim desta.

| | Hoard | Creator Companion | ALCOM | KonoAsset |
|---|---|---|---|---|
| **Para que serve** | Tudo o que você tem: achado nas suas pastas, ou comprado e baixado, e colocado em projetos | Os projetos do Unity do VRChat e os pacotes deles | O trabalho do Creator Companion, mais rápido, em mais sistemas | Organizar os assets que você baixou |
| **Arquivos que você já tem** | Lista as suas pastas onde elas estão, ou as copia; uma pasta de sincronização; **Adicionar ao Hoard** ao clicar com o botão direito; olha dentro de um .zip ou .unitypackage | Não | Não | Copia o que você adiciona (arrastar e soltar; um .zip é descompactado) |
| **Suas lojas** | Lê o que você tem no Booth, no Gumroad, no Payhip e no itch.io: com o seu login, ou de páginas que você salvou (não do Jinxxy, desde a 5.2.1) | Não | Não | Preenche os detalhes de um produto pelo link dele no BOOTH |
| **Downloads e atualizações** | Baixa o que é novo e o que mudou, guardando a versão anterior (os do Payhip são listados, e você os baixa lá) | Pacotes de repositórios VPM | Pacotes de repositórios VPM, vários de uma vez, com as mudanças de cada um | Não: você adiciona o que baixou (arrastar e soltar; um .zip é descompactado) |
| **Organização** | Pastas, tags (suas e dos criadores), tipos, conjuntos que você pode compartilhar, listas de desejos com os preços, uma busca com prefixos | Não | Não | Tipos, categorias, tags, notas e dependências; busca pelo avatar em que um asset serve |
| **Projetos do Unity** | Cria um (com os modelos do VRChat, ou em branco) com produtos da sua biblioteca; pacotes e repositórios; backup; controle de versão com Git | Cria um a partir de um modelo, adiciona os seus, migra, faz backup; pacotes; repositórios de outras pessoas (desde a 2.1.0) | Cria um a partir de um modelo (e de modelos seus, desde a 1.1.0), faz backup, muda a versão do Unity, migra; pacotes e repositórios | Não |
| **No Unity** | O Hoard for Unity: a sua biblioteca em uma janela, importando produtos e conjuntos, e os créditos deles | O SDK do VRChat | Não | Não |
| **Sistemas** | Windows, macOS e Linux | Windows 10 e 11 (no macOS e no Linux, uma parte dele pela linha de comando) | Windows, macOS e Linux (o Linux com o apoio da comunidade) | Windows 10 e 11 |
| **Idiomas** | Inglês, japonês, coreano, português (Brasil) | Inglês | Inglês, japonês, coreano, alemão, francês, chinês (simplificado e tradicional) | Japonês, inglês, chinês (simplificado) |
| **Preço** | Gratuito | Gratuito | Gratuito | Gratuito |
| **Código** | Código aberto (licença MIT) | Do próprio VRChat, não é de código aberto | Código aberto (licença MIT) | Código aberto (licença MIT) |

## Qual usar

- **Só quer fazer avatares ou mundos, com os pacotes do VRChat?** O Creator Companion é a ferramenta do próprio VRChat, e a documentação dele é onde o VRChat explica como começar.
- **O mesmo, mas mais rápido, ou em um Mac ou no Linux?** O ALCOM faz o trabalho do Creator Companion com as mesmas configurações, então dá para ir e voltar entre os dois.
- **Quer organizar o que baixou à mão, com notas e os avatares em que serve?** O KonoAsset é feito para isso. O Hoard também faz, e deixa os seus arquivos nas pastas em que estão.
- **Vai trocar o KonoAsset pelo Hoard?** **Trazer do KonoAsset...**, em Configurações, traz a biblioteca dele (5.2.0 beta 5): ligada à sua biblioteca do Hoard pelo item do BOOTH, e o resto como produtos do Local deixados onde estão, com as tags e os memos. Veja
  [Seus próprios pacotes](Seus-próprios-pacotes#do-konoasset).
- **Vai trocar o BB's Library Manager?** **Trazer do BB's Library Manager...**, no mesmo lugar, faz o mesmo com a biblioteca dele (5.2.0 beta 13), com as tags e a imagem de cada produto e a página de onde veio. Veja
  [Seus próprios pacotes](Seus-próprios-pacotes#do-bbs-library-manager).
- **Tem arquivos espalhados pelas suas unidades, uns feitos por você, outros comprados, e quer um lugar só para encontrá-los?** Esse é o Hoard. Ele também pode baixar o que você comprou em várias lojas e manter tudo atualizado. Ele coloca os seus produtos em projetos, e os Projetos dele usam a
  mesma lista do Creator Companion e do ALCOM.

## As páginas deles

- Creator Companion: [vcc.docs.vrchat.com](https://vcc.docs.vrchat.com/)
- ALCOM: [vrc-get.anatawa12.com/alcom](https://vrc-get.anatawa12.com/alcom) e [o código dele no GitHub](https://github.com/vrc-get/vrc-get)
- KonoAsset: [a página dele no BOOTH](https://silolab.booth.pm/items/6641548) e [o código dele no GitHub](https://github.com/siloneco/KonoAsset)

Algo aqui está desatualizado, ou não é justo com um deles? [Conte para nós](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new/choose) e nós corrigimos.
