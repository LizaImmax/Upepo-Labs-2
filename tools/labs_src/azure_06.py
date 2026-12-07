LAB = {
"provider": "azure", "num": 6,
"title": "The Hospital Network That Couldn't Talk",
"description": "A scenario-based Azure lab: virtual networks, subnets, network security groups, VNet peering and Network Watcher for a hospital group connecting a branch clinic.",
"eyebrow": "Foundational • Microsoft Azure • Networking",
"hero": "A hospital group's patient-records server is reachable from places it never should be, and its branch clinic can't reach the systems it needs. Design private address spaces, split tiers into subnets, connect the clinic with peering and prove, with Azure's own tools, exactly who can talk to whom.",
"maps_to": "AZ-900 Domain 2 (Azure Architecture &amp; Services: virtual networks, subnets, peering, network security groups) and AZ-104 (configure and manage virtual networking)",
"time": "100–120 Minutes", "cost_meta": "~$0.05–0.20 if cleaned up the same day", "level": "Foundational",
"builds_on": "Azure Lab 2 (who may change things) and Azure Lab 3 (running an app). Today you decide which machines may talk to each other at all.",
"prep": [
 "Your Azure free account with Cloud Shell working (Bash)",
 "About 2 hours. Blocks 5 and 6 are the heart of the lab: peering first makes things <em>worse</em>, then you fix it",
 "A way to take screenshots",
 "Optional: a sheet of paper. Drawing the two networks and their address ranges before you build is exactly what network engineers do",
],
"before_start": ("Open Cloud Shell and Set Your Variables", """<ol>
<li>Open <code>portal.azure.com</code> → click the Cloud Shell icon (<code>&gt;_</code>) → choose <strong>Bash</strong></li>
<li>Set the variables you'll use all lab. Pick a region near you; keep it the same throughout:</li>
</ol>
<pre>RG=rg-uzima-network
LOC=southafricanorth          # or westeurope, uksouth, eastus ...
SIZE=Standard_B1s             # free-account eligible size
az group create --name $RG --location $LOC --tags client=uzima-hospital</pre>
<div class="success-card">✅ Check: the command prints JSON with <code>"provisioningState": "Succeeded"</code>.</div>
<div class="info-card"><p>💡 Cloud Shell forgets variables when the session times out (about 20 idle minutes). If a later command complains about an empty name, paste the four variable lines again.</p></div>"""),
"context": ("Flat Networks Are How Breaches Spread", [
 "Many serious breaches don't start at the crown jewels. An attacker gets into one ordinary machine, a reception PC or a test server, and then simply walks across a flat network to the database, because nothing in between says no. Security teams call this <em>lateral movement</em>.",
 "The defence is old and simple: divide the network into zones, decide which zone may talk to which on which port, and deny everything else. In Azure, that means virtual networks, subnets and network security groups. It costs almost nothing, and it is one of the first things auditors check.",
]),
"scenario": ("Two Sites, One Problem", [
 "Uzima Hospital Group runs a 200-bed hospital in Eldoret and a new outpatient clinic in Kitale, about 70 km away. The patient-records system runs on Azure: a small web portal and a records server behind it.",
 "A security consultant hired by their insurer ran a scan last month. The records server answered from places it should never be reachable. Everything had been built in one big network with \"allow all\" rules, because \"it was easier to get working\".",
 "Meanwhile the Kitale clinic, set up later by a different contractor in its own Azure network, can't reach the hospital's portal at all, so staff photograph paper forms and send them on WhatsApp.",
 "The ICT manager, Faith Chebet, puts it plainly: <em>\"Kitale staff need the portal. Nobody outside the hospital's own servers should ever touch the records server directly. And next time the insurer asks, I want proof, not a promise.\"</em>",
]),
"mission": ("Segmented, Connected, Proven", "Build Uzima two private virtual networks with separate web and data subnets, connect the Kitale clinic by peering, lock the records server so that only the web tier can reach it, and produce Network Watcher evidence that shows exactly which traffic is allowed and which is denied."),
"decide": [
 "How do you choose address ranges so two networks can be connected later, and what happens if you get it wrong?",
 "Why do the web portal and the records server belong in different subnets?",
 "What does VNet peering actually allow, and why can it make security <em>worse</em> on its own?",
 "How do you prove to an auditor which traffic is allowed, without trusting your own memory of the rules?",
],
"services": ("Virtual Networks, NSGs and Network Watcher", [
 "<strong>Virtual network (VNet)</strong>: your private network in an Azure region, with an address space you choose (for example 10.10.0.0/16). Resources in it talk privately.",
 "<strong>Subnet</strong>: a slice of a VNet's address space. You attach rules and route tables per subnet, so subnets become security zones.",
 "<strong>Network security group (NSG)</strong>: an ordered list of allow and deny rules for traffic in and out of a subnet or network card. Free.",
 "<strong>VNet peering</strong>: connects two VNets over Microsoft's backbone so their resources talk with private IPs, as if on one network.",
 "<strong>Network Watcher</strong>: diagnostic tools for Azure networking, including <em>IP flow verify</em>, which tells you whether a specific packet would be allowed and which rule decided.",
], "AWS: VNet ≈ VPC, subnet ≈ subnet, NSG ≈ a mix of security groups and network ACLs (NSGs are stateful like security groups but have priorities and explicit deny rules like ACLs), VNet peering ≈ VPC peering. Google Cloud: VNet ≈ VPC network (but GCP VPCs are global), NSG ≈ VPC firewall rules."),
"glossary": [
 "<strong>CIDR notation</strong>: 10.10.0.0/16 means \"the first 16 bits are fixed\", so 65,536 addresses from 10.10.0.0 to 10.10.255.255. A /24 is 256 addresses.",
 "<strong>Private address ranges</strong>: 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16 are reserved for private networks and never routed on the internet",
 "<strong>Reserved addresses</strong>: Azure keeps the first four and the last address of every subnet, so the first VM in 10.10.1.0/24 gets 10.10.1.4",
 "<strong>Priority</strong>: NSG rules are checked from the lowest number (100) upwards; the first match wins and the rest are ignored",
 "<strong>Service tag</strong>: a named group of addresses Azure maintains for you, such as <code>VirtualNetwork</code>, <code>Internet</code> or <code>AzureLoadBalancer</code>",
 "<strong>Default rules</strong>: every NSG includes rules at priority 65000+ that allow traffic within the virtual network, allow the Azure load balancer and deny everything else inbound",
 "<strong>Run command</strong>: runs a script inside a VM through the Azure agent, so you can test from a VM that has no public IP and no SSH",
 "<strong>Lateral movement</strong>: an attacker moving from a first compromised machine to others on the same network",
],
"architecture": """Resource group: rg-uzima-network
│
├── vnet-eldoret   10.10.0.0/16  (hospital)
│     ├── snet-web    10.10.1.0/24   vm-web   10.10.1.4  "portal"  :80
│     └── snet-data   10.10.2.0/24   vm-data  10.10.2.4  "records" :8080
│                         └── nsg-data: allow 8080 from snet-web only, deny other VNet traffic
│
├── vnet-kitale    10.20.0.0/16  (clinic)
│     └── snet-clinic 10.20.1.0/24   vm-clinic 10.20.1.4
│
└── Peering  vnet-eldoret ⇄ vnet-kitale
      clinic → portal :80   ✅ allowed
      clinic → records :8080 ❌ denied (proved with IP flow verify)

No VM has a public IP address. You test everything with Run command.""",
"before_build": ("Plan the Addresses Before You Build", """<p class="hero-text">Changing a network's address space after machines are running is painful, and two networks with overlapping ranges can never be peered. Network engineers plan ranges first. Here is Uzima's plan:</p>
<table>
<thead><tr><th>Network</th><th>Range</th><th>Addresses</th><th>Purpose</th></tr></thead>
<tbody>
<tr><td>vnet-eldoret</td><td>10.10.0.0/16</td><td>65,536</td><td>The hospital, with room for many future subnets</td></tr>
<tr><td>└ snet-web</td><td>10.10.1.0/24</td><td>251 usable</td><td>Portal servers staff use</td></tr>
<tr><td>└ snet-data</td><td>10.10.2.0/24</td><td>251 usable</td><td>Records server; nobody uses it directly</td></tr>
<tr><td>vnet-kitale</td><td>10.20.0.0/16</td><td>65,536</td><td>The clinic, and any future clinics</td></tr>
<tr><td>└ snet-clinic</td><td>10.20.1.0/24</td><td>251 usable</td><td>Clinic workstations and servers</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> the two ranges (10.10.x.x and 10.20.x.x) do not overlap. That single decision is what makes peering possible in Block 5. The original contractor gave the clinic 10.10.0.0/16 too. You'll see what that does in Block 8.</p></div>""",
 "In your own words, explain to Faith why the records server should not sit in the same subnet as the portal, using the idea of lateral movement."),
"blocks": [
{"title": "Create the Two Virtual Networks", "short": "VNets &amp; Subnets",
 "why": "The hospital and the clinic are separate sites with separate owners, so they get separate VNets. Inside the hospital, the portal and the records server get separate subnets, because subnets are where you attach security rules.",
 "do": """<ol>
<li>Create the hospital network with its first subnet, then add the data subnet:</li>
</ol>
<pre>az network vnet create --resource-group $RG --location $LOC \\
  --name vnet-eldoret --address-prefixes 10.10.0.0/16 \\
  --subnet-name snet-web --subnet-prefixes 10.10.1.0/24

az network vnet subnet create --resource-group $RG \\
  --vnet-name vnet-eldoret --name snet-data --address-prefixes 10.10.2.0/24</pre>
<ol start="2">
<li>Create the clinic network:</li>
</ol>
<pre>az network vnet create --resource-group $RG --location $LOC \\
  --name vnet-kitale --address-prefixes 10.20.0.0/16 \\
  --subnet-name snet-clinic --subnet-prefixes 10.20.1.0/24</pre>
<ol start="3">
<li>List what you built:</li>
</ol>
<pre>az network vnet list --resource-group $RG \\
  --query "[].{name:name, space:addressSpace.addressPrefixes[0], subnets:join(', ', subnets[].name)}" -o table</pre>
<ol start="4">
<li>In the portal, open <code>vnet-eldoret</code> → <strong>Subnets</strong>. Note the <strong>Available IPs</strong> column says 251, not 256.</li>
</ol>""",
 "expected": """<pre>Name          Space         Subnets
------------  ------------  -------------------
vnet-eldoret  10.10.0.0/16  snet-web, snet-data
vnet-kitale   10.20.0.0/16  snet-clinic</pre>""",
 "check": "Two VNets, three subnets, and the portal shows 251 available addresses per /24 subnet.",
 "evidence": [("shot", "block-1", "the vnet-eldoret Subnets page showing snet-web and snet-data"),
              ("doc", "Block 1 - Reserved Addresses", "Why does a /24 subnet show 251 usable addresses instead of 256? Which five does Azure keep, and why does it matter when you size a small subnet?")]},
{"title": "Three Servers With No Public Address", "short": "VMs (no public IP)",
 "why": "The original build gave every server a public IP \"to make remote access easy\". That is exactly what the scanner found. A records server should never have a public address at all. You'll create three small Linux VMs with private addresses only, and manage them through the Azure agent instead of SSH.",
 "do": """<ol>
<li>Create the three VMs. <code>--public-ip-address ""</code> means \"no public IP\" and <code>--nsg ""</code> means \"no rules on the network card\" (you'll put rules on the subnet instead). <code>--no-wait</code> lets all three build at once:</li>
</ol>
<pre>for spec in "vm-web snet-web vnet-eldoret 10.10.1.4" \\
            "vm-data snet-data vnet-eldoret 10.10.2.4" \\
            "vm-clinic snet-clinic vnet-kitale 10.20.1.4"; do
  set -- $spec
  az vm create --resource-group $RG --location $LOC --name $1 \\
    --image Ubuntu2204 --size $SIZE \\
    --vnet-name $3 --subnet $2 --private-ip-address $4 \\
    --public-ip-address "" --nsg "" \\
    --admin-username azureuser --generate-ssh-keys --no-wait
done</pre>
<ol start="2">
<li>Wait 2–4 minutes, then check they are running:</li>
</ol>
<pre>az vm list --resource-group $RG --show-details \\
  --query "[].{name:name, state:powerState, privateIp:privateIps, publicIp:publicIps}" -o table</pre>""",
 "expected": """<pre>Name       State       PrivateIp    PublicIp
---------  ----------  -----------  ----------
vm-clinic  VM running  10.20.1.4
vm-data    VM running  10.10.2.4
vm-web     VM running  10.10.1.4</pre><p>The <code>PublicIp</code> column is empty for all three. That's the point.</p>""",
 "check": "Three running VMs, each with only a private IP.",
 "extra": """<div class="info-card"><p>💡 <strong>If a VM fails with <code>SkuNotAvailable</code></strong>, that size has no free capacity in your region for free accounts. Set <code>SIZE=Standard_B2ats_v2</code> (also free-account eligible on newer accounts) and re-run the loop; VMs that already exist are left unchanged. If it still fails, delete the resource group and start again in another region.</p></div>""",
 "evidence": [("shot", "block-2", "the VM table showing three private IPs and no public IPs")]},
{"title": "Start the Portal and Records Services, Then Test Inside the Hospital", "short": "Services &amp; First Test",
 "why": "To test a network you need something listening. You'll start two tiny stand-in services: a \"portal\" on port 80 and a \"records API\" on port 8080. Then you'll prove the portal server can reach the records server, which is the one path the hospital actually needs.",
 "do": """<ol>
<li>Start the stand-in services through Run command (it runs as root inside the VM, no SSH needed):</li>
</ol>
<pre>az vm run-command invoke -g $RG -n vm-web --command-id RunShellScript \\
  --scripts "systemd-run --unit portal python3 -m http.server 80 --directory /tmp" \\
  --query "value[0].message" -o tsv

az vm run-command invoke -g $RG -n vm-data --command-id RunShellScript \\
  --scripts "systemd-run --unit records-api python3 -m http.server 8080 --directory /tmp" \\
  --query "value[0].message" -o tsv</pre>
<ol start="2">
<li>Define a small helper so tests are one line. It asks one VM to try a TCP connection to another:</li>
</ol>
<pre>probe() { az vm run-command invoke -g $RG -n $1 --command-id RunShellScript \\
  --scripts "nc -zv -w 3 $2 $3 2&gt;&amp;1 || true" --query "value[0].message" -o tsv | grep -E "succeeded|timed out|refused"; }

probe vm-web 10.10.2.4 8080     # portal → records</pre>
<p>Each Run command takes 20–40 seconds. That's normal: it travels through the Azure control plane, not your network.</p>""",
 "expected": """<pre>Running as unit: portal.service
Running as unit: records-api.service
Connection to 10.10.2.4 8080 port [tcp/http-alt] succeeded!</pre>""",
 "check": "The portal server can open a connection to the records server on port 8080.",
 "evidence": [("shot", "block-3", "Cloud Shell showing the succeeded connection from vm-web to 10.10.2.4:8080"),
              ("doc", "Block 3 - No Rules Yet", "There is no NSG anywhere yet. Which other machines do you think can reach the records server right now? Write your prediction before Block 4.")]},
{"title": "Prove the Clinic Is Cut Off", "short": "Clinic Isolated",
 "why": "Before you connect anything, record the starting point. Two VNets are completely separate by default, even in the same subscription and region. That's the Kitale problem: staff can't reach the portal.",
 "do": """<ol>
<li>From the clinic, try the portal and the records server:</li>
</ol>
<pre>probe vm-clinic 10.10.1.4 80      # clinic → portal
probe vm-clinic 10.10.2.4 8080    # clinic → records</pre>
<ol start="2">
<li>In the portal, open <code>vnet-kitale</code> → <strong>Peerings</strong>. The list is empty.</li>
</ol>""",
 "expected": """<pre>nc: connect to 10.10.1.4 port 80 (tcp) timed out: Operation now in progress
nc: connect to 10.10.2.4 port 8080 (tcp) timed out: Operation now in progress</pre>""",
 "check": "Both connections from vm-clinic time out.",
 "extra": """<div class="info-card"><p>💡 <strong>Timed out vs refused:</strong> "refused" means a machine answered and said nothing is listening on that port. "Timed out" means nothing answered at all: no route, or a rule silently dropped the packet. Learning to read that difference saves hours of debugging.</p></div>""",
 "evidence": [("shot", "block-4", "both timed-out connections from vm-clinic")]},
{"title": "Peer the Clinic to the Hospital", "short": "VNet Peering",
 "why": "Peering joins two VNets over Microsoft's private backbone. No VPN gateway, no public internet, low latency. It is a two-way handshake: each side has to create its half, and traffic flows only when both halves exist.",
 "do": """<ol>
<li>Create the hospital's half and check its state:</li>
</ol>
<pre>az network vnet peering create -g $RG --name eldoret-to-kitale \\
  --vnet-name vnet-eldoret --remote-vnet vnet-kitale --allow-vnet-access \\
  --query peeringState -o tsv</pre>
<ol start="2">
<li>It says <code>Initiated</code>. Now create the clinic's half:</li>
</ol>
<pre>az network vnet peering create -g $RG --name kitale-to-eldoret \\
  --vnet-name vnet-kitale --remote-vnet vnet-eldoret --allow-vnet-access \\
  --query peeringState -o tsv</pre>
<ol start="3">
<li>Re-run the clinic tests from Block 4:</li>
</ol>
<pre>probe vm-clinic 10.10.1.4 80
probe vm-clinic 10.10.2.4 8080</pre>""",
 "expected": """<pre>Initiated
Connected
Connection to 10.10.1.4 80 port [tcp/http] succeeded!
Connection to 10.10.2.4 8080 port [tcp/http-alt] succeeded!</pre>""",
 "check": "Both peerings show <code>Connected</code>, and the clinic can now reach the portal. Look at the second line of output carefully.",
 "manager": "\"Kitale can reach the portal now, great. But the second test also succeeded. Did we just make the insurer's finding worse?\"",
 "evidence": [("shot", "block-5", "the two peerings showing Connected in the portal (vnet-eldoret → Peerings)"),
              ("doc", "Block 5 - What Peering Allows", "Your Block 3 prediction: was it right? Peering connected the networks, but what decided that the clinic could reach the records server on port 8080?")]},
{"title": "The Debug Moment: Peering Opened the Records Server", "short": "Debug: NSG on Data",
 "why": "Peering makes the two VNets one routable network. With no NSG, every machine can reach every port on every other machine, which is exactly the flat network the scanner found. The fix is not to undo peering: it is to put rules on the data subnet that say who may reach the records server.",
 "do": """<ol>
<li>Create an NSG for the data subnet with two rules. The first allows only the web subnet on port 8080. The second denies all other traffic that comes from inside any virtual network, including peered ones:</li>
</ol>
<pre>az network nsg create -g $RG --name nsg-data --location $LOC

az network nsg rule create -g $RG --nsg-name nsg-data --name allow-web-to-records \\
  --priority 100 --direction Inbound --access Allow --protocol Tcp \\
  --source-address-prefixes 10.10.1.0/24 --destination-port-ranges 8080

az network nsg rule create -g $RG --nsg-name nsg-data --name deny-other-vnet-traffic \\
  --priority 4000 --direction Inbound --access Deny --protocol "*" \\
  --source-address-prefixes VirtualNetwork --destination-address-prefixes "*" \\
  --destination-port-ranges "*"</pre>
<ol start="2">
<li>Attach it to the data subnet (rules on a subnet protect every machine in it, including ones added later):</li>
</ol>
<pre>az network vnet subnet update -g $RG --vnet-name vnet-eldoret --name snet-data \\
  --network-security-group nsg-data --query networkSecurityGroup.id -o tsv</pre>
<ol start="3">
<li>Test all three paths again:</li>
</ol>
<pre>probe vm-web 10.10.2.4 8080       # portal → records   (must still work)
probe vm-clinic 10.10.2.4 8080    # clinic → records   (must now fail)
probe vm-clinic 10.10.1.4 80      # clinic → portal    (must still work)</pre>""",
 "expected": """<pre>Connection to 10.10.2.4 8080 port [tcp/http-alt] succeeded!
nc: connect to 10.10.2.4 port 8080 (tcp) timed out: Operation now in progress
Connection to 10.10.1.4 80 port [tcp/http] succeeded!</pre>""",
 "check": "Portal → records works, clinic → records is blocked, clinic → portal still works.",
 "extra": """<div class="info-card"><p>💡 <strong>Why a custom deny rule at 4000?</strong> Every NSG has a built-in rule, <code>AllowVnetInBound</code> at priority 65000, that allows all traffic from the <code>VirtualNetwork</code> service tag, and that tag <em>includes peered VNets</em>. Your deny at 4000 is checked first, so it wins. Your allow at 100 is checked before both, so the portal keeps working. Order is everything.</p></div>""",
 "evidence": [("shot", "block-6", "the three test results after attaching nsg-data"),
              ("doc", "Block 6 - Rule Order", "If you had given the deny rule priority 50 instead of 4000, what would have broken, and why?")]},
{"title": "Prove It the Way an Auditor Would", "short": "IP Flow Verify",
 "why": "Faith asked for proof, not a promise. Network Watcher's IP flow verify asks Azure's own rule engine whether a given packet would be allowed, and names the rule that decided. Effective security rules show the combined rule set a network card really gets.",
 "do": """<ol>
<li>Ask about the clinic reaching the records server:</li>
</ol>
<pre>az network watcher test-ip-flow -g $RG --vm vm-data --direction Inbound \\
  --protocol TCP --local 10.10.2.4:8080 --remote 10.20.1.4:50000 -o table</pre>
<ol start="2">
<li>Now ask about the portal reaching it:</li>
</ol>
<pre>az network watcher test-ip-flow -g $RG --vm vm-data --direction Inbound \\
  --protocol TCP --local 10.10.2.4:8080 --remote 10.10.1.4:50000 -o table</pre>
<ol start="3">
<li>In the portal: <strong>Virtual machines</strong> → <code>vm-data</code> → <strong>Networking</strong> → <strong>Network settings</strong> → <strong>Effective security rules</strong>. Find your two rules above the built-in ones.</li>
</ol>""",
 "expected": """<pre>Access    RuleName
--------  -------------------------------------
Deny      securityRules/deny-other-vnet-traffic
Access    RuleName
--------  -------------------------------------
Allow     securityRules/allow-web-to-records</pre>""",
 "check": "IP flow verify names your deny rule for the clinic and your allow rule for the portal.",
 "extra": """<div class="info-card"><p>💡 Network Watcher is switched on automatically in each region the first time you create a VNet there. It lives in a resource group called <code>NetworkWatcherRG</code>. You'll leave that one in place at clean-up; it costs nothing.</p></div>""",
 "evidence": [("shot", "block-7", "both IP flow verify results"),
              ("doc", "Block 7 - Evidence for the Insurer", "Write the two sentences you would put in the insurer's report, citing the rule names that IP flow verify returned.")]},
{"title": "The Contractor's Mistake: Overlapping Addresses", "short": "Debug: Overlap",
 "why": "The original contractor gave the clinic the same 10.10.0.0/16 range as the hospital. See what Azure does when you try to peer networks like that, so you can recognise the error and explain why planning addresses first matters.",
 "do": """<ol>
<li>Create a copy of the contractor's original clinic network and try to peer it:</li>
</ol>
<pre>az network vnet create -g $RG --location $LOC --name vnet-kitale-legacy \\
  --address-prefixes 10.10.0.0/16 --subnet-name default --subnet-prefixes 10.10.1.0/24 -o none

az network vnet peering create -g $RG --name eldoret-to-legacy \\
  --vnet-name vnet-eldoret --remote-vnet vnet-kitale-legacy --allow-vnet-access</pre>
<ol start="2">
<li>Read the error, then delete the legacy network:</li>
</ol>
<pre>az network vnet delete -g $RG --name vnet-kitale-legacy</pre>""",
 "expected": "<p>The peering fails with an error explaining that the address space of the remote virtual network overlaps with <code>vnet-eldoret</code>'s address space. Azure can't route 10.10.1.4 to two different places, so it refuses.</p>",
 "check": "You've seen the overlap error and deleted <code>vnet-kitale-legacy</code>.",
 "extra": """<div class="info-card"><p>💡 <strong>How real organisations avoid this:</strong> they keep an address plan (a spreadsheet, or Azure's IP Address Management in Virtual Network Manager) and give every site a block from it before anything is built. Re-addressing a live network later means rebuilding it.</p></div>""",
 "evidence": [("shot", "block-8", "the overlapping address space error"),
              ("doc", "Block 8 - Address Plan", "Uzima plans three more clinics. Propose an address range for each, and explain how your choice keeps every future peering possible.")]},
],
"cost": {"rows": [
 ("3 × B1s virtual machines", "About 2 hours (free account includes 750 B1s hours a month for 12 months)", "$0.00–0.10"),
 ("3 × OS disks", "About 2 hours", "&lt; $0.05"),
 ("VNets, subnets, NSGs, Network Watcher checks", "Configuration only", "$0.00"),
 ("VNet peering data", "A few KB each way", "&lt; $0.01"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.00–0.20</strong>")],
 "note": "Segmentation itself is free: VNets, subnets and NSGs carry no charge. Peering bills per GB crossing it (around $0.01/GB each way within a region), which for a portal used by one clinic is a few dollars a month at most. Compare that with the cost of a breach notification to every patient on file.",
 "prompt": "Estimate how much data the Kitale clinic would send across the peering in a month (records viewed per day × average page size). What would the peering cost? Is it worth a written approval?"},
"debrief": [
 "Kitale is 70 km away and in its own building. In real life it isn't in Azure: it's an office with PCs. What would you use instead of VNet peering to connect a physical clinic to vnet-eldoret?",
 "You put the NSG on the subnet, not on each network card. Give one advantage and one situation where you would want rules on a single network card as well.",
 "Peering is not transitive: if a third clinic peered with vnet-kitale, it could not reach vnet-eldoret through it. Is that a bug or a feature for a hospital?",
 "Your deny rule blocks all virtual network traffic to the data subnet except the portal. What would break if the hospital later added a backup server in a new subnet, and how would you change the rules?",
],
"brief": "Write 3–4 sentences for Uzima's ICT manager to send the insurer: how the records server is now protected, how the Kitale clinic is connected, and how this was verified.",
"arch_so_far": """Azure Lab 6: [vnet-kitale] ⇄ peering ⇄ [vnet-eldoret]
                                   ├── snet-web  (portal :80)
                                   └── snet-data (records :8080) ← nsg-data: web only""",
"learned": "Virtual networks · CIDR planning · reserved subnet addresses · subnets as security zones · VMs without public IPs · Run command · network security groups · rule priority · default rules and the VirtualNetwork tag · VNet peering and its two halves · non-transitive peering · Network Watcher IP flow verify · effective security rules · overlapping address spaces · timed out vs refused",
"write_before": ("Faith's Network Summary", "Faith will forward your summary to the insurer. In under 150 words, describe the before and after, the rule that protects the records server, and the evidence.", "today's design controls traffic between Azure networks only. It doesn't encrypt traffic, inspect it, or connect the physical clinic. For production you'd add a VPN gateway or ExpressRoute for the physical sites, Azure Bastion for admin access, and NSG flow logs for an ongoing record."),
"stretch": ("Turn On NSG Flow Evidence", """<p>IP flow verify answers \"would this be allowed?\". Flow logs record what actually happened. In the portal, open <strong>Network Watcher → Flow logs → + Create</strong>, choose <strong>Virtual network</strong> flow logs for <code>vnet-eldoret</code>, and send them to a new storage account. Re-run the Block 6 probes, wait about 10 minutes, and find the JSON files in the storage account's <code>insights-logs-flowlogflowevent</code> container. Look for <code>D</code> (denied) entries from 10.20.1.4.</p>
<p>Flow logs add storage costs, so delete the storage account at clean-up.</p>"""),
"cleanup": ([
 "Delete the resource group, which removes all three VMs, disks, networks, peerings and the NSG: <code>az group delete --name $RG --yes --no-wait</code>",
 "Leave <code>NetworkWatcherRG</code> in place: Network Watcher costs nothing when idle",
 "If you did the stretch goal, delete its storage account too (it lives in the resource group you chose)",
], "After a few minutes, <code>az group exists --name rg-uzima-network</code> prints <code>false</code>."),
"next": ("Azure Lab 7: The Logistics Firm's Midnight Server", "Your networks are segmented. Now the servers inside them have to survive. In Azure Lab 7, a courier firm's dispatch system goes down every time its one server restarts. You'll spread it across availability zones with a scale set and a load balancer, and watch it heal itself.", "azure-lab-7.html", "Continue To Azure Lab 7 →"),
}
