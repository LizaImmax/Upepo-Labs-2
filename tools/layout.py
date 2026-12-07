#!/usr/bin/env python3
"""
Upepo Labs layout tool
======================
Keeps the shared <head> assets, header, and footer identical on every page.

Each page contains marker pairs:

    <!-- layout:head -->   ... <!-- /layout:head -->
    <!-- layout:header --> ... <!-- /layout:header -->
    <!-- layout:footer --> ... <!-- /layout:footer -->

Edit the templates below, then run from the repo root:

    python3 tools/layout.py

Everything between each marker pair is regenerated. Nothing else changes.

The head block is also given per-page SEO tags: canonical URL, Open Graph
and Twitter tags (title and description from the page's own <title> and
meta description), robots noindex where a page should not be listed, and
JSON-LD structured data. The site address comes from siteUrl in config.js.
The script also writes sitemap.xml and robots.txt.

Per-lab share images live in assets/og/<lab id>.jpg (tools/og-images.mjs).
"""
import html
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Lab asset pages (the donation portals) are part of the lab exercises and
# intentionally keep their own look.
SKIP = {"donation-portal.html", "donation-portal-lb.html", "donation-portal-latency-test.html"}

SITE = re.search(r'siteUrl:\s*"([^"]+)"', (ROOT / "config.js").read_text(encoding="utf-8")).group(1).rstrip("/")

# Pages that should not appear in search results.
NOINDEX = {"404.html", "signin.html", "signup.html", "dashboard.html", "portfolio.html", "certificate.html", "github.html"}

LABS = {
    lab["id"]: lab
    for lab in json.loads(subprocess.check_output([
        "node", "-e",
        "global.window={};require('./labs-data.js');require('./labs-roadmap.js');"
        "console.log(JSON.stringify(window.UPEPO_LABS))",
    ], cwd=ROOT))
}
PATHWAY_NAMES = {"foundational": "Foundational", "intermediate": "Intermediate", "expert": "Expert", "professional": "Professional"}
PROVIDER_NAMES = {"aws": "AWS", "azure": "Microsoft Azure", "gcp": "Google Cloud"}


def page_path(name: str) -> str:
    """Public path: Cloudflare serves /lab-6 for lab-6.html."""
    return "/" if name == "index.html" else "/" + name[: -len(".html")]


def is_stub(name: str) -> bool:
    lab = LABS.get(name[: -len(".html")])
    return bool(lab and lab.get("comingSoon"))


def indexable(name: str) -> bool:
    return name not in NOINDEX and name not in SKIP and not is_stub(name)


def seo_tags(name: str, text: str) -> str:
    """Canonical, Open Graph, Twitter and JSON-LD tags for one page."""
    title_m = re.search(r"<title>(.*?)</title>", text, re.S)
    desc_m = re.search(r'<meta name="description" content="([^"]*)"', text)
    title = title_m.group(1).strip() if title_m else "Upepo Labs"
    desc = desc_m.group(1) if desc_m else ""
    url = SITE + page_path(name)
    lab = LABS.get(name[: -len(".html")])
    image = f"{SITE}/assets/brand/upepo-labs-og.jpg"
    if lab and not lab.get("comingSoon") and (ROOT / "assets/og" / f"{lab['id']}.jpg").exists():
        image = f"{SITE}/assets/og/{lab['id']}.jpg"

    # Keep a page's own og:title / og:description (written outside the
    # layout markers) when it has them.
    outside = re.sub(r"<!-- layout:head -->.*?<!-- /layout:head -->", "", text, flags=re.S)
    tags = []
    if not indexable(name):
        tags.append('<meta name="robots" content="noindex">')
    else:
        tags.append(f'<link rel="canonical" href="{url}">')
    tags.append(f'<meta property="og:url" content="{url}">')
    tags.append('<meta property="og:type" content="{}">'.format("article" if lab else "website"))
    if 'property="og:title"' not in outside:
        tags.append(f'<meta property="og:title" content="{title}">')
    if 'property="og:description"' not in outside and desc:
        tags.append(f'<meta property="og:description" content="{desc}">')
    tags.append(f'<meta property="og:image" content="{image}">')
    if "/assets/og/" in image:
        tags.append('<meta property="og:image:width" content="1200">')
        tags.append('<meta property="og:image:height" content="630">')
    tags.append('<meta name="twitter:card" content="summary_large_image">')

    org = {"@type": "Organization", "name": "Upepo Labs", "url": SITE + "/", "logo": f"{SITE}/assets/brand/icon-512.png"}
    data = None
    if name == "index.html":
        data = [
            {"@context": "https://schema.org", **org,
             "description": "Scenario-based cloud labs for builders, creators, developers, and thinkers building the future of technology."},
            {"@context": "https://schema.org", "@type": "WebSite", "name": "Upepo Labs", "url": SITE + "/"},
        ]
    elif lab and not lab.get("comingSoon"):
        pathway = lab.get("pathway", "foundational")
        free = pathway == "foundational" and lab["num"] <= 5
        data = {
            "@context": "https://schema.org",
            "@type": "LearningResource",
            "name": html.unescape(re.sub(r"\s*\|\s*Upepo Labs$", "", title)),
            "description": html.unescape(lab.get("summary") or desc),
            "url": url,
            "image": image,
            "inLanguage": "en",
            "learningResourceType": "Hands-on lab",
            "educationalLevel": PATHWAY_NAMES[pathway],
            "teaches": lab.get("tags", []),
            "about": PROVIDER_NAMES.get(lab["provider"], lab["provider"]),
            "isAccessibleForFree": free,
            "provider": org,
        }
        if lab.get("reviewed"):
            data["dateModified"] = lab["reviewed"] + "-01"
    if data is not None:
        js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
        tags.append(f'<script type="application/ld+json">{js}</script>')
    return "\n".join(tags) + "\n"


HEAD = """
<meta name="theme-color" content="#060d1a">
<meta property="og:site_name" content="Upepo Labs">
<link rel="icon" type="image/png" sizes="32x32" href="assets/brand/favicon-32.png">
<link rel="apple-touch-icon" href="assets/brand/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;600&amp;family=Plus+Jakarta+Sans:wght@600;700;800&amp;display=swap">
<link rel="stylesheet" href="styles.css">
<script>(function(){var t;try{t=localStorage.getItem("upepo-theme")}catch(e){}if(!t){t=window.matchMedia&&matchMedia("(prefers-color-scheme: light)").matches?"light":"dark"}document.documentElement.setAttribute("data-theme",t)})();</script>
"""

ICON_MOON = '<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
ICON_SUN = '<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'

HEADER = f"""
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="site-header-inner">
    <a class="brand" href="index.html" aria-label="Upepo Labs home">
      <img class="brand-logo" src="assets/brand/upepo-mark.png" alt="" width="38" height="38">
      <span class="brand-wordmark">Upepo <span>Labs</span></span>
    </a>
    <nav class="site-nav" id="site-nav" data-site-nav aria-label="Main">
      <a href="index.html" data-nav="index">Home</a>
      <div class="nav-item has-menu" data-submenu-root>
        <a href="labs.html" data-nav="labs">Labs</a>
        <button class="nav-caret" type="button" aria-expanded="false" aria-controls="labs-menu" data-submenu-toggle>
          <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path d="M5.2 7.2 10 12l4.8-4.8 1.2 1.2-6 6-6-6z"/></svg><span class="sr-only">Show the labs menu</span>
        </button>
        <div class="mega-menu" id="labs-menu" data-submenu>
          <div class="mega-col">
            <p class="mega-title">By technology</p>
            <a href="aws.html"><b>AWS</b><small>Amazon Web Services · 10 labs</small></a>
            <a href="azure.html"><b>Microsoft Azure</b><small>10 labs</small></a>
            <a href="gcp.html"><b>Google Cloud</b><small>10 labs</small></a>
          </div>
          <div class="mega-col">
            <p class="mega-title">By pathway</p>
            <a href="pathways.html#foundational"><b>Foundational</b><small>15 free labs, 15 more with a plan</small></a>
            <a href="pathways.html#intermediate"><b>Intermediate</b><small>Associate-level skills</small></a>
            <a href="pathways.html#expert"><b>Expert</b><small>Specialist depth</small></a>
            <a href="pathways.html#professional"><b>Professional</b><small>Architect and lead level</small></a>
          </div>
          <div class="mega-col mega-soon">
            <p class="mega-title">Coming soon</p>
            <a href="notify.html?topic=security">Security <span class="soon-tag">Notify me</span></a>
            <a href="notify.html?topic=kubernetes">Kubernetes &amp; cloud native <span class="soon-tag">Notify me</span></a>
            <a href="notify.html?topic=ai">AI &amp; machine learning <span class="soon-tag">Notify me</span></a>
            <a href="notify.html?topic=data">Data <span class="soon-tag">Notify me</span></a>
            <a href="notify.html?topic=devops">Automation &amp; DevOps <span class="soon-tag">Notify me</span></a>
            <a href="notify.html?topic=apis">APIs &amp; integration <span class="soon-tag">Notify me</span></a>
            <a href="notify.html?topic=multicloud">Multicloud <span class="soon-tag">Notify me</span></a>
            <a href="notify.html?topic=salesforce">Salesforce <span class="soon-tag">Notify me</span></a>
          </div>
          <a class="mega-footer" href="labs.html">Browse all <span data-lab-count>30</span> labs →</a>
        </div>
      </div>
      <a href="pricing.html" data-nav="pricing">Pricing</a>
      <a href="about.html" data-nav="about">About</a>
      <a href="dashboard.html" data-nav="dashboard">Dashboard</a>
      <a class="nav-mobile-only" href="signin.html" data-auth-signed-out>Sign in</a>
      <a class="nav-mobile-only" href="signup.html" data-auth-signed-out>Create free account</a>
      <a class="nav-mobile-only" href="#" data-sign-out data-auth-signed-in hidden>Sign out</a>
    </nav>
    <div class="header-actions">
      <button class="theme-toggle" type="button" data-theme-toggle aria-label="Toggle colour theme">{ICON_MOON}{ICON_SUN}</button>
      <a class="button button-ghost button-sm hide-mobile" href="signin.html" data-auth-signed-out>Sign in</a>
      <a class="button button-primary button-sm hide-mobile" href="signup.html" data-auth-signed-out>Get started</a>
      <a class="user-chip hide-mobile" href="dashboard.html" data-auth-signed-in hidden><span class="avatar" data-user-initials>U</span><span data-user-name>Learner</span></a>
      <button class="button button-ghost button-sm hide-mobile" type="button" data-sign-out data-auth-signed-in hidden>Sign out</button>
      <button class="menu-button" type="button" aria-expanded="false" aria-controls="site-nav" data-menu-toggle>
        <span></span><span></span><span></span><span class="sr-only">Open menu</span>
      </button>
    </div>
  </div>
</header>
"""

FOOTER = """
<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        <a class="brand" href="index.html" aria-label="Upepo Labs home">
          <img class="brand-logo" src="assets/brand/upepo-mark.png" alt="" width="38" height="38">
          <span class="brand-wordmark">Upepo <span>Labs</span></span>
        </a>
        <p>Scenario-based cloud labs for builders, creators, developers, and thinkers building the future of technology.</p>
      </div>
      <div class="footer-col">
        <h4>Learning paths</h4>
        <a href="aws.html">AWS labs</a>
        <a href="azure.html">Azure labs</a>
        <a href="gcp.html">Google Cloud labs</a>
        <a href="labs.html">All labs</a>
      </div>
      <div class="footer-col">
        <h4>Your account</h4>
        <a href="dashboard.html">Dashboard</a>
        <a href="signin.html">Sign in</a>
        <a href="signup.html">Create free account</a>
        <a href="github.html">Set up GitHub</a>
      </div>
      <div class="footer-col">
        <h4>Upepo Labs</h4>
        <a href="about.html">About</a>
        <a href="about.html#how-labs-work">How labs work</a>
        <a href="pathways.html">Pathways</a>
        <a href="pricing.html">Pricing</a>
        <a href="teams.html">Teams &amp; institutions</a>
        <a href="notify.html">Coming soon</a>
        <a href="#" data-community-link hidden>Community</a>
        <a href="mailto:labs@upepo.io">Contact</a>
      </div>
    </div>
    <div class="footer-bottom">
      <span>&copy; <span data-year>2026</span> Upepo Labs. <span class="footer-tagline">The breath between theory and mastery.</span></span>
      <span class="footer-legal"><a href="terms.html">Terms</a> <a href="privacy.html">Privacy</a> <a href="refunds.html">Refunds</a></span>
      <span>AWS, Azure and Google Cloud are trademarks of their owners. Upepo Labs is independent and not affiliated with them.</span>
    </div>
  </div>
</footer>
<script src="config.js"></script>
<script src="labs-data.js"></script>
<script src="labs-roadmap.js"></script>
<script src="script.js"></script>
"""

BLOCKS = {"head": HEAD, "header": HEADER, "footer": FOOTER}


def render(text: str, page: str) -> str:
    blocks = dict(BLOCKS, head=HEAD + seo_tags(page, text))
    for name, body in blocks.items():
        pattern = re.compile(rf"(<!-- layout:{name} -->).*?(<!-- /layout:{name} -->)", re.S)
        text = pattern.sub(lambda m: m.group(1) + body + m.group(2), text)
    return text


def write_sitemap(pages: list) -> None:
    urls = "\n".join(f"  <url><loc>{SITE}{page_path(p)}</loc></url>" for p in pages)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\n" f"Sitemap: {SITE}/sitemap.xml\n", encoding="utf-8")


def main() -> int:
    changed = 0
    listed = []
    for path in sorted(ROOT.glob("*.html")):
        if path.name in SKIP:
            continue
        old = path.read_text(encoding="utf-8")
        if "<!-- layout:head -->" not in old:
            print(f"skip (no markers): {path.name}")
            continue
        new = render(old, path.name)
        if new != old:
            path.write_text(new, encoding="utf-8")
            changed += 1
        if indexable(path.name):
            listed.append(path.name)
    listed.sort(key=lambda n: (n != "index.html", n))
    write_sitemap(listed)
    print(f"Updated {changed} page(s). Sitemap lists {len(listed)} page(s) at {SITE}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
