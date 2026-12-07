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

  /* Plans (pricing.html). Paste a payment link for each plan, for
     example a Flutterwave, Paystack or Stripe payment link. While a link
     is empty, the button opens an email to labs@upepo.io instead, so
     nobody hits a dead end. After a payment is confirmed, set that
     learner's profiles.tier in Supabase to the plan's key below
     ('premium' for Teams). Learners cannot change their own tier. */
  checkoutUrls: {
    foundational: "",
    intermediate: "",
    expert: "",
    professional: "",
    premium: "",
  },
};
