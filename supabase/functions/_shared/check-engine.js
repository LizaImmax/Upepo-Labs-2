// Check My Work: evaluates a lab check against pasted output or a fetched page.
// This file is the source. tools/checks.py copies it to /check-engine.js for
// the browser, so the learner sees the same verdict the server records.

export const MAX_EVIDENCE = 20000;

function rx(rule, key) {
  return new RegExp(rule[key], rule.flags ?? "i");
}

// Each rule gives { ok, hint }. A check passes when every rule is ok.
export function evaluatePaste(check, text) {
  const out = String(text ?? "").slice(0, MAX_EVIDENCE);
  if (!out.trim()) {
    return { passed: false, results: [{ ok: false, hint: "Paste the command's output first." }] };
  }
  const results = check.rules.map((rule) => {
    let ok = false;
    if ("count" in rule) {
      const n = (out.match(new RegExp(rule.count, (rule.flags ?? "i") + "g")) || []).length;
      ok = n >= (rule.min ?? 1);
    } else if ("not" in rule) {
      ok = !rx(rule, "not").test(out);
    } else if ("re" in rule) {
      ok = rx(rule, "re").test(out);
    }
    return { ok, hint: rule.hint };
  });
  return { passed: results.every((r) => r.ok), results };
}

// Live checks only fetch URLs on the hosts the check names.
export function validateLiveUrl(check, raw) {
  let url;
  try {
    url = new URL(String(raw ?? "").trim());
  } catch {
    return { ok: false, error: "That is not a full URL. Start it with http:// or https://." };
  }
  if (url.protocol !== "http:" && url.protocol !== "https:") {
    return { ok: false, error: "Use an http:// or https:// URL." };
  }
  if (url.username || url.password) return { ok: false, error: "Remove the user name or password from the URL." };
  if (url.port && url.port !== "80" && url.port !== "443") return { ok: false, error: "Use the default port." };
  const host = url.hostname.toLowerCase();
  if (/^[\d.]+$/.test(host) || host.includes(":")) {
    return { ok: false, error: "Use the service's DNS name, not an IP address." };
  }
  if (!new RegExp(check.host, "i").test(host)) {
    return { ok: false, error: "This URL is not on the service this lab uses. Compare it with the example above the box." };
  }
  if (check.path && !new RegExp(check.path).test(url.pathname)) {
    return { ok: false, error: "The host is right but the path is not. Compare it with the example above the box." };
  }
  url.hash = "";
  return { ok: true, url: url.toString() };
}

// response: { status, body, headers } where headers is a plain object with
// lower-case names.
export function evaluateLive(check, response) {
  const body = String(response.body ?? "").slice(0, 200000);
  const headers = response.headers || {};
  const results = check.rules.map((rule) => {
    let ok = false;
    if ("status" in rule) ok = response.status === rule.status;
    else if ("header" in rule) ok = rx(rule, "re").test(String(headers[rule.header.toLowerCase()] ?? ""));
    else if ("re" in rule) ok = rx(rule, "re").test(body);
    return { ok, hint: rule.hint };
  });
  return { passed: results.every((r) => r.ok), results };
}

export function findCheck(data, labId, checkId) {
  const lab = data.labs?.[labId] ?? data[labId];
  const checks = lab?.checks ?? lab;
  return Array.isArray(checks) ? checks.find((c) => c.id === checkId) ?? null : null;
}
