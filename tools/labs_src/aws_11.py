LAB = {
"provider": "aws", "num": 11,
"title": "The Bank's Private Network",
"description": "A scenario-based AWS lab: a custom VPC with public and private subnets, an internet gateway, a NAT gateway and an S3 gateway endpoint, for a microfinance bank taking its loan system off the public internet.",
"eyebrow": "Intermediate • Amazon Web Services • Networking",
"hero": "A Nairobi microfinance bank's loan system has a public IP address, and its regulator has noticed. Build the bank its own VPC, move the loan server into a private subnet that nobody on the internet can reach, give it a controlled way out for updates, and keep loan documents on a private path to S3 that never touches the internet.",
"maps_to": "AWS Certified Solutions Architect – Associate (SAA-C03) Domain 1 (Design Secure Architectures: VPC design, security groups, VPC endpoints) and Domain 4 (Design Cost-Optimized Architectures: NAT gateway and data transfer costs)",
"time": "120–140 Minutes", "cost_meta": "~$0.20–0.40 if cleaned up the same day (the NAT gateway bills by the hour)", "level": "Intermediate",
"builds_on": "AWS Lab 4 (running a server) and AWS Lab 6 (load balancers and security groups). Until now every server lived in the default VPC. Today you design the network yourself.",
"prep": [
 "An AWS account and AWS CloudShell working (the <code>&gt;_</code> icon in the console's top bar)",
 "About 2 hours <strong>in one sitting</strong>. The NAT gateway costs about $0.045 an hour while it exists, so don't leave it overnight",
 "A way to take screenshots",
 "Optional: paper. Draw the VPC, the two subnets and the arrows for each route as you build them. That drawing is the lab",
],
"before_start": ("Open CloudShell and Make Two Helpers", r"""<ol>
<li>Open CloudShell in the region you want to use. CloudShell already knows its region in <code>$AWS_REGION</code>.</li>
<li>Create a small helper file. <code>save</code> writes the IDs you create to <code>~/akiba.env</code>, so nothing is lost if CloudShell times out. <code>run</code> runs a command inside an EC2 server through Systems Manager, so you never need SSH or a public address to manage it:</li>
</ol>
<pre>cat &gt; ~/akiba-tools.sh &lt;&lt;'EOF'
save() { for v in "$@"; do echo "$v=${!v}" &gt;&gt; ~/akiba.env; done; }
run() {
  local cid
  cid=$(aws ssm send-command --instance-ids "$1" --document-name AWS-RunShellScript \
    --parameters "{\"commands\":[\"$2\"]}" --query Command.CommandId --output text) || return
  sleep 2
  aws ssm wait command-executed --command-id "$cid" --instance-id "$1" 2&gt;/dev/null
  aws ssm get-command-invocation --command-id "$cid" --instance-id "$1" \
    --query StandardOutputContent --output text
}
[ -f ~/akiba.env ] &amp;&amp; source ~/akiba.env
EOF
source ~/akiba-tools.sh
TYPE=t3.micro; save TYPE
echo "Region: $AWS_REGION"</pre>
<div class="success-card">✅ Check: the last line prints your region, for example <code>Region: eu-west-1</code>.</div>
<div class="info-card"><p>💡 If CloudShell times out (about 20 idle minutes), open it again and type <code>source ~/akiba-tools.sh</code>. Your helpers and every saved ID come back. If your account's free tier lists <code>t2.micro</code> rather than <code>t3.micro</code>, set <code>TYPE=t2.micro; save TYPE</code> instead.</p></div>"""),
"context": ("Why Regulators Ask \"Can the Internet Reach It?\"", [
 "Central banks across East Africa now publish cloud and cyber-risk guidelines for the institutions they supervise. One of the first questions an examiner asks is simple: which of your systems can be reached from the internet, and why? A core banking or loan system should have one honest answer: none of it, directly.",
 "In AWS, that answer is designed, not hoped for. A VPC is a private network you lay out yourself. A <em>public</em> subnet has a route to the internet; a <em>private</em> subnet doesn't. Servers in a private subnet still need to download security updates and reach AWS services, and how you give them that path decides both your security and your bill.",
]),
"scenario": ("A Loan System With a Public Address", [
 "Akiba is a microfinance bank with 14 branches around Nairobi and a mobile app that 60,000 members use to apply for small business loans. Two years ago a contractor built the loan system on a single EC2 server in the default VPC, with a public IP address \"so the mobile app could reach it\".",
 "During a routine inspection, the central bank's examiner ran a scan from outside and the loan server's API answered. The finding was polite but firm: <em>remediate within 60 days and show evidence.</em>",
 "There are two more complications. Scanned loan agreements are uploaded to S3, and finance has noticed a growing line on the bill called \"NAT Gateway – Data Processed\" in another team's account that did a similar migration. And the bank's credit-bureau partner will only accept API calls from a fixed, allow-listed IP address.",
 "Akiba's head of IT, Wanjiru, puts it this way: <em>\"The app must keep working. The loan server must not be reachable from the internet. It still has to get patches and talk to the credit bureau from one address. And I don't want to pay to send our own documents to our own S3 bucket.\"</em>",
]),
"mission": ("Private by Design, With Controlled Doors", "Build Akiba a VPC with a public subnet for the mobile-app gateway and a private subnet for the loan server, connect only the gateway to the internet, give the loan server a single fixed outbound address through a NAT gateway, add a free S3 gateway endpoint for loan documents, lock the documents bucket to that endpoint, and prove each path with evidence."),
"decide": [
 "What actually makes a subnet \"public\" or \"private\" in AWS? (Hint: it is not the subnet's name.)",
 "How does a server with no public IP download updates, and why does that path give it a fixed outbound address?",
 "Why might traffic from your own server to your own S3 bucket cost money, and how do you avoid it?",
 "How do you make sure documents can only be read from inside the bank's network, even by someone holding valid credentials?",
],
"services": ("The Building Blocks of a VPC", [
 "<strong>VPC</strong>: your own private network in one AWS Region, with an address range you choose (here 10.30.0.0/16).",
 "<strong>Subnet</strong>: a slice of the VPC's range that lives in one Availability Zone. Servers are launched into subnets.",
 "<strong>Route table</strong>: the list of \"to reach X, go via Y\" rules for a subnet. A subnet is public only because its route table sends <code>0.0.0.0/0</code> to an internet gateway.",
 "<strong>Internet gateway</strong>: the VPC's door to the internet, in both directions, for resources that have public IPs.",
 "<strong>NAT gateway</strong>: lets servers in private subnets start connections <em>out</em> to the internet, using the NAT gateway's own Elastic IP. Nothing on the internet can start a connection <em>in</em>. Billed per hour and per GB processed.",
 "<strong>Gateway VPC endpoint (S3)</strong>: a route-table entry that sends S3 traffic over AWS's private network instead of the NAT gateway. Free.",
 "<strong>Systems Manager (SSM) Run Command</strong>: runs commands on a server through an agent that calls out to AWS, so you can manage servers that have no inbound access at all.",
], "Azure: VPC ≈ virtual network, route table ≈ route table (user-defined routes), NAT gateway ≈ Azure NAT Gateway, gateway endpoint ≈ service endpoint, SSM Run Command ≈ Run command. Google Cloud: VPC ≈ VPC network (global, with regional subnets), NAT gateway ≈ Cloud NAT, gateway endpoint ≈ Private Google Access."),
"glossary": [
 "<strong>CIDR</strong>: 10.30.0.0/16 is 65,536 addresses; a /24 is 256. AWS keeps five addresses in every subnet, so a /24 has 251 usable.",
 "<strong>Public subnet</strong>: a subnet whose route table has a route to an internet gateway",
 "<strong>Private subnet</strong>: a subnet with no route to an internet gateway. It may still route <em>out</em> through a NAT gateway",
 "<strong>Elastic IP</strong>: a fixed public IPv4 address you own until you release it. Public IPv4 addresses cost about $0.005 an hour each",
 "<strong>Security group</strong>: a stateful firewall on a server's network card. Rules can name another security group as the source instead of an IP range",
 "<strong>Prefix list</strong>: a named set of IP ranges AWS maintains, such as all of S3's addresses in a Region (<code>pl-…</code>)",
 "<strong>aws:SourceVpce</strong>: a condition key in a bucket policy that matches requests arriving through a specific VPC endpoint",
 "<strong>Instance profile</strong>: the wrapper that lets an EC2 server use an IAM role",
],
"architecture": """VPC akiba-vpc  10.30.0.0/16   (one Availability Zone for this lab)
│
├── akiba-public   10.30.1.0/24   route: 0.0.0.0/0 → internet gateway
│     ├── akiba-gateway   (public IP)  mobile-app gateway :80
│     └── akiba-nat       NAT gateway with Elastic IP  ← the bank's one outbound address
│
├── akiba-private  10.30.11.0/24  route: 0.0.0.0/0 → NAT gateway
│     │                           route: S3 prefix list → gateway endpoint (free)
│     └── akiba-loans  10.30.11.10  (no public IP)  loan API :8080
│                       security group: 8080 from akiba-web-sg only
│
└── S3 bucket akiba-loan-docs-ACCOUNT
      bucket policy: documents/ readable and writable only through the endpoint

Internet → akiba-gateway :80        ✅
Internet → akiba-loans              ❌ no public IP, no inbound route
akiba-gateway → akiba-loans :8080   ✅ security group reference
akiba-loans → internet (updates)    ✅ via NAT, from one fixed address
akiba-loans → S3                    ✅ via gateway endpoint, never via NAT""",
"before_build": ("Plan the Address Ranges and Routes First", """<p class="hero-text">Network engineers plan before they build, because a VPC's main range can't be changed once servers are running in it, and Akiba will one day connect this VPC to its branch network. Here is the plan:</p>
<table>
<thead><tr><th>Piece</th><th>Range</th><th>Route for 0.0.0.0/0</th><th>What lives here</th></tr></thead>
<tbody>
<tr><td>akiba-vpc</td><td>10.30.0.0/16</td><td>n/a</td><td>Everything. Branches use 192.168.x.x, so no overlap</td></tr>
<tr><td>akiba-public</td><td>10.30.1.0/24</td><td>Internet gateway</td><td>Mobile-app gateway, NAT gateway</td></tr>
<tr><td>akiba-private</td><td>10.30.11.0/24</td><td>NAT gateway</td><td>Loan server</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key idea:</strong> both subnets are identical when you create them. What makes one public and the other private is only the route table you attach. Keep that in mind in Block 2.</p></div>
<div class="info-card"><p>💡 <strong>One zone today, two in production.</strong> To keep the lab short and cheap, you'll use a single Availability Zone. Production would repeat both subnets, and the NAT gateway, in a second zone. You'll reason about that in the debrief.</p></div>""",
 "In your own words, explain to Wanjiru the difference between \"the loan server has no public IP\" and \"the loan server is in a private subnet\". Why does the examiner care about the second one?"),
"blocks": [
{"title": "Create the VPC and Its Two Subnets", "short": "VPC &amp; Subnets",
 "why": "The default VPC that every account starts with has only public subnets: anything launched there can be given a public address. Akiba needs a network where that is impossible for the loan server, so you start from an empty VPC of your own.",
 "do": r"""<ol>
<li>Create the VPC and turn on DNS hostnames (the S3 endpoint and Systems Manager need DNS to work):</li>
</ol>
<pre>VPC=$(aws ec2 create-vpc --cidr-block 10.30.0.0/16 \
  --tag-specifications 'ResourceType=vpc,Tags=[{Key=Name,Value=akiba-vpc}]' \
  --query Vpc.VpcId --output text); save VPC
aws ec2 modify-vpc-attribute --vpc-id $VPC --enable-dns-hostnames '{"Value":true}'</pre>
<ol start="2">
<li>Pick the first Availability Zone and create both subnets in it:</li>
</ol>
<pre>AZ=$(aws ec2 describe-availability-zones --query 'AvailabilityZones[0].ZoneName' --output text); save AZ
PUB=$(aws ec2 create-subnet --vpc-id $VPC --cidr-block 10.30.1.0/24 --availability-zone $AZ \
  --tag-specifications 'ResourceType=subnet,Tags=[{Key=Name,Value=akiba-public}]' \
  --query Subnet.SubnetId --output text); save PUB
PRIV=$(aws ec2 create-subnet --vpc-id $VPC --cidr-block 10.30.11.0/24 --availability-zone $AZ \
  --tag-specifications 'ResourceType=subnet,Tags=[{Key=Name,Value=akiba-private}]' \
  --query Subnet.SubnetId --output text); save PRIV</pre>
<ol start="3">
<li>List them:</li>
</ol>
<pre>aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC \
  --query "Subnets[].{Name:Tags[?Key=='Name']|[0].Value,Range:CidrBlock,Free:AvailableIpAddressCount}" --output table</pre>""",
 "expected": """<pre>-------------------------------------------
|             DescribeSubnets             |
+------+-----------------+----------------+
| Free |      Name       |     Range      |
+------+-----------------+----------------+
|  251 |  akiba-public   |  10.30.1.0/24  |
|  251 |  akiba-private  |  10.30.11.0/24 |
+------+-----------------+----------------+</pre>""",
 "check": "One VPC, two subnets, 251 free addresses in each.",
 "evidence": [("shot", "block-1", "the subnet table showing akiba-public and akiba-private"),
              ("doc", "Block 1 - Five Missing Addresses", "Each /24 shows 251 free addresses, not 256. Which five addresses does AWS keep in every subnet, and what is each one for?")]},
{"title": "Give Only the Public Subnet a Door", "short": "Internet Gateway &amp; Routes",
 "why": "Right now neither subnet can reach the internet: a new VPC has no internet gateway, and every subnet uses the VPC's main route table, which only knows the local 10.30.0.0/16 range. You'll add the door, and a route through it for the public subnet only. The private subnet gets its own route table so that nobody can make it public later by editing the shared main table.",
 "do": r"""<ol>
<li>Create the internet gateway and attach it to the VPC:</li>
</ol>
<pre>IGW=$(aws ec2 create-internet-gateway \
  --tag-specifications 'ResourceType=internet-gateway,Tags=[{Key=Name,Value=akiba-igw}]' \
  --query InternetGateway.InternetGatewayId --output text); save IGW
aws ec2 attach-internet-gateway --internet-gateway-id $IGW --vpc-id $VPC</pre>
<ol start="2">
<li>Create the public route table, send all non-local traffic to the internet gateway, and attach it to the public subnet. Servers launched there get a public IP automatically:</li>
</ol>
<pre>PUBRT=$(aws ec2 create-route-table --vpc-id $VPC \
  --tag-specifications 'ResourceType=route-table,Tags=[{Key=Name,Value=akiba-public-rt}]' \
  --query RouteTable.RouteTableId --output text); save PUBRT
aws ec2 create-route --route-table-id $PUBRT --destination-cidr-block 0.0.0.0/0 --gateway-id $IGW
aws ec2 associate-route-table --route-table-id $PUBRT --subnet-id $PUB --output text
aws ec2 modify-subnet-attribute --subnet-id $PUB --map-public-ip-on-launch</pre>
<ol start="3">
<li>Create the private route table with <em>no</em> internet route and attach it to the private subnet:</li>
</ol>
<pre>PRIVRT=$(aws ec2 create-route-table --vpc-id $VPC \
  --tag-specifications 'ResourceType=route-table,Tags=[{Key=Name,Value=akiba-private-rt}]' \
  --query RouteTable.RouteTableId --output text); save PRIVRT
aws ec2 associate-route-table --route-table-id $PRIVRT --subnet-id $PRIV --output text</pre>
<ol start="4">
<li>In the console, open <strong>VPC → Your VPCs → akiba-vpc → Resource map</strong>. You'll see the two subnets, the two route tables and the internet gateway joined by lines.</li>
</ol>""",
 "expected": """<pre>{
    "Return": true
}
rtbassoc-0a1b2c3d4e5f67890	associated
rtbassoc-0f9e8d7c6b5a43210	associated</pre>""",
 "check": "The resource map shows akiba-public connected through akiba-public-rt to akiba-igw, and akiba-private connected to akiba-private-rt with no line to the internet gateway.",
 "evidence": [("shot", "block-2", "the akiba-vpc resource map"),
              ("doc", "Block 2 - What Makes a Subnet Public", "Both subnets were created the same way. In one sentence, what makes akiba-public public? What single change would make akiba-private public, and who in the bank should be allowed to make it?")]},
{"title": "Two Security Groups and a Role for Systems Manager", "short": "Security Groups &amp; Role",
 "why": "Routes decide where traffic <em>can</em> go; security groups decide what a server <em>accepts</em>. The loan server should accept connections on 8080 only from the mobile-app gateway, wherever that gateway's IP happens to be, so you allow its security group, not an address. Both servers also get an IAM role so you can manage them through Systems Manager instead of opening SSH.",
 "do": r"""<ol>
<li>Create the two security groups:</li>
</ol>
<pre>SGWEB=$(aws ec2 create-security-group --group-name akiba-web-sg \
  --description "Akiba mobile-app gateway" --vpc-id $VPC --query GroupId --output text); save SGWEB
aws ec2 authorize-security-group-ingress --group-id $SGWEB --protocol tcp --port 80 \
  --cidr 0.0.0.0/0 --query Return --output text

SGLOANS=$(aws ec2 create-security-group --group-name akiba-loans-sg \
  --description "Akiba loan system" --vpc-id $VPC --query GroupId --output text); save SGLOANS
aws ec2 authorize-security-group-ingress --group-id $SGLOANS --protocol tcp --port 8080 \
  --source-group $SGWEB --query Return --output text</pre>
<ol start="2">
<li>Create a role that EC2 can use, give it the Systems Manager permissions, and wrap it in an instance profile:</li>
</ol>
<pre>aws iam create-role --role-name akiba-ec2-role --query Role.Arn --output text \
  --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
aws iam attach-role-policy --role-name akiba-ec2-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam create-instance-profile --instance-profile-name akiba-ec2-profile --output text
aws iam add-role-to-instance-profile --instance-profile-name akiba-ec2-profile --role-name akiba-ec2-role</pre>""",
 "expected": """<pre>True
True
arn:aws:iam::123456789012:role/akiba-ec2-role
INSTANCEPROFILE	arn:aws:iam::123456789012:instance-profile/akiba-ec2-profile	...</pre>""",
 "check": "Two security groups exist, and the loans group's only inbound rule names <code>akiba-web-sg</code> as its source.",
 "extra": """<div class="info-card"><p>💡 <strong>Why a security group as the source?</strong> If the gateway is replaced, scaled out to three servers, or moved to another subnet, its IP changes but its security group doesn't. A rule that says \"from akiba-web-sg\" keeps working; a rule that says \"from 10.30.1.37\" silently breaks or, worse, lets in whatever gets that address next.</p></div>""",
 "evidence": [("shot", "block-3", "the akiba-loans-sg inbound rules in the console, showing the security-group source")]},
{"title": "Launch the Gateway and the Loan Server", "short": "Launch Servers",
 "why": "Two small Amazon Linux servers stand in for Akiba's systems. The gateway is a tiny web page on port 80 in the public subnet. The loan server answers a health check on port 8080 in the private subnet, with a fixed private address and no public one.",
 "do": r"""<ol>
<li>Write the two start-up scripts. Each starts a small web server when the machine boots:</li>
</ol>
<pre>cat &gt; web.sh &lt;&lt;'EOF'
#!/bin/bash
mkdir -p /srv/web &amp;&amp; echo '&lt;h1&gt;Akiba mobile-app gateway&lt;/h1&gt;' &gt; /srv/web/index.html
systemd-run --unit gateway python3 -m http.server 80 --directory /srv/web
EOF
cat &gt; loans.sh &lt;&lt;'EOF'
#!/bin/bash
mkdir -p /srv/loans &amp;&amp; echo '{"service":"akiba-loans","status":"ok"}' &gt; /srv/loans/health.json
systemd-run --unit loans-api python3 -m http.server 8080 --directory /srv/loans
EOF</pre>
<ol start="2">
<li>Find the latest Amazon Linux 2023 image, wait a few seconds for the new role to spread, and launch both servers:</li>
</ol>
<pre>AMI=$(aws ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
  --query Parameter.Value --output text); sleep 10
WEB=$(aws ec2 run-instances --image-id $AMI --instance-type $TYPE --subnet-id $PUB \
  --security-group-ids $SGWEB --iam-instance-profile Name=akiba-ec2-profile --user-data file://web.sh \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=akiba-gateway}]' \
  --query 'Instances[0].InstanceId' --output text); save WEB
LOANS=$(aws ec2 run-instances --image-id $AMI --instance-type $TYPE --subnet-id $PRIV \
  --private-ip-address 10.30.11.10 \
  --security-group-ids $SGLOANS --iam-instance-profile Name=akiba-ec2-profile --user-data file://loans.sh \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=akiba-loans}]' \
  --query 'Instances[0].InstanceId' --output text); save LOANS
aws ec2 wait instance-running --instance-ids $WEB $LOANS
aws ec2 describe-instances --instance-ids $WEB $LOANS --output table \
  --query "Reservations[].Instances[].{Name:Tags[?Key=='Name']|[0].Value,Private:PrivateIpAddress,Public:PublicIpAddress}"</pre>
<ol start="3">
<li>Wait about a minute for the gateway to boot, then open it from CloudShell, as a mobile app would:</li>
</ol>
<pre>WEBIP=$(aws ec2 describe-instances --instance-ids $WEB \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text); save WEBIP
curl -s http://$WEBIP</pre>""",
 "expected": """<pre>-----------------------------------------------
|              DescribeInstances              |
+----------------+---------------+------------+
|      Name      |    Private    |   Public   |
+----------------+---------------+------------+
|  akiba-gateway |  10.30.1.48   |  3.250.x.x |
|  akiba-loans   |  10.30.11.10  |  None      |
+----------------+---------------+------------+
&lt;h1&gt;Akiba mobile-app gateway&lt;/h1&gt;</pre>""",
 "check": "The gateway has a public IP and answers on port 80. The loan server has only <code>10.30.11.10</code>.",
 "extra": """<div class="info-card"><p>💡 <strong>If <code>run-instances</code> says the instance profile is invalid</strong>, the role hadn't spread yet. Wait 15 seconds and run the same command again. <strong>If it says the instance type isn't eligible</strong>, set <code>TYPE=t2.micro; save TYPE</code> and retry.</p></div>""",
 "evidence": [("shot", "block-4", "the instance table and the gateway page in CloudShell")]},
{"title": "The Debug Moment: The Loan Server Has Gone Dark", "short": "Debug: No Way Out",
 "why": "The gateway is managed through Systems Manager. Try the same with the loan server and you'll find it isn't there. The Systems Manager agent works by calling <em>out</em> to AWS over HTTPS, and a server in a subnet with no route out can't call anyone. The same server can't download security patches either. Private must not mean unpatchable.",
 "do": r"""<ol>
<li>Ask Systems Manager which servers it can manage (wait two or three minutes after launch):</li>
</ol>
<pre>aws ssm describe-instance-information \
  --query "InstanceInformationList[].{Id:InstanceId,Ping:PingStatus}" --output table
echo "gateway=$WEB  loans=$LOANS"</pre>
<ol start="2">
<li>Only the gateway is listed. Use it to test the one path that should work, gateway to loan server on 8080:</li>
</ol>
<pre>run $WEB "curl -s -m 5 http://10.30.11.10:8080/health.json || echo UNREACHABLE"</pre>
<ol start="3">
<li>And prove the internet can't reach the loan server, even if someone learns its address. From CloudShell (outside the VPC):</li>
</ol>
<pre>curl -s -m 5 http://10.30.11.10:8080/health.json || echo "UNREACHABLE from the internet"</pre>""",
 "expected": """<pre>----------------------------------
|   DescribeInstanceInformation  |
+-----------------------+--------+
|          Id           | Ping   |
+-----------------------+--------+
|  i-0aaa1111bbbb2222c  | Online |
+-----------------------+--------+
gateway=i-0aaa1111bbbb2222c  loans=i-0ddd3333eeee4444f
{"service":"akiba-loans","status":"ok"}
UNREACHABLE from the internet</pre>""",
 "check": "Only the gateway appears in Systems Manager. The gateway reaches the loan API; CloudShell can't.",
 "manager": "\"Good: the examiner can't reach it. But if we can't even manage the server, how do we patch it next Tuesday? And the credit bureau still needs to see calls from it.\"",
 "evidence": [("shot", "block-5", "the Systems Manager list with only one server, and the two curl results"),
              ("doc", "Block 5 - Why It Went Dark", "Explain, using the route table you built in Block 2, why the loan server can answer the gateway but can't reach Systems Manager.")]},
{"title": "Add a NAT Gateway: One Way Out, From One Address", "short": "NAT Gateway",
 "why": "A NAT gateway sits in the public subnet with its own Elastic IP. Servers in the private subnet send their outbound traffic to it; it forwards that traffic to the internet from its own address and passes replies back. Nothing on the internet can start a connection inward through it. That solves patching, Systems Manager and the credit bureau's allow-list in one move.",
 "do": r"""<ol>
<li>Allocate the bank's fixed outbound address and create the NAT gateway <strong>in the public subnet</strong>. It takes one to three minutes to become available. The hourly charge starts now:</li>
</ol>
<pre>EIP=$(aws ec2 allocate-address --domain vpc \
  --tag-specifications 'ResourceType=elastic-ip,Tags=[{Key=Name,Value=akiba-nat-ip}]' \
  --query AllocationId --output text); save EIP
NAT=$(aws ec2 create-nat-gateway --subnet-id $PUB --allocation-id $EIP \
  --tag-specifications 'ResourceType=natgateway,Tags=[{Key=Name,Value=akiba-nat}]' \
  --query NatGateway.NatGatewayId --output text); save NAT
aws ec2 wait nat-gateway-available --nat-gateway-ids $NAT &amp;&amp; echo "NAT ready"</pre>
<ol start="2">
<li>Give the private subnet its way out:</li>
</ol>
<pre>aws ec2 create-route --route-table-id $PRIVRT --destination-cidr-block 0.0.0.0/0 --nat-gateway-id $NAT</pre>
<ol start="3">
<li>The Systems Manager agent backs off after repeated failures, so restart the loan server to make it try again now. Wait about two minutes, then check:</li>
</ol>
<pre>aws ec2 reboot-instances --instance-ids $LOANS
sleep 120
aws ssm describe-instance-information \
  --query "InstanceInformationList[].{Id:InstanceId,Ping:PingStatus}" --output table</pre>
<ol start="4">
<li>Ask the loan server what address the internet sees, and compare it with the Elastic IP:</li>
</ol>
<pre>run $LOANS "curl -s -m 5 https://checkip.amazonaws.com"
aws ec2 describe-addresses --allocation-ids $EIP --query 'Addresses[0].PublicIp' --output text
run $LOANS "dnf -q check-update &gt;/dev/null; echo updates-reachable-exit-\$?"</pre>""",
 "expected": """<pre>NAT ready
{
    "Return": true
}
(both servers now listed as Online)
52.18.x.x
52.18.x.x
updates-reachable-exit-100</pre><p>The first two addresses are identical. (<code>dnf check-update</code> exits with 100 when updates are available and 0 when there are none; either means the package mirror was reached.)</p>""",
 "check": "Both servers are Online in Systems Manager, and the loan server's outbound address equals the NAT gateway's Elastic IP.",
 "extra": """<div class="info-card"><p>💡 <strong>The classic mistake</strong> is creating the NAT gateway in the <em>private</em> subnet. It is created without complaint but can't reach the internet itself, because its own subnet has no route to the internet gateway. If your servers still can't get out, run <code>aws ec2 describe-nat-gateways --nat-gateway-ids $NAT --query 'NatGateways[0].SubnetId'</code> and compare it with <code>$PUB</code>.</p></div>""",
 "evidence": [("shot", "block-6", "the matching outbound IP and Elastic IP"),
              ("doc", "Block 6 - The Credit Bureau's Allow-List", "Write the short email Wanjiru will send the credit bureau: which address to allow-list, and why it will not change when servers are replaced.")]},
{"title": "Send Loan Documents to S3 Without the NAT Gateway", "short": "S3 Gateway Endpoint",
 "why": "Every byte that goes through a NAT gateway is charged about $0.045 per GB, on top of the hourly fee. Akiba's branches scan around 300 GB of loan agreements a month, which is roughly $13.50 a month spent sending the bank's own files to the bank's own bucket. A gateway endpoint for S3 adds a route that takes S3 traffic straight onto AWS's private network. It is free, and the documents never leave AWS's network.",
 "do": r"""<ol>
<li>Create the documents bucket and let the servers' role read and write loan documents in it:</li>
</ol>
<pre>BUCKET=akiba-loan-docs-$(aws sts get-caller-identity --query Account --output text); save BUCKET
aws s3 mb s3://$BUCKET
aws iam put-role-policy --role-name akiba-ec2-role --policy-name loan-docs \
  --policy-document "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":[\"s3:PutObject\",\"s3:GetObject\"],\"Resource\":\"arn:aws:s3:::$BUCKET/documents/*\"}]}"</pre>
<ol start="2">
<li>Create the gateway endpoint and attach it to the private route table:</li>
</ol>
<pre>VPCE=$(aws ec2 create-vpc-endpoint --vpc-id $VPC --vpc-endpoint-type Gateway \
  --service-name com.amazonaws.$AWS_REGION.s3 --route-table-ids $PRIVRT \
  --query VpcEndpoint.VpcEndpointId --output text); save VPCE
aws ec2 describe-route-tables --route-table-ids $PRIVRT --output table \
  --query "RouteTables[0].Routes[].{To:DestinationCidrBlock||DestinationPrefixListId,Via:GatewayId||NatGatewayId}"</pre>
<ol start="3">
<li>Upload a loan agreement from the loan server and read it back:</li>
</ol>
<pre>run $LOANS "echo LOAN-0001 Mama Mboga kiosk KES 25000 &gt; /tmp/loan-0001.txt &amp;&amp; aws s3 cp /tmp/loan-0001.txt s3://$BUCKET/documents/loan-0001.txt --region $AWS_REGION"
run $LOANS "aws s3 cp s3://$BUCKET/documents/loan-0001.txt - --region $AWS_REGION"</pre>""",
 "expected": """<pre>make_bucket: akiba-loan-docs-123456789012
-------------------------------------------
|           DescribeRouteTables           |
+----------------+------------------------+
|       To       |          Via           |
+----------------+------------------------+
|  10.30.0.0/16  |  local                 |
|  0.0.0.0/0     |  nat-0abc123def4567890 |
|  pl-6da54004   |  vpce-0123456789abcdef |
+----------------+------------------------+
upload: …/tmp/loan-0001.txt to s3://akiba-loan-docs-123456789012/documents/loan-0001.txt
LOAN-0001 Mama Mboga kiosk KES 25000</pre>""",
 "check": "The private route table has three routes, one of them to a <code>pl-…</code> prefix list through your <code>vpce-…</code>, and the loan server can write and read the document.",
 "extra": """<div class="info-card"><p>💡 <strong>Why does S3 win over the 0.0.0.0/0 route?</strong> Routing picks the <em>most specific</em> match. The S3 prefix list contains S3's exact address ranges, which are more specific than \"everything\", so S3 traffic takes the endpoint and everything else takes the NAT gateway. The prefix list ID differs by Region.</p></div>""",
 "evidence": [("shot", "block-7", "the three-route table and the document read back on the loan server"),
              ("doc", "Block 7 - The Saving", "Using today's prices for your Region, what would 300 GB a month of documents cost through the NAT gateway, and what does it cost through the endpoint? Where did you find the prices?")]},
{"title": "Lock the Documents to the Bank's Network", "short": "Bucket Policy on the Endpoint",
 "why": "The endpoint gives the loan server a private path to S3, but anyone with the right credentials could still read loan agreements from anywhere: a laptop in a café, a leaked access key. A bucket policy that denies reading and writing documents unless the request arrives through Akiba's endpoint turns \"private path\" into \"only path\".",
 "do": r"""<ol>
<li>Write and apply the policy. It denies <code>GetObject</code> and <code>PutObject</code> on <code>documents/</code> for <em>every</em> principal, including you, unless the request comes through your endpoint:</li>
</ol>
<pre>cat &gt; policy.json &lt;&lt;EOF
{"Version":"2012-10-17","Statement":[{"Sid":"DocumentsOnlyThroughAkibaVpc","Effect":"Deny",
 "Principal":"*","Action":["s3:GetObject","s3:PutObject"],
 "Resource":"arn:aws:s3:::$BUCKET/documents/*",
 "Condition":{"StringNotEquals":{"aws:SourceVpce":"$VPCE"}}}]}
EOF
aws s3api put-bucket-policy --bucket $BUCKET --policy file://policy.json</pre>
<ol start="2">
<li>Try to read the agreement from CloudShell (outside the VPC), with your administrator permissions:</li>
</ol>
<pre>aws s3 cp s3://$BUCKET/documents/loan-0001.txt -</pre>
<ol start="3">
<li>Now read it from the loan server:</li>
</ol>
<pre>run $LOANS "aws s3 cp s3://$BUCKET/documents/loan-0001.txt - --region $AWS_REGION"</pre>""",
 "expected": """<pre>download failed: s3://akiba-loan-docs-123456789012/documents/loan-0001.txt to - An error occurred (403) when calling the HeadObject operation: Forbidden
LOAN-0001 Mama Mboga kiosk KES 25000</pre>""",
 "check": "CloudShell is refused even with administrator rights; the loan server, inside the VPC, still reads the document.",
 "extra": """<div class="info-card"><p>⚠️ <strong>Don't lock yourself out.</strong> This policy denies only reading and writing documents, so you can still change or delete the policy, list the bucket and delete objects at clean-up. A policy that denied <code>s3:*</code> without exceptions would also block you from removing it; only the account's root user could then delete the policy. Always leave yourself a way to manage the bucket.</p></div>""",
 "evidence": [("shot", "block-8", "the 403 from CloudShell next to the successful read on the loan server"),
              ("doc", "Block 8 - Evidence for the Examiner", "Write the paragraph for the central bank's examiner: which systems can be reached from the internet, how the loan server reaches updates and S3, and the two commands whose output proves it.")]},
],
"cost": {"rows": [
 ("NAT gateway", "About 2–3 hours at ~$0.045/hour", "$0.09–0.14"),
 ("NAT data processed", "Package downloads, under 1 GB, at ~$0.045/GB", "&lt; $0.05"),
 ("2 × public IPv4 (Elastic IP and the gateway's address)", "About 2–3 hours at ~$0.005/hour each", "$0.02–0.03"),
 ("2 × t3.micro servers", "About 2–3 hours (free-tier eligible; ~$0.01/hour each otherwise)", "$0.00–0.06"),
 ("S3 gateway endpoint, VPC, subnets, route tables, security groups", "No charge", "$0.00"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.15–0.30</strong>")],
 "note": "The NAT gateway is the only part with a meaningful hourly charge: about $33 a month if forgotten, plus $3.60 for its Elastic IP. In production, two NAT gateways (one per zone) cost about $66 a month before data. That is why teams route S3 and DynamoDB through free gateway endpoints and look hard at every GB that crosses a NAT.",
 "prompt": "Akiba's loan server downloads about 2 GB of updates a month and sends 300 GB of documents to S3. Estimate the monthly NAT gateway bill with and without the S3 endpoint. Which line would you show the finance director?"},
"debrief": [
 "Today the NAT gateway lives in one Availability Zone. If that zone fails, what stops working for the loan server, and what exactly would you add to remove that single point of failure?",
 "Systems Manager reached the loan server through the NAT gateway. Interface VPC endpoints for <code>ssm</code>, <code>ssmmessages</code> and <code>ec2messages</code> would remove that dependency but cost about $0.01 an hour each, per zone. When would a bank choose them?",
 "Security groups are stateful and network ACLs are stateless. Would a network ACL on the private subnet add anything to today's design? Describe one rule you might add and one way it could break the loan server.",
 "The mobile-app gateway still has a public IP. What would you put in front of it in production, and would the gateway server then still need a public subnet?",
],
"brief": "Write 3–4 sentences Wanjiru can send the board: what the examiner found, what was changed, what it costs per month, and how the bank can show it is fixed.",
"arch_so_far": """AWS Lab 11: Internet ⇄ IGW ⇄ [akiba-public: gateway, NAT]
                                  ↓ NAT (one fixed address)
                        [akiba-private: loan server] ──endpoint──▶ S3 (documents/ locked to the VPC)""",
"learned": "Custom VPCs · CIDR planning · public vs private subnets · route tables and the main route table · internet gateways · NAT gateways and Elastic IPs · fixed outbound addresses for partner allow-lists · security-group references · Systems Manager Run Command without SSH · gateway VPC endpoints and prefix lists · longest-prefix routing · bucket policies with aws:SourceVpce · NAT data-processing costs",
"write_before": ("Wanjiru's Remediation Note", "Wanjiru will attach your note to the bank's response to the examiner. In under 150 words, describe the finding, the new network design, the evidence, and the remaining risks.", "today's design uses one Availability Zone and allows outbound internet access to any address. A production bank would run subnets and NAT gateways in two or three zones, restrict outbound traffic (for example with AWS Network Firewall), add VPC flow logs as an ongoing record, and connect branches through a VPN or AWS Direct Connect."),
"stretch": ("Record Every Connection With VPC Flow Logs", r"""<p>Your evidence so far shows what <em>should</em> happen. Flow logs record what <em>did</em> happen. Create a log group and turn on flow logs for the private subnet:</p>
<pre>aws logs create-log-group --log-group-name /akiba/flow-logs
aws ec2 create-flow-logs --resource-type Subnet --resource-ids $PRIV --traffic-type ALL \
  --log-destination-type cloud-watch-logs --log-group-name /akiba/flow-logs \
  --deliver-logs-permission-arn ROLE-ARN</pre>
<p>Flow logs need a role that can write to CloudWatch Logs. Creating it is part of the challenge: the trust policy uses the service <code>vpc-flow-logs.amazonaws.com</code>. Re-run Block 5's tests and, after about 10 minutes, find <code>ACCEPT</code> entries from 10.30.1.x to 10.30.11.10 on port 8080. Delete the log group and role at clean-up.</p>"""),
"cleanup": ([
 r"""Run the clean-up in order. Each resource must be gone before the one it depends on can be deleted. If CloudShell timed out, run <code>source ~/akiba-tools.sh</code> first:
<pre>aws ec2 terminate-instances --instance-ids $WEB $LOANS --output text
aws ec2 delete-nat-gateway --nat-gateway-id $NAT --output text
aws ec2 delete-vpc-endpoints --vpc-endpoint-ids $VPCE --output text
aws ec2 wait instance-terminated --instance-ids $WEB $LOANS
until [ "$(aws ec2 describe-nat-gateways --nat-gateway-ids $NAT --query 'NatGateways[0].State' --output text)" = deleted ]; do sleep 15; done
aws ec2 release-address --allocation-id $EIP
aws ec2 delete-security-group --group-id $SGLOANS
aws ec2 delete-security-group --group-id $SGWEB
aws ec2 detach-internet-gateway --internet-gateway-id $IGW --vpc-id $VPC
aws ec2 delete-internet-gateway --internet-gateway-id $IGW
aws ec2 delete-subnet --subnet-id $PUB
aws ec2 delete-subnet --subnet-id $PRIV
aws ec2 delete-route-table --route-table-id $PUBRT
aws ec2 delete-route-table --route-table-id $PRIVRT
aws ec2 delete-vpc --vpc-id $VPC</pre>""",
 r"""Empty and delete the bucket (the policy doesn't block deleting objects):
<pre>aws s3api delete-bucket-policy --bucket $BUCKET
aws s3 rb s3://$BUCKET --force</pre>""",
 r"""Remove the role and instance profile:
<pre>aws iam remove-role-from-instance-profile --instance-profile-name akiba-ec2-profile --role-name akiba-ec2-role
aws iam delete-instance-profile --instance-profile-name akiba-ec2-profile
aws iam delete-role-policy --role-name akiba-ec2-role --policy-name loan-docs
aws iam detach-role-policy --role-name akiba-ec2-role --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam delete-role --role-name akiba-ec2-role
rm -f ~/akiba.env</pre>""",
 "If you did the stretch goal, delete the flow-log group <code>/akiba/flow-logs</code> and its role",
], "<code>aws ec2 describe-vpcs --filters Name=tag:Name,Values=akiba-vpc --query 'Vpcs[]'</code> prints <code>[]</code>, and <strong>VPC → NAT gateways</strong> shows <code>akiba-nat</code> as Deleted.",
 "Check the NAT gateway twice. It is the one resource in this lab that keeps charging by the hour."),
"next": ("AWS Lab 12: The Hospital's Shared Scans Folder", "Your servers are private now. Next they need to share files. In AWS Lab 12, radiologists at a Mombasa hospital need one folder that several servers read and write at once. You'll build it on Amazon EFS, control who sees what with access points, and restore a deleted scan from backup.", "lab-12.html", "Continue To AWS Lab 12 →"),
}
