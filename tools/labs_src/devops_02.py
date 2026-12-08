BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/devops/darasa-infra"
MAIN_TF = """terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~&gt; 3.0"
    }
  }
}

provider "docker" {}

variable "web_replicas" {
  type    = number
  default = 2
}

variable "db_password" {
  type      = string
  sensitive = true
}

resource "docker_network" "darasa" {
  name = "darasa-net"
}

resource "docker_volume" "db" {
  name = "darasa-db-data"
}

resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

resource "docker_container" "db" {
  name    = "darasa-db"
  image   = docker_image.postgres.image_id
  restart = "unless-stopped"
  env     = ["POSTGRES_PASSWORD=${var.db_password}", "POSTGRES_DB=darasa"]
  networks_advanced {
    name = docker_network.darasa.id
  }
  volumes {
    volume_name    = docker_volume.db.name
    container_path = "/var/lib/postgresql/data"
  }
}"""
WEB_TF = """
resource "docker_container" "web" {
  count   = var.web_replicas
  name    = "darasa-web-${count.index + 1}"
  image   = docker_image.nginx.image_id
  restart = "unless-stopped"
  networks_advanced {
    name = docker_network.darasa.id
  }
  ports {
    internal = 80
    external = 8080
  }
  upload {
    file    = "/usr/share/nginx/html/index.html"
    content = templatefile("${path.module}/index.html.tftpl", { n = count.index + 1 })
  }
}

output "web_urls" {
  value = [for c in docker_container.web : "http://localhost:${c.ports[0].external}"]
}"""
LAB = {
"provider": "devops", "num": 2,
"title": "The Servers Someone Built by Hand",
"description": "A scenario-based DevOps lab: describe a school's web servers and database as Terraform code on Docker, fix the port conflict in the first apply, detect and repair drift, protect the data volume from deletion, and rebuild everything after a simulated server loss.",
"eyebrow": "Foundational plan • DevOps • Infrastructure as Code with Terraform",
"hero": "A school's parents' portal runs on containers a former technician set up by hand, and nobody knows exactly how. Describe the whole setup as Terraform code, catch it when someone changes things manually, and prove you can rebuild it from nothing without losing data.",
"maps_to": "HashiCorp Terraform Associate and Microsoft DevOps Engineer Expert (AZ-400): infrastructure as code, state, plan and apply, drift, lifecycle rules and recovery",
"time": "90–105 Minutes", "cost_meta": "Free: Terraform and Docker on your own computer or a GitHub Codespace", "level": "Foundational",
"builds_on": "DevOps Lab 1, where the pipeline made releasing the website repeatable. Today you make the servers themselves repeatable. Multicloud Lab 2 used Terraform for cloud storage; here it manages containers you can see and break locally.",
"prep": [
 "Docker: Docker Desktop on macOS or Windows, Docker Engine on Linux, or a free <a href=\"https://github.com/codespaces\" target=\"_blank\" rel=\"noopener\">GitHub Codespace</a> (Docker is ready there)",
 "<a href=\"https://developer.hashicorp.com/terraform/install\" target=\"_blank\" rel=\"noopener\">Terraform</a> 1.5 or newer (free)",
 "About 1 GB of free disk space for two container images",
 "💰 Cost: <strong>free</strong>. Terraform and Docker run on your machine and nothing is created in any cloud. The same skills apply to cloud servers, which do cost money",
 "About 1 hour 45 minutes",
],
"before_start": ("Install Terraform and Check Docker", """<p>On macOS: <code>brew tap hashicorp/tap &amp;&amp; brew install hashicorp/tap/terraform</code>. On Ubuntu, WSL or a Codespace:</p>
<pre>wget -qO- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt-get update &amp;&amp; sudo apt-get install -y terraform
terraform version
docker info --format '{{.ServerVersion}}'</pre>
<div class="info-card"><p>💡 If <code>docker info</code> fails, start Docker Desktop (or <code>sudo systemctl start docker</code>). Something already using port 8080 or 8081? Stop it first, or change the port numbers in this lab.</p></div>"""),
"context": ("Snowflake Servers and Infrastructure as Code", [
 "A server set up by hand, tweaked over the years and never written down, is called a <strong>snowflake server</strong>: unique, fragile and impossible to recreate. When it fails, or the person who built it leaves, the organisation discovers it doesn't know what it was running.",
 "<strong>Infrastructure as code</strong> fixes this by describing servers, networks and storage in files. A tool such as <strong>Terraform</strong> compares the files with what really exists, shows a plan of the changes, and makes them. The files are reviewed and versioned like any code, so the setup is documented, repeatable and recoverable. Terraform works with every major cloud, and with Docker on a laptop, which is how you'll learn it today.",
]),
"scenario": ("Darasa's Mystery Server", [
 "Darasa is a secondary school in Arusha. Parents check notices, fees and term dates on a small portal: two web servers and a database, running as containers on one machine in the school office.",
 "The technician who set it up left last year. In October the machine's disk failed. It took a contractor four days to rebuild the portal by trial and error, and a term's notices were lost because nobody knew where the database stored its data.",
 "The deputy head, Mr. Joseph Ward, says: <em>\"I want the whole setup written down in a way a computer can rebuild. If someone changes something by hand, we should find out. And whatever happens to the machine, the parents' data must survive.\"</em>",
]),
"mission": ("Describe It, Guard It, Rebuild It", "Write Terraform code for the school's network, database and data volume, apply it and add real data, add two web servers (and fix the port conflict the first version causes), detect and repair a manual change, protect the data volume from accidental deletion, and rebuild the whole portal after a simulated machine failure with the data intact."),
"decide": [
 "What must be written down for someone else to rebuild this setup?",
 "Where does the database keep its data, and what happens to it when the container is replaced?",
 "How would you notice if someone changed a server by hand?",
 "Which resources should be hard to delete, and how?",
],
"services": ("Terraform Building Blocks", [
 "<strong>Provider</strong>: a plugin that talks to one platform; here <code>kreuzwerker/docker</code> manages Docker objects.",
 "<strong>Resource</strong>: one thing Terraform manages, such as a container, a network or a volume.",
 "<strong>Variable</strong>: a value passed in from outside, such as a password or the number of web servers; <code>sensitive</code> hides it from output.",
 "<strong>State</strong>: Terraform's record (<code>terraform.tfstate</code>) of what it created and their IDs.",
 "<strong>Plan and apply</strong>: <code>plan</code> shows what would change; <code>apply</code> makes the changes after you confirm.",
 "<strong>Lifecycle rules</strong>: settings such as <code>prevent_destroy</code> that change how Terraform treats a resource.",
], "The same workflow creates virtual machines, databases and networks on AWS, Azure and Google Cloud with their providers, which is how most companies manage cloud infrastructure. Pulumi, OpenTofu (an open-source fork of Terraform) and cloud-specific tools such as Bicep and CloudFormation are alternatives."),
"glossary": [
 "<strong>Snowflake server</strong>: a hand-built server nobody can reproduce exactly",
 "<strong>Declarative</strong>: describing the end result you want, not the steps to get there",
 "<strong>Drift</strong>: differences between the code and the real infrastructure, usually from manual changes",
 "<strong>Idempotent</strong>: running the same apply again changes nothing if nothing has drifted",
 "<strong>count</strong>: a meta-argument that creates several copies of a resource, numbered from 0",
 "<strong>Named volume</strong>: Docker storage that lives independently of any container",
 "<strong>Replace</strong>: destroying and recreating a resource, either because a change requires it or because you asked",
],
"architecture": """ ~/darasa (Git repository: main.tf, index.html.tftpl, .gitignore)
   │ terraform plan / apply  (state in terraform.tfstate, password from TF_VAR_db_password)
   ▼
 Docker on your machine
   ├─ network darasa-net
   ├─ volume darasa-db-data   (lifecycle: prevent_destroy)
   ├─ darasa-db       postgres:16-alpine ── data in darasa-db-data
   ├─ darasa-web-1    nginx:1.27-alpine ── http://localhost:8080
   └─ darasa-web-2    nginx:1.27-alpine ── http://localhost:8081   (count = web_replicas)""",
"before_build": ("Rebuild by Hand, by Script, or by Terraform?", """<table>
<thead><tr><th></th><th>By hand</th><th>A shell script of docker commands</th><th>Terraform</th></tr></thead>
<tbody>
<tr><td>Written down</td><td>No</td><td>Yes</td><td>Yes</td></tr>
<tr><td>Safe to run twice</td><td>No</td><td>Usually not (fails or duplicates)</td><td>Yes: changes only what differs</td></tr>
<tr><td>Shows changes before making them</td><td>No</td><td>No</td><td>Yes: the plan</td></tr>
<tr><td>Notices manual changes</td><td>No</td><td>No</td><td>Yes: drift appears in the plan</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> a script records how you built it once; Terraform records what should exist, and keeps checking.</p></div>""",
 "Explain to Mr. Ward why it took four days to rebuild the portal, and what would make the next rebuild take minutes."),
"blocks": [
{"title": "Describe the Database Layer", "short": "Describe",
 "why": "Start with what matters most: the data. The database container is replaceable; its data must live in a named volume that outlives any container. The password is a variable marked sensitive, passed in from the environment so it never appears in the code.",
 "do": """<ol>
<li>Create the project and write <code>main.tf</code>:</li>
</ol>
<pre>mkdir -p ~/darasa &amp;&amp; cd ~/darasa &amp;&amp; git init -q
cat &gt; main.tf &lt;&lt;'EOF'
""" + MAIN_TF + """
EOF</pre>
<ol start="2">
<li>Set the password for this terminal session, then initialise, check and plan:</li>
</ol>
<pre>read -rsp "Choose a database password: " TF_VAR_db_password &amp;&amp; export TF_VAR_db_password &amp;&amp; echo
terraform init
terraform fmt -check &amp;&amp; terraform validate
terraform plan</pre>""",
 "expected": "<pre>Terraform has been successfully initialized!\nSuccess! The configuration is valid.\n  # docker_container.db will be created\n      + env   = (sensitive value)\n  # docker_image.nginx will be created\n  # docker_image.postgres will be created\n  # docker_network.darasa will be created\n  # docker_volume.db will be created\nPlan: 5 to add, 0 to change, 0 to destroy.</pre>",
 "check": "The plan shows 5 resources to add, and the database environment is shown as <code>(sensitive value)</code>, not your password.",
 "evidence": [("doc", "Block 1 - Reading the plan", "What will Terraform create, and why is the password a variable instead of being written in main.tf?")]},
{"title": "Apply It and Add Real Data", "short": "Apply",
 "why": "Now make it real. After applying, put some of the school's notices into the database. You'll use them later to prove the data survives replacing containers and even losing them all.",
 "do": """<ol>
<li>Apply the plan (type <code>yes</code>), then look at what Terraform is tracking:</li>
</ol>
<pre>terraform apply
terraform state list
docker ps --filter name=darasa</pre>
<ol start="2">
<li>Add notices to the database (wait a few seconds after the apply for PostgreSQL to start):</li>
</ol>
<pre>docker exec darasa-db psql -U postgres -d darasa -c \\
  "CREATE TABLE notices (id serial PRIMARY KEY, title text);
   INSERT INTO notices (title) VALUES ('Sports day moved to Friday'), ('Fees due by 15 January');"
docker exec darasa-db psql -U postgres -d darasa -c "SELECT * FROM notices;"</pre>""",
 "expected": "<pre>Apply complete! Resources: 5 added, 0 changed, 0 destroyed.\ndocker_container.db\ndocker_image.nginx\ndocker_image.postgres\ndocker_network.darasa\ndocker_volume.db\n id |           title\n----+----------------------------\n  1 | Sports day moved to Friday\n  2 | Fees due by 15 January\n(2 rows)</pre>",
 "check": "Terraform tracks 5 resources, <code>darasa-db</code> is running, and the notices table has 2 rows.",
 "extra": """<div class="info-card"><p>💡 <code>psql: error: connection … failed</code>? PostgreSQL is still starting. Wait five seconds and try again. Run <code>terraform apply</code> a second time and notice it changes nothing: that's what <em>idempotent</em> means.</p></div>""",
 "evidence": [("shot", "block-2", "terraform state list and the notices table")]},
{"title": "Add the Web Servers (and Fix the Port Clash)", "short": "Web",
 "why": "<code>count</code> creates as many web containers as <code>web_replicas</code> says, from one block of code. The first version gives them all the same port on your machine, and only one program can listen on a port. This is the deliberate debug moment.",
 "do": """<ol>
<li>Download the page template and add the web servers to <code>main.tf</code>:</li>
</ol>
<pre>curl -fsSLO """ + BASE + """/index.html.tftpl
cat &gt;&gt; main.tf &lt;&lt;'EOF'
""" + WEB_TF + """
EOF
terraform apply</pre>""",
 "expected": "<pre>docker_container.web[0]: Creation complete after 1s [id=…]\n╷\n│ Error: Unable to start container: Error response from daemon: failed to set up container networking: driver failed programming external connectivity on endpoint darasa-web-2 (…): Bind for 0.0.0.0:8080 failed: port is already allocated\n│\n│   with docker_container.web[1],</pre>",
 "check": "<code>darasa-web-1</code> is created but <code>darasa-web-2</code> fails with <code>port is already allocated</code>. Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: one port, one listener</strong>
<p>Both copies asked for port 8080 on your machine. Inside each container nginx can use port 80, but outside each needs its own. <code>count.index</code> is 0 for the first copy and 1 for the second, so use it to give each a different port. Terraform kept <code>web[0]</code> in its state and will only fix what's missing:</p>
<pre>sed -i 's/    external = 8080$/    external = 8080 + count.index/' main.tf
grep -n 'external' main.tf
terraform apply
terraform output
curl -s localhost:8080 | grep 'Served by'
curl -s localhost:8081 | grep 'Served by'</pre>
<p>On macOS use <code>sed -i ''</code>. Each page should name a different web server.</p></div>""",
 "evidence": [("doc", "Block 3 - The port clash", "Why did the first web server succeed and the second fail, and what does count.index do?")]},
{"title": "Catch a Manual Change (Drift)", "short": "Drift",
 "why": "Someone \"tidies up\" the machine and removes a container by hand, the kind of change that created the snowflake in the first place. Terraform's plan compares reality with the code, so the drift shows up immediately, and one apply repairs it.",
 "do": """<ol>
<li>Make the manual change, then check the site and ask Terraform:</li>
</ol>
<pre>docker rm -f darasa-web-2
curl -s -o /dev/null -w "web 2: %{http_code}\\n" localhost:8081
terraform plan -detailed-exitcode; echo "plan exit code: $?"</pre>
<ol start="2">
<li>Repair it, and confirm nothing else has drifted:</li>
</ol>
<pre>terraform apply -auto-approve
curl -s localhost:8081 | grep 'Served by'
terraform plan -detailed-exitcode; echo "plan exit code: $?"</pre>""",
 "expected": "<pre>web 2: 000\n  # docker_container.web[1] will be created\nPlan: 1 to add, 0 to change, 0 to destroy.\nplan exit code: 2\n…\n&lt;p&gt;Notices, fees and term dates. Served by web server 2.&lt;/p&gt;\nNo changes. Your infrastructure matches the configuration.\nplan exit code: 0</pre>",
 "check": "The plan finds 1 resource to add (exit code 2 means changes are needed); after the apply, the plan exits with 0.",
 "manager": "Mr. Ward asks how he'd know about manual changes without asking. Run <code>terraform plan -detailed-exitcode</code> on a schedule: exit code 2 means someone changed something, and that can send an alert.",
 "evidence": [("doc", "Block 4 - Drift", "What does exit code 2 mean, and how would you use it to detect drift every night?")]},
{"title": "Protect the Data", "short": "Protect",
 "why": "Containers are disposable; the data volume is not. First prove that replacing the database container keeps the notices, because they live in the volume. Then make Terraform refuse to destroy that volume, so a careless <code>terraform destroy</code> can't wipe a term's notices again.",
 "do": """<ol>
<li>Replace the database container on purpose, then check the data:</li>
</ol>
<pre>terraform apply -replace=docker_container.db -auto-approve
sleep 5
docker exec darasa-db psql -U postgres -d darasa -c "SELECT * FROM notices;"</pre>
<ol start="2">
<li>Add a lifecycle rule to the volume, apply, and try to destroy everything:</li>
</ol>
<pre>sed -i 's|  name = "darasa-db-data"|  name = "darasa-db-data"\\n  lifecycle {\\n    prevent_destroy = true\\n  }|' main.tf
sed -n '/resource "docker_volume"/,/^}/p' main.tf
terraform apply -auto-approve
terraform destroy</pre>""",
 "expected": "<pre>docker_container.db: Destroying... [id=…]\ndocker_container.db: Creation complete after 1s [id=…]\nApply complete! Resources: 1 added, 0 changed, 1 destroyed.\n  2 | Fees due by 15 January\n(2 rows)\n╷\n│ Error: Instance cannot be destroyed\n│\n│   on main.tf line 26:\n│   26: resource \"docker_volume\" \"db\" {\n│\n│ Resource docker_volume.db has lifecycle.prevent_destroy set, but the plan calls for this resource to be destroyed.</pre>",
 "check": "The notices survive the container being replaced, and <code>terraform destroy</code> is refused with <code>Instance cannot be destroyed</code>.",
 "extra": """<div class="info-card"><p>💡 <code>prevent_destroy</code> protects against Terraform, not against <code>docker volume rm</code> or a dead disk. Real protection also needs backups stored somewhere else, as in Multicloud Lab 2. On macOS, replace the first <code>sed</code> by adding the three <code>lifecycle</code> lines inside the <code>docker_volume</code> block in your editor.</p></div>""",
 "evidence": [("doc", "Block 5 - Where the data lives", "Explain to Mr. Ward why replacing the database container didn't lose the notices, and what prevent_destroy does and doesn't protect against.")]},
{"title": "Disaster Drill: Rebuild From Nothing", "short": "Rebuild",
 "why": "This is the test that matters: the machine is reinstalled and every container and network is gone. With the code, the rebuild should take one command. Then save the code in Git (but never the state or secrets) so it survives the machine too.",
 "do": """<ol>
<li>Simulate the failure: remove every Darasa container and the network by hand (the volume survives, as it would on a separate data disk):</li>
</ol>
<pre>docker rm -f $(docker ps -aq --filter name=darasa-)
docker network rm darasa-net
docker ps -a --filter name=darasa</pre>
<ol start="2">
<li>Rebuild, timing it, with three web servers this time, and check the data and the sites:</li>
</ol>
<pre>time terraform apply -auto-approve -var web_replicas=3
sleep 5
docker exec darasa-db psql -U postgres -d darasa -c "SELECT count(*) FROM notices;"
for p in 8080 8081 8082; do curl -s localhost:$p | grep -o 'web server [0-9]'; done</pre>
<ol start="3">
<li>Commit the code, keeping state and secrets out of Git:</li>
</ol>
<pre>printf '.terraform/\\n*.tfstate\\n*.tfstate.*\\n*.tfvars\\n' &gt; .gitignore
git add main.tf index.html.tftpl .gitignore .terraform.lock.hcl
git commit -qm "Darasa portal as code" &amp;&amp; git show --stat HEAD | tail -5</pre>""",
 "expected": "<pre>Apply complete! Resources: 5 added, 0 changed, 0 destroyed.\nreal    0m6.2s\n count\n-------\n     2\nweb server 1\nweb server 2\nweb server 3\n .gitignore          |  4 ++++\n .terraform.lock.hcl | 24 ++++++++++++\n index.html.tftpl    |  9 ++++++\n main.tf             | 85 ++++++++++++++++++++++++++++++\n 4 files changed, 122 insertions(+)</pre>",
 "check": "The portal is rebuilt in seconds with three web servers, the notices are still there, and Git holds the code but not <code>terraform.tfstate</code>.",
 "extra": """<div class="info-card"><p>💡 <strong>Why keep state out of Git?</strong> State can contain secrets (your database password is in it, in plain text) and must never be edited by two people at once. Teams keep it in a <em>remote backend</em> such as an S3 bucket, Azure Storage or Terraform Cloud, with locking.</p></div>""",
 "evidence": [("shot", "block-6", "the timed rebuild and the three web servers answering"), ("doc", "Block 6 - The drill", "How long did the rebuild take, compared with four days in October? What would still be lost if the volume's disk failed too?")]},
],
"cost": {
 "rows": [("Terraform", "Free, open source CLI", "$0.00"), ("Docker", "Runs locally", "$0.00"), ("GitHub Codespace (optional)", "About 1.5 hours", "$0.00 within the free allowance")],
 "note": "Everything ran on your own machine. The same Terraform code pointed at a cloud provider would create real servers that cost money by the hour, which is why the plan step (seeing exactly what will be created before it is) matters so much in the cloud.",
 "prompt": "Estimate what the four-day rebuild in October cost Darasa (contractor fees, staff time, parents without information) and compare it with the time to maintain this code."},
"debrief": [
 "What does Terraform's state file record, and why must it be protected?",
 "Why did removing a container by hand show up in the plan?",
 "Replacing the database container kept the data. What would have lost it?",
 "What in your setup still depends on this one machine, and how would you remove that dependency?",
],
"brief": "Explain to Mr. Ward, in four or five sentences, what is now written down, how manual changes are noticed, how the data is protected, and how long a rebuild takes.",
"arch_so_far": """ main.tf: docker provider; network, volume (prevent_destroy), 2 images, db, web × web_replicas
 ports: 8080 + count.index; password: TF_VAR_db_password (sensitive)
 drift: terraform plan -detailed-exitcode (0 = clean, 2 = changed)
 rebuild after losing all containers: one apply, data intact in darasa-db-data
 Git: main.tf, template, lock file, .gitignore (no state, no tfvars)""",
"learned": "You learned how to describe infrastructure declaratively with Terraform, pass secrets as sensitive variables, read plans and apply them, create several copies with count, fix a resource conflict, detect and repair drift, keep data in a volume that outlives containers, protect critical resources with lifecycle rules, and rebuild a whole system from code.",
"write_before": ("Your Consultant Summary", "Summarise for Mr. Ward what you built, what the drift and disaster drills proved, how the data is protected, and the next steps.", "everything still runs on one machine with local state; a real setup needs off-machine database backups and remote Terraform state so the code and data survive the machine too."),
"stretch": ("Turn the Web Servers Into a Module", "<p>Move the <code>docker_container.web</code> resource and its output into a folder <code>modules/web/</code> with its own variables (image, replicas, first port, network), and call it from <code>main.tf</code> with a <code>module \"web\"</code> block. Use <code>moved</code> blocks so Terraform moves the existing containers into the module instead of recreating them. Run <code>terraform plan</code>: it should show no changes.</p>"),
"cleanup": (["Remove the lifecycle block from the volume in <code>main.tf</code> (delete the three <code>lifecycle</code> lines), then run <code>terraform destroy</code> and type <code>yes</code>", "Optional: remove the images with <code>docker rmi nginx:1.27-alpine postgres:16-alpine</code>", "If you used a Codespace, stop it"], "<code>docker ps -a --filter name=darasa</code> and <code>docker volume ls --filter name=darasa</code> print nothing.", "No cloud resources were created."),
"next": ("APIs Lab 1: The Mobile App Reading a Spreadsheet", "A delivery app reads its prices straight from a shared spreadsheet, and it breaks whenever someone edits it. You'll build a proper REST API with FastAPI, with validation, status codes and automatic documentation.", "apis-lab-1.html", "Continue to APIs Lab 1 →"),
}
