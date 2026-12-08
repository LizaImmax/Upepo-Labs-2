// Learner email content. Pure functions, so they can be previewed and tested
// without sending anything.

export type Lab = { title: string; provider: string; num: number };
export type Due = {
  user_id: string;
  email: string;
  name: string;
  kind: "welcome" | "verified" | "certificate" | "nudge";
  ref: string;
  labs: string[] | null;
};
export type Ctx = {
  site: string; // https://example.com, no trailing slash
  labs: Record<string, Lab>;
  unsubscribeUrl: string;
};
export type Email = { subject: string; html: string; text: string };

const CLOUD: Record<string, string> = {
  aws: "AWS", azure: "Microsoft Azure", gcp: "Google Cloud", security: "Security",
  kubernetes: "Kubernetes", multicloud: "Multicloud", ai: "AI", data: "Data engineering",
  devops: "DevOps", apis: "APIs", salesforce: "Salesforce",
};

const esc = (s: string) =>
  s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

const firstName = (name: string) => (name || "").trim().split(/\s+/)[0] || "there";

const labTitle = (ctx: Ctx, id: string) => ctx.labs[id]?.title || id;
const labUrl = (ctx: Ctx, id: string) => `${ctx.site}/${encodeURIComponent(id)}`;

// The next lab on the same path, if there is one.
export function nextLab(ctx: Ctx, id: string): string | null {
  const lab = ctx.labs[id];
  if (!lab) return null;
  const hit = Object.entries(ctx.labs).find(([, l]) => l.provider === lab.provider && l.num === lab.num + 1);
  return hit ? hit[0] : null;
}

type Part = { p?: string; button?: [string, string]; list?: [string, string][] };

function layout(ctx: Ctx, preheader: string, heading: string, parts: Part[], why: string): { html: string; text: string } {
  const body = parts.map((part) => {
    if (part.p) return `<p style="margin:0 0 16px;font-size:16px;line-height:1.6;color:#1f2937">${part.p}</p>`;
    if (part.button) {
      const [label, href] = part.button;
      return `<p style="margin:24px 0"><a href="${esc(href)}" style="display:inline-block;background:#2f80ff;color:#ffffff;text-decoration:none;font-weight:600;padding:12px 22px;border-radius:10px">${esc(label)}</a></p>`;
    }
    if (part.list) {
      return `<ul style="margin:0 0 16px;padding-left:20px;font-size:16px;line-height:1.6;color:#1f2937">${part.list
        .map(([label, href]) => `<li><a href="${esc(href)}" style="color:#1d4ed8">${esc(label)}</a></li>`)
        .join("")}</ul>`;
    }
    return "";
  }).join("\n");

  const html = `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${esc(heading)}</title></head>
<body style="margin:0;background:#f3f6fb;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">
<span style="display:none;max-height:0;overflow:hidden">${esc(preheader)}</span>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f6fb;padding:24px 12px"><tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:16px;overflow:hidden">
<tr><td style="background:#0a1628;background-image:linear-gradient(135deg,#3dd3f5 0%,#2f80ff 55%,#2457e6 100%);padding:20px 28px">
<a href="${esc(ctx.site)}" style="color:#ffffff;text-decoration:none;font-weight:700;font-size:18px">Upepo Labs</a></td></tr>
<tr><td style="padding:28px">
<h1 style="margin:0 0 16px;font-size:22px;line-height:1.3;color:#0a1628">${esc(heading)}</h1>
${body}
</td></tr>
<tr><td style="padding:18px 28px;border-top:1px solid #e5e7eb;font-size:12px;line-height:1.6;color:#6b7280">
${esc(why)}<br>
<a href="${esc(ctx.unsubscribeUrl)}" style="color:#6b7280">Stop these emails</a> · <a href="${esc(ctx.site)}/dashboard" style="color:#6b7280">Your dashboard</a><br>
Upepo Labs, the research, innovation and experimentation hub of the Upepo ecosystem.
</td></tr></table></td></tr></table></body></html>`;

  const strip = (s: string) => s.replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'");
  const text = [
    heading,
    "",
    ...parts.flatMap((part) =>
      part.p ? [strip(part.p), ""]
        : part.button ? [`${part.button[0]}: ${part.button[1]}`, ""]
        : part.list ? [...part.list.map(([l, h]) => `- ${l}: ${h}`), ""]
        : []),
    "--",
    why,
    `Stop these emails: ${ctx.unsubscribeUrl}`,
  ].join("\n");
  return { html, text };
}

export function render(due: Due, ctx: Ctx): Email {
  const hi = `Hi ${esc(firstName(due.name))},`;
  const why = "You get this because you have an Upepo Labs account.";

  if (due.kind === "welcome") {
    const starters = ["lab-1", "azure-lab-1", "gcp-lab-1"].filter((id) => ctx.labs[id]);
    const { html, text } = layout(ctx, "Pick a first lab and build something real today.", "Welcome to Upepo Labs", [
      { p: hi },
      { p: "Every lab here starts with a real problem: a startup with no website, a clinic losing records, a shop whose costs are climbing. You build the fix in a real cloud account, step by step." },
      { p: "When you finish, <strong>Check My Work</strong> confirms what you built. Pass every check and the lab is verified: it earns a badge and appears on your portfolio." },
      { p: "Foundational Labs 1 to 5 on every cloud are free. A good place to start:" },
      { list: starters.map((id) => [labTitle(ctx, id), labUrl(ctx, id)] as [string, string]) },
      { p: "Stuck on a step? Ask <strong>Dira AI</strong>, the guide built into every lab." },
      { button: ["Browse all labs", `${ctx.site}/labs`] },
    ], why);
    return { subject: "Welcome to Upepo Labs: your first lab is waiting", html, text };
  }

  if (due.kind === "verified") {
    const labs = (due.labs || []).filter(Boolean);
    const one = labs.length === 1;
    const next = nextLab(ctx, labs[labs.length - 1]);
    const parts: Part[] = [
      { p: hi },
      { p: one
          ? `Check My Work passed every check on <strong>${esc(labTitle(ctx, labs[0]))}</strong>. The lab is verified and its badge is on your portfolio.`
          : `Check My Work passed every check on ${labs.length} labs. They're verified, and their badges are on your portfolio:` },
    ];
    if (!one) parts.push({ list: labs.map((id) => [labTitle(ctx, id), labUrl(ctx, id)] as [string, string]) });
    parts.push({ p: "How was it? A quick star rating at the end of the lab helps us improve it for the next person." });
    if (next) parts.push({ p: `Ready for the next one? <a href="${esc(labUrl(ctx, next))}" style="color:#1d4ed8">${esc(labTitle(ctx, next))}</a> builds on what you just did.` });
    parts.push({ button: ["See your badges", `${ctx.site}/dashboard#portfolio`] });
    const { html, text } = layout(ctx, "Your work passed every check.", one ? "Lab verified" : `${labs.length} labs verified`, parts, why);
    return {
      subject: one ? `Verified: ${labTitle(ctx, labs[0])}` : `${labs.length} labs verified`,
      html, text,
    };
  }

  if (due.kind === "certificate") {
    const m = /^UPL-([A-Z]+)-/.exec(due.ref);
    const provider = m ? ({ AWS: "aws", AZ: "azure", GCP: "gcp" } as Record<string, string>)[m[1]] : "";
    const cloud = CLOUD[provider] || "cloud";
    const certUrl = `${ctx.site}/certificate?id=${encodeURIComponent(due.ref)}`;
    const { html, text } = layout(ctx, `All ten Foundational ${cloud} labs, verified.`, `Your ${cloud} Foundational certificate`, [
      { p: hi },
      { p: `You verified all ten Foundational ${esc(cloud)} labs. That's ten real builds, each one checked. Your certificate is ready.` },
      { p: `Certificate ID: <strong>${esc(due.ref)}</strong>. Anyone can confirm it at the link below, so add it to your CV or LinkedIn.` },
      { button: ["View your certificate", certUrl] },
    ], why);
    return { subject: `Your ${cloud} Foundational certificate is ready`, html, text };
  }

  // nudge
  const id = (due.labs && due.labs[0]) || due.ref;
  const { html, text } = layout(ctx, "Your progress is saved. Pick up where you left off.", "Your lab is waiting", [
    { p: hi },
    { p: `You made a start on <strong>${esc(labTitle(ctx, id))}</strong> a few days ago. Your progress is saved, so you can pick up exactly where you stopped.` },
    { p: "Twenty minutes is often enough to finish a block. When you're done, run Check My Work to verify the lab and earn its badge." },
    { button: ["Continue the lab", labUrl(ctx, id)] },
    { p: "Stuck on a step? Ask Dira AI inside the lab, or reply to tell us what went wrong." },
  ], "You get this because you started a lab and haven't been back for a few days. We send at most one reminder a week.");
  return { subject: `Pick up where you left off: ${labTitle(ctx, id)}`, html, text };
}
