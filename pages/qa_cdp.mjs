// Screenshot pages at an exact CSS width through the Chrome DevTools Protocol.
// Headless Chrome clamps --window-size to about 548 px wide, so a true 390 px phone layout needs device emulation.
// Usage: node qa_cdp.mjs <jobs.json>   jobs = [{url, png, width, height}]   (height = max screenshot height)
// Prints one JSON line per job: {png, width, scrollWidth, height}. scrollWidth > width means sideways scroll.
// Chrome runs headless with its own --user-data-dir (argv[3]) and is killed before exit.
import { spawn } from "node:child_process";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const jobs = JSON.parse(readFileSync(process.argv[2], "utf8"));
const profile = process.argv[3];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn(CHROME, ["--headless=new", `--user-data-dir=${profile}`, "--remote-debugging-port=0", "--hide-scrollbars",
  "--no-first-run", "--mute-audio", "--disable-extensions", "about:blank"], { stdio: "ignore", windowsHide: true });
try {
  const portFile = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
  const port = readFileSync(portFile, "utf8").split("\n")[0].trim();
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r));
  let id = 0; const pending = new Map(); const waiters = [];
  ws.addEventListener("message", (e) => {
    const m = JSON.parse(e.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    else if (m.method) waiters.filter((w) => w.method === m.method).forEach((w) => w.resolve(m));
  });
  const send = (method, params = {}) => new Promise((resolve) => { const i = ++id; pending.set(i, resolve); ws.send(JSON.stringify({ id: i, method, params })); });
  const once = (method, ms) => new Promise((resolve) => { const w = { method, resolve }; waiters.push(w); setTimeout(resolve, ms); });
  const evalJs = async (expr) => (await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true })).result?.result?.value;
  await send("Page.enable");
  for (const job of jobs) {
    const mobile = job.width < 800;
    await send("Emulation.setDeviceMetricsOverride", { width: job.width, height: 900, deviceScaleFactor: 1, mobile });
    const loaded = once("Page.loadEventFired", 30000);
    await send("Page.navigate", { url: job.url });
    await loaded;
    // Wait for every image (lazy ones included: scroll through the page) and web fonts.
    await evalJs(`(async()=>{const h=document.documentElement.scrollHeight;for(let y=0;y<h;y+=800){scrollTo(0,y);await new Promise(r=>setTimeout(r,60));}scrollTo(0,0);
      await document.fonts.ready;await Promise.all([...document.images].map(i=>i.complete?0:new Promise(r=>{i.onload=i.onerror=r;setTimeout(r,8000);})));return 1;})()`);
    await sleep(500);
    const m = await evalJs(`({sw:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight})`);
    const height = Math.min(m.h, job.height);
    const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x: 0, y: 0, width: job.width, height, scale: 1 } });
    writeFileSync(job.png, Buffer.from(shot.result.data, "base64"));
    console.log(JSON.stringify({ png: job.png, width: job.width, scrollWidth: m.sw, height: m.h }));
  }
  ws.close();
} finally {
  chrome.kill();
}
