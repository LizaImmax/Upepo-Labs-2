// Pesa Haraka payments API — training app for Upepo Labs (Azure Lab 9).
// No frameworks, no dependencies. All data is fictional.
//
// POST /pay calls a simulated mobile-money gateway. Every 5th call the
// gateway is slow (1500 ms). If the app's timeout (GATEWAY_TIMEOUT_MS,
// default 1000) is shorter than that, the payment fails with HTTP 502.

const http = require("http");

const PORT = process.env.PORT || 8080;
const TIMEOUT_MS = parseInt(process.env.GATEWAY_TIMEOUT_MS || "1000", 10);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let calls = 0;

const json = (res, code, body) => {
  res.writeHead(code, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body));
};

const server = http.createServer(async (req, res) => {
  const path = req.url.split("?")[0];

  if (path === "/health") return json(res, 200, { status: "ok", gatewayTimeoutMs: TIMEOUT_MS });

  if (path === "/pay" && req.method === "POST") {
    calls += 1;
    const ref = "PH" + String(100000 + calls);
    const gatewayMs = calls % 5 === 0 ? 1500 : 120;
    await sleep(Math.min(gatewayMs, TIMEOUT_MS));
    if (gatewayMs > TIMEOUT_MS) {
      console.error(`[payment] ref=${ref} status=FAILED reason=gateway_timeout waited_ms=${TIMEOUT_MS} gateway_ms=${gatewayMs}`);
      return json(res, 502, { ref, status: "failed", message: "Payment could not be completed. Please try again." });
    }
    console.log(`[payment] ref=${ref} status=OK gateway_ms=${gatewayMs}`);
    return json(res, 200, { ref, status: "ok" });
  }

  if (path === "/") {
    res.writeHead(200, { "Content-Type": "text/plain" });
    return res.end("Pesa Haraka payments API. POST /pay to make a payment, GET /health for status.\n");
  }

  json(res, 404, { error: "not found" });
});

server.listen(PORT, () => console.log(`[startup] Pesa Haraka API on port ${PORT}, gateway timeout ${TIMEOUT_MS} ms`));
