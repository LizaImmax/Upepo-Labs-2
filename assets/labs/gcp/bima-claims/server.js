// Bima Bora claims API — training app for Upepo Labs (GCP Lab 10).
// No frameworks, no dependencies. All data is fictional.
//
// FAIL_EVERY=N makes every Nth claim submission fail with HTTP 500,
// simulating a bad release. 0 (the default) means never fail.

const http = require("http");

const PORT = process.env.PORT || 8080;
const FAIL_EVERY = parseInt(process.env.FAIL_EVERY || "0", 10);
const VERSION = process.env.K_REVISION || "local";
let submissions = 0;

const log = (severity, message, extra = {}) =>
  console.log(JSON.stringify({ severity, message, ...extra })); // Cloud Logging reads JSON lines as structured logs

const json = (res, code, body) => {
  res.writeHead(code, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body));
};

http.createServer((req, res) => {
  const path = req.url.split("?")[0];

  if (path === "/health") return json(res, 200, { status: "ok", revision: VERSION });

  if (path === "/claims" && req.method === "POST") {
    submissions += 1;
    const ref = "BB-" + String(50000 + submissions);
    if (FAIL_EVERY > 0 && submissions % FAIL_EVERY === 0) {
      log("ERROR", `claim ${ref} failed: policy lookup returned null`, { ref, revision: VERSION });
      return json(res, 500, { ref, status: "error", message: "We couldn't submit your claim. Please try again later." });
    }
    log("INFO", `claim ${ref} accepted`, { ref, revision: VERSION });
    return json(res, 201, { ref, status: "received" });
  }

  if (path === "/") {
    res.writeHead(200, { "Content-Type": "text/plain" });
    return res.end("Bima Bora claims API. POST /claims to submit a claim, GET /health for status.\n");
  }

  json(res, 404, { error: "not found" });
}).listen(PORT, () => log("INFO", `Bima Bora claims API on port ${PORT}, FAIL_EVERY=${FAIL_EVERY}`));
