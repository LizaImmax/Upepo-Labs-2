BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/devops/ntilie-site"
CI_YML = """name: CI
on:
  pull_request:
  workflow_dispatch:

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - name: Check every page
        run: node tests/check-site.js"""
DEPLOY_YML = """name: Deploy
on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - name: Check every page
        run: node tests/check-site.js

  deploy:
    needs: test
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - uses: actions/checkout@v5
      - name: Stamp the version
        run: sed -i "s/__VERSION__/${GITHUB_SHA::7}/" site/*.html
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v4
        with:
          path: site
      - id: deployment
        uses: actions/deploy-pages@v4"""
LAB = {
"provider": "devops", "num": 1,
"title": "The Deploy Only One Person Knows How to Do",
"description": "A free scenario-based DevOps lab: put a restaurant website in Git, add a GitHub Actions pipeline that tests every change and deploys to GitHub Pages, fix the Pages error that stops the first deploy, protect the main branch, and roll back a bad release.",
"eyebrow": "Free • DevOps • CI/CD with GitHub Actions",
"hero": "A web agency's client sites are deployed by one developer copying files from his laptop, and last month he published an old menu with the wrong prices. Build a pipeline that tests every change, deploys automatically and lets anyone on the team undo a mistake.",
"maps_to": "GitHub Actions certification, GitHub Foundations and Microsoft DevOps Engineer Expert (AZ-400): version control, pull requests, continuous integration, continuous deployment and branch protection",
"time": "60–75 Minutes", "cost_meta": "Free: a public GitHub repository, GitHub Actions and GitHub Pages", "level": "Foundational",
"builds_on": "Nothing: this is the first DevOps lab. You'll use a few Git commands (add, commit, push); each one is given in full.",
"prep": [
 "A free GitHub account",
 "A browser. The easiest setup is a <strong>GitHub Codespace</strong> (Git, Node.js and the <code>gh</code> command are ready and signed in). Working locally instead? You need Git, Node.js 18+ and the <a href=\"https://cli.github.com\" target=\"_blank\" rel=\"noopener\">GitHub CLI</a> signed in with <code>gh auth login</code>",
 "💰 Cost: <strong>free</strong>. Public repositories get GitHub Actions minutes and GitHub Pages at no charge. (Pages for private repositories needs a paid GitHub plan, so make this repository public)",
 "About 1 hour 15 minutes",
],
"before_start": ("Create the Repository", """<ol>
<li>On GitHub, create a new <strong>public</strong> repository called <code>mama-ntilie-site</code>. Tick <em>Add a README file</em>.</li>
<li>On the repository page, click <strong>Code → Codespaces → Create codespace on main</strong>. A browser editor with a terminal opens in about a minute.</li>
</ol>
<div class="info-card"><p>💡 Working locally? Run <code>gh repo clone YOUR-USERNAME/mama-ntilie-site &amp;&amp; cd mama-ntilie-site</code> instead. The site is a fictional restaurant.</p></div>"""),
"context": ("What CI/CD Means", [
 "<strong>Continuous integration (CI)</strong> means every change is automatically tested when it's proposed, before it joins the main version of the code. <strong>Continuous deployment (CD)</strong> means every change that passes is published automatically, the same way every time. Together they replace \"the one person who knows how\" with a pipeline anyone can read.",
 "The pipeline lives in the repository as code, so it's reviewed and versioned like everything else. <strong>GitHub Actions</strong> runs it on GitHub's machines whenever something happens in the repository, such as a push or a pull request. Branch protection then makes the pipeline compulsory: nothing reaches the main branch without passing it.",
]),
"scenario": ("Kijiji Digital's Single Point of Failure", [
 "Kijiji Digital is a three-person web agency in Dar es Salaam. It builds small websites for restaurants, shops and schools. One of them is Mama Ntilie Kitchen in Sinza, whose lunchtime menu changes most weeks.",
 "Only Juma, the senior developer, knows how to publish: he edits files on his laptop and uploads them by FTP. Last month he uploaded an old copy of the menu, and for two days customers were charged new prices against a website showing old ones. Now Juma is going on leave for three weeks.",
 "The agency's director, Neema Swai, asks: <em>\"Anyone on the team should be able to publish a change safely, nothing broken should ever reach a client's site, and if something does, we must be able to undo it in minutes.\"</em>",
]),
"mission": ("Test Every Change, Deploy Every Merge", "Put the site and its checks in Git, add a CI workflow that tests every pull request, add a deploy workflow that publishes to GitHub Pages (and fix the Pages setting that stops it), protect the main branch so changes need a passing pull request, catch a broken link before it reaches the client, and roll back a bad release with a revert."),
"decide": [
 "What should be checked automatically before a change can be published?",
 "Why should deployments happen from the repository, not from someone's laptop?",
 "What stops someone from skipping the pipeline?",
 "How do you undo a bad release quickly and leave a record of it?",
],
"services": ("Tools and Ideas", [
 "<strong>Git and GitHub</strong>: Git records every version of the files; GitHub hosts the repository and runs the automation.",
 "<strong>Pull request (PR)</strong>: a proposed change on its own branch, where checks run and teammates review before it's merged.",
 "<strong>GitHub Actions workflow</strong>: a YAML file in <code>.github/workflows/</code> listing jobs and steps, and the events that trigger them.",
 "<strong>GitHub Pages</strong>: free static website hosting, deployed here by a workflow.",
 "<strong>Repository ruleset</strong>: rules on a branch, such as requiring a pull request and passing checks before merging.",
 "<strong>git revert</strong>: creates a new commit that undoes an earlier one, keeping the history honest.",
], "GitLab CI/CD, Azure Pipelines, Bitbucket Pipelines and AWS CodePipeline work the same way with different file formats. Deploying to S3, Azure Storage or a cloud server only changes the deploy job."),
"glossary": [
 "<strong>Commit</strong>: a saved snapshot of changes, with a message and an author",
 "<strong>Branch</strong>: an independent line of changes; <code>main</code> is what gets published",
 "<strong>Runner</strong>: the machine that runs a workflow's jobs (here, one of GitHub's Ubuntu machines)",
 "<strong>Status check</strong>: a pass or fail result reported on a commit or pull request",
 "<strong>Artifact</strong>: files a job produces and passes on, such as the built site",
 "<strong>Environment</strong>: a named deployment target (here, <code>github-pages</code>) with its own history",
 "<strong>Rollback</strong>: returning to the last good version after a bad release",
],
"architecture": """ Developer (Codespace or laptop)
   │ git push to a branch → pull request
   ▼
 GitHub repository mama-ntilie-site
   ├─ .github/workflows/ci.yml      on pull_request: node tests/check-site.js → ✔ or ✘
   ├─ ruleset on main: PR required, status check "test" must pass, no force pushes
   └─ .github/workflows/deploy.yml  on push to main:
          test ──► deploy: stamp version (commit SHA) → upload site/ → deploy-pages
                                   ▼
                https://YOUR-USERNAME.github.io/mama-ntilie-site/""",
"before_build": ("FTP from a Laptop, or a Pipeline?", """<table>
<thead><tr><th></th><th>Juma uploads by FTP</th><th>GitHub Actions pipeline</th></tr></thead>
<tbody>
<tr><td>Who can publish</td><td>Juma</td><td>Anyone whose pull request passes</td></tr>
<tr><td>Checked before publishing</td><td>Whatever Juma remembers</td><td>The same tests, every time</td></tr>
<tr><td>Which version is live</td><td>Whatever was on his laptop</td><td>The latest commit on main, shown in the footer</td></tr>
<tr><td>Undoing a mistake</td><td>Find the old files somewhere</td><td>Revert the commit; the pipeline redeploys</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> the goal isn't speed, it's making the safe way the only way.</p></div>""",
 "Explain to Neema, without jargon, why the old menu was published and how a pipeline would have prevented it."),
"blocks": [
{"title": "Put the Site and Its Checks in Git", "short": "Repository",
 "why": "Everything the pipeline needs, the website and the checks it must pass, has to live in the repository. Run the checks yourself first, so you know what \"passing\" means.",
 "do": """<ol>
<li>In the Codespace terminal, download the site and its check script:</li>
</ol>
<pre>mkdir -p site tests
for f in index.html menu.html contact.html style.css; do curl -fsSL -o site/$f """ + BASE + """/site/$f; done
curl -fsSL -o tests/check-site.js """ + BASE + """/tests/check-site.js
node tests/check-site.js</pre>
<ol start="2">
<li>Read <code>tests/check-site.js</code>, then commit and push:</li>
</ol>
<pre>git add site tests
git commit -m "Add Mama Ntilie site and page checks"
git push</pre>""",
 "expected": "<pre>Checked 3 pages: all checks passed\n[main 4f2c1d9] Add Mama Ntilie site and page checks\n 5 files changed, 112 insertions(+)\nTo https://github.com/YOUR-USERNAME/mama-ntilie-site\n   a1b2c3d..4f2c1d9  main -&gt; main</pre>",
 "check": "The checks pass locally and the <code>site/</code> and <code>tests/</code> folders appear on GitHub.",
 "evidence": [("doc", "Block 1 - What the checks test", "List the four things check-site.js tests, and one more check you think a restaurant site needs.")]},
{"title": "Add CI Through a Pull Request", "short": "CI",
 "why": "The CI workflow runs the checks on every pull request. You'll add it the way every future change will arrive: on a branch, through a pull request, so you see it run on the very change that creates it.",
 "do": """<ol>
<li>Create a branch and the workflow file:</li>
</ol>
<pre>git switch -c add-ci
mkdir -p .github/workflows
cat &gt; .github/workflows/ci.yml &lt;&lt;'EOF'
""" + CI_YML + """
EOF
git add .github &amp;&amp; git commit -m "Run page checks on every pull request" &amp;&amp; git push -u origin add-ci</pre>
<ol start="2">
<li>Open a pull request, watch the check, then merge it:</li>
</ol>
<pre>gh pr create --fill
gh pr checks --watch
gh pr merge --squash --delete-branch
git switch main &amp;&amp; git pull</pre>""",
 "expected": "<pre>https://github.com/YOUR-USERNAME/mama-ntilie-site/pull/1\nAll checks were successful\nNAME       DESCRIPTION  ELAPSED  URL\n✓  CI/test               8s       https://github.com/…/actions/runs/…\n✓ Squashed and merged pull request #1 (Run page checks on every pull request)</pre>",
 "check": "The pull request shows a green <strong>CI / test</strong> check and is merged into main.",
 "evidence": [("shot", "block-2", "the pull request page with the passing CI check")]},
{"title": "Deploy Automatically (and Fix the Pages Error)", "short": "Deploy",
 "why": "The deploy workflow runs on every push to main: it tests again, stamps the commit ID into the footer so anyone can see which version is live, and publishes the <code>site/</code> folder to GitHub Pages. The first run fails because of a repository setting. This is the deliberate debug moment.",
 "do": """<ol>
<li>Create the deploy workflow and push it straight to main (allowed for now; Block 4 changes that):</li>
</ol>
<pre>cat &gt; .github/workflows/deploy.yml &lt;&lt;'EOF'
""" + DEPLOY_YML + """
EOF
git add .github &amp;&amp; git commit -m "Deploy main to GitHub Pages" &amp;&amp; git push
gh run watch --exit-status</pre>""",
 "expected": "<pre>✓ test in 7s\nX deploy in 5s\n  ✓ Stamp the version\n  X Run actions/configure-pages@v5\nX Get Pages site failed. Please verify that the repository has Pages enabled and configured to build using GitHub Actions, or consider exploring the `enablement` parameter for this action. Error: Not Found</pre>",
 "check": "The <code>test</code> job passes but <code>deploy</code> fails at <code>configure-pages</code> with <em>Get Pages site failed</em>. Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: Pages doesn't know about your workflow yet</strong>
<p>GitHub Pages is switched off in a new repository, and by default it expects to publish from a branch, not from a workflow. In the repository on GitHub, go to <strong>Settings → Pages → Build and deployment → Source</strong> and choose <strong>GitHub Actions</strong>. Then rerun only the failed job and check the live site:</p>
<pre>gh run rerun --failed &amp;&amp; sleep 5 &amp;&amp; gh run watch --exit-status
URL="https://$(gh api user --jq .login).github.io/mama-ntilie-site/"
curl -s "$URL" | grep 'Site version'
git rev-parse --short=7 HEAD</pre>
<p>The footer's version should match your latest commit ID. The first deploy can take a minute to appear.</p></div>""",
 "evidence": [("doc", "Block 3 - The deploy error", "What did the error say, what setting fixed it, and why is the commit ID in the footer useful?"), ("shot", "block-3", "the live site on github.io with the version in the footer")]},
{"title": "Protect the Main Branch", "short": "Protect",
 "why": "Right now anyone could still push straight to main and skip the checks, which is exactly what Juma's FTP habit was. A ruleset makes the pipeline compulsory: changes to main must come through a pull request whose <code>test</code> check has passed.",
 "do": """<ol>
<li>On GitHub, go to <strong>Settings → Rules → Rulesets → New ruleset → New branch ruleset</strong>. Name it <code>protect-main</code>, set <strong>Enforcement status</strong> to <em>Active</em>, and under <strong>Targets</strong> add <em>Include default branch</em>.</li>
<li>Tick <strong>Restrict deletions</strong>, <strong>Block force pushes</strong>, <strong>Require a pull request before merging</strong> (0 required approvals is fine for a solo lab), and <strong>Require status checks to pass</strong>, adding the check named <code>test</code>. Click <strong>Create</strong>.</li>
<li>Try to skip the process:</li>
</ol>
<pre>echo "&lt;!-- quick fix --&gt;" &gt;&gt; site/contact.html
git commit -am "Quick fix straight to main"
git push</pre>""",
 "expected": "<pre>remote: error: GH013: Repository rule violations found for refs/heads/main.\nremote: - Changes must be made through a pull request.\nremote: - Required status check \"test\" is expected.\n ! [remote rejected] main -&gt; main (push declined due to repository rule violations)</pre>",
 "check": "GitHub rejects the direct push with <code>GH013: Repository rule violations</code>.",
 "extra": """<div class="info-card"><p>💡 Undo the local commit so main matches GitHub again: <code>git reset --hard origin/main</code>. In a real team you'd also require one approval from a teammate, so no one can merge their own change unreviewed.</p></div>""",
 "manager": "Neema asks whether this slows the team down. A small change now takes a pull request and a one-minute check instead of an FTP upload, and in exchange, broken pages and old files can't reach a client's site at all.",
 "evidence": [("doc", "Block 4 - The rules", "List the rules you turned on and the risk each one removes.")]},
{"title": "Catch a Broken Change Before the Client Does", "short": "Catch",
 "why": "Now the pipeline earns its keep. A colleague adds a link to a table-booking page that doesn't exist yet. Watch CI block the merge, then fix it properly on the same branch.",
 "do": """<ol>
<li>Make the change on a branch and open a pull request:</li>
</ol>
<pre>git switch -c booking-link
sed -i 's|&lt;a href="contact.html"&gt;find us&lt;/a&gt;|&lt;a href="contact.html"&gt;find us&lt;/a&gt; or &lt;a href="booking.html"&gt;book a table&lt;/a&gt;|' site/index.html
git commit -am "Link to table booking" &amp;&amp; git push -u origin booking-link
gh pr create --fill
gh pr checks --watch</pre>
<ol start="2">
<li>The check fails and GitHub won't let you merge. Read the log, add the missing page, and push again:</li>
</ol>
<pre>gh run view --log-failed | grep FAIL
sed -e 's/&lt;title&gt;Contact/&lt;title&gt;Book a table/' -e 's|&lt;h2&gt;Find us&lt;/h2&gt;|&lt;h2&gt;Book a table&lt;/h2&gt;&lt;p&gt;WhatsApp +255 700 000 000 with the day, time and number of people.&lt;/p&gt;|' site/contact.html &gt; site/booking.html
node tests/check-site.js
git add site/booking.html &amp;&amp; git commit -m "Add booking page" &amp;&amp; git push
gh pr checks --watch &amp;&amp; gh pr merge --squash --delete-branch
git switch main &amp;&amp; git pull</pre>""",
 "expected": "<pre>X  CI/test   6s\n  FAIL index.html: broken link to booking.html\nChecked 4 pages: all checks passed\n✓  CI/test   7s\n✓ Squashed and merged pull request #2 (Link to table booking)</pre>",
 "check": "The first check fails with <code>broken link to booking.html</code>; after adding the page it passes, the PR merges, and the deploy workflow publishes it.",
 "evidence": [("shot", "block-5", "the pull request blocked by the failed check"), ("doc", "Block 5 - What CI caught", "What would have happened to Mama Ntilie's customers without the check?")]},
{"title": "Roll Back a Bad Release", "short": "Rollback",
 "why": "Tests can't catch everything. A typo that makes pilau cost TSh 60,000 is correctly formatted, so it passes. When a mistake is live, the fastest safe fix is to revert the commit: Git creates a new commit that undoes it, and the pipeline deploys that like any other change.",
 "do": """<ol>
<li>Make the bad change through a pull request (it passes CI) and let it deploy:</li>
</ol>
<pre>git switch -c price-update
sed -i 's/TSh 6,000/TSh 60,000/' site/menu.html
git commit -am "Update pilau price" &amp;&amp; git push -u origin price-update
gh pr create --fill &amp;&amp; gh pr checks --watch &amp;&amp; gh pr merge --squash --delete-branch
git switch main &amp;&amp; git pull</pre>
<ol start="2">
<li>Mama Ntilie phones: pilau is TSh 6,000. Revert the commit through a pull request:</li>
</ol>
<pre>git switch -c revert-price
git revert --no-edit HEAD
git push -u origin revert-price
gh pr create --fill &amp;&amp; gh pr checks --watch &amp;&amp; gh pr merge --squash --delete-branch
git switch main &amp;&amp; git pull
gh run list --workflow deploy.yml --limit 3
sleep 60; curl -s "https://$(gh api user --jq .login).github.io/mama-ntilie-site/menu.html" | grep -o 'TSh 6[0,]*000'</pre>""",
 "expected": "<pre>[revert-price 9e1f2ab] Revert \"Update pilau price (#3)\"\n✓ Squashed and merged pull request #4 (Revert \"Update pilau price (#3)\")\nSTATUS  TITLE                                WORKFLOW  BRANCH  EVENT\n✓       Revert \"Update pilau price (#3)\" (#4) Deploy    main    push\n✓       Update pilau price (#3)              Deploy    main    push\n✓       Link to table booking (#2)           Deploy    main    push\nTSh 6,000</pre>",
 "check": "The live menu shows <code>TSh 6,000</code> again, and <code>gh run list</code> shows a deployment for the mistake and one for the revert.",
 "extra": """<div class="info-card"><p>💡 <strong>Learn from it.</strong> After a rollback, ask what check would have caught it. Here, a simple rule such as \"no menu item over TSh 20,000\" in <code>check-site.js</code> would have. That's how a pipeline gets better over time.</p></div>""",
 "evidence": [("doc", "Block 6 - The rollback", "How long did the rollback take from the phone call to the fixed site? Why is a revert better than editing the price back by hand?")]},
],
"cost": {
 "rows": [("GitHub repository (public)", "Unlimited", "$0.00"), ("GitHub Actions", "About 20 short runs", "$0.00 (free for public repositories)"), ("GitHub Pages", "One small site", "$0.00"), ("GitHub Codespace (optional)", "About 1 hour", "$0.00 within the free allowance")],
 "note": "For private client repositories, GitHub Free includes 2,000 Actions minutes a month, and Pages needs a paid plan from about $4 per user per month. Two days of wrong prices on a restaurant's website cost the agency a client's trust, which is worth far more.",
 "prompt": "Estimate how many hours a month Kijiji Digital spends on manual uploads and fixing upload mistakes, and what an automated pipeline is worth across 20 client sites."},
"debrief": [
 "Why add the CI workflow through a pull request instead of pushing it straight to main?",
 "What made the first deploy fail, and how would you find a similar problem in another repository?",
 "Which rule in the ruleset would have stopped Juma's old-menu mistake?",
 "The bad price passed every check. What's the right response to that?",
],
"brief": "Explain to Neema, in four or five sentences, how a change now reaches a client's site, what's checked on the way, what stops someone skipping the process, and how a mistake is undone.",
"arch_so_far": """ mama-ntilie-site (public GitHub repository)
 ├─ site/ (4 pages) + tests/check-site.js (title, viewport, placeholders, links, price format)
 ├─ ci.yml: pull_request → test
 ├─ deploy.yml: push to main → test → stamp SHA → upload-pages-artifact → deploy-pages
 └─ ruleset protect-main: PR required, check "test" required, no force push or deletion
 Live: https://YOUR-USERNAME.github.io/mama-ntilie-site/""",
"learned": "You learned how to put a website and its checks under version control, write GitHub Actions workflows for CI and CD, deploy to GitHub Pages and fix its source setting, protect a branch with a ruleset, use pull requests to stop broken changes, and roll back a release with git revert.",
"write_before": ("Your Consultant Summary", "Summarise for Neema what you built, what the pipeline caught, how publishing and rollback work now, and what to add next.", "the checks only test structure, not meaning; a correctly formatted wrong price still goes live, so a human review of content changes is still needed."),
"stretch": ("Add a Preview Before Production", "<p>Teams often check a change on a preview site before it goes live. Add a second job to <code>ci.yml</code> that uploads the <code>site/</code> folder as an artifact with <code>actions/upload-artifact@v4</code>, so reviewers can download exactly what will be published. Then add a price-limit rule to <code>check-site.js</code> (no item over TSh 20,000) and prove it would have stopped the pilau mistake.</p>"),
"cleanup": (["Keep the repository as portfolio evidence, or delete it in <strong>Settings → General → Delete this repository</strong>", "Stop or delete the Codespace at <a href=\"https://github.com/codespaces\" target=\"_blank\" rel=\"noopener\">github.com/codespaces</a> so it doesn't use your free hours"], "Your Codespace is stopped (or deleted) on the Codespaces page.", "Nothing costs money while it stays: public repositories, Actions and Pages are free."),
"next": ("DevOps Lab 2: The Servers Someone Built by Hand", "A school's apps run on containers that someone set up by hand and nobody can recreate. You'll describe them in Terraform, find drift when someone changes them manually, and rebuild everything with one command.", "devops-lab-2.html", "Continue to DevOps Lab 2 →"),
}
