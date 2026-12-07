/* ==========================================================================
   Upepo Labs — site script
   Sections:
     1. Helpers
     2. Theme (light / dark)
     3. Navigation (mobile menu, active link)
     4. Accounts (Supabase, optional — see config.js)
     5. Lab catalogue rendering (labs, provider pages, dashboard)
     6. Lab notebook (notes, progress, screenshots, sync)
     7. Lab page extras (TOC, copy buttons, pager, exports)
     8. Reveal-on-scroll
   ========================================================================== */

(() => {
  "use strict";

  /* ---------------------------------------------------------------------
     1. Helpers
  --------------------------------------------------------------------- */

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const readJSON = (key, fallback) => {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  };

  const writeJSON = (key, value) => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch {
      return false; // quota exceeded or storage disabled
    }
  };

  const debounce = (fn, ms) => {
    let t;
    return (...args) => {
      clearTimeout(t);
      t = setTimeout(() => fn(...args), ms);
    };
  };

  const escapeHTML = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const slugify = (s) =>
    s.toLowerCase().replace(/&[a-z]+;/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 60);

  const loadScript = (src) =>
    new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = src;
      s.async = true;
      s.onload = resolve;
      s.onerror = () => reject(new Error(`Could not load ${src}`));
      document.head.appendChild(s);
    });

  const LABS = window.UPEPO_LABS || [];
  const TRACKS = window.UPEPO_TRACKS || {};
  const labById = (id) => LABS.find((l) => l.id === id);

  /* ---------------------------------------------------------------------
     2. Theme
  --------------------------------------------------------------------- */

  const THEME_KEY = "upepo-theme";
  const root = document.documentElement;

  const applyTheme = (theme) => {
    root.setAttribute("data-theme", theme);
    $$("[data-theme-toggle]").forEach((btn) => {
      const next = theme === "dark" ? "light" : "dark";
      btn.setAttribute("aria-label", `Switch to ${next} theme`);
      btn.setAttribute("title", `Switch to ${next} theme`);
    });
    const meta = $('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "dark" ? "#060d1a" : "#f5f8fc");
  };

  applyTheme(root.getAttribute("data-theme") || "dark");

  $$("[data-theme-toggle]").forEach((btn) =>
    btn.addEventListener("click", () => {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      try { localStorage.setItem(THEME_KEY, next); } catch { /* ignore */ }
      applyTheme(next);
    })
  );

  // Follow the OS setting until the learner picks one explicitly.
  window.matchMedia?.("(prefers-color-scheme: light)").addEventListener?.("change", (e) => {
    if (!localStorage.getItem(THEME_KEY)) applyTheme(e.matches ? "light" : "dark");
  });

  /* ---------------------------------------------------------------------
     3. Navigation
  --------------------------------------------------------------------- */

  const menuButton = $("[data-menu-toggle]");
  const siteNav = $("[data-site-nav]");

  if (menuButton && siteNav) {
    const closeMenu = () => {
      siteNav.classList.remove("is-open");
      menuButton.setAttribute("aria-expanded", "false");
    };
    menuButton.addEventListener("click", (e) => {
      e.stopPropagation();
      const open = siteNav.classList.toggle("is-open");
      menuButton.setAttribute("aria-expanded", String(open));
    });
    $$("a", siteNav).forEach((a) => a.addEventListener("click", closeMenu));
    document.addEventListener("click", (e) => {
      if (!siteNav.contains(e.target) && !menuButton.contains(e.target)) closeMenu();
    });
    document.addEventListener("keydown", (e) => e.key === "Escape" && closeMenu());
  }

  // Labs mega menu: hover opens it on desktop (CSS); the caret button
  // opens it for keyboard, touch and the mobile menu.
  $$("[data-submenu-root]").forEach((root) => {
    const toggle = $("[data-submenu-toggle]", root);
    const setOpen = (open) => {
      root.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
    };
    toggle.addEventListener("click", (e) => {
      e.stopPropagation();
      setOpen(!root.classList.contains("is-open"));
    });
    document.addEventListener("click", (e) => !root.contains(e.target) && setOpen(false));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && root.classList.contains("is-open")) {
        setOpen(false);
        toggle.focus();
      }
    });
    root.addEventListener("focusout", (e) => {
      if (!root.contains(e.relatedTarget) && window.matchMedia("(min-width: 1061px)").matches) setOpen(false);
    });
  });

  // Highlight the current section in the top nav.
  (() => {
    const page = (location.pathname.split("/").pop() || "index.html").replace(/\.html$/, "") || "index";
    const section =
      document.body.dataset.navSection ||
      (/^(aws|azure|gcp|pathways|labs|notify)$/.test(page) || /^(azure-|gcp-)?lab-\d+$/.test(page) ? "labs" : page);
    $$("[data-nav]").forEach((a) => {
      if (a.dataset.nav === section) a.setAttribute("aria-current", "page");
    });
  })();

  /* ---------------------------------------------------------------------
     4. Accounts (Supabase)
  --------------------------------------------------------------------- */

  const CFG = window.UPEPO_CONFIG || {};
  const AUTH_ENABLED = Boolean(CFG.supabaseUrl && CFG.supabaseAnonKey);
  let supabasePromise = null;

  const getSupabase = () => {
    if (!AUTH_ENABLED) return Promise.resolve(null);
    if (!supabasePromise) {
      supabasePromise = loadScript("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/dist/umd/supabase.min.js")
        .then(() => window.supabase.createClient(CFG.supabaseUrl, CFG.supabaseAnonKey))
        .catch((err) => {
          console.warn("[Upepo] Supabase unavailable:", err);
          return null;
        });
    }
    return supabasePromise;
  };

  const getUser = async () => {
    const sb = await getSupabase();
    if (!sb) return null;
    const { data } = await sb.auth.getSession();
    return data?.session?.user || null;
  };

  const displayName = (user) =>
    user?.user_metadata?.full_name || (user?.email ? user.email.split("@")[0] : "Learner");

  const initials = (name) =>
    name.split(/[\s._-]+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join("") || "U";

  const renderAuthState = (user) => {
    $$("[data-auth-signed-in]").forEach((el) => (el.hidden = !user));
    $$("[data-auth-signed-out]").forEach((el) => (el.hidden = Boolean(user)));
    if (user) {
      const name = displayName(user);
      $$("[data-user-name]").forEach((el) => (el.textContent = name));
      $$("[data-user-initials]").forEach((el) => (el.textContent = initials(name)));
    }
  };

  $$("[data-sign-out]").forEach((btn) =>
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      const sb = await getSupabase();
      if (sb) await sb.auth.signOut();
      syncTokenCookie(null);
      location.href = "index.html";
    })
  );

  // The Cloudflare Worker (worker/index.js) reads the learner's access
  // token from this cookie to decide whether to send a paid lab in full.
  const TOKEN_COOKIE = "upepo_at";
  const syncTokenCookie = (session) => {
    const secure = location.protocol === "https:" ? "; Secure" : "";
    document.cookie = session?.access_token
      ? `${TOKEN_COOKIE}=${encodeURIComponent(session.access_token)}; Path=/; Max-Age=${Math.max(60, (session.expires_in || 3600) - 30)}; SameSite=Lax${secure}`
      : `${TOKEN_COOKIE}=; Path=/; Max-Age=0; SameSite=Lax${secure}`;
  };

  if (AUTH_ENABLED) {
    getSupabase().then(async (sb) => {
      if (!sb) return;
      const { data } = await sb.auth.getSession();
      syncTokenCookie(data?.session);
      renderAuthState(data?.session?.user || null);
      sb.auth.onAuthStateChange((event, session) => {
        syncTokenCookie(session);
        renderAuthState(session?.user || null);
        if (event === "PASSWORD_RECOVERY") showRecoveryForm();
      });
    });
  } else {
    renderAuthState(null);
  }

  /* ---- Plans and pathways ----
     Four pathways: foundational, intermediate, expert, professional.
     Foundational labs 1–5 of every cloud are free forever. Every other
     lab needs the plan named after its pathway, or a higher one.
     profiles.tier in Supabase holds the learner's plan and
     profiles.tier_expires_at when it ends (set by the payment webhook in
     supabase/functions/flutterwave-webhook); learners can't
     change it themselves (see schema.sql). On Cloudflare, the worker in
     worker/index.js removes paid sections on the server for anyone
     without the plan; the checks here only decide what to show. */

  const PLAN_RANK = { free: 0, foundational: 1, intermediate: 2, expert: 3, professional: 4, premium: 4 };
  const PATHWAYS = {
    foundational: { name: "Foundational", rank: 1 },
    intermediate: { name: "Intermediate", rank: 2 },
    expert: { name: "Expert", rank: 3 },
    professional: { name: "Professional", rank: 4 },
  };
  const pathwayOf = (lab) => lab.pathway || "foundational";
  const requiredRank = (lab) =>
    pathwayOf(lab) === "foundational" && lab.num <= 5 ? 0 : PATHWAYS[pathwayOf(lab)].rank;
  const planNameFor = (lab) => PATHWAYS[pathwayOf(lab)].name;
  const PLAN_KEY = "upepo-plan";
  const cachedRank = () => {
    try {
      return PLAN_RANK[localStorage.getItem(PLAN_KEY)] || 0;
    } catch {
      return 0;
    }
  };
  let planPromise = null;
  let planExpires = null; // Date the paid plan ends, or null (no end date / free)
  const getPlan = () => {
    if (!planPromise) {
      planPromise = (async () => {
        const user = await getUser();
        let tier = "free";
        if (user) {
          const sb = await getSupabase();
          const { data, error } = await sb
            .from("profiles")
            .select("tier, tier_expires_at")
            .eq("id", user.id)
            .maybeSingle();
          if (!error && data?.tier) {
            const ends = data.tier_expires_at ? new Date(data.tier_expires_at) : null;
            // An expired paid plan counts as free until it is renewed.
            tier = ends && ends <= new Date() ? "free" : data.tier;
            planExpires = tier === "free" ? null : ends;
          }
        }
        try {
          localStorage.setItem(PLAN_KEY, tier);
        } catch {
          /* ignore */
        }
        return tier;
      })().catch(() => "free");
    }
    return planPromise;
  };
  const isLocked = (lab) => !lab.comingSoon && cachedRank() < requiredRank(lab);

  /* ---- Sign in / sign up forms ---- */

  const formAlert = (form, type, message) => {
    const box = $("[data-form-alert]", form.closest("[data-auth-card]") || form);
    if (!box) return;
    box.className = `alert alert-${type}`;
    box.textContent = message;
    box.hidden = false;
  };

  const setBusy = (form, busy, label) => {
    const btn = $('button[type="submit"]', form);
    if (!btn) return;
    if (busy) {
      btn.dataset.label = btn.textContent;
      btn.textContent = label || "Please wait…";
    } else if (btn.dataset.label) {
      btn.textContent = btn.dataset.label;
    }
    btn.disabled = busy;
  };

  const AUTH_OFF_MESSAGE =
    "Accounts are not switched on for this site yet. Your progress is still saved in this browser, so you can start any lab right away.";

  $$("[data-auth-card]").forEach((card) => {
    if (!AUTH_ENABLED) {
      const note = $("[data-auth-disabled-note]", card);
      if (note) note.hidden = false;
    }
  });

  const nextUrl = () => {
    const next = new URLSearchParams(location.search).get("next");
    // Only same-site pages (with an optional query or hash), never other origins.
    return next && /^[a-z0-9-]+\.html(\?[\w=&%.-]*)?(#[\w-]*)?$/i.test(next) ? next : "dashboard.html";
  };
  // Carry ?next= across the "Sign in" / "Create a free account" links on auth pages.
  const nextParam = new URLSearchParams(location.search).get("next");
  if (nextParam && nextUrl() === nextParam) {
    $$('.form-foot a[href="signup.html"], .form-foot a[href="signin.html"]').forEach((a) => {
      a.href = `${a.getAttribute("href")}?next=${encodeURIComponent(nextParam)}`;
    });
  }

  const signInForm = $("[data-signin-form]");
  if (signInForm) {
    signInForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const sb = await getSupabase();
      if (!sb) return formAlert(signInForm, "info", AUTH_OFF_MESSAGE);
      setBusy(signInForm, true, "Signing in…");
      const { error } = await sb.auth.signInWithPassword({
        email: signInForm.email.value.trim(),
        password: signInForm.password.value,
      });
      setBusy(signInForm, false);
      if (error) return formAlert(signInForm, "error", error.message);
      location.href = nextUrl();
    });
  }

  const signUpForm = $("[data-signup-form]");
  if (signUpForm) {
    signUpForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const sb = await getSupabase();
      if (!sb) return formAlert(signUpForm, "info", AUTH_OFF_MESSAGE);
      if (!signUpForm.full_name.value.trim() || !signUpForm.email.value.trim())
        return formAlert(signUpForm, "error", "Please enter your name and email.");
      const terms = $('input[type="checkbox"]', signUpForm);
      if (terms && !terms.checked)
        return formAlert(signUpForm, "error", "Please confirm you will follow each lab's clean-up steps.");
      if (signUpForm.password.value.length < 8)
        return formAlert(signUpForm, "error", "Use a password with at least 8 characters.");
      setBusy(signUpForm, true, "Creating account…");
      const { data, error } = await sb.auth.signUp({
        email: signUpForm.email.value.trim(),
        password: signUpForm.password.value,
        options: {
          data: { full_name: signUpForm.full_name.value.trim() },
          emailRedirectTo: new URL(nextUrl(), location.href).href,
        },
      });
      setBusy(signUpForm, false);
      if (error) return formAlert(signUpForm, "error", error.message);
      if (data.session) {
        location.href = nextUrl();
      } else {
        formAlert(signUpForm, "success", "Check your inbox: we sent a link to confirm your email. Once confirmed, you can sign in.");
        signUpForm.reset();
      }
    });
  }

  $$("[data-oauth]").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const sb = await getSupabase();
      const form = btn.closest("[data-auth-card]")?.querySelector("form");
      if (!sb) return form && formAlert(form, "info", AUTH_OFF_MESSAGE);
      const { error } = await sb.auth.signInWithOAuth({
        provider: btn.dataset.oauth,
        options: { redirectTo: new URL(nextUrl(), location.href).href },
      });
      if (error && form) formAlert(form, "error", error.message);
    })
  );

  const resetForm = $("[data-reset-form]");
  $$("[data-show-reset]").forEach((link) =>
    link.addEventListener("click", (e) => {
      e.preventDefault();
      if (!resetForm || !signInForm) return;
      signInForm.hidden = true;
      resetForm.hidden = false;
      $("[data-auth-title]") && ($("[data-auth-title]").textContent = "Reset your password");
    })
  );
  $$("[data-show-signin]").forEach((link) =>
    link.addEventListener("click", (e) => {
      e.preventDefault();
      if (!resetForm || !signInForm) return;
      resetForm.hidden = true;
      signInForm.hidden = false;
      $("[data-auth-title]") && ($("[data-auth-title]").textContent = "Welcome back");
    })
  );
  if (resetForm) {
    resetForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const sb = await getSupabase();
      if (!sb) return formAlert(resetForm, "info", AUTH_OFF_MESSAGE);
      setBusy(resetForm, true, "Sending…");
      const { error } = await sb.auth.resetPasswordForEmail(resetForm.email.value.trim(), {
        redirectTo: new URL("signin.html", location.href).href,
      });
      setBusy(resetForm, false);
      formAlert(resetForm, error ? "error" : "success", error ? error.message : "If that email has an account, a reset link is on its way.");
    })
  }

  const recoveryForm = $("[data-recovery-form]");
  function showRecoveryForm() {
    if (!recoveryForm) return;
    $$("[data-auth-card] form").forEach((f) => (f.hidden = f !== recoveryForm));
    recoveryForm.hidden = false;
    $("[data-auth-title]") && ($("[data-auth-title]").textContent = "Choose a new password");
  }
  if (recoveryForm) {
    recoveryForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const sb = await getSupabase();
      if (!sb) return;
      if (recoveryForm.password.value.length < 8)
        return formAlert(recoveryForm, "error", "Use a password with at least 8 characters.");
      setBusy(recoveryForm, true, "Saving…");
      const { error } = await sb.auth.updateUser({ password: recoveryForm.password.value });
      setBusy(recoveryForm, false);
      if (error) return formAlert(recoveryForm, "error", error.message);
      location.href = "dashboard.html";
    });
  }

  /* ---------------------------------------------------------------------
     5. Lab catalogue rendering
  --------------------------------------------------------------------- */

  const progressKey = (id) => `upepo-${id}-progress`;

  const labProgress = (id) => {
    const state = readJSON(progressKey(id), {});
    const keys = Object.keys(state);
    const done = keys.filter((k) => state[k]).length;
    const total = keys.length;
    return { done, total, percent: total ? Math.round((done / total) * 100) : 0 };
  };

  const statusLabel = (p) =>
    p.total && p.done === p.total
      ? '<span class="lab-status is-done">● Completed</span>'
      : p.done
      ? `<span class="lab-status is-started">● ${p.percent}% done</span>`
      : '<span class="lab-status">Not started</span>';

  const labCard = (lab) => {
    const p = labProgress(lab.id);
    const track = TRACKS[lab.provider] || {};
    const badge = `${escapeHTML(track.short || lab.provider.toUpperCase())} · Lab ${String(lab.num).padStart(2, "0")}`;
    if (lab.comingSoon || isLocked(lab)) {
      const soon = Boolean(lab.comingSoon);
      const href = soon ? lab.url : `pricing.html?lab=${encodeURIComponent(lab.id)}`;
      return `
      <a class="lab-card is-locked" href="${href}" data-provider="${lab.provider}" data-lab-card="${lab.id}">
        <div class="lab-card-top">
          <span class="lab-badge">${badge}</span>
          <span class="pro-chip">${soon ? `${planNameFor(lab)} · Coming soon` : `🔒 ${planNameFor(lab)}`}</span>
        </div>
        <h3>${escapeHTML(lab.title)}</h3>
        <p>${escapeHTML(lab.summary)}</p>
        <div class="tags">${lab.tags.map((t) => `<span>${escapeHTML(t)}</span>`).join("")}</div>
        <div class="lab-meta">
          <span>${soon ? "In development" : `⏱ ${escapeHTML(lab.time)}`}</span>
          <span>${escapeHTML(lab.level)}</span>
          <span class="text-link">${soon ? "Preview" : "Unlock"}</span>
        </div>
      </a>`;
    }
    return `
      <a class="lab-card" href="${lab.url}" data-provider="${lab.provider}" data-lab-card="${lab.id}">
        <div class="lab-card-top">
          <span class="lab-badge">${badge}</span>
          ${statusLabel(p)}
        </div>
        <h3>${escapeHTML(lab.title)}</h3>
        <p>${escapeHTML(lab.summary)}</p>
        <div class="tags">${lab.tags.map((t) => `<span>${escapeHTML(t)}</span>`).join("")}</div>
        <div class="lab-meta">
          <span>⏱ ${escapeHTML(lab.time)}</span>
          <span>${escapeHTML(lab.level)}</span>
          <span class="text-link">${p.done ? "Continue" : "Start lab"}</span>
        </div>
        ${p.done ? `<div class="mini-progress"><i style="width:${p.percent}%"></i></div>` : ""}
      </a>`;
  };

  const renderGrids = () => {
    $$("[data-lab-grid]").forEach((grid) => {
      const provider = grid.dataset.provider;
      const track = grid.dataset.track;
      const paidOnly = "trackPaid" in grid.dataset;
      const pathway = grid.dataset.pathway;
      const list = LABS.filter(
        (l) =>
          (!provider || l.provider === provider) &&
          (!track || l.track === track) &&
          (!pathway || pathwayOf(l) === pathway) &&
          (!paidOnly || (requiredRank(l) > 0 && !l.comingSoon))
      );
      grid.innerHTML = list.map(labCard).join("");
    });
    $$("[data-lab-featured]").forEach((grid) => {
      grid.innerHTML = grid.dataset.labFeatured
        .split(",")
        .map((id) => labById(id.trim()))
        .filter(Boolean)
        .map(labCard)
        .join("");
    });
    $$("[data-lab-count]").forEach((el) => {
      const p = el.dataset.labCount;
      el.textContent = LABS.filter((l) => !l.comingSoon && (!p || l.provider === p)).length;
    });
    $$("[data-lab-planned]").forEach((el) => {
      const [prov, path] = (el.dataset.labPlanned || "").split(":");
      el.textContent = LABS.filter((l) => (!prov || l.provider === prov) && (!path || pathwayOf(l) === path)).length;
    });
  };
  renderGrids();
  // Once the learner's plan is known, redraw so Pro labs unlock (or lock).
  if ($("[data-lab-grid], [data-lab-featured]")) {
    const before = cachedRank();
    getPlan().then(() => {
      if (cachedRank() !== before) renderGrids();
    });
  }

  // Pricing page: checkout links from config.js, and context when a
  // learner arrives from a locked lab (pricing.html?lab=lab-6).
  const PAY = CFG.payments || {};
  const CONTACT = CFG.contactEmail || "labs@upepo.io";
  const money = (amount, currency) => {
    try {
      return new Intl.NumberFormat(undefined, { style: "currency", currency, maximumFractionDigits: 0 }).format(amount);
    } catch {
      return `${currency} ${amount}`;
    }
  };
  $$("[data-price]").forEach((el) => {
    const amount = (PAY.prices || {})[el.dataset.price];
    if (amount !== undefined) el.firstChild.textContent = `${money(amount, PAY.currency || "USD")} `;
  });

  const payStatus = $("[data-pay-status]");
  const showPayStatus = (type, html) => {
    if (!payStatus) return;
    payStatus.className = `alert alert-${type} pricing-notice`;
    payStatus.innerHTML = html;
    payStatus.hidden = false;
    payStatus.scrollIntoView({ behavior: "smooth", block: "center" });
  };

  let flwScript = null;
  const loadFlutterwave = () => {
    if (!flwScript) {
      flwScript = loadScript("https://checkout.flutterwave.com/v3.js").then(() => {
        if (!window.FlutterwaveCheckout) throw new Error("checkout unavailable");
      });
      flwScript.catch(() => (flwScript = null));
    }
    return flwScript;
  };

  // After paying, the webhook upgrades the plan within seconds: check the
  // profile a few times and report what we find.
  const waitForPlan = async (plan) => {
    for (let i = 0; i < 10; i++) {
      planPromise = null;
      const tier = await getPlan();
      if ((PLAN_RANK[tier] || 0) >= (PLAN_RANK[plan] || 0)) return tier;
      await new Promise((r) => setTimeout(r, 3000));
    }
    return null;
  };

  const startCheckout = async (plan, btn) => {
    const user = await getUser();
    if (!user) {
      location.href = `signin.html?next=${encodeURIComponent(`pricing.html?plan=${plan}`)}`;
      return;
    }
    btn.setAttribute("aria-busy", "true");
    try {
      await loadFlutterwave();
    } catch {
      showPayStatus("error", `Checkout could not load. Check your connection and try again, or email <a href="mailto:${CONTACT}">${CONTACT}</a>.`);
      return;
    } finally {
      btn.removeAttribute("aria-busy");
    }
    window.FlutterwaveCheckout({
      public_key: PAY.flutterwavePublicKey,
      tx_ref: `upepo-${plan}-${user.id}-${Date.now()}`,
      amount: PAY.prices[plan],
      currency: PAY.currency || "USD",
      payment_options: PAY.methods || "card,mpesa",
      customer: { email: user.email, name: displayName(user) },
      meta: { plan, user_id: user.id },
      customizations: {
        title: "Upepo Labs",
        description: `${PATHWAYS[plan].name} plan, 31 days`,
        logo: new URL("assets/brand/upepo-mark.png", location.href).href,
      },
      callback: async (res) => {
        if (res?.status !== "successful" && res?.status !== "completed") {
          showPayStatus("error", "The payment was not completed and you have not been charged. You can try again.");
          return;
        }
        showPayStatus("info", "Payment received. Activating your plan…");
        const tier = await waitForPlan(plan);
        if (tier) {
          showPayStatus("success", `Your ${escapeHTML(PATHWAYS[tier]?.name || tier)} plan is active. <a href="labs.html">Go to your labs →</a>`);
        } else {
          showPayStatus("info", `Payment received. Activation is taking longer than usual: refresh in a minute, or email <a href="mailto:${CONTACT}">${CONTACT}</a> with reference ${escapeHTML(res.tx_ref || "")}.`);
        }
      },
    });
  };

  const INLINE_PAY = Boolean(PAY.flutterwavePublicKey && AUTH_ENABLED);
  $$("[data-checkout]").forEach((btn) => {
    const plan = btn.dataset.checkout;
    const url = (CFG.checkoutUrls || {})[plan];
    if (INLINE_PAY && PATHWAYS[plan] && (PAY.prices || {})[plan]) {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        startCheckout(plan, btn);
      });
    } else if (url) {
      btn.href = url;
    }
  });
  // Back from sign-in with ?plan=: highlight the plan and offer to continue.
  const wantPlan = new URLSearchParams(location.search).get("plan");
  const wantBtn = wantPlan && PATHWAYS[wantPlan] && $(`[data-checkout="${wantPlan}"]`);
  if (wantBtn) {
    document.getElementById(`plan-${wantPlan}`)?.classList.add("is-target");
    if (INLINE_PAY) {
      getUser().then((u) => {
        if (!u) return;
        showPayStatus("info", `Signed in as ${escapeHTML(u.email || "")}. <button class="button button-primary button-sm" type="button" data-resume-checkout>Continue to pay for ${PATHWAYS[wantPlan].name}</button>`);
      });
      payStatus?.addEventListener("click", (e) => {
        if (e.target.closest("[data-resume-checkout]")) startCheckout(wantPlan, wantBtn);
      });
    }
  }

  // Dashboard: current plan, its end date and a renew or upgrade link.
  const planCard = $("[data-plan-card]");
  if (planCard) {
    getPlan().then((tier) => {
      $("[data-plan-name]", planCard).textContent = PATHWAYS[tier]?.name || (tier === "premium" ? "Teams" : "Free");
      const until = $("[data-plan-until]", planCard);
      const action = $("[data-plan-action]", planCard);
      if (tier === "free") return;
      if (planExpires) {
        const days = Math.ceil((planExpires - Date.now()) / 86_400_000);
        until.textContent = `Active until ${planExpires.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}`;
        action.textContent = days <= 7 ? "Renew now" : "Renew or upgrade";
        planCard.classList.toggle("is-ending", days <= 7);
        if (PATHWAYS[tier]) action.href = `pricing.html?plan=${tier}`;
      } else {
        until.textContent = "Active, no end date";
        action.textContent = "Compare plans";
      }
    });
  }
  const pricingLab = $("[data-pricing-lab]");
  const fromLab = labById(new URLSearchParams(location.search).get("lab") || "");
  if (pricingLab && fromLab) {
    const prov = (TRACKS[fromLab.provider] || {}).short || fromLab.provider.toUpperCase();
    pricingLab.textContent = `${prov} Lab ${fromLab.num}, "${fromLab.title}", is included in the ${planNameFor(fromLab)} plan and above. Foundational Labs 1 to 5 of every cloud are free.`;
    const card = document.getElementById(`plan-${pathwayOf(fromLab)}`);
    if (card) card.classList.add("is-target");
    pricingLab.hidden = false;
  }

  // Labs page pathway filter
  const pathwayBar = $("[data-pathway-filter]");
  if (pathwayBar) {
    const applyPathway = (value) => {
      $$("button", pathwayBar).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.value === value)));
      $$("[data-lab-grid]").forEach((g) => (g.dataset.pathway = value));
      renderGrids();
    };
    pathwayBar.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-value]");
      if (btn) applyPathway(btn.dataset.value);
    });
    const fromQuery = new URLSearchParams(location.search).get("pathway");
    if (fromQuery && PATHWAYS[fromQuery]) applyPathway(fromQuery);
  }

  // Labs page filter
  const filterBar = $("[data-lab-filter]");
  if (filterBar) {
    const groups = $$("[data-provider-group]");
    const apply = (value) => {
      $$("button", filterBar).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.value === value)));
      groups.forEach((g) => (g.hidden = value !== "all" && g.dataset.providerGroup !== value));
    };
    filterBar.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-value]");
      if (!btn) return;
      apply(btn.dataset.value);
      history.replaceState(null, "", btn.dataset.value === "all" ? location.pathname : `#${btn.dataset.value}`);
    });
    const initial = location.hash.replace("#", "");
    apply(["aws", "azure", "gcp"].includes(initial) ? initial : "all");
  }

  /* ---- Dashboard ---- */

  const renderDashboard = async () => {
    const dash = $("[data-dashboard]");
    if (!dash) return;

    // Merge any progress saved to the learner's account into this browser.
    const user = await getUser();
    if (user) {
      const sb = await getSupabase();
      const { data } = await sb.from("lab_progress").select("lab_id, block_key, done").eq("user_id", user.id);
      (data || []).forEach((row) => {
        const state = readJSON(progressKey(row.lab_id), {});
        state[row.block_key] = state[row.block_key] || row.done;
        writeJSON(progressKey(row.lab_id), state);
      });
      $$("[data-dash-greeting]").forEach((el) => (el.textContent = `Welcome back, ${displayName(user).split(" ")[0]}`));
      $$("[data-sync-banner]").forEach((el) => (el.hidden = true));
    }

    await getPlan();
    const all = LABS.filter((l) => !l.comingSoon).map((l) => ({ ...l, p: labProgress(l.id) }));
    const completed = all.filter((l) => l.p.total && l.p.done === l.p.total);
    const started = all.filter((l) => l.p.done && l.p.done < l.p.total);
    const blocksDone = all.reduce((s, l) => s + l.p.done, 0);
    const notesCount = LABS.reduce(
      (s, l) => s + Object.values(readJSON(`upepo-${l.id}-notes`, {})).filter((v) => String(v).trim()).length,
      0
    );

    const set = (sel, v) => $$(sel).forEach((el) => (el.textContent = v));
    set("[data-kpi-completed]", `${completed.length}`);
    set("[data-kpi-total]", `of ${all.length} labs`);
    set("[data-kpi-progress]", `${started.length}`);
    set("[data-kpi-blocks]", `${blocksDone}`);
    set("[data-kpi-notes]", `${notesCount}`);

    Object.keys(TRACKS).forEach((prov) => {
      const labs = all.filter((l) => l.provider === prov);
      const done = labs.filter((l) => l.p.total && l.p.done === l.p.total).length;
      const pct = labs.length ? Math.round((labs.reduce((s, l) => s + l.p.percent, 0) / labs.length)) : 0;
      $$(`[data-track-bar="${prov}"]`).forEach((el) => (el.style.width = `${pct}%`));
      set(`[data-track-text="${prov}"]`, `${done} of ${labs.length} labs complete · ${pct}%`);
    });

    // Resume: the most recently touched unfinished lab, else the next unstarted lab.
    const touched = readJSON("upepo-last-lab", null);
    const resume =
      (touched && all.find((l) => l.id === touched && !(l.p.total && l.p.done === l.p.total))) ||
      started[0] ||
      all.find((l) => !l.p.done && !isLocked(l)) ||
      all[0];
    const resumeBox = $("[data-resume]");
    if (resumeBox && resume) {
      resumeBox.innerHTML = labCard(resume);
    }

    const recent = $("[data-in-progress-grid]");
    if (recent) {
      const list = started.length ? started : all.filter((l) => !l.p.done && !isLocked(l)).slice(0, 3);
      recent.innerHTML = list.map(labCard).join("");
    }
  };
  renderDashboard();

  /* ---------------------------------------------------------------------
     6. Lab notebook
  --------------------------------------------------------------------- */

  const labRoot = $("[data-lab-id]") || ($(".lab-detail") && $(".lab-detail"));
  const IS_LAB = Boolean(labRoot);
  const labId = labRoot?.dataset?.labId || (IS_LAB ? "lab-1" : null);
  const labMeta = labId ? labById(labId) : null;
  const provider = document.body.dataset.provider || labMeta?.provider || "aws";
  const providerName = (TRACKS[provider] && TRACKS[provider].short) || provider.toUpperCase();
  const labTitle = ($(".lab-hero-detail h1")?.textContent || document.title).replace(/\s+/g, " ").trim();

  // Pro gate: a Pro lab shows its story as a preview, then a plan card.
  if (IS_LAB && labMeta && !labMeta.comingSoon && requiredRank(labMeta) > 0) {
    const planName = planNameFor(labMeta);
    const TEASERS = ["Real-World Context", "The Scenario", "Scenario"];
    const lock = () => {
      if (labRoot.classList.contains("is-locked")) return;
      $$(":scope > section", labRoot).forEach((sec) => {
        const eyebrow = $(".eyebrow", sec)?.textContent.trim();
        if (TEASERS.includes(eyebrow)) sec.dataset.teaser = "";
      });
      const wall = document.createElement("section");
      wall.className = "paywall";
      wall.setAttribute("aria-labelledby", "paywall-title");
      wall.innerHTML = `
        <p class="eyebrow">${planName} pathway</p>
        <h2 id="paywall-title">Lab ${labMeta.num} is included in the ${planName} plan</h2>
        <p>You've read the story. The full build, with every step, expected output, debug drill, exam-style questions and portfolio export, is included in the ${planName} plan and every plan above it. Foundational Labs 1 to 5 of every cloud stay free.</p>
        <div class="paywall-actions">
          <a class="button button-primary" href="pricing.html?lab=${encodeURIComponent(labId)}">Compare plans</a>
          <a class="button button-secondary" href="signin.html?next=${encodeURIComponent(location.pathname.split("/").pop())}" data-auth-signed-out>Already subscribed? Sign in</a>
        </div>`;
      const anchorSec = $$("[data-teaser]", labRoot).pop() || $(".lab-hero-detail", labRoot);
      anchorSec.insertAdjacentElement("afterend", wall);
      labRoot.classList.add("is-locked");
      document.body.classList.add("has-paywall");
    };
    const unlock = () => {
      labRoot.classList.remove("is-locked");
      document.body.classList.remove("has-paywall");
      $(".paywall", labRoot)?.remove();
    };
    const servedPreview = labRoot.dataset.content === "preview";
    if (servedPreview || cachedRank() < requiredRank(labMeta)) lock();
    getPlan().then(async (tier) => {
      const allowed = (PLAN_RANK[tier] || 0) >= requiredRank(labMeta);
      if (!allowed) return lock();
      if (!servedPreview) return unlock();
      // The server sent the preview (for example, the token cookie had
      // expired). Refresh the token and reload once to get the full lab.
      const guard = `upepo-reloaded-${labId}`;
      if (sessionStorage.getItem(guard)) return lock();
      sessionStorage.setItem(guard, "1");
      const sb = await getSupabase();
      const { data } = (await sb?.auth.refreshSession()) || {};
      syncTokenCookie(data?.session);
      location.reload();
    });
    if (!servedPreview) sessionStorage.removeItem(`upepo-reloaded-${labId}`);
  }

  if (IS_LAB) {
    writeJSON("upepo-last-lab", labId);

    const notesKey = `upepo-${labId}-notes`;
    const notesMetaKey = `upepo-${labId}-notes-meta`;
    const shotsKey = `upepo-${labId}-screenshots`;

    const loadNotes = () => readJSON(notesKey, {});
    const textareas = $$("textarea[data-doc-title]");

    // Every textarea gets a small "saved" indicator.
    textareas.forEach((ta) => {
      if (!ta.placeholder) ta.placeholder = "Write your answer here. It saves automatically.";
      if (!ta.nextElementSibling?.classList?.contains("save-state")) {
        const s = document.createElement("small");
        s.className = "save-state";
        s.setAttribute("aria-live", "polite");
        ta.insertAdjacentElement("afterend", s);
      }
    });
    const markSaved = (ta, text) => {
      const s = ta.nextElementSibling;
      if (s?.classList.contains("save-state")) s.textContent = text;
    };

    const notes = loadNotes();
    textareas.forEach((ta) => {
      ta.value = notes[ta.dataset.docTitle] || "";
    });

    // Remote sync helpers (no-ops when signed out)
    let syncUser = null;
    const pushNote = debounce(async (title, body, ta) => {
      if (!syncUser) return;
      const sb = await getSupabase();
      const { error } = await sb.from("lab_notes").upsert({
        user_id: syncUser.id, lab_id: labId, title, body, updated_at: new Date().toISOString(),
      });
      markSaved(ta, error ? "Saved in this browser (sync failed)" : "Saved and synced to your account");
    }, 900);

    textareas.forEach((ta) => {
      ta.addEventListener("input", () => {
        const all = loadNotes();
        const meta = readJSON(notesMetaKey, {});
        all[ta.dataset.docTitle] = ta.value;
        meta[ta.dataset.docTitle] = Date.now();
        const ok = writeJSON(notesKey, all) && writeJSON(notesMetaKey, meta);
        markSaved(ta, ok ? (syncUser ? "Saving…" : "Saved in this browser") : "Browser storage is full — download your notes");
        pushNote(ta.dataset.docTitle, ta.value, ta);
      });
    });

    /* ---- Progress ---- */
    const boxes = $$("[data-progress]");
    const fill = $(".progress-fill");
    const text = $("#progress-text");

    const saveProgress = () => {
      const state = {};
      boxes.forEach((b) => (state[b.dataset.progress] = b.checked));
      writeJSON(progressKey(labId), state);
      const done = boxes.filter((b) => b.checked).length;
      const pct = boxes.length ? Math.round((done / boxes.length) * 100) : 0;
      if (fill) fill.style.width = `${pct}%`;
      if (text) text.textContent = pct === 100 ? "100% Complete — great work!" : `${pct}% Complete · ${done} of ${boxes.length} blocks`;
    };

    if (boxes.length) {
      const saved = readJSON(progressKey(labId), {});
      boxes.forEach((b) => {
        b.checked = Boolean(saved[b.dataset.progress]);
        b.addEventListener("change", async () => {
          saveProgress();
          if (syncUser) {
            const sb = await getSupabase();
            sb.from("lab_progress").upsert({
              user_id: syncUser.id, lab_id: labId, block_key: b.dataset.progress, done: b.checked,
              updated_at: new Date().toISOString(),
            }).then(() => {});
          }
        });
      });
      saveProgress();
    }

    /* ---- Screenshots ---- */
    const shots = readJSON(shotsKey, {});
    const previewFor = (key) => $(`[data-preview="${CSS.escape(key)}"]`);
    const ensurePreview = (input) => {
      let img = previewFor(input.dataset.screenshot);
      if (!img) {
        img = document.createElement("img");
        img.className = "screenshot-preview";
        img.dataset.preview = input.dataset.screenshot;
        img.alt = "Your screenshot";
        input.insertAdjacentElement("afterend", img);
      }
      return img;
    };

    // Downscale big screenshots so they fit in browser storage.
    const shrink = (file) =>
      new Promise((resolve) => {
        const reader = new FileReader();
        reader.onload = () => {
          const img = new Image();
          img.onload = () => {
            const max = 1400;
            const scale = Math.min(1, max / Math.max(img.width, img.height));
            const c = document.createElement("canvas");
            c.width = Math.round(img.width * scale);
            c.height = Math.round(img.height * scale);
            c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
            resolve(c.toDataURL("image/jpeg", 0.82));
          };
          img.onerror = () => resolve(reader.result);
          img.src = reader.result;
        };
        reader.readAsDataURL(file);
      });

    $$("[data-screenshot]").forEach((input) => {
      const key = input.dataset.screenshot;
      const img = ensurePreview(input);
      if (shots[key]?.image) img.src = shots[key].image;

      input.addEventListener("change", async () => {
        const file = input.files?.[0];
        if (!file) return;
        const dataUrl = await shrink(file);
        img.src = dataUrl;
        shots[key] = { name: file.name, image: dataUrl };
        if (!writeJSON(shotsKey, shots)) {
          delete shots[key].image; // keep the name even if the image doesn't fit
          writeJSON(shotsKey, shots);
        }
        if (syncUser) {
          const sb = await getSupabase();
          const path = `${syncUser.id}/${labId}/${key}`;
          const { error } = await sb.storage.from("screenshots").upload(path, file, { upsert: true, contentType: file.type });
          if (!error) {
            await sb.from("lab_screenshots").upsert({
              user_id: syncUser.id, lab_id: labId, shot_key: key, storage_path: path, file_name: file.name,
              updated_at: new Date().toISOString(),
            });
          }
        }
      });
    });

    /* ---- Pull from account when signed in ---- */
    getUser().then(async (user) => {
      if (!user) return;
      syncUser = user;
      const sb = await getSupabase();

      const [{ data: remoteNotes }, { data: remoteProgress }, { data: remoteShots }] = await Promise.all([
        sb.from("lab_notes").select("title, body, updated_at").eq("lab_id", labId),
        sb.from("lab_progress").select("block_key, done").eq("lab_id", labId),
        sb.from("lab_screenshots").select("shot_key, storage_path, file_name").eq("lab_id", labId),
      ]);

      const local = loadNotes();
      const meta = readJSON(notesMetaKey, {});
      (remoteNotes || []).forEach((row) => {
        const remoteTime = Date.parse(row.updated_at) || 0;
        if (!local[row.title] || remoteTime > (meta[row.title] || 0)) {
          local[row.title] = row.body;
          meta[row.title] = remoteTime;
        }
      });
      writeJSON(notesKey, local);
      writeJSON(notesMetaKey, meta);
      textareas.forEach((ta) => {
        if (document.activeElement !== ta) ta.value = local[ta.dataset.docTitle] || "";
        markSaved(ta, ta.value ? "Synced with your account" : "");
      });

      // Push any notes that only exist locally.
      const remoteTitles = new Set((remoteNotes || []).map((r) => r.title));
      const missing = Object.entries(local).filter(([t, v]) => v && !remoteTitles.has(t));
      if (missing.length) {
        sb.from("lab_notes").upsert(
          missing.map(([title, body]) => ({ user_id: user.id, lab_id: labId, title, body, updated_at: new Date().toISOString() }))
        ).then(() => {});
      }

      (remoteProgress || []).forEach((row) => {
        const b = boxes.find((x) => x.dataset.progress === row.block_key);
        if (b && row.done) b.checked = true;
      });
      if (boxes.length) saveProgress();

      for (const row of remoteShots || []) {
        const img = previewFor(row.shot_key);
        if (img && !img.getAttribute("src")) {
          const { data } = await sb.storage.from("screenshots").createSignedUrl(row.storage_path, 3600);
          if (data?.signedUrl) img.src = data.signedUrl;
        }
      }
    });

    /* -----------------------------------------------------------------
       7. Lab page extras
    ----------------------------------------------------------------- */

    // In-page table of contents
    const toc = $("[data-lab-toc]");
    const sections = $$(".lab-detail-section").filter((s) => $(".section-heading h2", s));
    if (toc && sections.length) {
      const items = sections.map((s) => {
        const h2 = $(".section-heading h2", s);
        const eyebrow = ($(".section-heading .eyebrow", s)?.textContent || "").replace(/\s+/g, " ").trim();
        const title = h2.textContent.replace(/\s+/g, " ").trim();
        if (!s.id) s.id = slugify(`${eyebrow}-${title}`) || `section-${Math.random().toString(36).slice(2, 7)}`;
        const isBlock = /^block\s*\d+/i.test(eyebrow);
        const label = isBlock ? `${eyebrow.match(/^block\s*\d+/i)[0]} · ${title}` : title;
        return { id: s.id, label, isBlock };
      });
      toc.innerHTML = `<h4>On this page</h4><ol>${items
        .map((i) => `<li><a href="#${i.id}" class="${i.isBlock ? "is-block" : ""}">${escapeHTML(i.label)}</a></li>`)
        .join("")}</ol>`;
      const links = new Map(items.map((i) => [i.id, $(`a[href="#${CSS.escape(i.id)}"]`, toc)]));
      const io = new IntersectionObserver(
        (entries) => {
          entries.forEach((en) => {
            if (en.isIntersecting) {
              links.forEach((a) => a.classList.remove("is-active"));
              const a = links.get(en.target.id);
              if (a) {
                a.classList.add("is-active");
                a.scrollIntoView({ block: "nearest" });
              }
            }
          });
        },
        { rootMargin: "-20% 0px -70% 0px" }
      );
      sections.forEach((s) => io.observe(s));
    }

    // Breadcrumbs
    const crumbs = $("[data-breadcrumbs]");
    if (crumbs && labMeta) {
      const t = TRACKS[labMeta.provider] || {};
      crumbs.innerHTML = `<a href="index.html">Home</a><span aria-hidden="true">/</span><a href="${t.page || "labs.html"}">${escapeHTML(
        t.short || ""
      )} labs</a><span aria-hidden="true">/</span><span>Lab ${labMeta.num}</span>`;
    }

    // Previous / next lab
    const pager = $("[data-lab-pager]");
    if (pager && labMeta) {
      const same = LABS.filter((l) => l.provider === labMeta.provider);
      const i = same.findIndex((l) => l.id === labId);
      const prev = same[i - 1];
      const next = same[i + 1];
      const trackPage = (TRACKS[labMeta.provider] || {}).page || "labs.html";
      pager.innerHTML =
        (prev
          ? `<a href="${prev.url}"><small>← Previous lab</small>${escapeHTML(prev.title)}</a>`
          : `<a href="${trackPage}"><small>← Back to</small>${escapeHTML(providerName)} learning path</a>`) +
        (next
          ? `<a href="${next.url}"><small>Next lab →</small>${escapeHTML(next.title)}</a>`
          : `<a href="dashboard.html"><small>Track complete →</small>Go to your dashboard</a>`);
    }
  }

  // Copy buttons for code blocks (any page)
  const copyText = async (text, btn) => {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    const old = btn.textContent;
    btn.textContent = "Copied";
    setTimeout(() => (btn.textContent = old), 1400);
  };

  $$(".copy-btn[data-copy-target]").forEach((btn) =>
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.copyTarget);
      if (target) copyText(target.textContent, btn);
    })
  );

  $$(".lab-detail pre").forEach((pre) => {
    if (pre.closest(".architecture-card") || pre.closest(".code-card") || $(".copy-btn", pre)) return;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy-btn";
    btn.textContent = "Copy";
    btn.addEventListener("click", () => {
      const clone = pre.cloneNode(true);
      $$(".copy-btn", clone).forEach((b) => b.remove());
      copyText(clone.textContent.replace(/^\n+|\s+$/g, ""), btn);
    });
    pre.appendChild(btn);
  });

  /* ---- Exports ---- */

  if (IS_LAB) {
    const collect = () => {
      const notes = readJSON(`upepo-${labId}-notes`, {});
      const shots = readJSON(`upepo-${labId}-screenshots`, {});
      const progress = readJSON(progressKey(labId), {});
      // Keep notes in the order they appear on the page.
      const ordered = $$("textarea[data-doc-title]")
        .map((ta) => ta.dataset.docTitle)
        .filter((t, i, arr) => arr.indexOf(t) === i)
        .map((t) => [t, notes[t] || ""]);
      return { ordered, shots, progress };
    };

    const download = (content, type, filename) => {
      const blob = new Blob([content], { type });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    };

    $$("[data-download-readme]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const { ordered, shots, progress } = collect();
        const steps = $$("[data-progress]").map((b) => {
          const label = b.parentElement.textContent.replace(/\s+/g, " ").trim();
          return `- [${progress[b.dataset.progress] ? "x" : " "}] ${label}`;
        });
        let md = `# ${labTitle}\n\n`;
        md += `> ${providerName} hands-on lab from [Upepo Labs](${location.origin}${location.pathname}) — *the breath between theory and mastery.*\n\n`;
        if (labMeta) md += `**Services:** ${labMeta.tags.join(" · ")}  \n**Level:** ${labMeta.level}  \n**Time:** ${labMeta.time}\n\n`;
        if (labMeta) md += `## The scenario\n\n${labMeta.summary}\n\n`;
        if (steps.length) md += `## Progress\n\n${steps.join("\n")}\n\n`;
        md += `## My notes and decisions\n\n`;
        ordered.forEach(([title, value]) => {
          md += `### ${title}\n\n${value.trim() || "_Not answered yet._"}\n\n`;
        });
        const shotNames = Object.entries(shots).map(([k, v]) => `- ${k}: \`${v.name}\``);
        if (shotNames.length) md += `## Screenshots\n\nAdd these images to a \`screenshots/\` folder in your repo:\n\n${shotNames.join("\n")}\n\n`;
        md += `---\n\nGenerated by Upepo Labs on ${new Date().toLocaleDateString()}.\n`;
        download(md, "text/markdown;charset=utf-8", `${labId}-README.md`);
      })
    );

    // Branded portfolio report: a cover page, the executive brief, every
    // written answer, evidence screenshots with captions and the quiz score.
    // Opens in a new tab and starts the print dialog ("Save as PDF").
    const NAME_KEY = "upepo-report-name";
    const reportName = () => {
      const signedIn = $("[data-user-name]")?.textContent?.trim();
      let saved = "";
      try {
        saved = localStorage.getItem(NAME_KEY) || "";
      } catch {
        /* ignore */
      }
      if (signedIn && signedIn !== "Learner") return signedIn;
      const typed = window.prompt("Name to print on your report (leave empty to skip):", saved);
      if (typed === null) return saved;
      try {
        localStorage.setItem(NAME_KEY, typed.trim());
      } catch {
        /* ignore */
      }
      return typed.trim();
    };

    const quizSummary = () => {
      const qs = $$(".quiz-q");
      if (!qs.length) return null;
      const saved = readJSON(`upepo-${labId}-quiz`, {});
      const rows = qs.map((q, i) => {
        const stem = $(".quiz-stem", q).cloneNode(true);
        $$(".quiz-num", stem).forEach((n) => n.remove());
        const picked = saved[i] || "";
        return { n: i + 1, stem: stem.textContent.trim(), picked, answer: q.dataset.answer, ok: picked === q.dataset.answer };
      });
      return { rows, answered: rows.filter((r) => r.picked).length, right: rows.filter((r) => r.ok).length };
    };

    const shotCaption = (key) => {
      const input = $(`[data-screenshot="${CSS.escape(key)}"]`);
      const label = input?.closest(".upload-card")?.querySelector("span")?.textContent || key;
      return label.replace(/^[^\p{L}\p{N}]+/u, "").replace(/^Screenshot\s*\d*\s*(\([^)]*\))?\s*:\s*/i, "").trim();
    };

    $$("[data-download-pdf]").forEach((btn) =>
      btn.addEventListener("click", () => {
        const w = window.open("", "_blank");
        if (!w) {
          alert("Please allow pop-ups for this site to create your PDF report.");
          return;
        }
        const name = reportName();
        const { ordered, shots, progress } = collect();
        const blocks = $$("[data-progress]");
        const done = blocks.filter((b) => progress[b.dataset.progress]).length;
        const total = blocks.length;
        const quiz = quizSummary();
        const brief = ordered.find(([t]) => t === "Executive Brief");
        const answers = ordered.filter(([t]) => t !== "Executive Brief");
        const answeredCount = ordered.filter(([, v]) => v.trim()).length;
        const images = Object.entries(shots).filter(([, v]) => v.image);
        const track = TRACKS[provider] || {};
        const accent = { aws: "#ff9900", azure: "#0a84ff", gcp: "#34a853" }[provider] || "#2f80ff";
        const base = new URL(".", location.href).href;
        const scenario = labMeta?.summary || "";
        const date = new Date().toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });
        const para = (v) =>
          escapeHTML(v.trim())
            .split(/\n{2,}/)
            .map((p) => `<p>${p.replace(/\n/g, "<br>")}</p>`)
            .join("");

        w.document.write(`<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>${escapeHTML(labTitle)} | Upepo Labs report</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap">
<style>
  @page { size: A4; margin: 16mm 16mm 18mm; }
  @page :first { margin: 0; }
  * { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  :root { --navy:#0a1628; --blue:#2f80ff; --cyan:#3dd3f5; --ink:#0b1628; --muted:#52617b; --line:#dde5f0; --soft:#f3f7fd; --accent:${accent}; }
  body { margin:0; font-family:Inter,system-ui,sans-serif; color:var(--ink); font-size:10.5pt; line-height:1.6; background:#e9eef6; }
  .sheet { background:#fff; max-width:210mm; margin:0 auto; }
  h1,h2,h3,.display { font-family:"Plus Jakarta Sans",Inter,sans-serif; }
  .hint { max-width:210mm; margin:16px auto; background:#eef4ff; border:1px solid #c9dafc; padding:10px 14px; border-radius:8px; font-size:13px; }
  .cover { position:relative; height:297mm; padding:22mm 20mm; color:#fff; overflow:hidden; page-break-after:always;
    background: radial-gradient(70% 55% at 85% 8%, rgba(61,211,245,.35), transparent 70%), radial-gradient(60% 50% at 0% 100%, rgba(47,128,255,.35), transparent 70%), linear-gradient(160deg,#0a1628 0%,#0d2148 60%,#0a1628 100%); }
  .cover::after { content:""; position:absolute; inset:auto -20% -30% auto; width:140mm; height:140mm; border-radius:50%; border:1px solid rgba(255,255,255,.08); box-shadow:0 0 0 18mm rgba(255,255,255,.025), 0 0 0 36mm rgba(255,255,255,.02); }
  .brand { display:flex; align-items:center; gap:12px; }
  .brand img { width:46px; height:46px; }
  .brand b { font-family:"Plus Jakarta Sans",sans-serif; font-size:20pt; letter-spacing:-.01em; }
  .brand b span { background:linear-gradient(135deg,#3dd3f5,#2f80ff); -webkit-background-clip:text; background-clip:text; color:transparent; }
  .kicker { margin-top:52mm; display:inline-block; padding:5px 12px; border-radius:999px; font-size:9pt; font-weight:700; letter-spacing:.08em; text-transform:uppercase; background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.18); }
  .kicker i { display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--accent); margin-right:8px; }
  .cover h1 { font-size:34pt; line-height:1.1; margin:8mm 0 5mm; letter-spacing:-.02em; max-width:160mm; }
  .cover .scenario { font-size:12.5pt; color:#c8d6ee; max-width:150mm; }
  .who { margin-top:14mm; font-size:11pt; color:#c8d6ee; }
  .who b { display:block; color:#fff; font-size:16pt; font-family:"Plus Jakarta Sans",sans-serif; }
  .stats { position:absolute; left:20mm; right:20mm; bottom:34mm; display:grid; grid-template-columns:repeat(4,1fr); gap:5mm; z-index:1; }
  .stat { padding:5mm; border-radius:4mm; background:rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.14); }
  .stat b { display:block; font-family:"Plus Jakarta Sans",sans-serif; font-size:20pt; color:#fff; }
  .stat span { font-size:8.5pt; color:#a9bad6; text-transform:uppercase; letter-spacing:.06em; }
  .cover-foot { position:absolute; left:20mm; right:20mm; bottom:14mm; display:flex; justify-content:space-between; font-size:8.5pt; color:#8fa3c4; z-index:1; }
  .bar { height:3px; background:linear-gradient(90deg,var(--cyan),var(--blue),var(--accent)); }
  .page { padding:14mm 18mm 10mm; }
  .run { display:flex; justify-content:space-between; align-items:center; font-size:8.5pt; color:var(--muted); padding-bottom:4mm; border-bottom:1px solid var(--line); margin-bottom:8mm; }
  .run img { width:18px; height:18px; vertical-align:middle; margin-right:6px; }
  h2 { font-size:15pt; margin:10mm 0 3mm; color:var(--navy); display:flex; align-items:center; gap:10px; page-break-after:avoid; }
  h2::before { content:""; width:5px; height:20px; border-radius:3px; background:linear-gradient(var(--cyan),var(--blue)); }
  .meta-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:4mm; }
  .meta-grid div { padding:4mm; border:1px solid var(--line); border-radius:3mm; background:var(--soft); }
  .meta-grid small { display:block; font-size:8pt; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
  .meta-grid strong { font-size:10.5pt; }
  .tags span { display:inline-block; margin:0 6px 6px 0; padding:2px 10px; border-radius:999px; background:#e8f1ff; color:#1858c4; font-size:8.5pt; font-weight:600; }
  .brief { padding:6mm 7mm; border-radius:4mm; background:linear-gradient(135deg,#f0f6ff,#eafaff); border:1px solid #cfe1fb; page-break-inside:avoid; }
  .brief p:first-child { margin-top:0; } .brief p:last-child { margin-bottom:0; }
  .qa { margin:0 0 5mm; padding:0 0 5mm; border-bottom:1px dashed var(--line); page-break-inside:avoid; }
  .qa h3 { font-size:10.5pt; margin:0 0 2mm; color:#1858c4; }
  .qa p { margin:0 0 2mm; }
  .empty { color:#9aa6b8; font-style:italic; }
  table { width:100%; border-collapse:collapse; font-size:9.5pt; }
  th { text-align:left; background:var(--navy); color:#fff; padding:2.5mm 3mm; font-weight:600; }
  td { padding:2.5mm 3mm; border-bottom:1px solid var(--line); vertical-align:top; }
  td.c { text-align:center; white-space:nowrap; font-weight:700; }
  .ok { color:#0f9d6b; } .no { color:#d64545; } .skip { color:#9aa6b8; }
  .gallery { display:grid; grid-template-columns:1fr 1fr; gap:6mm; }
  figure { margin:0; page-break-inside:avoid; border:1px solid var(--line); border-radius:3mm; overflow:hidden; background:var(--soft); }
  figure img { display:block; width:100%; max-height:85mm; object-fit:contain; background:#fff; }
  figcaption { padding:2.5mm 3.5mm; font-size:8.5pt; color:var(--muted); border-top:1px solid var(--line); }
  figcaption b { color:var(--ink); }
  .end { margin-top:12mm; padding:6mm 7mm; border-radius:4mm; background:var(--navy); color:#c8d6ee; display:flex; align-items:center; gap:12px; page-break-inside:avoid; }
  .end img { width:34px; height:34px; } .end b { color:#fff; }
  @media screen { .sheet { margin:16px auto 40px; box-shadow:0 20px 50px -20px rgba(10,22,40,.4); } }
  @media print { .hint { display:none; } body { background:#fff; } }
</style></head><body>
<p class="hint">Your report is ready. In the print dialog choose <b>Save as PDF</b> as the destination, and turn on <b>Background graphics</b> if your browser shows that option.</p>
<div class="sheet">
<section class="cover">
  <div class="brand"><img src="${base}assets/brand/upepo-mark.png" alt=""><b>Upepo <span>Labs</span></b></div>
  <div class="kicker"><i></i>${escapeHTML(track.name || providerName)} · Lab ${escapeHTML(String(labMeta?.num ?? ""))} portfolio report</div>
  <h1>${escapeHTML(labTitle.replace(/^(AWS |Azure |GCP )?Lab \d+:\s*/i, ""))}</h1>
  <p class="scenario">${escapeHTML(scenario)}</p>
  <div class="who">${name ? `Completed by<b>${escapeHTML(name)}</b>` : ""}${escapeHTML(date)}</div>
  <div class="stats">
    <div class="stat"><b>${done}/${total || "–"}</b><span>Blocks complete</span></div>
    <div class="stat"><b>${answeredCount}/${ordered.length}</b><span>Questions answered</span></div>
    <div class="stat"><b>${images.length}</b><span>Evidence screenshots</span></div>
    <div class="stat"><b>${quiz ? `${quiz.right}/${quiz.rows.length}` : "–"}</b><span>Exam practice</span></div>
  </div>
  <div class="cover-foot"><span>upepo-labs · the breath between theory and mastery</span><span>${escapeHTML(track.cert || "")}</span></div>
</section>
<div class="bar"></div>
<section class="page">
  <div class="run"><span><img src="${base}assets/brand/upepo-mark.png" alt="">Upepo Labs · ${escapeHTML(providerName)} Lab ${escapeHTML(String(labMeta?.num ?? ""))}</span><span>${escapeHTML(name || "")}</span></div>
  <h2>Engagement overview</h2>
  <div class="meta-grid">
    <div><small>Cloud</small><strong>${escapeHTML(track.name || providerName)}</strong></div>
    <div><small>Level · time</small><strong>${escapeHTML(labMeta?.level || "")} · ${escapeHTML(labMeta?.time || "")}</strong></div>
    <div><small>Certification focus</small><strong>${escapeHTML(track.cert || "")}</strong></div>
  </div>
  ${labMeta?.tags?.length ? `<p class="tags" style="margin-top:4mm">${labMeta.tags.map((t) => `<span>${escapeHTML(t)}</span>`).join("")}</p>` : ""}
  ${brief ? `<h2>Executive brief</h2><div class="brief">${brief[1].trim() ? para(brief[1]) : '<p class="empty">Not written yet.</p>'}</div>` : ""}
  <h2>Decisions and reflections</h2>
  ${answers.map(([t, v]) => `<div class="qa"><h3>${escapeHTML(t)}</h3>${v.trim() ? para(v) : '<p class="empty">Not answered yet.</p>'}</div>`).join("")}
  ${quiz ? `<h2>Exam practice</h2>
  <table><thead><tr><th style="width:8%">#</th><th>Scenario question</th><th style="width:12%">Chosen</th><th style="width:12%">Correct</th></tr></thead><tbody>
  ${quiz.rows.map((r) => `<tr><td>Q${r.n}</td><td>${escapeHTML(r.stem)}</td><td class="c ${r.picked ? (r.ok ? "ok" : "no") : "skip"}">${r.picked || "–"}</td><td class="c">${r.answer}</td></tr>`).join("")}
  </tbody></table>` : ""}
  ${images.length ? `<h2>Evidence</h2><div class="gallery">${images.map(([k, v], i) => `<figure><img src="${v.image}" alt=""><figcaption><b>Figure ${i + 1}.</b> ${escapeHTML(shotCaption(k))}</figcaption></figure>`).join("")}</div>` : ""}
  <div class="end"><img src="${base}assets/brand/upepo-mark.png" alt=""><div><b>Built hands-on with Upepo Labs.</b><br>Every block in this report was completed in the learner's own ${escapeHTML(providerName)} account. ${escapeHTML(location.href.split("#")[0])}</div></div>
</section>
</div>
<script>window.onload=function(){(document.fonts?document.fonts.ready:Promise.resolve()).then(function(){setTimeout(function(){window.print()},400)})}<\/script>
</body></html>`);
        w.document.close();
      })
    );
  }

  /* ---------------------------------------------------------------------
     7b. Exam practice quizzes
     Each .quiz-q carries data-answer; picking an option reveals the
     explanation. Results are kept in localStorage per lab.
  --------------------------------------------------------------------- */

  $$("[data-quiz]").forEach((quiz) => {
    const key = `upepo-${quiz.dataset.quiz}-quiz`;
    const questions = $$(".quiz-q", quiz);
    const scoreEl = $("[data-quiz-score]", quiz);
    const saved = readJSON(key, {});

    const updateScore = () => {
      const answered = questions.filter((q) => q.dataset.picked);
      const right = answered.filter((q) => q.dataset.picked === q.dataset.answer).length;
      if (!scoreEl) return;
      scoreEl.textContent =
        answered.length < questions.length
          ? `${answered.length} of ${questions.length} answered · ${right} correct so far`
          : `Score: ${right} / ${questions.length}. ${right === questions.length ? "Exam ready on this topic." : "Re-read the explanations, then try again."}`;
    };

    const save = (state) => {
      try {
        localStorage.setItem(key, JSON.stringify(state));
      } catch {
        /* storage full or blocked */
      }
    };

    const pick = (q, letter, persist) => {
      if (q.dataset.picked) return;
      q.dataset.picked = letter;
      $$(".quiz-option", q).forEach((btn) => {
        const opt = btn.dataset.option;
        btn.disabled = true;
        if (opt === q.dataset.answer) btn.classList.add("is-correct");
        else if (opt === letter) btn.classList.add("is-wrong");
        if (opt === letter) btn.setAttribute("aria-pressed", "true");
      });
      q.classList.add(letter === q.dataset.answer ? "is-right" : "is-missed");
      const explain = $(".quiz-explain", q);
      if (explain) explain.hidden = false;
      if (persist) {
        const state = readJSON(key, {});
        state[questions.indexOf(q)] = letter;
        save(state);
      }
      updateScore();
    };

    questions.forEach((q, i) => {
      $$(".quiz-option", q).forEach((btn) => btn.addEventListener("click", () => pick(q, btn.dataset.option, true)));
      if (saved[i]) pick(q, saved[i], false);
    });

    const reset = $("[data-quiz-reset]", quiz);
    if (reset)
      reset.addEventListener("click", () => {
        save({});
        questions.forEach((q) => {
          delete q.dataset.picked;
          q.classList.remove("is-right", "is-missed");
          $$(".quiz-option", q).forEach((btn) => {
            btn.disabled = false;
            btn.classList.remove("is-correct", "is-wrong");
            btn.removeAttribute("aria-pressed");
          });
          const explain = $(".quiz-explain", q);
          if (explain) explain.hidden = true;
        });
        updateScore();
      });
    updateScore();
  });

  /* ---------------------------------------------------------------------
     8. Reveal on scroll
  --------------------------------------------------------------------- */

  const reveals = $$(".reveal");
  if (reveals.length && "IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) =>
        entries.forEach((en) => {
          if (en.isIntersecting) {
            en.target.classList.add("is-visible");
            io.unobserve(en.target);
          }
        }),
      { threshold: 0.12 }
    );
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("is-visible"));
  }

  /* ---------------------------------------------------------------------
     Feedback, waitlist, teams enquiries, community link, analytics
  --------------------------------------------------------------------- */

  // Saves a row with the anon key (RLS allows insert only). Resolves to
  // "ok", "duplicate", or "offline" when Supabase is not configured.
  const insertRow = async (table, row) => {
    const sb = await getSupabase();
    if (!sb) return "offline";
    const { error } = await sb.from(table).insert(row);
    if (!error) return "ok";
    if (error.code === "23505") return "duplicate";
    throw error;
  };
  const mailto = (subject, body) =>
    `mailto:${CONTACT}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;

  // Lab pages: "Last reviewed" chip and a "This step didn't work" report
  // under every build block.
  if (labRoot && labMeta) {
    const meta = $(".lab-detail-meta", labRoot);
    if (meta && labMeta.reviewed) {
      const [y, m] = labMeta.reviewed.split("-").map(Number);
      const label = new Date(y, m - 1, 1).toLocaleDateString(undefined, { month: "long", year: "numeric" });
      const chip = document.createElement("span");
      chip.className = "reviewed-chip";
      chip.title = "When these steps were last checked against the provider's console and documentation";
      chip.textContent = `🗓 Last reviewed ${label}`;
      meta.appendChild(chip);
    }

    $$(".lab-detail-section", labRoot).forEach((section) => {
      const eyebrow = $(".section-heading .eyebrow", section);
      const block = eyebrow && /^Block \d+/.exec(eyebrow.textContent.trim());
      if (!block) return;
      const title = $(".section-heading h2", section)?.textContent.trim() || "";
      const wrap = document.createElement("div");
      wrap.className = "step-report";
      wrap.innerHTML = `
        <button class="step-report-toggle" type="button" aria-expanded="false">This step didn't work</button>
        <form hidden novalidate>
          <label class="sr-only" for="sr-${block[0].replace(" ", "")}">What happened?</label>
          <textarea id="sr-${block[0].replace(" ", "")}" name="message" maxlength="2000" required placeholder="Which step, and what did you see? Paste the error message if there was one."></textarea>
          <input name="contact" type="email" maxlength="200" placeholder="Email, if you'd like a reply (optional)" autocomplete="email">
          <div class="row"><button class="button button-secondary button-sm" type="submit">Send report</button><span class="msg" role="status"></span></div>
        </form>`;
      section.appendChild(wrap);
      const toggle = $(".step-report-toggle", wrap);
      const form = $("form", wrap);
      const msg = $(".msg", wrap);
      toggle.addEventListener("click", () => {
        form.hidden = !form.hidden;
        toggle.setAttribute("aria-expanded", String(!form.hidden));
        if (!form.hidden) form.message.focus();
      });
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const message = form.message.value.trim();
        if (message.length < 5) {
          msg.textContent = "Please describe what happened.";
          return;
        }
        const where = `${labMeta.id} · ${block[0]}: ${title}`;
        const user = await getUser();
        const row = {
          user_id: user?.id || null,
          lab_id: labMeta.id,
          block: `${block[0]}: ${title}`.slice(0, 200),
          message: message.slice(0, 2000),
          contact: form.contact.value.trim().slice(0, 200) || user?.email || null,
          page_url: location.href.split("#")[0].slice(0, 500),
        };
        try {
          const res = await insertRow("lab_feedback", row);
          if (res === "offline") {
            location.href = mailto(`Lab step report: ${where}`, `${message}\n\n${location.href}`);
            msg.textContent = "Opening your email app…";
            return;
          }
          form.reset();
          msg.textContent = "Thank you. We review every report and fix the step.";
        } catch {
          msg.innerHTML = `Could not send. <a href="${mailto(`Lab step report: ${where}`, `${message}\n\n${location.href}`)}">Email it instead</a>.`;
        }
      });
    });
  }

  // notify.html: waitlist for upcoming areas.
  const notifyForm = $("[data-notify-form]");
  if (notifyForm) {
    const topic = new URLSearchParams(location.search).get("topic");
    const option = topic && $(`option[value="${CSS.escape(topic)}"]`, notifyForm);
    if (option) {
      notifyForm.topic.value = topic;
      const label = $("[data-notify-topic]");
      if (label && topic !== "other") label.textContent = `${option.textContent} labs`;
    }
    notifyForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = notifyForm.email.value.trim().toLowerCase();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return formAlert(notifyForm, "error", "Please enter a valid email address.");
      const chosen = notifyForm.topic.value;
      const name = notifyForm.topic.selectedOptions[0].textContent;
      try {
        const res = await insertRow("waitlist", { email, topic: chosen });
        if (res === "offline") {
          location.href = mailto(`Notify me: ${name}`, `Please email ${email} when ${name} labs launch.`);
          return;
        }
        notifyForm.reset();
        formAlert(notifyForm, "success", res === "duplicate"
          ? `You're already on the list for ${name}. We'll be in touch.`
          : `Done. We'll email you when ${name} labs launch.`);
      } catch {
        formAlert(notifyForm, "error", `Something went wrong. Email ${CONTACT} and we'll add you.`);
      }
    });
  }

  // teams.html: enquiry opens the learner's email app, and is also kept
  // on the waitlist (topic "teams") when Supabase is configured.
  const teamsForm = $("[data-teams-form]");
  if (teamsForm) {
    teamsForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const f = teamsForm;
      const email = f.email.value.trim();
      if (!f.name.value.trim() || !f.org.value.trim() || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email))
        return formAlert(f, "error", "Please add your name, a valid email and your organisation.");
      insertRow("waitlist", { email: email.toLowerCase(), topic: "teams" }).catch(() => {});
      const body = [
        `Name: ${f.name.value.trim()}`,
        `Organisation: ${f.org.value.trim()}`,
        `Email: ${email}`,
        `Learners: ${f.size.value}`,
        `Preparing for: ${f.goal.value.trim() || "-"}`,
      ].join("\n");
      location.href = mailto(`Upepo Labs Teams: ${f.org.value.trim()}`, body);
      formAlert(f, "success", `Your email app should open with the details filled in. If it doesn't, write to ${CONTACT}.`);
    });
  }

  // Community link in the footer, shown only when configured.
  if (CFG.communityUrl) {
    $$("[data-community-link]").forEach((a) => {
      a.href = CFG.communityUrl;
      a.rel = "noopener";
      a.hidden = false;
    });
  }

  // Cloudflare Web Analytics: cookieless, loaded only when a token is set.
  if (CFG.cloudflareAnalyticsToken && /^https?:$/.test(location.protocol)) {
    const beacon = document.createElement("script");
    beacon.defer = true;
    beacon.src = "https://static.cloudflareinsights.com/beacon.min.js";
    beacon.dataset.cfBeacon = JSON.stringify({ token: CFG.cloudflareAnalyticsToken });
    document.head.appendChild(beacon);
  }

  // Footer year
  $$("[data-year]").forEach((el) => (el.textContent = new Date().getFullYear()));
})();
