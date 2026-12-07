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
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Lab asset pages (the donation portals) are part of the lab exercises and
# intentionally keep their own look.
SKIP = {"donation-portal.html", "donation-portal-lb.html", "donation-portal-latency-test.html"}

HEAD = """
<meta name="theme-color" content="#060d1a">
<meta property="og:site_name" content="Upepo Labs">
<meta property="og:image" content="https://upepo-labs-2.immaxliza.workers.dev/assets/brand/upepo-labs-og.jpg">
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
      <a href="labs.html" data-nav="labs">All Labs</a>
      <a href="pathways.html" data-nav="pathways">Pathways</a>
      <a href="aws.html" data-nav="aws">AWS</a>
      <a href="azure.html" data-nav="azure">Azure</a>
      <a href="gcp.html" data-nav="gcp">Google Cloud</a>
      <a href="dashboard.html" data-nav="dashboard">Dashboard</a>
      <a href="pricing.html" data-nav="pricing">Pricing</a>
      <a href="about.html" data-nav="about">About</a>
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
        <p>Scenario-based cloud labs for beginners. Solve real problems for real-feeling clients on AWS, Azure and Google Cloud, and leave with a portfolio that proves it.</p>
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
      </div>
      <div class="footer-col">
        <h4>Upepo Labs</h4>
        <a href="about.html">About</a>
        <a href="about.html#how-labs-work">How labs work</a>
        <a href="pathways.html">Pathways</a>
        <a href="pricing.html">Pricing</a>
        <a href="mailto:labs@upepo.io">Contact</a>
      </div>
    </div>
    <div class="footer-bottom">
      <span>&copy; <span data-year>2026</span> Upepo Labs. <span class="footer-tagline">The breath between theory and mastery.</span></span>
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


def render(text: str) -> str:
    for name, body in BLOCKS.items():
        pattern = re.compile(rf"(<!-- layout:{name} -->).*?(<!-- /layout:{name} -->)", re.S)
        text = pattern.sub(lambda m: m.group(1) + body + m.group(2), text)
    return text


def main() -> int:
    changed = 0
    for path in sorted(ROOT.glob("*.html")):
        if path.name in SKIP:
            continue
        old = path.read_text(encoding="utf-8")
        if "<!-- layout:head -->" not in old:
            print(f"skip (no markers): {path.name}")
            continue
        new = render(old)
        if new != old:
            path.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Updated {changed} page(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
