// Supabase Edge Function: confirms Flutterwave payments and upgrades plans.
//
// Deploy:
//   supabase functions deploy flutterwave-webhook --no-verify-jwt
//   supabase secrets set FLW_SECRET_KEY=FLWSECK-... FLW_WEBHOOK_HASH=<a long random string>
// Then in the Flutterwave dashboard (Settings → Webhooks):
//   URL:         https://<project-ref>.supabase.co/functions/v1/flutterwave-webhook
//   Secret hash: the same value as FLW_WEBHOOK_HASH
//
// Flow: the pricing page opens Flutterwave checkout with
// tx_ref = upepo-<plan>-<user id>-<timestamp> (31 days), or
// upepo-<plan>-yearly-<user id>-<timestamp> (365 days, 10x the monthly
// price). When the payment succeeds,
// Flutterwave calls this function. The function never trusts the webhook
// body: it re-fetches the transaction from Flutterwave's API, checks the
// amount against its own price list, records it once, and adds 31 or 365
// days of access to the learner's plan.

import { createClient } from "npm:@supabase/supabase-js@2";
import { decide, parseTxRef, type Plan } from "./logic.ts";

// Keep in step with payments.prices in config.js (and add currencies you accept).
export const PRICES: Record<string, Record<Plan, number>> = {
  USD: { foundational: 9, intermediate: 19, expert: 29, professional: 39 },
  KES: { foundational: 1150, intermediate: 2450, expert: 3750, professional: 5000 },
};

// Constant-time comparison, so response timing doesn't reveal the hash.
function sameSecret(given: string, expected: string): boolean {
  const a = new TextEncoder().encode(given);
  const b = new TextEncoder().encode(expected);
  let diff = a.length ^ b.length;
  for (let i = 0; i < b.length; i++) diff |= (a[i] ?? 0) ^ b[i];
  return diff === 0;
}

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

Deno.serve(async (req) => {
  if (req.method !== "POST") return json(405, { error: "POST only" });

  const expected = Deno.env.get("FLW_WEBHOOK_HASH");
  if (!expected || !sameSecret(req.headers.get("verif-hash") ?? "", expected)) return json(401, { error: "bad signature" });

  const body = await req.json().catch(() => null);
  const id = body?.data?.id;
  if (body?.event !== "charge.completed" || !id) return json(200, { ignored: true });

  // 1. Ask Flutterwave directly what happened.
  const verify = await fetch(`https://api.flutterwave.com/v3/transactions/${encodeURIComponent(id)}/verify`, {
    headers: { Authorization: `Bearer ${Deno.env.get("FLW_SECRET_KEY")}` },
  });
  const tx = (await verify.json().catch(() => null))?.data;
  if (!verify.ok || !tx) return json(502, { error: "could not verify with Flutterwave" });

  const ref = parseTxRef(String(tx.tx_ref || ""));
  if (!ref) return json(200, { ignored: "not an Upepo Labs payment" });

  const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
    auth: { persistSession: false },
  });

  // 2. Record each transaction once (tx_ref is unique).
  const { data: existing } = await db.from("payments").select("status").eq("tx_ref", tx.tx_ref).maybeSingle();
  if (existing?.status === "successful") return json(200, { ok: true, duplicate: true });

  const { data: profile } = await db.from("profiles").select("tier, tier_expires_at").eq("id", ref.userId).maybeSingle();
  if (!profile) return json(200, { ignored: "unknown learner" });

  const result = decide({ tx, ref, prices: PRICES, profile, now: new Date() });

  await db.from("payments").upsert(
    {
      user_id: ref.userId,
      provider: "flutterwave",
      tx_ref: tx.tx_ref,
      plan: ref.plan,
      amount: tx.amount,
      currency: tx.currency,
      status: result.ok ? "successful" : "failed",
    },
    { onConflict: "tx_ref" },
  );
  if (!result.ok) return json(200, { ok: false, reason: result.reason });

  // 3. Upgrade (or extend) the plan.
  if (result.update) {
    const { error } = await db.from("profiles").update(result.update).eq("id", ref.userId);
    if (error) return json(500, { error: error.message });
  }
  return json(200, { ok: true, plan: result.update?.tier ?? profile.tier, until: result.update?.tier_expires_at });
});
