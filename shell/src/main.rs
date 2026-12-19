//! Hoard's window: a Tauri shell around Hoard's own server (hoard-server, compiled by Nuitka, in the app's
//! resources). The shell starts it with --shell and the two talk over its standard input and output, one JSON
//! message to a line (hoard/shell.py says what each means). Hoard decides everything as it does in its own
//! pywebview window: the shell only shows its page, and passes on the close button and the system's pickers.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::io::{BufRead, BufReader, Write};
use std::process::{ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use serde_json::{json, Value};
use tauri::{AppHandle, Manager, RunEvent, Url, WebviewUrl, WebviewWindowBuilder, WindowEvent};
use tauri_plugin_deep_link::DeepLinkExt;
use tauri_plugin_dialog::{DialogExt, MessageDialogKind};
use tauri_plugin_opener::OpenerExt;
use tauri_plugin_updater::{Update, UpdaterExt};
use tauri_plugin_window_state::{AppHandleExt, StateFlags};

/// What starts each of Hoard's lines to the shell (anything else it prints is not for the shell).
const MARK: &str = "\u{1e}hoard:";
/// The public key Hoard's updates are signed with (shell/updater.pub, made once with `tauri signer generate`; its
/// private half is a secret of the release workflow's, never in the repository). Empty: this build can't update
/// itself, and Hoard says where to download the next one instead.
const UPDATE_KEY: &str = include_str!("../updater.pub");
/// Where an update and its manifest may come from: Hoard's own releases.
const RELEASES: &str = "https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/download/";
/// A link the page opens in a new window (or a target=_blank link), sent here by LINKS to open in your browser.
const OPEN_HOST: &str = "hoard-open.invalid";
/// Hoard's own links (issue #396): hoard://set/..., hoard://add?link=..., hoard://product/... and hoard:// itself.
/// The shell only passes them on to Hoard, which checks each (hoard/links.py); a longer one isn't one.
const SCHEME: &str = "hoard:";
const MAX_LINK: usize = 300 * 1024;
/// The page's links that would open a new window open in your browser instead, as in Hoard's pywebview window.
const LINKS: &str = r#"(() => {
  const out = u => { try { location.assign("https://hoard-open.invalid/?u=" + encodeURIComponent(new URL(u, location.href).href)); } catch (e) {} };
  window.open = u => { if (u) out(u); return null; };
  document.addEventListener("click", e => {
    const a = e.target && e.target.closest && e.target.closest("a[href]");
    if (a && a.target && a.target !== "_self" && !e.defaultPrevented) { e.preventDefault(); out(a.href); }
  }, true);
})();"#;

/// Windows: a page is never told where a file or folder dropped on it is on this computer, so this hands WebView2 what
/// was dropped (postMessageWithAdditionalObjects), and WebView2 tells the shell where each is (hear_drops). Hoard links
/// a dropped folder into Local where it is, from that (hoard/linkdrop.py). The page's own drop goes on as before.
/// (Elsewhere the page has no window.chrome.webview, and this does nothing.)
const DROPS: &str = r#"(() => {
  document.addEventListener("drop", e => {
    const view = window.chrome && window.chrome.webview, files = e.dataTransfer && e.dataTransfer.files;
    if (view && view.postMessageWithAdditionalObjects && files && files.length) {
      try { view.postMessageWithAdditionalObjects("hoard-dropped", files); } catch (x) {}
    }
  }, true);
})();"#;

/// The most paths one drop passes on to Hoard.
#[cfg(windows)]
const MAX_DROPPED: u32 = 500;

/// Linux (issue #473): the file in Hoard's own folder that says the window draws without the graphics card, because
/// its page stopped while drawing with it (plain_drawing_file).
#[cfg(target_os = "linux")]
const PLAIN_DRAWING: &str = "plain-drawing.txt";

/// Hoard's server, as the shell knows it.
struct Server {
    stdin: Mutex<Option<ChildStdin>>,
    origin: Mutex<Option<String>>, // its page's address (http://127.0.0.1:port): the window stays on it
    opened: AtomicBool,            // its page has been shown
    leaving: AtomicBool,           // Hoard is quitting (or has stopped): the window may close, the app end
    update: Mutex<Option<(Update, Vec<u8>)>>, // an update downloaded and checked against its signature
    updating: AtomicBool,          // one is being downloaded
    install: AtomicBool,           // Hoard is quitting for it: install it once Hoard has stopped, then open again
    links: Mutex<Vec<String>>,     // hoard:// links that came before Hoard's server started (a Mac's, as it opens)
    log: Mutex<Option<String>>,    // where this start's log is (Hoard says, as it starts): a failure says where
    said: Mutex<Option<String>>,   // why Hoard ended before its page opened, in its words (it says, issue #423)
}

/// Is this one of Hoard's links (its scheme in any case, and not too long)?
fn is_link(text: &str) -> bool {
    text.len() <= MAX_LINK && text.get(..SCHEME.len()).is_some_and(|s| s.eq_ignore_ascii_case(SCHEME))
}

/// The hoard:// link this copy was started with, if any: Windows and Linux start Hoard with a link as its only
/// argument (the installer's, or the desktop entry's %u). Nothing else on the command line is passed on.
fn start_link() -> Option<String> {
    std::env::args_os().skip(1).filter_map(|a| a.into_string().ok()).find(|a| is_link(a))
}

/// What File Explorer's right-click menu started this copy for (issue #410, hoard/explorer.py), or Finder's or a Linux
/// file manager's (#411, hoard/filemanagers.py): Add to Hoard (--hoard-add, then the file or folder), Sync with Hoard
/// now (--hoard-sync-now, then the folder it was chosen on) and Open in Hoard (--hoard-open-local). Hoard checks each;
/// a second start hands them to the Hoard that's running. Explorer starts Hoard once for each file chosen, Finder and
/// the others once for them all: past MAX_ACTIONS, how many were left out ({"do": "more"}), for Hoard to say so.
const MAX_ACTIONS: usize = 500;

fn start_actions() -> Vec<Value> {
    let args: Vec<String> = std::env::args_os().skip(1).map(|a| a.to_string_lossy().into_owned()).collect();
    let mut out = Vec::new();
    let mut more = 0usize;
    let mut i = 0;
    while i < args.len() {
        let action = match args[i].as_str() {
            "--hoard-add" if i + 1 < args.len() => {
                i += 1;
                Some(json!({"do": "add", "path": args[i]}))
            }
            "--hoard-sync-now" => match args.get(i + 1).filter(|a| !a.starts_with("--hoard-")) {
                Some(folder) => {
                    i += 1;
                    Some(json!({"do": "sync", "path": folder}))
                }
                None => Some(json!({"do": "sync"})),
            },
            "--hoard-open-local" => Some(json!({"do": "local"})),
            _ => None,
        };
        match action {
            Some(a) if out.len() < MAX_ACTIONS => out.push(a),
            Some(_) => more += 1,
            None => {}
        }
        i += 1;
    }
    if more > 0 {
        out.push(json!({"do": "more", "count": more}));
    }
    out
}

/// This program, for File Explorer's right-click menu to run (issue #410).
fn own_program() -> Option<String> {
    std::env::current_exe().ok().map(|p| p.to_string_lossy().into_owned())
}

/// Can this copy update itself? Not without the updates' key, and never in the Flatpak, which Flatpak updates (its
/// files are the .deb's, so Tauri's updater would take it for one).
fn updates_here() -> bool {
    !UPDATE_KEY.trim().is_empty()
        && std::env::var_os("FLATPAK_ID").is_none()
        && !std::path::Path::new("/.flatpak-info").exists()
}

/// Download the update Hoard chose (that version, from that release's manifest) and check it against its signature,
/// while Hoard carries on. Hoard is told how far it's got; once it's here, Hoard quits, and it's installed.
async fn get_update(app: &AppHandle, server: &Server, manifest: &str, version: &str) -> Result<(), String> {
    if !updates_here() {
        return Err("this copy of Hoard doesn't update itself".into());
    }
    if !manifest.starts_with(RELEASES) {
        return Err("that isn't one of Hoard's releases".into());
    }
    let endpoint = Url::parse(manifest).map_err(|e| e.to_string())?;
    let wanted = version.to_string();
    // Hoard has decided this is the one (its channel, a beta or not): Tauri's own numbers can't tell betas apart
    let updater = app
        .updater_builder()
        .endpoints(vec![endpoint])
        .map_err(|e| e.to_string())?
        .version_comparator(move |_, remote| remote.version.to_string() == wanted)
        .build()
        .map_err(|e| e.to_string())?;
    let update = updater
        .check()
        .await
        .map_err(|e| e.to_string())?
        .ok_or_else(|| format!("the release has no Hoard {version} for this computer"))?;
    if !update.download_url.as_str().starts_with(RELEASES) {
        return Err("the update isn't one of Hoard's releases".into());
    }
    let (mut got, mut said) = (0u64, 0u64);
    let bytes = update
        .download(
            |chunk, total| {
                got += chunk as u64;
                if got - said >= 1 << 20 || Some(got) == total {   // (a megabyte at a time)
                    said = got;
                    server.tell(json!({"event": "update", "state": "downloading", "got": got, "total": total}));
                }
            },
            || {},
        )
        .await   // (checked against its signature as it ends: one that doesn't match is refused)
        .map_err(|e| e.to_string())?;
    *server.update.lock().unwrap() = Some((update, bytes));
    Ok(())
}

impl Server {
    /// One event to Hoard.
    fn tell(&self, event: Value) {
        if let Some(stdin) = self.stdin.lock().unwrap().as_mut() {
            let _ = writeln!(stdin, "{event}").and_then(|_| stdin.flush());
        }
    }

    /// A hoard:// link for Hoard to open, now, or once its server has started (a Mac's: elsewhere a link comes as
    /// the argument a new copy is started with, start_link).
    #[cfg_attr(not(target_os = "macos"), allow(dead_code))]
    fn open_link(&self, url: String) {
        if !is_link(&url) {
            return;
        }
        let stdin = self.stdin.lock().unwrap();
        if stdin.is_none() {
            self.links.lock().unwrap().push(url);
            return;
        }
        drop(stdin);
        self.tell(json!({"event": "open", "url": url}));
    }
}

/// Where the window may go: the shell's own page, and Hoard's (anything else opens in your browser).
fn stays(server: &Server, url: &Url) -> bool {
    match url.scheme() {
        "tauri" | "about" | "data" | "blob" => return true,
        _ => {}
    }
    if url.host_str() == Some("tauri.localhost") {
        return true;
    }
    let origin = server.origin.lock().unwrap();
    origin.as_deref() == Some(url.origin().ascii_serialization().as_str())
}

/// Open a link in your browser: an http(s) one only.
fn open_outside(app: &AppHandle, url: &Url) {
    let target = if url.host_str() == Some(OPEN_HOST) {
        url.query_pairs().find(|(k, _)| k == "u").and_then(|(_, v)| Url::parse(&v).ok())
    } else {
        Some(url.clone())
    };
    if let Some(target) = target.filter(|u| u.scheme() == "https" || u.scheme() == "http") {
        let _ = app.opener().open_url(target.as_str(), None::<&str>);
    }
}

/// One message from Hoard (hoard/shell.py lists them).
fn handle(app: &AppHandle, server: &Arc<Server>, message: Value) {
    let Some(window) = app.get_webview_window("main") else { return };
    match message["do"].as_str() {
        Some("open") => {
            if let Some(url) = message["url"].as_str().and_then(|u| Url::parse(u).ok()) {
                *server.origin.lock().unwrap() = Some(url.origin().ascii_serialization());
                let _ = window.navigate(url);
                let _ = window.show();
                let _ = window.set_focus();
                server.opened.store(true, Ordering::SeqCst);
            }
        }
        Some("show") => {
            let _ = window.show();
            let _ = window.unminimize();
            let _ = window.set_focus();
        }
        Some("minimize") => {   // (closed, Hoard carries on in the background)
            put_away(&window);
        }
        Some("log") => {
            *server.log.lock().unwrap() = message["path"].as_str().map(str::to_string);
        }
        Some("say") => {
            *server.said.lock().unwrap() = message["text"].as_str().map(str::to_string);
        }
        Some("hide") => {
            server.leaving.store(true, Ordering::SeqCst);
            let _ = app.save_window_state(StateFlags::all() & !StateFlags::VISIBLE);
            let _ = window.hide();
        }
        Some("js") => {
            if let Some(code) = message["code"].as_str() {
                let _ = window.eval(code);
            }
        }
        Some("pick") => {
            let (app, server) = (app.clone(), server.clone());
            let id = message["id"].clone();
            let folder = message["kind"].as_str() != Some("file");
            let start = message["start"].as_str().unwrap_or("").to_string();
            std::thread::spawn(move || {   // (the picker waits for you: Hoard's other messages carry on)
                let mut dialog = app.dialog().file();
                if let Some(window) = app.get_webview_window("main") {
                    dialog = dialog.set_parent(&window);
                }
                if !start.is_empty() {
                    dialog = dialog.set_directory(&start);
                }
                let picked = if folder { dialog.blocking_pick_folder() } else { dialog.blocking_pick_file() };
                let path = picked.and_then(|p| p.into_path().ok()).map(|p| p.to_string_lossy().into_owned());
                server.tell(json!({"event": "picked", "id": id, "path": path}));
            });
        }
        Some("update") => {   // get the update Hoard chose, and say when it's here (or why not)
            if server.updating.swap(true, Ordering::SeqCst) {
                return;   // (Hoard asks for one at a time)
            }
            let (app, server) = (app.clone(), server.clone());
            let manifest = message["url"].as_str().unwrap_or("").to_string();
            let version = message["version"].as_str().unwrap_or("").to_string();
            tauri::async_runtime::spawn(async move {
                let event = match get_update(&app, &server, &manifest, &version).await {
                    Ok(()) => json!({"event": "update", "state": "ready"}),
                    Err(why) => json!({"event": "update", "state": "failed", "why": why}),
                };
                server.updating.store(false, Ordering::SeqCst);
                server.tell(event);
            });
        }
        Some("install") => {   // Hoard is quitting for the update: install it once Hoard has stopped
            server.install.store(true, Ordering::SeqCst);
        }
        _ => {}
    }
}

/// The window, put away while Hoard carries on in the background: minimized, where starting Hoard again brings it
/// back. Not on Wayland, where a program can't bring back a window it minimized (there's nothing to ask for that), so
/// starting Hoard again showed nothing, and it never opened again (issue #423): there it's hidden, and shown again.
fn put_away(window: &tauri::WebviewWindow) {
    #[cfg(target_os = "linux")]
    if std::env::var_os("WAYLAND_DISPLAY").is_some() {
        let _ = window.hide();
        return;
    }
    let _ = window.minimize();
}

/// Windows: where the files and folders dropped on the page are (DROPS hands them to WebView2), told to Hoard as
/// {"event": "dropped", "paths": [...]}. Only paths: nothing dropped is opened, read or changed here.
#[cfg(windows)]
fn hear_drops(window: &tauri::WebviewWindow, server: Arc<Server>) {
    use webview2_com::Microsoft::Web::WebView2::Win32::{ICoreWebView2File, ICoreWebView2WebMessageReceivedEventArgs2};
    use webview2_com::{take_pwstr, WebMessageReceivedEventHandler};
    use windows::core::{Interface, PWSTR};
    let _ = window.with_webview(move |webview| unsafe {
        let Ok(core) = webview.controller().CoreWebView2() else {
            return;
        };
        let handler = WebMessageReceivedEventHandler::create(Box::new(move |_, args| {
            let Some(args) = args else {
                return Ok(());
            };
            let mut said = PWSTR::null();
            if args.TryGetWebMessageAsString(&mut said).is_err() || take_pwstr(said) != "hoard-dropped" {
                return Ok(()); // (anything else is the page's own: Tauri's)
            }
            let Ok(objects) = args.cast::<ICoreWebView2WebMessageReceivedEventArgs2>().and_then(|a| a.AdditionalObjects())
            else {
                return Ok(());
            };
            let mut count = 0u32;
            let _ = objects.Count(&mut count);
            let mut paths = Vec::new();
            for i in 0..count.min(MAX_DROPPED) {
                let Ok(file) = objects.GetValueAtIndex(i).and_then(|o| o.cast::<ICoreWebView2File>()) else {
                    continue;
                };
                let mut path = PWSTR::null();
                if file.Path(&mut path).is_ok() {
                    paths.push(take_pwstr(path));
                }
            }
            if !paths.is_empty() {
                server.tell(json!({"event": "dropped", "paths": paths}));
            }
            Ok(())
        }));
        let mut token = 0i64;
        let _ = core.add_WebMessageReceived(&handler, &mut token);
    });
}

/// Linux: WebKit's page process ending on its own (a crash, often in the graphics driver, or out of memory) left the
/// window blank for good, with Hoard running behind it, so starting it again only handed over to that (issue #423).
/// The page is loaded again. If it ended while drawing with the graphics card, it draws without it from then on, and
/// on later starts too (issue #473: the AppImage froze on scrolling, then its page crashed, twice, with DMA-BUF already
/// off): plain drawing is slower, but it's the drivers the page most often ends in. If it ends three times within two
/// minutes, Hoard says so, with where its log is, and quits once that's read, so nothing is left running. Each end,
/// and the page not answering for a while, goes in Hoard's log, as what the window draws with does as it starts.
#[cfg(target_os = "linux")]
fn watch_page(window: &tauri::WebviewWindow, app: AppHandle, server: Arc<Server>, plain: bool) {
    let started = std::time::Instant::now();
    let _ = window.with_webview(move |webview| {
        use webkit2gtk::glib::prelude::ObjectExt;
        use webkit2gtk::{HardwareAccelerationPolicy, SettingsExt, WebProcessTerminationReason, WebViewExt};
        let view = webview.inner();
        let plain = std::rc::Rc::new(std::cell::Cell::new(plain));
        if plain.get() {   // (WEBKIT_DISABLE_COMPOSITING_MODE, from main, already says so: this says it to the view)
            if let Some(settings) = view.settings() {
                settings.set_hardware_acceleration_policy(HardwareAccelerationPolicy::Never);
            }
        }
        // (the page not answering, and answering again: noted, not acted on, as a long task can do it too)
        let quiet = std::rc::Rc::new(std::cell::Cell::new(None::<std::time::Instant>));
        {
            let (server, quiet) = (server.clone(), quiet.clone());
            view.connect_notify_local(Some("is-web-process-responsive"), move |view, _| {
                if view.property::<bool>("is-web-process-responsive") {
                    if let Some(since) = quiet.take() {
                        server.tell(json!({"event": "note", "text": format!(
                            "The window's page answers again, after {} s.", since.elapsed().as_secs())}));
                    }
                } else {
                    quiet.set(Some(std::time::Instant::now()));
                    server.tell(json!({"event": "note", "text": format!(
                        "The window's page stopped answering, {} s after Hoard started.", started.elapsed().as_secs())}));
                }
            });
        }
        let ended = std::rc::Rc::new(std::cell::RefCell::new(Vec::<std::time::Instant>::new()));
        view.connect_web_process_terminated(move |view, reason| {
            let why = match reason {
                WebProcessTerminationReason::TerminatedByApi => return, // (the shell's own doing)
                WebProcessTerminationReason::ExceededMemoryLimit => "used more memory than it may",
                _ => "crashed",
            };
            server.tell(json!({"event": "note", "text": format!("The window's page {why}, {} s after Hoard started, \
                drawing {}.", started.elapsed().as_secs(), drawing(plain.get()))}));
            let now = std::time::Instant::now();
            let mut times = ended.borrow_mut();
            if !plain.get() {
                plain.set(true);
                if let Some(settings) = view.settings() {
                    settings.set_hardware_acceleration_policy(HardwareAccelerationPolicy::Never);
                }
                let kept = remember_plain_drawing(why);
                server.tell(json!({"event": "note", "text": format!("From now on the window draws without the graphics \
                    card{}. To try it again, start Hoard with HOARD_PLAIN_DRAWING=0.", kept.map(|f| format!(
                    " (as {} says)", f.display())).unwrap_or_default())}));
                times.clear();   // (drawing without it gets its own three tries)
            }
            times.retain(|t| now.duration_since(*t) < std::time::Duration::from_secs(120));
            times.push(now);
            if times.len() < 3 {
                view.reload();
                return;
            }
            let text = match server.log.lock().unwrap().clone() {
                Some(log) => format!("Hoard's window stopped working, so Hoard will quit. Its log may say why: {log}"),
                None => "Hoard's window stopped working, so Hoard will quit. Its log, in Hoard's app-data folder (logs), may say why.".to_string(),
            };
            server.leaving.store(true, Ordering::SeqCst);
            let (app, server) = (app.clone(), server.clone());
            std::thread::spawn(move || {   // (the dialog waits for you; Hoard quits once it's read)
                app.dialog().message(text).title("Hoard").kind(MessageDialogKind::Error).blocking_show();
                *server.stdin.lock().unwrap() = None;   // (Hoard's input ends: it quits, and the window with it)
            });
        });
    });
}

/// Linux: how the window draws, for Hoard's log.
#[cfg(target_os = "linux")]
fn drawing(plain: bool) -> &'static str {
    if plain {
        "without the graphics card"
    } else {
        "with the graphics card"
    }
}

/// Linux (issue #473): the file that says the window draws without the graphics card, in Hoard's own folder, found as
/// hoard/paths.py finds it: HOARD_DATA_DIR, else this account's data folder (in the Flatpak, the one outside its
/// sandbox), with Hoard's folder in it.
#[cfg(target_os = "linux")]
fn plain_drawing_file() -> Option<std::path::PathBuf> {
    use std::path::{Path, PathBuf};
    let set = |name: &str| std::env::var_os(name).filter(|v| !v.is_empty()).map(PathBuf::from);
    if let Some(dir) = set("HOARD_DATA_DIR") {
        return Some(dir.join(PLAIN_DRAWING));
    }
    let flatpak = std::env::var_os("FLATPAK_ID").is_some() || Path::new("/.flatpak-info").exists();
    let base = if flatpak { set("HOST_XDG_DATA_HOME") } else { set("XDG_DATA_HOME") }
        .or_else(|| set("HOME").map(|home| home.join(".local").join("share")))?;
    Some(base.join("Hoard").join(PLAIN_DRAWING))
}

/// Linux (issue #473): does the window draw without the graphics card from its start? HOARD_PLAIN_DRAWING=1 says it
/// does, and =0 that it doesn't (forgetting the shell's earlier choice); else it does once the shell chose it, after
/// the page stopped while drawing with the card, or when WebKit's own WEBKIT_DISABLE_COMPOSITING_MODE is set.
#[cfg(target_os = "linux")]
fn plain_from_start() -> bool {
    match std::env::var("HOARD_PLAIN_DRAWING").as_deref() {
        Ok("1") => true,
        Ok("0") => {
            if let Some(file) = plain_drawing_file() {
                let _ = std::fs::remove_file(file);
            }
            false
        }
        _ => {
            std::env::var_os("WEBKIT_DISABLE_COMPOSITING_MODE").is_some_and(|v| !v.is_empty() && v != "0")
                || plain_drawing_file().is_some_and(|file| file.is_file())
        }
    }
}

/// Linux (issue #473): keep the choice to draw without the graphics card, for later starts: the file that says so, or
/// None when it couldn't be written (this start draws without it all the same).
#[cfg(target_os = "linux")]
fn remember_plain_drawing(why: &str) -> Option<std::path::PathBuf> {
    let file = plain_drawing_file()?;
    std::fs::create_dir_all(file.parent()?).ok()?;
    let text = format!("Hoard's window draws without the graphics card: its page {why} while drawing with it (issue \
        #473).\nTo try the graphics card again, delete this file, or start Hoard with HOARD_PLAIN_DRAWING=0.\n");
    std::fs::write(&file, text).ok()?;
    Some(file)
}

/// Linux (issue #473): what the window draws with, for Hoard's log, so a report says it: WebKitGTK's version, the
/// desktop session, the graphics drivers in use (and NVIDIA's version), and how the page draws.
#[cfg(target_os = "linux")]
fn graphics(plain: bool) -> String {
    let var = |name: &str| std::env::var(name).ok().filter(|v| !v.is_empty());
    // SAFETY: WebKitGTK's version functions take nothing and only return numbers.
    let version = unsafe {
        use webkit2gtk::ffi::{webkit_get_major_version, webkit_get_micro_version, webkit_get_minor_version};
        format!("{}.{}.{}", webkit_get_major_version(), webkit_get_minor_version(), webkit_get_micro_version())
    };
    let session = var("XDG_SESSION_TYPE").unwrap_or_else(|| {
        if var("WAYLAND_DISPLAY").is_some() { "wayland" } else if var("DISPLAY").is_some() { "x11" } else { "unknown" }
            .to_string()
    });
    let mut drivers: Vec<String> = std::fs::read_dir("/sys/class/drm")
        .into_iter()
        .flatten()
        .flatten()
        .filter(|card| card.file_name().to_str().is_some_and(|name| name.starts_with("card") && !name.contains('-')))
        .filter_map(|card| std::fs::read_link(card.path().join("device").join("driver")).ok())
        .filter_map(|driver| driver.file_name().map(|name| name.to_string_lossy().into_owned()))
        .collect();
    drivers.sort();
    drivers.dedup();
    let nvidia = std::fs::read_to_string("/proc/driver/nvidia/version")
        .ok()
        .and_then(|text| text.lines().next().map(|line| line.split_whitespace().collect::<Vec<_>>().join(" ")));
    format!(
        "WebKitGTK {version}; {session} session ({}); graphics drivers: {}{}; drawing {}{}{}.",
        var("XDG_CURRENT_DESKTOP").unwrap_or_else(|| "desktop unknown".into()),
        if drivers.is_empty() { "unknown".to_string() } else { drivers.join(", ") },
        nvidia.map(|line| format!(" ({line})")).unwrap_or_default(),
        drawing(plain),
        if var("APPIMAGE").is_some() { "; the AppImage" } else { "" },
        if var("WEBKIT_DISABLE_DMABUF_RENDERER").as_deref() == Some("1") { ", DMA-BUF off" } else { "" },
    )
}

/// Why Hoard couldn't start, for its dialog: what Hoard said, or that its log says why (and where it is, once Hoard
/// has said: issue #423).
fn why_not_started(server: &Server) -> String {
    if let Some(said) = server.said.lock().unwrap().clone() {
        return said;
    }
    match server.log.lock().unwrap().clone() {
        Some(log) => format!("Hoard couldn't start. Its log says why: {log}"),
        None => "Hoard couldn't start. Its log, in Hoard's app-data folder (logs), says why.".to_string(),
    }
}

/// Install the update Hoard quit for, then open the new Hoard. On Windows its setup takes over (and opens Hoard
/// when it's done), so this ends here; elsewhere the app is replaced where it is, and started again.
fn install_update(app: &AppHandle, server: &Server) -> bool {
    if !server.install.load(Ordering::SeqCst) {
        return false;
    }
    let Some((update, bytes)) = server.update.lock().unwrap().take() else { return false };
    match update.install(&bytes) {
        Ok(()) => app.restart(),
        Err(why) => {
            app.dialog()
                .message(format!("Hoard's update couldn't be installed ({why}). Open Hoard again to carry on with \
                                  this version, or download the new one from its release."))
                .title("Hoard")
                .kind(MessageDialogKind::Error)
                .blocking_show();
            false
        }
    }
}

/// Start Hoard's server and listen to it. When it stops, so does the shell (after saying why, if it never opened).
fn start_server(app: &AppHandle, server: &Arc<Server>) -> Result<(), String> {
    let folder = app.path().resource_dir().map_err(|e| e.to_string())?.join("server");
    let program = folder.join(if cfg!(windows) { "hoard-server.exe" } else { "hoard-server" });
    let mut command = Command::new(&program);
    command.arg("--shell").current_dir(&folder).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }
    let mut child = command.spawn().map_err(|e| format!("{}: {e}", program.display()))?;
    *server.stdin.lock().unwrap() = child.stdin.take();
    // (what this shell can do for Hoard, the link or File Explorer's requests it was started with: a second start
    // hands them to the Hoard that's running, through its own server; and this program, for Explorer's menu to run)
    server.tell(json!({"event": "hello", "updates": updates_here(), "open": start_link(), "actions": start_actions(),
                       "exe": own_program()}));
    let early = std::mem::take(&mut *server.links.lock().unwrap());   // (let go of it before telling Hoard)
    for url in early {
        server.tell(json!({"event": "open", "url": url}));
    }
    let stdout = child.stdout.take().ok_or("no output from Hoard's server")?;
    {
        let (app, server) = (app.clone(), server.clone());
        std::thread::spawn(move || {
            for line in BufReader::new(stdout).lines() {
                let Ok(line) = line else { break };
                if let Some(message) = line.strip_prefix(MARK).and_then(|m| serde_json::from_str::<Value>(m).ok()) {
                    handle(&app, &server, message);
                }
            }
        });
    }
    let (app, server) = (app.clone(), server.clone());
    std::thread::spawn(move || {
        let status = child.wait();
        server.leaving.store(true, Ordering::SeqCst);
        if install_update(&app, &server) {
            return;
        }
        let failed = !matches!(&status, Ok(s) if s.success());
        if failed && !server.opened.load(Ordering::SeqCst) {   // (one that ended well never opened: a second start)
            let why = why_not_started(&server);
            eprintln!("Hoard: {why} ({status:?})");   // (said where it was started from too: a dialog no one sees, in CI)
            app.dialog()
                .message(why)
                .title("Hoard")
                .kind(MessageDialogKind::Error)
                .blocking_show();
        }
        app.exit(0);
    });
    Ok(())
}

fn main() {
    // The AppImage brings its own WebKit, which draws through the graphics card's buffers (DMA-BUF) by default: on
    // some drivers (NVIDIA's, and some Wayland desktops) the page then crashes or stays blank (issue #423). It draws
    // without them there, as many apps' AppImages do; set WEBKIT_DISABLE_DMABUF_RENDERER=0 to have them back. (Before
    // anything else starts: WebKit reads it once.)
    #[cfg(target_os = "linux")]
    if std::env::var_os("APPIMAGE").is_some() && std::env::var_os("WEBKIT_DISABLE_DMABUF_RENDERER").is_none() {
        std::env::set_var("WEBKIT_DISABLE_DMABUF_RENDERER", "1");
    }
    // Issue #473: once Hoard's page has stopped while drawing with the graphics card, the window draws without it
    // (watch_page), from the start (WebKit reads this once too).
    #[cfg(target_os = "linux")]
    let plain = plain_from_start();
    #[cfg(target_os = "linux")]
    if plain && std::env::var_os("WEBKIT_DISABLE_COMPOSITING_MODE").is_none() {
        std::env::set_var("WEBKIT_DISABLE_COMPOSITING_MODE", "1");
    }
    let server = Arc::new(Server {
        stdin: Mutex::new(None),
        origin: Mutex::new(None),
        opened: AtomicBool::new(false),
        leaving: AtomicBool::new(false),
        update: Mutex::new(None),
        updating: AtomicBool::new(false),
        install: AtomicBool::new(false),
        links: Mutex::new(Vec::new()),
        log: Mutex::new(None),
        said: Mutex::new(None),
    });
    let mut builder = tauri::Builder::default();
    if updates_here() {   // (only where this copy can update itself: with the updates' key, and not the Flatpak)
        builder = builder.plugin(tauri_plugin_updater::Builder::new().pubkey(UPDATE_KEY.trim()).build());
    }
    let app = builder
        .plugin(tauri_plugin_deep_link::init())   // (hoard:// in the installers, from tauri.conf.json: issue #396)
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_opener::init())
        .plugin(
            tauri_plugin_window_state::Builder::default()
                .with_state_flags(StateFlags::all() & !StateFlags::VISIBLE) // (it shows once Hoard's page is ready)
                .build(),
        )
        .manage(server.clone())
        .setup(move |app| {
            // An AppImage isn't installed, so nothing told the desktop it opens hoard:// links: it says so itself,
            // each time it starts (where it is may have changed).
            #[cfg(target_os = "linux")]
            if std::env::var_os("APPIMAGE").is_some() {
                let _ = app.deep_link().register_all();
            }
            let handle = app.handle().clone();
            let (watch, open) = (server.clone(), app.handle().clone());
            #[cfg_attr(not(any(target_os = "linux", windows)), allow(unused_variables))]
            let window = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
                .title("Hoard")
                .inner_size(1440.0, 920.0)
                .min_inner_size(900.0, 600.0)
                .visible(false)
                .background_color(tauri::window::Color(0x22, 0x1c, 0x17, 0xff))
                .initialization_script(LINKS)
                .initialization_script(DROPS)
                .on_navigation(move |url| {
                    if stays(&watch, url) {
                        return true;
                    }
                    open_outside(&open, url);
                    false
                })
                .on_download(|_, _| false) // (Hoard saves what it makes itself, as in its own window)
                // Hoard's page does its own drag and drop: a product onto another, a project into a folder,
                // saved pages dropped in from outside. Tauri's handler would take every drag for itself, and on
                // Windows the page then saw none of them (issue #313).
                .disable_drag_drop_handler()
                .build()?;
            #[cfg(target_os = "linux")]
            watch_page(&window, app.handle().clone(), server.clone(), plain);
            #[cfg(windows)]
            hear_drops(&window, server.clone());   // (where what's dropped on the page is: a folder to link in Local)
            if let Err(why) = start_server(&handle, &server) {
                eprintln!("Hoard couldn't start its server ({why}).");   // (and where it was started from)
                handle
                    .dialog()
                    .message(format!("Hoard couldn't start its server ({why})."))
                    .title("Hoard")
                    .kind(MessageDialogKind::Error)
                    .blocking_show();
                handle.exit(1);
            }
            #[cfg(target_os = "linux")]
            server.tell(json!({"event": "note", "text": graphics(plain)}));   // (what it draws with, for Hoard's log)
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                let server = window.state::<Arc<Server>>();
                if !server.leaving.load(Ordering::SeqCst) {
                    api.prevent_close(); // (Hoard decides: the taskbar, asking about a task, or quitting)
                    server.tell(json!({"event": "closing", "quitting": false}));
                }
            }
        })
        .build(tauri::generate_context!())
        .expect("Hoard's window couldn't start");
    app.run(|app, event| {
        #[cfg(target_os = "macos")]
        if let RunEvent::Opened { urls } = &event {
            // (a Mac hands a link to the app that's open, or opens it for one: never as an argument)
            let server = app.state::<Arc<Server>>();
            for url in urls {
                server.open_link(url.to_string());
            }
        }
        if let RunEvent::ExitRequested { api, code, .. } = event {
            let server = app.state::<Arc<Server>>();
            if code.is_none() && !server.leaving.load(Ordering::SeqCst) {
                api.prevent_exit(); // Command-Q on a Mac: Hoard decides, as Quit Hoard does
                server.tell(json!({"event": "closing", "quitting": true}));
            }
        }
    });
}
