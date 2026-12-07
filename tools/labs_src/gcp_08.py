LAB = {
"provider": "gcp", "num": 8,
"title": "The Streaming Startup's Global Launch",
"description": "A scenario-based Google Cloud lab: instance templates, managed instance groups in two regions, a global external Application Load Balancer, health checks and firewall rules, and Cloud CDN for a music-streaming startup.",
"eyebrow": "Foundational • Google Cloud • Global Load Balancing",
"hero": "A music-streaming startup is launching in Africa and Europe on the same day, from one server in Iowa. Build identical servers on two continents from one template, put a single global address in front of them, find out why the load balancer thinks every server is dead, and cache the album art at the edge.",
"maps_to": "Google Cloud Associate Cloud Engineer (deploy and implement compute and load balancing: managed instance groups, health checks, Cloud Load Balancing, Cloud CDN)",
"time": "100–120 Minutes", "cost_meta": "~$0.10–0.40 if cleaned up the same day", "level": "Foundational",
"builds_on": "GCP Lab 2 (one VM with a startup script) and Azure Lab 7 (a load balancer and health probe in one region). Today the same ideas go global.",
"prep": [
 "Your Google Cloud project with billing enabled, and Cloud Shell",
 "The project's <code>default</code> VPC network (new projects have one; check with <code>gcloud compute networks list</code>)",
 "About 2 hours. The load balancer takes 5–10 minutes to start serving after it's created",
 "A way to take screenshots",
],
"before_start": ("Cloud Shell Variables and APIs", """<pre>PROJECT=$(gcloud config get-value project)
ZONE_AF=africa-south1-a        # Johannesburg
ZONE_EU=europe-west1-b         # Belgium
gcloud services enable compute.googleapis.com
gcloud compute networks list --format="value(name)"</pre>
<div class="success-card">✅ Check: <code>default</code> is listed. If it isn't, create it with <code>gcloud compute networks create default --subnet-mode auto</code> and add an SSH firewall rule only if you need one later.</div>"""),
"context": ("Close to the Listener", [
 "Every request travels: from a phone in Lagos to a server in Iowa and back is about 20,000 km and a quarter of a second, before the server does any work. For a web page it's noticeable; for music that should start instantly, it's the difference between a user staying and leaving.",
 "Google Cloud's <strong>global external Application Load Balancer</strong> gives you one IP address announced from Google's edge locations worldwide. A listener connects to the nearest edge, and Google's private network carries the request to the closest healthy servers. Add <strong>Cloud CDN</strong> and popular files are served from the edge itself without reaching your servers at all.",
]),
"scenario": ("Launch Day for Sauti", [
 "Sauti is a Nairobi startup streaming music by African artists. After a successful year in Kenya, they're launching in Nigeria, South Africa and among the diaspora in the UK and France, all on the same Friday, with a well-known Afrobeats artist releasing an album exclusively on the platform.",
 "Their whole service runs on one VM in <code>us-central1</code>, chosen because it was the default. A load test from Lagos showed album pages taking over two seconds, and the VM fell over at a tenth of the expected launch traffic.",
 "The CTO, Wanjiku Mwangi, gives you the brief: <em>\"Servers in Africa and Europe. One address for the apps, because I can't ship different app versions per country. If a region goes down, the other one takes over. And the album cover will be requested millions of times: don't make our servers send it millions of times.\"</em>",
]),
"mission": ("Template, Groups, One Global Address, Cache", "Build Sauti's front end from an instance template into managed instance groups in Johannesburg and Belgium, put them behind a global Application Load Balancer with one IP address, fix the firewall rule that keeps every server \"unhealthy\", drain a region to prove failover, and enable Cloud CDN for the album art."),
"decide": [
 "Why build servers from a template instead of configuring each one?",
 "How does one IP address reach servers on two continents, and how does Google choose which one serves you?",
 "Where do health checks come from, and what has to allow them through?",
 "What content should be cached at the edge, and what shouldn't?",
],
"services": ("Instance Groups, Load Balancing and CDN", [
 "<strong>Instance template</strong>: a saved recipe for a VM: machine type, image, network tags and startup script.",
 "<strong>Managed instance group (MIG)</strong>: a group of identical VMs created from a template, which it can recreate when one fails and resize on demand.",
 "<strong>Global external Application Load Balancer</strong>: a layer-7 (HTTP/HTTPS) load balancer with a single anycast IP served from Google's edge worldwide. It's built from parts: forwarding rule → target proxy → URL map → backend service → instance groups.",
 "<strong>Health check</strong>: probes sent by Google's systems to each VM. Only healthy VMs get traffic.",
 "<strong>Firewall rules and network tags</strong>: VPC rules that allow or deny traffic to VMs carrying a given tag.",
 "<strong>Cloud CDN</strong>: caching at Google's edge, turned on per backend service.",
], "AWS: MIG ≈ Auto Scaling group, instance template ≈ launch template, global Application Load Balancer ≈ CloudFront + ALBs or Global Accelerator, Cloud CDN ≈ CloudFront. Azure: VM scale sets with Azure Front Door."),
"glossary": [
 "<strong>Anycast IP</strong>: one address announced from many places at once; the internet routes you to the nearest",
 "<strong>Latency</strong>: the delay before data starts arriving, mostly caused by distance",
 "<strong>Backend service</strong>: the load balancer's list of instance groups, plus its health check and settings like CDN",
 "<strong>URL map</strong>: rules that send different paths (for example <code>/api</code> and <code>/static</code>) to different backends",
 "<strong>Named port</strong>: a label (here <code>http</code> → 80) that tells the load balancer which port the group serves on",
 "<strong>Edge location / PoP</strong>: one of Google's sites around the world where users' traffic enters Google's network",
 "<strong>Cache hit / miss</strong>: whether the edge already had the file (hit) or had to fetch it from your servers (miss)",
 "<strong>Draining</strong>: removing a backend from service on purpose, for maintenance or a test",
],
"architecture": """ Listeners in Lagos, Joburg, London, Paris
              │ one anycast IP (port 80)
              ▼
 Google edge ── Cloud CDN (album art cached here) ── forwarding rule fr-sauti
                                                       └▶ target proxy ─▶ URL map ─▶ backend service be-sauti
                                                                                       │ health check :80
                                   ┌───────────────────────────────────────────────────┴───────────────┐
                                   ▼                                                                   ▼
                     MIG sauti-af (africa-south1-a)                                       MIG sauti-eu (europe-west1-b)
                     VMs from template sauti-tpl                                          VMs from template sauti-tpl
 Firewall: allow tcp:80 to tag "web" from 130.211.0.0/22 and 35.191.0.0/16 (Google's health checks and proxies)""",
"before_build": ("One Region, Many Regions, or the Edge?", """<table>
<thead><tr><th>Design</th><th>Lagos listener's experience</th><th>If a region fails</th></tr></thead>
<tbody>
<tr><td>One VM in Iowa (today)</td><td>Slow: every request crosses the Atlantic twice</td><td>Total outage</td></tr>
<tr><td>Regional load balancer in one region</td><td>Better if the region is close</td><td>Total outage</td></tr>
<tr><td>Global load balancer, two regions</td><td>Enters Google's network nearby; served by the closest healthy region</td><td>The other region takes over</td></tr>
<tr><td>Plus Cloud CDN</td><td>Popular files come straight from the edge</td><td>Cached files may still be served</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> the apps only ever see one address. Which servers answer is Google's decision, made per request, based on distance, health and capacity.</p></div>""",
 "Explain to Wanjiku, in plain words, why a listener in Lagos might be served from Johannesburg while one in Paris is served from Belgium, through the same IP address."),
"blocks": [
{"title": "Write the Recipe: an Instance Template", "short": "Template",
 "why": "Every Sauti server must be identical, wherever it runs. The template holds the recipe: a small machine, Debian, the <code>web</code> network tag your firewall rules will target, and a startup script that installs nginx, writes a page naming its zone, and adds an album cover image.",
 "do": """<ol>
<li>Write the startup script:</li>
</ol>
<pre>cat &gt; sauti-startup.sh &lt;&lt;'EOF'
#!/bin/bash
apt-get update -y &amp;&amp; apt-get install -y nginx
ZONE=$(curl -s -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/zone | sed 's#.*/##')
echo "&lt;h1&gt;Sauti&lt;/h1&gt;&lt;p&gt;Served by $(hostname) in $ZONE&lt;/p&gt;" &gt; /var/www/html/index.html
mkdir -p /var/www/html/static
cat &gt; /var/www/html/static/album-cover.svg &lt;&lt;'SVG'
&lt;svg xmlns="http://www.w3.org/2000/svg" width="600" height="600"&gt;&lt;rect width="600" height="600" fill="#0b3d91"/&gt;&lt;circle cx="300" cy="300" r="180" fill="#f5b700"/&gt;&lt;text x="300" y="320" font-size="48" text-anchor="middle" fill="#0b3d91" font-family="sans-serif"&gt;SAUTI&lt;/text&gt;&lt;/svg&gt;
SVG
EOF</pre>
<ol start="2">
<li>Create the template:</li>
</ol>
<pre>gcloud compute instance-templates create sauti-tpl --machine-type e2-micro \\
  --image-family debian-12 --image-project debian-cloud --tags web \\
  --metadata-from-file startup-script=sauti-startup.sh</pre>""",
 "check": "The template <code>sauti-tpl</code> is created with the tag <code>web</code>.",
 "evidence": [("doc", "Block 1 - Why a Template?", "Sauti's old server was set up by hand. List two problems that causes on launch day that a template avoids.")]},
{"title": "Create Instance Groups on Two Continents", "short": "MIGs",
 "why": "A managed instance group keeps the right number of VMs running from the template and replaces any that are deleted. You'll create one group in Johannesburg and one in Belgium, and label port 80 as <code>http</code> so the load balancer knows where to send traffic.",
 "do": """<ol>
<li>Create the two groups and set their named port:</li>
</ol>
<pre>gcloud compute instance-groups managed create sauti-af --template sauti-tpl --size 1 --zone $ZONE_AF
gcloud compute instance-groups managed create sauti-eu --template sauti-tpl --size 1 --zone $ZONE_EU
gcloud compute instance-groups set-named-ports sauti-af --named-ports http:80 --zone $ZONE_AF
gcloud compute instance-groups set-named-ports sauti-eu --named-ports http:80 --zone $ZONE_EU</pre>
<ol start="2">
<li>See the VMs the groups created:</li>
</ol>
<pre>gcloud compute instances list --filter="name~sauti" --format="table(name, zone.basename(), status, tags.items)"</pre>""",
 "expected": """<pre>NAME           ZONE            STATUS   ITEMS
sauti-af-x7k2  africa-south1-a RUNNING  ['web']
sauti-eu-q9m4  europe-west1-b  RUNNING  ['web']</pre>""",
 "check": "Two VMs are running, one per group, both tagged <code>web</code>.",
 "extra": """<div class="info-card"><p>💡 <strong>If <code>e2-micro</code> isn't available in a zone</strong>, try another zone in the same region (for example <code>africa-south1-b</code>) and update the variable, or use <code>e2-small</code>.</p></div>""",
 "evidence": [("shot", "block-2", "the two VMs in two regions")]},
{"title": "Assemble the Global Load Balancer", "short": "Load Balancer",
 "why": "The global load balancer is built from five parts, each with one job. Building them one by one with the CLI is the clearest way to see how they connect; the console's wizard creates the same parts.",
 "do": """<ol>
<li>Health check and backend service, with both groups added:</li>
</ol>
<pre>gcloud compute health-checks create http hc-sauti --port 80 --request-path /
gcloud compute backend-services create be-sauti --global --protocol HTTP --port-name http \\
  --health-checks hc-sauti --load-balancing-scheme EXTERNAL_MANAGED
gcloud compute backend-services add-backend be-sauti --global --instance-group sauti-af --instance-group-zone $ZONE_AF
gcloud compute backend-services add-backend be-sauti --global --instance-group sauti-eu --instance-group-zone $ZONE_EU</pre>
<ol start="2">
<li>URL map, target proxy, a global IP address and the forwarding rule:</li>
</ol>
<pre>gcloud compute url-maps create um-sauti --default-service be-sauti
gcloud compute target-http-proxies create tp-sauti --url-map um-sauti
gcloud compute addresses create ip-sauti --global --ip-version IPV4
gcloud compute forwarding-rules create fr-sauti --global --load-balancing-scheme EXTERNAL_MANAGED \\
  --address ip-sauti --target-http-proxy tp-sauti --ports 80
LBIP=$(gcloud compute addresses describe ip-sauti --global --format="value(address)")
echo "Sauti's address: http://$LBIP"</pre>""",
 "check": "All five parts exist and you have the global IP address.",
 "evidence": [("doc", "Block 3 - The Five Parts", "In one line each, write what the forwarding rule, target proxy, URL map, backend service and health check do.")]},
{"title": "The Debug Moment: Every Server Is \"Unhealthy\"", "short": "Debug: Firewall",
 "why": "Give the load balancer 5 minutes, then try the address. It won't work, and the health status tells you why: every backend is unhealthy, yet the VMs are running nginx perfectly well. The probes come from Google's own health-checking systems, and the VPC firewall blocks them by default.",
 "do": """<ol>
<li>Try the site and check backend health:</li>
</ol>
<pre>curl -s -m 10 -o /dev/null -w "%{http_code}\\n" http://$LBIP
gcloud compute backend-services get-health be-sauti --global \\
  --format="table(backend.basename(), status.healthStatus[0].healthState)"</pre>
<ol start="2">
<li>Look at the firewall rules that exist:</li>
</ol>
<pre>gcloud compute firewall-rules list --filter="network=default" --format="table(name, sourceRanges.list(), allowed[].map().firewall_rule().list(), targetTags.list())"</pre>""",
 "expected": """<pre>502

BACKEND   HEALTH_STATE
sauti-af  UNHEALTHY
sauti-eu  UNHEALTHY</pre><p>You may see <code>404</code> or a connection error instead of 502 while the load balancer is still starting. In the firewall list, nothing allows port 80 from Google's health check ranges.</p>""",
 "check": "Both backends are UNHEALTHY and no firewall rule allows the health checks in.",
 "evidence": [("shot", "block-4", "both backends UNHEALTHY")]},
{"title": "Fix the Firewall and Watch the Map Light Up", "short": "Fix Firewall",
 "why": "Allow port 80 from Google's health check and proxy ranges, <code>130.211.0.0/22</code> and <code>35.191.0.0/16</code>, to VMs tagged <code>web</code> only. With this load balancer, user traffic also arrives from those ranges, so the VMs don't need to be open to the whole internet.",
 "do": """<ol>
<li>Create the rule:</li>
</ol>
<pre>gcloud compute firewall-rules create fw-allow-lb-hc --network default --direction INGRESS \\
  --action allow --rules tcp:80 --source-ranges 130.211.0.0/22,35.191.0.0/16 --target-tags web</pre>
<ol start="2">
<li>Wait about a minute, check health, then request the site ten times:</li>
</ol>
<pre>gcloud compute backend-services get-health be-sauti --global \\
  --format="table(backend.basename(), status.healthStatus[0].healthState)"
for i in $(seq 1 10); do curl -s http://$LBIP | grep -o 'in [a-z0-9-]*'; done | sort | uniq -c</pre>
<ol start="3">
<li>Open <code>http://&lt;LBIP&gt;</code> in your own browser too. Which zone answers you?</li>
</ol>""",
 "expected": """<pre>BACKEND   HEALTH_STATE
sauti-af  HEALTHY
sauti-eu  HEALTHY

     10 in europe-west1-b</pre><p>Cloud Shell runs in a Google data centre near you, so all requests usually go to the nearest healthy region. Your browser may get a different one. That's the global load balancer choosing by proximity.</p>""",
 "check": "Both backends are HEALTHY and the site answers through the single global address.",
 "manager": "\"Could someone bypass the load balancer and hit a VM directly? What would they see?\"",
 "evidence": [("shot", "block-5", "both backends HEALTHY and the site responding")]},
{"title": "Drain a Region and Prove Failover", "short": "Failover",
 "why": "Wanjiku asked what happens when a region goes down. You'll simulate it by shrinking the group that's serving you to zero. The health checks notice, and the load balancer sends everyone to the other continent with no change to the address.",
 "do": """<ol>
<li>Note which zone answered you in Block 5, and resize that group to 0 (the example uses Europe):</li>
</ol>
<pre>gcloud compute instance-groups managed resize sauti-eu --size 0 --zone $ZONE_EU
sleep 60
for i in $(seq 1 10); do curl -s http://$LBIP | grep -o 'in [a-z0-9-]*'; done | sort | uniq -c</pre>
<ol start="2">
<li>Bring it back:</li>
</ol>
<pre>gcloud compute instance-groups managed resize sauti-eu --size 1 --zone $ZONE_EU</pre>""",
 "expected": """<pre>     10 in africa-south1-a</pre><p>If Africa was serving you, resize <code>sauti-af</code> instead and expect Europe. A few requests may fail during the switch.</p>""",
 "check": "With one region empty, every request is served by the other continent through the same IP address.",
 "evidence": [("doc", "Block 6 - Failover Without Changes", "What did the apps and listeners have to change during this failover? Why is that the most important property for Sauti on launch day?")]},
{"title": "Cache the Album Art at the Edge", "short": "Cloud CDN",
 "why": "The album cover will be requested millions of times and never changes. Cloud CDN stores it at Google's edge after the first request, so later requests never reach your VMs. You'll see the difference in the response headers.",
 "do": """<ol>
<li>Turn on Cloud CDN for the backend service:</li>
</ol>
<pre>gcloud compute backend-services update be-sauti --global --enable-cdn --cache-mode CACHE_ALL_STATIC</pre>
<ol start="2">
<li>Wait 2–3 minutes, then request the cover three times and compare the headers:</li>
</ol>
<pre>for i in 1 2 3; do
  curl -s -o /dev/null -D - http://$LBIP/static/album-cover.svg | grep -iE "^(age|content-type):"
  echo ---; sleep 2
done</pre>
<ol start="3">
<li>In the console: <strong>Network services → Cloud CDN</strong> shows <code>be-sauti</code> as an origin, and after a few minutes its hit ratio.</li>
</ol>""",
 "expected": """<pre>content-type: image/svg+xml
---
content-type: image/svg+xml
age: 2
---
content-type: image/svg+xml
age: 4
---</pre><p>The first request is a miss. Later ones carry an <code>age</code> header: the number of seconds the edge has held the file. With <code>CACHE_ALL_STATIC</code>, static files are cached for an hour by default even though nginx sends no caching headers. If you don't see <code>age</code>, wait two more minutes and try again.</p>""",
 "check": "Repeated requests for the album cover carry an <code>age</code> header, so they were served from the edge.",
 "extra": """<div class="info-card"><p>💡 <strong>What not to cache:</strong> personalised pages, a user's playlists, and anything behind a login. <code>CACHE_ALL_STATIC</code> caches static file types such as images, CSS and JavaScript, and leaves HTML pages alone unless your server says they're cacheable.</p></div>""",
 "evidence": [("shot", "block-7", "the age header on the second and third requests")]},
],
"cost": {"rows": [
 ("2 × e2-micro VMs", "About 2 hours", "≈ $0.02–0.04"),
 ("Forwarding rule (global)", "About 2 hours", "≈ $0.05"),
 ("Global static IP while in use", "About 2 hours", "≈ $0.01"),
 ("Load balancer and CDN data", "A few MB", "&lt; $0.01"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.10–0.40</strong>")],
 "note": "The load balancer's forwarding rule costs roughly $18 a month, plus data processed. CDN egress is cheaper than serving from VMs, and every cache hit is load your servers never see. One failed launch weekend would cost Sauti the artist's trust and the press coverage it was counting on.",
 "prompt": "Estimate a month for Sauti: 2 × e2-medium per region, one global load balancer, and 5 TB served of which 80% are CDN cache hits. Use the Google Cloud pricing calculator."},
"debrief": [
 "Sauti's apps need HTTPS. What would you add to the load balancer, and where would the certificate come from?",
 "Each group has a fixed size of 1. How would you make each group grow on launch night, and which signal would you scale on?",
 "The firewall rule only admits Google's ranges. Why is that safer than allowing port 80 from <code>0.0.0.0/0</code>, and what would still reach the VMs?",
 "The new album's cover is cached for an hour. The label sends a corrected cover 10 minutes after launch. What do you do?",
],
"brief": "Write 3–4 sentences for Wanjiku to share with investors: how listeners on two continents are served, what happens if a region fails, how the album art is delivered, and the monthly cost.",
"arch_so_far": """GCP Lab 6: Pub/Sub event pipeline
GCP Lab 7: Cloud SQL (HA + PITR)
GCP Lab 8: one anycast IP ─▶ Cloud CDN ─▶ global Application LB ─┬─▶ MIG Johannesburg
                                                                └─▶ MIG Belgium
           firewall: only Google's health-check/proxy ranges on :80""",
"learned": "Latency and distance · instance templates · managed instance groups and named ports · the five parts of a global Application Load Balancer · anycast IPs · health checks and Google's source ranges · firewall rules with network tags · symptom vs cause (unhealthy backends with healthy servers) · cross-region failover by draining · Cloud CDN cache modes · cache hits, misses and the age header · what not to cache",
"write_before": ("Sauti's Launch Readiness Note", "In under 150 words, tell Wanjiku what's ready, what you tested and what's still missing before Friday.", "the site still uses plain HTTP and fixed-size groups. Before launch it needs HTTPS with a managed certificate, autoscaling on each group, and a plan for replacing cached files quickly. The VMs also still have public IP addresses that could be removed."),
"stretch": ("Autoscale Each Region", """<p>Turn on autoscaling for both groups: <code>gcloud compute instance-groups managed set-autoscaling sauti-af --zone $ZONE_AF --min-num-replicas 1 --max-num-replicas 3 --target-load-balancing-utilization 0.6</code> (repeat for <code>sauti-eu</code>). Then set a capacity on each backend with <code>gcloud compute backend-services update-backend be-sauti --global --instance-group sauti-af --instance-group-zone $ZONE_AF --balancing-mode RATE --max-rate-per-instance 50</code>. Read about how the load balancer overflows to the next-closest region when one is full.</p>"""),
"cleanup": ([
 "Delete the load balancer parts in this order: <code>gcloud compute forwarding-rules delete fr-sauti --global --quiet</code>, <code>gcloud compute target-http-proxies delete tp-sauti --quiet</code>, <code>gcloud compute url-maps delete um-sauti --quiet</code>, <code>gcloud compute backend-services delete be-sauti --global --quiet</code>, <code>gcloud compute health-checks delete hc-sauti --quiet</code>",
 "Release the address: <code>gcloud compute addresses delete ip-sauti --global --quiet</code>",
 "Delete the groups (and their VMs): <code>gcloud compute instance-groups managed delete sauti-af --zone $ZONE_AF --quiet</code> and the same for <code>sauti-eu</code> with <code>$ZONE_EU</code>",
 "Delete the template and firewall rule: <code>gcloud compute instance-templates delete sauti-tpl --quiet</code> and <code>gcloud compute firewall-rules delete fw-allow-lb-hc --quiet</code>",
], "<code>gcloud compute instances list --filter=\"name~sauti\"</code> and <code>gcloud compute addresses list</code> show nothing from this lab.",
 "If a delete says a resource is in use, delete the item that uses it first (the order above follows that rule)."),
"next": ("GCP Lab 9: The Ride-Hailing App on Kubernetes", "Sauti scaled with whole VMs. In GCP Lab 9, a ride-hailing app ships updates several times a day and can't afford a bad release. You'll run it on GKE Autopilot, roll out a new version, catch a broken one before users see it, and roll back in seconds.", "gcp-lab-9.html", "Continue To GCP Lab 9 →"),
}
