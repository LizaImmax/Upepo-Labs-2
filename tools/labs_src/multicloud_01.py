BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/multicloud/twiga-site"
LAB = {
"provider": "multicloud", "num": 1,
"title": "One Brochure Site, Two Clouds",
"description": "A free scenario-based multicloud lab: host the same static website on Amazon S3 and Azure Storage, fix the public access block that stops the S3 copy, compare both copies, and build a health check that actually notices an outage.",
"eyebrow": "Free • Multicloud • Static Hosting on AWS and Azure",
"hero": "A safari company lost a week of bookings when its only web host went down in peak season. Put the same site on two clouds, prove both copies are identical, and write the health check that decides where visitors go when one of them fails.",
"maps_to": "AWS Certified Cloud Practitioner and Microsoft Azure Fundamentals (AZ-900): storage, static website hosting, public access controls and availability",
"time": "60–75 Minutes", "cost_meta": "Free within the AWS and Azure free tiers (a few cents at most outside them)", "level": "Foundational",
"builds_on": "Nothing: this is the first Multicloud lab. If you've done the AWS or Azure storage labs, today you'll do the same job on both side by side.",
"prep": [
 "An AWS account with the AWS CLI signed in (<code>aws sts get-caller-identity</code> works)",
 "An Azure account with the Azure CLI signed in (<code>az account show</code> works). The <a href=\"https://shell.azure.com\" target=\"_blank\" rel=\"noopener\">Azure Cloud Shell</a> has it ready, and the AWS CloudShell has the AWS CLI",
 "A terminal with <code>bash</code> and <code>curl</code> (macOS, Linux, WSL or a free GitHub Codespace)",
 "💰 Cost: <strong>free</strong> for new accounts. Both sites together are under 10 KB; S3 and Azure Storage charge fractions of a cent for that much storage and traffic, and both are inside the free tiers",
 "About 1 hour 15 minutes",
],
"before_start": ("Check Both Clouds Answer", """<p>Run these two commands. Each should print your account, not an error. If one fails, sign in first with <code>aws configure</code> (or <code>aws sso login</code>) and <code>az login</code>.</p>
<pre>aws sts get-caller-identity --query Account --output text
az account show --query "{name:name, id:id}" -o table</pre>
<div class="info-card"><p>💡 Working in two browser Cloud Shells instead? That's fine: do the AWS blocks in AWS CloudShell and the Azure blocks in Azure Cloud Shell, and copy the two site URLs into a note as you go.</p></div>"""),
"context": ("Why Two Clouds?", [
 "Every cloud provider has outages. They're rare, but when a region or a service fails, every customer who depends only on it goes down together. Running the same workload on two providers is called <strong>multicloud</strong>; it protects against a provider-wide problem, a billing or account lock-out, and being stuck with one vendor's prices.",
 "Multicloud also has costs: two sets of tools, two security models and twice the things to keep in sync. The best place to start is with something simple and static, like a brochure site, where keeping two copies identical is easy and the benefit is obvious.",
]),
"scenario": ("Twiga Trails' Lost Week", [
 "Twiga Trails Safaris runs small-group safaris from Arusha. Almost all its bookings start on its brochure site, a few pages listing trips and a WhatsApp number.",
 "Last August, the small hosting company the site lived on had a storage failure. The site was down for six days in the middle of migration season. The owner, Neema Lyimo, estimates the company lost at least 20 bookings.",
 "Neema's request: <em>\"I never want one company's bad week to be my bad week again. Put the site in two places, make sure both are always the same, and tell me how we'd know if one of them broke.\"</em>",
]),
"mission": ("Two Copies, One Truth", "Host Twiga Trails' site as an Amazon S3 static website (and fix the public access block that stops it), host the same files as an Azure Storage static website, prove the two copies are identical, run an outage drill that exposes a bug in the health check, and release version 1.1 to both clouds with one script."),
"decide": [
 "What does each cloud call the same idea (a bucket of files served as a website)?",
 "Why does a new S3 bucket refuse to be public, and when is it right to allow it?",
 "How would you prove two copies of a site are the same?",
 "What does a health check need to look at to tell a working site from a broken one?",
],
"services": ("The Same Job on Two Clouds", [
 "<strong>Amazon S3 static website hosting</strong>: serves files from an S3 bucket over HTTP at a <code>s3-website</code> address.",
 "<strong>S3 Block Public Access</strong>: settings, on by default for new buckets, that stop any bucket policy or ACL from making objects public.",
 "<strong>Bucket policy</strong>: a JSON document on the bucket saying who may do what to its objects.",
 "<strong>Azure Storage static website</strong>: serves files from a special <code>$web</code> container in a storage account over HTTPS at a <code>web.core.windows.net</code> address.",
 "<strong>Resource group</strong>: Azure's folder for related resources, which makes clean-up one command.",
 "<strong>Health check</strong>: a regular request that decides whether a copy is working, used by DNS failover services to choose where visitors go.",
], "Google Cloud Storage can host the same site from a bucket too. This lab uses AWS and Azure because their free tiers make it cost nothing, and because their defaults differ in an instructive way."),
"glossary": [
 "<strong>Static site</strong>: plain HTML, CSS and images, with no server code, so any file host can serve it",
 "<strong>Multicloud</strong>: running a workload on more than one cloud provider",
 "<strong>Endpoint</strong>: the address a service answers on",
 "<strong>HTTP status code</strong>: the number a server returns: 200 OK, 403 Forbidden, 404 Not Found",
 "<strong>Failover</strong>: switching visitors from a failed copy to a healthy one",
 "<strong>Exit code</strong>: the number a command returns to the shell; 0 means success",
 "<strong>Drift</strong>: two copies that were meant to be identical slowly becoming different",
],
"architecture": """ Your terminal
   ├─ build.sh → dist-aws/ and dist-azure/ (same files, footer says where they're served from)
   │
   ├─ AWS (eu-west-1)
   │    └─ S3 bucket twiga-site-NNNN  ── static website ── http://…s3-website-eu-west-1.amazonaws.com
   │         bucket policy: public read of objects (after relaxing Block Public Access)
   │
   ├─ Azure (South Africa North)
   │    └─ resource group twiga-rg
   │         └─ storage account twigaNNNN ── $web container ── https://…web.core.windows.net
   │
   └─ healthcheck.sh ── checks the primary, then the secondary ── prints where visitors should go""",
"before_build": ("Where Should Neema's Site Live?", """<table>
<thead><tr><th></th><th>One small host</th><th>One cloud</th><th>Two clouds</th></tr></thead>
<tbody>
<tr><td>Survives that host failing</td><td>No</td><td>Usually (it's spread over several data centres)</td><td>Yes</td></tr>
<tr><td>Survives a provider-wide outage or account lock-out</td><td>No</td><td>No</td><td>Yes</td></tr>
<tr><td>Things to keep in sync</td><td>1</td><td>1</td><td>2 (needs a release script)</td></tr>
<tr><td>Cost for a brochure site</td><td>A few dollars a month</td><td>Cents</td><td>Cents</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> for a static site, a second cloud costs almost nothing. The real work is keeping the copies identical and knowing when one breaks.</p></div>""",
 "Explain to Neema which of her risks one cloud fixes, which only a second cloud fixes, and what new work two clouds create."),
"blocks": [
{"title": "Download the Site and Build Two Copies", "short": "Build",
 "why": "Both clouds must serve the same files. A tiny build step makes one copy per cloud from the same source, changing only the footer line that says where it's served from, so later you can see which cloud answered.",
 "do": """<ol>
<li>Download the site and the health check script, and choose unique names for this lab (S3 bucket names are global across all AWS accounts):</li>
</ol>
<pre>mkdir -p ~/twiga/site &amp;&amp; cd ~/twiga
curl -fsSL -o site/index.html """ + BASE + """/index.html
curl -fsSL -o site/404.html """ + BASE + """/404.html
curl -fsSLO """ + BASE + """/healthcheck.sh &amp;&amp; chmod +x healthcheck.sh
cat &gt; vars.sh &lt;&lt;EOF
export BUCKET=twiga-site-$(date +%s)
export SA=twiga$(date +%s)
export RG=twiga-rg
export AWS_REGION=eu-west-1
EOF
source vars.sh &amp;&amp; cat vars.sh</pre>
<ol start="2">
<li>Write the build script and build version 1.0:</li>
</ol>
<pre>cat &gt; build.sh &lt;&lt;'EOF'
#!/usr/bin/env bash
# Usage: ./build.sh VERSION   Builds dist-aws/ and dist-azure/ from site/.
set -euo pipefail
for cloud in aws azure; do
  rm -rf "dist-$cloud" &amp;&amp; mkdir "dist-$cloud"
  cp site/404.html "dist-$cloud/"
  sed -e "s/&gt;VERSION&lt;/&gt;$1&lt;/" -e "s/&gt;PROVIDER&lt;/&gt;$cloud&lt;/" site/index.html &gt; "dist-$cloud/index.html"
done
echo "Built version $1"
EOF
chmod +x build.sh &amp;&amp; ./build.sh 1.0
grep -h 'Site version' dist-*/index.html</pre>
<div class="info-card"><p>💡 Opened a new terminal later? Run <code>cd ~/twiga &amp;&amp; source vars.sh</code> to get your names back.</p></div>""",
 "expected": "<pre>Built version 1.0\n&lt;footer&gt;Site version &lt;span id=\"version\"&gt;1.0&lt;/span&gt; · served from &lt;span id=\"served\"&gt;aws&lt;/span&gt;&lt;/footer&gt;\n&lt;footer&gt;Site version &lt;span id=\"version\"&gt;1.0&lt;/span&gt; · served from &lt;span id=\"served\"&gt;azure&lt;/span&gt;&lt;/footer&gt;</pre>",
 "check": "You have <code>dist-aws/</code> and <code>dist-azure/</code>, both showing version 1.0, and <code>vars.sh</code> holds your bucket and storage account names.",
 "evidence": [("doc", "Block 1 - One source, two copies", "Why build both copies from one source folder instead of editing each cloud's files by hand?")]},
{"title": "Host It on Amazon S3 (and Fix the 403)", "short": "S3",
 "why": "An S3 bucket can serve files as a website. But since 2023 every new bucket has Block Public Access switched on, so a website made from it answers 403 Forbidden until you deliberately allow public reads. This is the deliberate debug moment.",
 "do": """<ol>
<li>Create the bucket, turn on website hosting and upload the AWS copy:</li>
</ol>
<pre>aws s3 mb s3://$BUCKET --region $AWS_REGION
aws s3 website s3://$BUCKET --index-document index.html --error-document 404.html
aws s3 sync dist-aws/ s3://$BUCKET/
export AWS_URL="http://$BUCKET.s3-website-$AWS_REGION.amazonaws.com"
echo "export AWS_URL=$AWS_URL" &gt;&gt; vars.sh
curl -s -o /dev/null -w "%{http_code}\\n" $AWS_URL/</pre>
<ol start="2">
<li>It answers <code>403</code>: nobody is allowed to read the objects. Add a bucket policy allowing anyone to read (not list, not write) them:</li>
</ol>
<pre>cat &gt; policy.json &lt;&lt;EOF
{"Version": "2012-10-17",
 "Statement": [{"Sid": "PublicReadSiteFiles", "Effect": "Allow", "Principal": "*",
   "Action": "s3:GetObject", "Resource": "arn:aws:s3:::$BUCKET/*"}]}
EOF
aws s3api put-bucket-policy --bucket $BUCKET --policy file://policy.json</pre>""",
 "expected": "<pre>make_bucket: twiga-site-1765190000\nupload: dist-aws/index.html to s3://twiga-site-1765190000/index.html\n403\nAn error occurred (AccessDenied) when calling the PutBucketPolicy operation: User: … is not authorized to perform: s3:PutBucketPolicy … because public policies are blocked by the BlockPublicPolicy block public access setting.</pre>",
 "check": "The site answers <code>403</code> and the policy is refused because of <code>BlockPublicPolicy</code>. Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: Block Public Access is doing its job</strong>
<pre>aws s3api get-public-access-block --bucket $BUCKET</pre>
<p>All four settings are <code>true</code>. They exist because public buckets have leaked a great deal of private data. Here the files are a public brochure, so it's right to relax the block <em>for this bucket only</em>, then apply the policy:</p>
<pre>aws s3api delete-public-access-block --bucket $BUCKET
aws s3api put-bucket-policy --bucket $BUCKET --policy file://policy.json
curl -s -o /dev/null -w "%{http_code}\\n" $AWS_URL/
curl -s $AWS_URL/ | grep 'Site version'</pre>
<p>Still refused? Your whole account has Block Public Access on (<code>aws s3control get-public-access-block --account-id $(aws sts get-caller-identity --query Account --output text)</code>). In an account used only for learning you can turn that off too; in a company account, ask whoever owns it. Never relax it for a bucket that holds anything private.</p></div>""",
 "evidence": [("doc", "Block 2 - Why the 403?", "What blocked the policy, why is that the default, and why is it acceptable to relax it for this bucket?"), ("shot", "block-2", "the S3 site in a browser")]},
{"title": "Host the Same Files on Azure Storage", "short": "Azure",
 "why": "Azure's equivalent is a storage account with the static website feature, which serves a special container called <code>$web</code>. Notice the differences: Azure serves the site over HTTPS, and the <code>$web</code> container is public for website reads without opening the rest of the account.",
 "do": """<ol>
<li>Create a resource group and a storage account (names must be 3–24 lowercase letters and numbers):</li>
</ol>
<pre>az group create -n $RG -l southafricanorth -o none
az storage account create -n $SA -g $RG -l southafricanorth \\
  --sku Standard_LRS --kind StorageV2 --allow-blob-public-access false -o none</pre>
<ol start="2">
<li>Turn on the static website and upload the Azure copy:</li>
</ol>
<pre>az storage blob service-properties update --account-name $SA \\
  --static-website --index-document index.html --404-document 404.html -o none
az storage blob upload-batch --account-name $SA -s dist-azure -d '$web' --overwrite -o none
export AZ_URL=$(az storage account show -n $SA -g $RG --query primaryEndpoints.web -o tsv)
echo "export AZ_URL=$AZ_URL" &gt;&gt; vars.sh
curl -s -o /dev/null -w "%{http_code}\\n" $AZ_URL
curl -s $AZ_URL | grep 'Site version'</pre>
<div class="info-card"><p>💡 The CLI may warn that no credentials were given and that it will use the account key. That's expected for this lab. In a team you'd grant yourself the <em>Storage Blob Data Contributor</em> role and add <code>--auth-mode login</code>. If the account name is taken, edit <code>SA</code> in <code>vars.sh</code>, run <code>source vars.sh</code> and try again.</p></div>""",
 "expected": "<pre>200\n&lt;footer&gt;Site version &lt;span id=\"version\"&gt;1.0&lt;/span&gt; · served from &lt;span id=\"served\"&gt;azure&lt;/span&gt;&lt;/footer&gt;</pre>",
 "check": "The Azure URL answers <code>200</code> and its footer says <code>azure</code>.",
 "manager": "Neema asks why Azure \"just worked\" when AWS needed a fix. Both are safe by default: Azure keeps the account private and makes only the <code>$web</code> container readable as a website, while S3 makes you open the bucket deliberately.",
 "evidence": [("shot", "block-3", "the Azure site in a browser, showing the https address")]},
{"title": "Prove the Two Copies Match", "short": "Compare",
 "why": "\"I uploaded the same files\" isn't proof. Download both copies and compare them; the only difference should be the line that names the cloud. Then check the parts visitors notice but nobody tests: error pages and content types.",
 "do": """<ol>
<li>Compare the pages each cloud serves:</li>
</ol>
<pre>curl -s $AWS_URL/ &gt; served-aws.html
curl -s $AZ_URL &gt; served-azure.html
diff served-aws.html served-azure.html</pre>
<ol start="2">
<li>Check the missing-page behaviour and the content type on both:</li>
</ol>
<pre>for u in $AWS_URL/ $AZ_URL; do
  echo "== $u"
  curl -s -o /dev/null -w "missing page: %{http_code}\\n" ${u}no-such-trip
  curl -sI $u | grep -i '^content-type'
done</pre>""",
 "expected": "<pre>25c25\n&lt; &lt;footer&gt;Site version … served from &lt;span id=\"served\"&gt;aws&lt;/span&gt;&lt;/footer&gt;\n---\n&gt; &lt;footer&gt;Site version … served from &lt;span id=\"served\"&gt;azure&lt;/span&gt;&lt;/footer&gt;\n== http://twiga-site-….s3-website-eu-west-1.amazonaws.com/\nmissing page: 404\nContent-Type: text/html\n== https://twiga….z1.web.core.windows.net/\nmissing page: 404\nContent-Type: text/html</pre>",
 "check": "<code>diff</code> shows only the footer line, both clouds return <code>404</code> for a missing page, and both send <code>text/html</code>.",
 "evidence": [("doc", "Block 4 - Proof of sameness", "Paste the diff output and explain why it proves the copies match. What could make them drift apart over time?")]},
{"title": "Outage Drill: the Health Check That Lied", "short": "Drill",
 "why": "A failover is only as good as the check that triggers it. Use AWS as the primary and Azure as the secondary, break the primary on purpose, and see whether the check notices. It won't, at first.",
 "do": """<ol>
<li>Read <code>healthcheck.sh</code>, then run it while both copies are healthy:</li>
</ol>
<pre>cat healthcheck.sh
./healthcheck.sh $AWS_URL/ $AZ_URL</pre>
<ol start="2">
<li>Simulate an outage on AWS by removing the bucket policy (visitors now get 403), then run the check again:</li>
</ol>
<pre>aws s3api delete-bucket-policy --bucket $BUCKET
curl -s -o /dev/null -w "%{http_code}\\n" $AWS_URL/
./healthcheck.sh $AWS_URL/ $AZ_URL</pre>""",
 "expected": "<pre>08:14:02 PRIMARY healthy   -&gt; send visitors to http://twiga-site-….s3-website-eu-west-1.amazonaws.com/\n403\n08:14:09 PRIMARY healthy   -&gt; send visitors to http://twiga-site-….s3-website-eu-west-1.amazonaws.com/</pre>",
 "check": "The site answers 403, yet the health check still says the primary is healthy. Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: an answer isn't a healthy answer</strong>
<pre>curl -s -o /dev/null $AWS_URL/; echo "exit code: $?"
curl -fs -o /dev/null $AWS_URL/; echo "exit code: $?"</pre>
<p><code>curl</code> succeeds whenever the server replies, even if the reply is 403 or 500. <code>-f</code> makes it fail on HTTP errors. A good check also confirms the page is really Twiga's (a misconfigured host can return 200 with someone else's page). Replace the <code>check</code> function:</p>
<pre>sed -i 's|curl -s -o /dev/null --max-time 5 "$1"|curl -fs --max-time 5 "$1" \\| grep -q "Twiga Trails"|' healthcheck.sh
grep -A2 '^check()' healthcheck.sh
./healthcheck.sh $AWS_URL/ $AZ_URL
aws s3api put-bucket-policy --bucket $BUCKET --policy file://policy.json
./healthcheck.sh $AWS_URL/ $AZ_URL</pre>
<p>On macOS use <code>sed -i ''</code>. You should see <code>PRIMARY DOWN -&gt; fail over</code>, then <code>PRIMARY healthy</code> once the policy is back.</p></div>""",
 "evidence": [("doc", "Block 5 - The drill", "What did the first check miss, how did you fix it, and what else could a health check look for?"), ("shot", "block-5", "the fixed check reporting PRIMARY DOWN and then PRIMARY healthy")]},
{"title": "Release Version 1.1 to Both Clouds", "short": "Release",
 "why": "Two copies stay identical only if every release goes to both, every time. One script that builds, uploads to both clouds and verifies the result makes that the easy path. <code>--delete</code> removes files that no longer exist in the source, so old pages don't linger on one cloud.",
 "do": """<ol>
<li>Write the release script:</li>
</ol>
<pre>cat &gt; release.sh &lt;&lt;'EOF'
#!/usr/bin/env bash
# Usage: ./release.sh VERSION   Builds, uploads to both clouds, verifies.
set -euo pipefail
source ./vars.sh
./build.sh "$1"
aws s3 sync dist-aws/ "s3://$BUCKET/" --delete --cache-control "max-age=60"
az storage blob upload-batch --account-name "$SA" -s dist-azure -d '$web' \\
  --overwrite --content-cache-control "max-age=60" -o none 2&gt;/dev/null
for u in "$AWS_URL/" "$AZ_URL"; do
  got=$(curl -fs "$u" | grep -o 'id="version"&gt;[^&lt;]*' | cut -d'&gt;' -f2)
  [ "$got" = "$1" ] &amp;&amp; echo "OK   $u is on $1" || { echo "FAIL $u is on '$got'"; exit 1; }
done
EOF
chmod +x release.sh</pre>
<ol start="2">
<li>Change a price in the source (prices went up for next season) and release 1.1:</li>
</ol>
<pre>sed -i 's/From \\$780/From $820/' site/index.html
./release.sh 1.1</pre>""",
 "expected": "<pre>Built version 1.1\nupload: dist-aws/index.html to s3://twiga-site-…/index.html\nOK   http://twiga-site-….s3-website-eu-west-1.amazonaws.com/ is on 1.1\nOK   https://twiga….z1.web.core.windows.net/ is on 1.1</pre>",
 "check": "Both lines say <code>OK</code> and both copies show the $820 price.",
 "extra": """<div class="info-card"><p>💡 <strong>The last piece is automatic failover.</strong> Visitors reach the site through one domain name, and a DNS service with health checks (Amazon Route 53 failover records, Azure Traffic Manager or Cloudflare Load Balancing) switches that name to the healthy copy. Those cost a few dollars a month and need a domain, so this free lab stops at the check that would drive them.</p></div>""",
 "evidence": [("doc", "Block 6 - One release, two clouds", "Paste the release output. What would go wrong if someone uploaded a change to only one cloud?")]},
],
"cost": {
 "rows": [("Amazon S3 storage and requests", "2 files, under 10 KB, a few hundred requests", "$0.00 (free tier) or under $0.01"),
          ("Azure Storage (LRS) and requests", "2 files, under 10 KB, a few hundred requests", "$0.00 (free account) or under $0.01"),
          ("Data out to the internet", "A few hundred KB", "$0.00 (both include free monthly data out)")],
 "note": "Hosting a brochure site on two clouds costs cents a month. Adding DNS failover adds roughly $1 to $5 a month. Twiga Trails' six-day outage cost at least 20 bookings, each worth hundreds of dollars.",
 "prompt": "Work out what one day of downtime in migration season costs Twiga Trails, and compare it with a year of running two copies plus DNS failover."},
"debrief": [
 "S3 refused your public policy and Azure didn't need one. What does each design protect against?",
 "Your first health check passed while visitors saw 403. What did that teach you about testing monitoring?",
 "What could make the two copies drift apart, and which part of your setup prevents it?",
 "Which risks does two clouds not protect against (for example, a mistake in the site itself)?",
],
"brief": "Explain to Neema, in four or five sentences, where her site now lives, how you know both copies match, how an outage would be detected, and what she'd need to buy for visitors to be switched automatically.",
"arch_so_far": """ site/ ── build.sh ──┬─ dist-aws/   ── S3 bucket twiga-site-NNNN (website, public read of objects only)
                    └─ dist-azure/ ── storage account twigaNNNN, $web container (HTTPS)
 release.sh: build → upload to both → verify the version on both
 healthcheck.sh: curl -f + content check, primary AWS, secondary Azure""",
"learned": "You learned how to host a static website on Amazon S3 and Azure Storage, why S3 Block Public Access exists and how to relax it safely for one bucket, how to prove two deployments match, why a health check must test the status and content of a reply, and how to release to two clouds with one script.",
"write_before": ("Your Consultant Summary", "Summarise for Neema what you built, how you proved both copies match, what the outage drill showed, and the next step towards automatic failover.", "both copies come from the same source, so a mistake in the site itself would be published to both clouds at once; two clouds protect against provider failures, not human ones."),
"stretch": ("Give Visitors HTTPS on AWS Too", "<p>The S3 website address is HTTP only. Put an Amazon CloudFront distribution in front of the bucket (it's in the AWS free tier), using an Origin Access Control so the bucket can go back to fully private with Block Public Access switched on again. Update <code>AWS_URL</code> and confirm <code>healthcheck.sh</code> and <code>release.sh</code> still pass. What extra step does a release now need? (Hint: CloudFront caches pages.)</p>"),
"cleanup": (["Delete the S3 bucket and everything in it: <code>aws s3 rb s3://$BUCKET --force</code>", "Delete the Azure resource group: <code>az group delete -n $RG --yes --no-wait</code>", "If you turned off account-level Block Public Access in AWS, turn it back on"],
 "<code>aws s3 ls | grep twiga</code> prints nothing and <code>az group exists -n twiga-rg</code> prints <code>false</code> (after a few minutes).", "Keep <code>build.sh</code>, <code>release.sh</code> and <code>healthcheck.sh</code>: they work for any static site."),
"next": ("Multicloud Lab 2: The Backups That Lived Next to the Thing They Protect", "A logistics company keeps its backups in the same cloud account as its data. You'll use Terraform to build storage on AWS and Google Cloud, copy backups across, survive a simulated ransomware attack and restore everything.", "multicloud-lab-2.html", "Continue to Multicloud Lab 2 →"),
}
