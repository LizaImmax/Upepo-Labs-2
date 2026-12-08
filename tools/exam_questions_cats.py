"""Exam-style practice questions for the category labs. Original questions in
the style of the named certifications; not real exam items. Merged into
EXAMS by exam_questions.py. Format: (stem, [A, B, C, D], answer, why)."""

SEC = "CompTIA Security+"
AWS_SEC = "CompTIA Security+ / AWS Certified Security Specialty"
KCNA = "Kubernetes and Cloud Native Associate (KCNA) / CKAD"
CKAD = "Certified Kubernetes Application Developer (CKAD) / CKA"

CAT_EXAMS = {
"security-lab-1.html": (SEC, [
 ("A developer deleted a .env file containing a cloud access key in a later commit, and the repository was pushed to a public host last week. What is the FIRST action to take?",
  ["Rewrite the Git history to remove the file", "Revoke the exposed key and issue a new one", "Make the repository private", "Add .env to .gitignore"],
  "B", "Anyone may already have copied the key. Revoking it is the only action that stops it working; clean-up and prevention come after."),
 ("Which control would MOST effectively stop developers from committing new secrets in the first place?",
  ["A quarterly manual code review", "A pre-commit hook that scans staged changes for secrets", "Encrypting the repository at rest", "A password complexity policy"],
  "B", "A pre-commit hook blocks the secret before it ever enters history, which is cheaper than finding it later."),
 ("A secret scanner flags a value in a unit-test fixture. The team confirms it is a made-up key used only by tests. What is the BEST response?",
  ["Disable the scanner for the whole repository", "Delete the test", "Record the reviewed finding in the scanner's allowlist with a note", "Ignore the warning each time it appears"],
  "C", "Allowlisting the specific, reviewed finding keeps the scanner useful for everything else and documents the decision."),
 ("Where should an application's production API keys be stored?",
  ["In the source code, in a constants file", "In a managed secrets vault, injected at runtime", "In the README so the team can find them", "In a spreadsheet shared with developers"],
  "B", "A vault (such as AWS Secrets Manager, Azure Key Vault or Google Secret Manager) controls and audits access and supports rotation."),
 ("A security engineer installs a pre-commit hook, but a test commit containing a fake token is not blocked and Git shows no error. What is the MOST likely cause?",
  ["The token format is not supported by any scanner", "The hook file is not executable", "Git hooks only run on push", "The repository has no remote"],
  "B", "Git silently skips hook files that aren't executable. Always test a control by trying to trigger it."),
]),
"security-lab-2.html": (AWS_SEC, [
 ("A small organisation shares its AWS root user password among several staff. Which action BEST reduces the risk?",
  ["Create IAM identities for each person, enable MFA on root and stop using root for daily work", "Change the root password monthly", "Delete the root user", "Attach AdministratorAccess to the root user"],
  "A", "Root can't be restricted by policies, so it should be protected with MFA and kept for account-level tasks; people get individual identities."),
 ("An IAM policy allows s3:PutObject with Resource arn:aws:s3:::results-bucket, yet uploads are denied. Why?",
  ["S3 does not support IAM policies", "Object actions need an object ARN such as arn:aws:s3:::results-bucket/*", "PutObject also needs s3:DeleteBucket", "The bucket must be public"],
  "B", "Bucket-level actions use the bucket ARN; object-level actions apply to object ARNs, so the resource must include /* or a prefix."),
 ("Which AWS feature lets an administrator test what a user's policies allow, without performing real actions?",
  ["AWS Trusted Advisor", "The IAM policy simulator", "Amazon Inspector", "AWS Config rules"],
  "B", "The policy simulator evaluates identity policies (and context such as MFA) and returns allowed, implicitDeny or explicitDeny."),
 ("A school must be able to investigate who changed a resource up to a year ago, in any Region. What should it configure?",
  ["CloudTrail event history only", "A multi-Region CloudTrail trail delivering to an S3 bucket", "VPC Flow Logs", "Amazon GuardDuty only"],
  "B", "Event history covers 90 days; a multi-Region trail stores records in S3 for as long as required, with optional log file validation."),
 ("Which service analyses CloudTrail, network and DNS activity to flag suspicious behaviour such as crypto-mining, without managing any software?",
  ["Amazon GuardDuty", "AWS WAF", "AWS Shield Standard", "Amazon Macie"],
  "A", "GuardDuty is managed threat detection that produces findings from AWS log sources."),
]),
"kubernetes-lab-1.html": (KCNA, [
 ("Which Kubernetes object keeps a specified number of identical pods running and replaces them during updates?",
  ["Service", "Deployment", "ConfigMap", "Namespace"],
  "B", "A Deployment manages ReplicaSets to maintain the desired replica count and perform rolling updates."),
 ("Pods behind an app are replaced often and get new IP addresses. How should other workloads reach the app reliably?",
  ["Through a Service that selects the pods by label", "By the pod's IP address", "By the node's hostname", "Through the container image name"],
  "A", "A Service gives a stable name and virtual IP and load-balances across all pods matching its selector."),
 ("A pod shows ImagePullBackOff on a local cluster, although the image was loaded onto the node. The container spec sets imagePullPolicy: Always. What fixes it?",
  ["Increase the pod's memory limit", "Set imagePullPolicy to IfNotPresent, or push the image to a registry", "Delete the Service", "Add a readiness probe"],
  "B", "Always forces a pull from a registry; IfNotPresent uses the image already on the node."),
 ("You delete a pod managed by a Deployment with replicas: 2. What happens?",
  ["The Deployment scales down to 1", "A new pod is created to restore 2 replicas", "The Service is deleted", "Nothing until you run kubectl apply again"],
  "B", "Controllers continuously reconcile actual state with desired state, so a replacement pod is created."),
 ("What does a rolling update provide when you change a Deployment's pod template?",
  ["All pods restart at the same time", "Pods are replaced gradually so the app keeps serving", "The cluster is upgraded", "Old pods are kept forever"],
  "B", "A rolling update replaces pods incrementally, respecting maxUnavailable and maxSurge, and can be undone with kubectl rollout undo."),
]),
"kubernetes-lab-2.html": (CKAD, [
 ("A PostgreSQL pod managed by a Deployment loses its data whenever it restarts. What is the BEST fix in Kubernetes?",
  ["Increase replicas to 3", "Run it as a StatefulSet with a volumeClaimTemplate so each pod has its own persistent volume", "Store the data in a ConfigMap", "Use a NodePort Service"],
  "B", "StatefulSets give pods stable identities and their own PersistentVolumeClaims, so data outlives the pod."),
 ("A namespace has a ResourceQuota on limits.cpu. A StatefulSet whose container declares no resources creates no pods. Why?",
  ["StatefulSets are not allowed in namespaces with quotas", "With a CPU or memory quota, containers must declare limits (or get defaults from a LimitRange)", "The storage class is missing", "The headless Service is missing"],
  "B", "Quota admission rejects pods without the constrained resources; a LimitRange can supply defaults."),
 ("Which statement about Kubernetes Secrets is TRUE by default?",
  ["Values are encrypted with a key only the pod knows", "Values are base64-encoded, so access should be restricted with RBAC and encryption at rest enabled", "Secrets cannot be read with kubectl", "Secrets are stored only on the node running the pod"],
  "B", "Base64 is an encoding, not encryption; protection comes from RBAC, encryption at rest and external secret stores."),
 ("You delete a StatefulSet that used volumeClaimTemplates. What happens to its PersistentVolumeClaims by default?",
  ["They are deleted immediately", "They remain, and a recreated StatefulSet's pods reuse them", "They are converted to ConfigMaps", "They move to the default namespace"],
  "B", "PVCs created from volumeClaimTemplates are retained by default, protecting data from accidental workload deletion."),
 ("How can a pod receive every key in a ConfigMap and a Secret as environment variables without listing each key?",
  ["volumeMounts", "envFrom with configMapRef and secretRef", "initContainers", "A NodePort Service"],
  "B", "envFrom imports all key-value pairs from the referenced ConfigMap or Secret as environment variables."),
]),
}
