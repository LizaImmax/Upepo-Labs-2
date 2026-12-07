// Supabase Edge Function: Check My Work.
//
// Deploy:  supabase functions deploy verify-lab
// (JWT verification stays on: only signed-in learners can call it.)
//
// Body: { lab_id, check_id, evidence }   evidence = pasted output (paste checks)
//                                         or the learner's public URL (live checks)
// The function evaluates the check with the same engine the page uses, then
// records the result. Live checks are fetched here, so they cannot be faked
// by editing the page. When every check of a lab has passed, the lab is
// marked verified and appears on the learner's portfolio.

import { evaluateLive, evaluatePaste, findCheck, validateLiveUrl } from "../_shared/check-engine.js";
import data from "../_shared/checks.json" with { type: "json" };
import { admin, CORS, json, learner } from "../_shared/learner.ts";

const FETCH_TIMEOUT_MS = 8000;
const MAX_BODY = 200_000;
const MAX_CHECKS_PER_10_MIN = 30;
const COOLDOWN_MS = 5000;

type Lab = { rank: number; provider: string; num: number; checks: { id: string; mode: string }[] };
const LABS = (data as { labs: Record<string, Lab> }).labs;

async function fetchPage(url: string) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), FETCH_TIMEOUT_MS);
  try {
    const res = await fetch(url, {
      redirect: "manual",
      signal: ctrl.signal,
      headers: { "User-Agent": "UpepoLabs-CheckMyWork/1.0", Accept: "text/html,application/json,*/*" },
    });
    const reader = res.body?.getReader();
    let body = "";
    if (reader) {
      const dec = new TextDecoder();
      while (body.length < MAX_BODY) {
        const { done, value } = await reader.read();
        if (done) break;
        body += dec.decode(value, { stream: true });
      }
      reader.cancel().catch(() => {});
    }
    const headers: Record<string, string> = {};
    res.headers.forEach((v, k) => (headers[k.toLowerCase()] = v));
    return { status: res.status, body, headers };
  } finally {
    clearTimeout(timer);
  }
}

// Certificate IDs: UPL-<cloud>-F-<8 characters>, no look-alike characters.
const CERT_CLOUD: Record<string, string> = { aws: "AWS", azure: "AZ", gcp: "GCP" };
const ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
function certificateId(provider: string) {
  const bytes = crypto.getRandomValues(new Uint8Array(8));
  return `UPL-${CERT_CLOUD[provider]}-F-${Array.from(bytes, (b) => ALPHABET[b % ALPHABET.length]).join("")}`;
}

// Issues the Foundational certificate for a cloud once Labs 1-10 of that
// cloud are all verified. Returns the certificate ID, or null.
async function maybeCertify(db: ReturnType<typeof admin>, userId: string, provider: string) {
  const needed = Object.entries(LABS)
    .filter(([, l]) => l.provider === provider && l.num >= 1 && l.num <= 10)
    .map(([id]) => id);
  if (needed.length !== 10 || !CERT_CLOUD[provider]) return null;
  const { data: rows } = await db.from("lab_verifications").select("lab_id").eq("user_id", userId).in("lab_id", needed);
  if ((rows ?? []).length < needed.length) return null;
  const { data: existing } = await db
    .from("certificates")
    .select("id")
    .eq("user_id", userId)
    .eq("provider", provider)
    .eq("level", "foundational")
    .maybeSingle();
  if (existing) return { id: existing.id as string, isNew: false };
  const id = certificateId(provider);
  const { error } = await db.from("certificates").insert({ id, user_id: userId, provider, level: "foundational" });
  return error ? null : { id, isNew: true };
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
  if (req.method !== "POST") return json(405, { error: "POST only" });

  const db = admin();
  const who = await learner(req, db);
  if (!who) return json(401, { error: "Sign in to save your checks." });

  const body = await req.json().catch(() => null);
  const labId = String(body?.lab_id ?? "");
  const checkId = String(body?.check_id ?? "");
  const lab = LABS[labId];
  const check = lab ? findCheck(data, labId, checkId) : null;
  if (!lab || !check) return json(404, { error: "Unknown check." });
  if (who.rank < lab.rank) return json(403, { error: "This lab is part of a paid plan." });

  // Flood control: one attempt per check every few seconds, and a cap on how
  // many different checks one learner runs in ten minutes.
  const { data: last } = await db
    .from("lab_checks")
    .select("checked_at")
    .eq("user_id", who.id)
    .eq("lab_id", labId)
    .eq("check_id", checkId)
    .maybeSingle();
  if (last && Date.now() - Date.parse(last.checked_at) < COOLDOWN_MS) {
    return json(429, { error: "Give it a few seconds before checking again." });
  }
  const since = new Date(Date.now() - 10 * 60_000).toISOString();
  const { count } = await db
    .from("lab_checks")
    .select("check_id", { count: "exact", head: true })
    .eq("user_id", who.id)
    .gte("checked_at", since);
  if ((count ?? 0) >= MAX_CHECKS_PER_10_MIN) {
    return json(429, { error: "Too many checks in a short time. Try again in a few minutes." });
  }

  const evidence = String(body?.evidence ?? "");
  let verdict;
  let detail: Record<string, unknown> = {};
  if (check.mode === "live") {
    const target = validateLiveUrl(check, evidence);
    if (!target.ok) return json(400, { error: target.error });
    try {
      const page = await fetchPage(target.url as string);
      verdict = evaluateLive(check, page);
      detail = { url: target.url, status: page.status };
    } catch {
      verdict = {
        passed: false,
        results: [{ ok: false, hint: "We could not reach that URL within 8 seconds. Is the resource running and public?" }],
      };
      detail = { url: target.url, error: "unreachable" };
    }
  } else {
    verdict = evaluatePaste(check, evidence);
  }

  await db.from("lab_checks").upsert({
    user_id: who.id,
    lab_id: labId,
    check_id: checkId,
    mode: check.mode,
    passed: verdict.passed,
    evidence: evidence.slice(0, 4000),
    detail: { ...detail, failed: verdict.results.filter((r: { ok: boolean }) => !r.ok).map((r: { hint: string }) => r.hint) },
    checked_at: new Date().toISOString(),
  });

  // Verified when every check of the lab has passed.
  let verified = false;
  if (verdict.passed) {
    const { data: rows } = await db
      .from("lab_checks")
      .select("check_id, passed")
      .eq("user_id", who.id)
      .eq("lab_id", labId);
    const passed = new Set((rows ?? []).filter((r) => r.passed).map((r) => r.check_id));
    verified = lab.checks.every((c) => passed.has(c.id));
    if (verified) {
      const method = lab.checks.some((c) => c.mode === "live") ? "live" : "paste";
      await db.from("lab_verifications").upsert(
        { user_id: who.id, lab_id: labId, method },
        { onConflict: "user_id,lab_id", ignoreDuplicates: true },
      );
    }
  }

  const certificate = verified ? await maybeCertify(db, who.id, lab.provider) : null;

  return json(200, { passed: verdict.passed, results: verdict.results, verified, certificate, detail });
});
