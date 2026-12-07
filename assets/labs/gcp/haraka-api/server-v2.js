// Haraka Eats delivery API - version 2
// New in v2: prices show a currency, a lunch-hour surcharge, and a payments status check.
const http = require("http");

const VERSION = "2";
const PORT = process.env.PORT || 8080;
const REVISION = process.env.K_REVISION || "local";

// v2 refuses to start without its configuration. Failing loudly at startup is
// safer than quoting prices in the wrong currency to thousands of customers.
const CURRENCY = process.env.CURRENCY;
if (!CURRENCY) {
  console.error(JSON.stringify({ severity: "ERROR", message: "CURRENCY environment variable is required (e.g. UGX). Refusing to start." }));
  process.exit(1);
}
const LUNCH_SURCHARGE = Number(process.env.LUNCH_SURCHARGE || 500);
const PAYMENT_API_KEY = process.env.PAYMENT_API_KEY || ""; // from Secret Manager, never from code

const restaurants = [
  { id: 1, name: "Mama Rose's Rolex", area: "Wandegeya", eta_min: 20 },
  { id: 2, name: "Kabalagala Grill", area: "Kabalagala", eta_min: 35 },
  { id: 3, name: "Nakasero Luwombo House", area: "Nakasero", eta_min: 30 },
  { id: 4, name: "Ntinda Chapati Corner", area: "Ntinda", eta_min: 25 }
];

function log(severity, message, extra) {
  console.log(JSON.stringify({ severity, message, version: VERSION, revision: REVISION, ...extra }));
}

function send(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body, null, 2));
}

function busyWork(ms) {
  const end = Date.now() + ms;
  let x = 0;
  while (Date.now() < end) { x += Math.sqrt(Math.random()); }
  return x;
}

function isLunchHour() {
  // Kampala is UTC+3. Lunch rush: 12:00-14:00 local time
  const hour = (new Date().getUTCHours() + 3) % 24;
  return hour >= 12 && hour < 14;
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://localhost");
  const started = Date.now();
  res.on("finish", () => log(res.statusCode >= 500 ? "ERROR" : res.statusCode >= 400 ? "WARNING" : "INFO", "request",
    { path: url.pathname, status: res.statusCode, ms: Date.now() - started }));

  if (url.pathname === "/") {
    send(res, 200, { service: "haraka-eats-api", version: VERSION, revision: REVISION, currency: CURRENCY });
  } else if (url.pathname === "/restaurants") {
    send(res, 200, restaurants);
  } else if (url.pathname === "/quote") {
    const km = Number(url.searchParams.get("km") || 0);
    if (!(km > 0 && km <= 30)) return send(res, 400, { error: "km must be between 0 and 30" });
    const base = 2000 + Math.round(km * 700);
    const surcharge = isLunchHour() ? LUNCH_SURCHARGE : 0;
    send(res, 200, { km, delivery_fee: base + surcharge, lunch_surcharge: surcharge, currency: CURRENCY, version: VERSION });
  } else if (url.pathname === "/payments/status") {
    // Never return a secret. Prove it's configured by showing only the last 4 characters.
    send(res, 200, PAYMENT_API_KEY
      ? { payments: "configured", key_ends_with: PAYMENT_API_KEY.slice(-4) }
      : { payments: "NOT configured", hint: "Set PAYMENT_API_KEY from Secret Manager" });
  } else if (url.pathname === "/work") {
    const ms = Math.min(Number(url.searchParams.get("ms") || 200), 2000);
    busyWork(ms);
    send(res, 200, { worked_ms: ms, revision: REVISION });
  } else {
    send(res, 404, { error: "not found" });
  }
});

server.listen(PORT, () => log("INFO", `Haraka Eats API v${VERSION} listening on ${PORT} (${CURRENCY})`));
