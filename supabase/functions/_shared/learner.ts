// Shared by verify-lab and lab-mentor: who is calling, and what plan they have.
import { createClient, type SupabaseClient } from "npm:@supabase/supabase-js@2";

export const PLAN_RANK: Record<string, number> = {
  free: 0, foundational: 1, intermediate: 2, expert: 3, professional: 4, premium: 4,
};

export const CORS = {
  "Access-Control-Allow-Origin": Deno.env.get("SITE_ORIGIN") ?? "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

export const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { ...CORS, "Content-Type": "application/json" },
  });

export function admin(): SupabaseClient {
  return createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
    auth: { persistSession: false },
  });
}

export type Learner = { id: string; rank: number };

// Reads the caller's JWT, then their plan. An expired plan counts as free.
export async function learner(req: Request, db: SupabaseClient): Promise<Learner | null> {
  const token = (req.headers.get("Authorization") ?? "").replace(/^Bearer\s+/i, "");
  if (!token) return null;
  const { data, error } = await db.auth.getUser(token);
  if (error || !data.user) return null;
  const { data: row } = await db
    .from("profiles")
    .select("tier, tier_expires_at")
    .eq("id", data.user.id)
    .maybeSingle();
  const expires = row?.tier_expires_at ? Date.parse(row.tier_expires_at) : null;
  const rank = expires !== null && expires <= Date.now() ? 0 : PLAN_RANK[row?.tier ?? "free"] ?? 0;
  return { id: data.user.id, rank };
}
