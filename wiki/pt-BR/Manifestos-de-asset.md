<!-- Translated from Asset-Manifests (English 41b6804832f7). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Asset-Manifests">English</a> · <a href="アセットマニフェスト">日本語</a> · <a href="에셋-매니페스트">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

Um manifesto de asset é um arquivo pequeno, `asset-manifest.json`, no topo da pasta ou do zip que um criador vende. Ele diz o que o
produto é: o nome, o criador, a versão, os avatares em que serve e do que precisa. O Hoard o lê, então ninguém precisa digitar nada
disso, e qualquer outra ferramenta pode ler o mesmo arquivo. O formato é aberto:
[docs/ASSET-MANIFEST.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/ASSET-MANIFEST.md) (em inglês).

## Como adicionar algo que tem um

O Hoard lê manifestos de asset desde a 6.0.

1. Em **Local**, escolha [**Adicionar os seus**](Seus-próprios-pacotes#como-adicionar-algo), depois a pasta ou o zip do produto. (Soltá-lo na janela
   ou colocá-lo na sua pasta de sincronização também funciona.)
2. O Hoard preenche o nome, o criador, a imagem, as tags e o link para a página da loja com o que o manifesto diz. O que você mesmo digitar vale
   mais.
3. Os detalhes dele dizem **Hoard ready**, com a versão e do que ele precisa, e quais dessas coisas você já tem.

Um manifesto com um erro é deixado de lado, e o produto é adicionado como de costume. `hoard-server manifest <folder or zip>` diz o que há de
errado com ele. O Hoard lê o arquivo no seu computador e nunca abre os links que há nele.

## Como fazer um

Para algo que você vende ou dá:

- **No site:** [o criador de manifestos](https://hoard.furryup.link/pt-br/manifest.html). Escolha a sua pasta ou zip, preencha o que ele é e salve o arquivo.
  Ele funciona no seu navegador e não envia nada. Há um produto de exemplo para começar.
- **No Hoard:** **Fazer um manifesto de asset…**, no **Menu**. Ele salva o arquivo na pasta para você.
- **Pela página do seu produto:** [a extensão do navegador](#a-extensão-do-navegador).
- **À mão:** copie isto, e mude para o seu.

```json
{
  "schema_version": 1,
  "asset_id": "example-creator.cyberpunk-jacket",
  "name": "Cyberpunk Jacket",
  "creator": "Example Creator",
  "version": "2.4.0",
  "category": "Clothing",
  "compatible_avatars": ["Novabeast", "Rexouium"],
  "store_links": {"booth": "https://booth.pm/en/items/1234567"},
  "dependencies": ["Poiyomi Toon Shader"],
  "thumbnail": "preview.png",
  "files": ["CyberpunkJacket.unitypackage"]
}
```

Coloque o `asset-manifest.json` no topo da pasta ou do zip, ao lado dos arquivos que ele lista, e venda como sempre. Quando está tudo certo, o criador de
manifestos do site dá a você o selo **Hoard Ready** para a página do seu produto.

## A extensão do navegador

Para criadores. Ela começa um manifesto a partir da página do seu próprio produto, então você não digita o que a página já diz. Abra a página no Booth, no
Gumroad, no Payhip ou no itch.io e clique no botão do Hoard na barra de ferramentas. Um guia se abre ao lado com o nome do produto, o seu nome e o link
preenchidos, e a versão, se a página a disser. Você escolhe os seus arquivos, confere e salva.

Ela só lê a página em que você clica no botão dela, e não envia nada a lugar nenhum. Ela não está na Chrome Web Store nem no site de extensões do Firefox, então
você mesmo a adiciona:

### Chrome, Edge, Brave, Opera e Vivaldi

1. [Baixe para o Chrome](https://hoard.furryup.link/extension/hoard-asset-manifest-chrome.zip) e extraia o zip para uma pasta que você vai manter.
2. Abra `chrome://extensions` (no Edge, `edge://extensions`) e ligue o **Modo do desenvolvedor**.
3. Escolha **Carregar sem compactação** e a pasta.
4. Fixe **Hoard asset manifest** pelo menu de quebra-cabeça da barra de ferramentas.

### Firefox

1. [Baixe para o Firefox](https://hoard.furryup.link/extension/hoard-asset-manifest-firefox.zip) (versão 128 ou mais nova). Deixe-o zipado.
2. Abra `about:debugging#/runtime/this-firefox`.
3. Escolha **Carregar extensão temporária…** e o zip. O Firefox a mantém até você fechar o Firefox.
