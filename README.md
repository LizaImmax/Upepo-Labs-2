# Upepo Labs

**Scenario-based labs for builders, creators, developers and thinkers.**
*The breath between theory and mastery.*

Upepo Labs is the research, innovation, and experimentation hub of the
[Upepo ecosystem](https://upepo-ecosystem.vercel.app/), transforming ideas
into prototypes, projects, and solutions that push the boundaries of cloud
technology, AI, and open-source collaboration.

This repository is the hub's scenario-based labs platform, one of its
experiments: hands-on projects where builders practise the cloud, AI and
open-source skills the hub works with, and prove their work.

Each lab is a small consulting engagement: a real client with a real problem,
a guided build in a live account, a deliberate debug moment, and evidence of
what you did and why.

## What's in the platform

| Feature | What it does |
| --- | --- |
| Scenario labs | AWS, Microsoft Azure and Google Cloud labs across four pathways (Foundational, Intermediate, Expert, Professional), plus two labs in each of eight categories (one free, one on the Foundational plan): Security, Kubernetes, Multicloud, AI, Data, DevOps, APIs and Salesforce. They use free tools wherever those fit the job, and each lab says when something costs money. |
| Check My Work | Learners paste command output (or a live URL) and the `verify-lab` function confirms each build. |
| Dira AI | The lab guide. It coaches with questions and hints instead of giving answers (`lab-mentor` function). |
| Portfolio and badges | Verified labs appear on a public portfolio page the learner can share. |
| Certificates | All ten Foundational labs on one cloud verified → an Upepo Labs Foundational certificate, light or dark, with a public verification page. |
| Send to GitHub | Publishes a lab as a repository in the learner's own GitHub account (README, screenshots, files, check results). |
| PDF report | A branded walkthrough of the learner's lab with their answers, checks and screenshots. |
| Plans and payments | Free labs plus monthly or yearly plans through Flutterwave (cards and M-Pesa). Paid pages are protected by a Cloudflare Worker. |

## How it's built

- **Static site:** plain HTML, CSS (`styles.css`) and JavaScript (`script.js`), no framework or bundler.
- **Hosting:** Cloudflare Workers (`wrangler.jsonc`, `worker/index.js`). The worker serves paid lab pages only to learners with the right plan.
- **Backend:** Supabase for sign-in, Postgres with row-level security (`supabase/schema.sql`) and Edge Functions:
  - `verify-lab`: Check My Work and certificate issuing
  - `lab-mentor`: Dira AI
  - `flutterwave-webhook`: activates plans after payment
- **Content tools (`tools/`):** Python scripts that render labs and shared page parts.

```text
.
├── *.html                 pages and labs (lab-N = AWS, azure-lab-N, gcp-lab-N)
├── styles.css, script.js  design system and site behaviour
├── labs-data.js           lab catalogue used by listings and the tracker
├── labs-roadmap.js        Intermediate, Expert and Professional pathways
├── check-engine.js, checks-data.js   Check My Work rules
├── badges.js, github.js   badges, certificates helpers, GitHub export
├── assets/                brand, lab files and share images
├── tools/                 build scripts and lab sources
├── supabase/              schema and Edge Functions
├── worker/                Cloudflare Worker
└── DEPLOY.md              full deployment guide
```

## Working on it locally

Serve the folder with any static server:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000>. Sign-in, payments, Check My Work and Dira AI
need the Supabase values in `config.js`; everything else works without them.

After changing lab content or the shared header and footer, rebuild:

```bash
python3 tools/labbuild.py && python3 tools/exam.py && python3 tools/checks.py && python3 tools/layout.py && python3 tools/protect.py
```

- Shared header, footer and `<head>` live in `tools/layout.py`. Never edit them by hand in each page.
- Full labs are written as Python dicts in `tools/labs_src/` and rendered by `tools/labbuild.py`.
- Check My Work rules are in `tools/checks_src.py`; exam questions in `tools/exam_questions*.py`.

## Deploying

See [DEPLOY.md](DEPLOY.md) for Supabase, Flutterwave, GitHub sign-in,
certificates, learner emails, cohorts and Cloudflare, step by step.

Keep secrets out of the repository: the Supabase URL and anon key in
`config.js` are public by design, but service keys, the Flutterwave secret
the Anthropic API key, the Resend API key and the email secret belong only in
Supabase function secrets.

## Upepo Kiota (the incubator site)

Upepo Kiota, the Upepo incubator, has its own site and repository:
[LizaImmax/Upepo-Kiota](https://github.com/LizaImmax/Upepo-Kiota). It has the
programme pages, applications, a review dashboard and a founder workspace,
and shares this Supabase project so one Upepo account works on both sites.

## Trademarks

AWS, Microsoft Azure, Google Cloud, Salesforce and other product names are
trademarks of their owners. Upepo Labs is independent and not affiliated
with or endorsed by them. Upepo Labs certificates are not vendor certifications.

© Upepo Labs
