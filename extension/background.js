// Hoard's button in the browser's toolbar: on a store's product page, read that page (only then, and only that tab:
// the browser's activeTab), then open the guide beside it with what was read. Nothing is sent anywhere, and nothing
// runs in any page until you click.
"use strict";
if (typeof importScripts === "function") importScripts("read-page.js");   // (Chrome's service worker; Firefox lists it)
const ext = globalThis.browser || globalThis.chrome;

// Whether a tab is on Jinxxy, whose pages Hoard doesn't read: Jinxxy won't support, allow or endorse Hoard.
function onJinxxy(tab) {
  try {
    const host = new URL(tab.url || "").hostname.toLowerCase().replace(/\.$/, "");
    return host === "jinxxy.com" || host.endsWith(".jinxxy.com");
  } catch (e) { return false; }
}

// Read the page you clicked on, and open the guide in a tab next to it (what was read goes in its address, after #).
// A Jinxxy page isn't read at all: nothing runs in it, and the guide says why.
async function onClick(tab) {
  let read;
  if (onJinxxy(tab)) {
    read = { error: "jinxxy" };
  } else {
    try {
      const [done] = await ext.scripting.executeScript({ target: { tabId: tab.id }, func: readProductPage });
      read = (done && done.result) || {};
    } catch (e) {
      read = { error: "unreadable" };   // (a page the browser keeps extensions out of: its own, its store's)
    }
  }
  await ext.tabs.create({ url: ext.runtime.getURL("guide.html") + "#" + encodeURIComponent(JSON.stringify(read)),
                          index: tab.index + 1 });
}

ext.action.onClicked.addListener(onClick);
