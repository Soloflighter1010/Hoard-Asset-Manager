# Hoard from the command line

Everything Hoard does from its window also works as a command, for scripts, scheduled tasks and
computers without a desktop (a NAS, say). With the installed app, run commands with `hoard-cli.exe` in
Hoard's folder (`%LOCALAPPDATA%\Programs\Hoard`); from source, with `Hoard.bat` or `./run.sh`. Without a
command, Hoard opens in its window (`--browser`: in your web browser instead).

| Command | What it does |
|---|---|
| `login <store>` | Sign in to a store (`booth`, `gumroad`, `payhip`) in a browser window, or add an itch.io API key (`itch`) |
| `logout <store>` | Sign out of a store in Hoard, or of every store with `all` |
| `refresh [--store <store>]` | Read what you own from the stores (repeat `--store` for several; default: all) |
| `import <file or folder>... [--store <store>] [--trust-shop <address>]` | Add library pages you saved from your own browser (`.mhtml` or `.html`): any number of files, and folders of them. A Payhip shop that isn't in your list is only added with `--trust-shop` and its exact address (repeat it for several). Exits with 1 if any page wasn't imported |
| `sync` | Download everything new or changed, from every store but Payhip, which Hoard only reads (options below) |
| `tags` | Rebuild `catalog.json` and `tags.json` from what's downloaded |
| `verify` | Check whether any data file was changed outside Hoard, then rebuild the catalog files. Exits with 1 if anything was changed |
| `self-test` | Check this copy of Hoard has everything it needs (its pages, fonts, Playwright's driver) |
| `migrate <folder>` | Bring over the library list and downloads folder from Hoard 1.x |
| `manifest <path>...` | Check an asset's `asset-manifest.json` (the file, or the folder or zip it's in): exit code 0 when each checks out, 2 when one doesn't. Store links in one are never fetched ([ASSET-MANIFEST.md](ASSET-MANIFEST.md)) |
| `install-browser` | Download Hoard's own browser (only needed without Microsoft Edge; the setup assistant does this too) |
| `debug <store> [--raw]` | Save a store's library page and a summary of what Hoard read from it, for troubleshooting. Personal details are removed; `--raw` keeps everything, with a screenshot |

Since 5.2.1 Hoard never contacts Jinxxy: a command naming only `jinxxy` says so and does nothing, `refresh` and
`sync` over every store leave it out, and `probe jinxxy` is gone.

Every command but `self-test`, `debug` and `manifest` changes Hoard's records, so it holds the lock an open Hoard holds
(`running.lock` in the app-data folder) while it runs: beside an open Hoard it says so and exits with 1, having
changed nothing, and Hoard doesn't open while it runs. Otherwise each would write over what the other saved.

`sync` options:

- `--store <store>`: only one store: `booth`, `gumroad` or `itch` (default: all of them)
- `--dry-run`: list what would download, and download nothing
- `--only <text>`: only products whose name or creator contains the text
- `--headed`: show the browser while downloading from Booth

Options for every command:

- `--config <file>`: use a different settings file (default: `config.json` in Hoard's app-data folder)

## Using Hoard from other devices

Hoard only serves your own computer unless you start it with `--host 0.0.0.0`. Because your library and
its access key would then cross your network, that needs one of:

- **HTTPS:** add `--tls-cert cert.pem --tls-key key.pem`, a certificate for this computer (the free tool
  mkcert makes one your devices will trust).
- **An encrypted network:** if your devices reach this computer over a VPN such as Tailscale or WireGuard,
  add `--plain-http`.

Other devices then open the address Hoard prints, which includes an access key. The key is new every
time Hoard starts. It stops people who don't have it, but it isn't encryption: that's why HTTPS or an
encrypted network is required. Signing in, refreshing,
downloading, signing out, changing tags or settings and opening folders still only work on the computer
running Hoard. `--port` picks the port (by default Hoard uses any free one), and `--no-open` starts Hoard
without opening its page.

Started this way, Hoard also prints the address to open it at on this computer. That address includes
the access key too: even on this computer, Hoard only answers pages that have it, so other programs and
other people's accounts on the same computer can't use it. Keep it to yourself.

## Settings file

Hoard's window has a Settings panel for everyday choices. A few rarer ones only live in `config.json` in
Hoard's app-data folder (`%LOCALAPPDATA%\Hoard` on Windows, `~/Library/Application Support/Hoard` on
macOS, `~/.local/share/Hoard` on Linux):

| Setting | Default | Meaning |
|---|---|---|
| `allow_unprotected_signins` | `false` | Linux without a keyring only: keep sign-ins protected by folder permissions alone |
| `profile_dir` with `advanced_signin_location` | `""`, `false` | Keep sign-ins somewhere other than Hoard's private folder. Used only when `advanced_signin_location` is `true`, never on a network share; how well they're protected then depends on that drive |
| `request_delay` | `1.0` | Seconds between page loads on a store |
| `payhip.shops` | `[]` | The Payhip shops you've bought from (also in Settings). Payhip keeps purchases per shop |
| `booth.include_free` | `true` | Also read Booth's free downloads (also in Settings) |
| `payhip.bot_check_wait` | `180` | Seconds to wait for you to complete Payhip's bot check |
| `itch.skip_game_builds` | `true` | Skip itch.io files the creator marked as a program for Windows, macOS, Linux or Android (also in Settings) |
| `jinxxy.item_link_pattern` | | Which links on Jinxxy's inventory page are your items |
| `tags.min_count`, `tags.max_share` | `3`, `0.4` | When a word becomes a suggested tag |
| `tags.blocklist` | `[]` | Words never to suggest (the Tags panel's **Hide** does the same) |
