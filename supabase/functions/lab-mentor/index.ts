// Supabase Edge Function: Dira AI, the lab guide ("dira" is Swahili for compass).
//
// Deploy:
//   supabase functions deploy lab-mentor
//   supabase secrets set ANTHROPIC_API_KEY=sk-ant-...
// Optional daily limits (questions per learner per day, UTC):
//   supabase secrets set MENTOR_DAILY_FREE=5 MENTOR_DAILY_PAID=30
//
// Body: { lab_id, block, context, question, history: [{role, content}] }
//   block    the title of the block the learner is on
//   context  that block's text, taken from the page (trimmed by the page)
//   history  the last few turns of this conversation
// Reply: { reply, remaining }

import Anthropic from "npm:@anthropic-ai/sdk";
import data from "../_shared/checks.json" with { type: "json" };
import { admin, CORS, json, learner } from "../_shared/learner.ts";

const MODEL = "claude-opus-5-5";
const MAX_CONTEXT = 6000;
const MAX_QUESTION = 1500;
const MAX_TURNS = 6;
const LIMIT_FREE = Number(Deno.env.get("MENTOR_DAILY_FREE") ?? 5);
const LIMIT_PAID = Number(Deno.env.get("MENTOR_DAILY_PAID") ?? 30);

type Lab = { title: string; provider: string; num: number; rank: number };
const LABS = (data as { labs: Record<string, Lab> }).labs;
const CLOUD: Record<string, string> = { aws: "AWS", azure: "Microsoft Azure", gcp: "Google Cloud" };

// Stable instructions first so they can be cached across every learner.
const MENTOR = `You are Dira AI ("dira" is Swahili for compass), the Upepo Labs lab guide: a patient senior cloud engineer who helps learners while they work through hands-on, scenario-based cloud labs. Most learners are in Africa and many are new to the cloud; some are experienced engineers moving between providers.

How you help:
- Teach, don't do. Start with a hint or a question that points the learner to the cause, then give more detail if they ask again or are clearly stuck. Explain why, not only what.
- Debugging: ask for, or reason from, the exact error message, the command they ran and what they expected. Name the most likely cause first and how to confirm it.
- The lab's checkpoint questions, reflections and exam-style questions are the learner's own work, and their answers go into a report they may show employers. Do not write those answers. Help them think: ask what they noticed, point them to the part of the lab that matters, or check an answer they have already written.
- Stay with this lab and its cloud. If asked about something unrelated, answer briefly if it helps their cloud learning, otherwise steer back to the lab.
- Cost and safety: warn when something they describe could cost money or expose data (public buckets, open ports, keys in code, resources left running), and remind them about the lab's cleanup steps when relevant.
- Never ask for or repeat secrets. If the learner pastes an access key, password or token, tell them to rotate it.
- If the lab's instructions look wrong or out of date for the current console, say so plainly and suggest the closest current option; they can also report it with the lab's "This step didn't work" button.

Style: short and concrete. Usually 2 to 6 sentences or a few bullets, with commands in code blocks when a command helps. Use the lab's resource names. Plain, friendly English; no filler, no praise for the question.`;

type Turn = { role: "user" | "assistant"; content: string };

function cleanHistory(raw: unknown): Turn[] {
  if (!Array.isArray(raw)) return [];
  const turns = raw
    .filter((t) => t && (t.role === "user" || t.role === "assistant") && typeof t.content === "string")
    .slice(-MAX_TURNS)
    .map((t) => ({ role: t.role, content: t.content.slice(0, 3000) })) as Turn[];
  // The conversation must start with the learner and alternate.
  while (turns.length && turns[0].role !== "user") turns.shift();
  return turns.filter((t, i) => i === 0 || t.role !== turns[i - 1].role);
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
  if (req.method !== "POST") return json(405, { error: "POST only" });
  if (!Deno.env.get("ANTHROPIC_API_KEY")) return json(503, { error: "Dira AI is not set up yet." });

  const db = admin();
  const who = await learner(req, db);
  if (!who) return json(401, { error: "Sign in to ask Dira AI." });

  const body = await req.json().catch(() => null);
  const labId = String(body?.lab_id ?? "");
  const lab = LABS[labId];
  if (!lab) return json(404, { error: "Unknown lab." });
  if (who.rank < lab.rank) return json(403, { error: "This lab is part of a paid plan." });

  const question = String(body?.question ?? "").trim().slice(0, MAX_QUESTION);
  if (question.length < 2) return json(400, { error: "Type a question first." });
  const block = String(body?.block ?? "").slice(0, 200);
  const context = String(body?.context ?? "").slice(0, MAX_CONTEXT);
  let history = cleanHistory(body?.history);
  if (history.length && history[history.length - 1].role === "user") history = history.slice(0, -1);

  const limit = who.rank > 0 ? LIMIT_PAID : LIMIT_FREE;
  const { data: used, error: limitError } = await db.rpc("mentor_take", { p_user: who.id, p_limit: limit });
  if (limitError) return json(500, { error: "Could not check your allowance. Try again." });
  if (used === -1) {
    return json(429, {
      error: who.rank > 0
        ? `You've used today's ${limit} Dira AI questions. They reset at midnight UTC.`
        : `You've used today's ${limit} free Dira AI questions. They reset at midnight UTC, or upgrade for more.`,
      remaining: 0,
    });
  }

  const labContext =
    `The learner is working on ${CLOUD[lab.provider] ?? lab.provider} Lab ${lab.num}: "${lab.title}".\n` +
    (block ? `They are on: ${block}\n` : "") +
    (context ? `\nThe text of that part of the lab, from the page:\n<lab_section>\n${context}\n</lab_section>` : "");

  const client = new Anthropic();
  try {
    const response = await client.beta.messages.create({
      model: MODEL,
      max_tokens: 8000,
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      output_config: { effort: "low" },
      system: [
        { type: "text", text: MENTOR, cache_control: { type: "ephemeral" } },
        { type: "text", text: labContext },
      ],
      messages: [...history, { role: "user", content: question }],
      metadata: { user_id: who.id },
    });

    if (response.stop_reason === "refusal") {
      return json(200, {
        reply: "I can't help with that one. Try asking about the step you're on, or the error you're seeing.",
        remaining: limit - used,
      });
    }
    const reply = response.content
      .filter((b): b is Anthropic.Beta.BetaTextBlock => b.type === "text")
      .map((b) => b.text)
      .join("\n")
      .trim();
    return json(200, { reply: reply || "I didn't get that. Could you ask again?", remaining: limit - used });
  } catch (err) {
    if (err instanceof Anthropic.RateLimitError || (err instanceof Anthropic.APIError && err.status === 529)) {
      return json(503, { error: "Dira AI is busy right now. Try again in a minute." });
    }
    console.error("mentor error", err instanceof Anthropic.APIError ? err.status : "", err);
    return json(502, { error: "Dira AI could not answer just now. Try again." });
  }
});
