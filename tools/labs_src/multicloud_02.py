LAB = {
"provider": "multicloud", "num": 2,
"title": "The Backups That Lived Next to the Thing They Protect",
"description": "A scenario-based multicloud lab: use Terraform to build versioned storage on AWS and Google Cloud, back up across clouds with rclone, fix the label rules that break the first apply, survive a simulated ransomware attack and prove every file came back.",
"eyebrow": "Foundational plan • Multicloud • Terraform &amp; Cross-Cloud Backup",
"hero": "A freight company kept its backups in the same cloud account as its documents, so one stolen password could destroy both. Use Terraform to put the backups in a different cloud, survive a ransomware drill, and prove with checksums that nothing was lost.",
"maps_to": "HashiCorp Terraform Associate, AWS Certified Solutions Architect – Associate and Google Associate Cloud Engineer: infrastructure as code, object storage, versioning and backup design",
"time": "90–105 Minutes", "cost_meta": "Free tools; cloud storage costs a few cents (under $0.10), or $0 on free credits", "level": "Foundational",
"builds_on": "Multicloud Lab 1, where you hosted one site on two clouds by hand. Today you describe both clouds in code instead, and the copy goes in one direction only: from the primary to the backup.",
"prep": [
 "An AWS account with the AWS CLI signed in (<code>aws sts get-caller-identity</code> works)",
 "A Google Cloud project with billing enabled (the free trial's credits are enough) and the gcloud CLI signed in",
 "<a href=\"https://developer.hashicorp.com/terraform/install\" target=\"_blank\" rel=\"noopener\">Terraform</a> 1.5 or newer and <a href=\"https://rclone.org/install/\" target=\"_blank\" rel=\"noopener\">rclone</a> (both free and open source). A GitHub Codespace works well",
 "💰 Cost: <strong>a few cents</strong>. The tools are free. You store about 20 small files in each cloud and copy them across a few times, which costs well under $0.10, and $0 if you're on Google Cloud's free trial credits. Run the clean-up at the end",
 "About 1 hour 45 minutes",
],
"before_start": ("Install the Tools and Sign In to Both Clouds", """<p>On macOS: <code>brew install terraform rclone</code>. On Linux, WSL or a Codespace:</p>
<pre>sudo apt-get update &amp;&amp; sudo apt-get install -y unzip
curl -fsSL https://rclone.org/install.sh | sudo bash
# Terraform: follow the apt instructions on developer.hashicorp.com/terraform/install
terraform version &amp;&amp; rclone version | head -1</pre>
<p>Then give Terraform and rclone credentials for both clouds. Google tools read <em>Application Default Credentials</em>, which is a separate sign-in from <code>gcloud auth login</code>:</p>
<pre>aws sts get-caller-identity --query Account --output text
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default login
gcloud services enable storage.googleapis.com</pre>
<div class="info-card"><p>💡 In a Codespace or Cloud Shell without a browser, add <code>--no-launch-browser</code> to the <code>application-default login</code> command and follow the link it prints.</p></div>"""),
"context": ("Why Backups Belong Somewhere Else", [
 "A backup protects you only if whatever destroys the original can't destroy the backup too. For years that meant tapes taken off-site. In the cloud, the equivalent danger is the <strong>account</strong>: if an attacker gets administrator access, or the account is suspended, every bucket and snapshot in it is at risk together. Modern ransomware gangs look for backups first and delete them before encrypting anything.",
 "The classic <strong>3-2-1 rule</strong> says: keep 3 copies of your data, on 2 different kinds of storage, with 1 copy somewhere else. Putting the off-site copy in a different cloud provider, with different credentials, is a cheap way to meet it. <strong>Infrastructure as code</strong> tools such as Terraform let you describe both clouds in one set of files, so the setup is reviewable and repeatable.",
]),
"scenario": ("Mizigo Freight's Near Miss", [
 "Mizigo Freight moves containers from the port of Mombasa to Kampala and Kigali. Every delivery note, invoice and customs form is scanned into an S3 bucket. Its \"backup\" is a nightly copy to a second bucket in the same AWS account.",
 "Last month a competitor's AWS account was taken over through a leaked access key. The attackers deleted the backup buckets first, then encrypted the documents and demanded payment. Mizigo's operations director, Halima Abdalla, realised Mizigo would have been in exactly the same position.",
 "Halima's request: <em>\"I want a copy of our documents that someone who breaks into our AWS account can't touch. Build it so we can recreate it from code, test that we can really restore, and show me the proof.\"</em>",
]),
"mission": ("Back Up Across Clouds, Then Prove It", "Write one Terraform configuration that creates a versioned S3 bucket on AWS and a versioned Cloud Storage bucket on Google Cloud (and fix the label rules that break the first apply), load Mizigo's documents and record their checksums, back them up across clouds with rclone, survive a ransomware drill by restoring older versions, and automate the nightly backup with a check."),
"decide": [
 "Why must the backup be out of reach of the credentials that protect the original?",
 "Why should a backup job copy files but never delete them?",
 "What does versioning add, and why isn't S3 versioning in the same account enough?",
 "How do you prove a restore is complete, rather than assume it?",
],
"services": ("Tools and Services", [
 "<strong>Terraform</strong>: describes infrastructure in <code>.tf</code> files; <em>providers</em> (aws, google) translate it into each cloud's API calls, and <em>state</em> records what exists.",
 "<strong>Amazon S3 with versioning</strong>: the primary document store; versioning keeps older copies of overwritten files.",
 "<strong>Google Cloud Storage with Object Versioning</strong>: the backup store in another provider, with a lifecycle rule that removes old versions after 30 days.",
 "<strong>Tags and labels</strong>: AWS <em>tags</em> and Google <em>labels</em> both mark resources for cost reports, but follow different rules.",
 "<strong>rclone</strong>: a free command-line tool that copies and checks files between 70+ storage services, including S3 and Cloud Storage.",
 "<strong>sha256sum</strong>: computes a fingerprint of each file, so you can prove a restored file is byte-for-byte the original.",
], "Azure Blob Storage works the same way as either side: rclone and Terraform both support it. AWS also offers AWS Backup with cross-account copies; that's a good alternative when a second provider isn't wanted."),
"glossary": [
 "<strong>Infrastructure as code (IaC)</strong>: creating infrastructure from version-controlled files instead of by clicking",
 "<strong>Provider</strong>: a Terraform plugin for one platform's API",
 "<strong>State</strong>: Terraform's record of the resources it manages",
 "<strong>Object versioning</strong>: keeping previous versions of an object when it's overwritten or deleted",
 "<strong>Generation</strong>: Google Cloud Storage's number for one version of an object",
 "<strong>Checksum (hash)</strong>: a short fingerprint calculated from a file's bytes; any change gives a different value",
 "<strong>RPO and RTO</strong>: how much data you can afford to lose, and how long a restore may take",
],
"architecture": """ main.tf (one Terraform configuration, two providers)
   │
   ├─ AWS eu-west-1 ── S3 bucket mizigo-docs-xxxxxx (versioning, tags) ── docs/ (19 files)
   │                                   │
   │                       rclone copy (one way, never deletes)
   │                                   ▼
   └─ Google Cloud africa-south1 ── GCS bucket mizigo-backup-xxxxxx
                                       (Object Versioning, lifecycle: old versions 30 days,
                                        public access prevented, labels)
 manifest.sha256 ── the proof: every restored file must match""",
"before_build": ("Where Should the Backup Live?", """<table>
<thead><tr><th></th><th>Same bucket, versioning</th><th>Another bucket, same account</th><th>Another cloud, other credentials</th></tr></thead>
<tbody>
<tr><td>Accidental overwrite</td><td>Recoverable</td><td>Recoverable</td><td>Recoverable</td></tr>
<tr><td>Region outage</td><td>Lost while it lasts</td><td>Depends on region</td><td>Recoverable</td></tr>
<tr><td>Stolen AWS admin key</td><td>Lost</td><td>Lost</td><td>Recoverable</td></tr>
<tr><td>Extra cost</td><td>Old versions only</td><td>Second copy</td><td>Second copy + data transfer</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> a backup's independence matters more than its location. Different credentials and a one-way copy are what keep it safe.</p></div>""",
 "Explain to Halima why the competitor's backups didn't save them, and which single design decision would have."),
"blocks": [
{"title": "Describe Both Clouds in Terraform", "short": "Terraform",
 "why": "Writing both buckets as code means anyone can review exactly how the backup is protected, and rebuild it if needed. One configuration can use several providers: Terraform simply talks to each cloud's API.",
 "do": """<ol>
<li>Create the project folder and the configuration:</li>
</ol>
<pre>mkdir -p ~/mizigo/infra &amp;&amp; cd ~/mizigo/infra
cat &gt; main.tf &lt;&lt;'EOF'
terraform {
  required_providers {
    aws    = { source = "hashicorp/aws", version = "&gt;= 5.0" }
    google = { source = "hashicorp/google", version = "&gt;= 5.0" }
    random = { source = "hashicorp/random", version = "&gt;= 3.0" }
  }
}

variable "gcp_project" { type = string }

provider "aws" {
  region = "eu-west-1"
}
provider "google" {
  project = var.gcp_project
  region  = "africa-south1"
}

resource "random_id" "suffix" { byte_length = 3 }

locals {
  tags = { Project = "MizigoDocs", Owner = "Operations", CostCentre = "OPS-01" }
}

resource "aws_s3_bucket" "primary" {
  bucket        = "mizigo-docs-${random_id.suffix.hex}"
  force_destroy = true
  tags          = local.tags
}
resource "aws_s3_bucket_versioning" "primary" {
  bucket = aws_s3_bucket.primary.id
  versioning_configuration { status = "Enabled" }
}

resource "google_storage_bucket" "backup" {
  name                        = "mizigo-backup-${random_id.suffix.hex}"
  location                    = "AFRICA-SOUTH1"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
  labels                      = local.tags
  versioning { enabled = true }
  lifecycle_rule {
    condition { days_since_noncurrent_time = 30 }
    action { type = "Delete" }
  }
}

output "s3_bucket" { value = aws_s3_bucket.primary.bucket }
output "gcs_bucket" { value = google_storage_bucket.backup.name }
EOF
echo "gcp_project = \\"$(gcloud config get-value project)\\"" &gt; terraform.tfvars
terraform init
terraform validate</pre>""",
 "expected": "<pre>Initializing provider plugins...\n- Installing hashicorp/aws v…\n- Installing hashicorp/google v…\n- Installing hashicorp/random v…\nTerraform has been successfully initialized!\nSuccess! The configuration is valid.</pre>",
 "check": "<code>terraform validate</code> prints <code>Success! The configuration is valid.</code>",
 "evidence": [("doc", "Block 1 - Two providers, one file", "What does each provider block do, and why does the configuration use one shared set of tags?")]},
{"title": "Apply It (and Fix the Label Rules)", "short": "Apply",
 "why": "<code>validate</code> only checks the file's syntax. Each cloud checks its own rules when Terraform actually creates something. AWS tags allow capital letters; Google Cloud labels don't. This is the deliberate debug moment.",
 "do": """<ol>
<li>Look at the plan, then apply it:</li>
</ol>
<pre>terraform plan
terraform apply</pre>
<p>Type <code>yes</code> when asked.</p>""",
 "expected": "<pre>random_id.suffix: Creation complete after 0s [id=…]\naws_s3_bucket.primary: Creation complete after 2s [id=mizigo-docs-3fa91c]\naws_s3_bucket_versioning.primary: Creation complete after 2s\n╷\n│ Error: googleapi: Error 400: Invalid argument., invalid\n│   with google_storage_bucket.backup,</pre>",
 "check": "The AWS bucket is created, but the Google bucket fails with an error about an invalid argument (the exact wording varies by provider version). Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: tags and labels follow different rules</strong>
<pre>terraform state list</pre>
<p>Terraform kept the AWS resources it created: a failed apply is <em>partial</em>, and the next one carries on from the state. The Google bucket failed because label keys and values may only contain <strong>lowercase</strong> letters, numbers, underscores and hyphens, and <code>Project = \"MizigoDocs\"</code> breaks that. Convert the shared tags for Google, then apply again:</p>
<pre>sed -i 's|labels                      = local.tags|labels                      = { for k, v in local.tags : lower(k) =&gt; lower(v) }|' main.tf
grep 'labels' main.tf
terraform apply
terraform output</pre>
<p>On macOS use <code>sed -i ''</code>. This time the plan shows only the Google bucket to add.</p></div>""",
 "evidence": [("doc", "Block 2 - The label error", "What did the error tell you, why did the AWS bucket still get created, and how did you fix it once for every label?"), ("shot", "block-2", "terraform output showing both bucket names")]},
{"title": "Load Mizigo's Documents and Record the Proof", "short": "Documents",
 "why": "Before backing up anything, record a checksum of every original file. After the drill, these fingerprints are how you'll prove the restore is complete and nothing was quietly corrupted.",
 "do": """<ol>
<li>Save the bucket names and rclone's settings in one file you can reload later. rclone reads remotes from environment variables, using the same credentials as the AWS CLI and Terraform:</li>
</ol>
<pre>cd ~/mizigo
cat &gt; env.sh &lt;&lt;EOF
export S3=$(terraform -chdir=infra output -raw s3_bucket)
export GCS=$(terraform -chdir=infra output -raw gcs_bucket)
export RCLONE_CONFIG_S3_TYPE=s3
export RCLONE_CONFIG_S3_PROVIDER=AWS
export RCLONE_CONFIG_S3_ENV_AUTH=true
export RCLONE_CONFIG_S3_REGION=eu-west-1
export RCLONE_CONFIG_GCS_TYPE="google cloud storage"
export RCLONE_CONFIG_GCS_ENV_AUTH=true
export RCLONE_CONFIG_GCS_BUCKET_POLICY_ONLY=true
EOF
source env.sh &amp;&amp; echo "$S3 -&gt; $GCS"</pre>
<ol start="2">
<li>Create the sample documents, record their checksums and upload them to the primary bucket:</li>
</ol>
<pre>mkdir -p docs
for i in $(seq -w 1 12); do
  printf "Delivery note DN-2026-%s\\nRoute: Mombasa to Kampala\\nContainer: MSKU%s7731\\nReceived in good order\\n" $i $i &gt; docs/delivery-note-$i.txt
done
for i in $(seq -f %02g 1 6); do
  printf "Invoice INV-%s\\nCustomer: Ziwa Traders\\nAmount: KES %s,500\\n" $i $((10#$i * 12)) &gt; docs/invoice-$i.txt
done
printf "id,container,status\\n1,MSKU017731,delivered\\n2,MSKU027731,in transit\\n" &gt; docs/shipments.csv
(cd docs &amp;&amp; sha256sum * &gt; ../manifest.sha256)
wc -l manifest.sha256
aws s3 cp docs s3://$S3/docs/ --recursive --only-show-errors
rclone lsf s3:$S3/docs | wc -l</pre>""",
 "expected": "<pre>mizigo-docs-3fa91c -&gt; mizigo-backup-3fa91c\n19 manifest.sha256\n19</pre>",
 "check": "The manifest has 19 lines and rclone lists 19 files in the S3 bucket.",
 "extra": """<div class="info-card"><p>💡 On macOS, <code>sha256sum</code> may be missing: use <code>shasum -a 256</code> in its place (and <code>shasum -a 256 -c</code> later).</p></div>""",
 "evidence": [("doc", "Block 3 - Why checksums?", "Why record checksums before the first backup, and what would you be unable to prove without them?")]},
{"title": "Back Up Across Clouds", "short": "Backup",
 "why": "The backup copies from AWS to Google Cloud. It uses <code>rclone copy</code>, not <code>rclone sync</code>: <code>sync</code> makes the destination match the source exactly, which means a ransomware deletion in AWS would be faithfully repeated in the backup the next night.",
 "do": """<ol>
<li>Run the first backup and check it:</li>
</ol>
<pre>rclone copy s3:$S3/docs gcs:$GCS/docs --checksum -v 2&gt;&amp;1 | tail -3
rclone check s3:$S3/docs gcs:$GCS/docs --one-way</pre>
<ol start="2">
<li>Look at the backup from Google's side, including each file's generation number:</li>
</ol>
<pre>gcloud storage ls gs://$GCS/docs/ | wc -l
gcloud storage ls --all-versions gs://$GCS/docs/invoice-01.txt</pre>""",
 "expected": "<pre>INFO  : Transferred:   19 / 19, 100%\nNOTICE: S3 bucket mizigo-docs-3fa91c path docs: 0 differences found\nNOTICE: S3 bucket mizigo-docs-3fa91c path docs: 19 matching files\n19\ngs://mizigo-backup-3fa91c/docs/invoice-01.txt#1765191234567890</pre>",
 "check": "<code>rclone check</code> reports <code>0 differences found</code> and <code>19 matching files</code>.",
 "manager": "Halima asks why the backup doesn't just mirror the bucket. Because a mirror copies mistakes and attacks too. A one-way copy that never deletes, plus versioning, means the backup only ever gains history.",
 "evidence": [("shot", "block-4", "rclone check showing 19 matching files and 0 differences")]},
{"title": "Ransomware Drill: Restore Every File", "short": "Drill",
 "why": "Now the attack. The \"attackers\" encrypt three files and delete the rest, and the nightly backup runs before anyone notices. Even <code>copy</code> overwrites the good backups of the encrypted files. Versioning is what saves you: the originals are still there as older generations.",
 "do": """<ol>
<li>Simulate the attack, then the nightly backup that runs afterwards:</li>
</ol>
<pre>for f in invoice-01.txt invoice-02.txt shipments.csv; do
  echo "ENCRYPTED BY KUFULI. PAY 2 BTC TO RECOVER" | aws s3 cp - s3://$S3/docs/$f
done
aws s3 rm s3://$S3/docs/ --recursive --exclude "invoice-0[12].txt" --exclude "shipments.csv" --only-show-errors
rclone lsf s3:$S3/docs
rclone copy s3:$S3/docs gcs:$GCS/docs --checksum
gcloud storage cat gs://$GCS/docs/invoice-01.txt</pre>""",
 "expected": "<pre>invoice-01.txt\ninvoice-02.txt\nshipments.csv\nENCRYPTED BY KUFULI. PAY 2 BTC TO RECOVER</pre>",
 "check": "Only three files remain in S3, and the current backup of <code>invoice-01.txt</code> is the encrypted one. Recover below.",
 "extra": """<div class="debug-card"><strong>🔍 Recover: older generations still hold the originals</strong>
<pre>gcloud storage ls --all-versions gs://$GCS/docs/invoice-01.txt</pre>
<p>There are two generations: the original and the encrypted one. Copy the oldest generation of each damaged file back over the live version, then restore the whole folder to AWS and check every file against the manifest:</p>
<pre>for f in invoice-01.txt invoice-02.txt shipments.csv; do
  old=$(gcloud storage ls --all-versions gs://$GCS/docs/$f | sort -t'#' -k2 -n | head -1)
  gcloud storage cp "$old" gs://$GCS/docs/$f
done
rclone copy gcs:$GCS/docs s3:$S3/docs --checksum
rm -rf restored &amp;&amp; rclone copy s3:$S3/docs restored
(cd restored &amp;&amp; sha256sum -c ../manifest.sha256) | tail -4
(cd restored &amp;&amp; sha256sum -c --quiet ../manifest.sha256) &amp;&amp; echo "ALL 19 FILES VERIFIED"</pre></div>""",
 "evidence": [("doc", "Block 5 - The restore", "List the steps of your restore in order, how long it took, and how the manifest proves it's complete."), ("shot", "block-5", "the ALL 19 FILES VERIFIED line")]},
{"title": "Automate the Nightly Backup and Check for Drift", "short": "Automate",
 "why": "A backup nobody checks will fail silently one day. The nightly job should copy, verify, and log a clear result. And because the buckets are code, <code>terraform plan</code> can show whether anyone has changed them by hand since.",
 "do": """<ol>
<li>Write the backup job:</li>
</ol>
<pre>cat &gt; backup.sh &lt;&lt;'EOF'
#!/usr/bin/env bash
# Nightly Mizigo backup: AWS S3 -&gt; Google Cloud Storage. Copies, never deletes.
set -uo pipefail
source "$HOME/mizigo/env.sh"
LOG="$HOME/mizigo/backup.log"
stamp() { date -u +%Y-%m-%dT%H:%M:%SZ; }
if rclone copy "s3:$S3/docs" "gcs:$GCS/docs" --checksum 2&gt;&gt;"$LOG" &amp;&amp; \\
   rclone check "s3:$S3/docs" "gcs:$GCS/docs" --one-way 2&gt;&gt;"$LOG"; then
  echo "$(stamp) OK backup verified" &gt;&gt; "$LOG"
else
  echo "$(stamp) FAILED see errors above" &gt;&gt; "$LOG"; exit 1
fi
EOF
chmod +x backup.sh &amp;&amp; ./backup.sh &amp;&amp; tail -1 backup.log</pre>
<ol start="2">
<li>Schedule it for 01:30 every night (on a server you'd use cron or a scheduled job; this shows the line), then check the buckets haven't drifted from the code:</li>
</ol>
<pre>echo "30 1 * * * $HOME/mizigo/backup.sh"
terraform -chdir=infra plan -detailed-exitcode; echo "plan exit code: $?"</pre>""",
 "expected": "<pre>2026-12-08T09:41:07Z OK backup verified\n30 1 * * * /home/you/mizigo/backup.sh\nNo changes. Your infrastructure matches the configuration.\nplan exit code: 0</pre>",
 "check": "The log's last line says <code>OK backup verified</code> and <code>terraform plan</code> exits with code 0 (no drift).",
 "extra": """<div class="info-card"><p>💡 <strong>Finish the independence.</strong> In production, the backup job runs with a Google service account that can only <em>create</em> objects in this bucket (the <code>roles/storage.objectCreator</code> role), and a read-only AWS role. Then a stolen key on either side can't delete the backup. Plan exit code 2 would mean someone changed a bucket by hand.</p></div>""",
 "evidence": [("doc", "Block 6 - Monitoring the backup", "How would Halima find out if the backup failed tonight? What would you add so she's told without reading a log?")]},
],
"cost": {
 "rows": [("Terraform and rclone", "Free, open source", "$0.00"),
          ("Amazon S3 (eu-west-1)", "19 small files plus old versions, a few hundred requests", "Under $0.01"),
          ("Google Cloud Storage (africa-south1)", "19 small files plus old versions and soft-deleted copies", "Under $0.01"),
          ("Data transfer AWS → Google", "Under 1 MB, a few times", "Under $0.01 (AWS includes 100 GB free out per month)")],
 "note": "At Mizigo's real size, say 200 GB of scans, a second copy in Cloud Storage is roughly $4 to $5 a month, plus transfer for new files only. Paying a ransom, or losing customs records, costs far more. The tools in this lab are free; the Foundational plan pays for the lab guidance, checks and certificate, not for cloud usage.",
 "prompt": "Estimate the monthly cost of backing up 200 GB to another cloud, and compare it with a week of Mizigo being unable to prove deliveries or send invoices."},
"debrief": [
 "Why did the backup use rclone copy instead of sync, and what still went wrong in the drill?",
 "Why is S3 versioning in the same account not enough on its own?",
 "What did the label error teach you about writing one configuration for two clouds?",
 "What are Mizigo's RPO and RTO with a nightly backup and the restore you practised?",
],
"brief": "Explain to Halima, in four or five sentences, where the backup now lives, why an attacker in the AWS account can't destroy it, what the drill proved, and what should be done next.",
"arch_so_far": """ infra/main.tf ── Terraform: aws + google + random providers
   ├─ S3 mizigo-docs-xxxxxx: versioning, tags Project/Owner/CostCentre
   └─ GCS mizigo-backup-xxxxxx: versioning, 30-day lifecycle for old versions,
                                public access prevented, lowercase labels
 backup.sh ── rclone copy (one way) + rclone check ── backup.log
 manifest.sha256 ── 19 checksums, verified after the restore""",
"learned": "You learned how to manage two cloud providers from one Terraform configuration, why AWS tags and Google labels need different formats, how to back up across clouds with rclone, why a backup must copy and never mirror deletions, how versioning lets you recover overwritten files, and how to prove a restore with checksums.",
"write_before": ("Your Consultant Summary", "Summarise for Halima what you built, how the drill went, what the checksums proved, and the next steps to make the backup fully independent.", "this lab used your own credentials for both clouds; in production the backup job needs its own narrowly scoped identities, or a stolen key could still reach the backup."),
"stretch": ("Lock the Backup Against Deletion", "<p>Object versioning protects against overwrites, but someone with enough rights can still delete old versions. Look up Cloud Storage <em>bucket retention policies</em> and <em>Bucket Lock</em>. Note that a bucket can't use a retention policy and Object Versioning together, so design it on a new bucket with Terraform: a 7-day retention policy (not locked, so you can still clean up), then try to delete a file with <code>gcloud storage rm</code> and read the error. Write down when you'd lock it permanently and why that decision can't be undone.</p>"),
"cleanup": (["Destroy both buckets and everything in them: <code>terraform -chdir=infra destroy</code> (type <code>yes</code>)", "Remove the Application Default Credentials if you don't need them: <code>gcloud auth application-default revoke</code>", "Delete the local folder if you're finished: <code>rm -rf ~/mizigo</code>"],
 "<code>terraform -chdir=infra state list</code> prints nothing, and neither bucket appears in <code>aws s3 ls</code> or <code>gcloud storage ls</code>.", "Both buckets use <code>force_destroy = true</code> so the destroy can remove their files and old versions. Never set that on a real backup bucket."),
"next": ("AI Lab 1: The Clinic Inbox Nobody Can Keep Up With", "A clinic gets hundreds of patient messages a day and urgent ones get buried. You'll train a small text classifier with free tools, measure it honestly and tune it so urgent messages are almost never missed.", "ai-lab-1.html", "Continue to AI Lab 1 →"),
}
