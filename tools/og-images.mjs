// Generates a 1200×630 share image for every live lab: assets/og/<lab id>.jpg
//
//   node tools/og-images.mjs        (needs Playwright with Chromium)
//
// Then run python3 tools/layout.py so each lab page points at its image.
import { readFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
globalThis.window = {};
require(path.join(ROOT, "labs-data.js"));
const labs = window.UPEPO_LABS.filter((l) => !l.comingSoon);

const logo = `data:image/png;base64,${readFileSync(path.join(ROOT, "assets/brand/upepo-mark.png")).toString("base64")}`;
const PROVIDERS = {
  aws: { name: "AWS", color: "#ff9900" },
  azure: { name: "Microsoft Azure", color: "#3b9cff" },
  gcp: { name: "Google Cloud", color: "#34c38f" },
  security: { name: "Security", color: "#ff6b6b" },
  kubernetes: { name: "Kubernetes", color: "#5b8def" },
  multicloud: { name: "Multicloud", color: "#a78bfa" },
  ai: { name: "AI", color: "#f472b6" },
  data: { name: "Data", color: "#fbbf24" },
  devops: { name: "DevOps", color: "#34d399" },
  apis: { name: "APIs", color: "#3dd3f5" },
  salesforce: { name: "Salesforce", color: "#38bdf8" },
};
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const card = (lab) => {
  const p = PROVIDERS[lab.provider];
  const pathway = (lab.pathway || "foundational").replace(/^./, (c) => c.toUpperCase());
  const free = typeof lab.free === "boolean" ? lab.free : (lab.pathway || "foundational") === "foundational" && lab.num <= 5;
  return `<!DOCTYPE html><html><head>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600&family=Plus+Jakarta+Sans:wght@700;800&display=swap">
<style>
  *{margin:0;box-sizing:border-box}
  body{width:1200px;height:630px;font-family:Inter,system-ui,sans-serif;color:#e8f0fb;
    background:radial-gradient(900px 500px at 85% -10%,rgba(61,211,245,.28),transparent 60%),
               radial-gradient(700px 500px at -10% 110%,rgba(74,163,255,.22),transparent 60%),#060d1a;
    padding:64px 72px;display:flex;flex-direction:column}
  .top{display:flex;align-items:center;gap:16px;font-family:"Plus Jakarta Sans",sans-serif;font-weight:800;font-size:30px}
  .top img{width:56px;height:56px}
  .top span{color:#3dd3f5}
  .chips{margin-top:auto;display:flex;gap:12px}
  .chip{font-size:22px;font-weight:600;padding:8px 18px;border-radius:999px;border:2px solid rgba(255,255,255,.16)}
  .prov{border-color:${p.color};color:${p.color}}
  .free{background:#3dd3f5;color:#060d1a;border-color:#3dd3f5}
  .num{margin-top:28px;font-size:26px;font-weight:600;color:#8fa3bf;letter-spacing:.04em;text-transform:uppercase}
  h1{margin-top:10px;font-family:"Plus Jakarta Sans",sans-serif;font-weight:800;font-size:64px;line-height:1.08;letter-spacing:-.02em;max-width:1000px}
  .tags{margin-top:22px;font-size:24px;color:#b6c6dc}
  .bar{position:absolute;left:0;right:0;bottom:0;height:10px;background:linear-gradient(90deg,#4aa3ff,#3dd3f5)}
</style></head><body>
  <div class="top"><img src="${logo}" alt="">Upepo <span>Labs</span></div>
  <div class="chips"><span class="chip prov">${esc(p.name)}</span><span class="chip">${esc(pathway)}</span>${free ? '<span class="chip free">Free</span>' : ""}</div>
  <p class="num">Lab ${lab.num}</p>
  <h1>${esc(lab.title)}</h1>
  <p class="tags">${esc(lab.tags.join("  ·  "))}</p>
  <div class="bar"></div>
</body></html>`;
};

mkdirSync(path.join(ROOT, "assets/og"), { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
for (const lab of labs) {
  await page.setContent(card(lab), { waitUntil: "networkidle" }).catch(() => page.setContent(card(lab)));
  await page.screenshot({ path: path.join(ROOT, "assets/og", `${lab.id}.jpg`), type: "jpeg", quality: 86 });
}
await browser.close();
console.log(`wrote ${labs.length} images to assets/og/`);
