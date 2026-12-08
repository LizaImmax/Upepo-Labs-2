# Deploying Upepo Labs

The site is static HTML served by a Cloudflare Worker (`worker/index.js`) that
removes paid lab sections for anyone without the right plan. Accounts and data
live in Supabase; payments go through Flutterwave.

## 1. Supabase

1. Create a project, then run `supabase/schema.sql` in the SQL editor. It is
   safe to re-run after updates.
2. Copy the Project URL and the `anon` key (Project Settings → API) into
   `config.js` (`supabaseUrl`, `supabaseAnonKey`).
3. Authentication → URL configuration: add your site URL and
   `https://<your-domain>/*` as redirect URLs.

## 2. Payments (Flutterwave)

1. Put your Flutterwave **public** key in `config.js` → `payments.flutterwavePublicKey`.
2. Deploy the webhook function:

   ```bash
   supabase functions deploy flutterwave-webhook --no-verify-jwt
   supabase secrets set FLW_SECRET_KEY=FLWSECK-... FLW_WEBHOOK_HASH=<long random string>
   ```

3. Flutterwave dashboard → Settings → Webhooks: URL
   `https://<project-ref>.supabase.co/functions/v1/flutterwave-webhook`, secret
   hash = the same `FLW_WEBHOOK_HASH`.
4. Prices must match in two places: `config.js` → `payments.prices` and
   `PRICES` in `supabase/functions/flutterwave-webhook/index.ts`. These are
   monthly prices; a yearly plan costs 10 months and gives 365 days
   (`YEARLY_MONTHS` in `script.js` and in the webhook's `logic.ts`).
5. Test in Flutterwave test mode first (test keys), then switch to live keys.

To grant a plan by hand (scholarships, Teams), set `profiles.tier` in the
Supabase table editor and leave `tier_expires_at` empty for no end date.

## 3. Check My Work, Dira AI (the lab guide) and portfolios

These run as two more Supabase Edge Functions. Re-run `supabase/schema.sql`
first: it adds `lab_checks`, `lab_verifications`, `mentor_usage` and the
portfolio columns and functions.

```bash
supabase functions deploy verify-lab
supabase functions deploy lab-mentor
supabase secrets set ANTHROPIC_API_KEY=sk-ant-...
# Optional: Dira AI questions per learner per day (defaults 5 free, 30 paid)
supabase secrets set MENTOR_DAILY_FREE=5 MENTOR_DAILY_PAID=30
# Optional: only accept calls from your site
supabase secrets set SITE_ORIGIN=https://<your-domain>
```

Both functions keep JWT verification on, so only signed-in learners can call
them. Get the Anthropic API key from the Claude Console (console.anthropic.com).
Each Dira AI question is one Claude API call, billed to that key; the daily
limits keep the cost predictable. Dira AI uses server-side fallbacks, so a
question the main model declines is retried on a fallback model instead of
failing.

Checks live in `tools/checks_src.py`. After editing them, run
`python3 tools/checks.py`. It writes `checks-data.js`, `check-engine.js` and
`supabase/functions/_shared/checks.json`; redeploy `verify-lab` and
`lab-mentor` so the server uses the same checks.

Paste checks judge command output the learner submits, so a determined person
could fake them; portfolios label those labs "Checked". Live checks are fetched
by the server itself and are labelled "Verified live".

## 4. GitHub export ("Send to GitHub")

Learners connect GitHub on `github.html`, then send any lab to a public
repository of their own. The repository is created in the browser through
GitHub's API; no server is involved. To turn on "Connect GitHub":

1. GitHub → Settings → Developer settings → OAuth Apps → New OAuth App.
   Homepage URL: your site. Authorization callback URL:
   `https://<project-ref>.supabase.co/auth/v1/callback`.
2. Supabase → Authentication → Sign In / Providers → GitHub: paste the
   client ID and secret, and enable it.
3. Supabase → Authentication → Sign In / Providers → turn on
   **Allow manual linking**, so learners who signed up with email can link
   GitHub to the same account.

The connection asks GitHub for `public_repo` only. The token is kept in the
learner's browser and is removed when they sign out. Until this is set up,
learners can paste a fine-grained personal access token on `github.html`
instead.

## 5. Certificates

Certificates are issued automatically by `verify-lab` when a learner has
verified all ten Foundational labs of a cloud (re-run `schema.sql` for the
`certificates` table). Each has a public page,
`certificate.html?id=UPL-AWS-F-XXXXXXXX`, that anyone can use to check it, and
a print-ready A4 landscape PDF. The name printed is the learner's profile
name, so remind learners to set their full name.

## 6. Cloudflare

1. In `wrangler.jsonc`, set `vars.SUPABASE_URL` and `vars.SUPABASE_ANON_KEY`
   (the same public values as `config.js`).
2. Deploy: `npx wrangler deploy`.
3. Custom domain: Workers → upepo-labs-2 → Settings → Domains & Routes. Then
   set `siteUrl` in `config.js` and run `python3 tools/layout.py` so canonical
   links, the sitemap and share images use the new domain.
4. Optional: Cloudflare Web Analytics site token → `cloudflareAnalyticsToken`;
   community invite link → `communityUrl`.

Serve the site from Cloudflare only. Other static hosts (Vercel, GitHub Pages)
do not run the Worker, so paid lab content would be visible in the page source.

## Rebuilding after content changes

```bash
python3 tools/labbuild.py && python3 tools/exam.py && python3 tools/checks.py && python3 tools/layout.py && python3 tools/protect.py
```

After adding or renaming a lab, regenerate its share image with
`node tools/og-images.mjs` (needs Playwright), then run `tools/layout.py` again.

## Before launch

- Have `terms.html`, `privacy.html` and `refunds.html` reviewed by a lawyer
  qualified in Kenya; add the registered business name and address, and
  register with the Office of the Data Protection Commissioner if required.
- Confirm final prices.
- Beta-test Azure Labs 6–10 and GCP Labs 6–10 end to end in real accounts.
- Beta-test the category labs' steps that couldn't be run while writing them
  (the local Python, shell, Docker, DuckDB, dbt and FastAPI steps were run and
  their outputs checked; these were not):
  - Security: the gitleaks scans and the cloud account steps.
  - Kubernetes: the kind and kubectl steps on a real cluster.
  - Multicloud: the AWS, Azure and Google Cloud CLI steps, and Terraform with
    real providers.
  - AI Lab 2: the Ollama steps (tested only against a stand-in server).
  - DevOps Lab 1: GitHub Actions, Pages and the ruleset (shell steps only were
    run). DevOps Lab 2: the Terraform Docker provider steps.
  - Salesforce Labs 1 and 2: every step, in a fresh Developer Edition org
    (setup paths, import results and error messages, the approval process,
    the Flow and the CLI output). Their checks were tested on simulated CLI
    output only.
- Run every lab's Check My Work commands against real resources once, and
  adjust any pattern that rejects genuine output.
