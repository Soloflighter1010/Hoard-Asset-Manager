<!-- Translated from Command-Line (English d32d6a1f6ada). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Command-Line">English</a> · <a href="コマンドライン">日本語</a> · <a href="명령줄">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

Tudo o que o Hoard faz pela janela também funciona como um comando, para scripts, tarefas agendadas e computadores sem área de trabalho
(um NAS, por exemplo).

## Como rodar um comando

Desde a 5.2.0 beta 6, os comandos do Hoard são os do `hoard-server`, na pasta `server` que vem com a janela do Hoard:

- **Windows:** `hoard-server.exe`, na pasta `server` da pasta do Hoard, `%LOCALAPPDATA%\Hoard`. Ele não está no seu
  `PATH`, então dê o caminho completo:

  ```
  "%LOCALAPPDATA%\Hoard\server\hoard-server.exe" sync
  ```

- **macOS:** `/Applications/Hoard.app/Contents/Resources/server/hoard-server <command>`.
- **Linux, o .deb:** `/usr/lib/Hoard/server/hoard-server <command>`.
- **Linux, o AppImage:** tire os arquivos dele uma vez, com
  `./Hoard-<version>-linux-x86_64.AppImage --appimage-extract`, e depois rode
  `squashfs-root/usr/lib/Hoard/server/hoard-server <command>`.
- **O Flatpak:** `flatpak run io.github.soloflighter1010.Hoard <command>`.
- **Pelo código-fonte:** `Hoard.bat <command>` no Windows, `./run.sh <command>` no macOS e no Linux.

O Hoard 5.1 tem o `hoard-cli`: `hoard-cli.exe` em `%LOCALAPPDATA%\Programs\Hoard` no Windows, e
`/Applications/Hoard.app/Contents/MacOS/hoard-cli` em um Mac.

Os exemplos abaixo dizem `hoard-cli`; use o que servir para você. Sem um comando, o Hoard abre na janela dele
(`--browser`: no seu navegador).

## Comandos

| Comando | O que faz |
|---|---|
| `login <store>` | Entra em uma loja (`booth`, `gumroad`, `payhip`) em uma janela do navegador, ou adiciona uma chave de API do itch.io (`itch`) |
| `logout <store>` | Sai de uma loja no Hoard, ou de todas com `all` |
| `refresh [--store <store>]` | Lê o que você tem nas lojas (repita `--store` para várias; padrão: todas) |
| `import <file or folder>... [--store <store>] [--trust-shop <address>]` | Adiciona páginas da biblioteca que você salvou no seu próprio navegador (`.mhtml` ou `.html`): qualquer número de arquivos, e pastas deles. Uma loja do Payhip que não está na sua lista só é adicionada com `--trust-shop` e o endereço exato dela (repita para várias). Termina com 1 se alguma página não foi importada |
| `sync` | Baixa tudo o que é novo ou mudou, de todas as lojas menos do Payhip, que o Hoard só lista (opções abaixo) |
| `tags` | Refaz `catalog.json` e `tags.json` com o que foi baixado |
| `verify` | Confere se algum arquivo de dados foi mudado fora do Hoard, e depois refaz os arquivos do catálogo. Termina com 1 se algo foi mudado |
| `self-test` | Confere se esta cópia do Hoard tem tudo de que precisa |
| `migrate <folder>` | Traz a lista da biblioteca e a pasta de downloads do Hoard 1.x |
| `manifest <path>...` | Confere o `asset-manifest.json` de um asset (o arquivo, ou a pasta ou o zip em que ele está) e diz o que há de errado com ele. Um link de loja nele nunca é aberto ([o formato](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/ASSET-MANIFEST.md), em inglês) |
| `install-browser` | Baixa o navegador do próprio Hoard (só é preciso sem o Microsoft Edge) |
| `debug <store> [--raw]` | Salva a página da biblioteca de uma loja e um resumo do que o Hoard leu dela, para resolver problemas. Dados pessoais são removidos; `--raw` mantém tudo, com uma captura de tela |

Desde a 5.2.1, o Hoard não acessa mais o Jinxxy (veja [Jinxxy](Lojas#jinxxy)): um comando só para o Jinxxy diz isso e não faz nada, `refresh` e `sync`
para todas as lojas o deixam de fora, e `probe jinxxy` não existe mais.

Um comando que muda a sua biblioteca (todos menos `self-test`, `debug` e `manifest`) não roda enquanto o Hoard está aberto, e o Hoard não abre enquanto um roda:
os dois mudariam os mesmos registros ao mesmo tempo, um escrevendo por cima do que o outro salvou. Ele diz isso e não muda nada; feche o Hoard, ou faça pela
janela do Hoard.

Opções do `sync`:

- `--store <store>`: só uma loja, `booth`, `gumroad` ou `itch` (padrão: todas)
- `--dry-run`: lista o que seria baixado, e não baixa nada
- `--only <text>`: só produtos cujo nome ou criador contém o texto
- `--headed`: mostra o navegador ao baixar do Booth

Todo comando também aceita `--config <file>`, para usar outro arquivo de configurações (padrão: o `config.json` na pasta de dados do Hoard).

## Exemplos

Ver o que uma sincronização pegaria, sem baixar nada:

```
hoard-cli sync --dry-run
```

Baixar só os produtos de um criador do Booth:

```
hoard-cli sync --store booth --only "Kitsu Studio"
```

Importar todas as páginas que você salvou em uma pasta (as páginas da biblioteca de cada loja do Payhip, por exemplo):

```
hoard-cli import "D:\Saved pages\Payhip"
```

Conferir se nada foi adulterado (útil em um script: termina com 1 se algo foi):

```
hoard-cli verify
```

## Como sincronizar em horários marcados

- **Windows:** no **Agendador de Tarefas**, crie uma tarefa que roda
  `%LOCALAPPDATA%\Hoard\server\hoard-server.exe` (Hoard 5.1: `%LOCALAPPDATA%\Programs\Hoard\hoard-cli.exe`) com o argumento `sync`, com a sua própria
  conta.
- **macOS e Linux:** um cron ou um timer do systemd que roda `sync` com o `hoard-server` do Hoard (como acima),
  `flatpak run io.github.soloflighter1010.Hoard sync`, ou `./run.sh sync` na pasta do Hoard.

Entre nas suas lojas antes, pelo aplicativo ou com `login`. O `sync` nunca abre o Payhip (o Hoard só lista o que você comprou lá), então não precisa de ninguém no
computador. Se o Hoard estiver ocupado com uma loja no mesmo momento, o comando diz isso em vez de atrapalhar.

## Como rodar o Hoard como um servidor

Aberto com `--no-open`, `--port` ou `--host`, o Hoard roda como um servidor até você pará-lo com **Ctrl+C**, e mostra o endereço para abri-lo. Esse endereço inclui uma
chave de acesso, nova a cada vez: veja [O Hoard em outros aparelhos](O-Hoard-em-outros-aparelhos).

A referência completa está em
[docs/COMMAND-LINE.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/COMMAND-LINE.md) (em inglês).
