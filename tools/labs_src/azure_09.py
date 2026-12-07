BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/azure/pesa-haraka"
LAB = {
"provider": "azure", "num": 9,
"title": "The Fintech's Silent Failures",
"description": "A scenario-based Azure lab: Azure Monitor, Log Analytics, diagnostic settings, KQL queries, metric alerts and action groups for a payments startup whose API fails silently.",
"eyebrow": "Foundational • Microsoft Azure • Monitoring &amp; Observability",
"hero": "A payments startup's API fails one payment in five and nobody notices for four days, until the complaints arrive on social media. Send the app's logs to Log Analytics, find the cause with KQL, build an alert that emails the on-call engineer, fix the bug, and watch the alert resolve itself.",
"maps_to": "AZ-900 Domain 3 (Azure Management &amp; Governance: Azure Monitor, Log Analytics, alerts) and AZ-104 (monitor and maintain Azure resources)",
"time": "100–120 Minutes", "cost_meta": "~$0.10–0.30 if cleaned up the same day", "level": "Foundational",
"builds_on": "Azure Lab 3 (App Service and app settings) and Azure Lab 8 (\"a backup you've never restored is a hope\"). Today: a system nobody watches is a hope too.",
"prep": [
 "Your Azure free account with Cloud Shell (Bash)",
 "An email address you can check during the lab (for the alert)",
 f'The Pesa Haraka API (you\'ll download it in Block 1). For reference: <a class="download-link" href="assets/labs/azure/pesa-haraka/server.js" download>server.js</a>, <a class="download-link" href="assets/labs/azure/pesa-haraka/package.json" download>package.json</a>',
 "About 2 hours. Logs take 5–10 minutes to arrive the first time; the page tells you what to do while you wait",
],
"before_start": ("Set Your Variables", """<pre>RG=rg-pesaharaka-monitor
LOC=southafricanorth
APP=pesaharaka-$RANDOM          # must be unique across Azure
LAW=law-pesaharaka
EMAIL=you@example.com           # change this to your real email
echo "App: $APP"
az group create --name $RG --location $LOC --tags client=pesaharaka -o none</pre>
<div class="success-card">✅ Check: your app name prints and <code>EMAIL</code> holds your real address. Write the app name down in case Cloud Shell times out.</div>"""),
"context": ("You Can't Fix What You Can't See", [
 "Most outages aren't dramatic. A server doesn't explode; one request in five fails, customers retry, some give up, and the dashboard everyone looks at still says the site is up. Engineers call these <em>silent failures</em>, and they cost more than loud ones because they last longer.",
 "<strong>Monitoring</strong> answers \"is it working?\" with numbers (metrics). <strong>Observability</strong> answers \"why isn't it working?\" with detail (logs you can search). In Azure, both live in <strong>Azure Monitor</strong>, and the searchable detail lives in a <strong>Log Analytics workspace</strong> that you query with a language called KQL.",
]),
"scenario": ("Four Days of \"Please Try Again\"", [
 "Pesa Haraka is a Nairobi startup that lets small shops accept mobile-money payments through a simple API. Two hundred shops use it, from hardware stores in Githurai to salons in Kilimani.",
 "On Friday they deployed a change. From then on, roughly one payment in five failed with \"Payment could not be completed. Please try again.\" Most customers retried and succeeded, so nobody raised an alarm. On Tuesday, a salon owner posted a screenshot on social media: <em>\"Pesa Haraka lost my customer's payment three times.\"</em> It was shared four hundred times before lunch.",
 "The CTO, Brian Otieno, asks you three questions: <em>\"Why did it take a customer to tell us? What exactly is failing? And how do we make sure the next one wakes us up, not Twitter?\"</em>",
]),
"mission": ("See It, Find It, Get Woken by It, Fix It", "Deploy Pesa Haraka's API to App Service, send its request logs and console logs to a Log Analytics workspace, use KQL to find what's failing and why, create a metric alert with an action group that emails the on-call engineer, then fix the cause and watch the alert resolve."),
"decide": [
 "What's the difference between a metric and a log, and when do you need each?",
 "Why do resource logs need a diagnostic setting before you can query them?",
 "What makes a good alert: one that fires on real problems but doesn't wake people for nothing?",
 "Who should an alert notify, and how should they be notified?",
],
"services": ("Azure Monitor", [
 "<strong>Azure Monitor</strong>: the umbrella service that collects metrics, logs and alerts for everything in Azure.",
 "<strong>Metrics</strong>: numbers sampled over time (requests, errors, CPU). Collected automatically, kept for 93 days, fast to chart and alert on.",
 "<strong>Log Analytics workspace</strong>: a store for detailed log records that you search with KQL.",
 "<strong>Diagnostic setting</strong>: tells a resource which of its logs to send where. Without one, resource logs aren't kept anywhere you can query.",
 "<strong>KQL (Kusto Query Language)</strong>: a read-only query language that reads top to bottom, piping results through steps like <code>where</code>, <code>summarize</code> and <code>project</code>.",
 "<strong>Alert rule and action group</strong>: the rule decides <em>when</em> something is wrong; the action group decides <em>who</em> is told and <em>how</em> (email, SMS, webhook, and more).",
], "AWS: Azure Monitor ≈ CloudWatch, Log Analytics + KQL ≈ CloudWatch Logs Insights, action group ≈ SNS topic. Google Cloud: Cloud Monitoring and Cloud Logging, with notification channels."),
"glossary": [
 "<strong>Silent failure</strong>: something that's broken without anyone being told",
 "<strong>HTTP 5xx</strong>: a server-side error code (500, 502, 503…). 4xx codes mean the client sent something wrong",
 "<strong>Ingestion delay</strong>: the minutes between something happening and its log appearing in the workspace",
 "<strong>Aggregation</strong>: how many samples become one number: total, average, maximum, minimum or count",
 "<strong>Evaluation frequency and window</strong>: how often an alert rule checks, and how far back each check looks",
 "<strong>Fired / resolved</strong>: an alert fires when its condition is met, and Azure resolves it automatically when the condition is no longer met",
 "<strong>Alert fatigue</strong>: when too many unimportant alerts train people to ignore all alerts",
 "<strong>On-call</strong>: the engineer responsible for responding to alerts at a given time",
],
"architecture": """ Shops' tills ── POST /pay ──▶ App Service (B1, Linux) pesaharaka-NNNN
                                   │ metrics (automatic) ──▶ Azure Monitor metrics ──▶ Alert rule: total Http5xx &gt; 3 in 5 min
                                   │                                                        │
                                   │ diagnostic setting                                     ▼
                                   └── AppServiceHTTPLogs ──▶ Log Analytics workspace   Action group ag-oncall
                                       AppServiceConsoleLogs     (query with KQL)           └─ email the on-call engineer""",
"before_build": ("Metrics vs Logs", """<table>
<thead><tr><th></th><th>Metrics</th><th>Logs</th></tr></thead>
<tbody>
<tr><td>What they are</td><td>Numbers over time</td><td>Detailed records of individual events</td></tr>
<tr><td>Example today</td><td>\"14 server errors in the last 5 minutes\"</td><td>\"Payment PH100020 failed: gateway timeout after 1000 ms\"</td></tr>
<tr><td>Collected</td><td>Automatically</td><td>Only after you create a diagnostic setting</td></tr>
<tr><td>Best for</td><td>Dashboards and fast alerts</td><td>Investigating <em>why</em></td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> metrics tell you <em>that</em> something is wrong; logs tell you <em>why</em>. You need both, and only one of them is switched on by default.</p></div>""",
 "Pesa Haraka's App Service had metrics the whole time. Explain to Brian why having the data still didn't mean anyone found out about the failures."),
"blocks": [
{"title": "Deploy the Payments API", "short": "Deploy",
 "why": "You need the real app producing real errors. You'll deploy it to a Basic (B1) plan: request logs need Basic or higher, and B1 is the smallest tier that supports them.",
 "do": f"""<ol>
<li>Download the app into Cloud Shell:</li>
</ol>
<pre>mkdir -p ~/pesaharaka &amp;&amp; cd ~/pesaharaka
BASE={BASE}
curl -fsSO $BASE/server.js
curl -fsSO $BASE/package.json
ls</pre>
<ol start="2">
<li>Deploy it (3–5 minutes). Check the Node runtime name first with <code>az webapp list-runtimes --os-type linux -o tsv | grep -i node</code> and use the newest LTS you see:</li>
</ol>
<pre>az webapp up --name $APP --resource-group $RG --location $LOC \\
  --sku B1 --os-type Linux --runtime "NODE:22-lts"
curl -s https://$APP.azurewebsites.net/health; echo</pre>""",
 "expected": """<pre>{"status":"ok","gatewayTimeoutMs":1000}</pre>""",
 "check": "<code>/health</code> returns <code>status ok</code> with a gateway timeout of 1000 ms.",
 "evidence": [("shot", "block-1", "the health check response from your App Service URL")]},
{"title": "Reproduce the Silent Failures", "short": "Reproduce",
 "why": "Before you build any monitoring, see the problem the way Brian's customers saw it. Sixty payments, counted by response code.",
 "do": """<ol>
<li>Make 60 payments and count the response codes:</li>
</ol>
<pre>for i in $(seq 1 60); do
  curl -s -o /dev/null -w "%{http_code}\\n" -X POST https://$APP.azurewebsites.net/pay
done | sort | uniq -c</pre>
<ol start="2">
<li>Open the web app in the portal → <strong>Overview</strong>. Look at the <em>Http 5xx</em> chart: the errors are already there, in a chart nobody was looking at.</li>
</ol>""",
 "expected": """<pre>     48 200
     12 502</pre><p>Exactly one in five, because the simulated gateway is slow on every fifth call. A real system wouldn't be this tidy.</p>""",
 "check": "About 20% of payments return 502, and the Overview chart shows server errors.",
 "manager": "\"80% success sounds fine. Why is this an emergency?\" (Hint: 200 shops, and each failed payment is a customer standing at a till.)",
 "evidence": [("doc", "Block 2 - Business Impact", "If each shop takes 50 payments a day, how many failed payments did Pesa Haraka's 200 shops see between Friday and Tuesday? Write it as a sentence Brian could say to the board.")]},
{"title": "The Debug Moment: The Logs Are Empty", "short": "Debug: No Logs",
 "why": "The first instinct is to search the logs. You'll create a workspace and try, and find there's nothing there. This is the most common monitoring mistake in Azure: resource logs aren't collected until you ask for them.",
 "do": """<ol>
<li>Create the Log Analytics workspace:</li>
</ol>
<pre>az monitor log-analytics workspace create -g $RG --workspace-name $LAW --location $LOC -o none
WSID=$(az monitor log-analytics workspace show -g $RG --workspace-name $LAW --query id -o tsv)
APPID=$(az webapp show -g $RG -n $APP --query id -o tsv)</pre>
<ol start="2">
<li>In the portal, open <code>law-pesaharaka</code> → <strong>Logs</strong>. If a queries gallery opens, close it. Switch the editor to <strong>KQL mode</strong> if it offers a choice, and run:</li>
</ol>
<pre>AppServiceHTTPLogs
| take 10</pre>""",
 "expected": "<p>An error such as <em>Failed to resolve table or column expression named 'AppServiceHTTPLogs'</em>, or <em>No results found</em>. The table doesn't exist yet because nothing has ever been sent to it.</p>",
 "check": "The query fails or returns nothing.",
 "evidence": [("shot", "block-3", "the empty or failed query")]},
{"title": "Send the Logs: Create a Diagnostic Setting", "short": "Diagnostic Setting",
 "why": "A diagnostic setting is the instruction \"send these categories of log from this resource to that workspace\". You'll send two: HTTP request logs (every request, its status code and duration) and console logs (whatever the app writes with <code>console.log</code> and <code>console.error</code>).",
 "do": """<ol>
<li>Create the diagnostic setting:</li>
</ol>
<pre>az monitor diagnostic-settings create --name to-law --resource $APPID --workspace $WSID \\
  --logs '[{"category":"AppServiceHTTPLogs","enabled":true},{"category":"AppServiceConsoleLogs","enabled":true}]' -o none
az monitor diagnostic-settings list --resource $APPID --query "[].{name:name, logs:length(logs)}" -o table</pre>
<ol start="2">
<li>Generate fresh traffic, because logs only flow from now on:</li>
</ol>
<pre>for i in $(seq 1 60); do curl -s -o /dev/null -X POST https://$APP.azurewebsites.net/pay; done; echo sent</pre>
<ol start="3">
<li><strong>Wait 5–10 minutes</strong> for the first logs to arrive (first-time ingestion is the slowest). Use the time to read Block 5's queries and think about what each line does.</li>
</ol>""",
 "check": "The diagnostic setting <code>to-law</code> is listed, and 60 more payments have been sent.",
 "evidence": [("doc", "Block 4 - Why Not Collect Everything?", "Logs cost money per gigabyte stored. Why might a company choose not to send every log category from every resource? Which categories would you always keep for a payments API?")]},
{"title": "Investigate With KQL", "short": "KQL",
 "why": "Now you can answer Brian's question \"what exactly is failing?\" with evidence. You'll start broad (how many requests, how many errors), then narrow down to the endpoint, and then read the app's own error messages to find the cause.",
 "do": """<ol>
<li>In <code>law-pesaharaka</code> → <strong>Logs</strong>, run each query separately. First, error rate by endpoint:</li>
</ol>
<pre>AppServiceHTTPLogs
| where TimeGenerated &gt; ago(1h)
| summarize requests = count(), errors = countif(ScStatus &gt;= 500) by CsUriStem
| extend error_rate = round(100.0 * errors / requests, 1)</pre>
<ol start="2">
<li>How long do failing requests take compared with successful ones?</li>
</ol>
<pre>AppServiceHTTPLogs
| where TimeGenerated &gt; ago(1h) and CsUriStem == "/pay"
| summarize avg_ms = avg(TimeTaken), count() by ScStatus</pre>
<ol start="3">
<li>What does the app itself say about the failures?</li>
</ol>
<pre>AppServiceConsoleLogs
| where TimeGenerated &gt; ago(1h) and ResultDescription has "FAILED"
| project TimeGenerated, ResultDescription
| take 5</pre>""",
 "expected": """<pre>CsUriStem  requests  errors  error_rate
/pay       60        12      20

ScStatus  avg_ms  count_
200       ~130    48
502       ~1010   12

[payment] ref=PH100065 status=FAILED reason=gateway_timeout waited_ms=1000 gateway_ms=1500</pre><p>Your counts depend on how much traffic has arrived, and <code>/health</code> may appear in the first query too. The pattern is what matters: failures take about one second, which is exactly the app's timeout.</p>""",
 "check": "You can say, with evidence, which endpoint fails, how often, and why: the gateway sometimes takes 1500 ms and the app gives up after 1000 ms.",
 "extra": """<div class="info-card"><p>💡 <strong>Reading KQL:</strong> each <code>|</code> passes the results to the next step, like a production line. <code>where</code> filters rows, <code>summarize … by</code> groups and counts, <code>extend</code> adds a calculated column, and <code>project</code> picks the columns to show. KQL can only read data, so you can't break anything by experimenting.</p></div>""",
 "evidence": [("shot", "block-5", "the error-rate query result"),
              ("doc", "Block 5 - Root Cause", "Write the root cause in one sentence that Brian could repeat to the board, then one sentence a developer would need to fix it.")]},
{"title": "Build the Alert That Wakes the Right Person", "short": "Alert",
 "why": "Logs explain; alerts notify. You'll alert on the <em>Http5xx</em> metric because metric alerts are fast and cheap. The action group sends an email; in production it might also send an SMS or page an on-call tool.",
 "do": """<ol>
<li>Create the action group (you'll receive a confirmation email that you've been added):</li>
</ol>
<pre>az monitor action-group create -g $RG --name ag-oncall --short-name oncall \\
  --action email oncall $EMAIL -o none</pre>
<ol start="2">
<li>Create the alert rule: more than 3 server errors in 5 minutes, checked every minute:</li>
</ol>
<pre>az monitor metrics alert create -g $RG --name alert-payment-errors --scopes $APPID \\
  --condition "total Http5xx &gt; 3" --window-size 5m --evaluation-frequency 1m \\
  --severity 2 --action ag-oncall \\
  --description "More than 3 failed requests in 5 minutes on the payments API" -o none</pre>
<ol start="3">
<li>Trigger it with another 60 payments, then wait 3–6 minutes and check your email:</li>
</ol>
<pre>for i in $(seq 1 60); do curl -s -o /dev/null -X POST https://$APP.azurewebsites.net/pay; done; echo sent</pre>
<ol start="4">
<li>In the portal: <strong>Monitor → Alerts</strong> shows the fired alert with severity 2.</li>
</ol>""",
 "expected": "<p>An email titled something like <em>Fired: Sev2 Azure Monitor Alert alert-payment-errors on pesaharaka-NNNN</em>, and the alert listed under Monitor → Alerts.</p>",
 "check": "You received the alert email and can see the fired alert in the portal.",
 "extra": """<div class="info-card"><p>💡 <strong>Why \"total\" and not \"average\"?</strong> Http5xx is a count. Its total over 5 minutes means \"how many errors happened\". The average of a count is taken per one-minute sample, so it's much smaller and harder to reason about: an alert on <em>average &gt; 3</em> might never fire even with 12 errors. Choosing the wrong aggregation is one of the most common reasons alerts stay silent.</p></div>
<div class="info-card"><p>💡 <strong>No email after 10 minutes?</strong> Check your spam folder, confirm <code>echo $EMAIL</code> is your real address, and check the alert rule shows <em>Enabled</em>. Monitor → Alerts shows whether it fired even if the email didn't arrive.</p></div>""",
 "evidence": [("shot", "block-6", "the alert email or the fired alert in Monitor → Alerts")]},
{"title": "Fix the Cause and Watch the Alert Resolve", "short": "Fix &amp; Resolve",
 "why": "The gateway occasionally takes 1.5 seconds and the app gives up after 1. The fix is configuration, not code: the timeout is an app setting. Changing it restarts the app. Then you'll prove the fix with the same query you used to find the problem.",
 "do": """<ol>
<li>Raise the timeout to 3 seconds (the app restarts automatically):</li>
</ol>
<pre>az webapp config appsettings set -g $RG -n $APP --settings GATEWAY_TIMEOUT_MS=3000 -o none
sleep 30; curl -s https://$APP.azurewebsites.net/health; echo</pre>
<ol start="2">
<li>Send 60 more payments and count the codes:</li>
</ol>
<pre>for i in $(seq 1 60); do
  curl -s -o /dev/null -w "%{http_code}\\n" -X POST https://$APP.azurewebsites.net/pay
done | sort | uniq -c</pre>
<ol start="3">
<li>After 10 minutes, rerun the first KQL query from Block 5 with <code>ago(10m)</code>, and check Monitor → Alerts: the alert's condition shows <em>Resolved</em>, and you receive a <em>Resolved</em> email.</li>
</ol>""",
 "expected": """<pre>{"status":"ok","gatewayTimeoutMs":3000}
     60 200</pre>""",
 "check": "All 60 payments succeed and the alert resolves on its own.",
 "manager": "\"We raised a timeout. Is the gateway still slow? Should we be alerting on that too?\"",
 "evidence": [("shot", "block-7", "60 successful payments and the resolved alert"),
              ("doc", "Block 7 - The Next Alert", "Answer the manager: what would you alert on so you hear about a slow gateway before it becomes failed payments?")]},
],
"cost": {"rows": [
 ("App Service plan B1 (Linux)", "About 2 hours", "≈ $0.03–0.05"),
 ("Log Analytics ingestion", "A few MB (the first 5 GB a month are free per billing account)", "$0.00"),
 ("Metric alert rule", "One rule for a few hours", "&lt; $0.01"),
 ("Email notifications", "A few emails", "$0.00"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.05–0.30</strong>")],
 "note": "A metric alert rule costs about $0.10 a month and Log Analytics charges per GB ingested. Pesa Haraka paid for four days of silent failures with lost payments, a viral complaint, and shops quietly switching providers. Check the Azure pricing calculator for current Log Analytics prices in your region.",
 "prompt": "Estimate Pesa Haraka's monthly monitoring bill: one App Service sending 2 GB of logs a month, five metric alerts and one action group. Compare it with the cost of one day of failed payments."},
"debrief": [
 "Your alert fires when there are more than 3 errors in 5 minutes. At midnight, Pesa Haraka gets 10 payments an hour; at lunchtime, 2,000. Why might an error <em>rate</em> (errors as a percentage) be a better alert than an error <em>count</em>? Which Azure feature would you use?",
 "Brian wants an SMS, not an email, at 3am. What would you change, and who should receive it?",
 "Every alert that fires for nothing trains people to ignore alerts. Give two rules you'd follow to avoid alert fatigue.",
 "Application Insights adds request tracing and dependency tracking on top of what you built today. What extra question could it answer about the slow gateway?",
],
"brief": "Write 3–4 sentences for Brian to send to the shops: what went wrong, how long it lasted, what has been fixed, and how Pesa Haraka will now find out about problems before customers do.",
"arch_so_far": """Azure Lab 7: Load Balancer → scale set (survives server failure)
Azure Lab 8: Recovery Services vault (survives data destruction)
Azure Lab 9: App Service ─ metrics ─▶ alert rule ─▶ action group ─▶ on-call email
                         └ diagnostic setting ─▶ Log Analytics ─▶ KQL investigation""",
"learned": "Silent failures · monitoring vs observability · metrics vs logs · Azure Monitor · Log Analytics workspaces · diagnostic settings and log categories · ingestion delay · KQL (where, summarize, countif, extend, project) · AppServiceHTTPLogs and AppServiceConsoleLogs · metric alert rules · aggregation (total vs average) · window size and evaluation frequency · action groups · fired and resolved alerts · configuration as a fix · alert fatigue",
"write_before": ("Brian's Incident Report", "In under 150 words, write the incident summary: what failed, why, how you found it, what fixed it, and what will alert next time.", "the fix raised a timeout, it didn't make the gateway faster. If the gateway gets slower still, payments will fail again. The alert now catches that within minutes, but the real fix needs a conversation with the gateway provider and an alert on slow responses, not just failed ones."),
"stretch": ("Alert on the Error Rate With a Log Search Alert", """<p>Create a <strong>log search alert rule</strong> on <code>law-pesaharaka</code> that fires when the /pay error rate is above 5% over 15 minutes. In the portal: workspace → <strong>Alerts → Create → Alert rule</strong> → <em>Custom log search</em>, with a query that ends in <code>| where error_rate &gt; 5</code>, and alert when the number of results is greater than 0. Reuse <code>ag-oncall</code>. Set <code>GATEWAY_TIMEOUT_MS</code> back to 1000 to test it, and compare how long it takes to fire with the metric alert.</p>"""),
"cleanup": ([
 "Delete the resource group (web app, plan, workspace, alert rule and action group): <code>az group delete --name $RG --yes --no-wait</code>",
 "Remove the local copy if you like: <code>rm -rf ~/pesaharaka</code>",
], "<code>az group exists --name rg-pesaharaka-monitor</code> prints <code>false</code>.",
 "You may get one last <em>Resolved</em> email after deleting. That's expected."),
"next": ("Azure Lab 10: The Bank's Key Rotation Audit", "Brian's app read its timeout from an app setting. What about its passwords and API keys? In Azure Lab 10, a credit company fails an audit because a secret sits in plain text. You'll move it into Key Vault, give the app a managed identity, rotate the key, and recover a deleted secret.", "azure-lab-10.html", "Continue To Azure Lab 10 →"),
}
