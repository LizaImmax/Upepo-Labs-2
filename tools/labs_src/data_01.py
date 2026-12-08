BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/data/dawa-sales"
CHECKS_SQL = """SELECT 'duplicate receipts' AS check_name, count(*) - count(DISTINCT branch || receipt) AS failures FROM sales_clean
UNION ALL SELECT 'missing dates', count(*) FILTER (WHERE sale_date IS NULL) FROM sales_clean
UNION ALL SELECT 'dates outside 2-22 Nov', count(*) FILTER (WHERE sale_date NOT BETWEEN DATE '2026-11-02' AND DATE '2026-11-22') FROM sales_clean
UNION ALL SELECT 'quantity and amount signs differ', count(*) FILTER (WHERE sign(qty) &lt;&gt; sign(amount_kes)) FROM sales_clean
UNION ALL SELECT 'zero quantity', count(*) FILTER (WHERE qty = 0) FROM sales_clean;"""
LAB = {
"provider": "data", "num": 1,
"title": "The Sales Numbers Nobody Trusts",
"description": "A free scenario-based data engineering lab: load three branches' messy sales exports into DuckDB, fix text amounts and mixed date formats, combine them into one table, find duplicated receipts by reconciling totals, and build quality checks you can rerun every week.",
"eyebrow": "Free • Data Engineering • SQL &amp; Data Quality",
"hero": "A pharmacy chain's three branches each send a spreadsheet every week, and no two agree with head office. Combine them with SQL, find out exactly why the numbers differ, and build checks that catch the next problem before the owner does.",
"maps_to": "Microsoft Azure Data Fundamentals (DP-900) and Google Cloud Associate Data Practitioner: data types, data cleaning, SQL aggregation and data quality",
"time": "60–75 Minutes", "cost_meta": "Free: DuckDB on your own computer or a GitHub Codespace", "level": "Foundational",
"builds_on": "Nothing: this is the first Data lab. If you know a little SQL (SELECT, WHERE, GROUP BY) it will feel familiar; if not, every query is explained.",
"prep": [
 "A terminal on macOS, Linux, WSL or a free GitHub Codespace",
 "The DuckDB command-line tool (installed below; about 50 MB)",
 "💰 Cost: <strong>free</strong>. DuckDB is open source and runs entirely on your machine",
 "About 1 hour 15 minutes",
],
"before_start": ("Install DuckDB and Download the Exports", """<pre>curl https://install.duckdb.org | sh
export PATH="$HOME/.duckdb/cli/latest:$PATH"
duckdb --version
mkdir -p ~/dawa &amp;&amp; cd ~/dawa
for f in nakuru eldoret thika reported_totals; do curl -fsSLO """ + BASE + """/$f.csv; done
ls -l</pre>
<div class="info-card"><p>💡 On macOS you can use <code>brew install duckdb</code>; on Windows, <code>winget install DuckDB.cli</code>. Add the <code>export PATH=…</code> line to your <code>~/.bashrc</code> to keep it. The data is synthetic.</p></div>"""),
"context": ("Why Combining Spreadsheets Is Hard", [
 "Most small and medium businesses run on spreadsheets exported from different systems. Each branch or department has its own column names, date formats and habits, so totals that should match rarely do, and everyone loses trust in the numbers. Turning those files into one reliable table is a core job of <strong>data engineering</strong>.",
 "<strong>DuckDB</strong> is a free database that runs inside a single program, with no server to set up. It reads CSV, Excel and Parquet files directly with SQL and handles millions of rows on a laptop, which makes it ideal for this work. The habits you'll practise, checking types, reconciling totals and writing repeatable checks, apply to any database or cloud warehouse.",
]),
"scenario": ("Dawa Plus and the Monday Argument", [
 "Dawa Plus runs three pharmacies, in Nakuru, Eldoret and Thika. Every Monday each branch manager emails a CSV export of the last week's sales, plus a total they report themselves.",
 "The owner, Peter Kariuki, adds them up in a spreadsheet, and every Monday his totals differ from the branches'. Last month he nearly accused the Eldoret manager of hiding money; it turned out to be a copy-and-paste mistake. Nobody trusts the numbers, and decisions about restocking insulin and masks are made on gut feeling.",
 "Peter's request: <em>\"Give me one set of numbers for all three branches that I can trust. If a branch's total doesn't match, I want to know exactly why, not just that it's wrong.\"</em>",
]),
"mission": ("One Table, Explained Differences, Repeatable Checks", "Inspect the three exports, fix the amount column that stops DuckDB adding Eldoret's sales, combine all branches into one table with proper dates and numbers, reconcile your totals against what each branch reported and explain both differences, write quality checks and prove they catch bad data, and produce a weekly report from one repeatable script."),
"decide": [
 "Why can't a database add up \"KES 1,200\"?",
 "How do you combine files whose columns have different names and formats?",
 "When totals don't match, how do you find the exact rows responsible?",
 "What should be checked automatically every week?",
],
"services": ("Tools and Ideas", [
 "<strong>DuckDB</strong>: an open-source analytical database that queries files directly with SQL.",
 "<strong>Data types</strong>: whether a column holds text (VARCHAR), whole numbers (INTEGER), exact money values (DECIMAL) or dates (DATE).",
 "<strong>Casting and parsing</strong>: converting text into the right type, for example <code>strptime</code> to read dates in a given format.",
 "<strong>UNION ALL</strong>: stacks the rows of several queries into one result, once their columns line up.",
 "<strong>Reconciliation</strong>: comparing your totals with an independent source and explaining every difference.",
 "<strong>Data quality checks</strong>: queries that count rows breaking a rule; a healthy table returns zeros.",
], "The same SQL runs, with small changes, in cloud warehouses such as Google BigQuery, Amazon Redshift, Azure Synapse and Snowflake. They're built for much bigger data and shared access, and they charge for storage and queries."),
"glossary": [
 "<strong>CSV</strong>: a plain-text table with values separated by commas (or, in Thika's case, semicolons)",
 "<strong>Schema</strong>: the list of columns in a table and their types",
 "<strong>Type inference</strong>: the database guessing each column's type from its contents",
 "<strong>Primary key</strong>: a value that uniquely identifies a row, such as a receipt number",
 "<strong>Duplicate</strong>: the same real-world event recorded more than once",
 "<strong>Normalisation (of text)</strong>: making equivalent values identical, for example removing extra spaces and capitals",
 "<strong>Gross and net sales</strong>: sales before and after refunds are subtracted",
],
"architecture": """ nakuru.csv   (receipt, date YYYY-MM-DD, product, qty, amount)
 eldoret.csv  (Receipt No, Date DD/MM/YYYY, Item, Quantity, "KES 1,200")
 thika.csv    (receipt; sale_date "2 Nov 2026"; product_name; units; 450.00)   ; separated
      │  read_csv(all_varchar) → rename, strptime dates, strip "KES" and commas, cast
      ▼
 DuckDB file dawa.duckdb
   ├─ sales        498 rows, one schema for all branches
   ├─ sales_clean  492 rows: one row per receipt, product names normalised (59 → 12)
   ├─ checks.sql   5 rules, each must return 0
   └─ reconciliation with reported_totals.csv → weekly_sales.csv for Peter""",
"before_build": ("Spreadsheet, Script, or Database?", """<table>
<thead><tr><th></th><th>Copy and paste in a spreadsheet</th><th>Python script</th><th>SQL in DuckDB</th></tr></thead>
<tbody>
<tr><td>Repeatable every Monday</td><td>No (manual each time)</td><td>Yes</td><td>Yes</td></tr>
<tr><td>Easy to see each transformation</td><td>Hidden in cells</td><td>Yes, for programmers</td><td>Yes, readable SQL</td></tr>
<tr><td>Handles millions of rows</td><td>No</td><td>Yes</td><td>Yes</td></tr>
<tr><td>Skills transfer to cloud warehouses</td><td>Little</td><td>Some</td><td>Directly</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> the problem isn't adding up; it's making three different files mean the same thing, the same way, every week.</p></div>""",
 "Explain to Peter, without jargon, why adding the three spreadsheets together gives the wrong answer."),
"blocks": [
{"title": "Inspect the Three Exports", "short": "Inspect",
 "why": "Never trust a file until you've looked at it. Compare the headers, separators and formats, then ask DuckDB what type it thinks each column is.",
 "do": """<ol>
<li>Look at the first lines of each file:</li>
</ol>
<pre>head -3 nakuru.csv eldoret.csv thika.csv</pre>
<ol start="2">
<li>Ask DuckDB how it reads each one:</li>
</ol>
<pre>duckdb -c "DESCRIBE SELECT * FROM 'nakuru.csv'"
duckdb -c "DESCRIBE SELECT * FROM 'eldoret.csv'"
duckdb -c "DESCRIBE SELECT * FROM 'thika.csv'"</pre>""",
 "expected": "<pre>┌─────────────┬─────────────┐\n│ column_name │ column_type │\n│ Receipt No  │ VARCHAR     │\n│ Date        │ DATE        │\n│ Item        │ VARCHAR     │\n│ Quantity    │ BIGINT      │\n│ Total (KES) │ VARCHAR     │   ← text, not a number\n…\n│ sale_date   │ VARCHAR     │   ← Thika's dates are text</pre>",
 "check": "You can name at least three differences between the files, and see that Eldoret's total and Thika's date are read as text (VARCHAR).",
 "evidence": [("doc", "Block 1 - Three formats", "List every difference you found between the three files (names, separators, dates, amounts).")]},
{"title": "Add Up the Sales (and Fix the Text Amounts)", "short": "Totals",
 "why": "Peter's first question is the total per branch. Try the obvious query. DuckDB refuses, and the error tells you exactly why. This is the deliberate debug moment.",
 "do": """<ol>
<li>Start DuckDB with a database file, so your tables are saved, and paste the query:</li>
</ol>
<pre>duckdb dawa.duckdb</pre>
<pre>SELECT 'Nakuru' AS branch, sum(amount) AS total FROM 'nakuru.csv'
UNION ALL SELECT 'Eldoret', sum("Total (KES)") FROM 'eldoret.csv'
UNION ALL SELECT 'Thika', sum(amount_kes) FROM 'thika.csv';</pre>""",
 "expected": "<pre>Binder Error: No function matches the given name and argument types 'sum(VARCHAR)'. You might need to add explicit type casts.</pre>",
 "check": "DuckDB refuses with <code>sum(VARCHAR)</code>. Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: text that looks like a number</strong>
<p><code>"KES 1,200"</code> and <code>"-KES 350"</code> are text: they contain letters, a space and a comma. You can't add text. Remove every character that isn't a digit, a dot or a minus sign, then cast the result to <code>DECIMAL</code> (exact, so money never gets rounding errors):</p>
<pre>SELECT 'Nakuru' AS branch, sum(amount) AS total FROM 'nakuru.csv'
UNION ALL SELECT 'Eldoret', sum(CAST(regexp_replace("Total (KES)", '[^0-9.-]', '', 'g') AS DECIMAL(12,2))) FROM 'eldoret.csv'
UNION ALL SELECT 'Thika', sum(amount_kes) FROM 'thika.csv';</pre>
<p>You should get Nakuru 188040, Eldoret 134720, Thika 193050. Keep DuckDB open for the next blocks (or reopen it with <code>duckdb dawa.duckdb</code>; type <code>.quit</code> to leave).</p></div>""",
 "evidence": [("doc", "Block 2 - The type error", "What did the error mean, and why is DECIMAL the right type for money rather than a floating-point number?")]},
{"title": "Combine the Branches Into One Table", "short": "Combine",
 "why": "Rather than fixing each query separately, make one table with one schema: the same column names, a real DATE type and DECIMAL amounts for every branch. Reading every column as text first (<code>all_varchar</code>) means nothing is guessed: you convert each one deliberately.",
 "do": """<ol>
<li>Create the combined table:</li>
</ol>
<pre>CREATE OR REPLACE TABLE sales AS
SELECT 'Nakuru' AS branch, receipt, CAST(date AS DATE) AS sale_date, product,
       CAST(qty AS INTEGER) AS qty, CAST(amount AS DECIMAL(12,2)) AS amount_kes
FROM read_csv('nakuru.csv', all_varchar = true)
UNION ALL
SELECT 'Eldoret', "Receipt No", strptime("Date", '%d/%m/%Y')::DATE, "Item",
       CAST("Quantity" AS INTEGER), CAST(regexp_replace("Total (KES)", '[^0-9.-]', '', 'g') AS DECIMAL(12,2))
FROM read_csv('eldoret.csv', all_varchar = true)
UNION ALL
SELECT 'Thika', receipt, strptime(sale_date, '%d %b %Y')::DATE, product_name,
       CAST(units AS INTEGER), CAST(amount_kes AS DECIMAL(12,2))
FROM read_csv('thika.csv', all_varchar = true);</pre>
<ol start="2">
<li>Check that every branch's dates and totals look right:</li>
</ol>
<pre>SELECT branch, count(*) AS rows, min(sale_date) AS first_day, max(sale_date) AS last_day, sum(amount_kes) AS total
FROM sales GROUP BY branch ORDER BY branch;</pre>""",
 "expected": "<pre>┌─────────┬───────┬────────────┬────────────┬───────────┐\n│ branch  │ rows  │ first_day  │  last_day  │   total   │\n├─────────┼───────┼────────────┼────────────┼───────────┤\n│ Eldoret │   160 │ 2026-11-02 │ 2026-11-22 │ 134720.00 │\n│ Nakuru  │   174 │ 2026-11-02 │ 2026-11-22 │ 188040.00 │\n│ Thika   │   164 │ 2026-11-02 │ 2026-11-22 │ 193050.00 │\n└─────────┴───────┴────────────┴────────────┴───────────┘</pre>",
 "check": "The table has 498 rows, and every branch's dates run from 2 to 22 November.",
 "extra": """<div class="info-card"><p>💡 Why check the date range? If Eldoret's <code>02/11/2026</code> had been read as month/day, it would become 11 February, and the first and last days would give it away immediately.</p></div>""",
 "evidence": [("shot", "block-3", "the branch summary with rows, dates and totals")]},
{"title": "Reconcile, Find the Duplicates, Clean the Names", "short": "Reconcile",
 "why": "Now compare your totals with what each branch reported. Every difference has a reason, and your job is to find it. Receipt numbers are the key: each sale should appear exactly once.",
 "do": """<ol>
<li>Compare with the reported totals:</li>
</ol>
<pre>SELECT branch, r.reported_total_kes AS reported, s.total AS ours, s.total - r.reported_total_kes AS difference
FROM 'reported_totals.csv' AS r
JOIN (SELECT branch, sum(amount_kes) AS total FROM sales GROUP BY branch) AS s USING (branch)
ORDER BY branch;</pre>
<ol start="2">
<li>Eldoret is KES 5,160 too high. Look for receipts that appear more than once, and count the different spellings of product names:</li>
</ol>
<pre>SELECT sale_date, count(*) AS rows, count(DISTINCT receipt) AS receipts
FROM sales WHERE branch = 'Eldoret'
GROUP BY sale_date HAVING count(*) &gt; count(DISTINCT receipt);
SELECT count(DISTINCT product) AS spellings FROM sales;</pre>
<ol start="3">
<li>Build the clean table: one row per receipt, product names trimmed, lowercased and with single spaces. Then reconcile again using <code>sales_clean</code>:</li>
</ol>
<pre>CREATE OR REPLACE TABLE sales_clean AS
SELECT DISTINCT ON (branch, receipt)
       branch, receipt, sale_date,
       regexp_replace(lower(trim(product)), '\\s+', ' ', 'g') AS product,
       qty, amount_kes
FROM sales ORDER BY branch, receipt;
SELECT count(*) AS rows, count(DISTINCT product) AS products FROM sales_clean;</pre>""",
 "expected": "<pre>│ Eldoret │   129560 │ 134720.00 │    5160.00 │\n│ Nakuru  │   188040 │ 188040.00 │       0.00 │\n│ Thika   │   193480 │ 193050.00 │    -430.00 │\n\n│ 2026-11-13 │ 12 │ 6 │      ← 13 November was exported twice\n│ spellings: 59 │\n│ rows: 492 │ products: 12 │</pre>",
 "check": "After cleaning, <code>sales_clean</code> has 492 rows and 12 products. Re-running the reconciliation on it shows Eldoret's difference at 0.00; Thika is still −430.",
 "manager": "Peter asks about Thika's KES 430. Run <code>SELECT sum(amount_kes) FROM sales_clean WHERE branch = 'Thika' AND amount_kes &lt; 0;</code>: it's exactly Thika's refunds. Thika reports <em>gross</em> sales; the others report <em>net</em>. Nobody is hiding money; they're counting differently.",
 "evidence": [("doc", "Block 4 - Explaining the differences", "Explain each branch's difference in one sentence Peter would understand, and what each branch should change.")]},
{"title": "Write Quality Checks and Prove They Work", "short": "Checks",
 "why": "You fixed this week's problems. Checks catch next week's automatically. Each check counts rows that break a rule, so a healthy table returns all zeros. A check you've never seen fail might not work, so break the data on purpose.",
 "do": """<ol>
<li>Leave DuckDB (<code>.quit</code>), save the checks to a file and run them:</li>
</ol>
<pre>cat &gt; checks.sql &lt;&lt;'EOF'
""" + CHECKS_SQL + """
EOF
duckdb dawa.duckdb &lt; checks.sql</pre>
<ol start="2">
<li>Insert one bad row (a reused receipt number, a Christmas date, and a sale with a negative amount), run the checks, then remove it:</li>
</ol>
<pre>duckdb dawa.duckdb -c "INSERT INTO sales_clean VALUES ('Nakuru', 'NAK-00001', DATE '2026-12-25', 'ors sachet', 2, -60)"
duckdb dawa.duckdb &lt; checks.sql
duckdb dawa.duckdb -c "DELETE FROM sales_clean WHERE sale_date = DATE '2026-12-25'"</pre>""",
 "expected": "<pre>┌──────────────────────────────────┬──────────┐\n│            check_name            │ failures │\n├──────────────────────────────────┼──────────┤\n│ duplicate receipts               │        1 │\n│ missing dates                    │        0 │\n│ dates outside 2-22 Nov           │        1 │\n│ quantity and amount signs differ │        1 │\n│ zero quantity                    │        0 │\n└──────────────────────────────────┴──────────┘</pre>",
 "check": "The first run shows all zeros; with the bad row, three checks report 1 failure each.",
 "evidence": [("doc", "Block 5 - Your checks", "Which check would have caught Eldoret's duplicated day? Suggest one more check Dawa Plus should add, and write its SQL.")]},
{"title": "Produce Peter's Weekly Report", "short": "Report",
 "why": "The final output is what Peter reads: net sales per branch per week and the best-selling products, exported to a file he can open. Putting every step in one script means next Monday is a single command.",
 "do": """<ol>
<li>Export the weekly report and look at the top products:</li>
</ol>
<pre>duckdb dawa.duckdb -c "COPY (SELECT branch, date_trunc('week', sale_date)::DATE AS week_starting,
  count(*) FILTER (WHERE qty &gt; 0) AS sales, sum(amount_kes) AS net_sales_kes
  FROM sales_clean GROUP BY ALL ORDER BY ALL) TO 'weekly_sales.csv' (HEADER)"
head -4 weekly_sales.csv
duckdb dawa.duckdb -c "SELECT product, sum(qty) AS units, sum(amount_kes) AS sales_kes
  FROM sales_clean GROUP BY product ORDER BY sales_kes DESC LIMIT 3"</pre>
<ol start="2">
<li>Make it repeatable: copy your <code>CREATE OR REPLACE TABLE sales …</code> and <code>sales_clean …</code> statements from Blocks 3 and 4 into a file called <code>build.sql</code>, then rebuild everything from the raw files in one go:</li>
</ol>
<pre>rm dawa.duckdb
duckdb dawa.duckdb &lt; build.sql &amp;&amp; duckdb dawa.duckdb &lt; checks.sql</pre>""",
 "expected": "<pre>branch,week_starting,sales,net_sales_kes\nEldoret,2026-11-02,48,44070.00\nEldoret,2026-11-09,51,49930.00\nEldoret,2026-11-16,51,35560.00\n│ insulin pen        │ 103 │ 247200.00 │\n│ surgical masks x50 │ 108 │  54000.00 │\n│ coartem x24        │  77 │  46200.00 │</pre>",
 "check": "<code>weekly_sales.csv</code> has 9 rows (3 branches × 3 weeks), and rebuilding from <code>build.sql</code> gives all-zero checks.",
 "evidence": [("doc", "Block 6 - The report", "What does the weekly report tell Peter about his branches and stock? Name one decision it could change."), ("shot", "block-6", "weekly_sales.csv and the top products")]},
],
"cost": {
 "rows": [("DuckDB", "Open source, runs locally", "$0.00"), ("GitHub Codespace (optional)", "About 1 hour", "$0.00 within the free allowance")],
 "note": "DuckDB handles Dawa Plus's data, and far more, on any laptop at no cost. A cloud warehouse becomes worth paying for when many people need shared, always-on access or the data reaches hundreds of gigabytes. Peter's real saving is the hours every Monday spent arguing about whose number is right.",
 "prompt": "Estimate how many hours a month Dawa Plus spends reconciling sales by hand, and what restocking decisions improve when the numbers are trusted."},
"debrief": [
 "Why did you read every column as text first and convert it yourself?",
 "How did the receipt number let you tell duplicates from two customers buying the same thing?",
 "Thika's difference wasn't an error in the data. How did you prove that?",
 "Why insert bad data on purpose to test your checks?",
],
"brief": "Explain to Peter, in four or five sentences, what the true totals are, why each branch's figure differed, what checks now run every week, and what each branch manager should change.",
"arch_so_far": """ build.sql: read_csv(all_varchar) × 3 → sales (498) → sales_clean (492, one row per receipt, 12 products)
 checks.sql: 5 rules, all 0 on clean data; proven to fail on a bad row
 reconciliation: Nakuru 0, Eldoret 0 after removing 13 Nov duplicates, Thika −430 = refunds (reports gross)
 weekly_sales.csv: net sales per branch per week""",
"learned": "You learned how to inspect files and their inferred types, convert text amounts and dates in different formats, combine differently shaped files into one table, reconcile totals against an independent source, remove duplicates using a key, normalise text, write and test data quality checks, and turn the whole process into a repeatable script.",
"write_before": ("Your Consultant Summary", "Summarise for Peter what you built, the corrected totals, the explanation for each difference, and the checks that now protect the weekly numbers.", "the checks only catch the problems you thought of; a new kind of mistake in an export could still pass, so the reconciliation with each branch's own total should stay."),
"stretch": ("Ask DuckDB for a Data Profile", "<p>Run <code>SUMMARIZE sales_clean;</code> in DuckDB. It reports, for every column, the minimum, maximum, number of distinct values and percentage of nulls. Which line would have hinted at the product-name problem before you counted spellings? Then export the clean table to Parquet with <code>COPY sales_clean TO 'sales.parquet' (FORMAT parquet);</code> and compare its size with the CSV files.</p>"),
"cleanup": (["Delete the folder if you're finished: <code>rm -rf ~/dawa</code>", "Optional: remove DuckDB with <code>rm -rf ~/.duckdb</code>"], "Nothing to check: no cloud resources were created.", "Keep <code>build.sql</code> and <code>checks.sql</code>: they're the start of Data Lab 2."),
"next": ("Data Lab 2: The Morning Report That Breaks at 6 AM", "A logistics company's daily report breaks whenever the source data changes. You'll rebuild it with dbt Core: tested, documented models that rebuild only what changed and warn you when the data is late.", "data-lab-2.html", "Continue to Data Lab 2 →"),
}
