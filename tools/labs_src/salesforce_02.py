BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/salesforce/sacco-loans"

LAB = {
"provider": "salesforce", "num": 2,
"title": "The Loan Approvals Lost in Email",
"description": "A scenario-based Salesforce lab: add loan applications to a Sacco's org with a master-detail relationship and roll-up summary, enforce a cross-object lending rule on import, give a credit officer least-privilege access with a permission set, route large loans through an approval process, and automate disbursement tasks with a record-triggered Flow (and fix the duplicate-task bug).",
"eyebrow": "Foundational plan • Salesforce • Flow, Approvals &amp; Permission Sets",
"hero": "At Upendo Sacco, loan applications travel by email between branch clerks and the credit committee. Two were approved twice last month, one was lost for three weeks, and nobody can say who approved what. Move the whole process into Salesforce, with rules, approvals and automation you can audit.",
"maps_to": "Salesforce Certified Platform Administrator and Platform App Builder: relationships and roll-up summaries, security with permission sets, approval processes and record-triggered flows",
"time": "100–120 Minutes", "cost_meta": "Free: the Salesforce Developer Edition org from Lab 1", "level": "Foundational",
"builds_on": "Salesforce Lab 1, where you created the Member object, imported 900 members and built the Upendo Sacco app. Today loans hang off those members, and a second person, the credit officer, joins the org.",
"prep": [
 "Your Developer Edition org from Salesforce Lab 1, with the 900 members and the Upendo Sacco app",
 "The Salesforce CLI, logged in with the alias <code>sacco</code> (Lab 1, Block 6)",
 "An email address you can read, for the credit officer's user (your own is fine)",
 "💰 Cost: <strong>free</strong>. Developer Edition includes everything used here, including a second user licence",
 "About 2 hours",
],
"before_start": ("Download the Loan Applications", """<pre>mkdir -p ~/sacco &amp;&amp; cd ~/sacco
curl -fsSLO """ + BASE + """/loans.csv
head -4 loans.csv
wc -l loans.csv</pre>
<p>24 applications, from the email threads, each pointing to a member by their member number. The data is synthetic.</p>
<div class="info-card"><p>💡 No terminal? Open <code>""" + BASE + """/loans.csv</code> in your browser to download it.</p></div>"""),
"context": ("Processes, Not Just Data", [
 "Lab 1 put the Sacco's data in one place. Most of an admin's work is the next step: making the <strong>process</strong> around that data reliable. Who can create a loan, who must approve it, what happens next, and who can see it.",
 "Salesforce answers those with four tools: <strong>relationships</strong> (a loan belongs to a member), <strong>permission sets</strong> (who can do what), <strong>approval processes</strong> (who must say yes), and <strong>Flow</strong> (what happens automatically). Each is configured with clicks and leaves an audit trail.",
]),
"scenario": ("Approved Twice, Lost Once", [
 "Upendo Sacco lends members up to three times their shares balance. Loans above KES 100,000 must be approved by the credit officer, David Kiprotich; smaller loans can be approved by the branch.",
 "Today, a clerk emails an application to David, David replies \"approved\", and the clerk forwards that to the cashier. Last month two loans were paid out twice because the cashier received two forwards, one application sat unread for three weeks, and when the auditor asked who approved a KES 300,000 loan, nobody could find the email.",
 "Grace Wanjiku, the general manager, asks: <em>\"Every loan in Salesforce, linked to its member. Nobody can lend more than the policy allows. Big loans go to David and only David, and the cashier gets exactly one task when a loan is approved. And David should see loans and members, not everything.\"</em>",
]),
"mission": ("From Email Threads to an Auditable Process", "Create a Loan object linked to Member, enforce the three-times-shares rule, import the applications, add David as a user with a least-privilege permission set, build an approval process for loans over KES 100,000, automate the disbursement task with a record-triggered Flow (and fix it when it creates duplicates), then run a loan end to end and prove it from the CLI."),
"decide": [
 "Should a loan be able to exist without a member?",
 "Where does the \"three times shares\" rule belong so that nobody can get around it?",
 "How do you give David access to loans without making him an administrator?",
 "How do you make sure an approved loan creates exactly one task for the cashier?",
],
"services": ("Salesforce Features You'll Use", [
 "<strong>Master-detail relationship</strong>: a child record (Loan) that can't exist without its parent (Member) and inherits its sharing.",
 "<strong>Roll-up summary field</strong>: a field on the parent that adds up its children, such as total approved loans.",
 "<strong>Cross-object validation rule</strong>: a rule that reads fields on a related record, such as the member's shares.",
 "<strong>Permission set</strong>: a bundle of permissions you assign to users on top of a minimal profile.",
 "<strong>Approval process</strong>: routes a record to an approver, locks it while pending, and records every decision.",
 "<strong>Record-triggered Flow</strong>: automation that runs when a record is created or changed.",
], "Developer Edition includes two full user licences, so you can add one more user. Salesforce is moving new approval work to Flow Approval Orchestration; the approval processes used here are still widely used and on the admin exams."),
"glossary": [
 "<strong>Profile</strong>: a user's base permissions; best practice is a minimal profile plus permission sets",
 "<strong>Least privilege</strong>: giving each person only the access their job needs",
 "<strong>Record lock</strong>: while a record waits for approval, only admins and the approver can edit it",
 "<strong>Entry criteria</strong>: the conditions a record must meet to enter an approval process",
 "<strong>$Record</strong>: in a record-triggered Flow, the record that started the flow",
 "<strong>ISCHANGED / PRIORVALUE</strong>: formula functions that compare a field with its value before the save",
],
"architecture": """ Member__c (900) ──&lt; Loan__c   master-detail: a loan can't exist without its member
   └─ Approved_Loans__c   roll-up: SUM(Amount__c) where Status = Approved
 Loan__c: Name (Application Ref), Amount__c, Purpose__c, Term_Months__c, Status__c
   Validation: Within_Lending_Limit   Amount &gt; 3 × Member__r.Shares_Balance__c → blocked
               Committee_Approval_Required   manual "Approved" above KES 100,000 → blocked
   Approval process "Credit committee": Amount &gt; 100,000 → David Kiprotich
      submit → Status Submitted + lock · approve → Approved · reject → Rejected · recall → Draft
   Flow "Loan approved: create disbursement task": Status becomes Approved → Task for the member's owner
 David: Minimum Access profile + permission set "Loan Officer" (read members; read, create, edit loans)""",
"before_build": ("Lookup or Master-Detail?", """<table>
<thead><tr><th></th><th>Lookup relationship</th><th>Master-detail relationship</th></tr></thead>
<tbody>
<tr><td>Child can exist without parent</td><td>Yes</td><td>No</td></tr>
<tr><td>Deleting the parent</td><td>Clears the link</td><td>Deletes the children</td></tr>
<tr><td>Sharing and owner</td><td>Child has its own</td><td>Inherited from the parent</td></tr>
<tr><td>Roll-up summary fields on parent</td><td>No</td><td>Yes</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> a loan without a member means nothing at a Sacco, and the board wants totals per member. Both point to master-detail.</p></div>""",
 "Explain to Grace, without jargon, why deleting a member record would also delete their loan applications, and whether that's what the Sacco wants."),
"blocks": [
{"title": "Create the Loan Object", "short": "Loan object",
 "why": "Each loan belongs to exactly one member, so the relationship is master-detail, and a roll-up summary on Member shows how much each member has been approved to borrow.",
 "do": """<ol>
<li>In <strong>Setup → Object Manager → Create → Custom Object</strong>: Label <strong>Loan</strong>, Plural <strong>Loans</strong>, Record Name <strong>Application Ref</strong> (Text). Tick <strong>Allow Reports</strong>, <strong>Track Field History</strong> and <strong>Launch New Custom Tab Wizard</strong>, save, and create the tab.</li>
<li>In <strong>Loan → Fields &amp; Relationships → New</strong>, create:</li>
</ol>
<table>
<thead><tr><th>Field label</th><th>Type</th><th>Settings</th></tr></thead>
<tbody>
<tr><td>Member</td><td>Master-Detail Relationship</td><td>Related to <strong>Member</strong>; related list label <strong>Loans</strong></td></tr>
<tr><td>Amount</td><td>Currency (16, 0)</td><td>Required</td></tr>
<tr><td>Purpose</td><td>Picklist</td><td><code>School fees</code>, <code>Business stock</code>, <code>Farm inputs</code>, <code>Emergency</code>, <code>Development</code>; restricted</td></tr>
<tr><td>Term Months</td><td>Number (3, 0)</td><td></td></tr>
<tr><td>Status</td><td>Picklist</td><td><code>Draft</code>, <code>Submitted</code>, <code>Approved</code>, <code>Rejected</code>, <code>Disbursed</code>; restricted; first value is the default</td></tr>
</tbody>
</table>
<ol start="3">
<li>In <strong>Member → Fields &amp; Relationships → New</strong>, create a <strong>Roll-Up Summary</strong> field <strong>Approved Loans</strong>: Summarized Object <strong>Loans</strong>, <strong>SUM</strong> of <strong>Amount</strong>, filter <strong>Status equals Approved</strong>.</li>
<li>In <strong>App Manager</strong>, edit <strong>Upendo Sacco</strong> and add the <strong>Loans</strong> item.</li>
</ol>""",
 "expected": "<pre>Loan__c\n  Amount__c         Currency(16, 0)\n  Member__c         Master-Detail(Member)\n  Name              Text(80)\n  Purpose__c        Picklist\n  Status__c         Picklist\n  Term_Months__c    Number(3, 0)\nMember__c\n  Approved_Loans__c Roll-Up Summary (SUM Loan)</pre>",
 "check": "Loan has five custom fields including the master-detail to Member, Member has the Approved Loans roll-up, and the Upendo Sacco app has a Loans tab.",
 "evidence": [("doc", "Block 1 - The relationship", "Why master-detail rather than lookup for loans? Name one thing that would be harder with a lookup.")]},
{"title": "Enforce the Lending Limit, Then Import", "short": "Lending rule",
 "why": "The Sacco's policy is \"no more than three times your shares\". A validation rule can read the member's shares through the relationship, so the policy applies to every loan, however it's created, including the import.",
 "do": """<ol>
<li>In <strong>Loan → Validation Rules → New</strong>, create <strong>Within_Lending_Limit</strong>:</li>
</ol>
<pre>Amount__c &gt; 3 * Member__r.Shares_Balance__c</pre>
<p>Error message: <strong>Loans can't exceed 3 times the member's shares balance.</strong> Location: <strong>Amount</strong>.</p>
<ol start="2">
<li>Find the two applications that break the rule before Salesforce does. Open the Members tab, search for <strong>MBR-0005</strong> and <strong>MBR-0006</strong>, and compare their Shares Balance with their loans in the file:</li>
</ol>
<pre>grep -E "MBR-000[56]" loans.csv</pre>
<ol start="3">
<li>Run the <strong>Data Import Wizard</strong>: <strong>Custom objects → Loans → Add new records</strong>. Set <strong>Which Member field in your file do you want to match against</strong> to <strong>Member Number</strong>. Upload <code>loans.csv</code>, map <strong>Application Ref → Application Ref</strong> and <strong>Member Number → Member</strong>, check the other three columns are mapped, and start the import. Open the job in <strong>Bulk Data Load Jobs</strong> when it's closed.</li>
</ol>""",
 "expected": "<pre>LN-2608,MBR-0005,110000,…\nLN-2619,MBR-0006,110000,…\n(MBR-0005 shares: KES 32,700, so the limit is KES 98,100)\n(MBR-0006 shares: KES 33,000, so the limit is KES 99,000)\n\nRecords processed: 24\nRecords failed: 2\nFIELD_CUSTOM_VALIDATION_EXCEPTION:Loans can't exceed 3 times the member's shares balance.:Amount__c --</pre>",
 "check": "22 loans were created with Status <strong>Draft</strong>. LN-2608 and LN-2619 were refused by your rule, exactly as the policy requires.",
 "extra": """<div class="info-card"><p>💡 These two failures are the rule working, not a bug. Grace's answer to those members is a smaller loan, which a clerk can now enter knowing the system will check it.</p></div>""",
 "evidence": [("doc", "Block 2 - Policy as a rule", "Write the lending policy as Grace would say it, then as your formula. Why does the rule need Member__r to work?")]},
{"title": "Give the Credit Officer Only What They Need", "short": "Access",
 "why": "David needs to read members and approve loans. He doesn't need Setup, reports on everything, or the ability to delete. The modern pattern is a minimal profile plus a permission set that grants exactly the job's access.",
 "do": """<ol>
<li>In Setup, search <strong>Permission Sets → New</strong>. Label <strong>Loan Officer</strong>, License <strong>Salesforce</strong>, save. Then open:
<ul>
<li><strong>Object Settings → Members → Edit</strong>: Tab <strong>Visible</strong>; Object permission <strong>Read</strong>; save.</li>
<li><strong>Object Settings → Loans → Edit</strong>: Tab <strong>Visible</strong>; <strong>Read</strong>, <strong>Create</strong>, <strong>Edit</strong> (not Delete); Read and Edit on every field; save.</li>
<li><strong>Assigned Apps → Edit</strong>: add <strong>Upendo Sacco</strong>; save.</li>
</ul></li>
<li>In Setup, search <strong>Users → New User</strong>: First Name <strong>David</strong>, Last Name <strong>Kiprotich</strong>, your real Email, a unique Username such as <code>david.kiprotich@upendo-sacco-<em>yourname</em>.dev</code>, User License <strong>Salesforce</strong>, Profile <strong>Minimum Access - Salesforce</strong>. Tick <strong>Generate new password and notify user immediately</strong>, save.</li>
<li>On David's user page, under <strong>Permission Set Assignments → Edit Assignments</strong>, add <strong>Loan Officer</strong>.</li>
<li>Test it: in Setup search <strong>Login Access Policies</strong>, turn on <strong>Administrators Can Log in as Any User</strong> and save. On David's user page click <strong>Login</strong>. Open the Upendo Sacco app, open a member and a loan, then click your name → <strong>Log out</strong> to return.</li>
</ol>""",
 "expected": "<pre>As David: Upendo Sacco app → Members and Loans tabs visible\nMember record: no Edit button   Loan record: Edit, no Delete\nSetup gear: no Setup option</pre>",
 "check": "As David you can read members, create and edit loans, but can't edit members, delete loans or open Setup.",
 "extra": """<div class="info-card"><p>💡 David's welcome email goes to your address. You don't need to activate his password for this lab: <strong>Login As</strong> is enough. Developer Edition includes two Salesforce licences, so David uses the second one.</p></div>""",
 "manager": "Grace asks why David isn't simply made an administrator, since that's quicker. An administrator can change the approval process, delete loans and edit history-changing settings. If David's password were stolen, the attacker would get all of that too.",
 "evidence": [("doc", "Block 3 - Least privilege", "List exactly what David can and can't do, and why each one fits his job."), ("shot", "block-3", "a loan record seen as David, with Edit but no Delete")]},
{"title": "The Approval Process for Big Loans", "short": "Approval",
 "why": "Loans above KES 100,000 must go to David, be locked while he decides, and leave a record of his decision. An approval process does all three. A second validation rule closes the back door: nobody can simply type \"Approved\" on a big loan.",
 "do": """<ol>
<li>In Setup, search <strong>Approval Processes</strong>. Manage approval processes for <strong>Loan</strong> → <strong>Create New Approval Process → Use Jump Start Wizard</strong>:
<ul>
<li>Name <strong>Credit committee</strong>.</li>
<li>Entry criteria: <strong>Loan: Amount greater than 100000</strong>.</li>
<li>Select Approver: <strong>Automatically assign to approver(s)</strong> → User <strong>David Kiprotich</strong>. Save.</li>
</ul></li>
<li>On the process's page, add <strong>Field Update</strong> actions (each one: <strong>Add New → Field Update</strong>, Field <strong>Status</strong>, the value below):
<ul>
<li>Initial Submission Actions: <strong>Set status Submitted</strong> → Submitted</li>
<li>Final Approval Actions: <strong>Set status Approved</strong> → Approved</li>
<li>Final Rejection Actions: <strong>Set status Rejected</strong> → Rejected</li>
<li>Recall Actions: <strong>Set status Draft</strong> → Draft</li>
</ul></li>
<li>Click <strong>Activate</strong>.</li>
<li>In <strong>Object Manager → Loan → Page Layouts → Loan Layout</strong>, drag <strong>Approval History</strong> from <strong>Related Lists</strong> onto the layout and save.</li>
<li>Add the back-door rule, <strong>Committee_Approval_Required</strong>, in Loan's validation rules:</li>
</ol>
<pre>AND(ISCHANGED(Status__c), ISPICKVAL(Status__c, "Approved"), Amount__c &gt; 100000)</pre>
<p>Error message: <strong>Loans above KES 100,000 must be approved by the credit committee: use Submit for Approval.</strong> Location: <strong>Status</strong>.</p>
<ol start="6">
<li>Test it: open loan <strong>LN-2603</strong> (KES 300,000), click <strong>Edit</strong>, set Status to <strong>Approved</strong> and save. Cancel.</li>
</ol>""",
 "expected": "<pre>Credit committee   Active   Entry criteria: Loan: Amount GREATER THAN 100000\nLoans above KES 100,000 must be approved by the credit committee: use Submit for Approval.</pre>",
 "check": "The approval process is active, the Loan page has an Approval History list, and typing <strong>Approved</strong> on LN-2603 by hand is refused.",
 "extra": """<div class="info-card"><p>💡 Why doesn't the back-door rule block David's approval too? Field updates made by an approval process don't re-run custom validation rules, so only the approval route can set a big loan to Approved. That's exactly the control the auditor asked for.</p></div>""",
 "evidence": [("doc", "Block 4 - The audit trail", "What will Approval History show the auditor for a big loan, and why is that better than an email saying \"approved\"?")]},
{"title": "Automate the Disbursement Task (and Fix the Duplicates)", "short": "Flow",
 "why": "When a loan is approved, the cashier needs one task to pay it out. A record-triggered Flow creates it automatically. The first version below repeats Tuesday's \"paid twice\" problem. This is the deliberate debug moment.",
 "do": """<ol>
<li>In Setup, search <strong>Flows → New Flow → Start From Scratch → Record-Triggered Flow → Create</strong>.</li>
<li>Configure the start: Object <strong>Loan</strong>; Trigger <strong>A record is updated</strong>; Condition Requirements <strong>All Conditions Are Met (AND)</strong>, <strong>Status__c Equals Approved</strong>; When to Run the Flow for Updated Records: <strong>Every time a record is updated and meets the condition requirements</strong>; Optimize for <strong>Actions and Related Records</strong>.</li>
<li>In the <strong>Toolbox → New Resource</strong>, create two <strong>Formula</strong> resources:
<ul>
<li><code>TaskSubject</code>, Data Type <strong>Text</strong>: <code>"Disburse " &amp; {!$Record.Name} &amp; " (KES " &amp; TEXT({!$Record.Amount__c}) &amp; ")"</code></li>
<li><code>DueIn2Days</code>, Data Type <strong>Date</strong>: <code>{!$Flow.CurrentDate} + 2</code></li>
</ul></li>
<li>Add a <strong>Create Records</strong> element, label <strong>Create disbursement task</strong>: one record, fields set manually, Object <strong>Task</strong>. Set <strong>Subject</strong> = <code>{!TaskSubject}</code>, <strong>ActivityDate</strong> = <code>{!DueIn2Days}</code>, <strong>WhatId</strong> = <code>{!$Record.Id}</code>, <strong>OwnerId</strong> = <code>{!$Record.Member__r.OwnerId}</code>, <strong>Priority</strong> = Normal, <strong>Status</strong> = Not Started.</li>
<li><strong>Save</strong> as <strong>Loan approved: create disbursement task</strong>, then <strong>Activate</strong>.</li>
<li>Test with a small loan, which the branch can approve directly: open <strong>LN-2604</strong> (KES 20,000), set Status to <strong>Approved</strong>, save. Then edit it again and change <strong>Term Months</strong> to <code>9</code> (the member asked for a shorter term), save. Check the tasks:</li>
</ol>
<pre>sf data query --target-org sacco --query "SELECT Subject, ActivityDate FROM Task WHERE Subject LIKE 'Disburse LN-2604%'"</pre>""",
 "expected": "<pre> Subject                           ActivityDate\n Disburse LN-2604 (KES 20000)      (today + 2 days)\n Disburse LN-2604 (KES 20000)      (today + 2 days)\nTotal number of records retrieved: 2.</pre>",
 "check": "Two disbursement tasks for one loan: the cashier would pay it twice. Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: why did changing the term create a second task?</strong>
<p>The start condition says <strong>Status equals Approved</strong>, and \"Every time a record is updated and meets the condition requirements\" means <em>every</em> save while the loan is Approved runs the flow, including the save that only changed the term. The flow must run only when Status <em>becomes</em> Approved:</p>
<ol>
<li>Open the flow, click the <strong>Start</strong> element and choose <strong>Only when a record is updated to meet the condition requirements</strong>.</li>
<li><strong>Save As New Version</strong>, then <strong>Activate</strong> it.</li>
<li>Delete the duplicate tasks (open <strong>LN-2604</strong> → <strong>Activity</strong> → delete both), then reset and retest: set LN-2604's Status to <strong>Draft</strong>, save; set it to <strong>Approved</strong>, save; change Term Months to <code>12</code>, save.</li>
</ol>
<pre>sf data query --target-org sacco --query "SELECT Subject FROM Task WHERE Subject LIKE 'Disburse LN-2604%'"</pre>
<pre> Subject\n Disburse LN-2604 (KES 20000)\nTotal number of records retrieved: 1.</pre>
<p>One task, however many times the approved loan is edited afterwards.</p></div>""",
 "manager": "Grace asks how this differs from what went wrong last month. The emails duplicated because every forward looked like a new instruction. The first flow made the same mistake by reacting to every save. The fixed flow reacts only to the change from not-approved to approved, which happens once.",
 "evidence": [("doc", "Block 5 - Every time vs only when", "Explain the duplicate-task bug in one sentence, and the setting that fixed it."), ("shot", "block-5", "the flow's Start element with 'Only when a record is updated to meet the condition requirements'")]},
{"title": "Run a Big Loan End to End, and Prove It", "short": "End to end",
 "why": "Put it all together with the KES 300,000 loan that started the auditor's question: submit it, let David approve it as himself, and confirm that the status, the history, the roll-up and exactly one task are all in place.",
 "do": """<ol>
<li>As yourself, open <strong>LN-2603</strong> and click <strong>Submit for Approval</strong> (in the actions menu ▾ if you don't see the button). Add the comment <code>Member has 250,300 in shares. Requesting 300,000 for 12 months.</code> and submit. Try to <strong>Edit</strong> it: it's locked.</li>
<li>Log in as David (Setup → Users → David Kiprotich → <strong>Login</strong>). Open the bell icon or the loan's <strong>Approval History</strong>, click <strong>Approve</strong>, add <code>Within limit, good savings history.</code> and approve. Log out.</li>
<li>Prove it from the CLI:</li>
</ol>
<pre>sf data query --target-org sacco --query "SELECT Name, Status__c, Amount__c, Member__r.Approved_Loans__c FROM Loan__c WHERE Name IN ('LN-2603', 'LN-2604')"
sf data query --target-org sacco --query "SELECT TargetObject.Name, Status, LastActor.Name FROM ProcessInstance"
sf data query --target-org sacco --query "SELECT Subject, Owner.Name FROM Task WHERE Subject LIKE 'Disburse%' ORDER BY Subject"
sf data query --target-org sacco --query "SELECT Assignee.Name, PermissionSet.Label FROM PermissionSetAssignment WHERE PermissionSet.IsOwnedByProfile = false"</pre>""",
 "expected": "<pre> Name     Status__c  Amount__c  Member__r.Approved_Loans__c\n LN-2603  Approved   300000     300000\n LN-2604  Approved   20000      20000\n\n TargetObject.Name  Status    LastActor.Name\n LN-2603            Approved  David Kiprotich\n\n Subject                           Owner.Name\n Disburse LN-2603 (KES 300000)     &lt;your name&gt;\n Disburse LN-2604 (KES 20000)      &lt;your name&gt;\n\n Assignee.Name     PermissionSet.Label\n David Kiprotich   Loan Officer</pre>",
 "check": "LN-2603 is Approved by David through the approval process, each approved loan has exactly one disbursement task, the member's Approved Loans roll-up shows the amount, and David holds only the Loan Officer permission set.",
 "extra": """<div class="info-card"><p>💡 The task belongs to the member's owner, which is you, because you imported the members. In a real Sacco the cashier would own it, or a queue of cashiers would. Your Developer Edition may also show other permission set assignments created by Salesforce; David's is the one that matters.</p></div>""",
 "evidence": [("doc", "Block 6 - Answering the auditor", "Using the Approval History, answer the auditor: who approved LN-2603, when, and with what comment?"), ("shot", "block-6", "LN-2603's Approval History showing David's approval")]},
],
"cost": {
 "rows": [("Salesforce Developer Edition", "Free org with 2 user licences", "$0.00"), ("Salesforce CLI", "Open source", "$0.00")],
 "note": "Nothing here costs money. In production, every person who logs in needs a licence, which is why the credit officer gets a minimal profile and a permission set rather than a separate expensive role. Two loans paid twice last month cost the Sacco far more than a month of licences.",
 "prompt": "Estimate what last month's two double payments and the three-week delay cost Upendo Sacco, including members' trust."},
"debrief": [
 "Why does a master-detail relationship fit loans and members better than a lookup?",
 "Why does the lending rule belong in a validation rule rather than in clerk training?",
 "What does a permission set give that a profile change doesn't?",
 "What is the difference between \"every time a record is updated and meets the conditions\" and \"only when a record is updated to meet the conditions\"?",
],
"brief": "Explain to Grace, in four or five sentences, how a loan now moves from application to disbursement, what stops policy breaches and double payments, and what the auditor can now see.",
"arch_so_far": """ Member__c ──&lt; Loan__c (22 loans), Approved_Loans__c roll-up on Member
 Validation: Within_Lending_Limit (3 × shares), Committee_Approval_Required (&gt; KES 100,000)
 Approval process "Credit committee" → David Kiprotich, with lock and Approval History
 Flow: Status becomes Approved → one disbursement Task (only when updated to meet the conditions)
 David: Minimum Access - Salesforce + Loan Officer permission set
 Next: a cashier queue for tasks, and a Disbursed status set when the cashier pays out""",
"learned": "You learned how to model a master-detail relationship with a roll-up summary, write a cross-object validation rule, import child records matched to their parents, give a user least-privilege access with a permission set, build an approval process with field updates and a validation back door closed, and automate work with a record-triggered Flow while avoiding the classic duplicate-trigger bug.",
"write_before": ("Your Consultant Summary", "Summarise for Grace what you built, what the import's two failures and the flow's duplicate tasks showed, and how the process now answers the auditor.", "tasks go to the member's owner rather than a cashier queue, and nobody yet marks a loan as Disbursed when it's paid."),
"stretch": ("Close the Loop With the Cashier", "<p>Add a second record-triggered flow on <strong>Task</strong>: when a task whose Subject starts with <code>Disburse</code> is updated to <strong>Status equals Completed</strong> (only when updated to meet the conditions), use <strong>Get Records</strong> to find the Loan whose Id equals <code>{!$Record.WhatId}</code> and <strong>Update Records</strong> to set its Status to <strong>Disbursed</strong>. Test it by completing the LN-2603 task, then check the loan. Why must the Approved Loans roll-up filter now change to include Disbursed?</p>"),
"cleanup": (["Deactivate David's user if you won't use it again: Setup → Users → David Kiprotich → Edit → untick Active", "Turn off <strong>Administrators Can Log in as Any User</strong> in Login Access Policies", "Delete <code>~/sacco</code> if you don't need the files", "Keep the org: it's a portfolio you can show"], "Nothing to check: Developer Edition orgs never bill you.", "Take a screenshot of the flow canvas and the approval process page for your portfolio."),
"next": ("Explore all categories", "You've completed the Salesforce labs. Pick another category to keep building scenario-based skills.", "categories.html", "Browse categories →"),
}
