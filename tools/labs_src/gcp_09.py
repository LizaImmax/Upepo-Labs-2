BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/gcp/pikipiki"
LAB = {
"provider": "gcp", "num": 9,
"title": "The Ride-Hailing App on Kubernetes",
"description": "A scenario-based Google Cloud lab: GKE Autopilot, Deployments and Services, rolling updates, readiness probes, rollbacks and Horizontal Pod Autoscaling for a motorbike ride-hailing app.",
"eyebrow": "Foundational • Google Cloud • Containers &amp; Kubernetes",
"hero": "A motorbike ride-hailing app ships updates several times a day, and last Friday's release took matching offline for 40 minutes at rush hour. Run it on GKE Autopilot, roll out a new version with zero downtime, watch a broken release get stopped by a readiness probe, roll back in seconds and let the app scale itself.",
"maps_to": "Google Cloud Associate Cloud Engineer (deploy and implement GKE: Autopilot clusters, Deployments, Services, rollouts and autoscaling) and Cloud Digital Leader (containers and Kubernetes)",
"time": "100–120 Minutes", "cost_meta": "~$0.30–0.80 if cleaned up the same day", "level": "Foundational",
"builds_on": "GCP Lab 3 (containers on Cloud Run) and GCP Lab 8 (instance groups behind a load balancer). Kubernetes combines both ideas: containers, kept running and load balanced by a controller.",
"prep": [
 "Your Google Cloud project with billing enabled, and Cloud Shell (it has <code>kubectl</code> installed)",
 f'The Pikipiki manifests (you\'ll download them in Block 2). For reference: <a class="download-link" href="assets/labs/gcp/pikipiki/boda-api.yaml" download>boda-api.yaml</a>, <a class="download-link" href="assets/labs/gcp/pikipiki/boda-api-v2.yaml" download>boda-api-v2.yaml</a>',
 "About 2 hours. Creating the cluster takes 5–10 minutes",
 "A way to take screenshots",
],
"before_start": ("Cloud Shell Variables and APIs", """<pre>PROJECT=$(gcloud config get-value project)
REGION=africa-south1           # use us-central1 if a command says the region isn't available
gcloud services enable container.googleapis.com
gcloud config set compute/region $REGION</pre>
<div class="info-card"><p>💡 Cloud Shell forgets variables when the session restarts; <code>kubectl</code> keeps its connection to the cluster in <code>~/.kube/config</code>, so only the variables need pasting again.</p></div>"""),
"context": ("Containers Need a Captain", [
 "A container packages an app with everything it needs, so it runs the same everywhere. Running one container is easy. Running hundreds, keeping the right number alive, replacing failed ones, updating them without downtime and spreading traffic across them is a full-time job. <strong>Kubernetes</strong> (Greek for helmsman) is the open-source system that does that job.",
 "You describe what you want in a file: \"three copies of version 1, reachable on port 80\". Kubernetes compares that with reality and continuously fixes the difference. <strong>GKE Autopilot</strong> is Google's managed Kubernetes where you don't manage the servers (nodes) at all: you describe your pods and pay for what they request.",
]),
"scenario": ("Rush Hour in Kampala", [
 "Pikipiki matches passengers with motorbike taxis (bodabodas) in Kampala and Entebbe. At 6pm, thousands of people leaving work request rides at once, and the matching API has to answer within a second, or riders go to a competitor.",
 "Last Friday at 5:45pm, a developer deployed a new version straight over the old one on their single server. The new version had a configuration mistake and never started properly. Matching was down for 40 minutes, the busiest 40 minutes of the week, while the team worked out how to reinstall the old version.",
 "The head of engineering, Ronald, wants three guarantees: <em>\"A bad release must never take the app down. Rolling back must take seconds, not 40 minutes. And when rush hour comes, we must grow without anyone being awake to do it.\"</em>",
]),
"mission": ("Declare, Roll Out, Catch, Roll Back, Scale", "Run Pikipiki's matching API on a GKE Autopilot cluster from declarative manifests, update it with a zero-downtime rolling update, let a readiness probe stop a broken release before users see it, roll back with one command, and add a Horizontal Pod Autoscaler for rush hour."),
"decide": [
 "Why describe the desired state in a file instead of running commands to change things?",
 "How can an app be updated while it's serving traffic, with no downtime?",
 "How does Kubernetes know a new version is ready for traffic?",
 "What should the app scale on, and what are sensible minimums and maximums?",
],
"services": ("GKE and Kubernetes Objects", [
 "<strong>GKE Autopilot</strong>: managed Kubernetes in which Google provisions, scales and secures the nodes. You pay per pod resource request.",
 "<strong>Pod</strong>: the smallest unit Kubernetes runs: one or more containers that share a network address.",
 "<strong>Deployment</strong>: keeps a set number of identical pods running and manages updates between versions.",
 "<strong>Service (type LoadBalancer)</strong>: one stable address for a changing set of pods. On GKE, type LoadBalancer creates a Google Cloud load balancer with a public IP.",
 "<strong>Readiness probe</strong>: a check Kubernetes runs against each pod; only pods that pass receive traffic.",
 "<strong>Horizontal Pod Autoscaler (HPA)</strong>: adds or removes pods based on metrics such as CPU use.",
], "AWS: GKE ≈ Amazon EKS (Autopilot ≈ EKS Auto Mode or Fargate). Azure: Azure Kubernetes Service (AKS Automatic). Kubernetes objects are the same on every cloud, which is a large part of its appeal."),
"glossary": [
 "<strong>Manifest</strong>: a YAML file describing Kubernetes objects and their desired state",
 "<strong>Declarative</strong>: you state what you want; the system works out how to get there",
 "<strong>Replica</strong>: one copy of a pod",
 "<strong>Rolling update</strong>: replacing pods a few at a time, so some are always serving",
 "<strong>maxSurge / maxUnavailable</strong>: how many extra pods may be added, and how many may be missing, during a rolling update",
 "<strong>Revision</strong>: a numbered snapshot of a Deployment's pod template, kept for rollbacks",
 "<strong>kubectl</strong>: the command-line tool for talking to a Kubernetes cluster",
 "<strong>Resource requests</strong>: how much CPU and memory a pod asks for; Autopilot bills on these and the HPA measures CPU against them",
],
"architecture": """ Riders' phones
       │ http://&lt;EXTERNAL-IP&gt;
       ▼
 Service boda-api (type LoadBalancer) ── sends traffic only to READY pods
       │
 Deployment boda-api  (rolling update: maxSurge 1, maxUnavailable 0)
   ├─ pod hello-app:1.0  ✔ ready      readiness probe: GET / on :8080
   ├─ pod hello-app:1.0  ✔ ready
   └─ pod hello-app:1.0  ✔ ready      HPA: 3–8 pods, target 30% CPU
 GKE Autopilot cluster boda-cluster ($REGION) ── Google manages the nodes""",
"before_build": ("Imperative vs Declarative", """<table>
<thead><tr><th></th><th>Last Friday (imperative)</th><th>Kubernetes (declarative)</th></tr></thead>
<tbody>
<tr><td>How you deploy</td><td>Run steps on the server in order</td><td>Apply a file describing the end state</td></tr>
<tr><td>If a step fails halfway</td><td>The server is in an unknown state</td><td>Kubernetes keeps trying to reach the declared state; old pods keep serving</td></tr>
<tr><td>Rolling back</td><td>Remember and redo the old steps</td><td>Return to the previous revision with one command</td></tr>
<tr><td>Record of what's running</td><td>In someone's head</td><td>In the manifest, in version control</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> Kubernetes is a loop that keeps comparing \"what you asked for\" with \"what's running\" and fixing the difference. Almost everything in this lab is that loop at work.</p></div>""",
 "Ronald asks why he can't just keep deploying the way they did on Friday, but more carefully. In two or three sentences, explain what the declarative approach gives Pikipiki that \"more careful\" doesn't."),
"blocks": [
{"title": "Create an Autopilot Cluster", "short": "Cluster",
 "why": "Autopilot creates a regional cluster with its control plane managed by Google. There are no nodes to size: they appear when you deploy pods. This keeps the lab focused on the app, not the servers.",
 "do": """<ol>
<li>Create the cluster (5–10 minutes):</li>
</ol>
<pre>gcloud container clusters create-auto boda-cluster --region $REGION</pre>
<ol start="2">
<li>Check that <code>kubectl</code> is connected (the create command sets this up for you):</li>
</ol>
<pre>kubectl get nodes
kubectl get namespaces</pre>""",
 "expected": """<pre>No resources found
NAME              STATUS   AGE
default           Active   4m
gke-managed-...   Active   4m
kube-system       Active   4m
...</pre><p>An Autopilot cluster may show no nodes, or a couple, until you deploy something. That's normal: Google adds nodes as pods need them.</p>""",
 "check": "<code>kubectl get namespaces</code> lists <code>default</code> and <code>kube-system</code>.",
 "extra": """<div class="info-card"><p>💡 <strong>If <code>kubectl</code> says it can't connect</strong>, run <code>gcloud container clusters get-credentials boda-cluster --region $REGION</code>.</p></div>""",
 "evidence": [("shot", "block-1", "the cluster in the console under Kubernetes Engine → Clusters, mode Autopilot")]},
{"title": "Deploy Version 1 From a Manifest", "short": "Deploy v1",
 "why": "The manifest declares three replicas of version 1 with a readiness probe, and a Service that load balances across them. Read it before applying it: notice <code>maxUnavailable: 0</code>, which means \"never remove a working pod before its replacement is ready\".",
 "do": f"""<ol>
<li>Download and read the manifests:</li>
</ol>
<pre>mkdir -p ~/boda &amp;&amp; cd ~/boda
BASE={BASE}
curl -fsSO $BASE/boda-api.yaml
curl -fsSO $BASE/boda-api-v2.yaml
cat boda-api.yaml</pre>
<ol start="2">
<li>Apply version 1 and watch the pods start (the first time takes 2–4 minutes while Autopilot adds nodes; press <kbd>Ctrl</kbd>+<kbd>C</kbd> when all three are Running and 1/1 ready):</li>
</ol>
<pre>kubectl apply -f boda-api.yaml
kubectl get pods -w</pre>
<ol start="3">
<li>Wait for the Service's external IP (1–2 minutes), then call it:</li>
</ol>
<pre>kubectl get service boda-api
IP=$(kubectl get service boda-api -o jsonpath='{{.status.loadBalancer.ingress[0].ip}}')
curl -s http://$IP</pre>""",
 "expected": """<pre>NAME                        READY   STATUS    RESTARTS   AGE
boda-api-7d9c6b5f8b-2xkqp   1/1     Running   0          2m
boda-api-7d9c6b5f8b-h8l4n   1/1     Running   0          2m
boda-api-7d9c6b5f8b-wz9tc   1/1     Running   0          2m

Hello, world!
Version: 1.0.0
Hostname: boda-api-7d9c6b5f8b-h8l4n</pre><p>A warning that Autopilot adjusted resource requests is normal. If <code>IP</code> is empty, the external IP is still pending: wait a minute and set it again.</p>""",
 "check": "Three pods are ready and the API answers <code>Version: 1.0.0</code> through the Service's external IP.",
 "evidence": [("shot", "block-2", "three ready pods and the Version 1.0.0 response")]},
{"title": "Self-Healing: Delete a Pod", "short": "Self-Healing",
 "why": "The Deployment declares three replicas. If one disappears, reality no longer matches the declaration, so Kubernetes creates a replacement within seconds. No one is paged.",
 "do": """<ol>
<li>Delete one pod and immediately list them:</li>
</ol>
<pre>POD=$(kubectl get pods -l app=boda-api -o jsonpath='{.items[0].metadata.name}')
kubectl delete pod $POD
kubectl get pods -l app=boda-api</pre>""",
 "expected": """<pre>pod "boda-api-7d9c6b5f8b-2xkqp" deleted
NAME                        READY   STATUS              RESTARTS   AGE
boda-api-7d9c6b5f8b-h8l4n   1/1     Running             0          6m
boda-api-7d9c6b5f8b-p3v7d   0/1     ContainerCreating   0          2s
boda-api-7d9c6b5f8b-wz9tc   1/1     Running             0          6m</pre>""",
 "check": "A new pod with a different name appears immediately, and three are ready again within a minute.",
 "evidence": [("doc", "Block 3 - The Control Loop", "Explain, using what you just saw, what \"desired state\" means. Who or what created the new pod?")]},
{"title": "A Zero-Downtime Rolling Update to Version 2", "short": "Rolling Update",
 "why": "Now the update that went wrong last Friday, done properly. You'll keep calling the API in a loop while you change the image to version 2. The rolling update adds one new pod, waits until it's ready, removes one old pod, and repeats. The loop should never fail.",
 "do": """<ol>
<li>In a second Cloud Shell tab (the <strong>+</strong> button), set <code>IP</code> again and start a loop:</li>
</ol>
<pre>IP=$(kubectl get service boda-api -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
while true; do curl -s -m 2 http://$IP | grep Version || echo FAILED; sleep 0.5; done</pre>
<ol start="2">
<li>In the first tab, update the image and watch the rollout:</li>
</ol>
<pre>kubectl set image deployment/boda-api hello-app=us-docker.pkg.dev/google-samples/containers/gke/hello-app:2.0
kubectl rollout status deployment/boda-api
kubectl rollout history deployment/boda-api</pre>
<ol start="3">
<li>Watch the second tab: answers change from 1.0.0 to 2.0.0. Stop the loop with <kbd>Ctrl</kbd>+<kbd>C</kbd>.</li>
</ol>""",
 "expected": """<pre>Waiting for deployment "boda-api" rollout to finish: 1 out of 3 new replicas have been updated...
...
deployment "boda-api" successfully rolled out

REVISION  CHANGE-CAUSE
1         &lt;none&gt;
2         &lt;none&gt;</pre><p>In the loop: a mix of <code>Version: 1.0.0</code> and <code>Version: 2.0.0</code> during the rollout, then only 2.0.0, and no <code>FAILED</code> lines.</p>""",
 "check": "The rollout succeeds, the history shows two revisions, and the loop never printed FAILED.",
 "evidence": [("shot", "block-4", "the loop switching from 1.0.0 to 2.0.0 with no failures")]},
{"title": "The Debug Moment: Friday's Broken Release", "short": "Debug: Readiness",
 "why": "Now replay last Friday. <code>boda-api-v2.yaml</code> is the developer's release, and it contains a mistake in the readiness probe. First roll back to version 1 so you start from the same place, then apply the broken release and see what Kubernetes does with it.",
 "do": """<ol>
<li>Roll back to version 1, then apply Friday's file:</li>
</ol>
<pre>kubectl rollout undo deployment/boda-api
kubectl rollout status deployment/boda-api
kubectl apply -f boda-api-v2.yaml
sleep 60
kubectl get pods -l app=boda-api
curl -s http://$IP | grep Version</pre>
<ol start="2">
<li>Ask Kubernetes why the new pod isn't ready:</li>
</ol>
<pre>NEW=$(kubectl get pods -l app=boda-api --field-selector=status.phase=Running -o jsonpath='{range .items[*]}{.metadata.name} {.status.containerStatuses[0].ready}{"\\n"}{end}' | grep false | cut -d' ' -f1 | head -1)
kubectl describe pod $NEW | grep -A3 -i "readiness"
diff boda-api.yaml boda-api-v2.yaml</pre>""",
 "expected": """<pre>NAME                        READY   STATUS    RESTARTS   AGE
boda-api-5b8d7c9f4d-k2m8x   0/1     Running   0          60s
boda-api-7d9c6b5f8b-h8l4n   1/1     Running   0          3m
boda-api-7d9c6b5f8b-p3v7d   1/1     Running   0          3m
boda-api-7d9c6b5f8b-wz9tc   1/1     Running   0          3m
Version: 1.0.0

  Warning  Unhealthy  ...  Readiness probe failed: Get "http://10.x.x.x:8081/": dial tcp 10.x.x.x:8081: connect: connection refused

&lt;               port: 8080
&gt;               port: 8081</pre>""",
 "check": "One new pod is stuck at 0/1 ready, the three old pods are still serving version 1, and the events show the probe checking port 8081, where nothing listens.",
 "extra": """<div class="info-card"><p>💡 <strong>This is the whole point.</strong> The broken pod never received traffic, and because <code>maxUnavailable</code> is 0, no working pod was removed. Riders never noticed. On Friday's single server, the same mistake was a 40-minute outage. If left alone, the rollout stops after 10 minutes with <code>ProgressDeadlineExceeded</code>, which a deployment pipeline would treat as a failed release.</p></div>""",
 "evidence": [("shot", "block-5", "the stuck 0/1 pod next to three healthy version 1 pods"),
              ("doc", "Block 5 - Why Users Didn't Notice", "Explain to Ronald, in plain words, why this broken release didn't take Pikipiki down.")]},
{"title": "Roll Back in Seconds, Then Fix Forward", "short": "Rollback",
 "why": "Rolling back means returning the Deployment to its previous revision. It's one command, and it's fast because the old pods are still there. Then you fix the manifest and release version 2 properly.",
 "do": """<ol>
<li>Roll back and time it:</li>
</ol>
<pre>time kubectl rollout undo deployment/boda-api
kubectl get pods -l app=boda-api</pre>
<ol start="2">
<li>Fix the probe port in the file, apply it, and confirm:</li>
</ol>
<pre>sed -i 's/port: 8081/port: 8080/' boda-api-v2.yaml
kubectl apply -f boda-api-v2.yaml
kubectl rollout status deployment/boda-api
curl -s http://$IP | grep Version</pre>""",
 "expected": """<pre>deployment.apps/boda-api rolled back
real    0m1.2s
...
deployment "boda-api" successfully rolled out
Version: 2.0.0</pre>""",
 "check": "The rollback command returns in about a second, the stuck pod disappears, and the fixed version 2 rolls out successfully.",
 "manager": "\"Rollback took a second. So why did it take us 40 minutes on Friday?\"",
 "evidence": [("doc", "Block 6 - Friday's Post-Mortem", "Answer the manager in three sentences, then name one more safeguard you'd add before a release reaches production.")]},
{"title": "Scale for Rush Hour", "short": "Autoscale",
 "why": "Rush hour shouldn't need a person. A Horizontal Pod Autoscaler watches the pods' CPU use against what they requested, and adds pods when it's high. Autopilot then adds nodes for the new pods automatically. You'll create rush-hour traffic from inside the cluster.",
 "do": """<ol>
<li>Create the autoscaler (3 to 8 pods, aiming for 30% CPU):</li>
</ol>
<pre>kubectl autoscale deployment boda-api --cpu-percent=30 --min=3 --max=8</pre>
<ol start="2">
<li>Start four load generators that call the API non-stop:</li>
</ol>
<pre>kubectl create deployment rush-hour --image=busybox:1.36 --replicas=4 \\
  -- /bin/sh -c "while true; do wget -q -O /dev/null http://boda-api; done"</pre>
<ol start="3">
<li>Watch the autoscaler over 3–6 minutes (<kbd>Ctrl</kbd>+<kbd>C</kbd> to stop watching):</li>
</ol>
<pre>kubectl get hpa boda-api -w</pre>
<ol start="4">
<li>End rush hour and watch it scale back (scale-in waits about 5 minutes on purpose):</li>
</ol>
<pre>kubectl delete deployment rush-hour
kubectl get hpa boda-api -w</pre>""",
 "expected": """<pre>NAME       REFERENCE             TARGETS        MINPODS   MAXPODS   REPLICAS   AGE
boda-api   Deployment/boda-api   cpu: 2%/30%    3         8         3          1m
boda-api   Deployment/boda-api   cpu: 58%/30%   3         8         3          3m
boda-api   Deployment/boda-api   cpu: 41%/30%   3         8         6          4m</pre><p>Your numbers will differ. The pattern is: CPU rises above the target and REPLICAS increases. <code>&lt;unknown&gt;/30%</code> for the first minute or two is normal while metrics start.</p>""",
 "check": "The HPA's REPLICAS rises above 3 under load and returns to 3 some minutes after the load stops.",
 "extra": """<div class="info-card"><p>💡 <strong>If REPLICAS stays at 3</strong> because CPU stays under 30%, add more load with <code>kubectl scale deployment rush-hour --replicas=8</code>. New pods may sit in <code>Pending</code> for a minute or two while Autopilot adds a node: that's the cluster scaling, not an error.</p></div>""",
 "evidence": [("shot", "block-7", "the HPA with REPLICAS above 3 under load")]},
],
"cost": {"rows": [
 ("GKE Autopilot cluster fee", "About 2 hours (one zonal or Autopilot cluster's fee is covered by the monthly free tier credit)", "$0.00–0.20"),
 ("Pod resource requests", "3–8 pods × 0.25 vCPU / 0.5 GiB, plus load generators, for about 2 hours", "≈ $0.20–0.50"),
 ("Service load balancer", "About 1.5 hours", "≈ $0.04"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.30–0.80</strong>")],
 "note": "Autopilot bills for the CPU, memory and storage your pods request, plus a cluster management fee (around $0.10 an hour, with a monthly credit that covers one cluster). Pikipiki's 40-minute rush-hour outage meant thousands of unmatched rides and riders trying a competitor's app, some for good.",
 "prompt": "Estimate a month for Pikipiki: on average 6 pods of 0.5 vCPU and 1 GiB, rising to 15 at rush hour for 3 hours a day, plus one load balancer. Use the GKE pricing page or the pricing calculator."},
"debrief": [
 "Readiness probes decide whether a pod gets traffic. Liveness probes decide whether a pod gets restarted. What would go wrong if you used Friday's wrong port in a <em>liveness</em> probe instead?",
 "Ronald wants the manifests in Git and every release to go through review. Which Google Cloud service (or tool) would apply the files automatically after a merge?",
 "The HPA scales on CPU. Pikipiki's real bottleneck at rush hour is the number of open ride requests. How could you scale on that instead?",
 "When would Pikipiki be better served by Cloud Run (GCP Lab 3) than by GKE? When is GKE worth the extra complexity?",
],
"brief": "Write 3–4 sentences for Ronald to share with Pikipiki's founders: what happens now when a bad release is pushed, how fast a rollback is, how the app copes at rush hour, and roughly what it costs.",
"arch_so_far": """GCP Lab 7: Cloud SQL (HA + PITR)
GCP Lab 8: global load balancer → instance groups on two continents
GCP Lab 9: Service (LB) → Deployment boda-api on GKE Autopilot
             rolling updates · readiness probes · rollback · HPA 3–8 pods""",
"learned": "Containers and orchestration · Kubernetes desired state and the control loop · GKE Autopilot · manifests and kubectl apply · pods, Deployments and Services · Service type LoadBalancer · self-healing · rolling updates with maxSurge and maxUnavailable · readiness probes · reading pod events · rollout status, history and undo · fixing forward · Horizontal Pod Autoscaler and resource requests · Autopilot node provisioning",
"write_before": ("Ronald's Release Safety Note", "In under 150 words, explain what protects Pikipiki from a bad release now, what you tested, and what still depends on people.", "readiness probes only catch failures they test for: a version that starts correctly but matches riders to the wrong bikes would still roll out. Releases also still happen by hand from a laptop. Automated tests and a deployment pipeline are the next safeguards."),
"stretch": ("Record Why Each Revision Exists", """<p><code>kubectl rollout history</code> showed <code>&lt;none&gt;</code> under CHANGE-CAUSE. Annotate the current revision: <code>kubectl annotate deployment/boda-api kubernetes.io/change-cause=\"v2.0.0: new matching algorithm, probe fixed\"</code>, then check the history again. Then look at the Deployment in the console (<strong>Kubernetes Engine → Workloads → boda-api</strong>) and find the revision history, events and the HPA's chart.</p>"""),
"cleanup": ([
 "Delete the app objects (this also releases the Service's load balancer): <code>kubectl delete hpa boda-api; kubectl delete -f ~/boda/boda-api.yaml</code>",
 "If <code>rush-hour</code> still exists: <code>kubectl delete deployment rush-hour</code>",
 "Delete the cluster (5 minutes): <code>gcloud container clusters delete boda-cluster --region $REGION --quiet</code>",
 "Remove the manifests if you like: <code>rm -rf ~/boda</code>",
], "<code>gcloud container clusters list</code> shows nothing, and <code>gcloud compute forwarding-rules list</code> shows no rule left by the Service.",
 "Deleting the Service before the cluster matters: it tells GKE to remove the Google Cloud load balancer it created. If a forwarding rule is still listed afterwards, delete it with <code>gcloud compute forwarding-rules delete &lt;name&gt; --region $REGION</code>."),
"next": ("GCP Lab 10: The Insurer's Observability Overhaul", "Pikipiki can release safely, but how does anyone know the app is actually healthy for riders? In GCP Lab 10, an insurer's claims API is \"up\" on every dashboard while customers can't submit claims. You'll build uptime checks, log-based metrics, an SLO and an alert that reflects what customers actually experience.", "gcp-lab-10.html", "Continue To GCP Lab 10 →"),
}
