BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/security/lipa-repo"
LAB = {
"provider": "security", "num": 1,
"title": "The Key That Leaked to GitHub",
"description": "A free scenario-based security lab: find secrets hidden in a repository's history with gitleaks, rotate them, move them out of code, block new leaks with a pre-commit hook, and clean the history.",
"eyebrow": "Free • Security • Secrets Management",
"hero": "A payments startup's developer deleted a file full of cloud keys and assumed the problem was gone. It wasn't: Git remembers everything. Scan the whole history, find every secret, rotate them, move them out of the code, and stop the next leak before it's ever committed.",
"maps_to": "CompTIA Security+ (secure coding, secrets management, incident response) and the secrets topics in AZ-500 and AWS Security Specialty",
"time": "60–75 Minutes", "cost_meta": "Free: Git and gitleaks on your own computer or a free GitHub Codespace. No cloud account needed", "level": "Foundational",
"builds_on": "Nothing: this is the first Security lab. It helps to have used Git before (commit, log), but every command is given.",
"prep": [
 "A terminal with Git: macOS, Linux, Windows with WSL, or a free <a href=\"https://github.com/codespaces\" target=\"_blank\" rel=\"noopener\">GitHub Codespace</a> (60 free hours a month)",
 "Python 3 with pip, for one clean-up tool in Block 6",
 "💰 Cost: <strong>free</strong>. Every tool in this lab is free and open source, and every key in the practice repository is fake",
 "About 1 hour 15 minutes",
],
"before_start": ("Get the Practice Repository", f"""<p>The setup script creates a small Git repository for a payments startup, with five commits of history. Read it first if you like: it's plain Bash.</p>
<pre>mkdir -p ~/upepo-security &amp;&amp; cd ~/upepo-security
curl -fsSLO {BASE}/setup.sh
less setup.sh          # press q to quit
bash setup.sh
cd lipa-haraka-api</pre>
<div class="info-card"><p>💡 <strong>Every key in this repository is fake.</strong> The keys have the same shape as real AWS and GitHub keys so the scanner recognises them, but they don't work anywhere. Never practise with real keys.</p></div>"""),
"context": ("Deleted Is Not Gone", [
 "Secrets in source code are one of the most common ways organisations are breached. Automated bots scan public GitHub repositories around the clock, and studies of leaked cloud keys have found them being tried by attackers within minutes of being pushed. Reports from code-security companies count millions of new secrets exposed on public GitHub every year.",
 "The trap is that Git is designed never to forget. Deleting a file creates a new commit, but every earlier commit, with the file in it, is still in the repository and in every clone of it. If a secret was ever pushed, you must assume it was copied. The fix is always the same order: <strong>revoke and rotate the secret first</strong>, then clean up the code and history, then stop it happening again.",
]),
"scenario": ("A Weekend of Free Cloud Servers", [
 "Lipa Haraka is a four-person startup in Nairobi that lets small shops take card and mobile-money payments. Their code is about to go public on GitHub, because they want contributors and to look credible to investors.",
 "On Monday morning, the founder, Achieng Otieno, gets an AWS bill alert: $1,900 in two days, from crypto-mining servers in three regions nobody uses. A sister company had the same thing happen last month after a key leaked in a public repository.",
 "\"We deleted the .env file weeks ago,\" says the developer who added it. Achieng isn't convinced. <em>\"Before this repo goes public, I want to know every secret that has ever been in it, I want them all changed, and I want it to be impossible to commit a key again. Can you do that today?\"</em>",
]),
"mission": ("Find, Rotate, Remove, Prevent", "Scan Lipa Haraka's repository, including its full history, for secrets. Record what you find and the rotation each one needs. Move secrets out of the code into environment variables, add a pre-commit hook that blocks new secrets (and fix it when it silently doesn't run), handle a test fixture that is flagged on purpose, and rewrite the history so the scan comes back clean."),
"decide": [
 "If a key was in a commit that has since been deleted, is it safe?",
 "What must happen first when a secret leaks: delete it from the code, or revoke it?",
 "Where should secrets live instead of in code?",
 "How do you stop the next leak without relying on people remembering?",
 "What do you do when the scanner flags something that is genuinely harmless?",
],
"services": ("The Tools", [
 "<strong>Git</strong>: version control. Every commit is a full snapshot that stays in the history.",
 "<strong>gitleaks</strong>: an open-source scanner that looks for secrets (API keys, tokens, passwords) in files and in Git history using hundreds of patterns.",
 "<strong>Pre-commit hook</strong>: a script Git runs before every commit. If it fails, the commit is blocked.",
 "<strong>git filter-repo</strong>: an open-source tool for rewriting Git history, recommended by the Git project over the older <code>filter-branch</code>.",
 "<strong>Environment variables</strong>: settings given to a program when it starts, so secrets live outside the code.",
], "In the cloud, secrets belong in a managed vault: AWS Secrets Manager, Azure Key Vault or Google Secret Manager. GitHub's own secret scanning and push protection are free for public repositories and do a similar job to gitleaks on GitHub's side."),
"glossary": [
 "<strong>Secret</strong>: anything that grants access: API keys, tokens, passwords, private keys, connection strings",
 "<strong>Rotate</strong>: replace a secret with a new one and make the old one stop working",
 "<strong>Revoke</strong>: cancel a secret so it can never be used again",
 "<strong>Commit history</strong>: every snapshot ever saved in the repository, not just the latest files",
 "<strong>False positive</strong>: a finding that matches a secret pattern but isn't a real secret",
 "<strong>Fingerprint</strong>: gitleaks' unique ID for one finding, used to mark it as reviewed",
 "<strong>Shift left</strong>: catching problems earlier, on the developer's machine instead of after release",
],
"architecture": """ Developer laptop                                    GitHub (public, soon)
 ┌──────────────────────────────────────────┐
 │ git commit ──▶ pre-commit hook            │
 │                 └─ gitleaks: secret? ─ yes ─▶ commit BLOCKED
 │                                   no ──▶ commit saved ──▶ git push ──▶ repository
 │                                                                  └─ GitHub push protection (second net)
 │ app.js reads process.env.AWS_ACCESS_KEY_ID
 │ .env (ignored by .gitignore, never committed)
 └──────────────────────────────────────────┘
 Real secrets: a vault (AWS Secrets Manager / Key Vault / Secret Manager) or the CI system's secret store""",
"before_build": ("Delete, or Revoke First?", """<table>
<thead><tr><th>Action</th><th>Stops an attacker who already copied the key?</th><th>Why</th></tr></thead>
<tbody>
<tr><td>Delete the file in a new commit</td><td>No</td><td>The key is still in history and in every clone</td></tr>
<tr><td>Rewrite history and force-push</td><td>No</td><td>Copies made before the rewrite still have it</td></tr>
<tr><td>Revoke the key and issue a new one</td><td><strong>Yes</strong></td><td>The copied key stops working everywhere</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> a leaked secret is an incident, not a code clean-up. Rotation protects you; clean-up and prevention stop it happening again.</p></div>""",
 "The developer says \"we deleted the .env file, so we're fine\". Explain to Achieng in two or three sentences why that isn't true."),
"blocks": [
{"title": "Look at the History Like an Attacker", "short": "History",
 "why": "Before using any tool, see the problem with your own eyes. The current files look clean: there is no <code>.env</code>. But anyone who clones the repository gets every commit too.",
 "do": """<ol>
<li>List the commits and the current files:</li>
</ol>
<pre>git log --oneline
ls -a</pre>
<ol start="2">
<li>Show every change ever made to <code>.env</code>, including the commit that deleted it:</li>
</ol>
<pre>git log -p --all -- .env</pre>
<ol start="3">
<li>Search the whole history for anything that looks like an AWS key:</li>
</ol>
<pre>git log -p --all | grep -n "AKIA"</pre>""",
 "expected": "<pre>+AWS_ACCESS_KEY_ID=AKIAQ7LM…\n-AWS_ACCESS_KEY_ID=AKIAQ7LM…\n+AWS_ACCESS_KEY_ID=AKIAZZTE…</pre><p>Keys are shortened on this page; your terminal shows them in full. The first key appears twice: once when it was added (<code>+</code>) and once when the file was deleted (<code>-</code>). Both are in history forever.</p>",
 "check": "You can see the AWS key from the deleted <code>.env</code> file, even though <code>ls -a</code> shows no <code>.env</code>.",
 "evidence": [("doc", "Block 1 - What an attacker sees", "List the commits that contain a secret, and say which ones a person looking only at the current files would miss.")]},
{"title": "Install gitleaks and Scan the Current Files", "short": "Scan files",
 "why": "Manual searching only finds what you think to look for. gitleaks knows the shape of hundreds of kinds of secret. Start the way most people do, by scanning only the files as they are today, and notice what that misses.",
 "do": """<ol>
<li>Install gitleaks. On macOS: <code>brew install gitleaks</code>. On Linux, WSL or a Codespace:</li>
</ol>
<pre>V=$(curl -s https://api.github.com/repos/gitleaks/gitleaks/releases/latest | grep -o '"tag_name": *"v[^"]*"' | grep -o 'v[0-9.]*')
curl -sSL "https://github.com/gitleaks/gitleaks/releases/download/$V/gitleaks_${V#v}_linux_x64.tar.gz" | tar xz gitleaks
sudo mv gitleaks /usr/local/bin/ &amp;&amp; gitleaks version</pre>
<ol start="2">
<li>Scan only the current files (not history):</li>
</ol>
<pre>gitleaks dir . -v</pre>""",
 "expected": """<pre>Finding:     githubToken: "ghp_R8kV…",
RuleID:      github-pat
File:        config.js
...
Finding:     AWS_ACCESS_KEY_ID=AKIAZZTE…
RuleID:      aws-access-token
File:        tests/fixtures/sample.env
...
WRN leaks found: 2</pre>""",
 "check": "gitleaks reports two findings in the current files: the GitHub token in <code>config.js</code> and the fixture key. The deleted <code>.env</code> key is <strong>not</strong> reported.",
 "extra": """<div class="info-card"><p>💡 <strong>Older gitleaks?</strong> Versions before 8.19 use <code>gitleaks detect --no-git -v</code> for files and <code>gitleaks detect -v</code> for history. If <code>gitleaks dir</code> says "unknown command", use those instead or install the latest version.</p></div>""",
 "evidence": [("shot", "block-2", "the gitleaks scan of the current files")]},
{"title": "Scan the Whole History", "short": "Scan history",
 "why": "This is the scan that matters. It reads every commit, so it finds the key from the deleted <code>.env</code> file too. Save the results as a report: it's the start of your incident record.",
 "do": """<ol>
<li>Scan every commit and save a JSON report:</li>
</ol>
<pre>gitleaks git . -v --report-path ../lipa-leaks.json
echo "exit code: $?"</pre>
<ol start="2">
<li>Summarise the report: which rule, which file, which commit:</li>
</ol>
<pre>python3 -c "
import json
for f in json.load(open('../lipa-leaks.json')):
    print(f['RuleID'], f['File'], f['Commit'][:7], f['Date'][:10])
"</pre>""",
 "expected": """<pre>aws-access-token tests/fixtures/sample.env 8853d15 2026-09-10
github-pat config.js df2c0ea 2026-09-04
aws-access-token .env 298e888 2026-09-03
...
exit code: 1</pre><p>Your commit IDs will differ. The secret access key on the line below the AWS key may also be reported (by the <code>generic-api-key</code> rule).</p>""",
 "check": "The history scan finds the key in <code>.env</code> (commit \"Add AWS settings\"), which the file scan missed, and gitleaks exits with code 1.",
 "manager": "Achieng asks: \"How many secrets, which systems do they unlock, and since when have they been exposed?\" Your report answers all three: the rule names tell you the system, the commit dates tell you the exposure window.",
 "evidence": [("doc", "Block 3 - Incident record", "Fill in a short table for Achieng: each secret, the system it unlocks, the date it was first committed, and the action needed (rotate, or mark as a harmless fixture).")]},
{"title": "Rotate, Then Move Secrets Out of the Code", "short": "Rotate",
 "why": "With real keys, you would now revoke them: in AWS, deactivate and delete the access key in IAM and create a new one (better still, switch to a role with no long-lived key); on GitHub, delete the token under Settings → Developer settings. Our keys are fake, so record the rotation and fix the code so secrets never live in it again.",
 "do": """<ol>
<li>Write the rotation record (in real life, do the rotation first):</li>
</ol>
<pre>cat &gt; SECURITY-INCIDENT.md &lt;&lt;'EOF'
# Secret exposure, September 2026
| Secret | Where | First committed | Action | Done |
| AWS access key AKIAQ7LM... | .env | 2026-09-03 | Deactivate + delete in IAM, use a role | yes |
| GitHub token ghp_R8kV... | config.js | 2026-09-04 | Delete token, create fine-grained token | yes |
EOF</pre>
<ol start="2">
<li>Make the code read the token from the environment, and add a template and a <code>.gitignore</code>:</li>
</ol>
<pre>cat &gt; config.js &lt;&lt;'EOF'
module.exports = {
  region: process.env.AWS_REGION || "af-south-1",
  githubToken: process.env.GITHUB_TOKEN, // set in the environment, never in code
};
EOF
printf 'GITHUB_TOKEN=\nAWS_REGION=af-south-1\n' &gt; .env.example
printf '.env\n.env.*\n!.env.example\nnode_modules/\n' &gt; .gitignore
git add config.js .env.example .gitignore SECURITY-INCIDENT.md
git commit -m "Read secrets from the environment; record rotation"</pre>
<ol start="3">
<li>Prove that a local <code>.env</code> is now ignored:</li>
</ol>
<pre>echo "GITHUB_TOKEN=local-only" &gt; .env
git status --short</pre>""",
 "expected": "<pre>(no output for .env)</pre><p><code>git status</code> lists nothing for <code>.env</code>, because <code>.gitignore</code> hides it.</p>",
 "check": "<code>config.js</code> no longer contains a token, and <code>git status</code> doesn't offer to commit your local <code>.env</code>.",
 "evidence": [("shot", "block-4", "the new config.js and an empty git status")]},
{"title": "Block the Next Leak with a Pre-Commit Hook", "short": "Hook",
 "why": "People forget; hooks don't. A pre-commit hook runs gitleaks on the staged changes before every commit and blocks the commit if it finds a secret. This is the deliberate debug moment: the first version of the hook won't run at all, and Git won't tell you.",
 "do": """<ol>
<li>Create the hook:</li>
</ol>
<pre>cat &gt; .git/hooks/pre-commit &lt;&lt;'EOF'
#!/bin/sh
# Block commits that contain secrets.
gitleaks git --pre-commit --staged --redact -v
EOF</pre>
<ol start="2">
<li>Try to commit a new (fake) key:</li>
</ol>
<pre>P=xoxb   # the fake token is typed in two parts so this page doesn't contain one
echo "const slackToken = \"$P-123456789012-1234567890123-AbCdEfGhIjKlMnOpQrStUvWx\";" &gt; notify.js
git add notify.js
git commit -m "Add Slack notifications"</pre>
<ol start="3">
<li>The commit succeeds. The hook didn't run. Find out why:</li>
</ol>
<pre>ls -l .git/hooks/pre-commit</pre>
<ol start="4">
<li>The file isn't executable (<code>-rw-r--r--</code>), so Git silently skips it. Fix it, undo the bad commit and try again:</li>
</ol>
<pre>chmod +x .git/hooks/pre-commit
git reset --soft HEAD~1          # undo the commit, keep the file staged
git commit -m "Add Slack notifications"</pre>""",
 "expected": "<pre>Finding:     const slackToken = \"REDACTED\"\nRuleID:      slack-bot-token\nFile:        notify.js\n...\nWRN leaks found: 1</pre><p>The commit is blocked and <code>git log</code> doesn't show \"Add Slack notifications\".</p>",
 "check": "With the hook executable, the commit with the Slack token is blocked. Remove the file afterwards: <code>git rm --cached notify.js &amp;&amp; rm notify.js</code>.",
 "extra": """<div class="debug-card"><strong>🔍 Why did Git stay silent?</strong><p>Git only runs hooks that are executable, and it doesn't warn about ones that aren't, so a security control can look installed while doing nothing. Always test a control by trying to break it. Hooks also live in <code>.git/</code>, which isn't committed, so each developer must install them: teams use the <code>pre-commit</code> framework or a setup script for that, and add a scan in CI as the backstop.</p></div>""",
 "evidence": [("doc", "Block 5 - The silent hook", "What went wrong the first time, how did you find it, and what does this teach you about testing security controls?")]},
{"title": "Rewrite History and Handle the Fixture", "short": "Clean",
 "why": "With the secrets rotated, cleaning the history is hygiene: it stops scanners and future readers finding dead keys and raising false alarms. Then deal with the fixture key: it's fake on purpose, so the right answer is to record that decision, not to delete the test.",
 "do": """<ol>
<li>Install git filter-repo and make a backup first (rewriting history can't be undone):</li>
</ol>
<pre>python3 -m pip install --user git-filter-repo
cp -r ../lipa-haraka-api ../lipa-haraka-backup</pre>
<ol start="2">
<li>Remove <code>.env</code> from every commit, and replace the GitHub token wherever it appears:</li>
</ol>
<pre>echo 'regex:ghp_[A-Za-z0-9]{36}==&gt;REMOVED-ROTATED-TOKEN' &gt; ../replacements.txt
git filter-repo --force --path .env --invert-paths
git filter-repo --force --replace-text ../replacements.txt
git log --oneline</pre>
<ol start="3">
<li>Scan the history again. Only the fixture should remain. Copy its <strong>Fingerprint</strong> line into <code>.gitleaksignore</code>:</li>
</ol>
<pre>gitleaks git . -v 2&gt;&amp;1 | grep Fingerprint
gitleaks git . -v 2&gt;&amp;1 | grep -o '[0-9a-f]\\{40\\}:tests/fixtures/sample.env:aws-access-token:[0-9]*' | head -1 &gt; .gitleaksignore
cat .gitleaksignore
git add .gitleaksignore &amp;&amp; git commit -m "Mark test fixture key as reviewed (fake)"
gitleaks git . -v</pre>""",
 "expected": "<pre>...\nINF no leaks found</pre>",
 "check": "The final history scan reports <code>no leaks found</code>, and <code>.gitleaksignore</code> lists exactly one reviewed finding: the fixture.",
 "extra": """<div class="warning-card"><strong>⚠️ In a real team</strong><p>Rewriting history changes every commit ID after the change. Everyone must re-clone, and open pull requests break. If the repository was already public, rewriting doesn't recall the copies that were made, which is why rotation in Block 4 came first. Ask GitHub Support to purge cached views if a secret was exposed in a public repository.</p></div>""",
 "evidence": [("shot", "block-6", "the final gitleaks scan with no leaks found")]},
],
"cost": {
 "rows": [("Git, gitleaks, git filter-repo", "This lab", "$0.00"), ("GitHub Codespace (optional)", "About 1 hour", "$0.00 (within the free 60 hours a month)")],
 "note": "Lipa Haraka's leaked key cost $1,900 in two days. A secret scanner and a hook cost nothing and take ten minutes to set up. GitHub secret scanning with push protection is free for public repositories; for private repositories it's part of the paid GitHub Advanced Security.",
 "prompt": "Estimate what one leaked cloud key could cost a small company like Lipa Haraka in a weekend, and compare it with the cost of the controls you set up today."},
"debrief": [
 "Why must rotation come before cleaning history?",
 "The hook only protects developers who install it. What would you add so that a secret is still caught if someone skips the hook?",
 "When is it right to allowlist a finding, and what should you record when you do?",
 "Where should Lipa Haraka keep its real production secrets, and who should be able to read them?",
],
"brief": "Write four or five sentences for Achieng about what was exposed, what you changed, and the one remaining risk.",
"arch_so_far": """ Lipa Haraka repository
 ├─ code reads secrets from the environment (no secrets in files)
 ├─ .env ignored; .env.example documents the settings
 ├─ pre-commit hook: gitleaks blocks staged secrets
 ├─ history rewritten: no .env, rotated token replaced
 ├─ .gitleaksignore: one reviewed fake fixture
 └─ SECURITY-INCIDENT.md: what leaked, what was rotated""",
"learned": "You learned that Git history keeps deleted secrets, how to scan files and full history with gitleaks, why rotation is the real fix, how to keep secrets out of code with environment variables and <code>.gitignore</code>, how to block new leaks with a pre-commit hook (and why you test that it actually runs), how to rewrite history with git filter-repo, and how to handle a finding that is harmless on purpose.",
"write_before": ("Your Consultant Summary", "Write a short summary for Achieng: what you found, what you rotated and changed, and what Lipa Haraka must do before the repository goes public.", "the hook only runs on machines where it's installed, and history rewrites don't recall copies that were already made."),
"stretch": ("Add a Second Net in CI", "<p>Push your cleaned repository to a new <strong>private</strong> GitHub repository and add a GitHub Actions workflow that runs gitleaks on every push and pull request (the gitleaks project publishes an official action). Then turn on secret scanning and push protection in the repository settings if available, and try pushing a fake token from a machine without the hook.</p>"),
"cleanup": (["Delete the practice folders: <code>rm -rf ~/upepo-security</code>", "If you used a Codespace, stop it so it doesn't use your free hours"], "<code>ls ~/upepo-security</code> says the folder doesn't exist.", "Nothing in this lab created anything in a cloud account, so there is nothing to delete there."),
"next": ("Security Lab 2: The Sign-In Nobody Recognised", "Someone signs in to a school's AWS account from another country. You'll lock down the root user, enforce MFA, turn on audit trails and threat detection, and cut access to least privilege.", "security-lab-2.html", "Continue to Security Lab 2 →"),
}
