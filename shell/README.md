# Hoard's window (Tauri), and how Hoard is built

Hoard's releases, from 5.2.0 beta 6: its window is this Tauri app, and its server is compiled by Nuitka. (Before,
PyInstaller packed Hoard, with pywebview's window; the experiments that compared the two, tauri-nuitka-beta.1 to 5,
are on the Releases page.) Run from source, Hoard still opens in pywebview's window.

| Part | What it is |
|---|---|
| `src/main.rs` | The window. It starts Hoard's server (`hoard-server --shell`, in the app's resources), shows its page, and passes on the close button, Command-Q and the system's pickers. Links that would open a new window open in your browser |
| `../hoard/shell.py` | Hoard's side: the messages to and from the window, one JSON message a line on the server's standard input and output (the file says what each means). Hoard decides everything as in its own window |
| `../scripts/build_nuitka.py` | Compiles `../packaging/hoard_shell.py` into `../build/nuitka/server/` (hoard-server, and what it needs) |
| `tauri.conf.json` | The app: its name, icons, installers, and the server folder as its resources |
| `flatpak/` | The Flatpak: the .deb's files on the GNOME runtime, with the app ID the earlier Flatpak had (so it installs over it), and `hoard`, which opens the window or runs one of Hoard's commands |
| `updater.pub` | The public half of the key Hoard's updates are signed with. Empty: the window doesn't update itself (see Updates) |
| `installer/` | The Windows installer's sidebar (its first and last pages) and header (the others), made by `../scripts/make_installer_art.py` from the Heap and the website's fonts: run it again after the logo changes |
| `package.json` | The Tauri CLI, pinned (`package-lock.json` has each file's hash) |

## On Linux

Issue #423: the AppImage opened once, then wouldn't open again; issue #473: its page froze on scrolling, then crashed.
These keep that from happening:

- **Background on Wayland:** closing the window while Hoard carries on in the background hides it. Elsewhere the
  window is minimized, but on Wayland a program can't bring back a window it minimized, so starting Hoard again
  (which hands over to the copy that's running) showed nothing.
- **WebKit's renderer:** the AppImage carries its own WebKit, which draws through the graphics card's buffers
  (DMA-BUF) by default. On some drivers that crashes or stays blank, so the AppImage sets
  `WEBKIT_DISABLE_DMABUF_RENDERER=1` unless it's set already.
- **A page that stops:** WebKit's page process ending on its own (a crash, or out of memory) loads the page again. If
  it ends twice more within two minutes, Hoard says so, with where its log is, and quits, so nothing is left running
  for the next start to hand over to.
- **Drawing without the graphics card (issue #473):** the first time the page ends while drawing with the graphics
  card, the window draws without it (WebKit's hardware acceleration policy `NEVER`) and loads the page again. It
  keeps doing so on later starts: `plain-drawing.txt` in Hoard's folder says so, and the shell sets
  `WEBKIT_DISABLE_COMPOSITING_MODE=1` before WebKit starts. `HOARD_PLAIN_DRAWING=0` forgets it, and `=1` draws
  without the card from the start. Hoard's log notes what the window draws with as it starts (WebKitGTK's version,
  the session, the graphics drivers), each time its page ends, and the page not answering for a while.
  `scripts/check_appimage.py` crashes the page in CI and checks each of these.
- **Why it couldn't start:** Hoard tells the window where this start's log is, and why it couldn't start (already
  running and not answering, say), so the window's dialog says that instead of "a log somewhere".

CI's Linux build runs `../scripts/check_appimage.py` on the AppImage it makes, under Xvfb, unpacked (CI has no FUSE).
It starts the AppImage, checks a second start hands over to it, ends its window, and checks it starts again, also
after its window is killed outright.

## Building it

You need Python 3.10 or later with `requirements.txt` and `requirements-nuitka.txt` installed, a C compiler,
Rust, and Node. On Linux, Tauri also needs WebKitGTK (`libwebkit2gtk-4.1-dev`) and `patchelf`.

```
python scripts/build_nuitka.py                  # build/nuitka/server/
build/nuitka/server/hoard-server self-test      # (hoard-server takes Hoard's commands too)
cd shell
npm ci --ignore-scripts
npx tauri build --config '{"version": "5.2.0"}' # the app, and its installers in target/release/bundle/
```

`cargo build --release` builds the window alone (with the server folder beside it, in `target/release/server/`),
to run it from there.

## Releasing it

`.github/workflows/release.yml` builds Hoard for Windows, macOS (Apple silicon and Intel) and Linux when a version
tag is released (see the wiki's Releasing page): Windows' installer, a .dmg for each kind of Mac (and the
`.app.tar.gz` a Mac updates from), and for Linux an AppImage, a .deb and the Flatpak. Windows' programs and libraries
are signed first, then the installer; then each file the window updates from is signed for the updater. Every push
and pull request builds the same, unsigned (`.github/workflows/check.yml`).

Hoard's commands (`sync`, `verify`, `import`, ...) are `hoard-server`'s, in the app's `server` folder; in the Flatpak,
`hoard <command>`. There's no `hoard-cli` any more.

## Updates

Hoard chooses the update, as it always has (`hoard/updater.py`: its beta channel, what's new, checking only when you
ask or once a day if you've said so). The window installs it, with Tauri's updater: Hoard sends it the release's
`Hoard-update.json` and the version, and the window downloads the file for this computer, keeps it only if it matches
its signature (checked against `updater.pub`, built into the window), and installs it once Hoard has quit cleanly,
then opens the new Hoard. Windows' setup reopens Hoard itself; a Mac's app and Linux's AppImage are replaced where they
are, and the .deb is installed with `dpkg` (it asks for your password). The Flatpak never updates itself: Flatpak
does that.

The key is made once, on your own computer, and never put in the repository or pasted anywhere:

```
cd shell && npm ci --ignore-scripts
npx tauri signer generate -w ~/.tauri/hoard-updates.key   # asks for a password; keep the key and the password safe
```

Then put the private key (the whole of `hoard-updates.key`) and its password in the repository's Actions secrets,
`TAURI_SIGNING_PRIVATE_KEY` and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD`, and the public half (`hoard-updates.key.pub`, one
line) in `updater.pub`. The workflow then signs each release's files and makes `Hoard-update.json`
(`scripts/update_manifest.py`); with only one of the two, it stops before building anything. Lose the key, and the
copies out there can't be updated by the window any more: everyone downloads the next one by hand, once.

