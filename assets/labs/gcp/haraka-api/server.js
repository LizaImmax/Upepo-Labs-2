// Haraka Eats delivery API - version 1
// Upepo Labs GCP Lab 3. No dependencies: only Node's built-in http module.
const http = require("http");

const VERSION = "1";
const PORT = process.env.PORT || 8080; // Cloud Run tells the container which port to use
const REVISION = process.env.K_REVISION || "local";

const restaurants = [
  { id: 1, name: "Mama Rose's Rolex", area: "Wandegeya", eta_min: 20 },
  { id: 2, name: "Kabalagala Grill", area: "Kabalagala", eta_min: 35 },
  { id: 3, name: "Nakasero Luwombo House", area: "Nakasero", eta_min: 30 },
  { id: 4, name: "Ntinda Chapati Corner", area: "Ntinda", eta_min: 25 }
];

function log(severity, message, extra) {
  // One JSON object per line: Cloud Logging turns these fields into searchable fields
  console.log(JSON.stringify({ severity, message, version: VERSION, revision: REVISION, ...extra }));
}

function send(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body, null, 2));
}

// Simulates real work (pricing, database lookups) by keeping the CPU busy
function busyWork(ms) {
  const end = Date.now() + ms;
  let x = 0;
  while (Date.now() < end) { x += Math.sqrt(Math.random()); }
  return x;
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://localhost");
  const started = Date.now();
  res.on("finish", () => log(res.statusCode >= 500 ? "ERROR" : res.statusCode >= 400 ? "WARNING" : "INFO", "request",
    { path: url.pathname, status: res.statusCode, ms: Date.now() - started }));

  if (url.pathname === "/") {
    send(res, 200, { service: "haraka-eats-api", version: VERSION, revision: REVISION });
  } else if (url.pathname === "/restaurants") {
    send(res, 200, restaurants);
  } else if (url.pathname === "/quote") {
    const km = Number(url.searchParams.get("km") || 0);
    if (!(km > 0 && km <= 30)) return send(res, 400, { error: "km must be between 0 and 30" });
    send(res, 200, { km, delivery_fee: 2000 + Math.round(km * 700), version: VERSION });
  } else if (url.pathname === "/work") {
    const ms = Math.min(Number(url.searchParams.get("ms") || 200), 2000);
    busyWork(ms);
    send(res, 200, { worked_ms: ms, revision: REVISION });
  } else {
    send(res, 404, { error: "not found" });
  }
});

server.listen(PORT, () => log("INFO", `Haraka Eats API v${VERSION} listening on ${PORT}`));
