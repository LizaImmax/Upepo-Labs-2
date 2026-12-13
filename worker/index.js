// Upepo Labs edge worker (Cloudflare Workers + static assets).
//
// Every request goes to the static site, except lab pages that need a paid
// plan. For those, the worker checks the learner's plan in Supabase before
// sending the page:
//   - plan high enough  -> the full lab
//   - anything else     -> the preview only (hero, Real-World Context,
//                          The Scenario); every other section is removed
//                          on the server, so it never reaches the browser.
//
// The browser keeps the learner's Supabase access token in the
// `upepo_at` cookie (set by script.js after sign-in). The token is checked
// by Supabase itself: the worker asks for the learner's own profile with
// it, and Row Level Security only returns a row for a genuine token.

import { LAB_RANKS } from "./lab-ranks.js";

const PLAN_RANK = { free: 0, foundational: 1, intermediate: 2, expert: 3, professional: 4, premium: 4 };
const LAB_PATH = /^\/((?:[a-z]+-)?lab-\d+)(?:\.html)?$/;
const CACHE_MS = 60_000;
const tierCache = new Map(); // token -> { rank, until }

const readCookie = (request, name) => {
  const header = request.headers.get("Cookie") || "";
  for (const part of header.split(";")) {
    const [k, ...v] = part.trim().split("=");
    if (k === name) return decodeURIComponent(v.join("="));
  }
  return "";
};

export async function planRank(token, env, fetchImpl = fetch) {
  if (!token || !env.SUPABASE_URL || !env.SUPABASE_ANON_KEY) return 0;
  const hit = tierCache.get(token);
  if (hit && hit.until > Date.now()) return hit.rank;
  let rank = 0;
  try {
    const res = await fetchImpl(`${env.SUPABASE_URL.replace(/\/$/, "")}/rest/v1/profiles?select=tier,tier_expires_at`, {
      headers: { apikey: env.SUPABASE_ANON_KEY, Authorization: `Bearer ${token}`, Accept: "application/json" },
    });
    if (res.ok) {
      const rows = await res.json();
      const row = rows?.[0];
      const expires = row?.tier_expires_at ? Date.parse(row.tier_expires_at) : null;
      // A paid plan with an end date in the past counts as free.
      rank = expires !== null && expires <= Date.now() ? 0 : PLAN_RANK[row?.tier] || 0;
    }
  } catch {
    rank = 0;
  }
  tierCache.set(token, { rank, until: Date.now() + CACHE_MS });
  if (tierCache.size > 5000) tierCache.delete(tierCache.keys().next().value);
  return rank;
}

export const previewOnly = (response) =>
  new HTMLRewriter()
    .on("main[data-lab-id]", { element: (el) => el.setAttribute("data-content", "preview") })
    .on("main[data-lab-id] > section:not(.lab-hero-detail):not([data-teaser])", { element: (el) => el.remove() })
    .transform(response);

// Sent with every response: no framing by other sites, no MIME sniffing,
// referrers trimmed to the origin, and no camera/microphone/location access.
export const SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Content-Security-Policy": "frame-ancestors 'none'",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
  "Strict-Transport-Security": "max-age=31536000",
};

const withSecurityHeaders = (response) => {
  const out = new Response(response.body, response);
  for (const [k, v] of Object.entries(SECURITY_HEADERS)) out.headers.set(k, v);
  return out;
};

const privateHeaders = (response) => {
  const out = new Response(response.body, response);
  out.headers.set("Cache-Control", "private, no-store");
  out.headers.set("Vary", "Cookie");
  // The page differs by plan, so the file's ETag must not be reused for it.
  out.headers.delete("ETag");
  out.headers.delete("Last-Modified");
  return out;
};

// Paid pages are always fetched whole: no partial (Range) or "not modified"
// replies, so the preview filter always sees the complete page.
const wholeRequest = (request) => {
  const headers = new Headers(request.headers);
  for (const h of ["Range", "If-Range", "If-None-Match", "If-Modified-Since", "If-Match", "If-Unmodified-Since"]) headers.delete(h);
  return new Request(request, { headers });
};

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const match = url.pathname.match(LAB_PATH);
    const required = match ? LAB_RANKS[match[1]] || 0 : 0;
    const assetResponse = await env.ASSETS.fetch(required ? wholeRequest(request) : request);
    if (!required || !assetResponse.ok || !(assetResponse.headers.get("Content-Type") || "").includes("text/html")) {
      const out = withSecurityHeaders(assetResponse);
      // Images, PDFs and lab files rarely change: let browsers keep them for a
      // day instead of re-checking on every visit (slow mobile connections).
      if (assetResponse.ok && url.pathname.startsWith("/assets/")) out.headers.set("Cache-Control", "public, max-age=86400");
      return out;
    }
    const rank = await planRank(readCookie(request, "upepo_at"), env);
    return withSecurityHeaders(privateHeaders(rank >= required ? assetResponse : previewOnly(assetResponse)));
  },
};
