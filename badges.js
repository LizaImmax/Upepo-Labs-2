/* Upepo Labs badges: per-lab badges for verified labs, plus milestones.
   Used by the dashboard and portfolio.html. Badges are drawn as SVG, so
   they stay sharp and need no image files. */
(function () {
  const LABS = window.UPEPO_LABS || [];
  const CLOUDS = {
    aws: { name: "AWS", color: "#ff9900" },
    azure: { name: "Azure", color: "#0a84ff" },
    gcp: { name: "Google Cloud", short: "GOOGLE", color: "#34a853" },
    security: { name: "Security", short: "SECURITY", color: "#e5484d" },
    kubernetes: { name: "Kubernetes", short: "K8S", color: "#4f7ff0" },
    multicloud: { name: "Multicloud", short: "MULTICLOUD", color: "#8b5cf6" },
    ai: { name: "AI", short: "AI", color: "#d946ef" },
    data: { name: "Data", short: "DATA", color: "#06b6d4" },
    devops: { name: "DevOps", short: "DEVOPS", color: "#f97316" },
    apis: { name: "APIs", short: "APIS", color: "#10b981" },
    salesforce: { name: "Salesforce", short: "SALESFORCE", color: "#1798c1" },
  };
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const labById = (id) => LABS.find((l) => l.id === id);
  const live = (p) => LABS.filter((l) => l.provider === p && !l.comingSoon && (l.level || "Foundational") === "Foundational");

  const MILESTONES = [
    { id: "first", name: "First Verified Lab", desc: "Verified a first lab with Check My Work.", test: (v) => v.length >= 1 },
    ...["aws", "azure", "gcp"].flatMap((p) => [
      { id: `${p}-1`, provider: p, name: `${CLOUDS[p].name} Foundations I`, desc: `Verified ${CLOUDS[p].name} Labs 1–5.`,
        test: (v) => [1, 2, 3, 4, 5].every((n) => v.some((x) => x.lab?.provider === p && x.lab?.num === n)) },
      { id: `${p}-2`, provider: p, name: `${CLOUDS[p].name} Foundations II`, desc: `Verified ${CLOUDS[p].name} Labs 6–10.`,
        test: (v) => [6, 7, 8, 9, 10].every((n) => v.some((x) => x.lab?.provider === p && x.lab?.num === n)) },
    ]),
    { id: "tri-cloud", name: "Tri-Cloud Builder", desc: "Verified at least one lab on AWS, Azure and Google Cloud.",
      test: (v) => ["aws", "azure", "gcp"].every((p) => v.some((x) => x.lab?.provider === p)) },
    { id: "foundational", name: "Foundational Pathway", desc: "Verified every Foundational lab on all three clouds.",
      test: (v) => ["aws", "azure", "gcp"].every((p) => live(p).every((l) => v.some((x) => x.lab_id === l.id))) },
  ];

  // rows: [{ lab_id, method, verified_at }]
  function compute(rows) {
    const verified = (rows || [])
      .map((r) => ({ ...r, lab: labById(r.lab_id) }))
      .filter((r) => r.lab)
      .sort((a, b) => String(a.verified_at).localeCompare(String(b.verified_at)));
    const milestones = MILESTONES.map((m) => ({ ...m, earned: m.test(verified) }));
    return { verified, milestones, earned: milestones.filter((m) => m.earned) };
  }

  function labSVG(lab, method, size = 96) {
    const c = CLOUDS[lab.provider] || { name: lab.provider, color: "#2f80ff" };
    const word = method === "live" ? "VERIFIED" : "CHECKED";
    return `<svg class="badge-svg" width="${size}" height="${size}" viewBox="0 0 120 120" role="img" aria-label="${esc(c.name)} Lab ${lab.num} badge, ${word.toLowerCase()}">
  <defs><linearGradient id="g-${esc(lab.id)}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${c.color}"/><stop offset="1" stop-color="#0b1730"/></linearGradient></defs>
  <path d="M60 4l48 27v58L60 116 12 89V31z" fill="url(#g-${esc(lab.id)})"/>
  <path d="M60 13l40 22.5v49L60 107 20 84.5v-49z" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="1.5"/>
  <text x="60" y="38" text-anchor="middle" font-family="system-ui,sans-serif" font-size="11" font-weight="700" fill="#fff" letter-spacing="1">${esc((c.short || c.name).toUpperCase())}</text>
  <text x="60" y="72" text-anchor="middle" font-family="system-ui,sans-serif" font-size="30" font-weight="800" fill="#fff">${esc(lab.num)}</text>
  <text x="60" y="88" text-anchor="middle" font-family="system-ui,sans-serif" font-size="9" font-weight="700" fill="rgba(255,255,255,.85)" letter-spacing="1.5">LAB</text>
  <rect x="28" y="93" width="64" height="15" rx="7.5" fill="#fff"/>
  <text x="60" y="104" text-anchor="middle" font-family="system-ui,sans-serif" font-size="8.5" font-weight="800" fill="${method === "live" ? "#0f9d6b" : "#334155"}" letter-spacing=".8">${word}</text>
</svg>`;
  }

  function milestoneSVG(m, size = 72) {
    const color = m.provider ? CLOUDS[m.provider].color : m.id === "foundational" ? "#a855f7" : "#3dd3f5";
    const fill = m.earned ? color : "#94a3b8";
    const mark = m.id === "first" ? "1" : m.id === "tri-cloud" ? "3" : m.id === "foundational" ? "★" : m.id.endsWith("-1") ? "I" : "II";
    return `<svg class="badge-svg${m.earned ? "" : " is-locked"}" width="${size}" height="${size}" viewBox="0 0 100 100" role="img" aria-label="${esc(m.name)}${m.earned ? "" : " (not earned yet)"}">
  <circle cx="50" cy="50" r="46" fill="${fill}" opacity="${m.earned ? 1 : 0.25}"/>
  <circle cx="50" cy="50" r="38" fill="none" stroke="rgba(255,255,255,.55)" stroke-width="2" stroke-dasharray="4 4"/>
  <text x="50" y="61" text-anchor="middle" font-family="system-ui,sans-serif" font-size="30" font-weight="800" fill="#fff">${esc(mark)}</text>
</svg>`;
  }

  // LinkedIn "Add to profile" link for a verified lab.
  function linkedInUrl({ lab, verifiedAt, url, id }) {
    const d = new Date(verifiedAt || Date.now());
    const c = CLOUDS[lab.provider] || { name: lab.provider };
    const q = new URLSearchParams({
      startTask: "CERTIFICATION_NAME",
      name: `${c.name} Lab ${lab.num}: ${lab.title} (verified hands-on lab)`,
      organizationName: "Upepo Labs",
      issueYear: String(d.getUTCFullYear()),
      issueMonth: String(d.getUTCMonth() + 1),
      certUrl: url,
      certId: id,
    });
    return `https://www.linkedin.com/profile/add?${q}`;
  }

  window.UpepoBadges = { CLOUDS, compute, labSVG, milestoneSVG, linkedInUrl, labById };
})();
