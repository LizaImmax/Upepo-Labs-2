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

type Lab = { rank: number; checks: { id: string; mode: string }[] };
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

  return json(200, { passed: verdict.passed, results: verdict.results, verified, detail });
});
