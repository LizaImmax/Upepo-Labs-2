"""Check My Work: the checks for each lab.

Each lab has a few checks. A check belongs to a block and is shown after that
block's success card.

mode "paste": the learner runs `command` and pastes the output. Every rule must
hold:
    {"re": pattern, "hint": ...}             the output must match
    {"not": pattern, "hint": ...}            the output must not match
    {"count": pattern, "min": n, "hint": ...} at least n matches
Patterns are JavaScript regular expressions; "flags" adds flags (default "i").

mode "live": the learner enters a public URL and the server fetches it. `host`
(and optional `path`) are regular expressions the URL must match before
anything is fetched. Rules:
    {"status": 200, "hint": ...}             HTTP status
    {"re": pattern, "hint": ...}             body must match
    {"header": name, "re": pattern, "hint": ...}

Paste checks can be faked by someone determined; the portfolio labels them
"checked from pasted output". Live checks are fetched by the server and are
labelled "verified live".

Run `python3 tools/checks.py` after editing.
"""

AWS_S3_SITE = r"^[a-z0-9.-]+\.s3-website[.-][a-z0-9-]+\.amazonaws\.com$"
AWS_EC2_DNS = r"^ec2-\d+-\d+-\d+-\d+\.([a-z0-9-]+\.)?compute(-1)?\.amazonaws\.com$"
AWS_ALB_DNS = r"^[a-z0-9-]+\.[a-z0-9-]+\.elb\.amazonaws\.com$"
CLOUDFRONT = r"^d[a-z0-9]+\.cloudfront\.net$"
AZURE_APP = r"^[a-z0-9-]+\.azurewebsites\.net$"
RUN_APP = r"^[a-z0-9-]+\.[a-z0-9-]+\.run\.app$"

CHECKS = {
    # ------------------------------------------------------------------ AWS
    "lab-1": [
        {"id": "website-config", "block": 6, "mode": "paste",
         "title": "Website hosting has an index page and an error page",
         "command": "aws s3api get-bucket-website --bucket YOUR-BUCKET-NAME",
         "rules": [
             {"re": r'"Suffix"\s*:\s*"index\.html"', "hint": "The index document should be index.html (Block 3)."},
             {"re": r'"ErrorDocument"\s*:\s*\{\s*"Key"\s*:\s*"[^"]+\.html"', "hint": "No error document yet. Set error.html as the error document (Block 6)."},
         ]},
        {"id": "budget", "block": 8, "mode": "paste",
         "title": "A zero-spend budget is watching the account",
         "command": "aws budgets describe-budgets --account-id $(aws sts get-caller-identity --query Account --output text) --query 'Budgets[].{Name:BudgetName,Limit:BudgetLimit.Amount}' --output json",
         "rules": [
             {"re": r'"Name"\s*:\s*"[^"]+"', "hint": "No budgets found. Create the zero-spend budget in Block 8."},
         ]},
        {"id": "live-site", "block": 7, "mode": "live",
         "title": "The website loads from its S3 website endpoint",
         "prompt": "Your S3 website endpoint URL (http://…s3-website…amazonaws.com)",
         "host": AWS_S3_SITE,
         "rules": [
             {"status": 200, "hint": "The endpoint did not return 200. Check the bucket policy (Block 5) and that index.html is uploaded."},
             {"re": r"Fresh meal kits", "hint": "The page loaded but it is not Jiko's landing page. Upload the lab's index.html."},
         ]},
    ],
    "lab-2": [
        {"id": "items", "block": 2, "mode": "paste",
         "title": "The inventory table holds Kahawa's items",
         "command": "aws dynamodb scan --table-name kahawa-inventory --select COUNT --output json",
         "rules": [
             {"re": r'"Count"\s*:\s*([5-9]|[1-9]\d+)\b', "hint": "Fewer than 5 items. Add the inventory items from Block 2."},
         ]},
        {"id": "pitr", "block": 5, "mode": "paste",
         "title": "Point-in-time recovery is on",
         "command": "aws dynamodb describe-continuous-backups --table-name kahawa-inventory --output json",
         "rules": [
             {"re": r'"PointInTimeRecoveryStatus"\s*:\s*"ENABLED"', "hint": "Point-in-time recovery is not enabled yet (Block 5)."},
         ]},
        {"id": "restored", "block": 8, "mode": "paste",
         "title": "The recovery drill restored the table",
         "command": "aws dynamodb scan --table-name kahawa-inventory-restored --select COUNT --output json",
         "rules": [
             {"re": r'"Count"\s*:\s*([1-9]\d*)', "hint": "The restored table is empty or missing. Finish the recovery drill in Block 8."},
         ]},
    ],
    "lab-3": [
        {"id": "versioning", "block": 3, "mode": "paste",
         "title": "Versioning protects the vault",
         "command": "aws s3api get-bucket-versioning --bucket $BUCKET",
         "rules": [
             {"re": r'"Status"\s*:\s*"Enabled"', "hint": "Versioning is not enabled. Turn it on (Block 1) so the overwrite in Block 3 is recoverable."},
         ]},
        {"id": "lifecycle", "block": 4, "mode": "paste",
         "title": "Lifecycle rules move old files to cheaper storage",
         "command": "aws s3api get-bucket-lifecycle-configuration --bucket $BUCKET",
         "rules": [
             {"count": r'"Status"\s*:\s*"Enabled"', "min": 2, "hint": "Expected at least two enabled lifecycle rules (Block 4)."},
             {"re": r'"StorageClass"\s*:\s*"(GLACIER_IR|GLACIER|DEEP_ARCHIVE|STANDARD_IA)"', "hint": "No transition to a cheaper storage class found."},
         ]},
        {"id": "sns", "block": 6, "mode": "paste",
         "title": "The alert email subscription is confirmed",
         "command": "aws sns list-subscriptions --query \"Subscriptions[?contains(TopicArn,'zara-storage-alerts')]\" --output json",
         "rules": [
             {"re": r"zara-storage-alerts", "hint": "No subscription to zara-storage-alerts found (Block 6)."},
             {"not": r"PendingConfirmation", "hint": "The subscription is still pending. Click the link in the confirmation email."},
         ]},
    ],
    "lab-4": [
        {"id": "role", "block": 2, "mode": "paste",
         "title": "The EC2 role exists and EC2 can use it",
         "command": "aws iam get-role --role-name PamojaEC2S3Role --output json",
         "rules": [
             {"re": r"ec2\.amazonaws\.com", "hint": "The role's trust policy does not name ec2.amazonaws.com (Block 2)."},
         ]},
        {"id": "instance", "block": 4, "mode": "paste",
         "title": "The donation server is running with its role attached",
         "command": "aws ec2 describe-instances --filters Name=tag:Name,Values=pamoja-donation-server --query 'Reservations[].Instances[].{State:State.Name,Profile:IamInstanceProfile.Arn}' --output json",
         "rules": [
             {"re": r'"State"\s*:\s*"running"', "hint": "No running instance named pamoja-donation-server (Block 4)."},
             {"re": r'"Profile"\s*:\s*"arn:aws:iam::', "hint": "The instance has no IAM role attached. Attach PamojaEC2S3Role."},
         ]},
        {"id": "live-server", "block": 6, "mode": "live",
         "title": "The donation page is reachable from the internet",
         "prompt": "Your instance's public DNS URL (http://ec2-….compute.amazonaws.com)",
         "host": AWS_EC2_DNS,
         "rules": [
             {"status": 200, "hint": "The server did not answer with 200. Check the security group allows HTTP on port 80 (Block 6)."},
             {"re": r"Pamoja", "hint": "The page loaded but it is not the Pamoja donation page."},
         ]},
    ],
    "lab-5": [
        {"id": "trail", "block": 3, "mode": "paste",
         "title": "CloudTrail records S3 data events",
         "command": "aws cloudtrail get-event-selectors --trail-name pamoja-audit-trail --output json",
         "rules": [
             {"re": r"AWS::S3::Object", "hint": "The trail does not log S3 data events yet (Block 3)."},
         ]},
        {"id": "mfa-policy", "block": 5, "mode": "paste",
         "title": "Developers need MFA to delete",
         "command": "aws iam list-group-policies --group-name pamoja-developers --output json",
         "rules": [
             {"re": r"RequireMFAForDeletion", "hint": "RequireMFAForDeletion is not on the pamoja-developers group (Block 5)."},
         ]},
        {"id": "analyzer", "block": 7, "mode": "paste",
         "title": "IAM Access Analyzer is scanning the account",
         "command": "aws accessanalyzer list-analyzers --output json",
         "rules": [
             {"re": r"pamoja-account-analyzer", "hint": "No analyzer named pamoja-account-analyzer (Block 7)."},
             {"re": r'"status"\s*:\s*"ACTIVE"', "hint": "The analyzer exists but is not ACTIVE yet. Wait a minute and run the command again."},
         ]},
    ],
    "lab-6": [
        {"id": "targets", "block": 7, "mode": "paste",
         "title": "Healthy servers sit behind the load balancer",
         "command": "aws elbv2 describe-target-health --target-group-arn $(aws elbv2 describe-target-groups --names pamoja-portal-tg --query 'TargetGroups[0].TargetGroupArn' --output text) --output json",
         "rules": [
             {"count": r'"State"\s*:\s*"healthy"', "min": 2, "hint": "Fewer than two healthy targets. Check the Auto Scaling group and health check (Blocks 4 and 6)."},
         ]},
        {"id": "asg", "block": 6, "mode": "paste",
         "title": "The Auto Scaling group spans more than one zone",
         "command": "aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names pamoja-portal-asg --query 'AutoScalingGroups[0].{Min:MinSize,Max:MaxSize,AZs:AvailabilityZones}' --output json",
         "rules": [
             {"count": r'"[a-z]{2}-[a-z]+-\d[a-z]"', "min": 2, "hint": "The group should span at least two Availability Zones (Block 6)."},
         ]},
        {"id": "live-alb", "block": 7, "mode": "live",
         "title": "The portal answers through the load balancer",
         "prompt": "Your load balancer DNS URL (http://pamoja-portal-alb-….elb.amazonaws.com)",
         "host": AWS_ALB_DNS,
         "rules": [
             {"status": 200, "hint": "The load balancer did not return 200. Check target health (Block 7)."},
             {"re": r"Pamoja", "hint": "The page loaded but it is not the Pamoja portal."},
         ]},
    ],
    "lab-7": [
        {"id": "trail", "block": 1, "mode": "paste",
         "title": "The production trail is multi-region with log validation",
         "command": "aws cloudtrail describe-trails --trail-name-list pamoja-production-trail --output json",
         "rules": [
             {"re": r'"IsMultiRegionTrail"\s*:\s*true', "hint": "The trail is not multi-region (Block 1)."},
             {"re": r'"LogFileValidationEnabled"\s*:\s*true', "hint": "Log file validation is off (Block 1)."},
         ]},
        {"id": "alarms", "block": 6, "mode": "paste",
         "title": "Critical and ops alarms are in place",
         "command": "aws cloudwatch describe-alarms --alarm-name-prefix CRITICAL- --query 'MetricAlarms[].AlarmName' --output json",
         "rules": [
             {"count": r'"CRITICAL-[^"]+"', "min": 2, "hint": "Expected at least two CRITICAL- alarms (Block 6)."},
         ]},
        {"id": "retention", "block": 9, "mode": "paste",
         "title": "Logs are kept for 90 days",
         "command": "aws logs describe-log-groups --log-group-name-prefix pamoja-cloudtrail-logs --output json",
         "rules": [
             {"re": r'"retentionInDays"\s*:\s*90\b', "hint": "Retention is not 90 days yet (Block 9)."},
             {"re": r'"metricFilterCount"\s*:\s*[1-9]', "hint": "The log group has no metric filters (Block 3)."},
         ]},
    ],
    "lab-8": [
        {"id": "distribution", "block": 2, "mode": "paste",
         "title": "The CloudFront distribution is deployed",
         "command": "aws cloudfront list-distributions --query 'DistributionList.Items[].{Domain:DomainName,Status:Status,Enabled:Enabled}' --output json",
         "rules": [
             {"re": r'"Status"\s*:\s*"Deployed"', "hint": "No deployed distribution yet. Creation takes a few minutes (Block 2)."},
         ]},
        {"id": "live-edge", "block": 3, "mode": "live",
         "title": "The donation page is served from the edge",
         "prompt": "Your test page URL (https://d….cloudfront.net/donation-portal-latency-test.html)",
         "host": CLOUDFRONT,
         "path": r"^/donation-portal-latency-test\.html$",
         "rules": [
             {"status": 200, "hint": "CloudFront did not return 200. Check the origin and that the file is uploaded."},
             {"re": r"Pamoja", "hint": "The page loaded but it is not the Pamoja test page."},
             {"header": "x-cache", "re": r"cloudfront", "hint": "The response did not come through CloudFront."},
         ]},
    ],
    "lab-9": [
        {"id": "invoices", "block": 1, "mode": "paste",
         "title": "Nina's invoices are loaded",
         "command": "aws dynamodb scan --table-name asha-invoices --select COUNT --output json",
         "rules": [
             {"re": r'"Count"\s*:\s*(1[0-9]|[2-9]\d|\d{3,})\b', "hint": "Expected 12 invoices in asha-invoices (Block 1)."},
         ]},
        {"id": "function", "block": 4, "mode": "paste",
         "title": "The Lambda function uses its own role",
         "command": "aws lambda get-function-configuration --function-name check-overdue-invoices --output json",
         "rules": [
             {"re": r"AshaLambdaExecutionRole", "hint": "The function should run as AshaLambdaExecutionRole (Blocks 3 and 4)."},
         ]},
        {"id": "schedule", "block": 6, "mode": "paste",
         "title": "EventBridge runs the check every day",
         "command": "aws events describe-rule --name daily-invoice-check --output json",
         "rules": [
             {"re": r'"ScheduleExpression"\s*:\s*"(cron|rate)\(', "hint": "The rule has no schedule (Block 6)."},
             {"re": r'"State"\s*:\s*"ENABLED"', "hint": "The rule is disabled."},
         ]},
    ],
    "lab-10": [
        {"id": "multi-az", "block": 4, "mode": "paste",
         "title": "The orders database is Multi-AZ with backups",
         "command": "aws rds describe-db-instances --db-instance-identifier kahawa-orders-db --query 'DBInstances[0].{MultiAZ:MultiAZ,Backups:BackupRetentionPeriod,Status:DBInstanceStatus}' --output json",
         "rules": [
             {"re": r'"MultiAZ"\s*:\s*true', "hint": "Multi-AZ is not enabled yet (Block 4)."},
             {"re": r'"Backups"\s*:\s*[1-9]', "hint": "Automated backups are off (Block 5)."},
         ]},
        {"id": "snapshot", "block": 5, "mode": "paste",
         "title": "A manual snapshot exists before the drill",
         "command": "aws rds describe-db-snapshots --db-snapshot-identifier kahawa-orders-pre-drill-snapshot --query 'DBSnapshots[0].Status' --output json",
         "rules": [
             {"re": r'"available"', "hint": "The snapshot is missing or not yet available (Block 5)."},
         ]},
        {"id": "restored", "block": 7, "mode": "paste",
         "title": "The point-in-time restore produced a working database",
         "command": "aws rds describe-db-instances --db-instance-identifier kahawa-orders-restored --query 'DBInstances[0].DBInstanceStatus' --output json",
         "rules": [
             {"re": r'"available"', "hint": "kahawa-orders-restored is missing or not available yet (Block 7)."},
         ]},
    ],
    "lab-11": [
        {"id": "private-server", "block": 4, "mode": "paste",
         "title": "The loan server has only a private address",
         "command": "aws ec2 describe-instances --filters Name=tag:Name,Values=akiba-loans Name=instance-state-name,Values=running --query 'Reservations[].Instances[].{Private:PrivateIpAddress,Public:PublicIpAddress}' --output json",
         "rules": [
             {"re": r'"Private"\s*:\s*"10\.30\.11\.', "hint": "No running akiba-loans server in 10.30.11.0/24. Check Block 4."},
             {"re": r'"Public"\s*:\s*null', "hint": "The loan server should have no public IP address (Block 4)."},
         ]},
        {"id": "routes", "block": 7, "mode": "paste",
         "title": "The private subnet routes out through NAT and to S3 through the endpoint",
         "command": "aws ec2 describe-route-tables --filters Name=tag:Name,Values=akiba-private-rt --query 'RouteTables[0].Routes[].{To:DestinationCidrBlock,PrefixList:DestinationPrefixListId,Nat:NatGatewayId,Gateway:GatewayId}' --output json",
         "rules": [
             {"re": r'"Nat"\s*:\s*"nat-', "hint": "No route to a NAT gateway yet (Block 6)."},
             {"re": r'"PrefixList"\s*:\s*"pl-', "hint": "No S3 gateway endpoint route yet (Block 7)."},
             {"not": r'"Gateway"\s*:\s*"igw-', "hint": "The private route table points at the internet gateway, which makes the subnet public. Remove that route."},
         ]},
        {"id": "endpoint-policy", "block": 8, "mode": "paste",
         "title": "Loan documents can only be reached through the VPC endpoint",
         "command": "aws s3api get-bucket-policy --bucket akiba-loan-docs-$(aws sts get-caller-identity --query Account --output text) --query Policy --output text",
         "rules": [
             {"re": r'aws:SourceVpce', "hint": "The bucket policy has no aws:SourceVpce condition (Block 8)."},
             {"re": r'vpce-[0-9a-f]+', "hint": "The policy should name your vpce-… endpoint ID (Block 8)."},
             {"re": r'"Deny"', "hint": "The policy should deny access that doesn't come through the endpoint (Block 8)."},
         ]},
    ],
    "lab-12": [
        {"id": "mount-targets", "block": 3, "mode": "paste",
         "title": "The file system has a mount target in two zones",
         "command": "aws efs describe-mount-targets --file-system-id $(aws efs describe-file-systems --query \"FileSystems[?Name=='mwambao-scans'].FileSystemId | [0]\" --output text) --query 'MountTargets[].{Zone:AvailabilityZoneName,State:LifeCycleState}' --output json",
         "rules": [
             {"count": r'"available"', "min": 2, "hint": "Fewer than two available mount targets (Block 3)."},
         ]},
        {"id": "access-point", "block": 6, "mode": "paste",
         "title": "The radiology access point enforces one user ID",
         "command": "aws efs describe-access-points --file-system-id $(aws efs describe-file-systems --query \"FileSystems[?Name=='mwambao-scans'].FileSystemId | [0]\" --output text) --query 'AccessPoints[].{Path:RootDirectory.Path,User:PosixUser}' --output json",
         "rules": [
             {"re": r'"/radiology"', "hint": "No access point rooted at /radiology (Block 6)."},
             {"re": r'"Uid"\s*:\s*1001', "hint": "The access point should act as UID 1001 (Block 6)."},
         ]},
        {"id": "secure-transport", "block": 7, "mode": "paste",
         "title": "Unencrypted connections are refused",
         "command": "aws efs describe-file-system-policy --file-system-id $(aws efs describe-file-systems --query \"FileSystems[?Name=='mwambao-scans'].FileSystemId | [0]\" --output text) --query Policy --output text",
         "rules": [
             {"re": r'aws:SecureTransport', "hint": "The file system policy doesn't mention aws:SecureTransport (Block 7)."},
             {"re": r'"Deny"', "hint": "The policy should deny unencrypted connections (Block 7)."},
         ]},
    ],
    # ---------------------------------------------------------------- Azure
    "azure-lab-1": [
        {"id": "protection", "block": 2, "mode": "paste",
         "title": "Soft delete and versioning protect the case files",
         "command": "az storage account blob-service-properties show --account-name $ACCOUNT --resource-group rg-wa-advocates -o json",
         "rules": [
             {"re": r'"isVersioningEnabled"\s*:\s*true', "hint": "Blob versioning is off (Block 2)."},
             {"re": r'"deleteRetentionPolicy"\s*:\s*\{[^}]*"enabled"\s*:\s*true', "flags": "is", "hint": "Blob soft delete is off (Block 2)."},
         ]},
        {"id": "containers", "block": 3, "mode": "paste",
         "title": "Private containers for active and closed cases",
         "command": "az storage container list --account-name $ACCOUNT --auth-mode login --query \"[].{name:name, access:properties.publicAccess}\" -o json",
         "rules": [
             {"re": r"active-cases", "hint": "No active-cases container (Block 3)."},
             {"re": r"closed-cases", "hint": "No closed-cases container (Block 3)."},
             {"not": r'"access"\s*:\s*"(blob|container)"', "hint": "A container allows anonymous access. Case files must stay private."},
         ]},
        {"id": "lifecycle", "block": 7, "mode": "paste",
         "title": "A lifecycle rule tiers old files automatically",
         "command": "az storage account management-policy show --account-name $ACCOUNT --resource-group rg-wa-advocates -o json",
         "rules": [
             {"re": r"tierTo(Cool|Cold|Archive)", "hint": "No lifecycle rule moves files to a cooler tier (Block 7)."},
         ]},
    ],
    "azure-lab-2": [
        {"id": "groups", "block": 3, "mode": "paste",
         "title": "Staff are organised into groups",
         "command": "az ad group list --filter \"startswith(displayName,'grp-afya')\" --query \"[].displayName\" -o json",
         "rules": [
             {"count": r'"grp-afya-[^"]+"', "min": 2, "hint": "Expected at least two grp-afya- groups (Block 3)."},
         ]},
        {"id": "roles", "block": 4, "mode": "paste",
         "title": "Roles are granted to groups, at the resource group",
         "command": "az role assignment list --resource-group rg-afya --query \"[].{who:principalName, type:principalType, role:roleDefinitionName}\" -o json",
         "rules": [
             {"re": r'"type"\s*:\s*"Group"', "hint": "No role is granted to a group. Grant roles to groups, not people (Block 4)."},
             {"re": r"Storage Blob Data Reader", "hint": "Storage Blob Data Reader is not assigned (Block 4)."},
         ]},
    ],
    "azure-lab-3": [
        {"id": "https-only", "block": 8, "mode": "paste",
         "title": "The results portal is HTTPS only",
         "command": "az webapp show --name $APP --resource-group rg-mwangaza --query \"{httpsOnly:httpsOnly, state:state}\" -o json",
         "rules": [
             {"re": r'"httpsOnly"\s*:\s*true', "hint": "HTTPS Only is off (Block 8)."},
             {"re": r'"state"\s*:\s*"Running"', "hint": "The app is not running."},
         ]},
        {"id": "live-health", "block": 5, "mode": "live",
         "title": "The health check answers from Azure",
         "prompt": "Your app's health URL (https://….azurewebsites.net/health)",
         "host": AZURE_APP,
         "path": r"^/health$",
         "rules": [
             {"status": 200, "hint": "/health did not return 200. Check the live logs (Block 5)."},
             {"re": r'"status"\s*:\s*"ok"', "hint": "The health response does not report status ok."},
         ]},
        {"id": "live-home", "block": 2, "mode": "live",
         "title": "The results portal is live",
         "prompt": "Your app's URL (https://….azurewebsites.net)",
         "host": AZURE_APP,
         "rules": [
             {"status": 200, "hint": "The portal did not return 200. See the Debug Moment in Block 3."},
             {"re": r"Mwangaza", "hint": "The page loaded but it is not the Mwangaza results portal."},
         ]},
    ],
    "azure-lab-4": [
        {"id": "database", "block": 1, "mode": "paste",
         "title": "The bookings database is online",
         "command": "az sql db show --resource-group rg-njia --server $SERVER --name njia-bookings --query \"{status:status, sku:currentSku.name}\" -o json",
         "rules": [
             {"re": r'"status"\s*:\s*"Online"', "hint": "njia-bookings is not Online (Block 1)."},
         ]},
        {"id": "restore", "block": 7, "mode": "paste",
         "title": "Point-in-time restore brought the bookings back",
         "command": "az sql db list --server $SERVER --resource-group rg-njia --query \"[].name\" -o json",
         "rules": [
             {"re": r"njia-bookings-restored", "hint": "No njia-bookings-restored database (Block 7)."},
         ]},
    ],
    "azure-lab-5": [
        {"id": "tags", "block": 3, "mode": "paste",
         "title": "Dev and prod resource groups are tagged",
         "command": "az group list --query \"[?starts_with(name,'rg-kodi')].{name:name, tags:tags}\" -o json",
         "rules": [
             {"re": r'"env"\s*:\s*"prod"', "hint": "rg-kodi-prod is missing env=prod (Block 3)."},
             {"re": r'"env"\s*:\s*"dev"', "hint": "rg-kodi-dev is missing env=dev (Block 3)."},
         ]},
        {"id": "lock", "block": 8, "mode": "paste",
         "title": "Production cannot be deleted by accident",
         "command": "az lock list --resource-group rg-kodi-prod -o json",
         "rules": [
             {"re": r"no-delete-prod", "hint": "The no-delete-prod lock is missing (Block 8)."},
             {"re": r'"level"\s*:\s*"CanNotDelete"', "hint": "The lock should be CanNotDelete."},
         ]},
        {"id": "policy", "block": 5, "mode": "paste",
         "title": "Azure Policy guardrails are assigned",
         "command": "az policy assignment list --query \"[].displayName\" -o json",
         "rules": [
             {"re": r'"[^"]+"', "hint": "No policy assignments found (Block 5)."},
         ]},
    ],
    "azure-lab-6": [
        {"id": "peering", "block": 5, "mode": "paste",
         "title": "The clinic and hospital networks are peered",
         "command": "az network vnet peering list -g rg-uzima-network --vnet-name vnet-kitale --query \"[].{name:name, state:peeringState}\" -o json",
         "rules": [
             {"re": r'"state"\s*:\s*"Connected"', "hint": "The peering is not Connected. Create it in both directions (Block 5)."},
         ]},
        {"id": "nsg", "block": 6, "mode": "paste",
         "title": "Only the portal can reach the records server",
         "command": "az network nsg rule list -g rg-uzima-network --nsg-name nsg-data --query \"[].{name:name, access:access, priority:priority}\" -o json",
         "rules": [
             {"re": r"allow-web-to-records", "hint": "The allow-web-to-records rule is missing (Block 6)."},
             {"re": r"deny-other-vnet-traffic", "hint": "The deny-other-vnet-traffic rule is missing (Block 6)."},
         ]},
    ],
    "azure-lab-7": [
        {"id": "zones", "block": 2, "mode": "paste",
         "title": "The scale set spreads across zones",
         "command": "az vmss show -g rg-tuma-dispatch -n vmss-dispatch --query \"{zones:zones, capacity:sku.capacity}\" -o json",
         "rules": [
             {"count": r'"[123]"', "min": 2, "hint": "The scale set should use at least two zones (Block 2)."},
         ]},
        {"id": "autoscale", "block": 7, "mode": "paste",
         "title": "Autoscale rules handle the midnight rush",
         "command": "az monitor autoscale list -g rg-tuma-dispatch --query \"[].{name:name, enabled:enabled, rules:length(profiles[0].rules)}\" -o json",
         "rules": [
             {"re": r'"enabled"\s*:\s*true', "hint": "No enabled autoscale setting (Block 7)."},
             {"re": r'"rules"\s*:\s*([2-9]|\d{2,})', "hint": "Add both a scale-out and a scale-in rule (Block 7)."},
         ]},
    ],
    "azure-lab-8": [
        {"id": "protected", "block": 3, "mode": "paste",
         "title": "The sales server is protected by the vault",
         "command": "az backup item list -g rg-duka-recovery --vault-name $VAULT --query \"[].{name:properties.friendlyName, state:properties.protectionState}\" -o json",
         "rules": [
             {"re": r'"state"\s*:\s*"Protected"', "hint": "No protected item yet. Enable backup and take the first backup (Block 3)."},
         ]},
        {"id": "restored", "block": 6, "mode": "paste",
         "title": "A clean VM was restored from the recovery point",
         "command": "az vm list -g rg-duka-recovery --query \"[].name\" -o json",
         "rules": [
             {"re": r"vm-sales-restored", "hint": "No vm-sales-restored VM (Block 6)."},
         ]},
    ],
    "azure-lab-9": [
        {"id": "diagnostics", "block": 4, "mode": "paste",
         "title": "App logs flow to Log Analytics",
         "command": "az monitor diagnostic-settings list --resource $(az webapp show -g rg-pesa-monitor -n $APP --query id -o tsv) -o json",
         "rules": [
             {"re": r"to-law", "hint": "The to-law diagnostic setting is missing (Block 4)."},
             {"re": r"law-pesa", "hint": "The setting does not send to law-pesa."},
         ]},
        {"id": "alert", "block": 6, "mode": "paste",
         "title": "An alert pages the on-call engineer",
         "command": "az monitor scheduled-query list -g rg-pesa-monitor --query \"[].{name:name, enabled:enabled, groups:actions.actionGroups}\" -o json",
         "rules": [
             {"re": r'"enabled"\s*:\s*true', "hint": "No enabled log alert rule (Block 6)."},
             {"re": r"ag-oncall", "hint": "The alert does not notify the ag-oncall action group."},
         ]},
    ],
    "azure-lab-10": [
        {"id": "versions", "block": 6, "mode": "paste",
         "title": "The SMS key was rotated in Key Vault",
         "command": "az keyvault secret list-versions --vault-name $KV --name sms-api-key --query \"length(@)\" -o json",
         "rules": [
             {"re": r"^\s*([2-9]|\d{2,})\s*$", "flags": "m", "hint": "Expected at least two versions of sms-api-key (Block 6)."},
         ]},
        {"id": "identity", "block": 4, "mode": "paste",
         "title": "The app has its own identity",
         "command": "az webapp identity show -g rg-mkopo-secrets -n $APP -o json",
         "rules": [
             {"re": r'"type"\s*:\s*"SystemAssigned', "hint": "The app has no system-assigned identity (Block 4)."},
         ]},
        {"id": "live-health", "block": 5, "mode": "live",
         "title": "The app reads its key from Key Vault",
         "prompt": "Your app's health URL (https://….azurewebsites.net/health)",
         "host": AZURE_APP,
         "path": r"^/health$",
         "rules": [
             {"status": 200, "hint": "/health is not 200, so the Key Vault reference is not resolving (Block 5)."},
             {"re": r'"smsKey"\s*:\s*"loaded"', "hint": "The key is not loaded from Key Vault yet."},
         ]},
    ],
    # ------------------------------------------------------------ Google Cloud
    "gcp-lab-1": [
        {"id": "versioning", "block": 7, "mode": "paste",
         "title": "Object versioning is on",
         "command": "gcloud storage buckets describe gs://$BUCKET --format=\"value(versioning_enabled)\"",
         "rules": [
             {"re": r"^\s*True\s*$", "flags": "im", "hint": "Versioning is not enabled (Block 7)."},
         ]},
        {"id": "live-site", "block": 4, "mode": "live",
         "title": "The album page is public",
         "prompt": "Your page URL (https://storage.googleapis.com/YOUR-BUCKET/index.html)",
         "host": r"^storage\.googleapis\.com$",
         "path": r"^/nyota-pepo-[a-z0-9-]+/",
         "rules": [
             {"status": 200, "hint": "The page is not public yet. See the Debug Moment in Block 4."},
             {"re": r"Nyota", "hint": "The page loaded but it is not Nyota's album page."},
         ]},
    ],
    "gcp-lab-2": [
        {"id": "vm", "block": 3, "mode": "paste",
         "title": "The price board runs as its own service account",
         "command": "gcloud compute instances describe mavuno-board --zone $ZONE --format=\"json(status,serviceAccounts[].email)\"",
         "rules": [
             {"re": r'"status"\s*:\s*"RUNNING"', "hint": "mavuno-board is not running (Block 3)."},
             {"re": r"price-board-sa@", "hint": "The VM should run as price-board-sa, not the default account (Block 2)."},
         ]},
        {"id": "ssh", "block": 7, "mode": "paste",
         "title": "Port 22 is closed to the internet",
         "command": "gcloud compute firewall-rules list --format=\"table(name,sourceRanges.list(),allowed[].map().firewall_rule().list())\"",
         "rules": [
             {"not": r"^\S+\s+\S*0\.0\.0\.0/0\S*\s+.*\btcp:22\b", "flags": "im", "hint": "A rule still opens port 22 to 0.0.0.0/0 (Block 7)."},
             {"re": r"35\.235\.240\.0/20", "hint": "No rule allows SSH from the IAP range 35.235.240.0/20 (Block 7)."},
         ]},
    ],
    "gcp-lab-3": [
        {"id": "secret", "block": 6, "mode": "paste",
         "title": "The payment key comes from Secret Manager",
         "command": "gcloud run services describe mlo-api --region $REGION --format=json",
         "rules": [
             {"re": r'"secretKeyRef"', "hint": "The service does not read any value from Secret Manager (Block 6)."},
             {"re": r"mlo-run-sa@", "hint": "The service should run as mlo-run-sa."},
         ]},
        {"id": "live-api", "block": 2, "mode": "live",
         "title": "The API answers on Cloud Run",
         "prompt": "Your service URL (https://mlo-api-….run.app)",
         "host": RUN_APP,
         "rules": [
             {"status": 200, "hint": "The service did not return 200. Check the logs (Block 3)."},
             {"re": r'"service"\s*:\s*"mlo-api"', "hint": "The URL answered but it is not mlo-api."},
         ]},
    ],
    "gcp-lab-4": [
        {"id": "view", "block": 6, "mode": "paste",
         "title": "A clean, documented view exists",
         "command": "bq show --format=prettyjson maji_survey.households_clean",
         "rules": [
             {"re": r'"type"\s*:\s*"VIEW"', "hint": "households_clean is missing or is not a view (Block 6)."},
             {"re": r'"description"\s*:\s*"[^"]+"', "hint": "Document the view with a description (Block 6)."},
         ]},
        {"id": "priority", "block": 8, "mode": "paste",
         "title": "The borehole priority table answers Q4",
         "command": "bq query --use_legacy_sql=false --format=json 'SELECT COUNT(*) AS n FROM maji_survey.borehole_priority'",
         "rules": [
             {"re": r'"n"\s*:\s*"?[1-9]', "hint": "borehole_priority is empty or missing (Block 8)."},
         ]},
    ],
    "gcp-lab-5": [
        {"id": "contractor", "block": 7, "mode": "paste",
         "title": "The contractor account is offboarded",
         "command": "gcloud iam service-accounts list --format=\"table(email,disabled)\"",
         "rules": [
             {"re": r"^EMAIL\s+DISABLED", "flags": "m", "hint": "Paste the whole table, including the EMAIL / DISABLED header."},
             {"not": r"tunde-contractor@\S+\s+False", "hint": "tunde-contractor is still active. Disable or delete it (Block 7)."},
         ]},
        {"id": "no-owner", "block": 5, "mode": "paste",
         "title": "The CI pipeline no longer has Owner",
         "command": "gcloud projects get-iam-policy $PROJECT --flatten=\"bindings[].members\" --filter=\"bindings.role=roles/owner\" --format=\"value(bindings.members)\"",
         "rules": [
             {"re": r"user:", "hint": "Paste the list of owners. Your own account should still be on it."},
             {"not": r"soko-ci-deployer@", "hint": "soko-ci-deployer still has roles/owner (Block 5)."},
         ]},
    ],
    "gcp-lab-6": [
        {"id": "subscriptions", "block": 6, "mode": "paste",
         "title": "Bad messages have somewhere to go",
         "command": "gcloud pubsub subscriptions list --format=\"json(name,topic,deadLetterPolicy)\"",
         "rules": [
             {"re": r"subscriptions/audit-log", "hint": "The audit-log subscription is missing (Block 1)."},
             {"re": r'"deadLetterTopic"\s*:\s*"[^"]*truck-pings-dead"', "hint": "No subscription sends failures to truck-pings-dead (Block 6)."},
         ]},
        {"id": "function", "block": 2, "mode": "paste",
         "title": "The ping processor is deployed",
         "command": "gcloud functions describe safiri-ping --region $REGION --format=\"value(state)\"",
         "rules": [
             {"re": r"^\s*ACTIVE\s*$", "flags": "m", "hint": "safiri-ping is not ACTIVE (Block 2)."},
         ]},
    ],
    "gcp-lab-7": [
        {"id": "ha", "block": 1, "mode": "paste",
         "title": "The clinic database is highly available",
         "command": "gcloud sql instances describe afya-db --format=\"json(settings.availabilityType,settings.backupConfiguration.enabled,settings.backupConfiguration.pointInTimeRecoveryEnabled)\"",
         "rules": [
             {"re": r'"availabilityType"\s*:\s*"REGIONAL"', "hint": "afya-db is not REGIONAL (highly available) (Block 1)."},
             {"re": r'"pointInTimeRecoveryEnabled"\s*:\s*true', "hint": "Point-in-time recovery is off."},
         ]},
        {"id": "clone", "block": 6, "mode": "paste",
         "title": "The minute-before clone exists",
         "command": "gcloud sql instances list --format=\"value(name,state)\"",
         "rules": [
             {"re": r"afya-db2\s+RUNNABLE", "hint": "afya-db2 is missing or not RUNNABLE (Block 6)."},
         ]},
    ],
    "gcp-lab-8": [
        {"id": "backends", "block": 5, "mode": "paste",
         "title": "Both regions are healthy behind the global load balancer",
         "command": "gcloud compute backend-services get-health be-sauti --global --format=json",
         "rules": [
             {"count": r'"healthState"\s*:\s*"HEALTHY"', "min": 2, "hint": "Fewer than two healthy backends. Fix the firewall (Block 5)."},
             {"re": r"sauti-af", "hint": "The sauti-af group is not attached."},
             {"re": r"sauti-eu", "hint": "The sauti-eu group is not attached."},
         ]},
        {"id": "cdn", "block": 7, "mode": "paste",
         "title": "Cloud CDN caches the album art",
         "command": "gcloud compute backend-services describe be-sauti --global --format=\"json(enableCDN,cdnPolicy.cacheMode)\"",
         "rules": [
             {"re": r'"enableCDN"\s*:\s*true', "hint": "Cloud CDN is off (Block 7)."},
             {"re": r"CACHE_ALL_STATIC", "hint": "Cache mode should be CACHE_ALL_STATIC."},
         ]},
    ],
    "gcp-lab-9": [
        {"id": "rollout", "block": 6, "mode": "paste",
         "title": "boda-api is healthy after the rollback",
         "command": "kubectl get deployment boda-api -o json",
         "rules": [
             {"re": r'"readyReplicas"\s*:\s*([3-9]|\d{2,})', "hint": "Fewer than 3 ready replicas (Block 6)."},
             {"not": r'"unavailableReplicas"\s*:\s*[1-9]', "hint": "Some replicas are unavailable."},
         ]},
        {"id": "hpa", "block": 7, "mode": "paste",
         "title": "The deployment scales for rush hour",
         "command": "kubectl get hpa boda-api -o json",
         "rules": [
             {"re": r'"maxReplicas"\s*:\s*8', "hint": "No autoscaler with max 8 replicas (Block 7)."},
             {"re": r'"minReplicas"\s*:\s*3', "hint": "The autoscaler minimum should be 3."},
         ]},
    ],
    "gcp-lab-10": [
        {"id": "metric", "block": 4, "mode": "paste",
         "title": "Failed requests become a metric",
         "command": "gcloud logging metrics describe claims_5xx --format=json",
         "rules": [
             {"re": r'"name"\s*:\s*"claims_5xx"', "hint": "The claims_5xx log metric is missing (Block 4)."},
         ]},
        {"id": "uptime", "block": 2, "mode": "paste",
         "title": "An uptime check watches the API",
         "command": "gcloud monitoring uptime list-configs --format=\"value(displayName)\"",
         "rules": [
             {"re": r"bima-health", "hint": "The bima-health uptime check is missing (Block 2)."},
         ]},
        {"id": "live-health", "block": 7, "mode": "live",
         "title": "The claims API is healthy after the rollback",
         "prompt": "Your health URL (https://bima-claims-….run.app/health)",
         "host": RUN_APP,
         "path": r"^/health$",
         "rules": [
             {"status": 200, "hint": "/health did not return 200. Move traffic back to the good revision (Block 7)."},
             {"re": r'"status"\s*:\s*"ok"', "hint": "The health response does not report ok."},
         ]},
    ],
}

from checks_cats import CATS  # noqa: E402
CHECKS.update(CATS)
