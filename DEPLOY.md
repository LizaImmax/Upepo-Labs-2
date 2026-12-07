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
   `PRICES` in `supabase/functions/flutterwave-webhook/index.ts`.
5. Test in Flutterwave test mode first (test keys), then switch to live keys.

To grant a plan by hand (scholarships, Teams), set `profiles.tier` in the
Supabase table editor and leave `tier_expires_at` empty for no end date.

## 3. Cloudflare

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
python3 tools/labbuild.py && python3 tools/exam.py && python3 tools/layout.py && python3 tools/protect.py
```

After adding or renaming a lab, regenerate its share image with
`node tools/og-images.mjs` (needs Playwright), then run `tools/layout.py` again.

## Before launch

- Have `terms.html`, `privacy.html` and `refunds.html` reviewed by a lawyer
  qualified in Kenya; add the registered business name and address, and
  register with the Office of the Data Protection Commissioner if required.
- Confirm final prices.
- Beta-test Azure Labs 6–10 and GCP Labs 6–10 end to end in real accounts.
