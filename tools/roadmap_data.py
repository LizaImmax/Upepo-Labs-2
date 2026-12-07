"""The Intermediate, Expert and Professional pathways: 30 labs each
(10 per cloud). Each entry: (num, title, scenario intro, tags).
Run `python3 tools/roadmap.py` after editing to regenerate
labs-roadmap.js and the placeholder lab pages.

When a lab is written in full, move it into labs-data.js (without
comingSoon) and delete its entry here."""

PATHWAYS = {
    "intermediate": {
        "name": "Intermediate",
        "certs": {
            "aws": "AWS Certified Solutions Architect – Associate (SAA-C03)",
            "azure": "Microsoft Azure Administrator (AZ-104)",
            "gcp": "Google Cloud Associate Cloud Engineer",
        },
        "level": "Intermediate",
    },
    "expert": {
        "name": "Expert",
        "certs": {
            "aws": "AWS Developer, SysOps and Security Specialty",
            "azure": "Azure Developer (AZ-204), Security Engineer (AZ-500)",
            "gcp": "Professional Cloud Developer, Security Engineer, Data Engineer",
        },
        "level": "Advanced",
    },
    "professional": {
        "name": "Professional",
        "certs": {
            "aws": "AWS Solutions Architect – Professional, DevOps Engineer – Professional",
            "azure": "Azure Solutions Architect Expert (AZ-305), DevOps Engineer Expert (AZ-400)",
            "gcp": "Professional Cloud Architect, Professional Cloud DevOps Engineer",
        },
        "level": "Professional",
    },
}

LABS = {
  "aws": {
    "intermediate": [
      (11, "The Bank's Private Network", "A Nairobi microfinance bank wants its loan system off the public internet, while branch staff and the mobile app still reach what they need. Design public and private subnets, NAT and VPC endpoints.", ["VPC", "Subnets", "NAT gateway"]),
      (12, "The Hospital's Shared Scans Folder", "Radiologists at a Mombasa hospital need one shared folder that several servers can read and write at the same time. Build it on Amazon EFS with access points and backups.", ["EFS", "Access points", "AWS Backup"]),
      (13, "The Checkout That Charged Twice", "An online fashion store double-charges customers whenever its payment service is slow. Decouple checkout with SQS, SNS fan-out and dead-letter queues, and make retries safe.", ["SQS", "SNS fan-out", "Dead-letter queues"]),
      (14, "The Startup's Domain and Padlock", "A Kigali edtech startup still shares an unreadable load-balancer address. Give it a real domain, a free TLS certificate and health-checked DNS failover.", ["Route 53", "ACM", "Health checks"]),
      (15, "The Mobile App's Login Problem", "A savings app stores passwords in its own database and has no password reset. Move sign-up and sign-in to Cognito and protect the API with token checks.", ["Cognito", "API Gateway", "JWT"]),
      (16, "The Newsroom's Photo Pipeline", "Journalists upload hundreds of full-size photos a day, and editors wait for thumbnails. Trigger resizing automatically with S3 event notifications, SQS and Lambda.", ["S3 events", "Lambda", "SQS"]),
      (17, "The Supermarket's Slow Price Lookups", "A supermarket chain's database buckles every Saturday because tills look up the same prices thousands of times. Add read replicas and an ElastiCache layer, and measure the difference.", ["ElastiCache", "Read replicas", "Caching"]),
      (18, "The SACCO's Click-Ops Problem", "Nobody at a SACCO can rebuild its environment because it was all created by hand. Capture it in CloudFormation with parameters, change sets and drift detection.", ["CloudFormation", "Change sets", "Drift detection"]),
      (19, "The Courier App in Containers", "A courier company's tracking API works on one developer's laptop and nowhere else. Package it as a container and run it on ECS Fargate behind a load balancer.", ["ECS", "Fargate", "ECR"]),
      (20, "The Agency With Twelve Root Passwords", "A digital agency created one AWS account per client and shares every root password. Bring them under AWS Organizations with SCPs and IAM Identity Center sign-in.", ["Organizations", "SCPs", "Identity Center"]),
    ],
    "expert": [
      (21, "The Fintech's Friday-Night Deploys", "A lending fintech deploys by copying files to servers late on Fridays. Build a CodePipeline with automated tests and blue/green deployment so releases happen any day.", ["CodePipeline", "CodeBuild", "Blue/green"]),
      (22, "The Insurer's Unwatched Account", "An insurer only discovers suspicious activity when the bill arrives. Turn on GuardDuty and Security Hub, and auto-remediate findings with EventBridge and Lambda.", ["GuardDuty", "Security Hub", "Auto-remediation"]),
      (23, "The Telco's Data Lake", "A telecoms operator has years of call records in CSV files nobody can query. Catalogue them with Glue, query with Athena and control access with Lake Formation.", ["Glue", "Athena", "Lake Formation"]),
      (24, "The Ride App's Live Map", "A boda-boda ride app needs rider locations on a live map within seconds. Stream GPS events with Kinesis, process them with Lambda and archive with Firehose.", ["Kinesis", "Firehose", "Streaming"]),
      (25, "The Health Startup's Encryption Audit", "A telehealth startup must prove patient data is encrypted with keys it controls. Apply KMS customer-managed keys, envelope encryption and Secrets Manager rotation.", ["KMS", "Secrets Manager", "Key rotation"]),
      (26, "The Exchange on Kubernetes", "A crypto exchange is moving twenty microservices to Kubernetes. Run them on EKS with pod-level IAM, autoscaling and safe rolling updates.", ["EKS", "IRSA", "Autoscaling"]),
      (27, "The Government Portal Under Attack", "A county revenue portal is hit by bots and credential-stuffing every month-end. Put CloudFront, AWS WAF rate limits and managed rules in front of it.", ["AWS WAF", "CloudFront", "Rate limiting"]),
      (28, "The Retailer's Order Workflow", "An online retailer's order process lives in one fragile script. Rebuild it as a Step Functions workflow with retries, compensation and EventBridge events.", ["Step Functions", "EventBridge", "Sagas"]),
      (29, "The Platform Team's Blind Spots", "Engineers can't tell which of eight services makes checkout slow. Add X-Ray tracing, Container Insights, synthetic canaries and SLO alarms.", ["X-Ray", "Synthetics", "SLOs"]),
      (30, "The Cost-Cutting Sprint", "A scale-up's AWS bill doubled in a year and the CFO wants 30% back. Use Compute Optimizer, Savings Plans, Graviton and Spot without hurting reliability.", ["Savings Plans", "Graviton", "Spot"]),
    ],
    "professional": [
      (31, "The Bank's Second Region", "A regulator requires a bank to survive the loss of a whole AWS Region. Design and test pilot-light disaster recovery with Aurora Global Database and Route 53 failover.", ["Multi-Region DR", "Aurora Global", "Route 53"]),
      (32, "The Data Centre Exit", "A manufacturer's server-room lease ends in six months. Plan waves and migrate servers and databases with Application Migration Service and DMS.", ["Application Migration Service", "DMS", "Migration waves"]),
      (33, "The Holding Company's Landing Zone", "A holding company with five subsidiaries wants a secure, consistent AWS foundation. Build it with Control Tower guardrails and an account vending process.", ["Control Tower", "Guardrails", "Account vending"]),
      (34, "The Branches That Need the Cloud", "Forty retail branches must reach AWS privately and reliably. Design Site-to-Site VPN, Transit Gateway routing and a Direct Connect upgrade path.", ["Transit Gateway", "Site-to-Site VPN", "Direct Connect"]),
      (35, "The Pan-African Payments Platform", "A payments company needs active-active service in two Regions with no lost transactions. Weigh DynamoDB global tables against Aurora Global and design for conflicts.", ["Active-active", "DynamoDB global tables", "Consistency"]),
      (36, "The Regulator's Evidence Request", "A pension fund must show continuous compliance, not a yearly snapshot. Automate evidence with Config conformance packs, Audit Manager and Artifact.", ["AWS Config", "Audit Manager", "Compliance"]),
      (37, "The Credit-Scoring Model Platform", "A lender's data scientists train models on laptops and email them to engineers. Build a governed SageMaker pipeline with a model registry and safe deployment.", ["SageMaker", "Model registry", "MLOps"]),
      (38, "The SaaS That Mixed Up Tenants", "A school-management SaaS showed one school's data to another. Redesign tenant isolation with ABAC, per-tenant keys and per-tenant cost reporting.", ["Multi-tenancy", "ABAC", "Cost allocation"]),
      (39, "The Zero-Downtime Database Move", "A ticketing platform must move its main database to a new engine without stopping sales. Plan change-data-capture replication and a blue/green cutover.", ["DMS CDC", "Blue/green", "Cutover"]),
      (40, "The Architecture Review Board", "Capstone: defend a full architecture for a growing fintech before a review board, using the Well-Architected Framework and documented trade-offs.", ["Well-Architected", "Trade-offs", "Capstone"]),
    ],
  },
  "azure": {
    "intermediate": [
      (11, "The Insurer's Risky Sign-Ins", "An insurance firm's staff sign in from anywhere with just a password, and admins hold permanent rights. Roll out Conditional Access, Privileged Identity Management and access reviews.", ["Conditional Access", "PIM", "Access reviews"]),
      (12, "The Retail Chain's Tangled Networks", "A retail chain built a separate network for every project and none can talk safely. Redesign it as hub-and-spoke with Azure Firewall and route tables.", ["Hub and spoke", "Azure Firewall", "Route tables"]),
      (13, "The Studio's Shared Drive", "A film studio's editors still pass hard drives between offices. Replace them with Azure Files shares, snapshots and identity-based access.", ["Azure Files", "Snapshots", "SMB"]),
      (14, "The Bank's Public Database Endpoint", "A bank's database has a public address, and the auditor flagged it. Move access to Private Link with private DNS zones, without breaking the app.", ["Private Link", "Private DNS", "Service endpoints"]),
      (15, "The Logistics App in Containers", "A logistics startup's API runs on a VM nobody wants to patch. Containerise it and run it on Azure Container Apps with revisions and scale rules.", ["Container Apps", "ACR", "Revisions"]),
      (16, "The Hotel Group's Booking Rush", "A hotel group's booking site needs to spread traffic across regions and block bad requests. Compare Load Balancer, Application Gateway and Front Door, then build the right one.", ["Application Gateway", "Front Door", "Load Balancer"]),
      (17, "The Agency's Hand-Built Environments", "No two of an agency's client environments match. Describe them in Bicep and preview every change with what-if before it ships.", ["Bicep", "What-if", "Deployment stacks"]),
      (18, "The Clinics' Unpatched Servers", "A clinic network's servers are months behind on updates. Schedule patching with Azure Update Manager and automate fixes with runbooks.", ["Update Manager", "Automation", "Maintenance windows"]),
      (19, "The Ticketing Queue That Lost Orders", "A concert-ticketing site loses orders when payments time out. Put Service Bus queues and topics between services, with dead-lettering and retries.", ["Service Bus", "Topics", "Dead-lettering"]),
      (20, "The Fintech's Public API", "A fintech wants partners to use its API without seeing its internals. Build Azure Functions behind API Management with keys, quotas and versioning.", ["Azure Functions", "API Management", "Quotas"]),
    ],
    "expert": [
      (21, "The Bank's Release Pipeline", "A bank's releases need four approvals and a weekend. Build a pipeline with environments, approvals and automated tests that auditors trust.", ["Azure Pipelines", "Environments", "Approvals"]),
      (22, "The SOC's First Week", "A new security operations team needs to see attacks across the company. Onboard Microsoft Sentinel, write analytics rules and automate responses with playbooks.", ["Microsoft Sentinel", "KQL", "Playbooks"]),
      (23, "The Retailer's Data Platform", "A retailer's sales data sits in twelve systems. Move it into a data lake with Data Factory pipelines and serve analysts from one place.", ["Data Factory", "Data Lake", "Synapse"]),
      (24, "The Telco's Kubernetes Cluster", "A telecoms company wants to run its microservices on Kubernetes without storing secrets in YAML. Build AKS with workload identity and autoscaling.", ["AKS", "Workload identity", "Autoscaling"]),
      (25, "The Health Insurer's Key Ownership", "A health insurer's regulator requires customer-managed encryption keys and proof of compliance. Apply CMK, Policy initiatives and Defender for Cloud.", ["Customer-managed keys", "Defender for Cloud", "Policy initiatives"]),
      (26, "The Payment Processor's Event Stream", "A payment processor must flag suspicious transactions within seconds. Ingest them with Event Hubs and analyse them with Stream Analytics.", ["Event Hubs", "Stream Analytics", "Real-time"]),
      (27, "The News Site on Election Night", "A news site expects record traffic and attacks on election night. Protect it with Front Door WAF policies and DDoS Protection.", ["Front Door WAF", "DDoS Protection", "Rate limiting"]),
      (28, "The Startup Outgrowing SQL", "A social commerce startup needs single-digit-millisecond reads worldwide. Model its data for Cosmos DB, choose partition keys and consistency levels.", ["Cosmos DB", "Partitioning", "Consistency"]),
      (29, "The Platform Team's Slow Checkout", "Nobody knows which service makes checkout slow. Instrument everything with Application Insights, distributed tracing and workbooks.", ["Application Insights", "Tracing", "Workbooks"]),
      (30, "The Cost-Cutting Sprint", "An e-commerce company's Azure bill is growing faster than revenue. Cut it with reservations, savings plans, rightsizing and autoscaling, without losing reliability.", ["Reservations", "Savings plans", "Rightsizing"]),
    ],
    "professional": [
      (31, "The Bank's Region Outage Plan", "A bank must keep serving customers if a whole Azure region fails. Design DR with Site Recovery, SQL failover groups and Front Door.", ["Multi-region DR", "Failover groups", "Front Door"]),
      (32, "The Data Centre Exit", "A university's data centre closes next year. Assess, plan and migrate its servers and databases with Azure Migrate and Database Migration Service.", ["Azure Migrate", "DMS", "Migration waves"]),
      (33, "The Enterprise Landing Zone", "A conglomerate wants every subsidiary on Azure with the same guardrails. Build a landing zone with management groups and policy-driven governance.", ["Landing zones", "Management groups", "Policy"]),
      (34, "The Hybrid Estate", "A manufacturer keeps factory servers on-premises but wants one control plane. Connect them with Azure Arc, VPN Gateway and an ExpressRoute design.", ["Azure Arc", "VPN Gateway", "ExpressRoute"]),
      (35, "The Global SaaS Platform", "A SaaS company is expanding to three continents. Design deployment stamps, multi-region Cosmos DB and global routing.", ["Deployment stamps", "Cosmos DB multi-region", "Global routing"]),
      (36, "The Regulated Cloud Audit", "A pension administrator faces a regulator's cloud audit. Map controls to Defender for Cloud compliance, Purview and Azure Policy evidence.", ["Compliance", "Purview", "Azure Policy"]),
      (37, "The Responsible AI Assistant", "A bank wants an AI assistant for staff that never leaks customer data. Design it with Azure OpenAI, private networking, content filters and evaluation.", ["Azure OpenAI", "Private networking", "Responsible AI"]),
      (38, "The Multi-Tenant School Platform", "A school-management SaaS must keep every school's data apart. Choose a tenancy model, isolate identities and report cost per tenant.", ["Multi-tenancy", "External ID", "Cost allocation"]),
      (39, "The Zero-Downtime SQL Migration", "A ticketing company must move its SQL Server database to the cloud without stopping sales. Plan an online migration to SQL Managed Instance.", ["SQL Managed Instance", "Online migration", "Cutover"]),
      (40, "The Architecture Review Board", "Capstone: present and defend a complete Azure architecture for a fintech using the Well-Architected Framework.", ["Well-Architected", "Trade-offs", "Capstone"]),
    ],
  },
  "gcp": {
    "intermediate": [
      (11, "The Bank's Shared Network", "A bank's teams each built their own network with overlapping ranges. Centralise networking with Shared VPC, Cloud NAT and Private Google Access.", ["Shared VPC", "Cloud NAT", "Private Google Access"]),
      (12, "The Insurer's Org Chart in the Cloud", "An insurer's projects grew with no structure and no guardrails. Organise them into folders, apply organisation policies and grant access through groups.", ["Resource hierarchy", "Org policies", "Groups"]),
      (13, "The Agency's Repeatable Environments", "An agency rebuilds each client environment by hand. Define them in Terraform, keep state in Cloud Storage and apply through Cloud Build.", ["Terraform", "Remote state", "Cloud Build"]),
      (14, "The Market App's Live Stock Levels", "A farmers' marketplace app needs stock levels that update instantly on every phone. Build it on Firestore with security rules and indexes.", ["Firestore", "Security rules", "Indexes"]),
      (15, "The Media Startup's Video Uploads", "A video startup wants every upload converted to phone-friendly formats automatically. Trigger processing with Eventarc and the Transcoder API.", ["Eventarc", "Transcoder API", "Cloud Storage"]),
      (16, "The School's Keyless Deploys", "A school's GitHub Actions pipeline uses a downloaded service account key. Replace it with Workload Identity Federation.", ["Workload Identity Federation", "GitHub Actions", "Keyless"]),
      (17, "The Logistics Company's Nightly Jobs", "A logistics company runs nightly route calculations on a VM that's idle all day. Move them to Cloud Run jobs on a Cloud Scheduler timetable.", ["Cloud Run jobs", "Cloud Scheduler", "Batch"]),
      (18, "The Hospital's Database Doorway", "A hospital's database has a public IP and a shared password. Move it to private IP with the Cloud SQL Auth Proxy and IAM database authentication.", ["Cloud SQL", "Private IP", "Auth Proxy"]),
      (19, "The Marketplace's Slow Homepage", "An online marketplace builds its homepage from the database on every request. Add a Memorystore for Redis cache and measure the gain.", ["Memorystore", "Redis", "Caching"]),
      (20, "The Startup's Container Supply Chain", "A startup can't tell which container images are safe to run. Store them in Artifact Registry, scan them and enforce Binary Authorization.", ["Artifact Registry", "Vulnerability scanning", "Binary Authorization"]),
    ],
    "expert": [
      (21, "The Fintech's Progressive Releases", "A fintech wants to release to 5% of users before everyone. Build Cloud Build and Cloud Deploy pipelines with canary rollouts.", ["Cloud Deploy", "Cloud Build", "Canary"]),
      (22, "The SOC's First Week", "A security team needs visibility across 60 projects. Turn on Security Command Center, triage findings and automate responses.", ["Security Command Center", "Findings", "Automation"]),
      (23, "The Telco's Streaming Analytics", "A telco wants network faults on a dashboard within seconds. Stream events through Pub/Sub and Dataflow into BigQuery.", ["Dataflow", "Pub/Sub", "BigQuery streaming"]),
      (24, "The Retailer's Lakehouse", "A retailer has data in Cloud Storage, BigQuery and spreadsheets. Govern it as one lakehouse with BigLake and Dataplex.", ["BigLake", "Dataplex", "Data governance"]),
      (25, "The Health Startup's Data Perimeter", "A health startup must keep patient data from leaving approved projects. Apply CMEK, Sensitive Data Protection and VPC Service Controls.", ["Cloud KMS", "VPC Service Controls", "Sensitive Data Protection"]),
      (26, "The Exchange's Hardened Cluster", "A trading platform's GKE cluster passed no security review. Harden it with Workload Identity, network policies and private nodes.", ["GKE", "Network policies", "Workload Identity"]),
      (27, "The Global Website's Edge Shield", "A betting site is hit by bot traffic every match day. Protect it with Cloud Armor policies and rate limiting on a global load balancer.", ["Cloud Armor", "Global load balancer", "Rate limiting"]),
      (28, "The Analysts Who Want Predictions", "A microfinance analytics team knows SQL, not Python, and wants to predict loan defaults. Train and evaluate models with BigQuery ML and Vertex AI.", ["BigQuery ML", "Vertex AI", "Model evaluation"]),
      (29, "The Platform Team's Error Budget", "An on-call team is paged every night and can't tell what matters. Define SLOs and error budgets and trace slow requests.", ["SLOs", "Error budgets", "Cloud Trace"]),
      (30, "The FinOps Sprint", "A gaming company's Google Cloud bill surprises the board every quarter. Export billing to BigQuery, apply committed use discounts and act on recommendations.", ["Billing export", "Committed use discounts", "Recommender"]),
    ],
    "professional": [
      (31, "The Bank's Region Outage Plan", "A bank must keep running if a whole region fails. Design and test DR with cross-region replicas and global load balancing.", ["Multi-region DR", "Cross-region replicas", "Global load balancing"]),
      (32, "The Data Centre Exit", "A media group's data centre lease ends soon. Migrate VMs and databases with Migrate to Virtual Machines and Database Migration Service.", ["Migrate to VMs", "Database Migration Service", "Migration waves"]),
      (33, "The Enterprise Foundation", "A conglomerate needs a secure Google Cloud foundation for every subsidiary. Build it with organisation policies, Shared VPC and VPC Service Controls.", ["Landing zone", "Org policies", "VPC Service Controls"]),
      (34, "The Factories That Need the Cloud", "Twenty factories must reach Google Cloud privately. Design HA VPN, Cloud Router and an Interconnect upgrade path.", ["HA VPN", "Cloud Router", "Interconnect"]),
      (35, "The Global Ledger", "A remittance company needs a strongly consistent ledger across continents. Design its schema and multi-region configuration on Spanner.", ["Spanner", "Schema design", "Multi-region"]),
      (36, "The Regulated Workload", "A government health agency needs data residency and access transparency. Use Assured Workloads, Access Transparency and audit logging.", ["Assured Workloads", "Access Transparency", "Audit logs"]),
      (37, "The Generative AI Help Desk", "A telco wants an AI help-desk assistant grounded in its own documents. Build it on Vertex AI with Gemini, grounding and evaluation.", ["Vertex AI", "Gemini", "Grounding"]),
      (38, "The Multi-Tenant SaaS", "A payroll SaaS must keep every company's data apart and know what each costs. Choose a tenancy model with Identity Platform and cost attribution.", ["Multi-tenancy", "Identity Platform", "Cost attribution"]),
      (39, "The Zero-Downtime Database Move", "A retailer must move its main PostgreSQL database to AlloyDB without stopping orders. Plan continuous migration and cutover.", ["AlloyDB", "Database Migration Service", "Cutover"]),
      (40, "The Architecture Review Board", "Capstone: defend a complete Google Cloud architecture for a fintech using the Google Cloud Architecture Framework.", ["Architecture Framework", "Trade-offs", "Capstone"]),
    ],
  },
}
