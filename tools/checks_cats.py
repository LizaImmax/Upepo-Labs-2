"""Check My Work for the category labs (Security, Kubernetes, Multicloud, AI,
Data, DevOps, APIs, Salesforce). Same format as checks_src.py, which merges
CATS into CHECKS. Most of these labs run on the learner's own computer, so
the checks are paste checks of command output."""

CATS = {
    # ------------------------------------------------------------- Security
    "security-lab-1": [
        {"id": "hook", "block": 5, "mode": "paste",
         "title": "The pre-commit hook is installed and executable",
         "command": "ls -l .git/hooks/pre-commit && cat .git/hooks/pre-commit",
         "rules": [
             {"re": r"^-rwx", "flags": "m", "hint": "The hook isn't executable. Run chmod +x .git/hooks/pre-commit (Block 5)."},
             {"re": r"gitleaks\s+git\s+--pre-commit", "hint": "The hook doesn't run gitleaks on staged changes (Block 5)."},
         ]},
        {"id": "clean", "block": 6, "mode": "paste",
         "title": "The full history scan is clean",
         "command": "gitleaks git . -v 2>&1 | tail -n 3; cat .gitleaksignore",
         "rules": [
             {"re": r"no leaks found", "hint": "gitleaks still finds leaks. Rewrite history and record the fixture in .gitleaksignore (Block 6)."},
             {"re": r"tests/fixtures/sample\.env:aws-access-token", "hint": ".gitleaksignore should list the reviewed fixture finding."},
             {"not": r"\.env:aws-access-token|config\.js:github-pat", "hint": "Only the fixture should be allowlisted, not the real leaks."},
         ]},
    ],
    "security-lab-2": [
        {"id": "root", "block": 2, "mode": "paste",
         "title": "The root user has MFA and no access keys",
         "command": "aws iam get-account-summary --query \"SummaryMap.{RootMFA:AccountMFAEnabled,RootKeys:AccountAccessKeysPresent}\"",
         "rules": [
             {"re": r'"RootMFA"\s*:\s*1', "hint": "Root MFA isn't on (Block 2)."},
             {"re": r'"RootKeys"\s*:\s*0', "hint": "The root user still has an access key. Delete it (Block 2)."},
         ]},
        {"id": "least-privilege", "block": 3, "mode": "paste",
         "title": "The exams officer can upload results and nothing else",
         "command": "aws iam get-user-policy --user-name exams-officer --policy-name ExamsResults --query PolicyDocument; aws iam list-attached-user-policies --user-name exams-officer",
         "rules": [
             {"re": r"arn:aws:s3:::shule-results-\d+/results/\*", "hint": "Object permissions should be scoped to the results/ folder (Block 3)."},
             {"not": r"AdministratorAccess", "hint": "AdministratorAccess is still attached to exams-officer (Block 3)."},
         ]},
        {"id": "trail", "block": 5, "mode": "paste",
         "title": "CloudTrail records every Region, with validation",
         "command": "aws cloudtrail describe-trails --trail-name-list shule-trail --query \"trailList[0].{MultiRegion:IsMultiRegionTrail,Validation:LogFileValidationEnabled}\"; aws cloudtrail get-trail-status --name shule-trail --query IsLogging",
         "rules": [
             {"re": r'"MultiRegion"\s*:\s*true', "hint": "The trail isn't multi-Region (Block 5)."},
             {"re": r'"Validation"\s*:\s*true', "hint": "Log file validation is off (Block 5)."},
             {"re": r"^\s*true\s*$", "flags": "m", "hint": "The trail isn't logging. Run start-logging (Block 5)."},
         ]},
    ],
    # ----------------------------------------------------------- Kubernetes
    "kubernetes-lab-1": [
        {"id": "pull-policy", "block": 3, "mode": "paste",
         "title": "The Deployment uses the local image correctly",
         "command": "kubectl get deployment haraka-api -o jsonpath='{.spec.template.spec.containers[0].image} {.spec.template.spec.containers[0].imagePullPolicy}'",
         "rules": [
             {"re": r"haraka-api:1\.0\s+IfNotPresent", "hint": "Expected image haraka-api:1.0 with imagePullPolicy IfNotPresent (Block 3)."},
         ]},
        {"id": "scaled", "block": 6, "mode": "paste",
         "title": "Four replicas are running version 1.1",
         "command": "kubectl get deployment haraka-api; kubectl get deployment haraka-api -o jsonpath='{.spec.template.spec.containers[0].env}'",
         "rules": [
             {"re": r"haraka-api\s+4/4\s+4\s+4", "hint": "The Deployment isn't 4/4 ready and up to date (Block 6)."},
             {"re": r'"APP_VERSION"\s*,\s*"value"\s*:\s*"1\.1"|"value"\s*:\s*"1\.1"', "hint": "APP_VERSION isn't 1.1 (Block 6)."},
         ]},
    ],
    "kubernetes-lab-2": [
        {"id": "stateful", "block": 4, "mode": "paste",
         "title": "PostgreSQL runs as a StatefulSet with a bound volume",
         "command": "kubectl get statefulset,pvc -n elimu; kubectl get limitrange,resourcequota -n elimu",
         "rules": [
             {"re": r"statefulset\.apps/elimu-db\s+1/1", "hint": "elimu-db isn't 1/1 ready (Block 4)."},
             {"re": r"data-elimu-db-0\s+Bound", "hint": "The claim data-elimu-db-0 isn't Bound (Block 4)."},
             {"re": r"elimu-defaults", "hint": "The LimitRange elimu-defaults is missing (Block 4)."},
             {"re": r"elimu-quota", "hint": "The ResourceQuota elimu-quota is missing (Block 1)."},
         ]},
        {"id": "persisted", "block": 5, "mode": "paste",
         "title": "The students survived deleting the StatefulSet",
         "command": "kubectl get pod elimu-db-0 -n elimu -o jsonpath='{.metadata.creationTimestamp}{\"\\n\"}'; kubectl exec -n elimu elimu-db-0 -- psql -U postgres -d elimu -c \"SELECT name, form FROM students ORDER BY id;\"",
         "rules": [
             {"re": r"Akinyi", "hint": "Akinyi isn't in the students table (Block 5)."},
             {"re": r"Wekesa", "hint": "Wekesa isn't in the students table (Block 5)."},
             {"re": r"\(3 rows\)", "hint": "Expected exactly 3 students."},
         ]},
    ],
    # ------------------------------------------------------------ Multicloud
    "multicloud-lab-1": [
        {"id": "both-up", "block": 3, "mode": "paste",
         "title": "Both copies of the site answer",
         "command": "source vars.sh; for u in $AWS_URL/ $AZ_URL; do curl -s -o /dev/null -w \"%{http_code} $u\\n\" $u; done",
         "rules": [
             {"re": r"200 http://\S+\.s3-website-[a-z0-9-]+\.amazonaws\.com", "hint": "The S3 website doesn't answer 200. Check the public access block and bucket policy (Block 2)."},
             {"re": r"200 https://\S+\.web\.core\.windows\.net", "hint": "The Azure static website doesn't answer 200 (Block 3)."},
         ]},
        {"id": "healthcheck", "block": 5, "mode": "paste",
         "title": "The health check tests the status and the content",
         "command": "grep -A2 '^check()' healthcheck.sh",
         "rules": [
             {"re": r"curl\s+-fs", "hint": "The check should use curl -f so HTTP errors count as failures (Block 5)."},
             {"re": r"grep\s+-q\s+\"?Twiga Trails", "hint": "The check should confirm the page contains Twiga Trails (Block 5)."},
         ]},
        {"id": "released", "block": 6, "mode": "paste",
         "title": "Version 1.1 is live on both clouds",
         "command": "./release.sh 1.1",
         "rules": [
             {"re": r"OK\s+http://\S+amazonaws\.com/? is on 1\.1", "hint": "The AWS copy isn't on 1.1 (Block 6)."},
             {"re": r"OK\s+https://\S+windows\.net/? is on 1\.1", "hint": "The Azure copy isn't on 1.1 (Block 6)."},
             {"not": r"FAIL", "hint": "The release script reported a failure."},
         ]},
    ],
    "multicloud-lab-2": [
        {"id": "labels", "block": 2, "mode": "paste",
         "title": "Both buckets exist, with tags and lowercase labels",
         "command": "cd ~/mizigo && source env.sh && aws s3api get-bucket-versioning --bucket $S3 && gcloud storage buckets describe gs://$GCS --format=\"yaml(labels,versioning)\"",
         "rules": [
             {"re": r'"Status"\s*:\s*"Enabled"', "hint": "S3 versioning isn't enabled (Block 1)."},
             {"re": r"project:\s*mizigodocs", "hint": "The Google bucket should have the lowercase label project: mizigodocs (Block 2)."},
             {"re": r"enabled:\s*true", "hint": "Object Versioning isn't enabled on the Google bucket (Block 1)."},
         ]},
        {"id": "restored", "block": 5, "mode": "paste",
         "title": "Every file was restored and verified",
         "command": "cd ~/mizigo && (cd restored && sha256sum -c ../manifest.sha256) | grep -c ': OK$'; (cd restored && sha256sum -c --quiet ../manifest.sha256) && echo ALL 19 FILES VERIFIED",
         "rules": [
             {"re": r"^19$", "flags": "m", "hint": "Not all 19 files match the manifest yet (Block 5)."},
             {"re": r"ALL 19 FILES VERIFIED", "hint": "The checksum verification didn't pass (Block 5)."},
         ]},
        {"id": "automated", "block": 6, "mode": "paste",
         "title": "The nightly job verifies and there's no drift",
         "command": "cd ~/mizigo && ./backup.sh; tail -1 backup.log; grep -c 'rclone sync' backup.sh; terraform -chdir=infra plan -detailed-exitcode >/dev/null; echo plan exit $?",
         "rules": [
             {"re": r"OK backup verified", "hint": "The last backup run wasn't verified (Block 6)."},
             {"re": r"^0$", "flags": "m", "hint": "backup.sh must not use rclone sync: it would copy deletions to the backup."},
             {"re": r"plan exit 0", "hint": "terraform plan found changes (drift) or failed (Block 6)."},
         ]},
    ],
    # ------------------------------------------------------------------- AI
    "ai-lab-1": [
        {"id": "clean", "block": 2, "mode": "paste",
         "title": "The labels are clean and duplicates are gone",
         "command": "python clean.py",
         "rules": [
             {"re": r"Removed 78 duplicate messages", "hint": "clean.py should drop the 78 resent duplicates (Block 2)."},
             {"re": r"routine\s+288", "hint": "Expected 288 routine messages after cleaning."},
             {"re": r"urgent\s+120", "hint": "Expected 120 urgent messages after cleaning."},
             {"not": r"Urgent|URGENT|Routine|Admin", "flags": "", "hint": "Some labels still have capitals: use .str.strip().str.lower()."},
         ]},
        {"id": "balanced", "block": 4, "mode": "paste",
         "title": "The balanced model catches more urgent messages",
         "command": "python train.py clean.csv --balanced | grep -E 'urgent  |missed'",
         "rules": [
             {"re": r"urgent\s+0\.9\d\s+0\.9[3-9]", "hint": "Urgent recall should be about 0.93 with --balanced (Block 4)."},
             {"re": r"missed \(2\)", "hint": "Expected 2 missed urgent messages (Block 4)."},
         ]},
        {"id": "triage", "block": 6, "mode": "paste",
         "title": "The triage tool flags urgent messages and explains why",
         "command": "python triage.py \"I think I am having a miscarriage\" \"Do you accept SHA cover?\"",
         "rules": [
             {"re": r"URGENT\s+->.*red-flag word 'miscarriage'", "hint": "The red-flag rule should flag the miscarriage message (Block 6)."},
             {"re": r"ADMIN\s+->\s+normal queue", "hint": "The insurance question should go to the normal queue as ADMIN."},
         ]},
    ],
    "ai-lab-2": [
        {"id": "chunks", "block": 3, "mode": "paste",
         "title": "Chunks are whole paragraphs with their heading",
         "command": "grep '^CHUNKER' rag.py; python3 rag.py search \"How long do I have to cancel and get my money back?\" | head -1",
         "rules": [
             {"re": r"CHUNKER\s*=\s*chunk_paragraphs", "hint": "Switch CHUNKER to chunk_paragraphs and re-run ingest (Block 3)."},
             {"re": r"refunds\.md#\d+\s+['\"]Refunds and the router deposit: If you cancel within the first 14 days", "hint": "The top result should be the complete 14-day paragraph. Did you re-run ingest?"},
         ]},
        {"id": "refuse", "block": 5, "mode": "paste",
         "title": "Off-topic questions are refused before the model is asked",
         "command": "grep '^MIN_SCORE' rag.py; python3 rag.py ask \"What is the weather forecast for Mombasa tomorrow?\"",
         "rules": [
             {"re": r"MIN_SCORE\s*=\s*0\.[1-9]", "hint": "Set MIN_SCORE above 0 (Block 5)."},
             {"re": r"not asking the model", "hint": "The weather question should be stopped by MIN_SCORE (Block 5)."},
             {"re": r"I don't know\. I'll pass your question to a member of our team\.", "hint": "The refusal sentence is missing."},
         ]},
        {"id": "eval", "block": 6, "mode": "paste",
         "title": "The evaluation score is at least 9 out of 11",
         "command": "python3 eval.py",
         "rules": [
             {"re": r"Score: (9|10|11)/11", "hint": "The score should be at least 9/11. Investigate each FAIL (Block 6)."},
             {"re": r"PASS\s+What is the weather forecast.*refused", "hint": "The weather question must be refused."},
         ]},
    ],
    # ----------------------------------------------------------------- Data
    "data-lab-1": [
        {"id": "combined", "block": 3, "mode": "paste",
         "title": "All three branches are in one table with real dates",
         "command": "duckdb dawa.duckdb -c \"SELECT branch, count(*) AS rows, min(sale_date) AS first_day, max(sale_date) AS last_day FROM sales GROUP BY branch ORDER BY branch\"",
         "rules": [
             {"re": r"Eldoret\s*│\s*160\s*│\s*2026-11-02\s*│\s*2026-11-22", "hint": "Eldoret should have 160 rows from 2026-11-02 to 2026-11-22 (Block 3)."},
             {"re": r"Nakuru\s*│\s*174", "hint": "Nakuru should have 174 rows (Block 3)."},
             {"re": r"Thika\s*│\s*164\s*│\s*2026-11-02", "hint": "Thika's dates weren't parsed: use strptime(sale_date, '%d %b %Y') (Block 3)."},
         ]},
        {"id": "clean", "block": 4, "mode": "paste",
         "title": "One row per receipt and 12 products",
         "command": "duckdb dawa.duckdb -c \"SELECT count(*) AS rows, count(DISTINCT product) AS products FROM sales_clean\"",
         "rules": [
             {"re": r"│\s*492\s*│\s*12\s*│", "hint": "sales_clean should have 492 rows and 12 products (Block 4)."},
         ]},
        {"id": "checks", "block": 6, "mode": "paste",
         "title": "The rebuilt database passes every check",
         "command": "rm -f dawa.duckdb && duckdb dawa.duckdb < build.sql > /dev/null && duckdb dawa.duckdb < checks.sql",
         "rules": [
             {"re": r"duplicate receipts\s*│\s*0\s*│", "hint": "Duplicate receipts found after rebuilding: is the sales_clean step in build.sql?"},
             {"re": r"dates outside 2-22 Nov\s*│\s*0\s*│", "hint": "Some dates are outside the period."},
             {"not": r"│\s*[1-9]\d*\s*│\s*$", "flags": "m", "hint": "At least one check reports failures."},
         ]},
    ],
    "data-lab-2": [
        {"id": "tests", "block": 3, "mode": "paste",
         "title": "All models and tests pass with day two loaded",
         "command": "dbt build 2>&1 | grep -E 'Done|FAIL'",
         "rules": [
             {"re": r"PASS=11\s+WARN=0\s+ERROR=0\s+SKIP=0", "hint": "dbt build should report PASS=11 with no errors or skips (Block 3)."},
         ]},
        {"id": "dedupe", "block": 4, "mode": "paste",
         "title": "One row per delivery and the correction applied",
         "command": "dbt show --inline \"select count(*) as rows, count(distinct delivery_id) as ids, max(case when delivery_id = 'D00002' then status end) as d00002 from {{ ref('fct_deliveries') }}\"",
         "rules": [
             {"re": r"\|\s*250\s*\|\s*250\s*\|\s*delivered\s*\|", "hint": "Expected 250 rows, 250 IDs and D00002 delivered (Block 4)."},
         ]},
        {"id": "report", "block": 3, "mode": "paste",
         "title": "The report has a returned column",
         "command": "grep -n \"returned\" models/schema.yml models/marts/daily_report.sql; grep -n qualify models/staging/stg_deliveries.sql",
         "rules": [
             {"re": r"schema\.yml:\d+:.*'returned'", "hint": "Add 'returned' to the accepted values in models/schema.yml."},
             {"re": r"daily_report\.sql:\d+:.*status = 'returned'", "hint": "Add the returned column to daily_report.sql."},
             {"re": r"qualify row_number\(\) over \(partition by delivery_id order by loaded_at desc\) = 1", "hint": "Add the QUALIFY line to stg_deliveries.sql."},
         ]},
    ],
}
