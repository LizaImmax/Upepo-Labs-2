LAB = {
"provider": "security", "num": 2,
"title": "The Sign-In Nobody Recognised",
"description": "A scenario-based AWS security lab: investigate with the IAM credential report, secure the root user, enforce MFA, fix an over-privileged user with least privilege, and turn on CloudTrail and GuardDuty.",
"eyebrow": "Foundational plan • Security • Identity &amp; Detection",
"hero": "A school's AWS account shows a sign-in from a country no one has visited, using an account everyone shares. Find out who can do what, lock down the root user, force MFA, cut a teacher's admin rights to exactly what the job needs, and make sure the next suspicious sign-in is recorded and flagged.",
"maps_to": "CompTIA Security+ (identity and access management, monitoring) and AWS Certified Security Specialty / Cloud Practitioner (IAM, CloudTrail, GuardDuty)",
"time": "90–110 Minutes", "cost_meta": "AWS free tier: ~$0.00–0.05 if cleaned up the same day. GuardDuty has a 30-day free trial; delete it at the end", "level": "Foundational",
"builds_on": "Security Lab 1 (secrets in code). Lab 1 stopped keys leaking from code; today you protect the account itself: who can sign in, what they can do, and whether anyone would notice.",
"prep": [
 "An AWS account you own (a personal or practice account, not your employer's), signed in as the root user or an administrator",
 "AWS CloudShell (in the console's top bar) for the commands",
 "An authenticator app on your phone (Google Authenticator, Microsoft Authenticator, Authy or similar) for root MFA",
 "💰 Cost: <strong>free tier</strong>. IAM, the credential report, IAM Access Analyzer and one CloudTrail trail of management events are free; S3 storage for the logs is pennies. <strong>GuardDuty is free for 30 days in each Region, then charged</strong>, so Clean-Up deletes it",
 "About 1 hour 45 minutes",
],
"before_start": ("CloudShell Variables", """<p>Open CloudShell in the Region you normally use and set these once:</p>
<pre>ACCT=$(aws sts get-caller-identity --query Account --output text)
REGION=$(aws configure get region); REGION=${REGION:-us-east-1}
BUCKET=shule-trail-$ACCT
echo "Account $ACCT in $REGION, log bucket $BUCKET"</pre>
<div class="info-card"><p>💡 CloudShell forgets variables when the session restarts. If a command later complains about an empty value, paste this block again.</p></div>"""),
"context": ("Most Breaches Start With Identity", [
 "Year after year, breach reports find that stolen or weak credentials are the most common way in. In cloud accounts the pattern repeats: a shared password, no MFA, an old access key, and broad permissions that let one compromised login do everything.",
 "The defences are not exotic. Protect the root user, require multi-factor authentication, give each person only the permissions their job needs, and record every action so an unusual one is noticed. AWS turns several of these on or recommends them by default, but in older or hastily built accounts they are often missing.",
]),
"scenario": ("Shule Bora's Shared Login", [
 "Shule Bora Academy is a private secondary school in Eldoret with 900 students. Its IT teacher, Mr. Kiprono, set up an AWS account two years ago to store exam results and host the parents' portal. To keep things simple, he gave every staff member who needed access the same administrator permissions, and the root password is on a sticky note in the bursar's office.",
 "This morning, an email from AWS mentioned a sign-in from an unfamiliar location. Nobody knows whether it was real, because nothing records what happens in the account. The exam results for 300 Form 4 students are in there.",
 "The principal, Mrs. Jepkosgei, has two questions: <em>\"Did someone get in? And if they try again, will we know, and will they be able to do anything?\"</em> You can't answer the first question from the past, but you can make sure the second one gets a confident yes.",
]),
"mission": ("Investigate, Lock Down, Least Privilege, Detect", "Use the IAM credential report to see every identity and its MFA status, secure the root user with MFA and no access keys, enforce MFA for staff with a policy, replace an exams officer's administrator rights with a least-privilege policy (and debug why it denies the very thing it should allow), then record every action with a multi-Region CloudTrail trail and let GuardDuty flag suspicious ones."),
"decide": [
 "What should the root user be used for day to day?",
 "How can you require MFA without locking people out before they've set it up?",
 "How do you know a policy allows exactly what a job needs, without trying it on the live data?",
 "If something happens in the account tonight, how will you know who did it?",
 "Which detections should run automatically rather than relying on someone reading logs?",
],
"services": ("Identity and Detection on AWS", [
 "<strong>Root user</strong>: the email address that created the account. It can do anything, including closing the account, and can't be limited by IAM policies.",
 "<strong>IAM users, groups and policies</strong>: identities, collections of identities, and JSON documents that allow or deny actions on resources.",
 "<strong>Credential report</strong>: a CSV of every IAM user with password, MFA and access-key status and age.",
 "<strong>IAM policy simulator</strong>: tests what a policy would allow or deny without touching real resources.",
 "<strong>AWS CloudTrail</strong>: records API calls and console sign-ins. A trail keeps them in S3 for as long as you like, beyond the 90-day event history.",
 "<strong>Amazon GuardDuty</strong>: threat detection that analyses CloudTrail, network and DNS activity for suspicious behaviour such as sign-ins from unusual places or crypto-mining.",
], "Azure: Entra ID with Conditional Access for MFA, Azure RBAC, the Activity Log and Microsoft Defender for Cloud. Google Cloud: Cloud IAM, 2-Step Verification, Cloud Audit Logs and Security Command Center."),
"glossary": [
 "<strong>MFA</strong>: multi-factor authentication, a second proof of identity such as a code from your phone",
 "<strong>Least privilege</strong>: giving an identity only the permissions its job needs, nothing more",
 "<strong>Explicit deny / implicit deny</strong>: a policy statement that denies an action, versus an action denied simply because nothing allows it",
 "<strong>ARN</strong>: Amazon Resource Name, the unique ID of a resource, such as <code>arn:aws:s3:::bucket/key</code>",
 "<strong>Condition key</strong>: a fact about a request a policy can check, such as <code>aws:MultiFactorAuthPresent</code>",
 "<strong>Log file validation</strong>: CloudTrail digest files that prove logs haven't been altered",
 "<strong>Finding</strong>: a GuardDuty alert describing suspicious activity and its severity",
],
"architecture": """ Root user: MFA on, no access keys, used only for account-level tasks
        │
 IAM ─┬─ group "staff" ── policy ForceMFA (deny almost everything without MFA)
      └─ user exams-officer ── policy ExamsResults (results bucket only, objects in results/)
        │
 Every API call and sign-in ──▶ CloudTrail trail "shule-trail" (all Regions, validated)
                                      └──▶ S3 bucket shule-trail-&lt;account&gt;
                                      └──▶ GuardDuty analyses ──▶ findings (unusual sign-ins, mining …)""",
"before_build": ("Prevent, Limit, Detect", """<table>
<thead><tr><th>Control</th><th>Type</th><th>What it stops or reveals</th></tr></thead>
<tbody>
<tr><td>Root MFA, no root keys</td><td>Prevent</td><td>A stolen root password alone is useless</td></tr>
<tr><td>Force MFA for staff</td><td>Prevent</td><td>Same for every staff account</td></tr>
<tr><td>Least-privilege policy</td><td>Limit</td><td>A compromised account can only touch what it needs</td></tr>
<tr><td>CloudTrail</td><td>Detect / investigate</td><td>Who did what, when, from where</td></tr>
<tr><td>GuardDuty</td><td>Detect</td><td>Flags suspicious activity without anyone reading logs</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> no single control is enough. Prevention fails eventually; limiting damage and detecting quickly is what turns a breach into an incident you can handle.</p></div>""",
 "Mrs. Jepkosgei asks why she can't just change the shared password and be done. Explain in two or three sentences why that leaves the school exposed."),
"blocks": [
{"title": "Investigate: Who Can Get In?", "short": "Investigate",
 "why": "Start with facts. The account summary shows whether root has MFA and access keys; the credential report lists every IAM user, whether they have a password and MFA, and how old their access keys are.",
 "do": """<ol>
<li>Check the account-level summary:</li>
</ol>
<pre>aws iam get-account-summary --query "SummaryMap.{RootMFA:AccountMFAEnabled,RootKeys:AccountAccessKeysPresent,Users:Users}"</pre>
<ol start="2">
<li>Generate and read the credential report:</li>
</ol>
<pre>aws iam generate-credential-report &gt; /dev/null; sleep 5
aws iam get-credential-report --query Content --output text | base64 -d | cut -d, -f1,4,8,9,10 | column -t -s,</pre>""",
 "expected": "<pre>{\n    \"RootMFA\": 0,\n    \"RootKeys\": 0,\n    \"Users\": 1\n}\nuser                password_enabled  mfa_active  access_key_1_active  access_key_1_last_rotated\n&lt;root_account&gt;      not_supported     false       false                N/A</pre><p>Your values depend on your account. <code>RootMFA: 0</code> means the root user has no MFA.</p>",
 "check": "You know whether your root user has MFA and access keys, and which IAM users have no MFA.",
 "evidence": [("doc", "Block 1 - Findings", "List what you found: root MFA status, root access keys, and any users without MFA or with old access keys. Which one worries you most?")]},
{"title": "Lock Down the Root User", "short": "Root",
 "why": "The root user can't be restricted by any policy, so its password is the most valuable secret the school has. Give it MFA and make sure it has no access keys, then stop using it for daily work.",
 "do": """<ol>
<li>Sign in as root. Open your account name (top right) → <strong>Security credentials</strong>.</li>
<li>Under <strong>Multi-factor authentication (MFA)</strong>, choose <strong>Assign MFA device</strong> → name it <code>root-phone</code> → <strong>Authenticator app</strong>, scan the QR code and enter two consecutive codes.</li>
<li>Under <strong>Access keys</strong>, if any root access key exists, deactivate and delete it.</li>
<li>Back in CloudShell, confirm:</li>
</ol>
<pre>aws iam get-account-summary --query "SummaryMap.{RootMFA:AccountMFAEnabled,RootKeys:AccountAccessKeysPresent}"</pre>""",
 "expected": "<pre>{\n    \"RootMFA\": 1,\n    \"RootKeys\": 0\n}</pre>",
 "check": "<code>RootMFA</code> is 1 and <code>RootKeys</code> is 0.",
 "extra": """<div class="warning-card"><strong>⚠️ Don't lock yourself out</strong><p>Save the MFA device on a phone you'll keep, and consider registering a second MFA device (AWS allows several on root). Store the root password in a password manager, not on a sticky note.</p></div>""",
 "evidence": [("shot", "block-2", "the root user's security credentials page showing the MFA device")]},
{"title": "Least Privilege for the Exams Officer (and a Deliberate Bug)", "short": "Least privilege",
 "why": "The exams officer only needs to read and upload result files in one bucket. Today they have <code>AdministratorAccess</code>. Create the user with that broad access first (as the school did), then replace it with a narrow policy and test it with the policy simulator. The first version of the policy has a bug that real administrators make every week.",
 "do": """<ol>
<li>Create the results bucket and the over-privileged user:</li>
</ol>
<pre>RESULTS=shule-results-$ACCT
aws s3api create-bucket --bucket $RESULTS $( [ "$REGION" != us-east-1 ] &amp;&amp; echo --create-bucket-configuration LocationConstraint=$REGION )
aws iam create-user --user-name exams-officer
aws iam attach-user-policy --user-name exams-officer --policy-arn arn:aws:iam::aws:policy/AdministratorAccess</pre>
<ol start="2">
<li>Write the narrow policy, swap it in, and remove admin:</li>
</ol>
<pre>cat &gt; exams.json &lt;&lt;EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":"s3:ListBucket","Resource":"arn:aws:s3:::$RESULTS"},
 {"Effect":"Allow","Action":["s3:GetObject","s3:PutObject"],"Resource":"arn:aws:s3:::$RESULTS"}
]}
EOF
aws iam put-user-policy --user-name exams-officer --policy-name ExamsResults --policy-document file://exams.json
aws iam detach-user-policy --user-name exams-officer --policy-arn arn:aws:iam::aws:policy/AdministratorAccess</pre>
<ol start="3">
<li>Simulate the officer uploading a results file, and deleting the bucket:</li>
</ol>
<pre>simulate() { aws iam simulate-principal-policy --policy-source-arn arn:aws:iam::$ACCT:user/exams-officer \\
  --action-names "$1" --resource-arns "$2" --query "EvaluationResults[].[EvalActionName,EvalDecision]" --output text; }
simulate s3:PutObject arn:aws:s3:::$RESULTS/results/form4-2026.csv
simulate s3:DeleteBucket arn:aws:s3:::$RESULTS</pre>""",
 "expected": "<pre>s3:PutObject    implicitDeny\ns3:DeleteBucket implicitDeny</pre>",
 "check": "Deleting the bucket is denied, as it should be. But uploading a result is <strong>also</strong> denied. Fix it before moving on.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: why is PutObject denied?</strong><p>Bucket actions (like <code>s3:ListBucket</code>) apply to the bucket ARN, <code>arn:aws:s3:::bucket</code>. Object actions (<code>GetObject</code>, <code>PutObject</code>) apply to object ARNs, <code>arn:aws:s3:::bucket/key</code>. The second statement names only the bucket, so it matches no object. Narrow it to the <code>results/</code> folder:</p>
<pre>sed -i "/PutObject/s|$RESULTS\\"|$RESULTS/results/*\\"|" exams.json
cat exams.json
aws iam put-user-policy --user-name exams-officer --policy-name ExamsResults --policy-document file://exams.json
simulate s3:PutObject arn:aws:s3:::$RESULTS/results/form4-2026.csv
simulate s3:PutObject arn:aws:s3:::$RESULTS/finance/salaries.csv</pre>
<p>Now uploads to <code>results/</code> are <code>allowed</code> and uploads to <code>finance/</code> stay <code>implicitDeny</code>.</p></div>""",
 "manager": "Mrs. Jepkosgei asks: \"If the exams officer's password is stolen, what can the thief do now?\" Answer with what the simulator showed: read and upload files in results/, nothing else.",
 "evidence": [("doc", "Block 3 - The ARN bug", "Explain the bug in one sentence, and say why it's better to find it in the simulator than when the officer is uploading results on deadline day.")]},
{"title": "Force MFA for Staff", "short": "Force MFA",
 "why": "Telling people to turn on MFA doesn't work; a policy does. This policy, based on AWS's published example, denies almost every action unless the request was made with MFA, while still letting a user sign in and set up their own MFA device.",
 "do": """<ol>
<li>Create the policy and a <code>staff</code> group that uses it, and add the officer:</li>
</ol>
<pre>cat &gt; force-mfa.json &lt;&lt;'EOF'
{"Version":"2012-10-17","Statement":[{
 "Sid":"DenyAllExceptMFASetupWithoutMFA","Effect":"Deny",
 "NotAction":["iam:CreateVirtualMFADevice","iam:EnableMFADevice","iam:GetUser","iam:ListMFADevices",
              "iam:ListVirtualMFADevices","iam:ResyncMFADevice","iam:ChangePassword","sts:GetSessionToken"],
 "Resource":"*",
 "Condition":{"BoolIfExists":{"aws:MultiFactorAuthPresent":"false"}}}]}
EOF
aws iam create-group --group-name staff
aws iam put-group-policy --group-name staff --policy-name ForceMFA --policy-document file://force-mfa.json
aws iam add-user-to-group --group-name staff --user-name exams-officer</pre>
<ol start="2">
<li>Simulate an upload without MFA and with MFA:</li>
</ol>
<pre>for mfa in false true; do
  aws iam simulate-principal-policy --policy-source-arn arn:aws:iam::$ACCT:user/exams-officer \\
    --action-names s3:PutObject --resource-arns arn:aws:s3:::$RESULTS/results/form4-2026.csv \\
    --context-entries "ContextKeyName=aws:MultiFactorAuthPresent,ContextKeyValues=$mfa,ContextKeyType=boolean" \\
    --query "EvaluationResults[0].EvalDecision" --output text
done</pre>""",
 "expected": "<pre>explicitDeny\nallowed</pre>",
 "check": "Without MFA the upload is <code>explicitDeny</code>; with MFA it is <code>allowed</code>.",
 "evidence": [("shot", "block-4", "the two simulator results")]},
{"title": "Record Everything with CloudTrail", "short": "CloudTrail",
 "why": "CloudTrail's event history only shows the last 90 days in one Region, and nobody can be sure it's untouched. A trail that covers all Regions and writes to S3 with log file validation is the school's tamper-evident record of who did what.",
 "do": """<ol>
<li>Create the log bucket and let CloudTrail (and only this trail) write to it:</li>
</ol>
<pre>aws s3api create-bucket --bucket $BUCKET $( [ "$REGION" != us-east-1 ] &amp;&amp; echo --create-bucket-configuration LocationConstraint=$REGION )
TRAIL_ARN=arn:aws:cloudtrail:$REGION:$ACCT:trail/shule-trail
cat &gt; trail-bucket.json &lt;&lt;EOF
{"Version":"2012-10-17","Statement":[
 {"Sid":"AclCheck","Effect":"Allow","Principal":{"Service":"cloudtrail.amazonaws.com"},"Action":"s3:GetBucketAcl",
  "Resource":"arn:aws:s3:::$BUCKET","Condition":{"StringEquals":{"aws:SourceArn":"$TRAIL_ARN"}}},
 {"Sid":"Write","Effect":"Allow","Principal":{"Service":"cloudtrail.amazonaws.com"},"Action":"s3:PutObject",
  "Resource":"arn:aws:s3:::$BUCKET/AWSLogs/$ACCT/*",
  "Condition":{"StringEquals":{"s3:x-amz-acl":"bucket-owner-full-control","aws:SourceArn":"$TRAIL_ARN"}}}]}
EOF
aws s3api put-bucket-policy --bucket $BUCKET --policy file://trail-bucket.json</pre>
<ol start="2">
<li>Create the trail and start it:</li>
</ol>
<pre>aws cloudtrail create-trail --name shule-trail --s3-bucket-name $BUCKET --is-multi-region-trail --enable-log-file-validation
aws cloudtrail start-logging --name shule-trail
aws cloudtrail get-trail-status --name shule-trail --query "{Logging:IsLogging}"</pre>
<ol start="3">
<li>Look up recent sign-ins in the event history (this works even before the trail's first files arrive):</li>
</ol>
<pre>aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=ConsoleLogin \\
  --max-results 5 --query "Events[].{Time:EventTime,User:Username}" --output table</pre>""",
 "expected": "<pre>{\n    \"Logging\": true\n}</pre><p>The sign-in table shows your own console sign-ins. Within about 15 minutes, files start appearing under <code>s3://$BUCKET/AWSLogs/</code>.</p>",
 "check": "<code>shule-trail</code> is logging, covers all Regions and has log file validation on.",
 "evidence": [("shot", "block-5", "the trail status and the ConsoleLogin event table")]},
{"title": "Let GuardDuty Watch", "short": "GuardDuty",
 "why": "Nobody at Shule Bora will read CloudTrail logs every morning. GuardDuty analyses them automatically and raises findings for things like sign-ins from unusual locations or instances talking to crypto-mining pools. Sample findings let you see what an alert looks like without a real attack.",
 "do": """<ol>
<li>Turn on GuardDuty in this Region (the 30-day trial starts now):</li>
</ol>
<pre>DET=$(aws guardduty create-detector --enable --query DetectorId --output text 2&gt;/dev/null || aws guardduty list-detectors --query "DetectorIds[0]" --output text)
echo "Detector $DET"</pre>
<ol start="2">
<li>Create sample findings for a suspicious console sign-in and for crypto-mining, then list them:</li>
</ol>
<pre>aws guardduty create-sample-findings --detector-id $DET \\
  --finding-types "UnauthorizedAccess:IAMUser/ConsoleLoginSuccess.B" "CryptoCurrency:EC2/BitcoinTool.B!DNS"
sleep 10
aws guardduty list-findings --detector-id $DET --query FindingIds --output text | xargs \\
  aws guardduty get-findings --detector-id $DET --query "Findings[].[Severity,Type,Title]" --output table --finding-ids</pre>""",
 "expected": "<pre>|  5.0 |  UnauthorizedAccess:IAMUser/ConsoleLoginSuccess.B | ... |\n|  8.0 |  CryptoCurrency:EC2/BitcoinTool.B!DNS               | ... |</pre><p>Sample findings are marked as samples in the console, so they're never mistaken for real ones.</p>",
 "check": "GuardDuty is enabled and shows the two sample findings with their severity.",
 "evidence": [("doc", "Block 6 - Who gets the alert?", "GuardDuty findings sit in the console unless someone is told. Who at Shule Bora should be notified, how (email or SMS), and for which severity?")]},
],
"cost": {
 "rows": [("IAM, credential report, policy simulator", "This lab", "$0.00"),
          ("CloudTrail: one trail of management events", "This lab", "$0.00 (first copy is free)"),
          ("S3: a few MB of logs", "One day", "&lt; $0.01"),
          ("GuardDuty", "30-day free trial", "$0.00 if deleted at Clean-Up; afterwards charged by volume of events")],
 "note": "For a small account like Shule Bora's, CloudTrail costs nothing beyond pennies of storage, and GuardDuty after its trial is typically a few dollars a month. Compare that with the cost of 300 students' exam results being altered or leaked, and of not being able to say what happened.",
 "prompt": "Estimate what these controls would cost Shule Bora per month after the GuardDuty trial, and argue whether it's worth it."},
"debrief": [
 "Why can't an IAM policy restrict the root user, and what does that mean for how root should be used?",
 "Your first exams policy denied uploads. What would have happened if you'd tested it on deadline day instead of in the simulator?",
 "The ForceMFA policy uses BoolIfExists. What could go wrong if it used Bool instead, for requests that don't carry the MFA key at all?",
 "CloudTrail records events; GuardDuty interprets them. Why do you need both?",
],
"brief": "Write a short note to Mrs. Jepkosgei answering her two questions: could someone get in now, and if they tried, would the school know?",
"arch_so_far": """ Shule Bora AWS account
 ├─ Root: MFA, no access keys
 ├─ staff group: ForceMFA
 ├─ exams-officer: ExamsResults (results/ only), no admin
 ├─ CloudTrail shule-trail: all Regions, validated, S3 bucket
 └─ GuardDuty: enabled (sample findings reviewed)""",
"learned": "You learned how to audit an account with the credential report, secure the root user, write and test least-privilege IAM policies with the policy simulator (including the bucket-ARN versus object-ARN mistake), enforce MFA with a condition key, create a multi-Region CloudTrail trail with a correctly scoped bucket policy, and read GuardDuty findings.",
"write_before": ("Your Consultant Summary", "Summarise for the school what was wrong, what you changed, and the two or three things they must keep doing (for example: never share logins, review GuardDuty findings weekly).", "you can't prove from the past whether this morning's sign-in was an attacker, because nothing was being recorded before today."),
"stretch": ("Get Alerted on Root Sign-Ins", "<p>Create an SNS topic with your email address subscribed, then an EventBridge rule that matches CloudTrail <code>ConsoleLogin</code> events where <code>userIdentity.type</code> is <code>Root</code>, targeting the topic. Sign in as root and confirm the email arrives. Then turn on IAM Access Analyzer (free for external access) and see whether anything in the account is shared outside it.</p>"),
"cleanup": ([
 "Delete GuardDuty in this Region: <code>aws guardduty delete-detector --detector-id $DET</code>",
 "Stop and delete the trail: <code>aws cloudtrail delete-trail --name shule-trail</code>",
 "Empty and delete both buckets: <code>aws s3 rb s3://$BUCKET --force</code> and <code>aws s3 rb s3://$RESULTS --force</code>",
 "Remove the officer from the group, delete their inline policy, then delete the user and group: <code>aws iam remove-user-from-group --group-name staff --user-name exams-officer; aws iam delete-user-policy --user-name exams-officer --policy-name ExamsResults; aws iam delete-user --user-name exams-officer; aws iam delete-group-policy --group-name staff --policy-name ForceMFA; aws iam delete-group --group-name staff</code>",
 "<strong>Keep root MFA on.</strong> That one stays for good.",
], "<code>aws guardduty list-detectors</code> returns an empty list and <code>aws cloudtrail describe-trails</code> doesn't show shule-trail.", "GuardDuty is per Region: if you turned it on in more than one Region, delete the detector in each."),
"next": ("Explore Another Category", "You've secured code and an account. Try Kubernetes next: run an app on a cluster and watch it heal itself.", "kubernetes-lab-1.html", "Start Kubernetes Lab 1 →"),
}
