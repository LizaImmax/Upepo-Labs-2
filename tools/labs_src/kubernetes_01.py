BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/kubernetes/haraka-api"
LAB = {
"provider": "kubernetes", "num": 1,
"title": "The App That Only Runs on One Laptop",
"description": "A free scenario-based Kubernetes lab: package an app as a container, run it on a local kind cluster with a Deployment and a Service, debug an ImagePullBackOff, and watch Kubernetes heal, scale and update it.",
"eyebrow": "Free • Kubernetes • Containers &amp; Deployments",
"hero": "A delivery startup's API only runs on its founder's laptop, and it crashes whenever the laptop sleeps. Package it as a container, run several copies on a Kubernetes cluster, break it on purpose, and watch Kubernetes put it back together without anyone touching it.",
"maps_to": "Kubernetes and Cloud Native Associate (KCNA) and Certified Kubernetes Application Developer (CKAD): Pods, Deployments, Services, scaling and rolling updates",
"time": "75–90 Minutes", "cost_meta": "Free: Docker, kind and kubectl on your own computer or a free GitHub Codespace", "level": "Foundational",
"builds_on": "Nothing: this is the first Kubernetes lab. If you've done GCP Lab 9 (GKE Autopilot), today you see the same ideas on a cluster you run yourself.",
"prep": [
 "Docker: Docker Desktop on macOS or Windows, Docker Engine on Linux, or a free <a href=\"https://github.com/codespaces\" target=\"_blank\" rel=\"noopener\">GitHub Codespace</a> (Docker is already installed there)",
 "About 4 GB of free memory for the cluster",
 "💰 Cost: <strong>free</strong>. kind runs a whole Kubernetes cluster inside Docker on your machine; nothing is created in any cloud",
 "About 1 hour 30 minutes",
],
"before_start": ("Install kind and kubectl", """<p><strong>kind</strong> (Kubernetes in Docker) creates a cluster from Docker containers; <strong>kubectl</strong> is the command-line tool for talking to any Kubernetes cluster. On macOS: <code>brew install kind kubectl</code>. On Linux, WSL or a Codespace:</p>
<pre>ARCH=$(uname -m | sed 's/x86_64/amd64/;s/aarch64/arm64/')
curl -fsSLo kind "https://kind.sigs.k8s.io/dl/latest/kind-linux-$ARCH"
curl -fsSLo kubectl "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/$ARCH/kubectl"
chmod +x kind kubectl &amp;&amp; sudo mv kind kubectl /usr/local/bin/
kind version &amp;&amp; kubectl version --client
docker info --format '{{.ServerVersion}}'</pre>
<div class="info-card"><p>💡 If <code>docker info</code> fails, start Docker Desktop (or <code>sudo systemctl start docker</code> on Linux) and try again. On Windows, run everything inside WSL.</p></div>"""),
"context": ("Why Containers, Why Kubernetes", [
 "\"It works on my machine\" is one of the oldest problems in software. A <strong>container</strong> packages an app with exactly the runtime and libraries it needs, so it runs the same on a laptop, a server or any cloud. Docker made containers easy to build; by the late 2010s they had become the standard way to ship services.",
 "Running one container is easy. Running many copies, restarting them when they crash, spreading traffic across them and updating them without downtime is not. <strong>Kubernetes</strong>, originally built at Google and now run by the Cloud Native Computing Foundation, does that work. You describe the state you want, such as \"three copies of this app\", and Kubernetes keeps making reality match it. Every major cloud offers it as a managed service: EKS, AKS and GKE.",
]),
"scenario": ("Haraka Deliveries' Fragile Laptop", [
 "Haraka Deliveries matches motorbike riders with restaurants in Nairobi. Its dispatch API was written by the founder, Brian Mwangi, and it runs in a terminal window on his laptop, exposed through a tunnel. When the laptop sleeps, riders stop receiving orders.",
 "Last Friday, Brian's laptop restarted for an update during the lunch rush. For 40 minutes, 60 riders sat idle and restaurants phoned to complain. A new developer, Zawadi, has joined and can't even get the app running: she has a different Python version.",
 "Brian's request: <em>\"I want it to run the same everywhere, I want more than one copy so one crash doesn't stop us, and I want to update it without taking it down. Show me on your machine first, then we'll move it to the cloud.\"</em>",
]),
"mission": ("Package, Deploy, Break, Heal", "Build Haraka's API into a container image, create a local Kubernetes cluster with kind, run the API as a Deployment with two replicas (and fix the image pull error the first manifest causes), put a Service in front of it, then delete pods, scale to four and roll out a new version while it keeps answering."),
"decide": [
 "What does a container image contain, and why does that fix \"works on my machine\"?",
 "Why describe the desired state instead of starting containers by hand?",
 "How does traffic find a pod when pods come and go with new names and addresses?",
 "What happens to requests while a new version is rolled out?",
],
"services": ("Kubernetes Building Blocks", [
 "<strong>Container image</strong>: a packaged app plus its runtime and libraries, built from a <code>Dockerfile</code>.",
 "<strong>Cluster and nodes</strong>: a cluster is a set of machines (nodes) run by a control plane. kind makes each node a Docker container.",
 "<strong>Pod</strong>: the smallest thing Kubernetes runs, one or more containers sharing a network address.",
 "<strong>Deployment</strong>: keeps a chosen number of identical pods running, and replaces them gradually when you change the template.",
 "<strong>Service</strong>: a stable name and virtual address that load-balances across the pods matching a label.",
 "<strong>kubectl</strong>: the command-line tool; <code>kubectl apply -f</code> sends your desired state to the cluster.",
], "The same YAML runs on Amazon EKS, Azure Kubernetes Service and Google Kubernetes Engine. Only the cluster creation and how images are stored (a registry such as ECR, ACR or Artifact Registry) differ."),
"glossary": [
 "<strong>Desired state</strong>: what you've told Kubernetes you want; controllers work continuously to make it true",
 "<strong>Replica</strong>: one copy of a pod managed by a Deployment",
 "<strong>Label and selector</strong>: key-value tags on objects, and the queries that find them (how a Service finds its pods)",
 "<strong>Manifest</strong>: a YAML file describing Kubernetes objects",
 "<strong>ImagePullBackOff</strong>: a pod status meaning Kubernetes can't get the container image and is waiting before retrying",
 "<strong>Rolling update</strong>: replacing pods a few at a time so the app keeps serving during an update",
 "<strong>Self-healing</strong>: Kubernetes recreating pods that crash or are deleted, to match the desired state",
],
"architecture": """ Your machine (Docker)
 └─ kind cluster "haraka" (control-plane node = a Docker container)
     ├─ Deployment haraka-api  (desired: 2 → 4 replicas, image haraka-api:1.0)
     │    ├─ Pod haraka-api-xxxx  ─┐
     │    ├─ Pod haraka-api-yyyy  ─┤  label app=haraka-api
     │    └─ …                     │
     └─ Service haraka-api (ClusterIP, port 80) ── selects app=haraka-api ── load-balances
          ▲
   kubectl port-forward / a test pod inside the cluster""",
"before_build": ("Laptop Process, Container, or Kubernetes?", """<table>
<thead><tr><th></th><th>App in a terminal</th><th>One container</th><th>Kubernetes Deployment</th></tr></thead>
<tbody>
<tr><td>Same on every machine</td><td>No</td><td>Yes</td><td>Yes</td></tr>
<tr><td>Restarts after a crash</td><td>No</td><td>Only with a restart policy, on one machine</td><td>Yes, on any healthy node</td></tr>
<tr><td>Several copies behind one address</td><td>No</td><td>Manual</td><td>Built in (Service)</td></tr>
<tr><td>Update without downtime</td><td>No</td><td>No</td><td>Rolling update</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> containers solve \"runs the same everywhere\"; Kubernetes solves \"keeps running\". Haraka needs both.</p></div>""",
 "Explain to Brian, without jargon, why his laptop restarting stopped every rider, and what has to be true for one crash not to matter."),
"blocks": [
{"title": "Create the Cluster", "short": "Cluster",
 "why": "A cluster is where Kubernetes runs your pods. kind creates a real, conformant Kubernetes cluster inside Docker in about a minute, so you can learn without a cloud bill.",
 "do": """<ol>
<li>Create the cluster and check its node:</li>
</ol>
<pre>kind create cluster --name haraka
kubectl cluster-info --context kind-haraka
kubectl get nodes</pre>""",
 "expected": "<pre>NAME                   STATUS   ROLES           AGE   VERSION\nharaka-control-plane   Ready    control-plane   45s   v1.3x.x</pre>",
 "check": "<code>kubectl get nodes</code> shows one node with <code>STATUS Ready</code>.",
 "evidence": [("shot", "block-1", "kubectl get nodes showing the Ready node")]},
{"title": "Package the API as a Container Image", "short": "Image",
 "why": "The image is what makes the app identical everywhere. Build it once, test it with plain Docker, then copy it into the kind cluster (kind's nodes can't see images on your machine until you load them).",
 "do": f"""<ol>
<li>Download the app and its Dockerfile, and read both (they're short):</li>
</ol>
<pre>mkdir -p ~/haraka &amp;&amp; cd ~/haraka
curl -fsSLO {BASE}/app.py
curl -fsSLO {BASE}/Dockerfile
cat Dockerfile</pre>
<ol start="2">
<li>Build and test it:</li>
</ol>
<pre>docker build -t haraka-api:1.0 .
docker run -d --name haraka-test -p 8080:8080 haraka-api:1.0
sleep 2; curl -s localhost:8080/; echo
docker rm -f haraka-test</pre>
<ol start="3">
<li>Load the image into the cluster:</li>
</ol>
<pre>kind load docker-image haraka-api:1.0 --name haraka</pre>""",
 "expected": "<pre>{\"service\": \"haraka-api\", \"version\": \"1.0\", \"pod\": \"3f2a9c1d7e44\", \"orders_waiting\": 12}\nImage: \"haraka-api:1.0\" with ID \"sha256:…\" not yet present on node \"haraka-control-plane\", loading...</pre>",
 "check": "The container answers with JSON, and <code>kind load</code> loads <code>haraka-api:1.0</code> onto the node.",
 "evidence": [("doc", "Block 2 - Why containers?", "Zawadi couldn't run the app because of her Python version. Explain in two sentences why the container fixes that.")]},
{"title": "Deploy It (and Fix the Image Pull Error)", "short": "Deployment",
 "why": "A Deployment tells Kubernetes \"keep two copies of this running\". The manifest below has a setting copied from a cloud tutorial that doesn't fit a local cluster. This is the deliberate debug moment: read what Kubernetes tells you, then fix it.",
 "do": """<ol>
<li>Write the manifest and apply it:</li>
</ol>
<pre>cat &gt; deployment.yaml &lt;&lt;'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: haraka-api
spec:
  replicas: 2
  selector:
    matchLabels: { app: haraka-api }
  template:
    metadata:
      labels: { app: haraka-api }
    spec:
      containers:
        - name: api
          image: haraka-api:1.0
          imagePullPolicy: Always
          ports: [{ containerPort: 8080 }]
          env: [{ name: APP_VERSION, value: "1.0" }]
EOF
kubectl apply -f deployment.yaml
sleep 20; kubectl get pods -l app=haraka-api</pre>""",
 "expected": "<pre>NAME                          READY   STATUS             RESTARTS   AGE\nharaka-api-6d9f8b7c5d-4kqzm   0/1     ImagePullBackOff   0          20s\nharaka-api-6d9f8b7c5d-x8w2n   0/1     ErrImagePull       0          20s</pre>",
 "check": "Both pods are stuck in <code>ErrImagePull</code> or <code>ImagePullBackOff</code>. Diagnose and fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: read the events</strong>
<pre>kubectl describe pod -l app=haraka-api | tail -8</pre>
<p>The events say Kubernetes tried to pull <code>docker.io/library/haraka-api:1.0</code> and failed. <code>imagePullPolicy: Always</code> means \"download the image from a registry every time\", ignoring the copy you loaded into the node, and the image was never pushed to any registry. For local images, use <code>IfNotPresent</code>:</p>
<pre>sed -i 's/imagePullPolicy: Always/imagePullPolicy: IfNotPresent/' deployment.yaml
kubectl apply -f deployment.yaml
kubectl rollout status deployment/haraka-api
kubectl get pods -l app=haraka-api -o wide</pre>
<p>On macOS, <code>sed -i</code> needs an empty argument: <code>sed -i '' 's/…/…/' deployment.yaml</code>.</p></div>""",
 "evidence": [("doc", "Block 3 - The pull error", "Which command told you what was wrong, what did it say, and why does the same manifest work in a cloud cluster with a registry?")]},
{"title": "Put a Service in Front", "short": "Service",
 "why": "Pods get new names and addresses whenever they're replaced, so nothing should talk to a pod directly. A Service gives the app one stable name inside the cluster and spreads requests across every pod with the <code>app=haraka-api</code> label.",
 "do": """<ol>
<li>Create the Service:</li>
</ol>
<pre>kubectl expose deployment haraka-api --name haraka-api --port 80 --target-port 8080
kubectl get service haraka-api
kubectl get endpointslices -l kubernetes.io/service-name=haraka-api</pre>
<ol start="2">
<li>Call it six times from a throwaway pod inside the cluster. Watch the <code>pod</code> field:</li>
</ol>
<pre>kubectl run curl --image=curlimages/curl --rm -i --restart=Never -- \\
  sh -c 'for i in 1 2 3 4 5 6; do curl -s haraka-api; echo; done'</pre>
<ol start="3">
<li>From your own machine, forward a local port to the Service (press Ctrl+C to stop):</li>
</ol>
<pre>kubectl port-forward service/haraka-api 8080:80 &amp;
sleep 2; curl -s localhost:8080/; echo; kill %1</pre>""",
 "expected": "<pre>{\"service\": \"haraka-api\", \"version\": \"1.0\", \"pod\": \"haraka-api-7c9d6b5f8-4kqzm\", …}\n{\"service\": \"haraka-api\", \"version\": \"1.0\", \"pod\": \"haraka-api-7c9d6b5f8-x8w2n\", …}</pre>",
 "check": "The answers come from both pods: the Service is load-balancing.",
 "evidence": [("shot", "block-4", "the six responses showing two different pod names")]},
{"title": "Break It: Self-Healing", "short": "Self-heal",
 "why": "This is the test Brian cares about: what happens when a copy dies? Delete pods on purpose and watch the Deployment's controller notice that reality no longer matches the desired state.",
 "do": """<ol>
<li>In a second terminal, watch the pods: <code>kubectl get pods -l app=haraka-api -w</code></li>
<li>In the first terminal, delete one pod, then both:</li>
</ol>
<pre>kubectl delete pod $(kubectl get pods -l app=haraka-api -o name | head -1 | cut -d/ -f2)
sleep 10
kubectl delete pods -l app=haraka-api --wait=false
sleep 15; kubectl get pods -l app=haraka-api</pre>""",
 "expected": "<pre>NAME                         READY   STATUS    RESTARTS   AGE\nharaka-api-7c9d6b5f8-9mtzp   1/1     Running   0          14s\nharaka-api-7c9d6b5f8-qv5lb   1/1     Running   0          14s</pre>",
 "check": "Within seconds, two new pods with new names are <code>Running</code>. You never ran a command to create them.",
 "manager": "Brian asks: \"So if a pod crashes at lunchtime, who restarts it?\" Nobody does: the Deployment controller does, in seconds. With more than one node, it would also move pods off a node that dies.",
 "evidence": [("shot", "block-5", "the watch window showing pods terminating and being replaced")]},
{"title": "Scale Up and Roll Out Version 1.1", "short": "Scale &amp; update",
 "why": "The lunch rush needs more copies, and Brian wants to ship a new version without stopping. Scaling is one command. A rolling update replaces pods a few at a time, so the Service always has pods to send traffic to.",
 "do": """<ol>
<li>Scale to four replicas:</li>
</ol>
<pre>kubectl scale deployment haraka-api --replicas 4
kubectl get deployment haraka-api</pre>
<ol start="2">
<li>Roll out version 1.1 (changing the pod template starts a rollout), and call the API while it happens:</li>
</ol>
<pre>kubectl set env deployment/haraka-api APP_VERSION=1.1
kubectl rollout status deployment/haraka-api
kubectl run curl --image=curlimages/curl --rm -i --restart=Never -- sh -c 'curl -s haraka-api'; echo
kubectl rollout history deployment/haraka-api</pre>""",
 "expected": "<pre>NAME         READY   UP-TO-DATE   AVAILABLE   AGE\nharaka-api   4/4     4            4           12m\ndeployment \"haraka-api\" successfully rolled out\n{\"service\": \"haraka-api\", \"version\": \"1.1\", …}</pre>",
 "check": "The Deployment shows <code>4/4</code> ready and the API answers with <code>\"version\": \"1.1\"</code>.",
 "extra": """<div class="info-card"><p>💡 <strong>Changed your mind?</strong> <code>kubectl rollout undo deployment/haraka-api</code> rolls back to the previous version the same gradual way. In a real team the version change would be a new image tag (<code>haraka-api:1.1</code>) committed to the manifest, not an environment variable.</p></div>""",
 "evidence": [("doc", "Block 6 - Updating without downtime", "Describe what Kubernetes did during the rollout, in order, and why requests kept being answered.")]},
],
"cost": {
 "rows": [("Docker, kind, kubectl", "This lab", "$0.00"), ("GitHub Codespace (optional)", "About 1.5 hours on a 2-core machine", "$0.00 (within the free monthly hours)")],
 "note": "Locally, Kubernetes costs only your machine's memory. In the cloud, a managed control plane costs roughly $0 to $75 a month depending on the provider and tier, plus the nodes. Haraka's real saving is 40 minutes of idle riders every time the laptop restarts.",
 "prompt": "Estimate what one 40-minute outage at lunchtime costs Haraka (riders, orders, angry restaurants), and compare it with the cost of running the API on a small managed cluster."},
"debrief": [
 "Why does a Service select pods by label instead of by name?",
 "What would happen with one replica during the rollout? Why did you need more than one?",
 "imagePullPolicy: Always broke the local deployment. When is Always the right choice?",
 "Self-healing restarts pods. What kind of failure would it not fix?",
],
"brief": "Explain to Brian, in four or five sentences, what now happens when the app crashes or needs an update, and what still has to be done before customers rely on it.",
"arch_so_far": """ kind cluster "haraka"
 ├─ image haraka-api:1.0 (loaded onto the node)
 ├─ Deployment haraka-api: 4 replicas, version 1.1, imagePullPolicy IfNotPresent
 └─ Service haraka-api: port 80 → 8080, load-balancing app=haraka-api""",
"learned": "You learned how to build and test a container image, create a Kubernetes cluster with kind, describe an app as a Deployment, read pod events to fix an ImagePullBackOff, expose pods through a Service, and use self-healing, scaling, rolling updates and rollback.",
"write_before": ("Your Consultant Summary", "Summarise for Brian what you built, what you proved (crash recovery, scaling, updates), and the next step to move it off a laptop.", "this cluster has one node, so it heals crashed pods but not a dead machine; production needs several nodes or a managed service."),
"stretch": ("Add a Health Check", "<p>The app answers <code>/healthz</code>. Add a <code>readinessProbe</code> to the container (HTTP GET <code>/healthz</code> on port 8080) and a <code>livenessProbe</code>, apply, and run <code>kubectl describe pod</code> to see them. Then set the readiness path to <code>/broken</code>, apply, and watch the rollout stall without taking down the working pods. Undo it with <code>kubectl rollout undo</code>.</p>"),
"cleanup": (["Delete the whole cluster: <code>kind delete cluster --name haraka</code>", "Optional: remove the image with <code>docker rmi haraka-api:1.0</code>", "If you used a Codespace, stop it"], "<code>kind get clusters</code> doesn't list <code>haraka</code>.", "Nothing was created in a cloud account."),
"next": ("Kubernetes Lab 2: The Database That Forgot Everything", "A school portal loses every record when its database pod restarts. You'll give it persistent storage, move settings into ConfigMaps and Secrets, and fence each team into its own namespace with quotas.", "kubernetes-lab-2.html", "Continue to Kubernetes Lab 2 →"),
}
