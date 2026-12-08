BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/data/boda-express"
SCHEMA = """version: 2

models:
  - name: stg_deliveries
    columns:
      - name: delivery_id
        data_tests: [unique, not_null]
      - name: status
        data_tests:
          - accepted_values:
              arguments:
                values: ['delivered', 'failed', 'in_transit']
      - name: rider_id
        data_tests:
          - not_null
          - relationships:
              arguments:
                to: ref('stg_riders')
                field: rider_id
  - name: stg_riders
    columns:
      - name: rider_id
        data_tests: [unique, not_null]"""
LAB = {
"provider": "data", "num": 2,
"title": "The Morning Report That Breaks at 6 AM",
"description": "A scenario-based data engineering lab: rebuild a courier company's daily report with dbt Core and DuckDB, add tests that stop bad data reaching the report, fix a new status and resent rows, use an incremental model for late corrections, and add documentation and freshness checks.",
"eyebrow": "Foundational plan • Data Engineering • dbt, Testing &amp; Incremental Models",
"hero": "A courier company's 6 AM delivery report is a tangle of queries that breaks whenever the rider app changes, and nobody notices until a manager quotes a wrong number. Rebuild it with dbt so bad data stops the report instead of corrupting it.",
"maps_to": "dbt Analytics Engineering Certification, Google Cloud Professional Data Engineer and Microsoft Fabric Data Engineer Associate (DP-700): transformation pipelines, data testing, incremental loads and data freshness",
"time": "90–105 Minutes", "cost_meta": "Free: dbt Core and DuckDB are open source and run on your computer", "level": "Foundational",
"builds_on": "Data Lab 1, where you cleaned files and wrote quality checks by hand in DuckDB. Today dbt organises those steps into models, runs the checks as tests automatically and builds everything in the right order.",
"prep": [
 "Python 3.10 or newer, on your computer or in a free <a href=\"https://github.com/codespaces\" target=\"_blank\" rel=\"noopener\">GitHub Codespace</a>",
 "A text editor (VS Code is ideal)",
 "Basic SQL (SELECT, WHERE, GROUP BY): Data Lab 1 covers enough",
 "💰 Cost: <strong>free</strong>. dbt Core and DuckDB are open source and run locally. (dbt Cloud, the hosted version, is optional and has its own pricing; you don't need it)",
 "About 1 hour 45 minutes",
],
"before_start": ("Install dbt and Download the Project", """<pre>mkdir -p ~/boda &amp;&amp; cd ~/boda
python3 -m venv .venv &amp;&amp; source .venv/bin/activate
pip install --quiet dbt-duckdb
mkdir -p models/staging models/marts data
for f in dbt_project.yml profiles.yml models/sources.yml \\
         models/staging/stg_deliveries.sql models/staging/stg_riders.sql \\
         models/marts/fct_deliveries.sql models/marts/daily_report.sql \\
         data/riders.csv data/deliveries_day1.csv data/deliveries_day2.csv data/deliveries_correction.csv; do
  curl -fsSL -o $f """ + BASE + """/$f
done
dbt --version | head -5
dbt debug | tail -2</pre>
<div class="info-card"><p>💡 <code>dbt debug</code> should end with <code>All checks passed!</code>. dbt finds <code>profiles.yml</code> in the project folder, which tells it to use a DuckDB file called <code>boda.duckdb</code>. The data is synthetic.</p></div>"""),
"context": ("Why Data Teams Use dbt", [
 "Most reports start as one long SQL query someone wrote in a hurry. Then a second query depends on the first, someone copies a piece into a spreadsheet, and soon nobody knows which step does what, or what breaks when the source data changes. When it breaks, it often breaks silently: the report still appears, just with wrong numbers.",
 "<strong>dbt</strong> (data build tool) applies software engineering habits to SQL. Each step is a <strong>model</strong>, a SELECT statement in its own file. dbt works out the order to build them from the <code>ref()</code> links between them, runs <strong>tests</strong> on the results, and stops anything downstream when a test fails. dbt Core is free and works with DuckDB, BigQuery, Snowflake, Redshift, Databricks and more.",
]),
"scenario": ("Boda Express's Wrong Number", [
 "Boda Express runs motorbike deliveries across Kampala for shops and pharmacies. The rider app drops each day's deliveries into a file at 05:30, and at 6 AM a set of SQL queries produces the daily report the operations manager reads to the team.",
 "Last week the app team added a new status, <em>returned</em>, and a network problem made the app resend some deliveries. The report still ran. It showed more deliveries than happened and a delivery rate that looked better than it was. Operations manager Sarah Nakimuli praised the riders for a record day in front of the whole company, then found out it wasn't one.",
 "Sarah's request: <em>\"I'd rather have no report than a wrong one. If the data is broken, late or changed, the report should stop and tell us why. And when riders correct a delivery later, the report must pick up the correction.\"</em>",
]),
"mission": ("Models, Tests, and a Report You Can Trust", "Build Boda Express's pipeline as dbt models (staging, fact table, daily report), add tests for keys, statuses and relationships, load a second day's data that breaks two tests and fix both causes properly, apply a late correction through an incremental model, then generate documentation with a lineage graph and check the source data is fresh."),
"decide": [
 "What should happen to the report when the input data breaks a rule?",
 "Is a new status value an error in the data, or a change the report must handle?",
 "When the same delivery arrives twice, which copy wins?",
 "Why rebuild only what's new, and what's the risk of doing so?",
],
"services": ("dbt Building Blocks", [
 "<strong>Source</strong>: raw data dbt reads but doesn't create, declared in <code>sources.yml</code> (here, CSV files the app drops in <code>data/</code>).",
 "<strong>Model</strong>: one <code>.sql</code> file containing a SELECT; dbt turns it into a view or table. <code>ref('model')</code> links models and sets the build order.",
 "<strong>Staging, fact and mart models</strong>: a common layering: clean the source (staging), combine it into one row per event (fact), shape it for people (report).",
 "<strong>Data tests</strong>: rules such as unique, not_null, accepted_values and relationships, declared in YAML; each is a query that must return no rows.",
 "<strong>Incremental model</strong>: a table that, after its first build, only processes new rows, and replaces rows with a matching <code>unique_key</code>.",
 "<strong>Source freshness</strong>: compares the newest <code>loaded_at</code> time with now, and warns or errors if the data is late.",
], "In the cloud, the same project runs against BigQuery, Snowflake, Redshift, Databricks or Microsoft Fabric by changing <code>profiles.yml</code>. The warehouse then charges for storage and queries."),
"glossary": [
 "<strong>DAG (lineage graph)</strong>: the diagram of which models depend on which, from sources to reports",
 "<strong>Materialisation</strong>: how dbt builds a model: as a view, a table or an incremental table",
 "<strong>dbt build</strong>: builds models and runs their tests in dependency order, skipping anything downstream of a failure",
 "<strong>QUALIFY</strong>: a SQL clause that filters on window functions, handy for keeping one row per key",
 "<strong>Full refresh</strong>: rebuilding an incremental model from scratch",
 "<strong>Schema change</strong>: the source data changing shape or meaning, such as a new status value",
 "<strong>SLA</strong>: an agreed deadline, such as the report being ready by 6 AM",
],
"architecture": """ data/deliveries.csv  data/riders.csv          (sources: dropped by the rider app at 05:30)
        │                  │
 stg_deliveries (view) stg_riders (view)        staging: types, status text, one row per delivery
   tests: unique, not_null, accepted_values, relationships
        └────────┬─────────┘
          fct_deliveries (incremental, unique_key = delivery_id, on_time flag)
                 │
          daily_report (table): deliveries, delivered, failed, returned, on-time % per zone per day
 dbt build: models + tests in order; a failed test SKIPS everything downstream
 dbt source freshness: warn after 12 h, error after 24 h""",
"before_build": ("Fail Loudly or Carry On?", """<table>
<thead><tr><th></th><th>Queries run regardless</th><th>dbt build with tests</th></tr></thead>
<tbody>
<tr><td>A new status value appears</td><td>Counted wrongly or dropped, silently</td><td>Test fails, report not rebuilt, team told why</td></tr>
<tr><td>Rows sent twice</td><td>Totals inflated</td><td>Unique test fails before the report is touched</td></tr>
<tr><td>Data is late</td><td>Yesterday's numbers presented as today's</td><td>Freshness check errors</td></tr>
<tr><td>Who notices</td><td>The manager, in public</td><td>The data team, before 6 AM</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> a stale report everyone knows is stale is safe. A wrong report nobody suspects is not.</p></div>""",
 "Explain to Sarah, without jargon, why the report showed a record day that wasn't, and what will happen instead next time."),
"blocks": [
{"title": "Build the Pipeline for Day One", "short": "Build",
 "why": "Start with the first day's file in place and let dbt build all four models. Read each <code>.sql</code> file first: notice they're ordinary SELECT statements, linked by <code>ref()</code> and <code>source()</code>.",
 "do": """<ol>
<li>Read the models and the source definition:</li>
</ol>
<pre>cat models/sources.yml models/staging/stg_deliveries.sql models/marts/fct_deliveries.sql</pre>
<ol start="2">
<li>"Land" day one's file where the app would put it, build, and look at the report:</li>
</ol>
<pre>cp data/deliveries_day1.csv data/deliveries.csv
dbt build
dbt show --select daily_report</pre>""",
 "expected": "<pre>1 of 4 OK created sql view model main.stg_deliveries ......... [OK in 0.09s]\n2 of 4 OK created sql view model main.stg_riders ............. [OK in 0.09s]\n3 of 4 OK created sql incremental model main.fct_deliveries .. [OK in 0.07s]\n4 of 4 OK created sql table model main.daily_report .......... [OK in 0.04s]\nDone. PASS=4 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=4\n| delivery_date | zone     | deliveries | delivered | failed | ... |\n|    2026-12-07 | Central  |         15 |        12 |      2 | ... |\n|    2026-12-07 | Makindye |         65 |        55 |      3 | ... |\n|    2026-12-07 | Nakawa   |         40 |        32 |      6 | ... |</pre>",
 "check": "<code>dbt build</code> reports <code>PASS=4</code> and the report shows 120 deliveries on 7 December across three zones.",
 "evidence": [("doc", "Block 1 - The models", "In one sentence each, what does each of the four models do? How did dbt know to build stg_deliveries before fct_deliveries?")]},
{"title": "Write the Tests", "short": "Tests",
 "why": "Tests turn Sarah's assumptions into rules dbt checks on every run: each delivery appears once, has a known status and belongs to a real rider. They're written in YAML next to the models, and each one becomes a query that must return no rows.",
 "do": """<ol>
<li>Create <code>models/schema.yml</code>:</li>
</ol>
<pre>cat &gt; models/schema.yml &lt;&lt;'EOF'
""" + SCHEMA + """
EOF</pre>
<ol start="2">
<li>Build again; tests now run between the models:</li>
</ol>
<pre>dbt build</pre>""",
 "expected": "<pre>3 of 11 PASS not_null_stg_riders_rider_id ..................... [PASS in 0.09s]\n5 of 11 PASS accepted_values_stg_deliveries_status__delivered__failed__in_transit [PASS in 0.07s]\n9 of 11 PASS unique_stg_deliveries_delivery_id ................ [PASS in 0.03s]\n…\nDone. PASS=11 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=11</pre>",
 "check": "<code>PASS=11</code>: four models and seven tests, and the tests run <em>before</em> <code>fct_deliveries</code> is built.",
 "evidence": [("doc", "Block 2 - Your rules", "Explain each test in plain words, and say which of Sarah's problems it guards against.")]},
{"title": "Day Two Arrives (and Breaks Two Tests)", "short": "Day two",
 "why": "Now the real world: day two's file includes the app's new status and the resent deliveries. With tests in place, watch what dbt does with the report. This is the deliberate debug moment.",
 "do": """<ol>
<li>Append day two (without its header line) and build:</li>
</ol>
<pre>tail -n +2 data/deliveries_day2.csv &gt;&gt; data/deliveries.csv
dbt build</pre>""",
 "expected": "<pre>5 of 11 FAIL 1 accepted_values_stg_deliveries_status__delivered__failed__in_transit [FAIL 1]\n9 of 11 FAIL 6 unique_stg_deliveries_delivery_id ................ [FAIL 6]\n10 of 11 SKIP relation main.fct_deliveries ...................... [SKIP]\n11 of 11 SKIP relation main.daily_report ........................ [SKIP]\nDone. PASS=7 WARN=0 ERROR=2 SKIP=2 NO-OP=0 REUSED=0 TOTAL=11</pre>",
 "check": "Two tests fail, and <code>fct_deliveries</code> and <code>daily_report</code> are <strong>skipped</strong>: yesterday's correct report is left in place rather than replaced by a wrong one. Investigate and fix below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: look at the rows, then fix the causes</strong>
<pre>dbt show --inline "select status, count(*) as n from {{ ref('stg_deliveries') }} group by status order by n desc"
dbt show --inline "select delivery_id, status, loaded_at from {{ ref('stg_deliveries') }} qualify count(*) over (partition by delivery_id) &gt; 1 order by delivery_id, loaded_at" --limit 4</pre>
<p>Two different problems need two different fixes:</p>
<ol>
<li><strong><code>returned</code> is a real new status</strong>, not bad data. Accept it in <code>models/schema.yml</code> (add <code>'returned'</code> to the list), and give it its own column in the report by adding this line after the <code>failed</code> line in <code>models/marts/daily_report.sql</code>:
<pre>    count(*) filter (where status = 'returned') as returned,</pre></li>
<li><strong>Resent deliveries are duplicates</strong>: same <code>delivery_id</code>, loaded at 05:41 instead of 05:30. Keep only the most recently loaded copy by adding these two lines at the end of <code>models/staging/stg_deliveries.sql</code>:
<pre>-- The rider app sometimes resends a delivery: keep the most recently loaded copy.
qualify row_number() over (partition by delivery_id order by loaded_at desc) = 1</pre></li>
</ol>
<pre>dbt build
dbt show --select daily_report</pre>
<p>You should see <code>PASS=11</code> and a <code>returned</code> column, with 130 deliveries on 8 December.</p></div>""",
 "evidence": [("doc", "Block 3 - Two failures, two fixes", "Why was one failure fixed by changing the test and the other by changing the model? What would have happened without the tests?"), ("shot", "block-3", "the failed build with the two SKIP lines")]},
{"title": "Apply a Late Correction Incrementally", "short": "Incremental",
 "why": "<code>fct_deliveries</code> is incremental: after the first build it only processes rows loaded since its last run, and a row whose <code>delivery_id</code> already exists replaces the old one. That's how a rider's late correction updates yesterday's numbers without rebuilding everything.",
 "do": """<ol>
<li>Delivery D00002 was marked <code>in_transit</code> on day one. At 07:10 the rider confirms it was delivered. Look at it, apply the correction file, rebuild and look again:</li>
</ol>
<pre>dbt show --inline "select delivery_id, status, on_time, loaded_at from {{ ref('fct_deliveries') }} where delivery_id = 'D00002'"
tail -n +2 data/deliveries_correction.csv &gt;&gt; data/deliveries.csv
dbt build
dbt show --inline "select delivery_id, status, on_time, loaded_at from {{ ref('fct_deliveries') }} where delivery_id = 'D00002'"
dbt show --inline "select count(*) as rows, count(distinct delivery_id) as ids from {{ ref('fct_deliveries') }}"</pre>""",
 "expected": "<pre>| delivery_id | status     | on_time | loaded_at           |\n| D00002      | in_transit | False   | 2026-12-08 05:30:00 |\n…\n| D00002      | delivered  | True    | 2026-12-09 07:10:00 |\n| rows | ids |\n|  250 | 250 |</pre>",
 "check": "D00002 is now <code>delivered</code>, the table still has 250 rows with 250 unique IDs, and the 7 December Makindye row now shows 56 delivered instead of 55.",
 "extra": """<div class="info-card"><p>💡 <strong>The risk of incremental models.</strong> They only look at new rows, so a mistake that got <em>into</em> the table stays there even after you fix the model. If the duplicates had reached <code>fct_deliveries</code> before your tests existed, you'd need <code>dbt build --full-refresh</code> to rebuild it from scratch. Tests on the staging model are what keep bad rows out in the first place.</p></div>""",
 "manager": "Sarah asks why not rebuild everything every morning. At Boda Express's size you could. At a million deliveries a day, processing only new rows is the difference between a pipeline that finishes at 05:45 and one that's still running at 06:30.",
 "evidence": [("doc", "Block 4 - How the correction flowed", "Trace the correction from the CSV file to the report. Which setting made it replace the old row instead of adding a new one?")]},
{"title": "Document It and See the Lineage", "short": "Docs",
 "why": "When Sarah asks \"where does this number come from?\", the answer shouldn't depend on one person's memory. dbt generates a documentation site from your project, with every model, column, test and description, and a lineage graph from the CSV files to the report.",
 "do": """<ol>
<li>Generate and open the documentation (press Ctrl+C to stop the server afterwards):</li>
</ol>
<pre>dbt docs generate
dbt docs serve --port 8080</pre>
<ol start="2">
<li>Open <code>http://localhost:8080</code> (in a Codespace, open the forwarded port). Click <code>daily_report</code>, then the lineage button at the bottom right to see the graph. Then list everything upstream of the report from the terminal:</li>
</ol>
<pre>dbt ls --select +daily_report --resource-type model source</pre>""",
 "expected": "<pre>Catalog written to …/target/catalog.json\nServing docs at 8080\n\nboda_express.marts.daily_report\nboda_express.marts.fct_deliveries\nboda_express.staging.stg_deliveries\nboda_express.staging.stg_riders\nsource:boda_express.raw.deliveries\nsource:boda_express.raw.riders</pre>",
 "check": "The docs site shows the lineage graph from the two sources, through the staging models and the fact table, to <code>daily_report</code>.",
 "evidence": [("shot", "block-5", "the lineage graph in dbt docs")]},
{"title": "Check Freshness and Plan the 6 AM Run", "short": "Freshness",
 "why": "Tests catch wrong data; freshness catches <em>missing</em> data. If the 05:30 file never arrives, every test still passes on yesterday's rows and the report quietly shows old numbers. <code>sources.yml</code> says the deliveries should be less than 12 hours old (warning) and never more than 24 (error).",
 "do": """<ol>
<li>Check the source's freshness:</li>
</ol>
<pre>dbt source freshness</pre>
<ol start="2">
<li>Write the command the scheduler runs at 06:00: check freshness first, and only build if it passes:</li>
</ol>
<pre>cat &gt; run_6am.sh &lt;&lt;'EOF'
#!/usr/bin/env bash
# Boda Express 6 AM report. Stops (and exits non-zero for the alert) if data is late or a test fails.
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
dbt source freshness
dbt build
EOF
chmod +x run_6am.sh &amp;&amp; ./run_6am.sh; echo "exit code: $?"</pre>""",
 "expected": "<pre>1 of 1 START freshness of raw.deliveries ...................... [RUN]\n1 of 1 ERROR STALE freshness of raw.deliveries ................ [ERROR STALE in 0.02s]\nexit code: 1</pre>",
 "check": "Freshness reports <code>ERROR STALE</code> and the script stops before building, with a non-zero exit code a scheduler can alert on.",
 "extra": """<div class="info-card"><p>💡 The sample data was loaded on 8–9 December 2026, so unless you run this within a day of that, it's stale, which is exactly what a missed 05:30 delivery would look like. To see it pass, append a row with today's <code>loaded_at</code> time, or remove the freshness line from the script temporarily.</p></div>""",
 "evidence": [("doc", "Block 6 - The 6 AM plan", "Describe what happens at 06:00 in each case: fresh good data, fresh bad data, and no new data. Who should be alerted, and how?")]},
],
"cost": {
 "rows": [("dbt Core and dbt-duckdb", "Open source, runs locally", "$0.00"), ("DuckDB", "Open source, runs locally", "$0.00"), ("GitHub Codespace (optional)", "About 1.5 hours", "$0.00 within the free allowance")],
 "note": "The whole pipeline runs free on one small machine. Moving it to a cloud warehouse changes only <code>profiles.yml</code>; the warehouse then charges for storage and compute, and incremental models are what keep that bill small as data grows. A hosted scheduler such as dbt Cloud, GitHub Actions or a cloud scheduler is the usual way to run it at 06:00.",
 "prompt": "Estimate the cost of one wrong report (a wrong decision, a public correction, lost trust) and compare it with the time it takes to maintain the tests."},
"debrief": [
 "Why did dbt skip the report instead of building it with a warning?",
 "How did you decide that 'returned' needed the test changed, but duplicates needed the model changed?",
 "What can go wrong with incremental models, and what protects against it?",
 "What does a freshness check catch that tests can't?",
],
"brief": "Explain to Sarah, in four or five sentences, how the report is now built, what stops a wrong number reaching her, how late corrections are handled, and what happens when the data doesn't arrive.",
"arch_so_far": """ sources: data/deliveries.csv, data/riders.csv (freshness: warn 12 h, error 24 h)
 staging: stg_deliveries (types, lowercase status, latest copy per delivery_id), stg_riders
 tests: unique, not_null, accepted_values (incl. returned), relationships to stg_riders
 fct_deliveries: incremental, unique_key delivery_id, on_time flag → 250 rows
 daily_report: per day and zone, with a returned column
 run_6am.sh: dbt source freshness &amp;&amp; dbt build""",
"learned": "You learned how dbt organises SQL into sources and models with a dependency graph, how to declare data tests and why a failing test should stop downstream models, how to tell a schema change from bad data, how to deduplicate with QUALIFY, how incremental models apply corrections with a unique key, and how documentation, lineage and freshness checks make a pipeline trustworthy.",
"write_before": ("Your Consultant Summary", "Summarise for Sarah what you built, what happened when day two broke the rules, how corrections and late data are handled, and what she'll see on a bad morning.", "the tests cover the rules you know today; when the app team changes the data again, the tests and the report must be updated together, so they should tell the data team before releasing changes."),
"stretch": ("Add a Business Rule Test", "<p>Sarah says a delivery can't be marked delivered before it was promised minus 2 hours (that would mean a clock error in the app). Write a <em>singular test</em>: a file <code>tests/delivered_too_early.sql</code> containing a SELECT that returns the offending rows from <code>fct_deliveries</code>. Run <code>dbt test --select delivered_too_early</code>. Then set it to warn instead of fail by adding <code>{{ config(severity='warn') }}</code> at the top, and explain when a warning is the better choice.</p>"),
"cleanup": (["Leave the virtual environment: <code>deactivate</code>", "Delete the folder if you're finished: <code>rm -rf ~/boda</code>", "If you used a Codespace, stop it"], "Nothing to check: no cloud resources were created.", "Keep the project: it's a complete, tested dbt example for your portfolio."),
"next": ("DevOps Lab 1: The Deploy Only One Person Knows How to Do", "A small agency's website is deployed by one developer copying files by hand. You'll build a GitHub Actions pipeline that tests every change and deploys automatically, then protect the main branch.", "devops-lab-1.html", "Continue to DevOps Lab 1 →"),
}
