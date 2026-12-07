BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/gcp/bima-claims"
LAB = {
"provider": "gcp", "num": 10,
"title": "The Insurer's Observability Overhaul",
"description": "A scenario-based Google Cloud lab: Cloud Run revisions, uptime checks, log-based metrics, alerting policies, SLOs with error budgets, and traffic rollback for an insurer's claims API.",
"eyebrow": "Foundational • Google Cloud • Observability &amp; Reliability",
"hero": "An insurer's claims API is green on every dashboard while customers can't submit claims. Deploy it to Cloud Run, find out why your checks see a different world from your customers, turn failed requests into a metric and an alert, set a service level objective, and roll a bad release back in one command.",
"maps_to": "Google Cloud Associate Cloud Engineer (ensure successful operation: Cloud Monitoring, Cloud Logging, alerting, Cloud Run revisions) and Cloud Digital Leader (SRE and operations)",
"time": "100–120 Minutes", "cost_meta": "Free tier: ~$0.00–0.10 if cleaned up the same day", "level": "Foundational",
"builds_on": "GCP Lab 3 (Cloud Run) and Azure Lab 9 (alerts that wake the right person). Today you measure what customers experience, not what servers report.",
"prep": [
 "Your Google Cloud project with billing enabled, and Cloud Shell",
 "An email address you can check during the lab",
 f'The Bima Bora claims API (you\'ll download it in Block 1). For reference: <a class="download-link" href="assets/labs/gcp/bima-claims/server.js" download>server.js</a>, <a class="download-link" href="assets/labs/gcp/bima-claims/package.json" download>package.json</a>',
 "About 2 hours. Uptime checks and alerts take a few minutes to react; the page tells you what to do while you wait",
],
"before_start": ("Cloud Shell Variables and APIs", """<pre>PROJECT=$(gcloud config get-value project)
REGION=africa-south1           # use us-central1 if a command says the region isn't available
gcloud config set run/region $REGION
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \\
  monitoring.googleapis.com logging.googleapis.com</pre>
<div class="info-card"><p>💡 Cloud Shell forgets variables when the session restarts. Paste this block again, plus <code>URL</code> from Block 1, if a command later complains about an empty value.</p></div>"""),
"context": ("Green Dashboards, Angry Customers", [
 "Most monitoring starts from the inside: is the server running, is CPU normal, is memory fine? All of that can be perfect while customers fail, because of a permission, a bad release or a broken dependency. Site reliability engineering (SRE), the approach Google uses for its own services, starts from the outside instead: <em>what do users actually experience?</em>",
 "SRE gives that a vocabulary. A <strong>service level indicator (SLI)</strong> measures user experience, such as the share of requests that succeed. A <strong>service level objective (SLO)</strong> sets a target, such as 99.5% over 7 days. What's left, 0.5%, is the <strong>error budget</strong>: the amount of failure you can afford. Alerts fire when you're spending that budget too fast, not every time one request fails.",
]),
"scenario": ("\"Your App Is Broken\" on Radio Citizen", [
 "Bima Bora sells low-cost motorbike and health cover in Kenya and Tanzania. Customers file claims through a mobile app that calls a claims API. Fast claims are the company's promise: the radio adverts say \"Claim in five minutes\".",
 "On Monday a caller to a morning radio show said she had tried to file a claim for her damaged bodaboda for two days and the app kept saying \"Please try again later\". The host asked listeners whether they'd had the same experience. The phones didn't stop. Meanwhile, the operations dashboard showed the claims service as healthy: CPU fine, memory fine, no crashes.",
 "The head of operations, Neema Mushi, wants answers: <em>\"How can the dashboard say green while customers say red? I want to know before a radio presenter does, I want a number we can promise customers, and when a release breaks things, I want it undone in minutes.\"</em>",
]),
"mission": ("Measure What Customers Feel", "Deploy Bima Bora's claims API to Cloud Run, add an uptime check that tests it the way the app does, turn failed requests into a log-based metric and an email alert, define an availability SLO with an error budget, then ship a bad release, watch it get caught, and roll traffic back to the last good revision."),
"decide": [
 "Why can servers look healthy while users fail?",
 "What should you measure to know what users experience?",
 "What makes an SLO target realistic, and why isn't it 100%?",
 "How do you undo a bad release fastest: fix the code, redeploy, or move traffic?",
],
"services": ("Cloud Monitoring and Cloud Run", [
 "<strong>Uptime check</strong>: Google probes your URL from several places in the world every minute or more and records whether it succeeded.",
 "<strong>Cloud Logging</strong>: collects every request Cloud Run serves, with its status code and latency, plus everything your app prints.",
 "<strong>Log-based metric</strong>: a counter you define with a log filter, such as \"requests with status 500 or more\", which you can chart and alert on.",
 "<strong>Alerting policy and notification channel</strong>: the condition that counts as a problem, and where to send the notice (email, SMS, Slack, and more).",
 "<strong>SLO monitoring</strong>: Cloud Monitoring can define a service's SLO, track its error budget and alert on burn rate.",
 "<strong>Cloud Run revisions</strong>: every deploy or configuration change creates a new, immutable revision. You choose how traffic is split between revisions.",
], "AWS: uptime check ≈ CloudWatch Synthetics canary, log-based metric ≈ CloudWatch metric filter, SLOs ≈ CloudWatch Application Signals. Azure: Application Insights availability tests and Azure Monitor alerts."),
"glossary": [
 "<strong>SLI (service level indicator)</strong>: a measurement of user experience, such as successful requests ÷ all requests",
 "<strong>SLO (service level objective)</strong>: the target for an SLI over a period, such as 99.5% over 7 days",
 "<strong>SLA (service level agreement)</strong>: a promise to customers with consequences, usually looser than the internal SLO",
 "<strong>Error budget</strong>: 100% minus the SLO; the failure you can afford in the period",
 "<strong>Burn rate</strong>: how fast the error budget is being used up. A burn rate of 1 uses it all exactly at the end of the period",
 "<strong>Black-box vs white-box monitoring</strong>: testing from outside like a user, vs reading internal signals like CPU",
 "<strong>Revision</strong>: an immutable version of a Cloud Run service's code and configuration",
 "<strong>Rollback</strong>: sending traffic back to a previous known-good version",
],
"architecture": """ Customers' app ── POST /claims ──▶ Cloud Run service bima-claims
                                      ├─ revision 1 (good)   ◀── traffic moved back here in Block 7
                                      └─ revision 2 (bad: FAIL_EVERY=4)
 Uptime check (global probes) ── GET /health ──┘
 Request logs ──▶ Cloud Logging ──▶ log-based metric claims_5xx ──▶ alerting policy ──▶ email
 Request metrics ──▶ SLO: 99.5% of requests succeed over 7 days ──▶ burn-rate alert""",
"before_build": ("What Should We Measure?", """<table>
<thead><tr><th>Signal</th><th>Was green on Monday?</th><th>Tells you about customers?</th></tr></thead>
<tbody>
<tr><td>CPU and memory</td><td>Yes</td><td>Barely</td></tr>
<tr><td>\"Is the container running?\"</td><td>Yes</td><td>No</td></tr>
<tr><td>Uptime check from outside</td><td>Depends what it checks</td><td>Partly: one endpoint, synthetic</td></tr>
<tr><td>Share of real claim requests that succeed</td><td>No</td><td>Yes: this is the SLI</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> the best signal is the outcome customers care about, measured from their side. Everything else is supporting evidence.</p></div>""",
 "Neema asks why the dashboard was green. Answer her in two sentences without technical words."),
"blocks": [
{"title": "Deploy the Claims API", "short": "Deploy",
 "why": "You'll deploy from source: Cloud Build packages the app into a container and Cloud Run runs it. You'll deploy it the way Bima Bora's engineer did, requiring authentication, which is Cloud Run's safe default. Then test it the way the engineer did: with their own credentials.",
 "do": f"""<ol>
<li>Download the app and deploy it (3–5 minutes; answer <code>y</code> if asked to create an Artifact Registry repository):</li>
</ol>
<pre>mkdir -p ~/bima &amp;&amp; cd ~/bima
BASE={BASE}
curl -fsSO $BASE/server.js
curl -fsSO $BASE/package.json
gcloud run deploy bima-claims --source . --region $REGION --no-allow-unauthenticated
URL=$(gcloud run services describe bima-claims --region $REGION --format="value(status.url)")
echo $URL</pre>
<ol start="2">
<li>Test it as the engineer, with your identity token:</li>
</ol>
<pre>TOKEN=$(gcloud auth print-identity-token)
curl -s -H "Authorization: Bearer $TOKEN" $URL/health; echo
curl -s -H "Authorization: Bearer $TOKEN" -X POST $URL/claims; echo</pre>""",
 "expected": """<pre>{"status":"ok","revision":"bima-claims-00001-abc"}
{"ref":"BB-50001","status":"received"}</pre>""",
 "check": "The health check and a claim both succeed when you send your token.",
 "evidence": [("shot", "block-1", "the successful health check and claim with your token")]},
{"title": "The Debug Moment: The Uptime Check Fails", "short": "Debug: 403",
 "why": "Create an uptime check that calls <code>/health</code> from Google's probes around the world, exactly as a customer's phone would: without your credentials. Then look at what it sees.",
 "do": """<ol>
<li>Create the uptime check (every minute, over HTTPS):</li>
</ol>
<pre>HOST=$(echo $URL | sed 's#https://##')
gcloud monitoring uptime create bima-health --resource-type uptime-url \\
  --resource-labels host=$HOST,project_id=$PROJECT --path /health --protocol https --period 1</pre>
<ol start="2">
<li>Call the API as a customer would, with no token:</li>
</ol>
<pre>curl -s -o /dev/null -w "%{http_code}\\n" $URL/health
curl -s -o /dev/null -w "%{http_code}\\n" -X POST $URL/claims</pre>
<ol start="3">
<li>After 3–5 minutes, open <strong>Monitoring → Uptime checks → bima-health</strong>. Every location reports failures.</li>
</ol>""",
 "expected": "<pre>403\n403</pre><p>The uptime check shows failed checks from every region with the response code 403 (Forbidden).</p>",
 "check": "Requests without a token get 403, and the uptime check shows failures.",
 "extra": """<div class="info-card"><p>💡 <strong>This is Monday's story.</strong> The engineer always tested with their own credentials, and the dashboard only looked at the container, so both said \"fine\". The customers' app calls the API without a Google identity token, because its users sign in to Bima Bora, not to Google Cloud. Only a check from the outside, like a customer, saw the truth.</p></div>""",
 "evidence": [("shot", "block-2", "the uptime check failures with response code 403"),
              ("doc", "Block 2 - Inside vs Outside", "Why did the engineer's test pass while customers failed? Write one rule for how Bima Bora should test after every release.")]},
{"title": "Open the API to Its Real Users", "short": "Fix Access",
 "why": "The claims API is meant to be called by the public mobile app; Bima Bora's own sign-in protects the claims inside it. So the service should allow unauthenticated invocation. You'll grant the Cloud Run Invoker role to <code>allUsers</code>, and watch the uptime check turn green.",
 "do": """<ol>
<li>Allow public calls:</li>
</ol>
<pre>gcloud run services add-iam-policy-binding bima-claims --region $REGION \\
  --member allUsers --role roles/run.invoker
curl -s $URL/health; echo</pre>
<ol start="2">
<li>Send some customer-like traffic in the background for the rest of the lab (one claim every 2 seconds):</li>
</ol>
<pre>( while true; do curl -s -o /dev/null -X POST $URL/claims; sleep 2; done ) &amp;
echo "traffic running as job %1"</pre>
<ol start="3">
<li>After 3–5 minutes, check the uptime check again: it turns green in every location.</li>
</ol>""",
 "expected": """<pre>{"status":"ok","revision":"bima-claims-00001-abc"}
traffic running as job %1</pre>""",
 "check": "The API answers without a token and the uptime check reports success.",
 "extra": """<div class="info-card"><p>💡 <strong>If the binding is refused</strong> with a message about an organisation policy (common in company or school accounts that restrict sharing with <code>allUsers</code>), run <code>gcloud run services update bima-claims --region $REGION --no-invoker-iam-check</code> instead, which turns off the invoker check for this service. If that's refused too, ask your administrator, or use a personal project for this lab.</p></div>""",
 "evidence": [("doc", "Block 3 - Was Requiring Authentication Wrong?", "The engineer chose the secure default. When is <code>--no-allow-unauthenticated</code> the right choice, and when isn't it?")]},
{"title": "Turn Failed Requests Into a Metric", "short": "Log Metric",
 "why": "The uptime check only tests <code>/health</code>. What customers care about is whether claims succeed. Cloud Run logs every request with its status code, so you can count the failures with a log-based metric and chart them.",
 "do": """<ol>
<li>Create a counter of server errors for this service:</li>
</ol>
<pre>gcloud logging metrics create claims_5xx \\
  --description "Bima Bora claims API requests that failed with a 5xx status" \\
  --log-filter 'resource.type="cloud_run_revision" AND resource.labels.service_name="bima-claims" AND httpRequest.status&gt;=500'
gcloud logging metrics list --format="table(name, description)"</pre>
<ol start="2">
<li>See the raw request logs it will count (none fail yet):</li>
</ol>
<pre>gcloud logging read 'resource.type="cloud_run_revision" AND resource.labels.service_name="bima-claims" AND httpRequest.requestUrl:"/claims"' \\
  --limit 5 --format="table(timestamp, httpRequest.status, httpRequest.latency)"</pre>""",
 "expected": """<pre>NAME        DESCRIPTION
claims_5xx  Bima Bora claims API requests that failed with a 5xx status

TIMESTAMP                    STATUS  LATENCY
2026-12-07T10:21:44.512Z     201     0.004121s
...</pre>""",
 "check": "The metric <code>claims_5xx</code> exists and the request logs show your background claims returning 201.",
 "extra": """<div class="info-card"><p>💡 A log-based metric only counts logs that arrive <em>after</em> it's created. That's why you create it before trouble, not during.</p></div>""",
 "evidence": [("shot", "block-4", "the claims_5xx metric and the request log table")]},
{"title": "An Alert and an SLO", "short": "Alert &amp; SLO",
 "why": "Two complementary alarms. The alerting policy on <code>claims_5xx</code> fires quickly when errors appear. The SLO measures the bigger picture, 99.5% of requests succeeding over 7 days, and tracks how much error budget is left. You'll build both in the console, because that's where on-call engineers will read them.",
 "do": """<ol>
<li><strong>Notification channel:</strong> Monitoring → Alerting → <strong>Edit notification channels</strong> → Email → <strong>Add new</strong>, with your email and the name <em>Bima on-call</em>.</li>
<li><strong>Alerting policy:</strong> Monitoring → Alerting → <strong>Create policy</strong> → Select a metric → search <code>claims_5xx</code> (under <em>Cloud Run Revision → Logs-based metrics</em>; if it isn't listed yet, untick <em>Active</em> to show metrics with no recent data). Rolling window 5 minutes, function <em>sum</em> (or <em>count</em>). Threshold: <em>above 2</em>. Notification channel: <em>Bima on-call</em>. Name: <code>Claims failing</code>. Create.</li>
<li><strong>SLO:</strong> Monitoring → <strong>SLOs</strong> (or <strong>Services</strong>) → <strong>Define service</strong> → choose the Cloud Run service <code>bima-claims</code>. Then <strong>Create SLO</strong>: metric <em>Availability</em>, evaluation <em>Request-based</em>, period <em>Rolling, 7 days</em>, goal <em>99.5%</em>.</li>
<li>On the new SLO, choose <strong>Create SLO alert</strong>: lookback 60 minutes, burn rate threshold 10, channel <em>Bima on-call</em>.</li>
</ol>""",
 "check": "You have an email channel, a policy named <em>Claims failing</em>, and an SLO of 99.5% with a burn-rate alert, showing 100% of its error budget remaining.",
 "extra": """<div class="info-card"><p>💡 <strong>Why burn rate 10 over an hour?</strong> A 7-day budget of 0.5% spent at 10× speed would be gone in about 17 hours. That's serious enough to wake someone. A burn rate of 1.5 would also use up the budget before the week ends, but slowly enough to handle in office hours with a ticket. Tying alert urgency to the budget is how SRE teams avoid alert fatigue.</p></div>""",
 "evidence": [("shot", "block-5", "the SLO with its error budget and the alerting policy"),
              ("doc", "Block 5 - The Error Budget", "At 99.5% over 7 days, roughly how many of Bima Bora's 300,000 weekly claim requests may fail? Explain to Neema why the target isn't 100%.")]},
{"title": "Ship the Bad Release", "short": "Bad Release",
 "why": "Now Monday's release. Setting <code>FAIL_EVERY=4</code> simulates a bug that breaks one claim in four. Changing an environment variable creates a new Cloud Run revision and moves all traffic to it, just like a code deploy.",
 "do": """<ol>
<li>Deploy the \"release\":</li>
</ol>
<pre>gcloud run services update bima-claims --region $REGION --update-env-vars FAIL_EVERY=4
gcloud run revisions list --service bima-claims --region $REGION --format="table(metadata.name, status.conditions[0].status)"
for i in $(seq 1 20); do curl -s -o /dev/null -w "%{http_code}\\n" -X POST $URL/claims; done | sort | uniq -c</pre>
<ol start="2">
<li>Watch it get caught: within 5–10 minutes you receive the <em>Claims failing</em> email, and the SLO's error budget starts dropping (the SLO view can lag by several minutes).</li>
<li>The uptime check stays green the whole time, because <code>/health</code> still works.</li>
</ol>""",
 "expected": """<pre>REVISION               ACTIVE
bima-claims-00002-xyz  True
bima-claims-00001-abc  True

     15 201
      5 500</pre>""",
 "check": "About one claim in four fails, and the <em>Claims failing</em> alert emails you while the uptime check stays green.",
 "manager": "\"The uptime check never noticed. Should we delete it?\"",
 "evidence": [("shot", "block-6", "the alert email or incident and the SLO budget dropping")]},
{"title": "Roll Back by Moving Traffic", "short": "Rollback",
 "why": "The fastest fix isn't a new deploy: the previous revision is still there. Send 100% of traffic back to it, which takes seconds, then let the developers fix the bug without time pressure.",
 "do": """<ol>
<li>Find the last good revision and move all traffic to it:</li>
</ol>
<pre>GOOD=$(gcloud run revisions list --service bima-claims --region $REGION \\
  --sort-by "~metadata.creationTimestamp" --format="value(metadata.name)" | sed -n 2p)
echo "Rolling back to $GOOD"
time gcloud run services update-traffic bima-claims --region $REGION --to-revisions $GOOD=100
for i in $(seq 1 20); do curl -s -o /dev/null -w "%{http_code}\\n" -X POST $URL/claims; done | sort | uniq -c</pre>
<ol start="2">
<li>Within 5–10 minutes the incident resolves and you get a resolution email. Stop the background traffic with <code>kill %1</code>.</li>
</ol>""",
 "expected": """<pre>Rolling back to bima-claims-00001-abc
...
real    0m9.8s
     20 201</pre>""",
 "check": "Traffic is back on the good revision in seconds, every claim succeeds, and the alert resolves.",
 "extra": """<div class="info-card"><p>💡 <strong>Gradual rollouts:</strong> next time, deploy with <code>--no-traffic</code> and send 10% of traffic to the new revision with <code>update-traffic --to-revisions NEW=10</code>. If the alert stays quiet, move to 100%. A bad release then affects one customer in ten for a few minutes, not everyone.</p></div>""",
 "evidence": [("shot", "block-7", "20 successful claims after the rollback"),
              ("doc", "Block 7 - Neema's Release Rule", "Write a three-step rule for future Bima Bora releases using what you learned: gradual rollout, what to watch, and when to roll back.")]},
],
"cost": {"rows": [
 ("Cloud Run", "A few thousand requests", "$0.00 (free tier)"),
 ("Cloud Build and Artifact Registry", "One build, one small image", "$0.00–0.05"),
 ("Uptime check, log-based metric, alerts and SLO", "A few hours", "$0.00 (within free allotments)"),
 ("Cloud Logging", "A few thousand log lines", "$0.00 (first 50 GB free)"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.00–0.10</strong>")],
 "note": "Uptime checks, alerting and SLO monitoring cost little or nothing at this scale; check the Cloud Monitoring pricing page for current allotments. Two days of failed claims cost Bima Bora a live radio segment of complaints, in a market where trust is the whole product.",
 "prompt": "Bima Bora's API serves 300,000 requests a week. Estimate Cloud Run's monthly cost at 200 ms and 512 MiB per request, then add monitoring. Compare it with the cost of the marketing campaign needed to win back trust after Monday."},
"debrief": [
 "The uptime check only tested <code>/health</code>. Design a better synthetic check for Bima Bora that tests what customers actually do, without filing fake claims into the real system.",
 "Neema wants to publish \"99.9% availability\" in the radio adverts. Your SLO is 99.5%. What would you advise, and what's the difference between an SLO and an SLA?",
 "When the error budget runs out, SRE practice says: freeze feature releases and spend the time on reliability. How would you sell that rule to Bima Bora's product team?",
 "Which of Azure Lab 9's ideas (metrics vs logs, aggregation, alert fatigue) appeared again today, under different names?",
],
"brief": "Write 3–4 sentences for Neema to share with the board: what went wrong on Monday, how Bima Bora will now find out before customers do, what it promises customers, and how fast a bad release can be undone.",
"arch_so_far": """GCP Lab 6: Pub/Sub events   GCP Lab 7: Cloud SQL HA + PITR   GCP Lab 8: global LB + CDN
GCP Lab 9: GKE rollouts and rollbacks
GCP Lab 10: Cloud Run revisions ◀─ traffic rollback
            uptime check · log-based metric → alert · SLO 99.5% / 7 days → burn-rate alert""",
"learned": "Black-box vs white-box monitoring · Cloud Run authentication and identity tokens · allUsers and the Cloud Run Invoker role · uptime checks · Cloud Logging request logs and structured JSON logs · log-based metrics · notification channels and alerting policies · SLIs, SLOs, SLAs and error budgets · burn-rate alerts · Cloud Run revisions and immutable releases · traffic rollback and gradual rollouts",
"write_before": ("Neema's Monday Post-Incident Review", "In under 150 words, write the post-incident review: what customers experienced, why monitoring missed it, what's now in place, and the remaining gaps.", "the SLO and alerts cover the claims API only. The mobile app, the policy database and the SMS confirmations aren't measured yet, and a failure there would still reach customers before the dashboard. The uptime check also only proves /health works, not that a claim can be filed."),
"stretch": ("A Canary Release", """<p>Fix the \"bug\" with a gradual rollout: <code>gcloud run deploy bima-claims --source . --region $REGION --no-traffic --tag canary --update-env-vars FAIL_EVERY=0</code>. The tag gives the new revision its own URL (shown in the output) to test directly. Then send it 10% of traffic with <code>gcloud run services update-traffic bima-claims --region $REGION --to-tags canary=10</code>, watch the SLO and alert for 10 minutes, and finish with <code>--to-latest</code>.</p>"""),
"cleanup": ([
 "Stop the background traffic if it's still running: <code>kill %1</code>",
 "Delete the service: <code>gcloud run services delete bima-claims --region $REGION --quiet</code>",
 "Delete the uptime check: find its ID with <code>gcloud monitoring uptime list-configs --format=\"value(name)\"</code>, then <code>gcloud monitoring uptime delete &lt;that id&gt;</code>",
 "Delete the log-based metric: <code>gcloud logging metrics delete claims_5xx --quiet</code>",
 "In the console, delete the <em>Claims failing</em> policy (Monitoring → Alerting), the SLO and its alert (Monitoring → SLOs), and the email channel if you won't reuse it",
 "Delete the source image repository if this is your only Cloud Run source deploy: <code>gcloud artifacts repositories delete cloud-run-source-deploy --location $REGION --quiet</code>",
], "<code>gcloud run services list</code>, <code>gcloud monitoring uptime list-configs</code> and <code>gcloud logging metrics list</code> show nothing from this lab."),
"next": ("You've Finished the Google Cloud Foundational Track", "Events, managed databases, global load balancing, Kubernetes and SRE-style monitoring: the core of the Associate Cloud Engineer exam and of real production work. The GCP Intermediate pathway goes further: infrastructure as code, private networking and multi-environment delivery.", "pathways.html#intermediate", "Explore the Intermediate Pathway →"),
}
