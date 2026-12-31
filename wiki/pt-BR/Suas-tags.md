<!-- Translated from Tags (English df3d60c17e74). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Tags">English</a> · <a href="タグ">日本語</a> · <a href="태그">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O Hoard tem dois tipos de tag:

- **Suas tags**, que você cria e coloca nos itens.
- **Tags sugeridas**: palavras que aparecem no nome de vários itens (`FoxyHoodie v2` dá `foxy` e `hoodie`), sem as palavras de enchimento
  e os números de versão.

As tags funcionam igual na Biblioteca e nos Downloads, e as duas usam o mesmo conjunto: marque algo em uma e está marcado na outra. Filtre
por qualquer tag na barra lateral; os filtros se somam.

## Como marcar

- **Um item:** abra-o e digite uma tag em **Tags**, ou clique em uma sugestão para adicioná-la. Remova uma tag com o **×** ao lado dela.
  Uma tag que você adiciona vale para todas as cópias daquele produto que você tem em outras lojas.
- **As tags do criador** (5.2.0): no Booth e no itch.io, as tags que um criador deu a um produto na página da loja aparecem nos detalhes,
  abaixo das sugestões: clique em uma para torná-la sua nele. Elas também estão entre as tags sugeridas ao lado da grade, para filtrar, e a
  busca as encontra (`tag:`). Elas nunca mudam as suas próprias tags. O Hoard lê as páginas de alguns produtos cada vez que lê uma loja, até
  ter lido cada uma uma vez; desligue isso em [Configurações](Configurações) (**Tags das lojas**). As páginas de produto do Gumroad e do Payhip não
  mostram as tags.
- **Muitos itens:** escolha-os (marque as caixas, use Ctrl ou Shift com o clique, ou **Selecionar** e depois clique; ou **Selecionar todos os
  exibidos** depois de filtrar, por exemplo por um criador) e então **Tags** na barra da seleção, ou o botão direito: **Adicionar uma tag** ou
  **Remover uma tag**.

## O painel Tags

**Tags** (no **Menu**, no alto à direita) abre uma lista de todas as suas tags e das sugestões:

![O painel Tags, com as sugestões do Hoard](https://hoard.furryup.link/img/docs/tags-pt-BR.webp)

1. Digite uma tag nova e escolha **Criar**.
2. **Manter** torna uma sugestão uma tag sua.
3. **Ocultar** tira uma sugestão da frente.

- **Manter** uma sugestão faz dela uma tag sua em todo item cujo nome tenha aquela palavra, incluindo os que você comprar depois. **Ocultar**
  faz com que ela não seja mais sugerida.
- **Renomear** muda o nome de uma tag. Dar a ela o nome de uma tag que já existe junta as duas.
- **Nomes que correspondem** dá a qualquer tag esse reconhecimento automático, e **Apagar** remove uma tag.

## Tipos de produto

O que um produto é (**Avatar**, **Roupa**, **Acessório**, **Cabelo**, **Textura**, **Shader**, **Gimmick**, **Script**, **Ferramenta**,
**Animação**, **Mundo** ou **Outro**) é um campo próprio, não uma tag (5.2.0). O Hoard adivinha pelo nome do produto e pelas tags do criador na
loja. Defina você mesmo nos detalhes de um produto, em **Tipo de produto**; **Deixar o Hoard adivinhar** volta atrás. Filtre por ele com **Tipo
de produto**, ao lado da grade, ou busque por `type:avatar`. [Combinar](Conjuntos#combinar) escolhe por ele. Suas tags ficam para as suas
próprias palavras.

As tags não têm mais tipos próprios. Desde a 5.0, uma tag podia dizer do que tratava (**Avatar**, **Roupa**...); na primeira vez que o Hoard abriu
depois dessa mudança, cada tipo que você tinha dado a uma tag virou o tipo de produto dos produtos com aquela tag (à mão, ou pela palavra
reconhecida), onde você ainda não tinha definido um, então nada do que você definiu se perdeu.

## O que uma tag pode ser

Letras minúsculas, sinais e números de qualquer escrita (então japonês funciona), mais espaços e `- _ . + & '`, até 40 caracteres. O Hoard
ajeita o que você digita para caber nisso.

## Onde as tags ficam

Suas tags ficam em `tags.json`, na pasta particular de dados do Hoard. A pasta de downloads também recebe um `tags.json`, refeito depois de cada
download, que lista quais produtos baixados têm cada tag, para outros programas lerem. Veja
[Onde o Hoard guarda as coisas](Onde-o-Hoard-guarda-as-coisas).

Quando as sugestões aparecem (de quantos itens uma palavra precisa, e quão comum é comum demais) pode ser ajustado no `config.json`: veja
[Configurações](Configurações#configurações-só-no-configjson).
