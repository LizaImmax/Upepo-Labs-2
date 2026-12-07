// Pure decision logic for the Flutterwave webhook, kept separate so it can
// be tested without Supabase or Flutterwave.

export type Plan = "foundational" | "intermediate" | "expert" | "professional";
const RANK: Record<string, number> = { free: 0, foundational: 1, intermediate: 2, expert: 3, professional: 4, premium: 4 };
export const DAYS_PER_PAYMENT = 31;
// A yearly payment costs 10 months and gives 365 days.
export const YEARLY_MONTHS = 10;
export const DAYS_PER_YEAR = 365;
export type Period = "monthly" | "yearly";
const DAY = 86_400_000;

// tx_ref: upepo-<plan>-<user id>-<time> (monthly) or
//         upepo-<plan>-yearly-<user id>-<time>
export function parseTxRef(txRef: string): { plan: Plan; userId: string; period: Period } | null {
  const m = txRef.match(/^upepo-(foundational|intermediate|expert|professional)-(?:(yearly)-)?([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})-\d+$/i);
  return m
    ? { plan: m[1].toLowerCase() as Plan, userId: m[3].toLowerCase(), period: m[2] ? "yearly" : "monthly" }
    : null;
}

interface Input {
  tx: { status?: string; amount?: number; currency?: string };
  ref: { plan: Plan; userId: string; period?: Period };
  prices: Record<string, Record<Plan, number>>;
  profile: { tier: string; tier_expires_at: string | null };
  now: Date;
}

export function decide({ tx, ref, prices, profile, now }: Input):
  | { ok: false; reason: string }
  | { ok: true; update: { tier: string; tier_expires_at: string } | null } {
  if (tx.status !== "successful") return { ok: false, reason: `transaction ${tx.status}` };
  const yearly = ref.period === "yearly";
  const monthly = prices[String(tx.currency)]?.[ref.plan];
  const price = monthly === undefined ? undefined : monthly * (yearly ? YEARLY_MONTHS : 1);
  if (price === undefined) return { ok: false, reason: `currency ${tx.currency} not accepted` };
  if (Number(tx.amount) < price) return { ok: false, reason: `amount ${tx.amount} below price ${price}` };

  const expires = profile.tier_expires_at ? new Date(profile.tier_expires_at) : null;
  const active = RANK[profile.tier] > 0 && (expires === null || expires > now);

  // Manually granted plans (no expiry) or Teams are never downgraded.
  if (active && (expires === null || profile.tier === "premium") && RANK[profile.tier] >= RANK[ref.plan]) {
    return { ok: true, update: null };
  }
  // Same plan still active: extend from its current end date.
  const start = active && profile.tier === ref.plan && expires ? expires : now;
  // Paying for a lower plan while a higher one is active: keep the higher
  // plan and add the time to it, so the learner never loses access.
  const tier = active && RANK[profile.tier] > RANK[ref.plan] ? profile.tier : ref.plan;
  const from = tier === profile.tier && expires && expires > now ? expires : start;
  return { ok: true, update: { tier, tier_expires_at: new Date(from.getTime() + (yearly ? DAYS_PER_YEAR : DAYS_PER_PAYMENT) * DAY).toISOString() } };
}
