<!-- Translated from Where-Hoard-Keeps-Things (English ac8133cedb2a). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Where-Hoard-Keeps-Things">English</a> · <a href="Hoardの保存場所">日本語</a> · <a href="Hoard가-저장하는-곳">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O Hoard guarda dois grupos de coisas: os seus downloads, na pasta que você escolhe, e todo o resto em uma pasta de dados particular, que pertence à sua conta de usuário.

## A pasta de dados do Hoard

| Windows | macOS | Linux |
|---|---|---|
| `%LOCALAPPDATA%\Hoard` | `~/Library/Application Support/Hoard` | `~/.local/share/Hoard` |

O Flatpak do Linux também usa `~/.local/share/Hoard` (não uma pasta própria em `~/.var/app`), então ele divide a biblioteca com o Hoard rodado pelo código-fonte, e o Hoard for Unity a encontra. Só a cópia dele do navegador do Hoard é separada, em
`~/.var/app/io.github.soloflighter1010.Hoard/cache`.

Nada disso sai do seu computador, a não ser que você mesmo compartilhe.

### Configurações e biblioteca

| O quê | Para que serve |
|---|---|
| `metadata.sqlite3` | As suas configurações, a lista da biblioteca, as tags, as marcas, os conjuntos e a maioria dos arquivos `.json` abaixo, juntos em um banco de dados. Uma mudança é salva inteira ou não é salva, mesmo que o Hoard seja parado no meio. Os arquivos `.json` continuam atualizados ao lado dele, como cópias que um Hoard mais antigo consegue ler, então voltar a um mantém a sua biblioteca, e o que ele mudar nelas entra na próxima vez que este Hoard abrir. Feche um antes de abrir o outro |
| `config.json` | As suas configurações. Veja [Configurações](Configurações) |
| `library.json` | A lista da sua biblioteca: nomes, criadores, links e endereços das imagens do que você tem |
| `tags.json` | As suas tags, e o que você define nos detalhes de um produto: o tipo dele, e a sua nota sobre ele |
| `marks.json` | O que você arquivou, ocultou ou removeu, e o PIN e as palavras de recuperação da sua biblioteca oculta, cada um só como um hash lento com sal |
| `sets.json` | Os seus conjuntos: os nomes, as notas e os links das fotos deles, e os produtos de cada um, pelas mesmas chaves que as suas tags usam, com o que cada um é (4.2.0), e o link curto de cada um, se você fez um: a chave dele, e o token que deixa o seu Hoard atualizá-lo ou apagá-lo; e as suas listas de desejos, com o preço de cada produto quando foi lido por último, e o anterior se ele mudou; onde os produtos estão nas fotos, e quando o link curto venceu. Veja [Conjuntos](Conjuntos#listas-de-desejos) |
| `library_folders.json` | Quais produtos cada uma das suas outras pastas da biblioteca tinha quando o Hoard a leu por último, para uma sincronização deixá-los em paz enquanto aquela unidade não está conectada. Veja [Seus downloads](Seus-downloads#pastas-da-biblioteca-em-outras-unidades) |
| `package-needs.json` | Para cada pacote que você baixou, os IDs do que há nele e do que ele usa, para **Do que precisa** saber sem lê-lo de novo |
| `asset-updates.json` | O que o último **Procurar atualizações** encontrou: para cada coisa que você baixou, os arquivos que a loja tem e você ainda não. Veja [Seus downloads](Seus-downloads#como-procurar-atualizações-sem-baixar). Também os produtos cujo download não terminou, com o motivo, até um dar certo: veja [Sua biblioteca](Sua-biblioteca#algo-errado-com-um-produto) |
| `picture-looks.json` | Como são as imagens dos produtos (um hash de 64 bits de cada uma, pelo SHA-256 da imagem), para que cópias de um produto que duas lojas salvaram de jeitos diferentes fiquem empilhadas. Veja [Sua biblioteca](Sua-biblioteca#como-encontrar-as-coisas) |
| `konoasset.json` | Quais assets do KonoAsset você já trouxe, e os produtos que eles viraram, para que trazer de novo adicione só o que é novo. Veja [Seus próprios pacotes](Seus-próprios-pacotes#do-konoasset) |
| `bblm.json` | Quais produtos do BB's Library Manager você já trouxe, e os produtos que eles viraram, para que trazer de novo adicione só o que é novo. Veja [Seus próprios pacotes](Seus-próprios-pacotes#do-bbs-library-manager) |

### Entradas e chaves

| O quê | Para que serve |
|---|---|
| `sign-ins/` | Os seus logins das lojas, uma pasta por loja, criptografados pelo seu sistema operacional. Nunca compartilhe esta pasta |
| `keys/` | No Windows: a sua chave de API do itch.io, criptografada pela sua conta do Windows. (Em um Mac, ela fica nas Chaves; no Linux, no seu chaveiro.) Veja [Lojas](Lojas#itchio) |
| `integrity.key` | A chave com que o Hoard lacra os registros dele (veja [Lacres](#lacres)). Particular da sua conta |
| `sealed-files.json` | Quais registros esta instalação lacrou, para que um lacre retirado seja percebido |

### Imagens

| O quê | Para que serve |
|---|---|
| `cache/thumbs/` | As imagens dos produtos, salvas para a biblioteca funcionar sem internet |
| `cache/inside/` | O que **Ver o conteúdo** leu de um pacote ou zip, com as prévias, dos 40 que você olhou mais recentemente. Veja [Seus downloads](Seus-downloads#a-página-downloads) |
| `set-pictures/` | As imagens que você escolheu para os quadros dos seus conjuntos. Não entram nos backups. Veja [Conjuntos](Conjuntos#a-imagem-dele) |
| `project-pictures/` | As imagens que você escolheu para os quadros dos seus projetos. Não entram nos backups. Veja [Projetos](Projetos#a-lista) |
| `project-scenes/` | As imagens das cenas dos seus projetos, que o [Hoard for Unity](Como-usar-o-Hoard-for-Unity#a-sua-cena-no-quadro-dele) tira quando o Unity fecha, para os quadros deles (6.0 beta 10). Não entram nos backups |
| `local-pictures/` | As imagens que você escolheu para os quadros dos seus próprios pacotes, que o Hoard também copia para o lado deles. Veja [Seus próprios pacotes](Seus-próprios-pacotes#a-imagem-dele) |
| `cache/thumbs/` (fotos dos conjuntos) | As fotos dos seus conjuntos, buscadas nos sites de fotos uma vez para a página do próprio Hoard mostrá-las com o que está marcado nelas, guardadas com as imagens dos produtos. Veja [Conjuntos](Conjuntos#o-que-aparece-em-uma-foto-marcado) |

### Os seus projetos da Unity

| O quê | Para que serve |
|---|---|
| `projects/` | Um relatório pequeno por projeto do Unity em que você abriu a janela do Hoard (Hoard for Unity 0.4.0 e mais novo): o nome e a pasta dele, quais dos seus assets ele usa, e as configurações dos créditos. **Projetos**, no Hoard, os mostra; **Esquecer** apaga um. Veja [Como usar o Hoard for Unity](Como-usar-o-Hoard-for-Unity#os-projetos-no-hoard) |
| `vpm-projects.json` | O que o Hoard anota sobre os projetos em **Projetos**: os seus favoritos, quando você abriu cada um pelo Hoard, e os produtos da sua biblioteca que você colocou em cada um; e quais backups de projetos contam como antigos, e para onde você moveu alguns por último. A lista de projetos em si é a do Creator Companion (abaixo). Veja [Projetos](Projetos) |
| `vpm-presets.json` | As suas predefinições para projetos novos: o modelo, a versão do Unity, os pacotes e os produtos de cada uma. Veja [Projetos](Projetos#predefinições) |
| `unity-projects.json` | Os projetos do Unity da página **Projetos** do Hoard, para o Hoard for Blender listar (6.0 beta 10). Não entra nos backups: o Hoard o escreve de novo. Veja [Como usar o Hoard for Blender](Guia-completo-do-Hoard-for-Blender#os-seus-projetos-do-unity) |

### Logs e relatórios

| O quê | Para que serve |
|---|---|
| `logs/hoard-<date>_<time>.log` | O que o Hoard mostraria em um console, quando roda sem um: o que leu, o que baixou, e os erros (sem senhas, cookies ou conteúdo das páginas). Um para cada vez que o Hoard abre, guardado por 30 dias (os 10 mais novos, não importa a idade); uma vez que escreve mais de 20 MB continua em `-part2`. **Abrir pasta de logs**, em Configurações, abre esta pasta. |
| `logs/projects-<date>_<time>.log` | O log dos Projetos, como o ALCOM e o Creator Companion guardam os deles: o que o Hoard fez com os seus projetos, pacotes e repositórios, e o que deu errado, uma linha para cada coisa, com a hora e o nível. Um para cada vez que o Hoard abre e Projetos tem algo a dizer, com os 30 mais novos guardados. **Logs**, em Projetos, mostra os desta vez. Veja [Projetos](Projetos#logs) |
| `diagnostics/incidents.jsonl` | Um registro local e particular de erros recentes e de onde o Hoard parou, usado para montar relatórios de suporte; ele nunca é enviado sozinho |
| `debug/` | Arquivos para resolver problemas, só quando você roda `debug` ou `probe` |

### O que o Hoard está fazendo, e a janela

| O quê | Para que serve |
|---|---|
| `window/` | O que a própria janela guarda |
| `window-place.json` | O tamanho e o lugar da janela quando você a fechou por último, e se estava maximizada, para ela abrir ali de novo. Apague-o para abrir no tamanho normal, no centro |
| `tasks.json` | A lista de tarefas terminadas da janela Tarefas (as últimas 60): o que cada uma fez, como terminou e o progresso dela. Apague-o, ou use **Limpar**, em Tarefas, para esvaziar a lista |
| `job-queue.json` | As tarefas que esperam a vez em Tarefas, para ainda começarem depois que o Hoard é fechado e aberto de novo. Uma que apaga ou tira algo, entra ou sai de uma loja, move a sua biblioteca ou muda um projeto não começa de novo: Tarefas diz isso, e você a pede outra vez |
| `sync.json` | Quando a última sincronização começou |
| `routine.json` | Quando a verificação de rotina rodou por último, para ela saber quando é a próxima, e quanto ela encontrou que você ainda não olhou |
| `scheduler.json` | O trabalho em segundo plano do Hoard que continua depois de reiniciar: o que estava pausado, até onde foi, e quando roda de novo |
| `store-health.json` | Como cada loja foi da última vez: quando foi lida ou quando algo foi baixado dela por último, se isso deu certo, e, se não, que tipo de problema foi e o nome do próprio erro (nunca uma mensagem, um produto ou um endereço). **Lojas** mostra isso, com **Relatar um problema**. Veja [Lojas](Lojas#quando-não-dá-para-acessar-uma-loja) |
| `update.json` | Quando o Hoard procurou atualizações por último, e a versão mais nova que encontrou |
| `updates/` | O instalador de uma versão nova, baixado e conferido, enquanto o Hoard se atualiza. Apagado quando a atualização está instalada |

### Cópias guardadas quando algo deu errado

| O quê | Para que serve |
|---|---|
| `<name>.json.pre-sqlite-v1` | Cada um desses arquivos como estava quando o Hoard o colocou no `metadata.sqlite3` pela primeira vez, guardado como estava. O Hoard nunca os apaga |
| `metadata.before-recovery-<id>.sqlite3` | O banco de dados como estava, guardado quando o Hoard não conseguiu confirmá-lo (o `integrity.key` dele foi perdido ou trocado) antes de continuar com o que havia nele: os links e as imagens ficam escondidos até você recarregar as suas lojas, e o trabalho automático fica desligado até você ligar de novo |
| `metadata.damaged-<time>.sqlite3` | Um `metadata.sqlite3` que não pôde ser lido de jeito nenhum (danificado no disco, por exemplo), guardado como estava. O Hoard fez um novo com as cópias `.json` ao lado dele, então começou com o que você tinha |
| `<name>.json.legacy-conflict-<time>` | Uma cópia `.json` que outra coisa mudou de um jeito que o Hoard não conseguiu aproveitar (não é JSON válido, por exemplo), guardada como estava |

## Relatórios de suporte

Quando você escolhe **Criar relatório de suporte**, o Hoard escreve um ZIP limpo de dados pessoais em `Documents/Hoard/Support Reports` e abre a pasta com o relatório novo selecionado. Essa pasta fica fora dos dados particulares do Hoard, para o ZIP ser fácil de encontrar e anexar. Os logs completos, os logins, o arquivo da biblioteca e os outros arquivos particulares não são copiados para o ZIP. Confira o relatório antes de anexá-lo a uma issue pública.

## A sua pasta de downloads

Uma pasta `Hoard` nos seus Documentos, a não ser que você tenha escolhido outra em [Configurações](Configurações). Os produtos ficam em pastas `<Store>/<Creator>/<Product>`, e o Hoard guarda os registros dele ao lado:

| O quê | Para que serve |
|---|---|
| `catalog.json` | Cada produto baixado: loja, nome, criador, pasta, página da loja, arquivos e tags. Outros programas, como o [Hoard for Unity](Como-usar-o-Hoard-for-Unity), o leem |
| `tags.json` | Cada tag, e cada tag sugerida, com os produtos que a têm |
| `<product>/asset.json` | Os mesmos detalhes de um produto, na pasta dele |
| `<product>/_thumbnail.*` | A imagem do produto |
| `<Store>/_manifest.json` | O registro do próprio Hoard do que baixou daquela loja e onde. Não o edite |
| `*.part` | Um download que parou no meio. O próximo continua de onde este parou |
| `Payhip/_download-yourself.html` | Deixado por versões anteriores à 2.5.0, que listavam os produtos do Payhip para você mesmo baixar. O Hoard não baixa mais do Payhip (veja [Lojas](Lojas#payhip)), então não escreve nem lê mais esta página: apague-a se quiser |

`catalog.json`, `tags.json` e `asset.json` são escritos para outros programas lerem, e prometem texto limpo, caminhos relativos simples e links só para a loja do próprio produto. O formato exato deles está em
[docs/DATA-FORMATS.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/DATA-FORMATS.md) (em inglês).

## A pasta do Creator Companion

[Projetos](Projetos) usa a mesma lista de projetos, os mesmos repositórios e as mesmas configurações do ALCOM e do VRChat Creator Companion, na pasta deles: `%LOCALAPPDATA%\VRChatCreatorCompanion` no Windows, `~/.local/share/VRChatCreatorCompanion` no macOS e no Linux.

| O quê | O que o Hoard faz com isso |
|---|---|
| `settings.json` | Lê e muda a lista de projetos, os repositórios que você adicionou, as pastas para projetos novos e backups, e se deve oferecer pacotes de pré-lançamento, conforme você muda isso em Projetos. Todo o resto nele fica como está |
| `vcc.liteDb` | O banco de dados do Creator Companion. O Hoard lê o que ele sabe de cada projeto e das suas versões do Unity, e nunca escreve nele |
| `Repos/` | A lista de cada repositório, e os pacotes baixados dele, divididos com o ALCOM para nenhum dos dois baixar um duas vezes |
| `vrc-get/templates/` | Os modelos do ALCOM. **Salvar também para o ALCOM** escreve uma predefinição aqui, como `hoard-<name>-<id>.alcomtemplate` |

## Lacres

Cada registro que o Hoard escreve (cada um no `metadata.sqlite3`, a lista da biblioteca e as marcas, e na pasta de downloads o `_manifest.json` de cada loja, `catalog.json`, `tags.json` e cada `asset.json`) leva um lacre feito com o `integrity.key`. Quando um registro é mudado por algo que não é o Hoard, o lacre mostra isso, e o Hoard:

- avisa você, e guarda uma cópia do arquivo mudado para você olhar (`_manifest.changed-<date>.json`, por exemplo);
- mantém os registros, mas não os links deles, e busca os links na loja de novo na próxima recarga ou sincronização (um `marks.json` editado mantém as suas escolhas, mas perde o PIN da biblioteca oculta).

`hoard-cli verify` confere cada registro na pasta de downloads, e depois refaz os arquivos do catálogo. Um arquivo danificado (que não é JSON válido, por exemplo) é guardado à parte como `<name>.damaged-<date>.json`, e o Hoard continua sem ele.

## Uma pasta de downloads, dois computadores

O Hoard de cada computador lacra os registros com a própria chave, então cada um trataria os do outro como não confirmados ("saved by Hoard on another computer", salvos pelo Hoard em outro computador) e buscaria os links das lojas de novo. Para dividir uma pasta de downloads, em um NAS, por exemplo, copie o `integrity.key` da pasta de dados do Hoard em um computador para o mesmo lugar no outro.

## Backup, e como passar para um computador novo

- **A sua pasta de downloads** são arquivos comuns, com os registros do Hoard ao lado: faça backup dela, ou mova-a, inteira.
- **A pasta de dados do Hoard** tem as suas configurações, a lista da biblioteca, as tags, as marcas (tudo no `metadata.sqlite3`) e o `integrity.key`. Copie-a, com o Hoard fechado, para o mesmo lugar em um computador novo para manter tudo, com lacres válidos.
- **Os logins não vão junto.** Eles são criptografados para a sua conta no computador em que foram feitos, então, em um computador novo, entre nas suas lojas de novo.

Se a sua pasta de downloads estiver em outro lugar no computador novo, escolha-a em [Configurações](Configurações).

## Como apagar tudo

1. Em **Lojas**, escolha **Sair de todas as lojas**. Isso encerra as sessões onde o Hoard consegue e tira da sua biblioteca os itens de todas as lojas.
2. Desinstale o Hoard (veja [Como instalar o Hoard](Como-instalar-o-Hoard#como-desinstalar): em um Mac, arraste-o de Aplicativos para o Lixo; o Flatpak, `flatpak uninstall --delete-data io.github.soloflighter1010.Hoard`).
3. Apague a pasta de dados do Hoard (acima), e a sua pasta de downloads se não quiser os arquivos.
4. O navegador do próprio Hoard, se ele baixou um: `%LOCALAPPDATA%\ms-playwright` no Windows, `~/Library/Caches/ms-playwright` em um Mac, `~/.cache/ms-playwright` no Linux (o do Flatpak sai com `--delete-data`). Outros programas que usam o Playwright podem usar o mesmo.

A lista completa, com o motivo de cada item, está em [PRIVACY.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/PRIVACY.md) (em inglês).
