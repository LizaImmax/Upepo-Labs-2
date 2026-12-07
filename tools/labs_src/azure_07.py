LAB = {
"provider": "azure", "num": 7,
"title": "The Logistics Firm's Midnight Server",
"description": "A scenario-based Azure lab: virtual machine scale sets across availability zones, a Standard load balancer with health probes, reimaging and autoscale for a courier company's dispatch system.",
"eyebrow": "Foundational • Microsoft Azure • Compute &amp; Availability",
"hero": "A courier firm's dispatch system lives on one virtual machine, and every reboot strands drivers at the depot. Rebuild it as a scale set spread across availability zones, put a load balancer with a health probe in front, break a server on purpose, and let Azure route around it and grow when the midnight rush arrives.",
"maps_to": "AZ-900 Domain 2 (Azure Architecture &amp; Services: availability zones, VM scale sets, load balancing) and AZ-104 (deploy and manage Azure compute resources)",
"time": "110–130 Minutes", "cost_meta": "~$0.20–0.50 if cleaned up the same day", "level": "Foundational",
"builds_on": "Azure Lab 6 (networks and NSGs) and Azure Lab 3 (scale out vs scale up on App Service). Today you scale virtual machines yourself.",
"prep": [
 "Your Azure free account with Cloud Shell (Bash)",
 "Lab 6 completed or at least read: you'll create an NSG the same way",
 "About 2 hours. Block 8 involves 10–15 minutes of waiting while autoscale reacts; read the debrief questions while you wait",
 "A way to take screenshots",
],
"before_start": ("Set Your Variables", """<pre>RG=rg-habahaba-dispatch
LOC=southafricanorth          # choose a region with availability zones
SIZE=Standard_B1s
az group create --name $RG --location $LOC --tags client=habahaba
az vm list-skus --location $LOC --size $SIZE --query "[0].locationInfo[0].zones" -o tsv</pre>
<div class="success-card">✅ Check: the last command prints zone numbers such as <code>1 2 3</code>. If it prints nothing, your region has no availability zones for this size: pick another region (for example <code>westeurope</code> or <code>eastus</code>) and run the block again.</div>"""),
"context": ("One Server Is a Single Point of Failure", [
 "Every server restarts eventually: for patches, for host maintenance, or because something crashed. When a business runs on one server, every restart is an outage. That's acceptable for a hobby site and unacceptable for a dispatch system that drivers wait on.",
 "The cloud answer is to stop caring about any one server. Run several identical copies built from the same recipe, spread them across separate datacentres, put a load balancer in front that only sends traffic to healthy copies, and replace broken ones instead of nursing them back to health. Engineers summarise this as treating servers as cattle, not pets.",
]),
"scenario": ("Twelve Drivers at the Gate", [
 "Haba Haba Couriers delivers parcels across Mombasa and the coast. Each night at midnight, the dispatch system assigns the next morning's routes, and drivers collect their manifests from 5am.",
 "The system runs on one Azure virtual machine that a former developer built by hand. Two weeks ago it rebooted for updates at 4:50am and didn't come back cleanly. Twelve drivers waited at the depot gate for an hour and a half while the operations lead, Salim Bakari, phoned anyone who knew the password.",
 "Salim isn't technical, but he's clear: <em>\"I want it to keep running if one machine dies. I want it to cope at midnight when every route is calculated at once. And I never want to hear 'only Juma knew how it was set up' again.\"</em>",
]),
"mission": ("Spread, Balance, Heal, Grow", "Rebuild Haba Haba's dispatch front end as a virtual machine scale set across three availability zones, built automatically from a recipe, behind a Standard load balancer with a health probe, with autoscale rules for the midnight rush, and prove each property by breaking it on purpose."),
"decide": [
 "What's the difference between an availability zone, an availability set and a region, and what does each protect against?",
 "How does a load balancer decide a server is unhealthy, and what happens to traffic when it does?",
 "When a server misbehaves, should you log in and fix it, or replace it?",
 "What should trigger scaling, and why should scaling in be slower than scaling out?",
],
"services": ("Scale Sets, Zones and the Load Balancer", [
 "<strong>Virtual machine scale set (VMSS)</strong>: a group of identical VMs created from one model (image, size, configuration). You change the count, not the machines.",
 "<strong>Availability zones</strong>: physically separate datacentres within a region, each with its own power, cooling and networking. Spreading across zones survives a datacentre failure.",
 "<strong>Azure Load Balancer (Standard)</strong>: spreads network traffic across healthy instances. It works at the transport level (TCP/UDP) and is zone-redundant.",
 "<strong>Health probe</strong>: a check the load balancer makes against each instance every few seconds; failing instances stop receiving new traffic.",
 "<strong>Autoscale</strong>: Azure Monitor rules that add or remove instances based on metrics such as CPU.",
 "<strong>cloud-init (custom data)</strong>: a script each new Linux VM runs on first boot, so every instance configures itself identically.",
], "AWS: scale set ≈ Auto Scaling group, custom data ≈ user data, Azure Load Balancer ≈ Network Load Balancer (Application Gateway is closer to the Application Load Balancer you used in AWS Lab 6). Google Cloud: scale set ≈ managed instance group."),
"glossary": [
 "<strong>Availability zone</strong>: a separate datacentre (or group of them) inside a region, connected by a fast private network",
 "<strong>Availability set</strong>: an older option that spreads VMs across racks (fault domains) and maintenance groups (update domains) inside one datacentre",
 "<strong>SLA</strong>: Microsoft's uptime commitment. Two or more VMs across zones: 99.99%. In an availability set: 99.95%. A single VM with premium disks: 99.9%",
 "<strong>Frontend IP</strong>: the public address clients connect to on the load balancer",
 "<strong>Backend pool</strong>: the set of instances the load balancer can send traffic to",
 "<strong>Reimage</strong>: rebuild an instance from the scale set's model, discarding anything changed by hand",
 "<strong>Cooldown</strong>: the minimum wait after a scale action before autoscale acts again, so it doesn't flap",
 "<strong>Instance metadata service</strong>: an address (169.254.169.254) every Azure VM can call to learn its own name, zone and size",
],
"architecture": """[Drivers' phones] ── http://&lt;public IP&gt; ──▶ Standard Load Balancer (zone-redundant)
                                              │  health probe: HTTP GET / on :80 every 5s
                                              ▼
                     ┌─────────── vmss-dispatch (Uniform, Ubuntu, nginx via cloud-init) ───────────┐
                     │  instance in zone 1        instance in zone 2        (zone 3 when scaled)  │
                     └──────────────────────────────────────────────────────────────────────────────┘
                     NSG nsg-dispatch: allow TCP 80 from Internet · no SSH
                     Autoscale: 2–4 instances · +1 when CPU &gt; 70% (5 min) · −1 when CPU &lt; 25% (10 min)""",
"before_build": ("Zones, Sets and Regions", """<table>
<thead><tr><th>Design</th><th>Survives</th><th>Doesn't survive</th><th>SLA</th></tr></thead>
<tbody>
<tr><td>One VM (today's dispatch server)</td><td>Nothing, except a host fault Azure live-migrates around</td><td>Reboots, crashes, updates</td><td>99.9% with premium disks</td></tr>
<tr><td>Availability set</td><td>One rack or one maintenance batch</td><td>Loss of the whole datacentre</td><td>99.95%</td></tr>
<tr><td>Across availability zones</td><td>Loss of a whole datacentre</td><td>Loss of the whole region</td><td>99.99%</td></tr>
<tr><td>Across regions</td><td>Loss of a region</td><td>Mistakes copied everywhere</td><td>Depends on your design</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> 99.9% allows about 43 minutes of downtime a month; 99.99% allows about 4. Haba Haba's 90-minute outage would have broken either promise, but only the single-VM design makes it likely.</p></div>""",
 "In your own words, explain to Salim what an availability zone is and why two servers in two zones are safer than one bigger server."),
"blocks": [
{"title": "The Recipe: Firewall Rules and a First-Boot Script", "short": "NSG &amp; cloud-init",
 "why": "\"Only Juma knew how it was set up\" is the real outage cause. Every instance will build itself from a written recipe, so no knowledge lives in anyone's head. You'll also create the firewall rules first, allowing web traffic and nothing else: no SSH.",
 "do": """<ol>
<li>Create the NSG and allow HTTP from the internet:</li>
</ol>
<pre>az network nsg create -g $RG --name nsg-dispatch --location $LOC -o none
az network nsg rule create -g $RG --nsg-name nsg-dispatch --name allow-http \\
  --priority 100 --direction Inbound --access Allow --protocol Tcp \\
  --source-address-prefixes Internet --destination-port-ranges 80 -o none</pre>
<ol start="2">
<li>Write the first-boot script. It installs nginx and writes a page showing which server and zone answered:</li>
</ol>
<pre>cat &gt; cloud-init.txt &lt;&lt;'EOF'
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - |
    ZONE=$(curl -s -H Metadata:true "http://169.254.169.254/metadata/instance/compute/zone?api-version=2021-02-01&amp;format=text")
    echo "&lt;h1&gt;Haba Haba Dispatch&lt;/h1&gt;&lt;p&gt;Served by $(hostname) in zone ${ZONE:-none}&lt;/p&gt;" &gt; /var/www/html/index.html
EOF
cat cloud-init.txt</pre>""",
 "check": "<code>nsg-dispatch</code> exists with one inbound rule, and <code>cloud-init.txt</code> prints back exactly as above.",
 "evidence": [("doc", "Block 1 - The Recipe", "The script asks the instance metadata service for its zone. Why is it better for a server to discover facts about itself than to have them written into the script?")]},
{"title": "Create the Zone-Spread Scale Set", "short": "Scale Set",
 "why": "One command creates the scale set, its load balancer, a public IP and a backend pool. Spreading across zones 1, 2 and 3 means Azure places instances in different datacentres for you.",
 "do": """<ol>
<li>Create the scale set with two instances (this takes 3–5 minutes):</li>
</ol>
<pre>az vmss create -g $RG --name vmss-dispatch --location $LOC \\
  --image Ubuntu2204 --vm-sku $SIZE --instance-count 2 \\
  --zones 1 2 3 --orchestration-mode Uniform --upgrade-policy-mode Automatic \\
  --lb-sku Standard --nsg nsg-dispatch --custom-data cloud-init.txt \\
  --admin-username azureuser --generate-ssh-keys -o none</pre>
<ol start="2">
<li>See where the instances landed:</li>
</ol>
<pre>az vmss list-instances -g $RG --name vmss-dispatch \\
  --query "[].{id:instanceId, name:osProfile.computerName, zone:zones[0], state:provisioningState}" -o table</pre>
<ol start="3">
<li>In the portal, open the resource group. Alongside the scale set you'll see <code>vmss-dispatchLB</code> (the load balancer) and <code>vmss-dispatchLBPublicIP</code>.</li>
</ol>""",
 "expected": """<pre>Id    Name                Zone    State
----  ------------------  ------  ---------
0     vmss-dispa000000    1       Succeeded
1     vmss-dispa000001    2       Succeeded</pre><p>Your instance IDs and zones may differ (for example IDs 0 and 2). What matters is two instances in two different zones.</p>""",
 "check": "Two instances in different zones, and a load balancer with a public IP in the resource group.",
 "evidence": [("shot", "block-2", "the instance list showing two different zones")]},
{"title": "The Debug Moment: The Load Balancer Serves Nothing", "short": "Debug: Health Probe",
 "why": "Your instances are running nginx, but a load balancer only sends traffic to instances its health probe says are healthy. Haba Haba's old template probed port 8080, where nothing listens. You'll reproduce that mistake, see the symptom, and find the cause with metrics instead of guessing.",
 "do": """<ol>
<li>Add the probe and rule exactly as the old template had them:</li>
</ol>
<pre>az network lb probe create -g $RG --lb-name vmss-dispatchLB --name http-probe \\
  --protocol Http --port 8080 --path / -o none
az network lb rule create -g $RG --lb-name vmss-dispatchLB --name http-rule \\
  --protocol Tcp --frontend-port 80 --backend-port 80 \\
  --frontend-ip-name loadBalancerFrontEnd --backend-pool-name vmss-dispatchLBBEPool \\
  --probe-name http-probe -o none
IP=$(az network public-ip show -g $RG -n vmss-dispatchLBPublicIP --query ipAddress -o tsv)
echo $IP
curl -s -m 10 http://$IP || echo "no response"</pre>
<ol start="2">
<li>In the portal: <code>vmss-dispatchLB</code> → <strong>Monitoring → Metrics</strong> → metric <strong>Health Probe Status</strong> → split by <strong>Backend IP Address</strong>. Every backend sits at 0%.</li>
</ol>""",
 "expected": "<p><code>no response</code> after 10 seconds, and Health Probe Status at 0 for both instances. The servers are fine; the probe is asking the wrong question.</p>",
 "check": "You've seen the timeout and the 0% health probe status.",
 "extra": """<div class="info-card"><p>💡 <strong>Why no error message?</strong> When no backend is healthy, a Standard load balancer has nowhere to send the connection, so it simply goes unanswered. That's why \"the site is down\" and \"the servers are up\" can both be true. Always check probe health before you check the servers.</p></div>""",
 "evidence": [("shot", "block-3", "Health Probe Status at 0% split by backend IP"),
              ("doc", "Block 3 - Symptom vs Cause", "Write down the symptom (what a driver sees) and the cause (what was actually wrong). Why are they so far apart in this case?")]},
{"title": "Fix the Probe and Watch Traffic Spread Across Zones", "short": "Fix &amp; Spread",
 "why": "Point the probe at the port nginx actually serves. Then make ten requests: the load balancer hashes each new connection to a healthy instance, so you'll see answers from both zones.",
 "do": """<ol>
<li>Fix the probe:</li>
</ol>
<pre>az network lb probe update -g $RG --lb-name vmss-dispatchLB --name http-probe --port 80 -o none</pre>
<ol start="2">
<li>Wait 30 seconds, then make ten requests:</li>
</ol>
<pre>for i in $(seq 1 10); do curl -s -m 5 http://$IP | grep -o 'Served by [^&lt;]*'; done | sort | uniq -c</pre>
<ol start="3">
<li>Open <code>http://&lt;your IP&gt;</code> in a browser and refresh a few times.</li>
</ol>""",
 "expected": """<pre>      6 Served by vmss-dispa000000 in zone 1
      4 Served by vmss-dispa000001 in zone 2</pre><p>The split won't be exactly even. The load balancer spreads connections by hashing addresses and ports, not by taking turns.</p>""",
 "check": "Responses come from both instances, each naming a different zone. Health Probe Status climbs to 100%.",
 "evidence": [("shot", "block-4", "the counted responses from two zones")]},
{"title": "Kill a Server and Watch Traffic Route Around It", "short": "Failure Drill",
 "why": "This is the 4:50am reboot, done on purpose. You'll stop nginx on one instance. Its probe fails, the load balancer stops sending it traffic, and drivers never notice.",
 "do": """<ol>
<li>Stop the web server on the first instance (use the first ID from Block 2):</li>
</ol>
<pre>FIRST=$(az vmss list-instances -g $RG -n vmss-dispatch --query "[0].instanceId" -o tsv)
az vmss run-command invoke -g $RG -n vmss-dispatch --instance-id $FIRST \\
  --command-id RunShellScript --scripts "systemctl stop nginx" -o none</pre>
<ol start="2">
<li>Wait 15 seconds and repeat the ten requests:</li>
</ol>
<pre>for i in $(seq 1 10); do curl -s -m 5 http://$IP | grep -o 'Served by [^&lt;]*'; done | sort | uniq -c</pre>""",
 "expected": """<pre>     10 Served by vmss-dispa000001 in zone 2</pre>""",
 "check": "All ten requests are served by the remaining healthy instance, with no errors.",
 "manager": "\"So it survived. But we're now running on one server and nobody was told. How would we find out before the next failure?\"",
 "evidence": [("shot", "block-5", "all requests served by the one healthy instance")]},
{"title": "Replace, Don't Repair: Reimage the Broken Instance", "short": "Reimage",
 "why": "The old habit is to log in and fix the broken server by hand, which creates a unique \"pet\" nobody can rebuild. The scale-set habit is to reimage it from the recipe. Whatever was changed by hand disappears, and cloud-init rebuilds it correctly.",
 "do": """<ol>
<li>Reimage the broken instance (2–4 minutes):</li>
</ol>
<pre>az vmss reimage -g $RG -n vmss-dispatch --instance-ids $FIRST -o none</pre>
<ol start="2">
<li>Repeat the ten requests:</li>
</ol>
<pre>for i in $(seq 1 10); do curl -s -m 5 http://$IP | grep -o 'Served by [^&lt;]*'; done | sort | uniq -c</pre>""",
 "expected": "<p>Both instances answer again. The reimaged one is back in its original zone, built from the same recipe, with nobody logging in.</p>",
 "check": "Traffic is served by both instances again.",
 "extra": """<div class="info-card"><p>💡 Scale sets can do this for you: <strong>automatic instance repairs</strong> replace instances that fail their health check for a set grace period. It's off by default because a bad probe (like Block 3's) would make Azure endlessly replace healthy servers.</p></div>""",
 "evidence": [("doc", "Block 6 - Cattle Not Pets", "Salim asks: \"Why not just log in and restart nginx? It's quicker.\" Give him a two-sentence answer.")]},
{"title": "Autoscale Rules for the Midnight Rush", "short": "Autoscale Rules",
 "why": "Two instances are enough during the day. At midnight, route calculation pegs the CPU. Autoscale adds instances when average CPU stays high and removes them when it falls, within limits you set, so the bill stays predictable.",
 "do": """<ol>
<li>Create the autoscale setting with a floor of 2 and a ceiling of 4:</li>
</ol>
<pre>az monitor autoscale create -g $RG --name autoscale-dispatch \\
  --resource vmss-dispatch --resource-type Microsoft.Compute/virtualMachineScaleSets \\
  --min-count 2 --max-count 4 --count 2 -o none</pre>
<ol start="2">
<li>Add a scale-out rule and a slower scale-in rule:</li>
</ol>
<pre>az monitor autoscale rule create -g $RG --autoscale-name autoscale-dispatch \\
  --condition "Percentage CPU &gt; 70 avg 5m" --scale out 1 -o none
az monitor autoscale rule create -g $RG --autoscale-name autoscale-dispatch \\
  --condition "Percentage CPU &lt; 25 avg 10m" --scale in 1 -o none
az monitor autoscale rule list -g $RG --autoscale-name autoscale-dispatch -o table</pre>
<ol start="3">
<li>In the portal: <code>vmss-dispatch</code> → <strong>Availability + scale → Scaling</strong>. You'll see <em>Custom autoscale</em> with your two rules.</li>
</ol>""",
 "check": "The autoscale setting shows min 2, max 4, and both rules.",
 "extra": """<div class="info-card"><p>💡 <strong>Why is scale-in slower?</strong> Adding a server too early costs a few cents. Removing one too early during a rush drops drivers' requests. Asymmetric rules (5 minutes to grow, 10 to shrink, plus a cooldown) stop the group from flapping up and down.</p></div>""",
 "evidence": [("shot", "block-7", "the Scaling page showing both autoscale rules")]},
{"title": "Simulate Midnight and Watch It Grow", "short": "Scale-Out Test",
 "why": "Rules you haven't tested are guesses. You'll pin the CPU on both instances for 15 minutes and watch autoscale add capacity, then remove it again when the rush ends.",
 "do": """<ol>
<li>Start a 15-minute CPU burn on every instance. <code>systemd-run</code> starts it in the background, so the command returns quickly:</li>
</ol>
<pre>for id in $(az vmss list-instances -g $RG -n vmss-dispatch --query "[].instanceId" -o tsv); do
  az vmss run-command invoke -g $RG -n vmss-dispatch --instance-id $id \\
    --command-id RunShellScript --scripts "systemd-run --unit midnight timeout 900 sh -c 'yes &gt; /dev/null'" -o none
done</pre>
<ol start="2">
<li>Check every 2–3 minutes. Within about 7–10 minutes a third instance appears:</li>
</ol>
<pre>az vmss list-instances -g $RG -n vmss-dispatch --query "[].{id:instanceId, zone:zones[0], state:provisioningState}" -o table</pre>
<ol start="3">
<li>In the portal: <code>vmss-dispatch</code> → <strong>Availability + scale → Scaling → Run history</strong> shows the scale-out event and the reason.</li>
<li>After the burn ends, scale-in happens 10–20 minutes later. You can move on to the debrief and check back.</li>
</ol>""",
 "expected": "<p>A third instance appears, very often in zone 3, because Azure balances instances across the zones you allowed. Run history shows an <em>Autoscale scale up</em> operation citing your CPU rule.</p>",
 "check": "Run history shows at least one scale-out event triggered by your CPU rule.",
 "extra": """<div class="info-card"><p>💡 <strong>If nothing happens after 15 minutes:</strong> B-series VMs are <em>burstable</em>. When their CPU credits run out they are held to a low baseline, and the CPU metric can stay below 70%. Check <strong>Metrics → Percentage CPU</strong> on the scale set. Above 70% for 5 minutes, scale-out should follow; well below it, you've met the burstable limit, which is itself a good debrief answer.</p></div>""",
 "evidence": [("shot", "block-8", "Run history showing the scale-out event"),
              ("doc", "Block 8 - Sizing the Rush", "Midnight route calculation takes 20 minutes. Autoscale needs 5 minutes of high CPU plus a few minutes to boot an instance. What would you change so the extra capacity is ready before midnight, not halfway through?")]},
],
"cost": {"rows": [
 ("2–3 × B1s instances", "About 2 hours (free-account B1s hours)", "$0.00–0.10"),
 ("Standard Load Balancer", "About 2 hours with one rule", "≈ $0.05"),
 ("Standard public IP", "About 2 hours", "≈ $0.01"),
 ("OS disks", "About 2 hours", "&lt; $0.05"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.10–0.50</strong>")],
 "note": "A Standard load balancer costs roughly $18 a month before data. Two small instances across zones cost about the same as one bigger VM, and Haba Haba's 90-minute outage cost twelve drivers' morning, late deliveries and customer refunds. Use the Azure pricing calculator for your region.",
 "prompt": "Price two B2s instances across zones plus a Standard load balancer for a month in your region. Compare it with one D2s v5 VM. Which would you recommend to Salim, and why?"},
"debrief": [
 "Autoscale reacts to CPU after the fact. Azure autoscale also supports schedule-based rules. Design a schedule for Haba Haba's midnight rush, and say whether you'd keep the CPU rule as well.",
 "You used a Standard load balancer. When would Haba Haba need Application Gateway instead (think HTTPS, paths such as /api and /admin, and a web application firewall)?",
 "Both zones are in one region. A regional outage would still take dispatch down. What would a second region cost Haba Haba in money and complexity, and is it worth it for a courier firm?",
 "The instances still need a database for the routes. Which part of this design is now the single point of failure, and which earlier lab gives you the answer?",
],
"brief": "Write 3–4 sentences for Salim to share with Haba Haba's directors: what happens now when a server fails, how the system copes at midnight, and what it costs compared with the old single server.",
"arch_so_far": """Azure Lab 6: segmented VNets ⇄ peering
Azure Lab 7: [Drivers] → Load Balancer (probe :80) → vmss-dispatch across zones 1 · 2 · 3
                                                      autoscale 2–4 on CPU""",
"learned": "Availability zones vs availability sets vs regions · SLAs · VM scale sets (Uniform) · cloud-init custom data · instance metadata service · Standard Load Balancer · frontend, backend pool, rule and probe · Health Probe Status metric · symptom vs cause · reimage instead of repair · automatic instance repairs · autoscale rules, limits and cooldown · asymmetric scale-out and scale-in · burstable VM credits",
"write_before": ("Salim's Reliability Note", "In under 150 words, tell Salim what changed, what you tested, and the one remaining risk.", "the dispatch front end now survives a server or a datacentre failure, but it still depends on a single database and a single region, and autoscale reacts minutes after load arrives. For production you'd add a scheduled scale-out before midnight, a zone-redundant database, and an alert when healthy instance count drops."),
"stretch": ("Get Told When Capacity Drops", """<p>Answer the manager's Block 5 question. In the portal, open <code>vmss-dispatchLB</code> → <strong>Alerts → Create alert rule</strong>. Signal: <strong>Health Probe Status</strong>, aggregation <strong>Average</strong>, threshold <strong>less than 100</strong> over 5 minutes. Create an action group that emails you. Stop nginx on one instance again (Block 5) and wait for the email. Delete the alert rule and action group at clean-up.</p>"""),
"cleanup": ([
 "Delete the resource group, which removes the scale set, load balancer, public IP, NSG and autoscale setting: <code>az group delete --name $RG --yes --no-wait</code>",
 "If you did the stretch goal, the alert rule and action group are in the same resource group and go with it",
 "Delete <code>cloud-init.txt</code> from Cloud Shell if you like: <code>rm cloud-init.txt</code>",
], "<code>az group exists --name rg-habahaba-dispatch</code> prints <code>false</code>."),
"next": ("Azure Lab 8: The Retailer's Lost Weekend", "Servers that heal themselves still can't undo a ransomware attack: a bad change replicates to every copy. In Azure Lab 8, a supermarket chain loses a weekend of sales data. You'll protect a VM with Azure Backup, destroy its data on purpose and restore it from the vault.", "azure-lab-8.html", "Continue To Azure Lab 8 →"),
}
