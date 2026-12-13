"""Render a full Upepo lab page from a Python dict, using the same markup
as the hand-written labs. Used for Azure Labs 6-10 and GCP Labs 6-10
(sources in tools/labs_src/). Run:

    python3 tools/labbuild.py && python3 tools/exam.py && python3 tools/layout.py && python3 tools/protect.py

Text values are HTML: escape <, > and & yourself (&lt; &gt; &amp;)."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "labs_src"
PROVIDER = {
    "aws": {"name": "Amazon Web Services", "short": "AWS", "prefix": "lab-", "label": "AWS Lab", "page": "aws.html"},
    "azure": {"name": "Microsoft Azure", "short": "Azure", "prefix": "azure-lab-", "label": "Azure Lab", "page": "azure.html"},
    "gcp": {"name": "Google Cloud", "short": "GCP", "prefix": "gcp-lab-", "label": "GCP Lab", "page": "gcp.html"},
}
CATEGORIES = {
    "security": "Security", "kubernetes": "Kubernetes", "multicloud": "Multicloud", "ai": "AI",
    "data": "Data", "devops": "DevOps", "apis": "APIs", "salesforce": "Salesforce",
}
for _key, _label in CATEGORIES.items():
    PROVIDER[_key] = {"name": _label, "short": _label, "prefix": f"{_key}-lab-", "label": f"{_label} Lab",
                      "page": f"categories.html#{_key}"}


def evidence(items, n):
    out = ['<div class="evidence-section">', f"<h3>📍 Checkpoint {n}</h3>"]
    for kind, key, text in items:
        if kind == "shot":
            out.append(f'<label class="upload-card"><span>📸 Screenshot: {text}</span>\n'
                       f'<input type="file" accept="image/*" data-screenshot="{key}"><img class="screenshot-preview" data-preview="{key}" alt="{key} screenshot"></label>')
        else:
            out.append(f'<label class="doc-card"><span>✍️ {text}</span>\n<textarea data-doc-title="{key}"></textarea></label>')
    out.append("</div>")
    return "\n".join(out)


def section(eyebrow, h2, body, extra_class=""):
    cls = f"lab-detail-section {extra_class}".strip()
    return f'<section class="{cls}">\n<div class="section-heading"><p class="eyebrow">{eyebrow}</p><h2>{h2}</h2></div>\n{body}\n</section>'


def render(L):
    P = PROVIDER[L["provider"]]
    lab_id = f"{P['prefix']}{L['num']}"
    h1 = f"{P['label']} {L['num']}: {L['title']}"
    parts = []
    parts.append(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{P['label']} {L['num']} - {L['title']} | Upepo Labs</title>
<meta name="description" content="{L['description']}">
<!-- layout:head -->
<!-- /layout:head -->
</head>
<body data-provider="{L['provider']}">
<div class="page-shell">
<!-- layout:header -->
<!-- /layout:header -->
<div class="lab-layout">
<main class="lab-detail" id="main" data-lab-id="{lab_id}">
<nav class="breadcrumbs" data-breadcrumbs aria-label="Breadcrumb"></nav>

<section class="lab-hero-detail">
<p class="eyebrow">{L['eyebrow']}</p>
<h1>{h1}</h1>
<p class="hero-text">{L['hero']}</p>
<p class="hero-text"><em>Maps to {L['maps_to']}</em></p>
<div class="lab-detail-meta">
<span>⏱ {L['time']}</span>
<span>💰 {L['cost_meta']}</span>
<span>🎓 {L['level']}</span>
</div>
<p class="hero-text">🔗 Builds on: {L['builds_on']}</p>
</section>""")

    prep = "\n".join(f'<label><input type="checkbox"><span>{x}</span></label>' for x in L["prep"])
    parts.append(section("Preparation", "What You'll Need Before You Begin", f'<div class="checklist">\n{prep}\n</div>'))
    parts.append(section("Before You Start", L["before_start"][0], L["before_start"][1]))
    parts.append(section("Real-World Context", L["context"][0], "\n".join(f'<p class="hero-text">{p}</p>' for p in L["context"][1])))
    scen = "\n".join(f"<p>{p}</p>" for p in L["scenario"][1])
    parts.append(section("The Scenario", L["scenario"][0], f'<div class="scenario-card">\n{scen}\n<p>You are the cloud consultant. Let\'s get to work.</p>\n</div>'))
    parts.append(section("Your Mission", L["mission"][0], f'<div class="success-card">{L["mission"][1]}</div>'))
    parts.append(section("What You'll Decide", "Key Questions", '<ul class="feature-list">\n' + "\n".join(f"<li>{x}</li>" for x in L["decide"]) + "\n</ul>"))
    svc = '<ul class="feature-list">\n' + "\n".join(f"<li>{x}</li>" for x in L["services"][1]) + "\n</ul>"
    if L["services"][2]:
        svc += f'\n<div class="info-card">\n<strong>💡 Coming from another cloud?</strong>\n<p>{L["services"][2]}</p>\n</div>'
    parts.append(section("Services You'll Meet Today", L["services"][0], svc))
    parts.append(section("Quick Glossary", "New Terms You'll Meet Today", '<div class="info-card"><ul class="feature-list">\n' + "\n".join(f"<li>{x}</li>" for x in L["glossary"]) + "\n</ul></div>"))
    parts.append(section("Architecture", "What You're Building", f'<div class="architecture-card">\n<pre>\n{L["architecture"]}\n</pre>\n</div>'))
    bb_title, bb_body, bb_prompt = L["before_build"]
    parts.append(section("Before You Build", bb_title, bb_body + "\n" + evidence([("doc", "Checkpoint 1 - " + bb_title, bb_prompt)], "1: Before You Build")))

    steps = "\n".join(f'<label><input type="checkbox" data-progress="block{i}"> Block {i}<small>{b["short"]}</small></label>' for i, b in enumerate(L["blocks"], 1))
    parts.append(f"""<section class="progress-card">
<h3>Lab Progress</h3>
<div class="progress-steps">
{steps}
</div>
<div class="progress-bar"><div class="progress-fill"></div></div>
<small id="progress-text">0% Complete</small>
</section>""")

    for i, b in enumerate(L["blocks"], 1):
        body = f'<div class="info-card">\n<strong>Why</strong>\n<p>{b["why"]}</p>\n</div>\n<div class="info-card">\n<strong>Do</strong>\n{b["do"]}\n</div>'
        if b.get("expected"):
            body += f'\n<div class="info-card">\n<strong>Expected output</strong>\n{b["expected"]}\n</div>'
        body += f'\n<div class="success-card">✅ Check: {b["check"]}</div>'
        if b.get("extra"):
            body += "\n" + b["extra"]
        if b.get("manager"):
            body += f'\n<div class="info-card"><strong>👔 What Would Your Manager Ask?</strong>\n<p>{b["manager"]}</p></div>'
        if b.get("evidence"):
            body += "\n" + evidence(b["evidence"], i + 1)
        parts.append(f"<!-- BLOCK {i} -->\n" + section(f"Block {i}", b["title"], body))

    rows = "\n".join(f"<tr><td>{a}</td><td>{u}</td><td>{c}</td></tr>" for a, u, c in L["cost"]["rows"])
    cost_body = (f"<table>\n<thead><tr><th>Item</th><th>Today's usage</th><th>Cost</th></tr></thead>\n<tbody>\n{rows}\n</tbody>\n</table>\n"
                 f'<div class="info-card">\n<strong>The real-world comparison</strong>\n<p>{L["cost"]["note"]}</p>\n</div>\n'
                 f'<label class="doc-card"><span>✍️ {L["cost"]["prompt"]}</span>\n<textarea data-doc-title="Cost Receipt - Estimate"></textarea></label>')
    parts.append(section("Your Cost Receipt", "Was The Cloud Worth It?", cost_body))
    deb = "\n".join(f'<label class="doc-card"><span>{i}. {q}</span>\n<textarea data-doc-title="Debrief {i}"></textarea></label>' for i, q in enumerate(L["debrief"], 1))
    parts.append(section("The Trade-off Debrief", "Think It Through", deb))
    parts.append(section("Executive Brief", "Explain It to a Non-Technical Stakeholder",
                         f'<div class="info-card"><p>{L["brief"]} Use plain business language and no acronyms: say what risk is now handled, what it costs, and what still needs a human decision. This is the skill interviewers test when they ask you to explain a technical choice to a business stakeholder.</p></div>\n'
                         '<label class="doc-card"><span>Your executive brief</span>\n<textarea data-doc-title="Executive Brief"></textarea></label>'))
    parts.append(section("Architecture So Far", f"{P['label']} {L['num']}", f'<div class="architecture-card">\n<pre>\n{L["arch_so_far"]}\n</pre>\n</div>'))
    parts.append(section("What You Learned", "Skills From This Lab", f'<p class="hero-text">{L["learned"]}</p>'))
    wt, wtext, wnote = L["write_before"]
    parts.append(section("Write This Before You Leave", wt,
                         f'<p class="hero-text">{wtext}</p>\n<div class="info-card"><p><strong>Honest note to include:</strong> {wnote}</p></div>\n'
                         f'<label class="doc-card"><span>{wt}</span>\n<textarea data-doc-title="Consultant Summary"></textarea></label>'))
    parts.append(section("Stretch Goal (Optional)", L["stretch"][0], f'<div class="info-card">\n{L["stretch"][1]}\n</div>'))
    parts.append("<!-- exam:start --><!-- exam:end -->")
    parts.append(section("Portfolio Export", "Save Your Work",
                         '<p class="hero-text">Download your notes, screenshots, decisions and reflections as a branded PDF report or a GitHub README for your portfolio.</p>\n'
                         '<div class="download-bar">\n<button class="button button-primary" type="button" data-download-pdf>Download PDF Report</button>\n'
                         '<button class="button button-secondary" type="button" data-download-readme>Download GitHub README</button>\n</div>'))
    clean = "<ol>\n" + "\n".join(f"<li>{x}</li>" for x in L["cleanup"][0]) + f'\n</ol>\n<div class="success-card">✅ Check: {L["cleanup"][1]}</div>'
    if len(L["cleanup"]) > 2:
        clean += f'\n<div class="info-card"><p>{L["cleanup"][2]}</p></div>'
    parts.append(section("Clean-Up", "Avoid Unexpected Charges", clean))
    nt, ntext, nhref, nbtn = L["next"]
    parts.append(section("What's Next?", nt, f'<p class="hero-text">{ntext}</p>\n<a class="button button-primary" href="{nhref}">{nbtn}</a>'))
    parts.append("""<nav class="lab-nav-footer" data-lab-pager aria-label="Lab navigation"></nav>
</main>
</div>
<!-- layout:footer -->
<!-- /layout:footer -->
</div>
</body>
</html>
""")
    return lab_id, "\n\n".join(parts)


if __name__ == "__main__":
    for src in sorted(SRC.glob("*.py")):
        spec = importlib.util.spec_from_file_location(src.stem, src)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        lab_id, page = render(mod.LAB)
        (ROOT / f"{lab_id}.html").write_text(page)
        print("built", lab_id)
    print("now run: python3 tools/exam.py && python3 tools/layout.py && python3 tools/protect.py   (new lab? also: node tools/og-images.mjs)")
