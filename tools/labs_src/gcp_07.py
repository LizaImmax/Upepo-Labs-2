LAB = {
"provider": "gcp", "num": 7,
"title": "The Clinic Chain's Shared Database",
"description": "A scenario-based Google Cloud lab: Cloud SQL for PostgreSQL with high availability, authorised connections, failover, automated backups and point-in-time recovery for a chain of clinics.",
"eyebrow": "Foundational • Google Cloud • Managed Databases",
"hero": "Four clinics share one appointments database, and on Monday morning a receptionist's mistake deletes every booking. Build a highly available Cloud SQL database, fail it over on purpose, make the same mistake, and recover the data to the minute before it happened.",
"maps_to": "Google Cloud Associate Cloud Engineer (plan and implement data solutions: Cloud SQL, backups, high availability) and Cloud Digital Leader (managed databases)",
"time": "110–130 Minutes (including database creation time)", "cost_meta": "~$0.50–1.50 if cleaned up the same day", "level": "Foundational",
"builds_on": "GCP Lab 2 (a VM you looked after yourself) and Azure Lab 8 (RPO and RTO). Today the database is managed for you, but the decisions about failure are still yours.",
"prep": [
 "Your Google Cloud project with billing enabled, and Cloud Shell",
 'The clinics\' database script: <a class="download-link" href="assets/labs/gcp/afya-pamoja.sql" download>afya-pamoja.sql</a> (creates 4 clinics and 120 fictional appointments; you\'ll download it in Block 3)',
 "About 2 hours. Creating a highly available database takes 10–15 minutes; the page tells you what to read meanwhile",
 "The clean-up section open in a second tab: Cloud SQL bills by the hour while it exists, even when idle",
],
"before_start": ("Cloud Shell Variables and APIs", """<pre>PROJECT=$(gcloud config get-value project)
REGION=africa-south1           # use us-central1 if a command says the region isn't available
DB=afya-db
DBPASS=$(openssl rand -base64 15 | tr -d '/+=')
echo "Database password: $DBPASS"
gcloud services enable sqladmin.googleapis.com</pre>
<div class="success-card">✅ Check: a password prints. Copy it somewhere safe for this lab: you'll type it when connecting, and Cloud Shell forgets variables when it restarts.</div>"""),
"context": ("The Database Is the Business", [
 "Servers can be replaced and code can be redeployed, but the data in a database is the business itself: the bookings, payments and records nobody can recreate. That's why databases get the most careful protection, and why most companies choose a <strong>managed database</strong>, where the cloud provider handles installation, patching, backups and replication.",
 "Managed doesn't mean you stop deciding. You still choose how available it must be (one zone or two), how far back you can recover, and who can connect. Above all, you have to practise recovering, because the moment you need it is the worst moment to learn how.",
]),
"scenario": ("Monday, 7:52am in Kisumu", [
 "Afya Pamoja runs four clinics in western Kenya: Kisumu, Kakamega, Bungoma and Busia. All four use one appointments system, backed by a single PostgreSQL database on a VM that the founder's nephew set up three years ago.",
 "Last Monday at 7:52am, a receptionist in Kisumu tried to cancel one patient's appointment using a database tool she'd been shown once. She ran the delete without the condition that picks the one appointment. Every booking in all four clinics vanished. The nightly backup was from 2am, but bookings made by the call centre overnight and early in the morning were lost, and mothers turned up for antenatal checks the system didn't know about.",
 "The operations director, Dr. Wycliffe Odhiambo, has asked for three things: <em>\"A database that doesn't go down when one machine does. A way to go back to any minute, not just 2am. And a test, done in front of me, that proves it works.\"</em>",
]),
"mission": ("Available, Reachable, Recoverable", "Create a highly available Cloud SQL for PostgreSQL instance with automated backups and point-in-time recovery, connect to it the safe way, load the clinics' appointments, run a failover drill, reproduce the receptionist's mistake, and restore the data to the minute before it happened."),
"decide": [
 "What does high availability protect against, and what doesn't it protect against?",
 "Why shouldn't a database accept connections from the whole internet, and how do you connect to it instead?",
 "What's the difference between restoring a nightly backup and point-in-time recovery?",
 "When you've recovered the lost data into a copy, how do you get it back to the clinics?",
],
"services": ("Cloud SQL", [
 "<strong>Cloud SQL</strong>: managed MySQL, PostgreSQL and SQL Server. Google runs the database software, patches it and backs it up; you manage the data and settings.",
 "<strong>High availability (regional)</strong>: a primary in one zone and a standby in another, with every write copied to both. If the primary's zone fails, Cloud SQL switches to the standby automatically.",
 "<strong>Automated backups</strong>: a daily backup kept for 7 days by default.",
 "<strong>Point-in-time recovery (PITR)</strong>: uses the database's transaction logs to rebuild it as it was at any moment within the retention window, to the second.",
 "<strong>Clone</strong>: a new, separate instance created from an existing one, optionally at a point in time. Recovery creates a clone rather than overwriting the original.",
 "<strong>Authorised networks and the Cloud SQL Auth Proxy</strong>: ways to control who can connect. <code>gcloud sql connect</code> adds your Cloud Shell address for a few minutes only.",
], "AWS: Cloud SQL ≈ Amazon RDS, HA ≈ Multi-AZ, PITR ≈ RDS point-in-time restore. Azure: Azure Database for PostgreSQL flexible server with zone-redundant HA."),
"glossary": [
 "<strong>Primary / standby</strong>: the instance serving reads and writes, and its synchronised copy waiting to take over",
 "<strong>Synchronous replication</strong>: a write isn't confirmed until it's on both primary and standby, so a failover loses nothing",
 "<strong>Failover</strong>: switching service from the primary to the standby",
 "<strong>Write-ahead log (WAL)</strong>: PostgreSQL's running record of every change, which PITR replays up to the chosen moment",
 "<strong>Recovery window</strong>: how far back point-in-time recovery can go (7 days by default for PostgreSQL on the Enterprise edition)",
 "<strong>Edition</strong>: Cloud SQL Enterprise or Enterprise Plus, which differ in performance, availability and price. This lab uses Enterprise",
 "<strong>Public IP vs private IP</strong>: whether the database has an internet-facing address (with nobody allowed by default) or only an address inside your VPC",
 "<strong>Human error</strong>: the most common cause of data loss, and the one replication copies faithfully",
],
"architecture": """ Clinic apps (4 sites)
        │  connect only through authorised paths (gcloud sql connect / Auth Proxy)
        ▼
 Cloud SQL for PostgreSQL  afya-db  (Enterprise, HA: regional)
   ├─ primary  ─ zone a  ◀── synchronous copy ──▶ standby ─ zone b      (survives a zone failure)
   ├─ automated daily backups (7 kept)
   └─ write-ahead logs ──▶ point-in-time recovery ──▶ clone afya-db-restored @ 07:51:59
                                                       (survives human error)""",
"before_build": ("HA vs Backups vs PITR", """<table>
<thead><tr><th>Protection</th><th>Saves you from</th><th>Doesn't save you from</th><th>Data lost</th></tr></thead>
<tbody>
<tr><td>High availability</td><td>A machine or zone failing</td><td>A bad DELETE (copied to the standby instantly)</td><td>None</td></tr>
<tr><td>Nightly backup</td><td>Mistakes and corruption</td><td>Losing everything since the backup</td><td>Up to 24 hours</td></tr>
<tr><td>Point-in-time recovery</td><td>Mistakes and corruption</td><td>Mistakes older than the recovery window</td><td>Seconds</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> high availability and backups solve different problems. Afya Pamoja's receptionist would have deleted the appointments from both the primary and the standby in the same instant. Only PITR gets them back to 7:51.</p></div>""",
 "Dr. Odhiambo asks: \"If we have a standby database, why do we also need backups?\" Answer him in two sentences."),
"blocks": [
{"title": "Create a Highly Available Database", "short": "HA Instance",
 "why": "One command creates the primary and standby in different zones, turns on daily backups and enables point-in-time recovery. Choosing the Enterprise edition and a small machine keeps the lab cheap.",
 "do": """<ol>
<li>Create the instance (10–15 minutes):</li>
</ol>
<pre>gcloud sql instances create $DB --database-version POSTGRES_16 --edition ENTERPRISE \\
  --tier db-custom-1-3840 --region $REGION --availability-type REGIONAL \\
  --backup-start-time 23:00 --enable-point-in-time-recovery \\
  --root-password "$DBPASS"</pre>
<ol start="2">
<li><strong>While it's creating</strong>, read the glossary and the table above, and answer the Before You Build question.</li>
<li>When it finishes, check its settings:</li>
</ol>
<pre>gcloud sql instances describe $DB \\
  --format="table(state, settings.availabilityType, gceZone, secondaryGceZone, settings.backupConfiguration.pointInTimeRecoveryEnabled)"</pre>""",
 "expected": """<pre>STATE     AVAILABILITY_TYPE  GCE_ZONE         SECONDARY_GCE_ZONE  POINT_IN_TIME_RECOVERY_ENABLED
RUNNABLE  REGIONAL           africa-south1-b  africa-south1-a     True</pre><p>Your zones may differ. What matters is two different zones.</p>""",
 "check": "The instance is <code>RUNNABLE</code>, <code>REGIONAL</code>, has two different zones and has PITR enabled.",
 "extra": """<div class="info-card"><p>💡 <strong>If creation fails</strong> with a message about the tier or edition, run <code>gcloud sql tiers list --filter=\"tier~custom-1\"</code> to see what's available, or switch <code>REGION</code> to <code>us-central1</code>. If it says the instance name was recently used, change <code>DB</code> to <code>afya-db2</code>.</p></div>""",
 "evidence": [("shot", "block-1", "the instance settings showing REGIONAL and two zones")]},
{"title": "The Debug Moment: The Connection Times Out", "short": "Debug: Connect",
 "why": "The instance has a public IP address, so you might expect to connect straight to it. Try it. Cloud SQL blocks every connection by default unless it comes from an authorised network or through the Auth Proxy, which is exactly what you want for patients' data.",
 "do": """<ol>
<li>Get the address and try a direct connection:</li>
</ol>
<pre>DBIP=$(gcloud sql instances describe $DB --format="value(ipAddresses[0].ipAddress)")
echo $DBIP
psql "host=$DBIP user=postgres dbname=postgres connect_timeout=10"</pre>""",
 "expected": "<pre>psql: error: connection to server at \"34.x.x.x\", port 5432 failed: timeout expired</pre>",
 "check": "The direct connection times out after 10 seconds.",
 "extra": """<div class="info-card"><p>💡 <strong>The tempting wrong fix</strong> is to add <code>0.0.0.0/0</code> to the authorised networks so \"it just works\". That opens the database's login page to the whole internet, where automated scanners will try passwords within hours. The right fixes are a short-lived authorisation (next block), the Cloud SQL Auth Proxy, or a private IP inside your VPC.</p></div>""",
 "evidence": [("doc", "Block 2 - Why Block by Default?", "Explain to Dr. Odhiambo why a database holding patient appointments should refuse connections unless they come through an approved path.")]},
{"title": "Connect the Safe Way and Load the Appointments", "short": "Load Data",
 "why": "<code>gcloud sql connect</code> uses your Google login to authorise your Cloud Shell's address for five minutes and then opens <code>psql</code>. You'll create the clinics' database and load the appointments.",
 "do": """<ol>
<li>Download the script and create the database:</li>
</ol>
<pre>cd ~ &amp;&amp; curl -fsSO https://upepo-labs-2.immaxliza.workers.dev/assets/labs/gcp/afya-pamoja.sql
gcloud sql databases create afya --instance $DB</pre>
<ol start="2">
<li>Connect (it takes about 30 seconds to authorise; paste the password when asked):</li>
</ol>
<pre>gcloud sql connect $DB --user postgres --database afya</pre>
<ol start="3">
<li>At the <code>afya=&gt;</code> prompt, load the script and check it:</li>
</ol>
<pre>\\i afya-pamoja.sql
SELECT count(*) FROM appointments;</pre>
<ol start="4">
<li>Type <code>\\q</code> to leave <code>psql</code>.</li>
</ol>""",
 "expected": """<pre>   town   | appointments
----------+--------------
 Bungoma  |           30
 Busia    |           30
 Kakamega |           30
 Kisumu   |           30
(4 rows)

 count
-------
   120</pre><p>Two <em>table does not exist, skipping</em> notices at the start are normal.</p>""",
 "check": "120 appointments across four clinics.",
 "evidence": [("shot", "block-3", "120 appointments loaded through gcloud sql connect")]},
{"title": "Failover Drill: Lose the Primary's Zone", "short": "Failover",
 "why": "High availability is only real if failover works. You'll trigger a manual failover, which is exactly what Cloud SQL does automatically when a zone fails, then check the zones swapped and no data was lost.",
 "do": """<ol>
<li>Note the zones, fail over (1–3 minutes), and check again:</li>
</ol>
<pre>gcloud sql instances describe $DB --format="value(gceZone, secondaryGceZone)"
gcloud sql instances failover $DB --quiet
gcloud sql instances describe $DB --format="value(gceZone, secondaryGceZone)"
gcloud sql operations list --instance $DB --limit 1 \\
  --format="table(operationType, status, startTime, endTime)"</pre>
<ol start="2">
<li>Reconnect and count the appointments:</li>
</ol>
<pre>gcloud sql connect $DB --user postgres --database afya
SELECT count(*) FROM appointments;
\\q</pre>""",
 "expected": """<pre>africa-south1-b  africa-south1-a
africa-south1-a  africa-south1-b

TYPE      STATUS  START_TIME                     END_TIME
FAILOVER  DONE    2026-12-07T09:41:03.211+00:00  2026-12-07T09:42:20.874+00:00

 count
-------
   120</pre>""",
 "check": "The two zones swapped, the failover operation is DONE, and all 120 appointments are still there.",
 "extra": """<div class="info-card"><p>💡 Look at the start and end times: a failover takes about a minute, during which connections drop. Applications should retry their connections, so a failover is a blip, not an outage.</p></div>""",
 "evidence": [("doc", "Block 4 - Measured Failover", "From the operation's start and end times, how long did the failover take? What would the receptionists notice during that time?")]},
{"title": "Monday, 7:52am: Make the Receptionist's Mistake", "short": "The Mistake",
 "why": "Now the human error. You'll record the exact time first (in a real incident you'd find it from logs or from the person), then run the delete without its <code>WHERE</code> condition, as the receptionist did.",
 "do": """<ol>
<li>Connect again, record the time, wait a few seconds, and make the mistake:</li>
</ol>
<pre>gcloud sql connect $DB --user postgres --database afya
SELECT to_char(now() AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"') AS safe_point;
SELECT pg_sleep(5);
DELETE FROM appointments;   -- she meant: DELETE FROM appointments WHERE id = 42;
SELECT count(*) FROM appointments;
\\q</pre>
<ol start="2">
<li>Back in Cloud Shell, save the safe point you copied (replace the example):</li>
</ol>
<pre>T=2026-12-07T09:50:12Z</pre>""",
 "expected": """<pre>      safe_point
----------------------
 2026-12-07T09:50:12Z

DELETE 120
 count
-------
     0</pre>""",
 "check": "<code>DELETE 120</code>, a count of 0, and the safe-point time saved in <code>T</code>.",
 "manager": "\"We have a standby in another zone. Can't we just fail over to that?\" (Think about Block 4 before you answer.)",
 "evidence": [("shot", "block-5", "the safe point, DELETE 120 and the count of 0")]},
{"title": "Recover to the Minute Before", "short": "PITR Clone",
 "why": "Point-in-time recovery creates a new instance as the database was at your safe point. The damaged instance is left untouched, so nothing else is lost while you work and you can compare the two.",
 "do": """<ol>
<li>Wait 5 minutes after the delete (so the transaction logs covering your safe point are archived), then clone (10–15 minutes):</li>
</ol>
<pre>gcloud sql instances clone $DB afya-db-restored --point-in-time "$T"</pre>
<ol start="2">
<li>Connect to the clone (same password) and check:</li>
</ol>
<pre>gcloud sql connect afya-db-restored --user postgres --database afya
SELECT count(*) FROM appointments;
SELECT c.town, count(*) FROM appointments a JOIN clinics c ON c.id = a.clinic_id GROUP BY c.town ORDER BY 1;
\\q</pre>""",
 "expected": """<pre> count
-------
   120

   town   | count
----------+-------
 Bungoma  |    30
 Busia    |    30
 Kakamega |    30
 Kisumu   |    30</pre>""",
 "check": "The clone has all 120 appointments; the original still has 0.",
 "extra": """<div class="info-card"><p>💡 <strong>If the clone fails</strong> with a message that the point in time isn't available yet, wait five more minutes and run it again. If it says the time is before the earliest recovery point, check that <code>T</code> is after you created the instance and is written in UTC with a <code>Z</code> on the end.</p></div>""",
 "evidence": [("shot", "block-6", "120 appointments in afya-db-restored"),
              ("doc", "Block 6 - Getting the Data Home", "The clinics' app still points at afya-db. Describe two ways to get them the recovered appointments, and the risk of each (think about bookings made since the mistake).")]},
{"title": "Take a Backup Before Risky Work", "short": "On-Demand Backup",
 "why": "Automated backups run nightly. Before anything risky (an upgrade, a data fix, training a new receptionist), take an on-demand backup so there's a known-good point with a name you'll recognise.",
 "do": """<ol>
<li>Take a backup of the clone (the good copy) and list backups:</li>
</ol>
<pre>gcloud sql backups create --instance afya-db-restored --description "after-recovery-$(date +%F)"
gcloud sql backups list --instance afya-db-restored --format="table(id, type, status, description)"
gcloud sql instances describe $DB --format="value(settings.backupConfiguration.backupRetentionSettings.retainedBackups, settings.backupConfiguration.transactionLogRetentionDays)"</pre>""",
 "expected": """<pre>ID             TYPE       STATUS      DESCRIPTION
1765100000000  ON_DEMAND  SUCCESSFUL  after-recovery-2026-12-07

7	7</pre><p>7 backups kept and 7 days of transaction logs: Afya Pamoja can go back to any second in the last week.</p>""",
 "check": "An ON_DEMAND backup shows SUCCESSFUL, and the original instance keeps 7 backups and 7 days of logs.",
 "evidence": [("doc", "Block 7 - Prevent It Happening Again", "Recovery worked, but prevention is cheaper. Suggest two changes so a receptionist can't delete every appointment again (think about who connects to the database, and with which permissions).")]},
],
"cost": {"rows": [
 ("afya-db (Enterprise, 1 vCPU, 3.75 GB, HA)", "About 2 hours (HA doubles the compute price)", "≈ $0.30–0.60"),
 ("afya-db-restored (clone, also HA)", "About 45 minutes", "≈ $0.10–0.25"),
 ("Storage, backups and logs", "10 GB SSD each, a few hours", "≈ $0.05"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.50–1.50</strong>")],
 "note": "A small HA Cloud SQL instance costs roughly $100–150 a month, about twice a single-zone one. Afya Pamoja's lost morning meant patients turned away, a call centre rebooking 120 appointments by hand, and lost trust in a health service. Check the Cloud SQL pricing page for your region and edition.",
 "prompt": "Price Afya Pamoja's database for a month two ways: single-zone and HA (same 2 vCPU / 7.5 GB machine and 20 GB SSD). Is HA worth the difference for four clinics? What about for forty?"},
"debrief": [
 "PITR goes back 7 days by default. A billing error is discovered after 3 weeks. Which other protection would let you recover, and how would you set it up?",
 "The clinic app currently logs in as <code>postgres</code>, the most powerful user. Design the database users you'd create instead, and what each may do.",
 "A read replica in another region could take reporting load off the primary. What else could it do in a regional disaster, and what would it not protect against?",
 "Dr. Odhiambo asks for the database to be \"100% safe\". Write the honest answer.",
],
"brief": "Write 3–4 sentences for Dr. Odhiambo: what happens now if a server fails, how far back the clinics can recover a mistake, what it costs per month, and what the test showed.",
"arch_so_far": """GCP Lab 6: events through Pub/Sub (messages wait, bad ones set aside)
GCP Lab 7: Cloud SQL afya-db (HA: primary + standby in two zones)
             ├─ daily backups + on-demand backups
             └─ PITR ─▶ clone at the safe point (recovers human error)""",
"learned": "Managed databases · Cloud SQL editions and machine tiers · regional high availability with synchronous replication · failover and its measured duration · public IP, authorised networks and gcloud sql connect · why not 0.0.0.0/0 · automated and on-demand backups · write-ahead logs and point-in-time recovery · recovering into a clone · HA vs backups vs PITR · human error as the main risk · least-privilege database users",
"write_before": ("Dr. Odhiambo's Recovery Test Report", "In under 150 words, report what you tested, the measured failover time, how much data PITR recovered, and what you recommend.", "recovery created a separate copy of the database; moving the data back into service still needs a careful, rehearsed procedure, and any bookings made after the mistake must be merged. The bigger fix is preventing it: the clinics' tools shouldn't connect as an all-powerful user."),
"stretch": ("Add a Read Replica for Reports", """<p>The head office runs heavy monthly reports that slow down the receptionists. Create a read replica: <code>gcloud sql instances create afya-db-replica --master-instance-name $DB --region $REGION --tier db-custom-1-3840</code> (10 minutes). Connect to it and run <code>SELECT count(*) FROM clinics;</code>, then try <code>INSERT INTO clinics (name, town) VALUES ('Test','Test');</code>: it fails because a replica is read-only. Delete the replica at clean-up before the primary.</p>"""),
"cleanup": ([
 "Delete the clone: <code>gcloud sql instances delete afya-db-restored --quiet</code>",
 "If you did the stretch goal, delete the replica: <code>gcloud sql instances delete afya-db-replica --quiet</code>",
 "Delete the original: <code>gcloud sql instances delete $DB --quiet</code>",
 "Remove the script if you like: <code>rm ~/afya-pamoja.sql</code>",
], "<code>gcloud sql instances list</code> shows no Afya Pamoja instances.",
 "Deleting an instance also deletes its automated and on-demand backups. In real life, export anything you must keep to Cloud Storage first. The instance name can't be reused for about a week."),
"next": ("GCP Lab 8: The Streaming Startup's Global Launch", "Afya Pamoja's data is safe in one region. In GCP Lab 8, a music-streaming startup launches across Africa and Europe on the same day, and its single server in Iowa can't keep up. You'll put a global load balancer in front of servers on two continents and add a CDN.", "gcp-lab-8.html", "Continue To GCP Lab 8 →"),
}
