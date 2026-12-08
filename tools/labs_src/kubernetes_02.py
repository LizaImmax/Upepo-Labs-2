LAB = {
"provider": "kubernetes", "num": 2,
"title": "The Database That Forgot Everything",
"description": "A scenario-based Kubernetes lab: see an ephemeral database lose its data, then run PostgreSQL as a StatefulSet with a persistent volume, Secrets and ConfigMaps, a namespace with a ResourceQuota and LimitRange, and a NodePort web console.",
"eyebrow": "Foundational plan • Kubernetes • State, Config &amp; Namespaces",
"hero": "An online tutoring platform runs its database in a Kubernetes pod, and every time the pod restarts, every student's record disappears. Prove why, then give the database storage that outlives its pod, move its password out of the manifest, and give the team a namespace with limits so one mistake can't starve everyone else.",
"maps_to": "Certified Kubernetes Application Developer (CKAD) and Certified Kubernetes Administrator (CKA): StatefulSets, PersistentVolumeClaims, ConfigMaps, Secrets, namespaces, ResourceQuotas and LimitRanges",
"time": "100–120 Minutes", "cost_meta": "Free: Docker, kind and kubectl on your own computer or a free GitHub Codespace", "level": "Foundational",
"builds_on": "Kubernetes Lab 1 (Deployments and Services). Lab 1's API kept no data, so any pod could be thrown away. Today's database must keep its data no matter which pod is running.",
"prep": [
 "Docker, kind and kubectl installed (see Kubernetes Lab 1, <em>Before You Start</em>), or a free GitHub Codespace",
 "About 4 GB of free memory",
 "💰 Cost: <strong>free</strong>. Everything runs in a kind cluster on your machine",
 "About 2 hours",
],
"before_start": ("A Cluster With a Door Open", """<p>This cluster maps port 8080 on your machine to port 30080 inside the cluster, so you can open the web console in Block 6 in your browser.</p>
<pre>mkdir -p ~/elimu &amp;&amp; cd ~/elimu
cat &gt; kind.yaml &lt;&lt;'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
    extraPortMappings:
      - containerPort: 30080
        hostPort: 8080
EOF
kind create cluster --name elimu --config kind.yaml
kubectl get storageclass</pre>
<div class="info-card"><p>💡 kind comes with a storage class called <code>standard</code> that creates volumes as folders on the node. Cloud clusters have their own (for example gp3 disks on EKS, managed disks on AKS, persistent disks on GKE); the manifests stay the same.</p></div>"""),
"context": ("Cattle, Pets and Data", [
 "Kubernetes was designed first for <em>stateless</em> apps: any copy can be thrown away and replaced, like the API in Lab 1. Databases are different. Their whole job is to remember. A pod's own filesystem disappears with the pod, so a database that writes there loses everything on every restart, reschedule or upgrade.",
 "Kubernetes solves this with <strong>persistent volumes</strong> that live independently of pods, and <strong>StatefulSets</strong> that give each database pod a stable name and its own volume. Many teams still choose a managed database service (RDS, Azure Database, Cloud SQL) for production; but whether you run the database or connect to one, the same building blocks, Secrets for passwords, ConfigMaps for settings and namespaces with quotas, apply to every app.",
]),
"scenario": ("Elimu Online's Monday Mornings", [
 "Elimu Online runs evening revision classes for KCSE candidates in Kisumu and Nakuru. Its developer, Otieno, moved the app to Kubernetes last month, including a PostgreSQL database in a simple Deployment, copied from a blog post.",
 "Twice now, after a node update over the weekend, tutors have arrived on Monday to find every student's progress gone. The database password is also written in plain text in the YAML, which is in a shared folder the whole team can read. And last week a tutor's experimental job used all the cluster's memory and took the database down with it.",
 "The co-founder, Grace Achieng, wants three things: <em>\"Data that survives restarts, a password that isn't sitting in a file, and a fence around our project so nobody else's mistake can take us down.\"</em>",
]),
"mission": ("Lose It, Keep It, Lock It, Fence It", "Create an <code>elimu</code> namespace with a ResourceQuota, show the current Deployment losing data on restart, move the password into a Secret and settings into a ConfigMap, run PostgreSQL as a StatefulSet with a persistent volume (and fix the quota error it hits), prove the data survives deleting the pod and even the StatefulSet, then publish a web console on a NodePort."),
"decide": [
 "Why does a database need different treatment from a stateless API?",
 "What's the difference between a Secret and a ConfigMap, and is a Secret actually secret?",
 "What happens to a volume when the pod using it is deleted? When the StatefulSet is deleted?",
 "How do you stop one team's workload from using the whole cluster?",
],
"services": ("Kubernetes for Stateful Apps", [
 "<strong>Namespace</strong>: a named section of a cluster; names, quotas and permissions are scoped to it.",
 "<strong>ResourceQuota</strong>: limits the total CPU, memory, storage and object counts a namespace can use.",
 "<strong>LimitRange</strong>: default and maximum resources for each container in a namespace.",
 "<strong>ConfigMap / Secret</strong>: key-value settings injected into pods as environment variables or files; Secrets are meant for sensitive values.",
 "<strong>PersistentVolumeClaim (PVC)</strong>: a request for storage that a storage class fulfils with a PersistentVolume.",
 "<strong>StatefulSet</strong>: like a Deployment, but each pod has a fixed name (<code>elimu-db-0</code>) and its own PVC that it gets back after any restart.",
 "<strong>NodePort Service</strong>: exposes a Service on a fixed port on every node.",
], "On the managed services: EKS uses EBS volumes through the EBS CSI driver, AKS uses Azure Disks, GKE uses Persistent Disks. For secrets, all three can sync from a cloud vault (Secrets Manager, Key Vault, Secret Manager) into Kubernetes."),
"glossary": [
 "<strong>Stateless / stateful</strong>: an app that keeps no data of its own, versus one whose data must survive",
 "<strong>Ephemeral storage</strong>: a container's own filesystem, deleted with the pod",
 "<strong>Storage class</strong>: the kind of storage to create for a claim, and how",
 "<strong>Bound</strong>: a PVC that has been matched to a real volume",
 "<strong>Headless Service</strong>: a Service with no virtual IP (<code>clusterIP: None</code>) that gives each StatefulSet pod its own DNS name",
 "<strong>Base64</strong>: an encoding, not encryption: anyone can decode it",
 "<strong>Requests and limits</strong>: the resources a container is guaranteed, and the most it may use",
],
"architecture": """ kind cluster "elimu"            your browser ── localhost:8080 ──┐
 └─ namespace elimu  (ResourceQuota elimu-quota, LimitRange elimu-defaults)
     ├─ ConfigMap elimu-config  (POSTGRES_DB, PGDATA)
     ├─ Secret    elimu-db      (POSTGRES_PASSWORD)
     ├─ StatefulSet elimu-db ── Pod elimu-db-0 ── PVC data-elimu-db-0 ── volume (survives pods)
     │      └─ headless Service elimu-db (DNS: elimu-db-0.elimu-db)
     └─ Deployment console (Adminer) ── Service console (NodePort 30080) ◀───┘""",
"before_build": ("Where Does the Data Live?", """<table>
<thead><tr><th>Setup</th><th>Pod restarted</th><th>Pod moved to another node</th><th>Workload deleted</th></tr></thead>
<tbody>
<tr><td>Deployment, no volume (today)</td><td>Data lost</td><td>Data lost</td><td>Data lost</td></tr>
<tr><td>StatefulSet + PVC</td><td>Kept</td><td>Kept (if the volume can move)</td><td>Kept: PVCs aren't deleted with the StatefulSet</td></tr>
<tr><td>Managed database outside the cluster</td><td>Kept</td><td>Kept</td><td>Kept</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> in Kubernetes, pods are temporary by design. Anything that must survive has to live somewhere a pod doesn't own: a volume, or a service outside the cluster.</p></div>""",
 "Otieno says \"the database runs in a container, so it's in Kubernetes, so it's safe\". Explain to Grace why that isn't enough."),
"blocks": [
{"title": "A Namespace With a Fence", "short": "Namespace",
 "why": "Grace's third wish first: a namespace for Elimu with a quota, so the team's workloads can't use more than their share. Setting the fence first also means every later step must respect it, which is how real clusters work.",
 "do": """<ol>
<li>Create the namespace and quota, and make it your default namespace:</li>
</ol>
<pre>kubectl create namespace elimu
cat &gt; quota.yaml &lt;&lt;'EOF'
apiVersion: v1
kind: ResourceQuota
metadata: { name: elimu-quota, namespace: elimu }
spec:
  hard:
    requests.cpu: "1"
    requests.memory: 1Gi
    limits.cpu: "2"
    limits.memory: 2Gi
    requests.storage: 5Gi
    persistentvolumeclaims: "3"
    pods: "10"
EOF
kubectl apply -f quota.yaml
kubectl config set-context --current --namespace elimu
kubectl describe quota elimu-quota</pre>""",
 "expected": "<pre>Name:                   elimu-quota\nNamespace:              elimu\nResource                Used  Hard\n--------                ----  ----\nlimits.cpu              0     2\nlimits.memory           0     2Gi\npods                    0     10\n…</pre>",
 "check": "The quota exists in the <code>elimu</code> namespace with everything at 0 used.",
 "evidence": [("doc", "Block 1 - Why a quota?", "Explain how this quota would have stopped last week's runaway job from taking down the database.")]},
{"title": "Watch the Data Disappear", "short": "Lose data",
 "why": "Before fixing anything, prove the problem. Run the database the way Otieno did, as a Deployment with no volume and the password written in the manifest, add some students, restart the pod, and look again.",
 "do": """<ol>
<li>Deploy the database as it is today:</li>
</ol>
<pre>cat &gt; db-deployment.yaml &lt;&lt;'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: { name: old-db }
spec:
  replicas: 1
  selector: { matchLabels: { app: old-db } }
  template:
    metadata: { labels: { app: old-db } }
    spec:
      containers:
        - name: postgres
          image: postgres:16-alpine
          env:
            - { name: POSTGRES_PASSWORD, value: "elimu2026" }   # the problem
            - { name: POSTGRES_DB, value: elimu }
          resources:
            requests: { cpu: 100m, memory: 256Mi }
            limits: { cpu: 500m, memory: 512Mi }
EOF
kubectl apply -f db-deployment.yaml
kubectl rollout status deployment/old-db</pre>
<ol start="2">
<li>Add three students, then restart the pod and count again:</li>
</ol>
<pre>POD=$(kubectl get pod -l app=old-db -o name)
sleep 5
kubectl exec $POD -- psql -U postgres -d elimu -c "CREATE TABLE students(id serial PRIMARY KEY, name text, form int);
  INSERT INTO students(name, form) VALUES ('Akinyi',4),('Kamau',4),('Wekesa',3);"
kubectl exec $POD -- psql -U postgres -d elimu -c "SELECT count(*) FROM students;"
kubectl delete $POD
kubectl rollout status deployment/old-db; sleep 5
kubectl exec $(kubectl get pod -l app=old-db -o name) -- psql -U postgres -d elimu -c "SELECT count(*) FROM students;"</pre>""",
 "expected": "<pre> count\n-------\n     3\n…\nERROR:  relation \"students\" does not exist</pre>",
 "check": "After the restart, the <code>students</code> table doesn't exist at all: every record is gone. (If <code>psql</code> says <em>the database system is starting up</em>, wait a few seconds and run the command again.)",
 "evidence": [("shot", "block-2", "the count of 3, then the error after the restart")]},
{"title": "Move the Password Into a Secret", "short": "Secret",
 "why": "The password is in a YAML file that anyone with the folder can read, and that will end up in Git. Put it in a Secret and the settings in a ConfigMap, then look closely at what a Secret actually protects.",
 "do": """<ol>
<li>Create the Secret from a random password, and the ConfigMap:</li>
</ol>
<pre>kubectl create secret generic elimu-db --from-literal=POSTGRES_PASSWORD="$(openssl rand -base64 18)"
kubectl create configmap elimu-config --from-literal=POSTGRES_DB=elimu --from-literal=PGDATA=/var/lib/postgresql/data/pgdata
kubectl get secret elimu-db -o yaml | grep POSTGRES_PASSWORD</pre>
<ol start="2">
<li>Now decode it:</li>
</ol>
<pre>kubectl get secret elimu-db -o jsonpath='{.data.POSTGRES_PASSWORD}' | base64 -d; echo</pre>
<ol start="3">
<li>Remove the old Deployment:</li>
</ol>
<pre>kubectl delete -f db-deployment.yaml</pre>""",
 "expected": "<pre>  POSTGRES_PASSWORD: SDd4Zk1xUjJ0…\nH7xfMqR2t…</pre>",
 "check": "The Secret exists, and you were able to decode its value with one command.",
 "extra": """<div class="warning-card"><strong>⚠️ A Secret is not encrypted by default</strong><p>Kubernetes stores Secrets base64-encoded, which anyone can decode. What makes them safer than a value in YAML is that they're kept out of your manifests and Git, and that access to them can be restricted with RBAC (for example, tutors can see pods but not Secrets). In production, also turn on encryption at rest for Secrets, or sync them from a cloud vault.</p></div>""",
 "evidence": [("doc", "Block 3 - What a Secret protects", "Explain to Grace what moving the password into a Secret does and doesn't protect against.")]},
{"title": "Run PostgreSQL as a StatefulSet (and Fix the Quota Error)", "short": "StatefulSet",
 "why": "A StatefulSet gives the database pod a stable name, <code>elimu-db-0</code>, and a PersistentVolumeClaim from its <code>volumeClaimTemplates</code> that follows it through every restart. The manifest below came from a teammate and is missing something the namespace's quota requires. This is the debug moment.",
 "do": """<ol>
<li>Apply the StatefulSet and its headless Service:</li>
</ol>
<pre>cat &gt; db.yaml &lt;&lt;'EOF'
apiVersion: v1
kind: Service
metadata: { name: elimu-db }
spec:
  clusterIP: None
  selector: { app: elimu-db }
  ports: [{ port: 5432 }]
---
apiVersion: apps/v1
kind: StatefulSet
metadata: { name: elimu-db }
spec:
  serviceName: elimu-db
  replicas: 1
  selector: { matchLabels: { app: elimu-db } }
  template:
    metadata: { labels: { app: elimu-db } }
    spec:
      containers:
        - name: postgres
          image: postgres:16-alpine
          envFrom:
            - secretRef: { name: elimu-db }
            - configMapRef: { name: elimu-config }
          ports: [{ containerPort: 5432 }]
          volumeMounts: [{ name: data, mountPath: /var/lib/postgresql/data }]
  volumeClaimTemplates:
    - metadata: { name: data }
      spec:
        accessModes: [ReadWriteOnce]
        resources: { requests: { storage: 1Gi } }
EOF
kubectl apply -f db.yaml
sleep 15; kubectl get statefulset,pods</pre>""",
 "expected": "<pre>NAME                        READY   AGE\nstatefulset.apps/elimu-db   0/1     15s</pre><p>No pod appears at all.</p>",
 "check": "The StatefulSet is stuck at <code>0/1</code> with no pod. Find out why below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: where is the pod?</strong>
<pre>kubectl describe statefulset elimu-db | tail -5</pre>
<p>The events say something like <code>create Pod elimu-db-0 in StatefulSet elimu-db failed error: pods "elimu-db-0" is forbidden: failed quota: elimu-quota: must specify limits.cpu for: postgres; limits.memory…</code>. When a namespace has a CPU or memory quota, every container must declare requests and limits, or Kubernetes refuses to create it. You could add them to this one manifest, but the next teammate will hit the same wall. Give the namespace sensible defaults instead:</p>
<pre>cat &gt; limits.yaml &lt;&lt;'EOF'
apiVersion: v1
kind: LimitRange
metadata: { name: elimu-defaults }
spec:
  limits:
    - type: Container
      defaultRequest: { cpu: 100m, memory: 256Mi }
      default: { cpu: 500m, memory: 512Mi }
      max: { cpu: "1", memory: 1Gi }
EOF
kubectl apply -f limits.yaml
kubectl delete pod elimu-db-0 --ignore-not-found
kubectl rollout restart statefulset elimu-db
sleep 30; kubectl get statefulset,pods,pvc</pre>
<p>Now <code>elimu-db-0</code> is <code>Running</code> and the claim <code>data-elimu-db-0</code> is <code>Bound</code>. A LimitRange only applies to pods created after it, which is why the pod had to be created again.</p></div>""",
 "manager": "Grace asks: \"Did the fence just get in our way?\" Yes, on purpose: it stopped a container with no limits, exactly the kind that took the database down last week. The LimitRange makes doing the right thing the default.",
 "evidence": [("shot", "block-4", "the StatefulSet 1/1, pod Running and PVC Bound")]},
{"title": "Prove the Data Survives", "short": "Persist",
 "why": "Repeat the test that failed in Block 2. Then go further: delete the whole StatefulSet and create it again. The claim isn't deleted with the StatefulSet, so the new pod gets the same volume and the same data.",
 "do": """<ol>
<li>Add the students, delete the pod, and count:</li>
</ol>
<pre>kubectl exec elimu-db-0 -- psql -U postgres -d elimu -c "CREATE TABLE students(id serial PRIMARY KEY, name text, form int);
  INSERT INTO students(name, form) VALUES ('Akinyi',4),('Kamau',4),('Wekesa',3);"
kubectl delete pod elimu-db-0
kubectl wait --for=condition=Ready pod/elimu-db-0 --timeout=120s
kubectl exec elimu-db-0 -- psql -U postgres -d elimu -c "SELECT count(*) FROM students;"</pre>
<ol start="2">
<li>Now delete the StatefulSet itself, and recreate it:</li>
</ol>
<pre>kubectl delete statefulset elimu-db
kubectl get pvc
kubectl apply -f db.yaml
kubectl wait --for=condition=Ready pod/elimu-db-0 --timeout=120s
kubectl exec elimu-db-0 -- psql -U postgres -d elimu -c "SELECT name, form FROM students;"</pre>""",
 "expected": "<pre> count\n-------\n     3\n…\nNAME              STATUS   VOLUME     CAPACITY   ACCESS MODES   STORAGECLASS\ndata-elimu-db-0   Bound    pvc-7f3a…  1Gi        RWO            standard\n…\n  name  | form\n--------+------\n Akinyi |    4\n Kamau  |    4\n Wekesa |    3</pre>",
 "check": "The three students are still there after deleting the pod and after deleting and recreating the StatefulSet.",
 "evidence": [("doc", "Block 5 - What would delete the data?", "The data survived two kinds of deletion. Name one action that would still destroy it, and how Elimu should protect against that (hint: backups).")]},
{"title": "Give Tutors a Web Console", "short": "Console",
 "why": "Tutors need to look at student records without kubectl. Run Adminer, a small open-source database web console, and publish it on a NodePort. It reaches the database by its Service name, and it gets its CPU and memory from the LimitRange without declaring any.",
 "do": """<ol>
<li>Deploy the console and a NodePort Service on port 30080 (mapped to 8080 on your machine):</li>
</ol>
<pre>kubectl create deployment console --image=adminer:latest --port 8080
cat &gt; console-svc.yaml &lt;&lt;'EOF'
apiVersion: v1
kind: Service
metadata: { name: console }
spec:
  type: NodePort
  selector: { app: console }
  ports: [{ port: 8080, targetPort: 8080, nodePort: 30080 }]
EOF
kubectl apply -f console-svc.yaml
kubectl rollout status deployment/console
kubectl get service console
kubectl describe quota elimu-quota | sed -n '1,14p'</pre>
<ol start="2">
<li>Open <a href="http://localhost:8080" target="_blank" rel="noopener">http://localhost:8080</a> (in a Codespace, use the forwarded port 8080). Sign in with System <strong>PostgreSQL</strong>, Server <strong>elimu-db</strong>, Username <strong>postgres</strong>, the password from Block 3, Database <strong>elimu</strong>, and open the <code>students</code> table.</li>
</ol>""",
 "expected": "<pre>NAME      TYPE       CLUSTER-IP     EXTERNAL-IP   PORT(S)          AGE\nconsole   NodePort   10.96.141.7    &lt;none&gt;        8080:30080/TCP   20s</pre>",
 "check": "The console opens in your browser, connects to <code>elimu-db</code>, and shows the three students; <code>describe quota</code> shows the namespace's usage counting both pods.",
 "extra": """<div class="warning-card"><strong>⚠️ Not for the internet</strong><p>A NodePort on a laptop is fine for learning. A real database console should sit behind sign-in on a private network, never on a public port.</p></div>""",
 "evidence": [("shot", "block-6", "the students table in the web console")]},
],
"cost": {
 "rows": [("Docker, kind, kubectl, PostgreSQL, Adminer", "This lab", "$0.00"), ("GitHub Codespace (optional)", "About 2 hours", "$0.00 (within the free monthly hours)")],
 "note": "On a managed cluster, a 1 GB persistent disk costs a few cents a month. A managed PostgreSQL service starts at roughly $10 to $30 a month and adds automatic backups and failover. Twice losing every student's progress cost Elimu tutors' time and parents' trust.",
 "prompt": "Should Elimu keep running PostgreSQL in its cluster, or move to a managed database? Estimate both and argue your choice."},
"debrief": [
 "What exactly makes the StatefulSet's data survive where the Deployment's didn't?",
 "Why was it better to add a LimitRange than to add resources to the one manifest that failed?",
 "If base64 isn't encryption, what does a Secret buy you over a plain value in YAML?",
 "Would you run a production database for paying customers in this cluster? What would you need first?",
],
"brief": "Write a short note to Grace on her three wishes: whether each is now met, and what's still missing (for example, backups).",
"arch_so_far": """ namespace elimu
 ├─ ResourceQuota elimu-quota + LimitRange elimu-defaults
 ├─ ConfigMap elimu-config, Secret elimu-db
 ├─ StatefulSet elimu-db (1 replica) ── PVC data-elimu-db-0 (1Gi, Bound)
 ├─ headless Service elimu-db
 └─ Deployment console (Adminer) ── NodePort 30080 → localhost:8080""",
"learned": "You learned why pods lose data, how StatefulSets and PersistentVolumeClaims keep it, how to inject Secrets and ConfigMaps with envFrom (and what Secrets really protect), how ResourceQuotas and LimitRanges fence a namespace, how to read StatefulSet events to fix a quota rejection, and how to expose a Service on a NodePort.",
"write_before": ("Your Consultant Summary", "Summarise for Grace what you changed, what you proved, and the next steps before trusting it with real student data.", "nothing here backs the data up: a deleted claim, a corrupted volume or a bad DELETE statement would still lose it."),
"stretch": ("Back It Up With a CronJob", "<p>Write a Kubernetes <code>CronJob</code> in the <code>elimu</code> namespace that runs every hour with the <code>postgres:16-alpine</code> image and runs <code>pg_dump -h elimu-db -U postgres elimu</code> into a file on a second PVC called <code>backups</code> (password from the same Secret). Trigger it once with <code>kubectl create job --from=cronjob/…</code>, drop the table, and restore from the dump.</p>"),
"cleanup": (["Delete the cluster, which removes everything in it including the volumes: <code>kind delete cluster --name elimu</code>", "Delete the folder: <code>rm -rf ~/elimu</code>", "If you used a Codespace, stop it"], "<code>kind get clusters</code> doesn't list <code>elimu</code>.", "Nothing was created in a cloud account."),
"next": ("Explore Another Category", "Try Multicloud next: host the same site with two providers and decide where to send visitors.", "multicloud-lab-1.html", "Start Multicloud Lab 1 →"),
}
