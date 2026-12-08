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
}
