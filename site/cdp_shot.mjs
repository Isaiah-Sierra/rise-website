// Screenshot pages at an exact viewport through the DevTools protocol.
// Why: headless Chrome's --window-size has a ~550px minimum width, so a CLI
// --screenshot at 390 crops a 548px layout. Emulation.setDeviceMetricsOverride gives a true 390.
// Usage: node cdp_shot.mjs <profileDir> <jobs.json>   jobs: [{url, png, width, height, mobile}]
// Launches its own hidden headless Chrome and kills it before exiting.
import { spawn } from "node:child_process";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const [profile, jobsFile] = process.argv.slice(2);
const jobs = JSON.parse(readFileSync(jobsFile, "utf8"));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn(CHROME, ["--headless=new", `--user-data-dir=${profile}`, "--remote-debugging-port=0", "--hide-scrollbars",
  "--no-first-run", "--disable-extensions", "--mute-audio", "about:blank"], { stdio: "ignore", windowsHide: true });

let ws;
try {
  const portFile = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
  const port = readFileSync(portFile, "utf8").split("\n")[0].trim();
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const page = targets.find((t) => t.type === "page");
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  let id = 0;
  const pending = new Map();
  const waiters = [];
  ws.addEventListener("message", (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    else if (m.method) waiters.filter((w) => w.method === m.method).forEach((w) => w.resolve(m));
  });
  const send = (method, params = {}) => new Promise((resolve) => { const i = ++id; pending.set(i, resolve); ws.send(JSON.stringify({ id: i, method, params })); });
  const once = (method, ms) => new Promise((resolve) => { const w = { method, resolve }; waiters.push(w); setTimeout(resolve, ms); });
  await send("Page.enable");
  for (const j of jobs) {
    await send("Emulation.setDeviceMetricsOverride", { width: j.width, height: j.height, deviceScaleFactor: 1, mobile: !!j.mobile });
    await send("Emulation.setTouchEmulationEnabled", { enabled: !!j.mobile });
    const loaded = once("Page.loadEventFired", 30000);
    await send("Page.navigate", { url: j.url });
    await loaded;
    await sleep(6000);
    // Width probe: with mobile emulation an overflowing page widens the layout viewport, so also list
    // the deepest elements whose right edge passes the target width.
    const probe = await send("Runtime.evaluate", { expression: `JSON.stringify({w: innerWidth, sw: document.documentElement.scrollWidth,
      over: [...document.querySelectorAll("body *")].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > ${j.width} + 1 && ![...e.children].some(c => c.getBoundingClientRect().right > ${j.width} + 1); })
        .slice(0, 4).map(e => e.tagName.toLowerCase() + "." + [...e.classList].slice(0, 3).join(".") + " r=" + Math.round(e.getBoundingClientRect().right))})`, returnByValue: true });
    if (j.eval) { const r = await send("Runtime.evaluate", { expression: j.eval, returnByValue: true }); console.log("eval:", JSON.stringify(r.result?.result?.value)); }
    let y = 0;
    if (!j.selector) { await send("Runtime.evaluate", { expression: "scrollTo(0, 0)" }); await sleep(500); }
    if (j.selector) {
      const r = await send("Runtime.evaluate", { expression: `(() => { const e = document.querySelector(${JSON.stringify(j.selector)}); if (!e) return -1; e.scrollIntoView({block: "start"}); return Math.max(0, Math.round(e.getBoundingClientRect().top + scrollY - 80)); })()`, returnByValue: true });
      y = r.result?.result?.value ?? -1;
      if (y < 0) { console.log(j.png.split(/[\\/]/).pop(), "selector not found", j.selector); continue; }
      await sleep(2500);
    }
    const shot = await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y, width: j.width, height: j.clipHeight || j.height, scale: 1 }, captureBeyondViewport: true });
    writeFileSync(j.png, Buffer.from(shot.result.data, "base64"));
    console.log(j.png.split(/[\\/]/).pop(), probe.result?.result?.value);
  }
} finally {
  try { ws?.close(); } catch {}
  chrome.kill();
}
