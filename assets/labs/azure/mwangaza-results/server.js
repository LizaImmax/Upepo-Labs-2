// Mwangaza Academy results portal — training app for Upepo Labs (Azure Lab 3).
// Deliberately simple: no frameworks, no dependencies.
// All student data is fictional.

const http = require("http");
const fs = require("fs");
const path = require("path");
const { URL } = require("url");

const results = JSON.parse(fs.readFileSync(path.join(__dirname, "results.json"), "utf8"));

// Configuration comes from environment variables (App Service "App settings").
const SCHOOL_NAME = process.env.SCHOOL_NAME || "Mwangaza Academy";
const RESULTS_RELEASED = (process.env.RESULTS_RELEASED || "false").toLowerCase() === "true";

// This is how it ran on the staff-room PC.
const PORT = 3000;

const page = (title, body) => `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title} | ${SCHOOL_NAME}</title>
<style>
  body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#f4f7fb;color:#13233f;margin:0}
  header{background:#0b3d91;color:#fff;padding:20px 24px} header h1{margin:0;font-size:22px} header p{margin:4px 0 0;opacity:.8}
  main{max-width:560px;margin:32px auto;padding:0 20px}
  .card{background:#fff;border:1px solid #dbe3ef;border-radius:12px;padding:24px;margin-bottom:16px}
  input{font:inherit;padding:10px 12px;border:1px solid #b8c5da;border-radius:8px;width:100%;box-sizing:border-box}
  button{font:inherit;margin-top:12px;background:#0b3d91;color:#fff;border:0;padding:10px 18px;border-radius:8px;cursor:pointer}
  .grade{font-size:48px;font-weight:800;color:#0b3d91;margin:8px 0}
  .muted{color:#5b6b85;font-size:14px} .warn{background:#fff7e6;border-color:#f3d08a}
  footer{text-align:center;color:#8a97ad;font-size:12px;padding:24px}
</style></head>
<body><header><h1>${SCHOOL_NAME}</h1><p>Form 4 Mock Examination Results</p></header>
<main>${body}</main>
<footer>Served by ${process.env.WEBSITE_INSTANCE_ID ? "Azure App Service instance " + process.env.WEBSITE_INSTANCE_ID.slice(0, 8) : "a local computer"} · ${new Date().toISOString()}</footer>
</body></html>`;

const server = http.createServer((req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || "localhost"}`);
  const started = Date.now();

  if (url.pathname === "/health") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ status: "ok", released: RESULTS_RELEASED, students: results.length }));
    return;
  }

  if (url.pathname === "/results") {
    const adm = (url.searchParams.get("adm") || "").trim().toUpperCase();
    let body;
    if (!RESULTS_RELEASED) {
      body = `<div class="card warn"><h2>Results are not yet released</h2><p>Please check again after the official release time announced by the school.</p></div>`;
    } else {
      const student = results.find((r) => r.adm === adm);
      body = student
        ? `<div class="card"><p class="muted">${student.adm} · ${student.stream}</p><h2>${student.name}</h2>
           <p class="muted">Mean grade</p><div class="grade">${student.mean}</div><p>Total points: <strong>${student.points}</strong></p></div>
           <p><a href="/">Check another admission number</a></p>`
        : `<div class="card warn"><h2>Admission number not found</h2><p>Check the number and try again. Example: MA2026-001</p></div>
           <p><a href="/">Back</a></p>`;
    }
    console.log(`[lookup] adm=${adm || "(none)"} released=${RESULTS_RELEASED} found=${RESULTS_RELEASED && results.some((r) => r.adm === adm)} ms=${Date.now() - started}`);
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(page("Your results", body));
    return;
  }

  if (url.pathname === "/") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(page("Check results", `<div class="card"><h2>Check your results</h2>
      <form action="/results" method="get"><label for="adm" class="muted">Admission number</label>
      <input id="adm" name="adm" placeholder="MA2026-001" required><button type="submit">View results</button></form></div>
      <p class="muted">Results status: ${RESULTS_RELEASED ? "released" : "not yet released"}</p>`));
    return;
  }

  res.writeHead(404, { "Content-Type": "text/plain" });
  res.end("Not found");
});

server.listen(PORT, () => {
  console.log(`[startup] ${SCHOOL_NAME} results portal listening on port ${PORT} (released=${RESULTS_RELEASED})`);
});
