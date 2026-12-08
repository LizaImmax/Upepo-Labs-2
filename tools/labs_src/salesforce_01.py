BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/salesforce/sacco-members"

LAB = {
"provider": "salesforce", "num": 1,
"title": "The Sacco Running on Spreadsheets",
"description": "A free scenario-based Salesforce lab: move a savings co-operative's 900 members from Excel into a free Salesforce Developer Edition org with a custom object, typed fields, a data import (and its restricted-picklist failure), validation rules, list views, an app and a board report, then prove it with the Salesforce CLI.",
"eyebrow": "Free • Salesforce • Custom Objects, Validation &amp; Reports",
"hero": "Upendo Sacco keeps 900 members in one Excel file that four branch clerks email back and forth. Nobody trusts the totals, and the board meets on Friday. Build the member records in Salesforce, with rules that keep bad data out and a report the board can read.",
"maps_to": "Salesforce Certified Platform Administrator and Platform App Builder: custom objects and fields, data import, validation rules, list views, Lightning apps and reports",
"time": "75–90 Minutes", "cost_meta": "Free: Salesforce Developer Edition, no card needed", "level": "Foundational",
"builds_on": "Nothing: this is the first Salesforce lab. If you've done the Data labs, you'll recognise the problem: data typed by hand in several places never agrees.",
"prep": [
 "A free <a href=\"https://developer.salesforce.com/signup\" target=\"_blank\" rel=\"noopener\">Salesforce Developer Edition</a> org (sign-up takes about 5 minutes; you'll verify your email and set up multi-factor authentication)",
 "A computer with a modern browser (Chrome, Edge, Firefox or Safari)",
 "For the last block: <a href=\"https://nodejs.org\" target=\"_blank\" rel=\"noopener\">Node.js</a> 18 or newer, to install the Salesforce CLI",
 "💰 Cost: <strong>free</strong>. Developer Edition orgs are free for learning and never ask for a card",
 "About 1 hour 30 minutes",
],
"before_start": ("Get Your Org and the Spreadsheet", """<ol>
<li>Sign up for a <a href="https://developer.salesforce.com/signup" target="_blank" rel="noopener">Developer Edition org</a>. Your <strong>username</strong> must look like an email address but doesn't need to be a real inbox, for example <code>yourname@upendo-sacco.dev</code>. The verification email goes to your real email address.</li>
<li>Download the members file. It's synthetic: the names, phone numbers and IDs are invented.</li>
</ol>
<pre>mkdir -p ~/sacco &amp;&amp; cd ~/sacco
curl -fsSLO """ + BASE + """/members.csv
head -3 members.csv
wc -l members.csv</pre>
<div class="info-card"><p>💡 No terminal? Open <code>""" + BASE + """/members.csv</code> in your browser to download it. You'll only need a terminal again in Block 6.</p></div>"""),
"context": ("Why a CRM Beats a Shared Spreadsheet", [
 "A spreadsheet accepts anything in any cell. Salesforce stores records in <strong>objects</strong> (like database tables) with typed <strong>fields</strong>, so a date is always a date and a branch is always one of four branches. <strong>Validation rules</strong> stop bad data at the moment someone saves it, and <strong>reports</strong> read live data instead of last week's copy.",
 "Everything in this lab is built with clicks, not code. That's the core of the Salesforce Administrator role, and the same skills apply whether the org has 900 records or 9 million.",
]),
"scenario": ("Upendo Sacco's Four Versions of the Truth", [
 "Upendo Sacco is a savings and credit co-operative with branches in Nakuru, Nyeri, Kisumu and Thika. Members save every month and can borrow against their shares.",
 "Each branch clerk keeps a copy of <code>members.xlsx</code> and emails it to head office at the end of the month. The Nyeri clerk types the branch as \"Nyeri Branch\", Thika's as \"Thika Town\", and some phone numbers start with 0 while others start with +254. Last month the board was given three different counts of active members.",
 "Grace Wanjiku, the general manager, asks: <em>\"I want one place where member records live, rules that stop clerks typing rubbish, and a report I can open on Friday morning showing active members and monthly savings per branch.\"</em>",
]),
"mission": ("One Source of Truth for 900 Members", "Create a Member object with the right field types, import the spreadsheet (and fix the rows Salesforce rejects), add validation rules, build list views and a Sacco app for the clerks, create the board report, then prove the result with the Salesforce CLI."),
"decide": [
 "Which spreadsheet columns should become which field types, and why does it matter?",
 "Should Salesforce accept any branch name it's given, or only the four real branches?",
 "How do you stop a clerk saving a phone number in the wrong format?",
 "How does the board get the same numbers every time it asks?",
],
"services": ("Salesforce Features You'll Use", [
 "<strong>Custom object</strong>: a table you define, here <code>Member__c</code>. Custom names end in <code>__c</code>.",
 "<strong>Fields</strong>: typed columns: Text, Phone, Date, Currency, Picklist (a fixed list of values) and more.",
 "<strong>External ID</strong>: a unique field from another system (the Sacco's member number) that imports can match on.",
 "<strong>Data Import Wizard</strong>: imports up to 50,000 records from a CSV file, with no software to install.",
 "<strong>Validation rule</strong>: a formula that blocks a save when it's true, with your own error message.",
 "<strong>List views, Lightning apps and reports</strong>: how people find, use and summarise the records.",
 "<strong>Salesforce CLI</strong> (<code>sf</code>): a command-line tool for querying and managing orgs.",
], "Developer Edition is free for learning and includes everything in this lab. A production org for a real Sacco would need paid user licences."),
"glossary": [
 "<strong>Org</strong>: your own Salesforce environment, with its own data, users and setup",
 "<strong>Setup</strong>: the admin area, opened from the gear icon at the top right",
 "<strong>Object Manager</strong>: where you create and change objects and fields",
 "<strong>API name</strong>: the name code and imports use, such as <code>Branch__c</code>",
 "<strong>Restricted picklist</strong>: a picklist that refuses any value not in its list",
 "<strong>Upsert</strong>: insert new records and update existing ones, matched on a key",
 "<strong>SOQL</strong>: Salesforce Object Query Language, a SQL-like query language",
],
"architecture": """ members.csv (900 rows, 4 branches typed 6 ways)
        │  Data Import Wizard: upsert, matched on Member Number (External ID)
        ▼
 Member__c ─ Name (Full Name), Member_Number__c (External ID, unique), National_ID__c (unique),
             Phone__c, Branch__c (restricted picklist), Join_Date__c, Exit_Date__c,
             Monthly_Savings__c, Shares_Balance__c (currency, KES), Status__c (picklist)
   ├─ Validation rules: phone format · exit date needed when exited · savings ≥ KES 500
   ├─ List views: Nakuru dormant members · Phones to fix
   ├─ Lightning app: Upendo Sacco (Members tab)
   └─ Report: active members and monthly savings by branch → the board, every Friday
 Salesforce CLI (sf) → SOQL queries that prove the counts""",
"before_build": ("Restricted or Open Picklists?", """<table>
<thead><tr><th></th><th>Restricted picklist</th><th>Open picklist</th></tr></thead>
<tbody>
<tr><td>Accepts \"Nyeri Branch\" from an import</td><td>No: the row fails</td><td>Yes: a new value appears</td></tr>
<tr><td>Report grouped by branch</td><td>Always 4 groups</td><td>Grows with every spelling</td></tr>
<tr><td>Effort when importing</td><td>Clean the data first</td><td>None now, cleanup later</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> a failed import row is cheap and visible. A report with six versions of \"Nyeri\" is expensive and easy to miss.</p></div>""",
 "Explain to Grace, without jargon, why Salesforce rejecting 17 rows of her spreadsheet is a good thing."),
"blocks": [
{"title": "Set Up the Org and Create the Member Object", "short": "Object",
 "why": "Salesforce shows money in the org's currency and formats dates and phone numbers using your locale. Set both to Kenya first, then create the object that replaces the spreadsheet.",
 "do": """<ol>
<li>Log in to your org. Click the <strong>gear icon → Setup</strong>. In <strong>Quick Find</strong>, search <strong>Company Information</strong> → <strong>Edit</strong>. Set <strong>Locale</strong> and <strong>Currency Locale</strong> to <strong>English (Kenya)</strong>, set <strong>Time Zone</strong> to <strong>(GMT+03:00) East Africa Time (Africa/Nairobi)</strong> and save.</li>
<li>Click your avatar (top right) → <strong>Settings → Language &amp; Time Zone</strong>. Set <strong>Locale</strong> to <strong>English (Kenya)</strong> and save, so dates show as day/month/year.</li>
<li>In Setup, open <strong>Object Manager → Create → Custom Object</strong> and enter:
<ul>
<li>Label <strong>Member</strong>, Plural Label <strong>Members</strong> (Object Name becomes <code>Member</code>, API name <code>Member__c</code>)</li>
<li>Record Name <strong>Full Name</strong>, Data Type <strong>Text</strong></li>
<li>Tick <strong>Allow Reports</strong>, <strong>Track Field History</strong> and <strong>Launch New Custom Tab Wizard after saving this custom object</strong></li>
</ul></li>
<li>Save. In the tab wizard, pick any <strong>Tab Style</strong> (the people icon suits it), click <strong>Next</strong> twice and <strong>Save</strong>.</li>
</ol>""",
 "expected": "<pre>Object Manager → Member\nAPI Name: Member__c\nFields &amp; Relationships: Created By, Full Name, Last Modified By, Owner</pre>",
 "check": "<strong>Member</strong> appears in Object Manager with API name <code>Member__c</code>, and the Company Information page shows Currency Locale <strong>English (Kenya) - KES</strong>.",
 "evidence": [("doc", "Block 1 - Objects and records", "In your own words, what is an object and what is a record? Which part of the spreadsheet does each one replace?")]},
{"title": "Add Fields That Match the Spreadsheet", "short": "Fields",
 "why": "Each spreadsheet column becomes a typed field. The type is the first line of defence: a Date field can't hold \"next Tuesday\", and a picklist can only hold its listed values.",
 "do": """<ol>
<li>In <strong>Object Manager → Member → Fields &amp; Relationships → New</strong>, create these fields. Accept the defaults for visibility and page layouts on each one.</li>
</ol>
<table>
<thead><tr><th>Field label</th><th>Type</th><th>Settings</th></tr></thead>
<tbody>
<tr><td>Member Number</td><td>Text (9)</td><td>Tick <strong>Required</strong>, <strong>Unique</strong> and <strong>External ID</strong></td></tr>
<tr><td>National ID</td><td>Text (8)</td><td>Tick <strong>Unique</strong></td></tr>
<tr><td>Phone</td><td>Phone</td><td></td></tr>
<tr><td>Branch</td><td>Picklist</td><td>Values <code>Nakuru</code>, <code>Nyeri</code>, <code>Kisumu</code>, <code>Thika</code>, one per line; leave <strong>Restrict picklist to the values defined in the value set</strong> ticked</td></tr>
<tr><td>Join Date</td><td>Date</td><td></td></tr>
<tr><td>Exit Date</td><td>Date</td><td></td></tr>
<tr><td>Monthly Savings</td><td>Currency (16, 0)</td><td></td></tr>
<tr><td>Shares Balance</td><td>Currency (16, 0)</td><td></td></tr>
<tr><td>Status</td><td>Picklist</td><td>Values <code>Active</code>, <code>Dormant</code>, <code>Exited</code>; restricted; tick <strong>Use first value as default value</strong></td></tr>
</tbody>
</table>
<ol start="2">
<li>Open <strong>Fields &amp; Relationships</strong> and check the list and the API names.</li>
</ol>""",
 "expected": "<pre>Branch            Branch__c            Picklist\nExit Date         Exit_Date__c         Date\nFull Name         Name                 Text(80)\nJoin Date         Join_Date__c         Date\nMember Number     Member_Number__c     Text(9) (External ID) (Unique Case Insensitive)\nMonthly Savings   Monthly_Savings__c   Currency(16, 0)\nNational ID       National_ID__c       Text(8) (Unique Case Insensitive)\nPhone             Phone__c             Phone\nShares Balance    Shares_Balance__c    Currency(16, 0)\nStatus            Status__c            Picklist</pre>",
 "check": "Nine new fields with the API names above. Member Number is marked as External ID and Unique.",
 "extra": """<div class="info-card"><p>💡 Why is National ID Text, not Number? You never do arithmetic on it, and a Number field would drop a leading zero. The same is true of phone numbers and member numbers.</p></div>""",
 "evidence": [("doc", "Block 2 - Choosing field types", "Pick three fields and explain why you chose their type. What could go wrong if Monthly Savings were a Text field?")]},
{"title": "Import 900 Members (and Fix the Rows That Fail)", "short": "Import",
 "why": "The Data Import Wizard loads the CSV in the background. Because Branch is a restricted picklist, rows with a branch Salesforce doesn't recognise will fail. This is the deliberate debug moment.",
 "do": """<ol>
<li>In Setup, search <strong>Data Import Wizard</strong> → <strong>Launch Wizard!</strong></li>
<li>Choose <strong>Custom objects → Members</strong> → <strong>Add new and update existing records</strong>. Set <strong>Which Member field do you want to match against</strong> to <strong>Member Number (External ID)</strong>.</li>
<li>Upload <code>members.csv</code> (Character Code <strong>UTF-8</strong>, Values Separated By <strong>Comma</strong>) → <strong>Next</strong>.</li>
<li>Check the mapping. Most columns map by name; map any that say <strong>Unmapped</strong> (for example <strong>Full Name</strong> → <strong>Full Name</strong>). All 10 columns should be mapped → <strong>Next → Start Import → OK</strong>.</li>
<li>The <strong>Bulk Data Load Jobs</strong> page opens. Refresh until the job's status is <strong>Closed</strong>, then open the job.</li>
</ol>""",
 "expected": "<pre>Records processed: 900\nRecords failed: 17</pre>",
 "check": "883 members were created and 17 failed. Find out why below before going on.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: why did 17 rows fail?</strong>
<p>On the job page, click <strong>View Result</strong> under the batch and look at the <strong>sf__Error</strong> column (or open the CSV in a spreadsheet). Every failed row says the same thing:</p>
<pre>INVALID_OR_NULL_FOR_RESTRICTED_PICKLIST:Branch: bad value for restricted picklist field: Nyeri Branch:Branch__c --
INVALID_OR_NULL_FOR_RESTRICTED_PICKLIST:Branch: bad value for restricted picklist field: Thika Town:Branch__c --</pre>
<p>Count them in the original file, fix them, and check nothing is left:</p>
<pre>cut -d, -f5 members.csv | sort | uniq -c
sed -e 's/,Nyeri Branch,/,Nyeri,/' -e 's/,Thika Town,/,Thika,/' members.csv &gt; members_clean.csv
cut -d, -f5 members_clean.csv | sort | uniq -c</pre>
<pre>      1 Branch
    195 Kisumu
    305 Nakuru
    232 Nyeri
     11 Nyeri Branch
    151 Thika
      6 Thika Town
      1 Branch
    195 Kisumu
    305 Nakuru
    243 Nyeri
    157 Thika</pre>
<p>(No terminal? Use <strong>Find and Replace</strong> in Excel or Google Sheets, then save as CSV.) Run the wizard again with <code>members_clean.csv</code>, the same options and the same mapping. Because it matches on <strong>Member Number</strong>, the 883 existing members are <em>updated</em>, not duplicated, and the 17 missing ones are created: <strong>900 processed, 0 failed</strong>.</p></div>""",
 "manager": "Grace asks why you didn't just add \"Nyeri Branch\" to the list so the import worked first time. Her Friday report would then show Nyeri's members split across two branches, and nobody would notice until the totals disagreed again.",
 "evidence": [("doc", "Block 3 - The failed rows", "What caused the 17 failures, how did you fix them, and why did the second import not create 883 duplicates?"), ("shot", "block-3", "the second import job: 900 processed, 0 failed")]},
{"title": "Add Validation Rules", "short": "Validation",
 "why": "Field types stop some bad data. Validation rules stop the rest: business rules such as \"exited members need an exit date\". They run every time a record is saved, in the app, from an import or through the API.",
 "do": """<ol>
<li>In <strong>Object Manager → Member → Validation Rules → New</strong>, create three rules. Paste each formula, click <strong>Check Syntax</strong>, set the error message and its location, and save.</li>
</ol>
<table>
<thead><tr><th>Rule name</th><th>Error condition formula</th><th>Error message (location)</th></tr></thead>
<tbody>
<tr><td>Phone_Format</td><td><code>AND(NOT(ISBLANK(Phone__c)), NOT(REGEX(Phone__c, "\\\\+254[17][0-9]{8}")))</code></td><td>Use the format +2547XXXXXXXX or +2541XXXXXXXX. (Field: Phone)</td></tr>
<tr><td>Exit_Date_Required</td><td><code>AND(ISPICKVAL(Status__c, "Exited"), ISBLANK(Exit_Date__c))</code></td><td>Exited members need an exit date. (Field: Exit Date)</td></tr>
<tr><td>Minimum_Savings</td><td><code>Monthly_Savings__c &lt; 500</code></td><td>The minimum monthly saving is KES 500. (Field: Monthly Savings)</td></tr>
</tbody>
</table>
<ol start="2">
<li>Test each rule. Open the App Launcher (the 9 dots, top left), search <strong>Members</strong> and open any Active member. Click <strong>Edit</strong> and try, one at a time: Phone <code>0712345678</code>, Status <strong>Exited</strong> with no Exit Date, and Monthly Savings <code>300</code>. Click <strong>Cancel</strong> after each.</li>
</ol>""",
 "expected": "<pre>Use the format +2547XXXXXXXX or +2541XXXXXXXX.\nExited members need an exit date.\nThe minimum monthly saving is KES 500.</pre>",
 "check": "Each bad value is refused with your message, shown under the field. Valid edits still save.",
 "extra": """<div class="info-card"><p>💡 Validation rules check records when they're <em>saved</em>, not ones already stored. Nine imported members still have phone numbers starting with 0. They'll be blocked the next time anyone edits them, until the phone is fixed. The next block finds them.</p></div>""",
 "evidence": [("doc", "Block 4 - Rules in plain language", "Write each of your three rules as one sentence Grace would understand. Why does the phone rule start with NOT(ISBLANK(...))?")]},
{"title": "List Views and the Sacco App", "short": "App",
 "why": "Clerks shouldn't have to search Setup or the App Launcher. A Lightning app gives them one place with the Members tab, and list views give them ready-made, filtered lists.",
 "do": """<ol>
<li>In Setup, search <strong>App Manager → New Lightning App</strong>. Name it <strong>Upendo Sacco</strong>, click <strong>Next</strong> through the options, add the <strong>Members</strong> and <strong>Reports</strong> items, then assign it to the <strong>System Administrator</strong> profile and <strong>Save &amp; Finish</strong>.</li>
<li>Open the App Launcher → <strong>Upendo Sacco</strong> → <strong>Members</strong>. Click the <strong>gear icon by the list → New</strong>, name the view <strong>Nakuru dormant members</strong>, choose <strong>All users can see this list view</strong>, and add the filters <strong>Branch equals Nakuru</strong> and <strong>Status equals Dormant</strong>. Save, then use <strong>Select Fields to Display</strong> to show Member Number, Full Name, Phone and Shares Balance.</li>
<li>Create a second view, <strong>Phones to fix</strong>, with the filter <strong>Phone starts with 0</strong>.</li>
<li>In <strong>Phones to fix</strong>, open <strong>MBR-0299</strong>, change the phone from <code>07…</code> to <code>+2547…</code> (same digits) and save. Go back to the list.</li>
</ol>""",
 "expected": "<pre>Nakuru dormant members   35 items\nPhones to fix            9 items   →   8 items after fixing MBR-0299</pre>",
 "check": "The Upendo Sacco app has a Members tab, <strong>Nakuru dormant members</strong> shows 35 members and <strong>Phones to fix</strong> drops from 9 to 8.",
 "evidence": [("doc", "Block 5 - Lists for each job", "Suggest one more list view a branch clerk would use every week, with its filters."), ("shot", "block-5", "the Nakuru dormant members list view in the Upendo Sacco app")]},
{"title": "The Board Report, and Proof From the CLI", "short": "Report",
 "why": "The board needs the same answer every time: active members and monthly savings per branch, read live from the records. Then the Salesforce CLI proves the counts from outside the browser, the same way scripts and pipelines talk to Salesforce.",
 "do": """<ol>
<li>Open the <strong>Reports</strong> tab → <strong>New Report</strong>, search the report type <strong>Members</strong> and click <strong>Start Report</strong>.</li>
<li>Under <strong>Filters</strong>, set <strong>Show Me</strong> to <strong>All members</strong>, and set the date filter's <strong>Range</strong> to <strong>All Time</strong>. Add the filter <strong>Status equals Active</strong>.</li>
<li>Under <strong>Outline</strong>, <strong>Group Rows</strong> by <strong>Branch</strong>. Add the column <strong>Monthly Savings</strong>, then click its arrow → <strong>Summarize → Sum</strong>. Add a <strong>chart</strong> (bar) with the chart button.</li>
<li><strong>Save &amp; Run</strong> as <strong>Active members by branch</strong>, in a new folder <strong>Board reports</strong>.</li>
<li>Install the Salesforce CLI and log in (a browser window opens; log in and click <strong>Allow</strong>):</li>
</ol>
<pre>npm install --global @salesforce/cli
sf --version
sf org login web --alias sacco</pre>
<ol start="6">
<li>Query the org:</li>
</ol>
<pre>sf data query --target-org sacco --query "SELECT COUNT() FROM Member__c"
sf data query --target-org sacco --query "SELECT Branch__c, COUNT(Id) members FROM Member__c GROUP BY Branch__c ORDER BY Branch__c"
sf data query --target-org sacco --use-tooling-api --query "SELECT ValidationName, Active FROM ValidationRule WHERE EntityDefinition.DeveloperName = 'Member'"</pre>""",
 "expected": "<pre>Report: Active members by branch      Record Count 708   Sum of Monthly Savings KES 2,004,500\n  Kisumu  153   KES 401,000\n  Nakuru  238   KES 724,500\n  Nyeri   194   KES 517,000\n  Thika   123   KES 362,000\n\nTotal number of records retrieved: 900.\n\n Branch__c  Members\n Kisumu     195\n Nakuru     305\n Nyeri      243\n Thika      157\nTotal number of records retrieved: 4.\n\n ValidationName       Active\n Exit_Date_Required   true\n Minimum_Savings      true\n Phone_Format         true\nTotal number of records retrieved: 3.</pre>",
 "check": "The report shows 708 active members saving KES 2,004,500 a month across exactly four branches, and the CLI counts 900 members and three active validation rules.",
 "extra": """<div class="info-card"><p>💡 The CLI's table layout varies between versions; the values are what matter. If <code>sf org login web</code> can't open a browser (for example in a remote terminal), run it on your own computer instead.</p></div>""",
 "manager": "Grace asks whether she can have this every Friday without asking anyone. Yes: on the report, <strong>Subscribe</strong> sends it to her by email on a schedule, and it always reflects the records at that moment.",
 "evidence": [("doc", "Block 6 - The board's numbers", "Write the two-sentence summary Grace could read out to the board from this report."), ("shot", "block-6", "the Active members by branch report with its chart")]},
],
"cost": {
 "rows": [("Salesforce Developer Edition", "Free org for learning", "$0.00"), ("Salesforce CLI", "Open source", "$0.00")],
 "note": "Nothing in this lab costs money. A real Sacco would pay for user licences (for example, per clerk per month), which is why admins design apps that need as few licences as possible. Compare that with the cost of a board decision made on the wrong member count.",
 "prompt": "List the costs of the spreadsheet process (clerk time, errors, board decisions) that don't appear on any invoice."},
"debrief": [
 "Why is a restricted picklist safer than free text for Branch, even though it made the import fail?",
 "How did matching on an External ID stop the second import creating duplicates?",
 "Why didn't the phone validation rule fix the nine bad phone numbers already in the org?",
 "What's the difference between a list view and a report?",
],
"brief": "Explain to Grace, in four or five sentences, where member data now lives, what stops bad data getting in, and how the board gets its numbers.",
"arch_so_far": """ Member__c: 900 records, 10 fields, Member Number as External ID
 Validation: Phone_Format, Exit_Date_Required, Minimum_Savings (all active)
 Upendo Sacco app → Members tab, list views: Nakuru dormant members (35), Phones to fix (8)
 Report: Active members by branch (708 members, KES 2,004,500 a month)
 Still missing: loans, approvals and who is allowed to see what (Salesforce Lab 2)""",
"learned": "You learned how to design a custom object with the right field types, import data with the Data Import Wizard using an External ID, diagnose and fix restricted-picklist import failures, write validation rules, build list views, a Lightning app and a grouped report, and query an org with the Salesforce CLI.",
"write_before": ("Your Consultant Summary", "Summarise for Grace what you built, what the 17 failed rows revealed, which rules now protect the data, and what the board report shows.", "all clerks still log in as one administrator in this lab; real clerks need their own users with only the access they need, and loans aren't tracked yet."),
"stretch": ("A Dashboard for the Board", "<p>From the <strong>Dashboards</strong> tab (add it to the Upendo Sacco app), create <strong>Upendo Sacco overview</strong> with three components from reports you build: active members by branch (bar chart), members by status (donut), and total shares balance (metric). Then add a fourth validation rule of your own, such as \"Join Date can't be in the future\", and test it.</p>"),
"cleanup": (["Delete the CSV files if you don't need them: <code>rm -r ~/sacco</code>", "Keep your Developer Edition org: Salesforce Lab 2 builds on it", "Log in at least once every few months: inactive Developer Edition orgs can be deactivated"], "Nothing to check: Developer Edition orgs never bill you.", "Export the report (<strong>Export → Formatted Report</strong>) as part of your portfolio."),
"next": ("Salesforce Lab 2: The Loan Approvals Lost in Email", "Loan applications at Upendo Sacco get lost in email threads. You'll add loans to this org, enforce the Sacco's lending rule, route big loans through an approval process, automate the follow-up with a Flow and give a credit officer only the access they need.", "salesforce-lab-2.html", "Continue to Salesforce Lab 2 →"),
}
