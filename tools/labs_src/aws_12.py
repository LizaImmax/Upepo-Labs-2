LAB = {
"provider": "aws", "num": 12,
"title": "The Hospital's Shared Scans Folder",
"description": "A scenario-based AWS lab: Amazon EFS with mount targets in two Availability Zones, security groups for NFS, access points, a file system policy that enforces encryption in transit, AWS Backup restores and lifecycle tiering, for a hospital radiology department.",
"eyebrow": "Intermediate • Amazon Web Services • Storage",
"hero": "A Mombasa hospital's two radiology reading rooms each keep their own copy of every scan, and the copies never match. Give them one shared folder on Amazon EFS that servers in two Availability Zones read and write at the same time, fix the permission problem every shared file system hits, refuse unencrypted connections, and bring back a scan someone deleted.",
"maps_to": "AWS Certified Solutions Architect – Associate (SAA-C03) Domain 2 (Design Resilient Architectures: shared storage across Availability Zones, backups) and Domain 3 (Design High-Performing Architectures: choosing EFS, EBS or S3), with Domain 4 cost tiering",
"time": "120–140 Minutes", "cost_meta": "~$0.05–0.20 if cleaned up the same day", "level": "Intermediate",
"builds_on": "AWS Lab 4 (EC2 and EBS) and AWS Lab 11 (VPCs, security groups and Systems Manager). An EBS volume belongs to one server in one zone. Today the storage is shared.",
"prep": [
 "An AWS account and AWS CloudShell working",
 "About 2 hours. Block 8 includes a backup and a restore that each take 5–15 minutes; read ahead while they run",
 "A way to take screenshots",
 "Your account's <strong>default VPC</strong>. If you deleted it, run <code>aws ec2 create-default-vpc</code> first",
],
"before_start": ("Open CloudShell and Load the Helpers", r"""<ol>
<li>Open CloudShell. If you did AWS Lab 11 you'll recognise these helpers: <code>save</code> keeps IDs in a file, and <code>run</code> runs a command on a server through Systems Manager.</li>
</ol>
<pre>cat &gt; ~/mwambao-tools.sh &lt;&lt;'EOF'
save() { for v in "$@"; do echo "$v=${!v}" &gt;&gt; ~/mwambao.env; done; }
run() {
  local cid
  cid=$(aws ssm send-command --instance-ids "$1" --document-name AWS-RunShellScript \
    --parameters "{\"commands\":[\"$2\"]}" --query Command.CommandId --output text) || return
  sleep 2
  aws ssm wait command-executed --command-id "$cid" --instance-id "$1" 2&gt;/dev/null
  aws ssm get-command-invocation --command-id "$cid" --instance-id "$1" \
    --query StandardOutputContent --output text
}
[ -f ~/mwambao.env ] &amp;&amp; source ~/mwambao.env
EOF
source ~/mwambao-tools.sh
TYPE=t3.micro; save TYPE
ACCT=$(aws sts get-caller-identity --query Account --output text); save ACCT
echo "Account $ACCT in $AWS_REGION"</pre>
<div class="success-card">✅ Check: the last line prints your account number and region.</div>
<div class="info-card"><p>💡 If CloudShell times out, open it again and run <code>source ~/mwambao-tools.sh</code>.</p></div>"""),
"context": ("Medical Images Are Big, Shared and Precious", [
 "A single CT study can be several hundred megabytes; an MRI study more. Radiologists, referring doctors and reporting software all need the same images, often at the same time, and a lost image can mean calling a patient back for another scan and another dose of radiation.",
 "Block storage like EBS attaches to one server at a time. Object storage like S3 is excellent for archives, but most imaging software expects an ordinary folder it can open, lock and write. A shared network file system fills that gap, and with it come old, well-known problems: who owns each file, who may connect, and how you get a file back after someone deletes it.",
]),
"scenario": ("Two Reading Rooms, Two Versions of the Truth", [
 "Mwambao Hospital in Mombasa runs two radiology reading rooms: one beside the emergency department and one in the outpatient wing. Each room has its own image server with its own disk, and a script copies new scans between them every night.",
 "Last month a radiologist in outpatients reported on a chest CT while the emergency room's version already held a newer series. The report had to be withdrawn. The same week, a junior technician tidied up \"duplicate\" files on one server and deleted the only copy of three studies, because the copy script hadn't run yet.",
 "The hospital has moved its image servers to AWS, one in each of two Availability Zones so that one data-centre problem can't close both rooms.",
 "The head of radiology, Dr. Salim, is blunt: <em>\"One folder. Both rooms see the same scans the moment they're saved. Nobody connects without encryption: this is patient data. And when somebody deletes something, I want it back the same day.\"</em>",
]),
"mission": ("One Folder, Two Zones, Recoverable", "Build Mwambao one encrypted Amazon EFS file system with mount targets in two Availability Zones, mount it on a server in each zone, fix the user-ID mismatch that breaks shared folders with an access point, refuse unencrypted connections with a file system policy, restore a deleted scan with AWS Backup, and move old scans to cheaper storage automatically."),
"decide": [
 "When should you choose EFS over EBS or S3 for files that several servers use?",
 "How does a server in each Availability Zone reach the same file system, and what happens if one zone fails?",
 "Why can the same user name on two servers be refused access to its own files?",
 "How do you make encryption in transit a rule rather than a habit?",
],
"services": ("Shared File Storage on AWS", [
 "<strong>Amazon EFS</strong>: a managed NFS file system that many Linux servers can mount at once. It grows and shrinks automatically, stores data across several Availability Zones, and you pay for what you store.",
 "<strong>Mount target</strong>: the network address of the file system in one Availability Zone. Servers connect to the mount target in their own zone.",
 "<strong>Access point</strong>: an application-specific entry point that fixes the directory a client sees and the user and group IDs it acts as.",
 "<strong>File system policy</strong>: a resource policy on the file system, like a bucket policy, that can for example refuse unencrypted connections.",
 "<strong>amazon-efs-utils</strong>: the mount helper that adds TLS encryption in transit, using <code>mount -t efs -o tls</code>.",
 "<strong>AWS Backup</strong>: managed backups across AWS services, including restoring single files from an EFS backup.",
 "<strong>EFS lifecycle management</strong>: moves files nobody has opened for a while to the cheaper Infrequent Access and Archive classes, and back when they're read.",
], "Azure: EFS ≈ Azure Files (NFS shares on premium storage) or Azure NetApp Files; access points have no direct equivalent. Google Cloud: EFS ≈ Filestore. In all three clouds a shared NFS folder is the usual answer when existing software expects a normal directory."),
"glossary": [
 "<strong>NFS</strong>: Network File System, the protocol EFS speaks, on TCP port 2049",
 "<strong>UID/GID</strong>: the numbers Linux uses for users and groups. NFS sends numbers, not names",
 "<strong>Encryption at rest</strong>: data encrypted on disk, set when the file system is created and impossible to change later",
 "<strong>Encryption in transit</strong>: data encrypted between the server and EFS, chosen each time a client mounts with <code>-o tls</code>",
 "<strong>Elastic throughput</strong>: EFS throughput mode that scales with demand and bills per GB read and written",
 "<strong>Infrequent Access (IA)</strong>: a cheaper storage class for files that are rarely read, with a small charge per GB read",
 "<strong>Recovery point</strong>: one backup kept by AWS Backup in a backup vault",
 "<strong>Item-level restore</strong>: restoring chosen files or folders from a backup instead of the whole file system",
],
"architecture": """Default VPC
│
├── Availability Zone A                       ├── Availability Zone B
│     mwambao-er   (emergency reading room)   │     mwambao-opd  (outpatient reading room)
│        │ NFS over TLS :2049                 │        │ NFS over TLS :2049
│     mount target A ──────────┐              │     mount target B ───────┐
│                              ▼                                          ▼
└──────────────────  EFS file system mwambao-scans (encrypted at rest) ◀──┘
                       ├── /radiology  ← access point: every client acts as UID 1001
                       ├── file system policy: refuse non-TLS connections
                       ├── AWS Backup: daily + on-demand, single-file restore
                       └── lifecycle: IA after 30 days, Archive after 90 days

Security groups: mwambao-efs-sg allows 2049 only from mwambao-servers-sg""",
"before_build": ("Choose the Right Storage Before You Build", """<p class="hero-text">Every SAA-C03 candidate is asked some version of this question. Fill in the reasoning before reading the answer column:</p>
<table>
<thead><tr><th>Need</th><th>EBS</th><th>EFS</th><th>S3</th></tr></thead>
<tbody>
<tr><td>Mounted by many servers at once</td><td>No (one server, one zone)</td><td>Yes, across zones</td><td>Not as a folder</td></tr>
<tr><td>Software expects a normal directory</td><td>Yes</td><td>Yes</td><td>No (objects via API)</td></tr>
<tr><td>Survives the loss of one zone</td><td>No (copy with snapshots)</td><td>Yes (Regional)</td><td>Yes</td></tr>
<tr><td>Rough price per GB-month, hot data</td><td>~$0.08</td><td>~$0.30</td><td>~$0.023</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key trade-off:</strong> EFS costs more per GB than EBS or S3. You choose it when sharing and zone resilience matter more than raw price, and you use lifecycle management (Block 9) to move cold scans to classes that cost a fraction of that.</p></div>""",
 "In your own words, explain to Dr. Salim why one EBS volume can't serve both reading rooms, and why S3 alone wouldn't suit the imaging software."),
"blocks": [
{"title": "Security Groups and a Role for the Image Servers", "short": "Security Groups &amp; Role",
 "why": "EFS is reached over the network, so it needs a security group like any server. You'll create one for the image servers and one for the file system. On purpose, the file system's group starts with <em>no</em> inbound rule: in Block 4 you'll see what that looks like.",
 "do": r"""<ol>
<li>Find the default VPC and one default subnet in each of two Availability Zones:</li>
</ol>
<pre>VPC=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query 'Vpcs[0].VpcId' --output text); save VPC
read SUBA SUBB &lt;&lt;&lt; "$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC Name=default-for-az,Values=true \
  --query 'Subnets[0:2].SubnetId' --output text)"; save SUBA SUBB
aws ec2 describe-subnets --subnet-ids $SUBA $SUBB \
  --query 'Subnets[].{Subnet:SubnetId,Zone:AvailabilityZone}' --output table</pre>
<ol start="2">
<li>Create the two security groups. The servers' group has no inbound rules at all, since you'll manage them through Systems Manager:</li>
</ol>
<pre>SGSRV=$(aws ec2 create-security-group --group-name mwambao-servers-sg \
  --description "Mwambao image servers" --vpc-id $VPC --query GroupId --output text); save SGSRV
SGEFS=$(aws ec2 create-security-group --group-name mwambao-efs-sg \
  --description "Mwambao scans file system" --vpc-id $VPC --query GroupId --output text); save SGEFS</pre>
<ol start="3">
<li>Create the servers' role and instance profile:</li>
</ol>
<pre>aws iam create-role --role-name mwambao-ec2-role --query Role.Arn --output text \
  --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
aws iam attach-role-policy --role-name mwambao-ec2-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam create-instance-profile --instance-profile-name mwambao-ec2-profile --output text
aws iam add-role-to-instance-profile --instance-profile-name mwambao-ec2-profile --role-name mwambao-ec2-role</pre>""",
 "expected": """<pre>--------------------------------------------
|              DescribeSubnets             |
+---------------------------+--------------+
|          Subnet           |    Zone      |
+---------------------------+--------------+
|  subnet-0a1b2c3d4e5f60718 |  eu-west-1a  |
|  subnet-0f1e2d3c4b5a69788 |  eu-west-1b  |
+---------------------------+--------------+
arn:aws:iam::123456789012:role/mwambao-ec2-role
INSTANCEPROFILE	arn:aws:iam::123456789012:instance-profile/mwambao-ec2-profile	...</pre>""",
 "check": "Two subnets in two different zones, two security groups, and the role with its instance profile.",
 "evidence": [("shot", "block-1", "the two subnets in different Availability Zones")]},
{"title": "Launch an Image Server in Each Zone", "short": "Two Servers, Two Zones",
 "why": "The emergency room's server goes in zone A and the outpatient server in zone B. Each installs <code>amazon-efs-utils</code> at boot, the mount helper that adds TLS encryption.",
 "do": r"""<ol>
<li>Write a start-up script and launch both servers:</li>
</ol>
<pre>printf '#!/bin/bash\ndnf install -y amazon-efs-utils\n' &gt; efs.sh
AMI=$(aws ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
  --query Parameter.Value --output text); sleep 10
ER=$(aws ec2 run-instances --image-id $AMI --instance-type $TYPE --subnet-id $SUBA \
  --security-group-ids $SGSRV --iam-instance-profile Name=mwambao-ec2-profile --user-data file://efs.sh \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=mwambao-er}]' \
  --query 'Instances[0].InstanceId' --output text); save ER
OPD=$(aws ec2 run-instances --image-id $AMI --instance-type $TYPE --subnet-id $SUBB \
  --security-group-ids $SGSRV --iam-instance-profile Name=mwambao-ec2-profile --user-data file://efs.sh \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=mwambao-opd}]' \
  --query 'Instances[0].InstanceId' --output text); save OPD
aws ec2 wait instance-status-ok --instance-ids $ER $OPD &amp;&amp; echo "both servers ready"</pre>
<ol start="2">
<li>Check that Systems Manager can reach both and that the mount helper is installed:</li>
</ol>
<pre>run $ER "rpm -q amazon-efs-utils"
run $OPD "rpm -q amazon-efs-utils"</pre>""",
 "expected": """<pre>both servers ready
amazon-efs-utils-2.1.0-1.amzn2023.noarch
amazon-efs-utils-2.1.0-1.amzn2023.noarch</pre><p>Your version number may differ.</p>""",
 "check": "Both servers answer through Systems Manager and have <code>amazon-efs-utils</code> installed.",
 "extra": """<div class="info-card"><p>💡 <code>instance-status-ok</code> takes 2–4 minutes. If <code>run</code> returns nothing, wait one more minute: the Systems Manager agent registers shortly after boot. If <code>rpm -q</code> says the package is not installed, the start-up script is still running; try again in a minute.</p></div>""",
 "evidence": [("shot", "block-2", "both servers reporting amazon-efs-utils")]},
{"title": "Create the Encrypted File System and Its Two Mount Targets", "short": "EFS &amp; Mount Targets",
 "why": "Encryption at rest can only be chosen when the file system is created, so you choose it now. Elastic throughput means you don't size performance in advance. Then you give the file system a mount target in each zone, so each server connects to an address in its own zone.",
 "do": r"""<ol>
<li>Create the file system and wait until it is available:</li>
</ol>
<pre>FS=$(aws efs create-file-system --encrypted --throughput-mode elastic \
  --tags Key=Name,Value=mwambao-scans --query FileSystemId --output text); save FS
until [ "$(aws efs describe-file-systems --file-system-id $FS --query 'FileSystems[0].LifeCycleState' --output text)" = available ]; do sleep 5; done
echo "$FS is available"</pre>
<ol start="2">
<li>Create a mount target in each subnet, protected by the file system's security group, and wait for both:</li>
</ol>
<pre>aws efs create-mount-target --file-system-id $FS --subnet-id $SUBA --security-groups $SGEFS --query MountTargetId --output text
aws efs create-mount-target --file-system-id $FS --subnet-id $SUBB --security-groups $SGEFS --query MountTargetId --output text
sleep 90
aws efs describe-mount-targets --file-system-id $FS \
  --query 'MountTargets[].{Zone:AvailabilityZoneName,IP:IpAddress,State:LifeCycleState}' --output table</pre>""",
 "expected": """<pre>fs-0123456789abcdef0 is available
fsmt-0aaa1111bbbb2222c
fsmt-0ddd3333eeee4444f
----------------------------------------------
|            DescribeMountTargets            |
+---------------+-------------+--------------+
|      IP       |    State    |    Zone      |
+---------------+-------------+--------------+
|  172.31.12.85 |  available  |  eu-west-1a  |
|  172.31.40.17 |  available  |  eu-west-1b  |
+---------------+-------------+--------------+</pre>""",
 "check": "The file system is available, with one mount target per zone, both <code>available</code>.",
 "extra": """<div class="info-card"><p>💡 If a mount target still says <code>creating</code>, wait 30 seconds and run the last command again.</p></div>""",
 "evidence": [("shot", "block-3", "the two available mount targets in different zones"),
              ("doc", "Block 3 - One Zone Down", "If zone A fails, what happens to the emergency room server, the outpatient server and the scans themselves?")]},
{"title": "The Debug Moment: The Mount That Hangs", "short": "Debug: Mount Times Out",
 "why": "Mount the file system on the emergency room server. It hangs, then times out. Nothing is wrong with EFS: the mount target's security group has no inbound rule, so the NFS connection on port 2049 is silently dropped. This is the most common EFS problem in real life.",
 "do": r"""<ol>
<li>Try to mount with TLS. <code>timeout 30</code> stops it from hanging for minutes:</li>
</ol>
<pre>run $ER "mkdir -p /mnt/scans; timeout 30 mount -t efs -o tls $FS:/ /mnt/scans 2&gt;&amp;1 || echo MOUNT-FAILED"</pre>
<ol start="2">
<li>Allow NFS into the file system's security group, only from the servers' security group:</li>
</ol>
<pre>aws ec2 authorize-security-group-ingress --group-id $SGEFS --protocol tcp --port 2049 \
  --source-group $SGSRV --query Return --output text</pre>
<ol start="3">
<li>Mount on both servers, write a scan in the emergency room and read it in outpatients:</li>
</ol>
<pre>run $ER "mount -t efs -o tls $FS:/ /mnt/scans &amp;&amp; df -h /mnt/scans | tail -1"
run $OPD "mkdir -p /mnt/scans &amp;&amp; mount -t efs -o tls $FS:/ /mnt/scans &amp;&amp; df -h /mnt/scans | tail -1"
run $ER "echo CT-0001 chest, patient MW-4471, series 3 &gt; /mnt/scans/ct-0001.txt"
run $OPD "cat /mnt/scans/ct-0001.txt"</pre>""",
 "expected": """<pre>MOUNT-FAILED
True
127.0.0.1:/  8.0E     0  8.0E   0% /mnt/scans
127.0.0.1:/  8.0E     0  8.0E   0% /mnt/scans
CT-0001 chest, patient MW-4471, series 3</pre>""",
 "check": "The first mount fails; after the rule, both servers mount, and a file written in one zone is read in the other straight away.",
 "extra": """<div class="info-card"><p>💡 <strong>Why <code>127.0.0.1</code> and 8 exabytes?</strong> With <code>-o tls</code>, the helper starts a small local TLS tunnel and the kernel talks NFS to it, so the mount shows a local address. EFS has no fixed size, so <code>df</code> shows its 8 EB limit. You pay only for what you store.</p></div>""",
 "evidence": [("shot", "block-4", "the failed mount, then the scan read on the outpatient server"),
              ("doc", "Block 4 - Timed Out, Not Refused", "Why did the mount time out instead of failing straight away? How would you tell a security-group problem from a DNS problem next time?")]},
{"title": "The Second Debug Moment: Same Name, Wrong Owner", "short": "Debug: UID Mismatch",
 "why": "The imaging software runs as a local user called <code>radiology</code> on each server. The servers were set up by different people, in a different order, so <code>radiology</code> has a different number on each. NFS stores the number, not the name, so a folder that belongs to <code>radiology</code> on one server belongs to someone else on the other.",
 "do": r"""<ol>
<li>Create the users the way each room's technician did: the ER server got <code>radiology</code> first; the outpatient server got <code>billing</code> first:</li>
</ol>
<pre>run $ER "useradd radiology; id radiology"
run $OPD "useradd billing; useradd radiology; id radiology"</pre>
<ol start="2">
<li>On the ER server, create the radiology folder, owned by <code>radiology</code> and closed to everyone else, and save a scan as that user:</li>
</ol>
<pre>run $ER "mkdir /mnt/scans/radiology &amp;&amp; chown radiology:radiology /mnt/scans/radiology &amp;&amp; chmod 750 /mnt/scans/radiology"
run $ER "runuser -u radiology -- sh -c 'echo CT-0002 head, patient MW-5120 &gt; /mnt/scans/radiology/ct-0002.txt' &amp;&amp; ls -l /mnt/scans"</pre>
<ol start="3">
<li>Now the outpatient room's software, as its own <code>radiology</code> user, tries to open the scan:</li>
</ol>
<pre>run $OPD "ls -l /mnt/scans; runuser -u radiology -- cat /mnt/scans/radiology/ct-0002.txt 2&gt;&amp;1"</pre>""",
 "expected": """<pre>uid=1001(radiology) gid=1001(radiology) groups=1001(radiology)
uid=1002(radiology) gid=1002(radiology) groups=1002(radiology)
-rw-r--r--. 1 root      root      41 ... ct-0001.txt
drwxr-x---. 2 radiology radiology  6 ... radiology
-rw-r--r--. 1 root    root    41 ... ct-0001.txt
drwxr-x---. 2 billing billing  6 ... radiology
cat: /mnt/scans/radiology/ct-0002.txt: Permission denied</pre>""",
 "check": "On the outpatient server, the radiology folder appears to belong to <code>billing</code>, and <code>radiology</code> is refused.",
 "manager": "\"So the outpatient room can't open emergency scans, and the billing account can? That's the opposite of what I asked for.\"",
 "evidence": [("shot", "block-5", "the folder owned by billing on the outpatient server and the Permission denied error"),
              ("doc", "Block 5 - Names and Numbers", "Explain to Dr. Salim, without the word UID if you can, why the same user name gets different results on the two servers.")]},
{"title": "Fix It With an Access Point", "short": "Access Point",
 "why": "You could renumber users on every server and hope nobody adds one in the wrong order again. An access point is the dependable fix: every client that mounts through it acts as one fixed user and group, whatever its local users are called or numbered, and sees only the directory you choose.",
 "do": r"""<ol>
<li>Create an access point for the imaging software. It acts as UID/GID 1001 and starts at <code>/radiology</code>:</li>
</ol>
<pre>AP=$(aws efs create-access-point --file-system-id $FS \
  --posix-user Uid=1001,Gid=1001 \
  --root-directory 'Path=/radiology,CreationInfo={OwnerUid=1001,OwnerGid=1001,Permissions=750}' \
  --tags Key=Name,Value=radiology-app --query AccessPointId --output text); save AP
sleep 20</pre>
<ol start="2">
<li>Mount it on both servers at <code>/mnt/radiology</code>, then read the scan from outpatients and save a new one there:</li>
</ol>
<pre>for i in $ER $OPD; do run $i "mkdir -p /mnt/radiology &amp;&amp; mount -t efs -o tls,accesspoint=$AP $FS:/ /mnt/radiology &amp;&amp; echo mounted"; done
run $OPD "runuser -u radiology -- cat /mnt/radiology/ct-0002.txt"
run $OPD "runuser -u radiology -- sh -c 'echo CT-0003 knee, patient MW-6032 &gt; /mnt/radiology/ct-0003.txt'"
run $ER "ls -ln /mnt/radiology"</pre>""",
 "expected": """<pre>mounted
mounted
CT-0002 head, patient MW-5120
total 8
-rw-r--r--. 1 1001 1001 30 ... ct-0002.txt
-rw-r--r--. 1 1001 1001 29 ... ct-0003.txt</pre>""",
 "check": "The outpatient server reads the emergency scan, and files written from either room are owned by 1001.",
 "extra": """<div class="info-card"><p>💡 <strong>The access point is now the identity.</strong> Anyone on these servers who can use <code>/mnt/radiology</code> acts as 1001, including the <code>billing</code> user. So in production you also control <em>who may mount which access point</em>, with IAM (the <code>iam</code> mount option and an <code>elasticfilesystem:AccessPointArn</code> condition), and give other teams their own access point to their own folder.</p></div>""",
 "evidence": [("shot", "block-6", "the scan read on the outpatient server and the ls -ln listing showing 1001 for both files"),
              ("doc", "Block 6 - The Billing Team's Folder", "The billing team wants monthly report files on the same file system. Describe the access point you would create for them: path, user ID, permissions. Why must it not be able to reach /radiology?")]},
{"title": "Refuse Unencrypted Connections", "short": "Encryption in Transit",
 "why": "Every mount so far used <code>-o tls</code>, but nothing forces the next technician to. A file system policy can deny any connection that isn't encrypted, so plain NFS simply doesn't work. That turns a habit into a rule, which is what auditors of patient data want to see.",
 "do": r"""<ol>
<li>Apply the policy. The first statement keeps normal access working through the mount targets; the second denies everything over an unencrypted connection:</li>
</ol>
<pre>cat &gt; fs-policy.json &lt;&lt;'EOF'
{"Version":"2012-10-17","Statement":[
 {"Sid":"AllowThroughMountTargets","Effect":"Allow","Principal":{"AWS":"*"},
  "Action":["elasticfilesystem:ClientMount","elasticfilesystem:ClientWrite","elasticfilesystem:ClientRootAccess"],
  "Condition":{"Bool":{"elasticfilesystem:AccessedViaMountTarget":"true"}}},
 {"Sid":"DenyUnencryptedTransport","Effect":"Deny","Principal":{"AWS":"*"},"Action":"*",
  "Condition":{"Bool":{"aws:SecureTransport":"false"}}}]}
EOF
aws efs put-file-system-policy --file-system-id $FS --policy file://fs-policy.json --query FileSystemId --output text</pre>
<ol start="2">
<li>Try a plain NFS mount, the way any Linux machine could connect without the EFS helper, then the same file system with TLS:</li>
</ol>
<pre>run $OPD "mkdir -p /mnt/plain; timeout 60 mount -t nfs4 -o nfsvers=4.1 $FS.efs.$AWS_REGION.amazonaws.com:/ /mnt/plain 2&gt;&amp;1 | tail -1; mountpoint -q /mnt/plain &amp;&amp; echo MOUNTED || echo REFUSED"
run $OPD "mount -t efs -o tls $FS:/ /mnt/plain &amp;&amp; echo TLS-MOUNT-OK &amp;&amp; umount /mnt/plain"</pre>""",
 "expected": """<pre>fs-0123456789abcdef0
mount.nfs4: access denied by server while mounting fs-0123456789abcdef0.efs.eu-west-1.amazonaws.com:/
REFUSED
TLS-MOUNT-OK</pre><p>The exact wording of the first error can differ between Linux versions; what matters is <code>REFUSED</code> followed by <code>TLS-MOUNT-OK</code>.</p>""",
 "check": "The unencrypted mount is refused; the TLS mount succeeds.",
 "evidence": [("shot", "block-7", "the refused plain mount and the successful TLS mount"),
              ("doc", "Block 7 - At Rest and In Transit", "Encryption at rest was chosen in Block 3 and can't be changed. Encryption in transit is chosen at every mount. Which of the two did the policy enforce, and why do patient-data auditors ask for both?")]},
{"title": "The Technician Deletes a Scan", "short": "Backup &amp; Restore",
 "why": "Dr. Salim's third demand. Turn on EFS's automatic daily backups, take an on-demand backup now so you don't have to wait until tonight, then delete a scan and restore just that one file, the way the hospital would after a real mistake.",
 "do": r"""<ol>
<li>Turn on automatic backups. This creates a daily AWS Backup plan and a vault called <code>aws/efs/automatic-backup-vault</code>:</li>
</ol>
<pre>aws efs put-backup-policy --file-system-id $FS --backup-policy Status=ENABLED --output text</pre>
<ol start="2">
<li>In the console, open <strong>AWS Backup → Protected resources → Create on-demand backup</strong>. Resource type <strong>EFS</strong>, file system <code>mwambao-scans</code>, <strong>Create backup now</strong>, retention <strong>1 day</strong>, vault <strong>Default</strong>, IAM role <strong>Default role</strong>. Click <strong>Create on-demand backup</strong> and wait until the job says <strong>Completed</strong> (5–10 minutes).</li>
<li>Now the mistake:</li>
</ol>
<pre>run $ER "rm /mnt/radiology/ct-0002.txt; ls /mnt/radiology"</pre>
<ol start="4">
<li>Restore it: <strong>AWS Backup → Backup vaults → Default</strong> → select the new recovery point → <strong>Actions → Restore</strong>. Choose <strong>Restore items</strong>, enter the path <code>/radiology/ct-0002.txt</code>, restore to the <strong>source file system</strong>, role <strong>Default role</strong>, then <strong>Restore backup</strong>. Wait for the restore job to complete (5–15 minutes).</li>
<li>EFS puts restored items in a new folder at the top of the file system, so nothing is overwritten. Find the file and move it back:</li>
</ol>
<pre>run $ER "ls -d /mnt/scans/aws-backup-restore_*"
run $ER "cp /mnt/scans/aws-backup-restore_*/radiology/ct-0002.txt /mnt/radiology/ &amp;&amp; cat /mnt/radiology/ct-0002.txt"</pre>""",
 "expected": """<pre>ct-0003.txt
/mnt/scans/aws-backup-restore_2026-12-13T10-42-17-123456Z
CT-0002 head, patient MW-5120</pre>""",
 "check": "The deleted scan is back in <code>/mnt/radiology</code>, still owned by 1001.",
 "extra": """<div class="info-card"><p>💡 <strong>Why restore into a separate folder?</strong> In a real incident you don't yet know which version is right. Restoring alongside lets a radiologist compare before anything is replaced. Copy back only what you've checked.</p></div>""",
 "evidence": [("shot", "block-8", "the completed restore job in AWS Backup and the scan read back on the server"),
              ("doc", "Block 8 - Recovery Promise", "Using what you saw today, write the recovery promise Dr. Salim can give the hospital board: how much work could be lost at most, and how long a single-file restore takes.")]},
{"title": "Move Old Scans to Cheaper Storage", "short": "Lifecycle Tiering",
 "why": "Most scans are read in the first weeks and then almost never, but must be kept for years. In EFS Standard they cost about $0.30 per GB-month. Lifecycle management moves files nobody has opened for 30 days to Infrequent Access and after 90 days to Archive, each a small fraction of that price, and brings a file back to Standard the first time someone opens it.",
 "do": r"""<ol>
<li>Set the lifecycle rules:</li>
</ol>
<pre>aws efs put-lifecycle-configuration --file-system-id $FS --output json --lifecycle-policies \
  '[{"TransitionToIA":"AFTER_30_DAYS"},{"TransitionToArchive":"AFTER_90_DAYS"},{"TransitionToPrimaryStorageClass":"AFTER_1_ACCESS"}]'</pre>
<ol start="2">
<li>In the console, open <strong>EFS → mwambao-scans → Monitoring</strong> and <strong>General</strong>. Find the metered size broken down by storage class. Today everything is in Standard; the rules apply to files as they age.</li>
</ol>""",
 "expected": """<pre>{
    "LifecyclePolicies": [
        { "TransitionToIA": "AFTER_30_DAYS" },
        { "TransitionToArchive": "AFTER_90_DAYS" },
        { "TransitionToPrimaryStorageClass": "AFTER_1_ACCESS" }
    ]
}</pre>""",
 "check": "The file system has all three lifecycle rules.",
 "evidence": [("shot", "block-9", "the lifecycle management settings in the EFS console"),
              ("doc", "Block 9 - Five Years of Scans", "Mwambao keeps 6 TB of scans, of which about 300 GB were read in the last month. Using your Region's prices, estimate the monthly cost with everything in Standard and with lifecycle tiering. Remember the charge for reading from IA and Archive.")]},
],
"cost": {"rows": [
 ("2 × t3.micro servers", "About 2–3 hours (free-tier eligible; ~$0.01/hour each otherwise)", "$0.00–0.06"),
 ("2 × public IPv4 addresses (default VPC)", "About 2–3 hours at ~$0.005/hour each", "$0.02–0.03"),
 ("EFS storage and elastic throughput", "A few KB stored, a few MB read and written", "&lt; $0.01"),
 ("AWS Backup", "One small recovery point, one item restore", "&lt; $0.01"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.03–0.10</strong>")],
 "note": "EFS has no hourly charge and no minimum size: an empty file system costs nothing. The real costs at hospital scale are storage per GB-month by class, reads and writes under elastic throughput, and data read from Infrequent Access or Archive. Mount targets are free, and traffic between a server and a mount target in its own zone is free, which is another reason each server uses its own zone's mount target.",
 "prompt": "A radiologist in outpatients opens 2 GB of last year's scans from Archive every day for a teaching session. Estimate the monthly retrieval charge in your Region. Would you change the lifecycle rules for that folder?"},
"debrief": [
 "Both servers mount through their own zone's mount target. What would happen to the outpatient room if mount target A were deleted, and why?",
 "You fixed the UID mismatch with an access point. Name one other way, and one situation where it would be the better choice.",
 "The file system policy refused unencrypted connections. What would you add so that only the image servers' IAM role, and not any machine in the VPC, could mount <code>/radiology</code>?",
 "EFS Replication can keep a copy in another Region. Would you recommend it to Mwambao, given that backups already exist? What does replication protect against that backups don't, and the other way round?",
],
"brief": "Write 3–4 sentences Dr. Salim can send the hospital's management team: what went wrong with two copies, how one shared folder fixes it, how patient data is protected, and how deleted scans are recovered.",
"arch_so_far": """AWS Lab 12: [mwambao-er, zone A] ─TLS─▶ mount target A ┐
                                                      ├─▶ EFS mwambao-scans (/radiology via access point, UID 1001)
           [mwambao-opd, zone B] ─TLS─▶ mount target B ┘     + backups, + lifecycle to IA/Archive""",
"learned": "Choosing EBS, EFS or S3 · EFS file systems and elastic throughput · mount targets per Availability Zone · NFS security groups on port 2049 · amazon-efs-utils and TLS mounts · timed-out mounts as a network symptom · UID/GID mismatch on shared file systems · access points with enforced POSIX users · file system policies and aws:SecureTransport · encryption at rest vs in transit · AWS Backup automatic and on-demand backups · item-level restore · lifecycle tiering to Infrequent Access and Archive",
"write_before": ("Dr. Salim's Storage Decision", "Dr. Salim will present this to the hospital's IT committee. In under 150 words, explain why EFS was chosen, how both reading rooms now share one folder, how the data is protected, and what recovering a deleted scan looks like.", "today's servers are stand-ins: real imaging (PACS) software has its own requirements for file locking, throughput and certification, and the hospital would test it against EFS before moving. Production would also restrict mounting with IAM, monitor throughput and burst usage in CloudWatch, and keep a written retention policy that matches the law on medical records."),
"stretch": ("Give the Billing Team Their Own Folder", r"""<p>Create a second access point at <code>/reports</code> with <code>--posix-user Uid=2001,Gid=2001</code> and <code>Permissions=750</code>. Mount it on the outpatient server at <code>/mnt/reports</code>, write a report file as root, and check with <code>ls -ln</code> that it is owned by 2001. Then confirm that <code>/mnt/reports</code> shows only the reports folder, not the scans.</p>
<p>For an extra challenge, change the file system policy so that only mounts using the <code>iam</code> mount option and the radiology access point may write to <code>/radiology</code>. Test carefully: a wrong policy can lock both servers out, and you'd fix it from CloudShell.</p>"""),
"cleanup": ([
 r"""Unmount, terminate the servers and delete the file system. Mount targets must be gone before the file system can be deleted. If CloudShell timed out, run <code>source ~/mwambao-tools.sh</code> first:
<pre>aws ec2 terminate-instances --instance-ids $ER $OPD --output text
for mt in $(aws efs describe-mount-targets --file-system-id $FS --query 'MountTargets[].MountTargetId' --output text); do
  aws efs delete-mount-target --mount-target-id $mt; done
for ap in $(aws efs describe-access-points --file-system-id $FS --query 'AccessPoints[].AccessPointId' --output text); do
  aws efs delete-access-point --access-point-id $ap; done
until [ "$(aws efs describe-mount-targets --file-system-id $FS --query 'length(MountTargets)')" = 0 ]; do sleep 10; done
aws efs put-backup-policy --file-system-id $FS --backup-policy Status=DISABLED --output text
aws efs delete-file-system --file-system-id $FS</pre>""",
 r"""Delete this lab's recovery points from both backup vaults:
<pre>for v in Default aws/efs/automatic-backup-vault; do
  for rp in $(aws backup list-recovery-points-by-backup-vault --backup-vault-name $v \
    --by-resource-arn arn:aws:elasticfilesystem:$AWS_REGION:$ACCT:file-system/$FS \
    --query 'RecoveryPoints[].RecoveryPointArn' --output text); do
    aws backup delete-recovery-point --backup-vault-name $v --recovery-point-arn $rp; done; done</pre>""",
 r"""Delete the security groups and the role (the file system's group first, because it refers to the servers' group):
<pre>aws ec2 wait instance-terminated --instance-ids $ER $OPD
aws ec2 delete-security-group --group-id $SGEFS
aws ec2 delete-security-group --group-id $SGSRV
aws iam remove-role-from-instance-profile --instance-profile-name mwambao-ec2-profile --role-name mwambao-ec2-role
aws iam delete-instance-profile --instance-profile-name mwambao-ec2-profile
aws iam detach-role-policy --role-name mwambao-ec2-role --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam delete-role --role-name mwambao-ec2-role
rm -f ~/mwambao.env</pre>""",
 "Leave the <code>Default</code> and <code>aws/efs/automatic-backup-vault</code> vaults and the <code>AWSBackupDefaultServiceRole</code> role in place: empty, they cost nothing",
], "<code>aws efs describe-file-systems --query \"FileSystems[?Name=='mwambao-scans']\"</code> prints <code>[]</code>, and neither backup vault shows recovery points for this file system.",
 "A recovery point that is still being created can't be deleted. If the loop reports one, run it again in a few minutes. With 1-day retention it would also expire on its own."),
"next": ("Coming Next: AWS Lab 13", "Your servers are private and share their files. Next in the Intermediate pathway, an online fashion store charges customers twice whenever its payment service is slow. AWS Lab 13 decouples checkout with SQS, SNS and dead-letter queues.", "aws.html", "See All AWS Labs →"),
}
