// learner-emails: sends welcome, lab verified, certificate and reminder
// emails through Resend, and handles unsubscribes.
//
//   POST + header x-cron-secret   send what is due (pg_cron calls this hourly)
//        body {"dry_run": true}   preview what is due without sending
//   POST ?u=<user id>&t=<token>   unsubscribe (the email's one-click link
//                                 and the site's unsubscribe page)
//
// Deploy with --no-verify-jwt: callers are pg_cron and mail clients, not
// signed-in learners. The cron secret and the signed token protect it.
import data from "../_shared/checks.json" with { type: "json" };
import { admin, json } from "../_shared/learner.ts";
import { type Due, type Lab, render } from "./templates.ts";

const LABS = (data as { labs: Record<string, Lab> }).labs;
const SITE = (Deno.env.get("SITE_URL") ?? "https://upepo-labs-2.immaxliza.workers.dev").replace(/\/+$/, "");
const SECRET = Deno.env.get("EMAIL_SECRET") ?? "";
const BATCH = Math.min(Number(Deno.env.get("EMAIL_BATCH") ?? 50) || 50, 200);

const CORS = {
  "Access-Control-Allow-Origin": Deno.env.get("SITE_ORIGIN") ?? "*",
  "Access-Control-Allow-Headers": "content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

const enc = new TextEncoder();
const b64url = (buf: ArrayBuffer) =>
  btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

export async function unsubscribeToken(userId: string, secret = SECRET): Promise<string> {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(await crypto.subtle.sign("HMAC", key, enc.encode(`unsubscribe:${userId}`))).slice(0, 32);
}

function sameString(a: string, b: string) {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

async function unsubscribe(u: string, t: string) {
  if (!SECRET || !UUID.test(u) || !sameString(t, await unsubscribeToken(u))) {
    return new Response(JSON.stringify({ error: "This unsubscribe link is not valid." }), {
      status: 400, headers: { ...CORS, "Content-Type": "application/json" },
    });
  }
  const { error } = await admin().from("profiles").update({ email_opt_out: true }).eq("id", u);
  if (error) {
    return new Response(JSON.stringify({ error: "Could not update your settings. Try again." }), {
      status: 500, headers: { ...CORS, "Content-Type": "application/json" },
    });
  }
  return new Response(JSON.stringify({ ok: true }), { headers: { ...CORS, "Content-Type": "application/json" } });
}

async function sendOne(due: Due, unsub: string, email: { subject: string; html: string; text: string }) {
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${Deno.env.get("RESEND_API_KEY")}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: Deno.env.get("EMAIL_FROM") ?? "Upepo Labs <labs@upepo.io>",
      reply_to: Deno.env.get("EMAIL_REPLY_TO") ?? "upepoecosystem@gmail.com",
      to: [due.email],
      subject: email.subject,
      html: email.html,
      text: email.text,
      headers: {
        "List-Unsubscribe": `<${unsub}>`,
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
      },
      tags: [{ name: "kind", value: due.kind }],
    }),
  });
  if (!res.ok) throw new Error(`Resend ${res.status}: ${(await res.text()).slice(0, 200)}`);
}

async function run(dryRun: boolean) {
  const db = admin();
  const { data: rows, error } = await db.rpc("emails_due", { p_limit: BATCH });
  if (error) return json(500, { error: error.message });
  const due = (rows ?? []) as Due[];
  const fnUrl = `${Deno.env.get("SUPABASE_URL")}/functions/v1/learner-emails`;
  const out = { due: due.length, sent: 0, failed: 0, skipped: 0, preview: [] as { kind: string; subject: string }[] };

  for (const d of due) {
    const t = await unsubscribeToken(d.user_id);
    const q = `u=${encodeURIComponent(d.user_id)}&t=${encodeURIComponent(t)}`;
    const email = render(d, { site: SITE, labs: LABS, unsubscribeUrl: `${SITE}/unsubscribe?${q}` });
    if (dryRun) {
      out.preview.push({ kind: d.kind, subject: email.subject });
      continue;
    }
    // Claim the email first, so two overlapping runs can't both send it.
    const { data: claimed, error: claimErr } = await db
      .from("email_log")
      .upsert({ user_id: d.user_id, kind: d.kind, ref: d.ref }, { onConflict: "user_id,kind,ref", ignoreDuplicates: true })
      .select("user_id");
    if (claimErr || !claimed?.length) { out.skipped++; continue; }
    try {
      await sendOne(d, `${fnUrl}?${q}`, email);
      out.sent++;
    } catch (e) {
      console.error("send failed", d.kind, String(e));
      await db.from("email_log").delete().match({ user_id: d.user_id, kind: d.kind, ref: d.ref });
      out.failed++;
    }
    await new Promise((r) => setTimeout(r, 600)); // stay under Resend's 2 requests a second
  }
  return json(200, out);
}

if (import.meta.main) {
  Deno.serve(async (req) => {
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    if (req.method !== "POST") return json(405, { error: "POST only" });
    const url = new URL(req.url);

    const u = url.searchParams.get("u");
    if (u) return unsubscribe(u, url.searchParams.get("t") ?? "");

    const cron = req.headers.get("x-cron-secret") ?? "";
    if (!SECRET || !sameString(cron, SECRET)) return json(401, { error: "Not allowed" });
    const body = await req.json().catch(() => ({}));
    const dryRun = Boolean(body?.dry_run);
    if (!dryRun && !Deno.env.get("RESEND_API_KEY")) return json(503, { error: "RESEND_API_KEY is not set" });
    return run(dryRun);
  });
}
