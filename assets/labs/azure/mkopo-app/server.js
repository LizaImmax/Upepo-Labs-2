// Mkopo Credit SMS service — training app for Upepo Labs (Azure Lab 10).
// No frameworks, no dependencies. All data is fictional.
//
// The app needs an SMS provider key in the SMS_API_KEY environment variable.
// It never prints the whole key: only enough to tell versions apart.

const http = require("http");

const PORT = process.env.PORT || 8080;

function keyStatus() {
  const key = process.env.SMS_API_KEY || "";
  if (!key) return { state: "missing", shown: "(not set)" };
  if (key.startsWith("@Microsoft.KeyVault")) return { state: "unresolved", shown: "Key Vault reference not resolved" };
  return { state: "loaded", shown: key.slice(0, 8) + "…" + key.slice(-4) };
}

const server = http.createServer((req, res) => {
  const path = req.url.split("?")[0];
  const k = keyStatus();

  if (path === "/health") {
    res.writeHead(k.state === "loaded" ? 200 : 503, { "Content-Type": "application/json" });
    return res.end(JSON.stringify({ status: k.state === "loaded" ? "ok" : "degraded", smsKey: k.state, key: k.shown }));
  }

  if (path === "/") {
    console.log(`[status] sms_key=${k.state}`);
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    return res.end(`<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mkopo Credit · SMS service</title>
<style>body{font-family:system-ui,sans-serif;background:#f4f7fb;color:#13233f;margin:0}header{background:#0f5132;color:#fff;padding:20px 24px}
main{max-width:560px;margin:32px auto;padding:0 20px}.card{background:#fff;border:1px solid #dbe3ef;border-radius:12px;padding:24px}
code{font-size:18px}.ok{color:#0f5132}.bad{color:#9b1c1c}</style></head>
<body><header><h1>Mkopo Credit</h1><p>Loan reminder SMS service</p></header><main><div class="card">
<p>SMS provider key: <strong class="${k.state === "loaded" ? "ok" : "bad"}">${k.state}</strong></p>
<p><code>${k.shown}</code></p>
<p>Reminders ${k.state === "loaded" ? "are being sent" : "are paused until the key is available"}.</p>
</div></main></body></html>`);
  }

  res.writeHead(404, { "Content-Type": "text/plain" });
  res.end("Not found");
});

server.listen(PORT, () => console.log(`[startup] Mkopo SMS service on port ${PORT}, sms_key=${keyStatus().state}`));
