/* ==========================================================================
   Upepo Labs — runtime configuration
   --------------------------------------------------------------------------
   Accounts (sign up / sign in) and cross-device sync use Supabase.
   1. Create a project at https://supabase.com
   2. Run supabase/schema.sql in the project's SQL editor
   3. Copy Project URL and the "anon" public key from
      Project Settings → API, and paste them below.
   The anon key is designed to be public; Row Level Security in
   schema.sql keeps every learner's data private to them.

   While these are empty, the site still works: progress, notes and
   screenshots are kept in the learner's browser only.
   ========================================================================== */

window.UPEPO_CONFIG = {
  supabaseUrl: "",
  supabaseAnonKey: "",

  /* ---- Payments (pricing.html) ----
     Recommended: Flutterwave, which takes M-Pesa, cards, mobile money and
     bank transfers. Paste your Flutterwave PUBLIC key below (Dashboard →
     Settings → API keys; it starts with FLWPUBK). Payments are then
     confirmed by the Supabase function in supabase/functions/
     flutterwave-webhook, which upgrades the learner automatically:
     each payment adds 31 days of access to that plan.
     Keep these prices identical to PRICES in that function: the
     function refuses payments below its own price list. */
  payments: {
    flutterwavePublicKey: "",
    currency: "USD",
    prices: { foundational: 9, intermediate: 19, expert: 29, professional: 39 },
    methods: "mpesa,card,mobilemoneyuganda,mobilemoneyrwanda,mobilemoneytanzania,mobilemoneyghana,ussd,banktransfer",
  },

  /* Fallback when no Flutterwave key is set: a payment link per plan (for
     example a Paystack or Stripe link). With neither, the button opens an
     email to upepoecosystem@gmail.com so nobody hits a dead end. */
  checkoutUrls: {
    foundational: "",
    intermediate: "",
    expert: "",
    professional: "",
    premium: "",
  },

  /* Optional extras. Each feature stays hidden until its value is set. */
  siteUrl: "https://upepo-labs-2.immaxliza.workers.dev",
  communityUrl: "",                 // e.g. a Discord or WhatsApp community invite link
  cloudflareAnalyticsToken: "",     // Cloudflare Web Analytics site token
  contactEmail: "upepoecosystem@gmail.com",
  kiotaEmail: "upepoecosystem@gmail.com",  // where Upepo Kiota applications go (until kiotaUrl is set)
  kiotaUrl: "",                     // the Upepo Kiota site, e.g. https://upepo-kiota.vercel.app; Apply buttons then go to its /apply page
};
