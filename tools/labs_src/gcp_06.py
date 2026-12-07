BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/gcp/safiri-pings"
LAB = {
"provider": "gcp", "num": 6,
"title": "The Logistics Fleet's Event Pipeline",
"description": "A scenario-based Google Cloud lab: Pub/Sub topics and subscriptions, event-driven Cloud Run functions, retries, poison messages and dead-letter topics for a trucking company's GPS pings.",
"eyebrow": "Foundational • Google Cloud • Events &amp; Messaging",
"hero": "A trucking company's tracking system goes down every time one truck sends a garbled GPS ping, because one broken message blocks everything behind it. Rebuild it as an event pipeline with Pub/Sub and a Cloud Run function, feed it a poison message on purpose, and give bad messages somewhere safe to go.",
"maps_to": "Google Cloud Associate Cloud Engineer (deploy and implement event-driven and serverless solutions) and Cloud Digital Leader (application modernisation)",
"time": "90–110 Minutes", "cost_meta": "Free tier: ~$0.00–0.10 if cleaned up the same day", "level": "Foundational",
"builds_on": "GCP Lab 3 (Cloud Run for a delivery app's lunch rush). Lab 3 answered web requests; today nothing waits for an answer: events arrive and are processed in the background.",
"prep": [
 "Your Google Cloud project with billing enabled, and Cloud Shell",
 f'The Safiri ping processor (you\'ll download it in Block 2). For reference: <a class="download-link" href="assets/labs/gcp/safiri-pings/index.js" download>index.js</a>, <a class="download-link" href="assets/labs/gcp/safiri-pings/package.json" download>package.json</a>',
 "About 1 hour 45 minutes",
 "A way to take screenshots",
],
"before_start": ("Cloud Shell Variables and APIs", """<pre>PROJECT=$(gcloud config get-value project)
REGION=africa-south1           # Johannesburg; use us-central1 if a command says the region isn't supported
PNUM=$(gcloud projects describe $PROJECT --format="value(projectNumber)")
gcloud config set functions/region $REGION
gcloud services enable pubsub.googleapis.com cloudfunctions.googleapis.com run.googleapis.com \\
  cloudbuild.googleapis.com artifactregistry.googleapis.com eventarc.googleapis.com logging.googleapis.com
echo "Project $PROJECT ($PNUM) in $REGION"</pre>
<div class="info-card"><p>💡 Enabling APIs takes 1–2 minutes the first time. Cloud Shell forgets variables when the session restarts: paste this block again if a command later complains about an empty value.</p></div>"""),
"context": ("Events Instead of Requests", [
 "In the labs so far, something asked a question and waited for an answer: a browser asked for a page. Many systems don't work like that. Sensors, payments, uploads and GPS trackers produce <em>events</em>: facts about something that happened. Nobody waits for a reply; the events just need to be handled reliably, eventually, and in large numbers.",
 "A <strong>message queue</strong> or <strong>publish/subscribe</strong> service sits in the middle. Producers publish events and move on. Consumers process them at their own pace. If a consumer is slow or down, the events wait instead of being lost. This separation, called <em>decoupling</em>, is one of the most important ideas in modern cloud design.",
]),
"scenario": ("The Ping That Stopped the Fleet", [
 "Safiri Freight runs 140 trucks between Mombasa, Nairobi, Kampala and Kigali. Each truck sends a GPS ping every minute: position and speed. The operations room uses the pings to answer customers' \"where's my container?\" calls and to catch drivers speeding through towns.",
 "Today the trucks post pings directly to one server, which processes them one at a time in order. Last week a tracker with a failing SIM card started sending garbled text instead of proper data. The server crashed on it, restarted, read the same broken ping, and crashed again. For three hours, no truck appeared on the map.",
 "The operations manager, Esther Nyambura, puts it simply: <em>\"One broken tracker shouldn't blind me to 139 good ones. And when the server is down for maintenance, I don't want to lose the pings, I want them to wait.\"</em>",
]),
"mission": ("Publish, Subscribe, Survive the Poison", "Build Safiri's ping pipeline on Pub/Sub with a Cloud Run function that processes each ping, add a second independent subscriber for the audit team, prove that messages wait when nobody is reading, then send a poison message, watch it retry, and route it to a dead-letter topic so the good pings keep flowing."),
"decide": [
 "What's the difference between a topic and a subscription, and why can one topic have many subscriptions?",
 "What should happen to a message the consumer can't process: retry it, drop it, or set it aside?",
 "Why might the same message be delivered twice, and what does that mean for your code?",
 "How do you stop one bad message from costing money and attention forever?",
],
"services": ("Pub/Sub and Event-Driven Functions", [
 "<strong>Pub/Sub topic</strong>: a named channel that publishers send messages to.",
 "<strong>Subscription</strong>: a named stream of a topic's messages for one consumer. Every subscription receives its own copy of every message published after it was created.",
 "<strong>Pull vs push</strong>: with pull, the consumer asks for messages; with push, Pub/Sub sends each message to an HTTPS endpoint.",
 "<strong>Cloud Run functions</strong>: small pieces of code that run when an event happens. With <code>--trigger-topic</code>, Google creates a push subscription (through Eventarc) that calls your function for each message.",
 "<strong>Acknowledgement and retry</strong>: a message is done when the consumer acknowledges it. If the function fails and retries are on, Pub/Sub delivers it again with increasing delays.",
 "<strong>Dead-letter topic</strong>: where Pub/Sub sends a message after a set number of failed delivery attempts, so it stops blocking attention and spending money.",
], "AWS: Pub/Sub topic ≈ SNS topic, a subscription ≈ an SQS queue subscribed to it, dead-letter topic ≈ SQS dead-letter queue, Cloud Run function ≈ Lambda. Azure: Service Bus topics and subscriptions, Event Grid, and Azure Functions."),
"glossary": [
 "<strong>Event</strong>: a record that something happened, such as \"truck KDA 412M was at this position at 10:02\"",
 "<strong>Publisher / subscriber</strong>: the sender of messages and the receiver of them; neither needs to know about the other",
 "<strong>Decoupling</strong>: designing parts of a system so one can be slow, down or replaced without breaking the others",
 "<strong>Ack (acknowledge)</strong>: the consumer's signal that a message has been handled and can be removed",
 "<strong>Poison message</strong>: a message that fails every time it's processed, no matter how often it's retried",
 "<strong>At-least-once delivery</strong>: every message is delivered, but occasionally more than once",
 "<strong>Idempotent</strong>: safe to run twice: processing the same message again doesn't change the result",
 "<strong>Backlog</strong>: messages waiting in a subscription that haven't been acknowledged yet",
],
"architecture": """ 140 trucks ── publish ──▶ Pub/Sub topic: truck-pings
                                 │
                 ┌───────────────┼────────────────────────────┐
                 ▼               ▼                            ▼
   push subscription (Eventarc)   pull subscription: audit-log    (more teams can subscribe later)
                 │                 read by the audit team at their own pace
                 ▼
   Cloud Run function: safiri-ping  ── logs ──▶ Cloud Logging (map, speeding alerts)
                 │ fails 5 times
                 ▼
   dead-letter topic: truck-pings-dead ──▶ pull subscription: dead-review (a human looks later)""",
"before_build": ("Queue, Topic or Direct Call?", """<table>
<thead><tr><th>Design</th><th>When the consumer is down</th><th>When one message is broken</th><th>Adding a second consumer</th></tr></thead>
<tbody>
<tr><td>Trucks call the server directly (today)</td><td>Pings are lost</td><td>Can block everything</td><td>Change every truck</td></tr>
<tr><td>Pub/Sub topic + subscriptions</td><td>Pings wait (up to 7 days by default)</td><td>Retried, then set aside</td><td>Add a subscription; trucks don't change</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> the trucks shouldn't know or care who reads their pings. Once they only talk to a topic, Safiri can add, remove or repair consumers without touching 140 trucks.</p></div>""",
 "Esther's server processed pings one at a time, in order. Explain in your own words why one broken ping stopped every truck from appearing on the map."),
"blocks": [
{"title": "Create the Topic and the Audit Team's Subscription", "short": "Topic",
 "why": "The topic is where trucks will publish. The audit team wants its own copy of every ping to keep for compliance, at its own pace, so it gets its own pull subscription. A subscription only receives messages published after it exists, so you create it first.",
 "do": """<ol>
<li>Create the topic and the audit subscription:</li>
</ol>
<pre>gcloud pubsub topics create truck-pings
gcloud pubsub subscriptions create audit-log --topic truck-pings --ack-deadline 30
gcloud pubsub topics list-subscriptions truck-pings</pre>""",
 "expected": "<pre>---\n  projects/your-project/subscriptions/audit-log</pre>",
 "check": "The topic <code>truck-pings</code> has one subscription, <code>audit-log</code>.",
 "evidence": [("doc", "Block 1 - Topics vs Subscriptions", "Explain to Esther, without technical words, why the audit team gets its own subscription instead of reading the same one as the map.")]},
{"title": "Deploy the Ping Processor", "short": "Function",
 "why": "The function receives one ping per call, checks it and logs it (in a real system it would also update the map database). Deploying it with <code>--trigger-topic</code> makes Google create a second subscription that pushes every message to the function. <code>--retry</code> means failed messages are redelivered, which you want for temporary failures.",
 "do": f"""<ol>
<li>Download the code and read it (it's 20 lines):</li>
</ol>
<pre>mkdir -p ~/safiri &amp;&amp; cd ~/safiri
BASE={BASE}
curl -fsSO $BASE/index.js
curl -fsSO $BASE/package.json
cat index.js</pre>
<ol start="2">
<li>Deploy it (3–5 minutes the first time). If you're asked to enable an API or grant a role, answer <code>y</code>:</li>
</ol>
<pre>gcloud functions deploy safiri-ping --gen2 --runtime nodejs22 --region $REGION \\
  --source . --entry-point processPing --trigger-topic truck-pings --retry \\
  --memory 256Mi --max-instances 3</pre>
<ol start="3">
<li>See the subscription Google created for it:</li>
</ol>
<pre>gcloud pubsub topics list-subscriptions truck-pings</pre>""",
 "expected": """<pre>state: ACTIVE
...
---
  projects/your-project/subscriptions/audit-log
  projects/your-project/subscriptions/eventarc-africa-south1-safiri-ping-123456-sub-789</pre>""",
 "check": "The function's state is <code>ACTIVE</code> and the topic now has two subscriptions.",
 "extra": """<div class="info-card"><p>💡 <strong>If deploy fails with a permissions error</strong> mentioning the Compute Engine default service account or Cloud Build, wait two minutes (new projects take a while to set up their service accounts) and run the deploy again. If it says the runtime isn't supported, run <code>gcloud functions runtimes list --region $REGION</code> and use the newest <code>nodejs</code> listed.</p></div>""",
 "evidence": [("shot", "block-2", "the topic with its two subscriptions")]},
{"title": "Send Pings and Watch Both Subscribers", "short": "Fan-Out",
 "why": "Publish a few pings as trucks would. The function processes them immediately; the audit team's copies wait in their subscription until someone pulls them. Same messages, two independent consumers.",
 "do": """<ol>
<li>Publish three pings, one of them speeding:</li>
</ol>
<pre>gcloud pubsub topics publish truck-pings --message '{"truck":"KDA 412M","lat":-1.2921,"lng":36.8219,"speed":62}'
gcloud pubsub topics publish truck-pings --message '{"truck":"KCB 908T","lat":-4.0435,"lng":39.6682,"speed":91}'
gcloud pubsub topics publish truck-pings --message '{"truck":"UBA 330K","lat":0.3476,"lng":32.5825,"speed":48}'</pre>
<ol start="2">
<li>Wait 30 seconds and read the function's logs:</li>
</ol>
<pre>gcloud functions logs read safiri-ping --region $REGION --limit 10 | grep "\\[ping\\]"</pre>
<ol start="3">
<li>Now be the audit team and pull their copies:</li>
</ol>
<pre>gcloud pubsub subscriptions pull audit-log --limit 5 --auto-ack</pre>""",
 "expected": """<pre>[ping] truck=UBA 330K lat=0.3476 lng=32.5825 speed=48 id=1234567890
[ping] truck=KCB 908T lat=-4.0435 lng=39.6682 speed=91 SPEEDING id=1234567889
[ping] truck=KDA 412M lat=-1.2921 lng=36.8219 speed=62 id=1234567888</pre><p>The pull shows a table with the same three messages. The order may differ: Pub/Sub doesn't guarantee order unless you ask for it with ordering keys.</p>""",
 "check": "All three pings appear in the function's logs, including one marked SPEEDING, and the audit pull returns the same three messages.",
 "evidence": [("shot", "block-3", "the function logs and the audit pull side by side")]},
{"title": "Messages Wait When Nobody Is Reading", "short": "Backlog",
 "why": "Esther's second wish: when a consumer is down, pings should wait, not vanish. The audit team only checks once a day. Publish while nobody pulls, and see the backlog grow.",
 "do": """<ol>
<li>Publish 20 pings in a loop (about 30 seconds):</li>
</ol>
<pre>for i in $(seq 1 20); do
  gcloud pubsub topics publish truck-pings --message "{\\"truck\\":\\"KDA 4${i}M\\",\\"lat\\":-1.$i,\\"lng\\":36.8,\\"speed\\":5$((i%9))}" &gt; /dev/null
done; echo published</pre>
<ol start="2">
<li>Without pulling, look at the audit subscription in the console: <strong>Pub/Sub → Subscriptions → audit-log → Metrics</strong>, chart <em>Unacked messages</em>. It can take 2–3 minutes for the chart to show the backlog.</li>
<li>Then pull them all:</li>
</ol>
<pre>gcloud pubsub subscriptions pull audit-log --limit 20 --auto-ack --format="value(message.data)" | wc -l</pre>""",
 "expected": "<pre>20</pre><p>Pub/Sub may return fewer than 20 in one pull. Run the pull again until it returns nothing. Every message arrives eventually.</p>",
 "check": "The audit subscription held the 20 pings until you pulled them, while the function processed the same 20 straight away.",
 "evidence": [("doc", "Block 4 - Decoupling", "The map team's function and the audit team ran at completely different speeds today. What would have happened under Safiri's old design if the audit server had been slow?")]},
{"title": "The Debug Moment: The Ping That Never Goes Away", "short": "Debug: Poison",
 "why": "Now reproduce last week's outage. You'll publish the garbled text the failing tracker sent. The function throws, Pub/Sub redelivers, the function throws again... Each attempt is a billed function call and a page of error logs, and it carries on for days.",
 "do": """<ol>
<li>Publish the poison message, then a good ping straight after it:</li>
</ol>
<pre>gcloud pubsub topics publish truck-pings --message 'lat=-1.29,lng=36.82'
gcloud pubsub topics publish truck-pings --message '{"truck":"KDE 771B","lat":-0.4371,"lng":36.9580,"speed":55}'</pre>
<ol start="2">
<li>Wait 3–4 minutes, then look at the errors:</li>
</ol>
<pre>gcloud functions logs read safiri-ping --region $REGION --limit 50 | grep -E "SyntaxError|truck=KDE 771B" | head</pre>
<ol start="3">
<li>In the console: <strong>Cloud Run → safiri-ping → Logs</strong>. Watch new <em>SyntaxError</em> entries keep appearing, further and further apart.</li>
</ol>""",
 "expected": """<pre>SyntaxError: Unexpected token 'l', "lat=-1.29,lng=36.82" is not valid JSON
[ping] truck=KDE 771B lat=-0.4371 lng=36.958 speed=55 id=...
SyntaxError: Unexpected token 'l', "lat=-1.29,lng=36.82" is not valid JSON
SyntaxError: Unexpected token 'l', "lat=-1.29,lng=36.82" is not valid JSON</pre>""",
 "check": "The same SyntaxError appears several times (one per retry), and the good ping published after it was still processed.",
 "extra": """<div class="info-card"><p>💡 <strong>Better than last week, but not good enough.</strong> Pub/Sub delivers messages independently, so the good ping got through. That alone fixes Esther's \"blinded by one tracker\". But the poison message will keep being retried with growing delays for up to 7 days, costing money and burying real errors in noise.</p></div>""",
 "evidence": [("shot", "block-5", "repeated SyntaxError entries with the good ping between them")]},
{"title": "Give Bad Messages Somewhere to Go: a Dead-Letter Topic", "short": "Dead Letter",
 "why": "A dead-letter topic is a holding area. After a set number of failed attempts (minimum 5), Pub/Sub stops retrying and moves the message there for a human to look at. Pub/Sub's own service account needs permission to publish to the dead-letter topic and to acknowledge the original message.",
 "do": """<ol>
<li>Create the dead-letter topic and a subscription to review it:</li>
</ol>
<pre>gcloud pubsub topics create truck-pings-dead
gcloud pubsub subscriptions create dead-review --topic truck-pings-dead</pre>
<ol start="2">
<li>Find the function's subscription and attach the dead-letter policy:</li>
</ol>
<pre>FSUB=$(gcloud pubsub subscriptions list --filter="name:eventarc AND topic:truck-pings" --format="value(name.basename())")
echo $FSUB
gcloud pubsub subscriptions update $FSUB --dead-letter-topic truck-pings-dead --max-delivery-attempts 5</pre>
<ol start="3">
<li>Grant Pub/Sub's service agent the two roles it needs:</li>
</ol>
<pre>PSA=serviceAccount:service-$PNUM@gcp-sa-pubsub.iam.gserviceaccount.com
gcloud pubsub topics add-iam-policy-binding truck-pings-dead --member $PSA --role roles/pubsub.publisher &gt; /dev/null
gcloud pubsub subscriptions add-iam-policy-binding $FSUB --member $PSA --role roles/pubsub.subscriber &gt; /dev/null
echo granted</pre>
<ol start="4">
<li>Send a fresh poison message, wait about 5 minutes for five attempts, then check the review queue:</li>
</ol>
<pre>gcloud pubsub topics publish truck-pings --message 'GPS FAULT 0x3F'
sleep 300
gcloud pubsub subscriptions pull dead-review --limit 5 --auto-ack --format="table(message.data, message.attributes)"</pre>""",
 "expected": """<pre>DATA            ATTRIBUTES
GPS FAULT 0x3F  CloudPubSubDeadLetterSourceDeliveryCount=5;CloudPubSubDeadLetterSourceSubscription=eventarc-...</pre><p>The earlier poison message from Block 5 may also arrive, once its next retry counts towards the new limit. If the pull is empty, wait two more minutes: retries back off, so five attempts can take a while.</p>""",
 "check": "The poison message is in <code>dead-review</code> with a delivery count of 5, and the function's logs stop showing new errors for it.",
 "manager": "\"Great, the bad pings are set aside. But who looks at them, and how will they know there's something to look at?\"",
 "evidence": [("shot", "block-6", "the dead-lettered message with its delivery count"),
              ("doc", "Block 6 - Who Owns the Dead Letters?", "Answer the manager: who at Safiri should review dead-lettered pings, how often, and what alert would tell them there's something waiting?")]},
{"title": "Make the Code Defensive Too", "short": "Validate",
 "why": "The dead-letter topic is the safety net. The better fix is not to throw for messages that will never succeed. Retrying only helps <em>temporary</em> failures (a database briefly down). A garbled ping is permanent: the function should log it clearly and acknowledge it, saving five wasted attempts.",
 "do": """<ol>
<li>Open the code with <code>cloudshell edit index.js</code> (or <code>nano index.js</code>) and replace the line <code>const ping = JSON.parse(text);</code> with:</li>
</ol>
<pre>let ping;
try {
  ping = JSON.parse(text);
} catch (e) {
  console.error(`[rejected] unreadable ping id=${message.messageId}: ${text.slice(0, 60)}`);
  return; // acknowledge: retrying can't fix a garbled message
}</pre>
<ol start="2">
<li>Redeploy (the same command as Block 2) and test:</li>
</ol>
<pre>gcloud functions deploy safiri-ping --gen2 --runtime nodejs22 --region $REGION \\
  --source . --entry-point processPing --trigger-topic truck-pings --retry \\
  --memory 256Mi --max-instances 3
gcloud pubsub topics publish truck-pings --message 'SIM ERROR'
sleep 30
gcloud functions logs read safiri-ping --region $REGION --limit 10 | grep rejected</pre>""",
 "expected": "<pre>[rejected] unreadable ping id=...: SIM ERROR</pre><p>One line, once. No retries, no dead letter.</p>",
 "check": "The garbled ping is logged once as rejected and isn't retried.",
 "extra": """<div class="info-card"><p>💡 <strong>Rule of thumb:</strong> throw (and let Pub/Sub retry) for problems that might fix themselves; acknowledge and log for problems that never will. Keep the dead-letter topic anyway for the cases you didn't predict. Notice the invalid-coordinates check still throws: those pings now go to the dead-letter topic after five tries.</p></div>""",
 "evidence": [("doc", "Block 7 - Retry or Reject?", "Sort these into 'retry' or 'reject': the map database is restarting; a ping has no truck ID; the network to the database times out; a ping's speed is -40.")]},
],
"cost": {"rows": [
 ("Pub/Sub", "Well under 1 MB of messages", "$0.00 (first 10 GB a month free)"),
 ("Cloud Run functions", "A few hundred invocations", "$0.00 (free tier)"),
 ("Cloud Build and Artifact Registry", "Two builds, one small image", "$0.00–0.05"),
 ("Cloud Logging", "A few hundred log lines", "$0.00 (first 50 GB free)"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.00–0.10</strong>")],
 "note": "140 trucks × one ping a minute is about 6 million messages a month: a few hundred megabytes, which stays at or near Pub/Sub's free tier. The function's cost depends on run time; at a fraction of a second each, it's a few dollars a month. Last week's three-hour blackout meant an operations room taking customer calls blind.",
 "prompt": "Use the Google Cloud pricing calculator to estimate a month of Safiri's pipeline: 6 million messages of 200 bytes, two subscriptions, and a function that runs for 100 ms per message with 256 MB of memory."},
"debrief": [
 "Pub/Sub delivers at least once, so a ping can occasionally arrive twice. Would a duplicate ping cause a problem for Safiri's map? For a payment system? How would you make processing idempotent?",
 "Esther now wants pings from each truck processed in order. Pub/Sub supports ordering keys. What would you use as the key, and what's the cost of ordering?",
 "The function has <code>--max-instances 3</code>. What happens to pings during a surge when all three instances are busy? Is that a problem?",
 "When would you choose a pull subscription with a long-running worker instead of a push-triggered function?",
],
"brief": "Write 3–4 sentences for Esther: what happens now when a tracker sends garbage, what happens when a system is down for maintenance, what it costs, and the one process decision she needs to make.",
"arch_so_far": """GCP Lab 3: Cloud Run web app (requests and responses)
GCP Lab 6: trucks ─▶ Pub/Sub truck-pings ─┬─▶ function safiri-ping ─▶ logs
                                          ├─▶ audit-log (pull, at its own pace)
                                          └─ after 5 failures ─▶ truck-pings-dead ─▶ dead-review""",
"learned": "Events vs requests · publish/subscribe · decoupling · Pub/Sub topics and subscriptions · pull vs push · fan-out to independent subscribers · backlogs and message retention · Cloud Run functions with --trigger-topic and Eventarc · acknowledgement and retry with backoff · poison messages · dead-letter topics and max delivery attempts · the Pub/Sub service agent's roles · retry vs reject · at-least-once delivery and idempotency · ordering keys",
"write_before": ("Esther's Pipeline Note", "In under 150 words, explain what changed, what you tested, and what still needs a decision.", "dead-lettered pings are kept but nobody is told about them yet, and delivery is at-least-once, so the map must tolerate the occasional duplicate. Messages wait for up to 7 days by default; a longer outage than that would still lose data."),
"stretch": ("Alert When Dead Letters Pile Up", """<p>Answer the manager's Block 6 question. In <strong>Monitoring → Alerting → Create policy</strong>, choose the metric <em>Pub/Sub Subscription → Unacked messages</em> filtered to <code>dead-review</code>, threshold above 0 for 5 minutes, with an email notification channel. Publish a ping with <code>\"lat\":\"unknown\"</code> (it still throws) and wait for the email after its five attempts. Delete the policy at clean-up.</p>"""),
"cleanup": ([
 "Delete the function: <code>gcloud functions delete safiri-ping --region $REGION --quiet</code> (this also removes its Eventarc trigger and push subscription)",
 "Delete the subscriptions and topics: <code>gcloud pubsub subscriptions delete audit-log dead-review</code> then <code>gcloud pubsub topics delete truck-pings truck-pings-dead</code>",
 "The build left a container image in Artifact Registry. List repositories with <code>gcloud artifacts repositories list</code> and delete <code>gcf-artifacts</code> in your region if this is the only function you have: <code>gcloud artifacts repositories delete gcf-artifacts --location $REGION --quiet</code>",
 "If you did the stretch goal, delete the alert policy in Monitoring → Alerting",
], "<code>gcloud pubsub topics list</code> and <code>gcloud functions list</code> show nothing from this lab."),
"next": ("GCP Lab 7: The Clinic Chain's Shared Database", "Safiri's pings are safe in transit. In GCP Lab 7, a chain of clinics has the opposite problem: one shared database that everyone depends on, and a receptionist who just deleted every appointment. You'll build a highly available Cloud SQL database and restore it to the minute before the mistake.", "gcp-lab-7.html", "Continue To GCP Lab 7 →"),
}
