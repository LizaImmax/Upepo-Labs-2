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

  const loadScript = (src, integrity) =>
    new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = src;
      s.async = true;
      if (integrity) {
        s.integrity = integrity; // the browser refuses a file that has been changed
        s.crossOrigin = "anonymous";
      }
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
      (/^(aws|azure|gcp|pathways|labs|notify|categories)$/.test(page) || /^([a-z]+-)?lab-\d+$/.test(page) ? "labs" : page);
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
  const SUPABASE_JS = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/dist/umd/supabase.js";
  const SUPABASE_JS_SRI = "sha384-52qrr4g2otI6DO3GY9aVkrMvpcIQmZsUFXzMF3SqV/x7cWDxfdXmNBaNj1lio1MV";

  const getSupabase = () => {
    if (!AUTH_ENABLED) return Promise.resolve(null);
    if (!supabasePromise) {
      // Pinned to one version with an integrity hash. To upgrade: change the
      // version, then set SUPABASE_JS_SRI to the new file's sha384 (DEPLOY.md).
      supabasePromise = loadScript(SUPABASE_JS, SUPABASE_JS_SRI)
        .then(() => window.supabase.createClient(CFG.supabaseUrl, CFG.supabaseAnonKey))
        .catch((err) => {
          console.warn("[Upepo] Supabase unavailable:", err);
          return null;
        });
    }
    return supabasePromise;
  };

  // True when this browser may hold a session: a saved Supabase session, or a
  // sign-in link / OAuth return in the address. When false, nothing needs the
  // Supabase library (about 57 KB) just to learn that nobody is signed in,
  // which matters on mobile data.
  const mayBeSignedIn = () => {
    try {
      if (Object.keys(localStorage).some((k) => /^sb-.+-auth-token/.test(k))) return true;
    } catch { return true; }
    return /(access_token|refresh_token|[?&]code=|type=recovery|error_description)/.test(location.search + location.hash);
  };

  // Public, read-only database functions (ratings, showcase) without the
  // library: one small request.
  const publicRpc = async (name, args = {}) => {
    if (!AUTH_ENABLED) return { data: null, error: new Error("accounts are off") };
    try {
      const res = await fetch(`${CFG.supabaseUrl.replace(/\/$/, "")}/rest/v1/rpc/${name}`, {
        method: "POST",
        headers: { apikey: CFG.supabaseAnonKey, Authorization: `Bearer ${CFG.supabaseAnonKey}`, "Content-Type": "application/json" },
        body: JSON.stringify(args),
      });
      return res.ok ? { data: await res.json(), error: null } : { data: null, error: new Error(`HTTP ${res.status}`) };
    } catch (error) {
      return { data: null, error };
    }
  };

  const getUser = async () => {
    if (!mayBeSignedIn()) return null;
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
      try { localStorage.removeItem("upepo-github"); } catch {}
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

  if (AUTH_ENABLED && !mayBeSignedIn()) {
    syncTokenCookie(null);
    renderAuthState(null);
  } else if (AUTH_ENABLED) {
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
  // A lab with an explicit `free` flag (the category labs) uses it;
  // otherwise Foundational Labs 1-5 of every cloud are free.
  const requiredRank = (lab) =>
    lab.free === true ? 0
    : lab.free === false ? PATHWAYS[pathwayOf(lab)].rank
    : pathwayOf(lab) === "foundational" && lab.num <= 5 ? 0 : PATHWAYS[pathwayOf(lab)].rank;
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

  // A lab is complete only when every block is marked done AND every
  // Check My Work check for it has passed.
  const checkIdsFor = (id) => (window.UPEPO_CHECK_IDS || {})[id] || [];
  const labProgress = (id) => {
    const state = readJSON(progressKey(id), {});
    const keys = Object.keys(state);
    const done = keys.filter((k) => state[k]).length;
    const total = keys.length;
    const results = readJSON(`upepo-${id}-checks`, {});
    const required = checkIdsFor(id);
    const checksPassed = required.filter((c) => results[c]?.passed).length;
    const units = total + required.length;
    const complete = Boolean(total) && done === total && checksPassed === required.length;
    return {
      done, total, checksPassed, checksTotal: required.length, complete,
      blocksDone: Boolean(total) && done === total,
      percent: units && (done || checksPassed) ? Math.round(((done + checksPassed) / units) * 100) : 0,
    };
  };

  const statusLabel = (p) =>
    p.complete
      ? '<span class="lab-status is-done">● Completed</span>'
      : p.blocksDone
      ? `<span class="lab-status is-started">● ${p.checksPassed} of ${p.checksTotal} checks passed</span>`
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

  // Home page and category page: one card per category with its labs.
  const renderCategories = () => {
    $$("[data-category-grid]").forEach((grid) => {
      grid.innerHTML = Object.entries(TRACKS)
        .filter(([, t]) => t.category)
        .map(([key, t]) => {
          const labs = LABS.filter((l) => l.provider === key && !l.comingSoon).sort((a, b) => a.num - b.num);
          return `<article class="category-card" data-provider="${escapeHTML(key)}">
            <h3><a href="${escapeHTML(t.page)}">${escapeHTML(t.name)}</a></h3>
            <p>${escapeHTML(t.blurb)}</p>
            <ul class="category-labs">${labs
              .map((l) => `<li><a href="${escapeHTML(l.url)}"><span class="cat-chip ${requiredRank(l) ? "is-paid" : "is-free"}">${requiredRank(l) ? `${escapeHTML(planNameFor(l))} plan` : "Free"}</span><span>${escapeHTML(l.title)}</span></a></li>`)
              .join("")}</ul>
            <p class="category-tools">🧰 ${escapeHTML(t.tools)}</p>
          </article>`;
        })
        .join("");
    });
    $$("[data-category-meta]").forEach((el) => {
      const t = TRACKS[el.dataset.categoryMeta] || {};
      el.innerHTML = `<span>🎓 ${escapeHTML(t.cert || "")}</span><span>🧰 ${escapeHTML(t.tools || "")}</span>`;
    });
  };
  renderCategories();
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
  const CONTACT = CFG.contactEmail || "upepoecosystem@gmail.com";
  const money = (amount, currency) => {
    try {
      return new Intl.NumberFormat(undefined, { style: "currency", currency, maximumFractionDigits: 0 }).format(amount);
    } catch {
      return `${currency} ${amount}`;
    }
  };
  // Monthly (31 days) or yearly (365 days for the price of 10 months).
  const YEARLY_MONTHS = 10;
  let billing = new URLSearchParams(location.search).get("period") === "yearly" ? "yearly" : "monthly";
  const priceFor = (plan, period = billing) => (PAY.prices || {})[plan] * (period === "yearly" ? YEARLY_MONTHS : 1);
  const renderPrices = () => {
    $$("[data-price]").forEach((el) => {
      if ((PAY.prices || {})[el.dataset.price] === undefined) return;
      el.firstChild.textContent = `${money(priceFor(el.dataset.price), PAY.currency || "USD")} `;
      const label = $("[data-period-label]", el);
      if (label) label.textContent = billing === "yearly" ? "/ year" : "/ 31 days";
    });
    $$("[data-billing]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.billing === billing)));
  };
  $$("[data-billing]").forEach((b) =>
    b.addEventListener("click", () => {
      billing = b.dataset.billing;
      renderPrices();
    })
  );
  renderPrices();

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
      location.href = `signin.html?next=${encodeURIComponent(`pricing.html?plan=${plan}&period=${billing}`)}`;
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
      tx_ref: `upepo-${plan}-${billing === "yearly" ? "yearly-" : ""}${user.id}-${Date.now()}`,
      amount: priceFor(plan),
      currency: PAY.currency || "USD",
      payment_options: PAY.methods || "card,mpesa",
      customer: { email: user.email, name: displayName(user) },
      meta: { plan, period: billing, user_id: user.id },
      customizations: {
        title: "Upepo Labs",
        description: `${PATHWAYS[plan].name} plan, ${billing === "yearly" ? "365 days" : "31 days"}`,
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
        showPayStatus("info", `Signed in as ${escapeHTML(u.email || "")}. <button class="button button-primary button-sm" type="button" data-resume-checkout>Continue to pay for ${PATHWAYS[wantPlan].name} (${billing})</button>`);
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
    pricingLab.textContent = `${prov} Lab ${fromLab.num}, "${fromLab.title}", is included in the ${planNameFor(fromLab)} plan and above. Foundational Labs 1 to 5 of every cloud, and the first lab in every category, are free.`;
    const card = document.getElementById(`plan-${pathwayOf(fromLab)}`);
    if (card) card.classList.add("is-target");
    pricingLab.hidden = false;
  }

  // Labs page pathway filter
  const pathwayBar = $("[data-pathway-filter]");
  if (pathwayBar) {
    const applyPathway = (value) => {
      $$("button", pathwayBar).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.value === value)));
      $$("[data-lab-grid]:not([data-any-pathway])").forEach((g) => (g.dataset.pathway = value));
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
    apply(["aws", "azure", "gcp", "categories"].includes(initial) ? initial : "all");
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
      const { data: checkRows } = await sb.from("lab_checks").select("lab_id, check_id, passed, mode, checked_at").eq("user_id", user.id);
      (checkRows || []).forEach((row) => {
        const key = `upepo-${row.lab_id}-checks`;
        const all = readJSON(key, {});
        all[row.check_id] = { ...(all[row.check_id] || {}), passed: row.passed, mode: row.mode, at: row.checked_at, server: true };
        writeJSON(key, all);
      });
      $$("[data-dash-greeting]").forEach((el) => (el.textContent = `Welcome back, ${displayName(user).split(" ")[0]}`));
      $$("[data-sync-banner]").forEach((el) => (el.hidden = true));
    }

    await getPlan();
    const all = LABS.filter((l) => !l.comingSoon).map((l) => ({ ...l, p: labProgress(l.id) }));
    const completed = all.filter((l) => l.p.complete);
    const started = all.filter((l) => (l.p.done || l.p.checksPassed) && !l.p.complete);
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
      const done = labs.filter((l) => l.p.complete).length;
      const pct = labs.length ? Math.round((labs.reduce((s, l) => s + l.p.percent, 0) / labs.length)) : 0;
      $$(`[data-track-bar="${prov}"]`).forEach((el) => (el.style.width = `${pct}%`));
      set(`[data-track-text="${prov}"]`, `${done} of ${labs.length} labs complete · ${pct}%`);
    });

    // Resume: the most recently touched unfinished lab, else the next unstarted lab.
    const touched = readJSON("upepo-last-lab", null);
    const resume =
      (touched && all.find((l) => l.id === touched && !l.p.complete)) ||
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

  // Resolves once notes, progress and screenshots have been pulled from
  // the learner's account (immediately when signed out).
  let accountSync = Promise.resolve();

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
      labRoot.dispatchEvent(new Event("upepo:progress"));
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
          // Upload the downscaled JPEG, not the original: smaller on mobile data,
          // and the bucket only accepts images up to 2 MB.
          if (!/^data:image\/jpeg;base64,/.test(dataUrl)) return; // not an image we could read
          const blob = await (await fetch(dataUrl)).blob();
          const { error } = await sb.storage.from("screenshots").upload(path, blob, { upsert: true, contentType: "image/jpeg" });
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
    accountSync = getUser().then(async (user) => {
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
    }).catch(() => {});

    /* -----------------------------------------------------------------
       7. Lab page extras
    ----------------------------------------------------------------- */

    // Lab tracker: a thin progress line under the header, a "Mark block
    // complete" button at the end of every block, and a small floating
    // pill that shows where you are and opens a jump list. The checkboxes
    // in the (hidden) progress card stay the single source of progress.
    const allSections = $$(".lab-detail-section", labRoot).filter((s) => $(".section-heading h2", s));
    const blockNum = (sec) => {
      const m = /^Block\s*(\d+)/i.exec(($(".section-heading .eyebrow", sec)?.textContent || "").trim());
      return m ? Number(m[1]) : null;
    };
    const boxFor = (n) =>
      boxes.find((b) => Number((b.dataset.progress.match(/\d+/) || [])[0]) === n) ||
      boxes.find((b) => new RegExp(`Block\\s*${n}\\b`).test(b.parentElement?.textContent || ""));
    const entries = allSections.map((sec) => {
      const title = $(".section-heading h2", sec).textContent.replace(/\s+/g, " ").trim();
      const eyebrow = ($(".section-heading .eyebrow", sec)?.textContent || "").replace(/\s+/g, " ").trim();
      if (!sec.id) sec.id = slugify(`${eyebrow}-${title}`) || `section-${Math.random().toString(36).slice(2, 7)}`;
      const n = blockNum(sec);
      return { sec, id: sec.id, title, eyebrow, n, box: n ? boxFor(n) : null };
    });
    const blockEntries = entries.filter((e) => e.n && e.box);

    if (blockEntries.length) {
      document.body.classList.add("has-lab-tracker");

      // Thin progress line along the bottom edge of the sticky header.
      const line = document.createElement("div");
      line.className = "lab-progress-line";
      line.innerHTML = "<i></i>";
      $(".site-header")?.appendChild(line);

      // "Mark Block N complete" at the end of each block.
      blockEntries.forEach((e) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "block-done";
        btn.dataset.block = e.n;
        e.sec.appendChild(btn);
        e.btn = btn;
        btn.addEventListener("click", () => {
          e.box.checked = !e.box.checked;
          e.box.dispatchEvent(new Event("change"));
        });
      });

      const tracker = document.createElement("div");
      tracker.className = "lab-tracker";
      tracker.innerHTML = `
        <div class="lab-tracker-panel" id="lab-tracker-panel" hidden>
          <div class="lab-tracker-head"><b>Lab tracker</b><span data-tracker-count></span></div>
          <ol class="lab-tracker-list">${entries
            .map(
              (e) => `<li class="${e.n ? "is-block" : ""}"><a href="#${e.id}" data-id="${e.id}">${
                e.n ? `<span class="tick" aria-hidden="true"></span><small>Block ${e.n}</small>` : ""
              }<span>${escapeHTML(e.title)}</span></a></li>`
            )
            .join("")}</ol>
        </div>
        <div class="lab-dock-row">
        <button class="lab-tracker-pill" type="button" aria-expanded="false" aria-controls="lab-tracker-panel">
          <svg class="ring" viewBox="0 0 36 36" aria-hidden="true"><circle cx="18" cy="18" r="15.5"/><circle class="ring-fill" cx="18" cy="18" r="15.5"/></svg>
          <span class="pill-text"><b data-tracker-where>Getting started</b><small data-tracker-done></small></span>
        </button>
        </div>`;
      document.body.appendChild(tracker);
      const pill = $(".lab-tracker-pill", tracker);
      const panel = $(".lab-tracker-panel", tracker);
      const ringFill = $(".ring-fill", tracker);
      const CIRC = 2 * Math.PI * 15.5;
      ringFill.style.strokeDasharray = `${CIRC}`;

      const setOpen = (open) => {
        panel.hidden = !open;
        pill.setAttribute("aria-expanded", String(open));
        if (open) $("a.is-current", panel)?.scrollIntoView({ block: "nearest" });
      };
      pill.addEventListener("click", () => {
        if (panel.hidden) tracker.dispatchEvent(new Event("upepo:dock-open"));
        setOpen(panel.hidden);
      });
      tracker.addEventListener("upepo:mentor-open", () => setOpen(false));
      panel.addEventListener("click", (ev) => {
        if (ev.target.closest("a")) setOpen(false);
      });
      document.addEventListener("click", (ev) => {
        if (!panel.hidden && !tracker.contains(ev.target)) setOpen(false);
      });
      document.addEventListener("keydown", (ev) => {
        if (ev.key === "Escape" && !panel.hidden) {
          setOpen(false);
          pill.focus();
        }
      });

      let current = null;
      const render = () => {
        const done = blockEntries.filter((e) => e.box.checked).length;
        const total = blockEntries.length;
        const pct = Math.round((done / total) * 100);
        $("i", line).style.width = `${pct}%`;
        ringFill.style.strokeDashoffset = `${CIRC * (1 - done / total)}`;
        // Complete means every block done and every Check My Work check passed.
        const checkIds = checkIdsFor(labId);
        const results = readJSON(`upepo-${labId}-checks`, {});
        const passed = checkIds.filter((c) => results[c]?.passed).length;
        const complete = done === total && passed === checkIds.length;
        tracker.classList.toggle("is-complete", complete);
        $("[data-tracker-done]", tracker).textContent = complete
          ? "Lab complete 🎉"
          : done === total
          ? `Blocks done · ${passed} of ${checkIds.length} checks passed`
          : `${done} of ${total} blocks done${checkIds.length ? ` · ${passed}/${checkIds.length} checks` : ""}`;
        $("[data-tracker-count]", tracker).textContent = `${pct}%`;
        blockEntries.forEach((e) => {
          e.btn.setAttribute("aria-pressed", String(e.box.checked));
          e.btn.textContent = e.box.checked ? `✓ Block ${e.n} complete` : `Mark Block ${e.n} complete`;
          $(`a[data-id="${CSS.escape(e.id)}"]`, panel)?.classList.toggle("is-done", e.box.checked);
        });
        const where = current?.n ? `Block ${current.n} of ${total}` : current ? current.title : "Getting started";
        $("[data-tracker-where]", tracker).textContent = where;
      };
      boxes.forEach((b) => b.addEventListener("change", render));
      // Progress pulled from the account later re-renders too.
      labRoot.addEventListener("upepo:progress", render);

      const io = new IntersectionObserver(
        (items) => {
          items.forEach((it) => {
            if (!it.isIntersecting) return;
            current = entries.find((e) => e.sec === it.target) || current;
            $$("a.is-current", panel).forEach((a) => a.classList.remove("is-current"));
            $(`a[data-id="${CSS.escape(current.id)}"]`, panel)?.classList.add("is-current");
            render();
          });
        },
        { rootMargin: "-25% 0px -65% 0px" }
      );
      entries.forEach((e) => io.observe(e.sec));
      render();
    }

    // Check My Work: a few checks per lab. Paste checks are judged in the
    // browser right away and, when signed in, saved by the verify-lab
    // function. Live checks are fetched by the server only.
    const CHECKS_KEY = `upepo-${labId}-checks`;
    const SHELL = { aws: "AWS CloudShell", azure: "Azure Cloud Shell", gcp: "Google Cloud Shell" }[provider] || "your cloud shell";
    const renderChecks = () => {
      const list = (window.UPEPO_CHECKS || {})[labId];
      const engine = window.UpepoCheckEngine;
      if (!list || !engine || $(".check-work", labRoot)) return;
      const stored = readJSON(CHECKS_KEY, {});
      const save = (c, passed, extra = {}) => {
        const all = readJSON(CHECKS_KEY, {});
        all[c.id] = { ...(all[c.id] || {}), passed, title: c.title, block: c.n, mode: c.mode, at: new Date().toISOString(), ...extra };
        writeJSON(CHECKS_KEY, all);
        labRoot.dispatchEvent(new Event("upepo:progress"));
      };
      list.forEach((c) => {
        const sec = entries.find((e) => e.n === c.block)?.sec;
        if (!sec) return;
        c.n = c.block;
        const box = document.createElement("section");
        box.className = "check-work";
        box.dataset.check = c.id;
        const fieldId = `check-${c.id}-${labId}`;
        const live = c.mode === "live";
        box.innerHTML = `
          <div class="check-work-head">
            <span class="check-work-kicker">${live ? "Check my work · live" : "Check my work"}</span>
            <span class="check-status" data-check-status>Not checked yet</span>
          </div>
          <h3>${escapeHTML(c.title)}</h3>
          ${live
            ? `<label for="${fieldId}">${escapeHTML(c.prompt)}</label>
               <input id="${fieldId}" type="url" inputmode="url" autocomplete="off" spellcheck="false" placeholder="https://">
               <p class="check-note">Our server opens this address once to confirm it works. You need to be signed in.</p>`
            : `<p class="check-note">Run this in ${SHELL}, then paste everything it prints.</p>
               <pre class="check-cmd"><code>${escapeHTML(c.command)}</code><button type="button" class="copy-btn">Copy</button></pre>
               <label for="${fieldId}">Output</label>
               <textarea id="${fieldId}" rows="4" spellcheck="false" autocomplete="off" placeholder="Paste the output here"></textarea>`}
          <div class="check-actions">
            <button type="button" class="button button-primary button-sm" data-check-run>Check</button>
            <span class="check-saved" data-check-saved></span>
          </div>
          <ul class="check-results" data-check-results aria-live="polite"></ul>`;
        const anchorEl = $$(".success-card", sec).pop();
        if (anchorEl) anchorEl.after(box);
        else sec.insertBefore(box, $(".block-done", sec));

        const field = $(`#${CSS.escape(fieldId)}`, box);
        const status = $("[data-check-status]", box);
        const results = $("[data-check-results]", box);
        const saved = $("[data-check-saved]", box);
        const setStatus = (state, text) => {
          box.dataset.state = state;
          status.textContent = text;
        };
        const show = (verdict) => {
          const bad = verdict.results.filter((r) => !r.ok);
          results.innerHTML = bad.length
            ? bad.map((r) => `<li class="bad">✗ <span>${escapeHTML(r.hint)}</span></li>`).join("") +
              (verdict.results.length > bad.length
                ? `<li class="ok">✓ <span>${verdict.results.length - bad.length} of ${verdict.results.length} items look right.</span></li>`
                : "")
            : `<li class="ok">✓ <span>Everything checks out.</span></li>`;
        };
        const prev = stored[c.id];
        if (prev) setStatus(prev.passed ? "pass" : "fail", prev.passed ? (prev.server ? "Passed · saved" : "Passed") : "Not passing yet");

        $(".copy-btn", box)?.addEventListener("click", (ev) => copyText(c.command, ev.currentTarget));

        $("[data-check-run]", box).addEventListener("click", async (ev) => {
          const btn = ev.currentTarget;
          const value = field.value;
          saved.textContent = "";
          if (!live) {
            const verdict = engine.evaluatePaste(c, value);
            show(verdict);
            setStatus(verdict.passed ? "pass" : "fail", verdict.passed ? "Passed" : "Not passing yet");
            save(c, verdict.passed, { server: false });
          } else {
            const target = engine.validateLiveUrl(c, value);
            if (!target.ok) {
              results.innerHTML = `<li class="bad">✗ <span>${escapeHTML(target.error)}</span></li>`;
              setStatus("fail", "Not checked");
              return;
            }
          }
          const user = await getUser();
          if (!user) {
            saved.innerHTML = live
              ? `<a href="signin.html?next=${encodeURIComponent(location.pathname.replace(/^\//, "") + location.hash)}">Sign in</a> to run live checks.`
              : `Checked on this device. <a href="signin.html?next=${encodeURIComponent(location.pathname.replace(/^\//, ""))}">Sign in</a> to save it to your portfolio.`;
            return;
          }
          btn.disabled = true;
          saved.textContent = live ? "Opening your URL from our server…" : "Saving…";
          try {
            const sb = await getSupabase();
            const { data, error } = await sb.functions.invoke("verify-lab", {
              body: { lab_id: labId, check_id: c.id, evidence: value },
            });
            if (error) {
              let msg = "Could not save the check right now.";
              try { msg = (await error.context.json()).error || msg; } catch {}
              saved.textContent = msg;
              if (live) setStatus("fail", "Not checked");
              return;
            }
            show(data);
            setStatus(data.passed ? "pass" : "fail", data.passed ? "Passed · saved" : "Not passing yet");
            save(c, data.passed, { server: true });
            saved.innerHTML = data.verified
              ? `Every check in this lab has passed. <a href="dashboard.html#portfolio">Lab verified: see your portfolio</a>.`
              : data.passed ? "Saved to your account." : "Saved. Fix the items above and check again.";
            if (data.certificate?.isNew) {
              saved.innerHTML += ` <strong>You've verified all ten labs: <a href="certificate.html?id=${encodeURIComponent(data.certificate.id)}">see your Upepo Labs Foundational certificate</a>.</strong>`;
            }
            if (data.verified) labRoot.dispatchEvent(new Event("upepo:verified"));
          } catch {
            saved.textContent = "Could not reach the checker. Try again in a moment.";
          } finally {
            btn.disabled = false;
          }
        });
      });

      // Results saved on another device.
      getUser().then(async (user) => {
        const sb = user && (await getSupabase());
        if (!sb) return;
        const { data } = await sb.from("lab_checks").select("check_id, passed, mode, checked_at").eq("lab_id", labId);
        if (!data?.length) return;
        const all = readJSON(CHECKS_KEY, {});
        data.forEach((row) => {
          const c = list.find((x) => x.id === row.check_id);
          if (!c) return;
          all[c.id] = { passed: row.passed, title: c.title, block: c.block, mode: c.mode, at: row.checked_at, server: true };
          const box = $(`.check-work[data-check="${CSS.escape(c.id)}"]`, labRoot);
          if (box) {
            box.dataset.state = row.passed ? "pass" : "fail";
            $("[data-check-status]", box).textContent = row.passed ? "Passed · saved" : "Not passing yet";
          }
        });
        writeJSON(CHECKS_KEY, all);
        labRoot.dispatchEvent(new Event("upepo:progress"));
      }).catch(() => {});
    };
    if (!document.body.classList.contains("has-paywall")) {
      const base = new URL(".", $('script[src$="script.js"]')?.src || location.href).href;
      Promise.all([
        window.UPEPO_CHECKS ? null : loadScript(`${base}checks-data.js`),
        window.UpepoCheckEngine ? null : loadScript(`${base}check-engine.js`),
      ]).then(renderChecks).catch(() => {});
    }

    // AI lab mentor: a chat panel in the lab dock. It sends the question,
    // the block the learner is on and that block's text to the lab-mentor
    // function. Hints, not answers to the learner's own checkpoint work.
    const MENTOR_KEY = `upepo-${labId}-mentor`;
    const mentorDock = $(".lab-tracker");
    if (mentorDock && labMeta) {
      const row = $(".lab-dock-row", mentorDock);
      const fab = document.createElement("button");
      fab.type = "button";
      fab.className = "mentor-fab";
      fab.setAttribute("aria-expanded", "false");
      fab.setAttribute("aria-controls", "mentor-panel");
      fab.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/></svg><span>Dira AI</span>`;
      row.prepend(fab);

      const mp = document.createElement("div");
      mp.className = "mentor-panel";
      mp.id = "mentor-panel";
      mp.hidden = true;
      mp.setAttribute("role", "dialog");
      mp.setAttribute("aria-label", "Dira AI, your lab guide");
      mp.innerHTML = `
        <div class="mentor-head"><b>Dira AI</b><small class="mentor-tag">Your lab guide</small><span data-mentor-left></span><button type="button" class="mentor-close" aria-label="Close the mentor">×</button></div>
        <p class="mentor-about">Asking about <b data-mentor-about>this lab</b></p>
        <div class="mentor-log" data-mentor-log aria-live="polite"></div>
        <form class="mentor-form">
          <label class="sr-only" for="mentor-q">Your question</label>
          <textarea id="mentor-q" rows="2" maxlength="1500" placeholder="Ask about this step, an error you're seeing, or a concept"></textarea>
          <button type="submit" class="button button-primary button-sm">Ask</button>
        </form>
        <p class="mentor-foot">Dira AI gives hints, not your checkpoint answers. AI can be wrong, so check what it says against the lab. Never paste keys or passwords.</p>`;
      mentorDock.insertBefore(mp, row);

      const log = $("[data-mentor-log]", mp);
      const about = $("[data-mentor-about]", mp);
      const left = $("[data-mentor-left]", mp);
      const form = $(".mentor-form", mp);
      const q = $("#mentor-q", mp);
      let history = [];
      try { history = JSON.parse(sessionStorage.getItem(MENTOR_KEY) || "[]"); } catch {}
      let target = null;

      // Small, safe markdown: code blocks, inline code, bold, bullets.
      const md = (text) => {
        const parts = String(text).split(/```[a-z]*\n?/);
        return parts
          .map((part, i) => {
            if (i % 2) return `<pre><code>${escapeHTML(part.replace(/\n$/, ""))}</code></pre>`;
            return escapeHTML(part)
              .replace(/`([^`\n]+)`/g, "<code>$1</code>")
              .replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>")
              .split(/\n{2,}/)
              .map((para) => {
                const lines = para.split("\n").filter((l) => l.trim());
                if (lines.length && lines.every((l) => /^\s*([-*]|\d+\.)\s+/.test(l))) {
                  return `<ul>${lines.map((l) => `<li>${l.replace(/^\s*([-*]|\d+\.)\s+/, "")}</li>`).join("")}</ul>`;
                }
                return lines.length ? `<p>${lines.join("<br>")}</p>` : "";
              })
              .join("");
          })
          .join("");
      };
      const bubble = (role, html) => {
        const div = document.createElement("div");
        div.className = `mentor-msg mentor-${role}`;
        div.innerHTML = html;
        log.appendChild(div);
        log.scrollTop = log.scrollHeight;
        return div;
      };
      const drawHistory = () => {
        log.innerHTML = "";
        if (!history.length) {
          bubble("assistant", `<p>Habari! I'm Dira, your lab guide. Stuck on a step or seeing an error? Tell me what you ran and what happened, and I'll help you work out why.</p>`);
        }
        history.forEach((t) => bubble(t.role, t.role === "user" ? `<p>${escapeHTML(t.content)}</p>` : md(t.content)));
      };

      const sectionNow = () => {
        if (target) return target;
        const y = window.innerHeight * 0.4;
        let best = entries[0];
        entries.forEach((e) => {
          if (e.sec.getBoundingClientRect().top < y) best = e;
        });
        return best;
      };
      const sectionText = (sec) => {
        const c = sec.cloneNode(true);
        $$(".check-work, textarea, input, button, .copy-btn, .block-done, .block-ask, .step-report, img, svg, script, .evidence-section", c).forEach((n) => n.remove());
        $$("p, h2, h3, h4, li, pre, tr, .eyebrow", c).forEach((n) => n.append("\n"));
        return c.textContent.replace(/[ \t]+/g, " ").replace(/\n\s*\n+/g, "\n").trim().slice(0, 6000);
      };

      const setMentor = (open) => {
        mp.hidden = !open;
        fab.setAttribute("aria-expanded", String(open));
        if (open) {
          mentorDock.dispatchEvent(new Event("upepo:mentor-open"));
          const e = sectionNow();
          about.textContent = e ? (e.n ? `Block ${e.n}: ${e.title}` : e.title) : "this lab";
          drawHistory();
          getUser().then((user) => {
            if (!user) {
              bubble("assistant", AUTH_ENABLED
                ? `<p><a href="signin.html?next=${encodeURIComponent(location.pathname.replace(/^\//, ""))}">Sign in</a> or <a href="signup.html">create a free account</a> to ask Dira AI.</p>`
                : `<p>Dira AI is not available on this copy of the site yet.</p>`);
              form.hidden = true;
            } else {
              form.hidden = false;
              q.focus();
            }
          });
        } else {
          target = null;
        }
      };
      fab.addEventListener("click", () => setMentor(mp.hidden));
      $(".mentor-close", mp).addEventListener("click", () => { setMentor(false); fab.focus(); });
      mentorDock.addEventListener("upepo:dock-open", () => setMentor(false));
      document.addEventListener("keydown", (ev) => {
        if (ev.key === "Escape" && !mp.hidden) { setMentor(false); fab.focus(); }
      });
      document.addEventListener("click", (ev) => {
        if (!mp.hidden && !mentorDock.contains(ev.target) && !ev.target.closest(".block-ask")) setMentor(false);
      });

      // "Ask the mentor" at the end of each block.
      blockEntries.forEach((e) => {
        const ask = document.createElement("button");
        ask.type = "button";
        ask.className = "block-ask";
        ask.textContent = "Ask Dira AI about this block";
        (e.btn || e.sec.lastElementChild).after(ask);
        ask.addEventListener("click", () => {
          target = e;
          setMentor(true);
        });
      });

      q.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); form.requestSubmit(); }
      });
      form.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const question = q.value.trim();
        if (!question) return;
        const e = sectionNow();
        const send = form.querySelector("button");
        bubble("user", `<p>${escapeHTML(question)}</p>`);
        const wait = bubble("assistant", `<p class="mentor-typing">Thinking…</p>`);
        q.value = "";
        send.disabled = true;
        try {
          const sb = await getSupabase();
          const { data, error } = await sb.functions.invoke("lab-mentor", {
            body: {
              lab_id: labId,
              block: e ? (e.n ? `Block ${e.n}: ${e.title}` : e.title) : "",
              context: e ? sectionText(e.sec) : "",
              question,
              history: history.slice(-6),
            },
          });
          if (error) {
            let msg = "Dira AI could not answer just now. Try again.";
            try { msg = (await error.context.json()).error || msg; } catch {}
            wait.innerHTML = `<p class="mentor-error">${escapeHTML(msg)}</p>`;
            return;
          }
          wait.innerHTML = md(data.reply);
          history.push({ role: "user", content: question }, { role: "assistant", content: data.reply });
          history = history.slice(-20);
          try { sessionStorage.setItem(MENTOR_KEY, JSON.stringify(history)); } catch {}
          if (typeof data.remaining === "number") left.textContent = `${data.remaining} left today`;
        } catch {
          wait.innerHTML = `<p class="mentor-error">Could not reach Dira AI. Check your connection.</p>`;
        } finally {
          send.disabled = false;
          log.scrollTop = log.scrollHeight;
        }
      });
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

  /* ---- Verified portfolio, badges and certificates ---- */

  const certTitle = (B, c) => `${(B.CLOUDS[c.provider] || {}).name || c.provider} ${c.level === "foundational" ? "Foundational" : c.level} Pathway`;
  const certList = (B, certs) =>
    (certs || [])
      .map(
        (c) => `<a class="cert-chip prov-${escapeHTML(c.provider)}" href="certificate.html?id=${encodeURIComponent(c.id)}">
          <img src="assets/brand/upepo-mark.png" alt="" width="28" height="28">
          <span><b>${escapeHTML(certTitle(B, c))}</b><small>Upepo Labs certificate · ${escapeHTML(new Date(c.issued_at).toLocaleDateString(undefined, { month: "short", year: "numeric" }))}</small></span>
        </a>`
      )
      .join("");

  const loadBadges = () =>
    window.UpepoBadges
      ? Promise.resolve(window.UpepoBadges)
      : loadScript(new URL("badges.js", $('script[src$="script.js"]')?.src || location.href).href).then(() => window.UpepoBadges);
  const portfolioUrl = (handle) => new URL(`portfolio.html?u=${encodeURIComponent(handle)}`, location.href).href;

  const pcCard = $("[data-portfolio-card]");
  if (pcCard) {
    (async () => {
      const B = await loadBadges();
      const user = await getUser();
      const badgesEl = $("[data-pc-badges]", pcCard);
      const summary = $("[data-pc-summary]", pcCard);
      const form = $("[data-pc-form]", pcCard);
      if (!user) {
        badgesEl.innerHTML = B.compute([]).milestones.slice(0, 4).map((m) => B.milestoneSVG(m, 48)).join("");
        return;
      }
      $("[data-pc-signin]", pcCard).hidden = true;
      form.hidden = false;
      const sb = await getSupabase();
      const [{ data: rows }, { data: prof }] = await Promise.all([
        sb.from("lab_verifications").select("lab_id, method, verified_at"),
        sb.from("profiles").select("handle, portfolio_public, showcase").eq("id", user.id).maybeSingle(),
      ]);
      const { data: certs } = await sb.from("certificates").select("id, provider, level, issued_at");
      if (certs?.length) {
        const list = document.createElement("div");
        list.className = "cert-list";
        list.innerHTML = certList(B, certs);
        badgesEl.before(list);
      }
      const r = B.compute(rows || []);
      summary.textContent = r.verified.length
        ? `${r.verified.length} verified lab${r.verified.length === 1 ? "" : "s"} · ${r.earned.length} milestone${r.earned.length === 1 ? "" : "s"} earned.`
        : summary.textContent;
      badgesEl.innerHTML =
        r.verified.map((v) => `<a href="${escapeHTML(v.lab.id)}.html" title="${escapeHTML(v.lab.title)}">${B.labSVG(v.lab, v.method, 64)}</a>`).join("") +
        r.milestones.map((m) => `<span title="${escapeHTML(m.name)}: ${escapeHTML(m.desc)}">${B.milestoneSVG(m, 48)}</span>`).join("");

      const handle = form.elements.handle;
      const pub = form.elements.public;
      const show = form.elements.showcase;
      const msg = $("[data-pc-msg]", pcCard);
      const copy = $("[data-pc-copy]", pcCard);
      $("[data-pc-prefix]", pcCard).textContent = portfolioUrl("").replace(/^https?:\/\//, "");
      const fallback = (user.email || "").split("@")[0].toLowerCase().replace(/[^a-z0-9-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 30);
      handle.value = prof?.handle || (fallback.length >= 3 ? fallback : "");
      pub.checked = Boolean(prof?.portfolio_public);
      show.checked = Boolean(prof?.showcase);
      // The showcase lists public portfolios only.
      show.addEventListener("change", () => { if (show.checked) pub.checked = true; });
      pub.addEventListener("change", () => { if (!pub.checked) show.checked = false; });
      const showLink = (h, isPublic) => {
        copy.hidden = !(h && isPublic);
        $("[data-pc-view]", pcCard).href = h ? `portfolio.html?u=${encodeURIComponent(h)}` : "portfolio.html";
      };
      showLink(prof?.handle, prof?.portfolio_public);
      copy.addEventListener("click", () => copyText(portfolioUrl(handle.value), copy));
      form.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const h = handle.value.trim().toLowerCase();
        if (!/^[a-z0-9][a-z0-9-]{1,28}[a-z0-9]$/.test(h)) {
          msg.textContent = "Use 3 to 30 lowercase letters, numbers or hyphens, not starting or ending with a hyphen.";
          return;
        }
        msg.textContent = "Saving…";
        const { error } = await sb.from("profiles").update({ handle: h, portfolio_public: pub.checked, showcase: pub.checked && show.checked }).eq("id", user.id);
        if (error) {
          msg.textContent = error.code === "23505" ? "That address is taken. Try another." : "Could not save. Try again.";
          return;
        }
        handle.value = h;
        msg.textContent = !pub.checked ? "Saved. Your portfolio is private."
          : show.checked ? "Saved. Your portfolio is public and listed on the showcase."
          : "Saved. Your portfolio is public.";
        showLink(h, pub.checked);
      });
    })().catch(() => {});
  }

  const pfRoot = $("[data-portfolio]");
  if (pfRoot) {
    (async () => {
      const B = await loadBadges();
      const want = (new URLSearchParams(location.search).get("u") || "").trim().toLowerCase();
      const alertEl = $("[data-pf-alert]");
      const say = (html) => { alertEl.innerHTML = html; alertEl.hidden = false; };
      const nameEl = $("[data-pf-name]");
      const sb = await getSupabase();
      const user = await getUser();
      let data = null;
      let own = false;
      if (sb && want) {
        const res = await sb.rpc("get_portfolio", { p_handle: want });
        data = res.data;
      }
      if (!data && user && sb) {
        const { data: prof } = await sb.from("profiles").select("handle, full_name, portfolio_public, created_at").eq("id", user.id).maybeSingle();
        if (!want || (prof?.handle && prof.handle.toLowerCase() === want)) {
          const [{ data: rows }, { data: certs }] = await Promise.all([
            sb.from("lab_verifications").select("lab_id, method, verified_at"),
            sb.from("certificates").select("id, provider, level, issued_at"),
          ]);
          data = { handle: prof?.handle, name: prof?.full_name || displayName(user), member_since: prof?.created_at, labs: rows || [], certificates: certs || [] };
          own = true;
          if (!prof?.portfolio_public || !prof?.handle) {
            say(`This is a private preview of your portfolio. <a href="dashboard.html#portfolio">Choose an address and make it public</a> to share it.`);
          }
        }
      } else if (data && user) {
        const { data: prof } = await sb.from("profiles").select("handle").eq("id", user.id).maybeSingle();
        own = Boolean(prof?.handle && prof.handle.toLowerCase() === want);
      }
      if (!data) {
        nameEl.textContent = want ? "Portfolio not found" : "Verified cloud portfolio";
        $("[data-pf-sub]").textContent = want
          ? "This portfolio does not exist or its owner has not made it public."
          : "Upepo learners share verified hands-on cloud labs here.";
        if (!want && !user) say(`<a href="signin.html?next=portfolio.html">Sign in</a> to see your own portfolio.`);
        return;
      }

      const r = B.compute(data.labs);
      document.title = `${data.name} · Verified Cloud Portfolio | Upepo Labs`;
      nameEl.textContent = data.name;
      $("[data-pf-initials]").textContent = initials(data.name || "U");
      const since = data.member_since ? new Date(data.member_since).toLocaleDateString(undefined, { month: "long", year: "numeric" }) : "";
      $("[data-pf-sub]").textContent = `${data.handle ? "@" + data.handle + " · " : ""}Learning on Upepo Labs${since ? " since " + since : ""}`;
      const clouds = new Set(r.verified.map((v) => v.lab.provider)).size;
      const liveCount = r.verified.filter((v) => v.method === "live").length;
      const stats = $("[data-pf-stats]");
      stats.innerHTML = `<div><strong>${r.verified.length}</strong><span>verified labs</span></div><div><strong>${liveCount}</strong><span>verified live</span></div><div><strong>${clouds}</strong><span>cloud${clouds === 1 ? "" : "s"}</span></div><div><strong>${r.earned.length}</strong><span>milestones</span></div>`;
      stats.hidden = false;

      const certBox = $("[data-pf-certs]");
      if (certBox && data.certificates?.length) {
        certBox.innerHTML = certList(B, data.certificates);
        certBox.closest("[data-pf-cert-section]").hidden = false;
      }
      $("[data-pf-milestones]").innerHTML = r.milestones
        .filter((m) => m.earned || own)
        .map((m) => `<div class="milestone${m.earned ? "" : " is-locked"}">${B.milestoneSVG(m, 64)}<div><b>${escapeHTML(m.name)}</b><small>${escapeHTML(m.earned ? m.desc : "Not earned yet: " + m.desc)}</small></div></div>`)
        .join("") || `<p class="muted">No milestones yet.</p>`;

      const shareUrl = data.handle ? portfolioUrl(data.handle) : location.href;
      $("[data-pf-labs]").innerHTML = r.verified.length
        ? r.verified
            .slice()
            .reverse()
            .map((v) => {
              const c = B.CLOUDS[v.lab.provider] || { name: v.lab.provider };
              const when = new Date(v.verified_at).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
              return `<article class="badge-card prov-${escapeHTML(v.lab.provider)}">
                ${B.labSVG(v.lab, v.method, 88)}
                <div>
                  <p class="badge-meta">${escapeHTML(c.name)} · Lab ${escapeHTML(v.lab.num)} · <span class="badge-method ${v.method}">${v.method === "live" ? "Verified live" : "Checked"}</span></p>
                  <h3><a href="${escapeHTML(v.lab.id)}.html">${escapeHTML(v.lab.title)}</a></h3>
                  <p>${escapeHTML(v.lab.summary || "")}</p>
                  <p class="small muted">${escapeHTML((v.lab.tags || []).join(" · "))} · ${escapeHTML(when)}</p>
                  ${own && data.handle ? `<a class="text-link small" target="_blank" rel="noopener" href="${escapeHTML(B.linkedInUrl({ lab: v.lab, verifiedAt: v.verified_at, url: shareUrl, id: `${data.handle}-${v.lab.id}` }))}">Add to LinkedIn</a>` : ""}
                </div>
              </article>`;
            })
            .join("")
        : `<p class="muted">${own ? `No verified labs yet. Open a lab and use <strong>Check my work</strong> at the end of each block.` : "No verified labs yet."}</p>`;
      $("[data-pf-body]").hidden = false;
    })().catch(() => {});
  }


  const certUrl = (id) => new URL(`certificate.html?id=${encodeURIComponent(id)}`, location.href).href;

  const certRoot = $("[data-certificate]");
  if (certRoot) {
    (async () => {
      const B = await loadBadges();
      const id = (new URLSearchParams(location.search).get("id") || "").trim().toUpperCase();
      const alertEl = $("[data-cert-alert]");
      const say = (html) => { alertEl.innerHTML = html; alertEl.hidden = false; };
      const sb = await getSupabase();
      if (!id) return say("Open a certificate from its verification link, for example certificate.html?id=UPL-AWS-F-XXXXXXXX.");
      if (!sb) return say("Certificates can't be checked on this copy of the site.");
      const { data: cert } = await sb.rpc("get_certificate", { p_id: id });
      if (!cert) return say(`No Upepo Labs certificate has the ID <strong>${escapeHTML(id)}</strong>. Check the ID, or contact <a href="mailto:${CONTACT}">${CONTACT}</a>.`);

      const cloud = B.CLOUDS[cert.provider] || { name: cert.provider, color: "#2f80ff" };
      const issued = new Date(cert.issued_at);
      const issuedText = issued.toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });
      const labs = (cert.labs || []).map((v) => ({ ...v, lab: B.labById(v.lab_id) })).filter((v) => v.lab).sort((a, b) => a.lab.num - b.lab.num);
      document.title = `${cert.name}: ${certTitle(B, cert)} | Upepo Labs`;
      document.body.classList.add("has-certificate");
      const pageStyle = document.createElement("style");
      pageStyle.textContent = "@page { size: A4 landscape; margin: 0; }";
      document.head.appendChild(pageStyle);

      const el = $("[data-cert]");
      el.innerHTML = `
        <div class="cert-inner">
          <div class="cert-brand"><img src="assets/brand/upepo-mark.png" alt="" width="54" height="54"><span class="brand-wordmark">Upepo <span>Labs</span></span></div>
          <p class="cert-kicker">Certificate of Achievement</p>
          <p class="cert-line">This certifies that</p>
          <h1 class="cert-name">${escapeHTML(cert.name)}</h1>
          <p class="cert-line">has built and verified all ten hands-on labs of the</p>
          <h2 class="cert-title">${escapeHTML(certTitle(B, cert))}</h2>
          <p class="cert-desc">Across ten scenario-based projects, ${escapeHTML(cert.name.split(/\s+/)[0])} turned real client problems into working ${escapeHTML(cloud.name)} solutions, designing, building, securing and costing each one in a live account.</p>
          <p class="cert-desc">Every project was proved with Upepo Labs Check My Work${labs.some((v) => v.method === "live") ? ", with deployed services verified live," : ""} showing the hands-on judgement that real cloud work demands.</p>
          <div class="cert-foot">
            <div><span>Issued</span><b>${escapeHTML(issuedText)}</b></div>
            <div class="cert-seal" aria-hidden="true">
              <svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="56" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="60" cy="60" r="48" fill="none" stroke="currentColor" stroke-width="1" stroke-dasharray="3 3"/>
              <path id="cert-arc" d="M60 60 m-40 0 a40 40 0 1 1 80 0 a40 40 0 1 1 -80 0" fill="none"/>
              <text font-size="9.5" font-weight="700" letter-spacing="2.4" fill="currentColor"><textPath href="#cert-arc">UPEPO LABS · VERIFIED · HANDS-ON ·</textPath></text></svg>
              <img src="assets/brand/upepo-mark.png" alt="" width="44" height="44">
            </div>
            <div><span>Certificate ID</span><b>${escapeHTML(cert.id)}</b><small>Verify at ${escapeHTML(certUrl(cert.id).replace(/^https?:\/\//, ""))}</small></div>
          </div>
          <p class="cert-legal">Issued by Upepo Labs. Upepo Labs is independent of Amazon Web Services, Microsoft and Google; this is not a vendor certification.</p>
        </div>`;
      el.hidden = false;

      const verify = $("[data-cert-verify]");
      verify.innerHTML = `
        <h2>✓ This certificate is genuine</h2>
        <p>Upepo Labs issued certificate <strong>${escapeHTML(cert.id)}</strong> to <strong>${escapeHTML(cert.name)}</strong> on ${escapeHTML(issuedText)}${cert.handle ? `. <a href="portfolio.html?u=${encodeURIComponent(cert.handle)}">See their portfolio</a>` : ""}.</p>
        <p class="muted small">Every lab below was confirmed with Check My Work: <b>verified live</b> means Upepo Labs' server opened the deployed service itself; <b>checked</b> means every check command's output passed.</p>
        <ol class="cert-labs">${labs
          .map((v) => `<li><span>Lab ${v.lab.num}</span><a href="${escapeHTML(v.lab.id)}.html">${escapeHTML(v.lab.title)}</a><em class="badge-method ${v.method}">${v.method === "live" ? "Verified live" : "Checked"}</em></li>`)
          .join("")}</ol>`;
      verify.hidden = false;

      const actions = $("[data-cert-actions]");
      actions.hidden = false;
      // Light or dark certificate: the learner picks; the choice travels in
      // the share link (?style=dark) and is remembered in this browser.
      const STYLE_KEY = "upepo-cert-style";
      const params = new URLSearchParams(location.search);
      let style = params.get("style") || localStorage.getItem(STYLE_KEY) || "light";
      const shareUrl = () => certUrl(cert.id) + (style === "dark" ? "&style=dark" : "");
      const setStyle = (next, save) => {
        style = next === "dark" ? "dark" : "light";
        el.classList.toggle("cert-dark", style === "dark");
        $$("[data-cert-style]", actions).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.certStyle === style)));
        if (save) {
          localStorage.setItem(STYLE_KEY, style);
          params.set("id", cert.id);
          if (style === "dark") params.set("style", "dark");
          else params.delete("style");
          history.replaceState(null, "", `${location.pathname}?${params}`);
        }
        const li = $("[data-cert-linkedin]", actions);
        if (li.href.includes("linkedin")) {
          const u = new URL(li.href);
          u.searchParams.set("certUrl", shareUrl());
          li.href = u.href;
        }
      };
      $$("[data-cert-style]", actions).forEach((b) => b.addEventListener("click", () => setStyle(b.dataset.certStyle, true)));
      setStyle(style, false);
      $("[data-cert-print]", actions).addEventListener("click", () => window.print());
      const copyBtn = $("[data-cert-copy]", actions);
      copyBtn.addEventListener("click", () => copyText(shareUrl(), copyBtn));
      const user = await getUser();
      if (user) {
        const { data: mine } = await sb.from("certificates").select("id").eq("id", cert.id).maybeSingle();
        if (mine) {
          const li = $("[data-cert-linkedin]", actions);
          li.href = `https://www.linkedin.com/profile/add?${new URLSearchParams({
            startTask: "CERTIFICATION_NAME",
            name: `${certTitle(B, cert)} (hands-on, verified)`,
            organizationName: "Upepo Labs",
            issueYear: String(issued.getUTCFullYear()),
            issueMonth: String(issued.getUTCMonth() + 1),
            certUrl: shareUrl(),
            certId: cert.id,
          })}`;
          li.hidden = false;
        }
      }
    })().catch(() => {});
  }

  /* ---- Set up GitHub page ---- */

  const ghRoot = $("[data-github-setup]");
  if (ghRoot) {
    (async () => {
      await loadScript(new URL("github.js", $('script[src$="script.js"]')?.src || location.href).href);
      const GH = window.UpepoGitHub;
      const title = $("[data-gh-title]");
      const text = $("[data-gh-text]");
      const actions = $("[data-gh-actions]");
      const alertEl = $("[data-gh-alert]");
      const say = (html) => { alertEl.innerHTML = html; alertEl.hidden = false; };
      const params = new URLSearchParams(location.search);
      const next = params.get("next");
      const backTo = next && /^[a-z0-9-]+\.html(#[\w-]*)?$/i.test(next) ? next : "";

      const render = () => {
        const conn = GH.getConn();
        if (conn) {
          title.innerHTML = `Connected as <a href="https://github.com/${encodeURIComponent(conn.login)}" target="_blank" rel="noopener">@${escapeHTML(conn.login)}</a>`;
          text.textContent = "You can now send any lab to GitHub from the end of the lab. The connection is kept in this browser only.";
          actions.innerHTML = `${backTo ? `<a class="button button-primary button-sm" href="${escapeHTML(backTo)}">Back to your lab</a>` : `<a class="button button-primary button-sm" href="labs.html">Go to your labs</a>`}
            <button type="button" class="button button-ghost button-sm" data-gh-disconnect>Disconnect</button>`;
          $("[data-gh-disconnect]", actions).addEventListener("click", () => {
            GH.clear();
            say(`Disconnected on this device. To remove Upepo Labs' access completely, revoke it in <a href="https://github.com/settings/applications" target="_blank" rel="noopener">GitHub → Settings → Applications</a>.`);
            render();
          });
          return;
        }
        title.textContent = "GitHub is not connected yet";
        text.textContent = "Connect once and every lab gets a Send to GitHub button that creates a public repository for you.";
        actions.innerHTML = `<button type="button" class="button button-primary button-sm" data-gh-connect>Connect GitHub</button>`;
        $("[data-gh-connect]", actions).addEventListener("click", async () => {
          const sb = await getSupabase();
          const user = sb && (await getUser());
          if (!sb) return say(`GitHub sign-in isn't set up on this copy of the site. Use a personal access token below instead.`);
          if (!user) {
            location.href = `signin.html?next=${encodeURIComponent("github.html" + (backTo ? `?next=${backTo}` : ""))}`;
            return;
          }
          const redirectTo = new URL(`github.html?connected=1${backTo ? `&next=${encodeURIComponent(backTo)}` : ""}`, location.href).href;
          const opts = { provider: "github", options: { scopes: "public_repo", redirectTo } };
          let { error } = await sb.auth.linkIdentity(opts);
          // Already linked (or signed up with GitHub): sign in with it again
          // to get a fresh GitHub token for the same account.
          if (error) ({ error } = await sb.auth.signInWithOAuth(opts));
          if (error) say(`GitHub sign-in failed: ${escapeHTML(error.message)}. You can use a personal access token below instead.`);
        });
      };

      // Back from GitHub: the session carries GitHub's token once.
      if (params.get("connected")) {
        const sb = await getSupabase();
        const { data } = sb ? await sb.auth.getSession() : { data: null };
        const token = data?.session?.provider_token;
        if (token) {
          try {
            GH.saveConn(await GH.verify(token));
            say("GitHub connected.");
          } catch {
            say("GitHub sent back a token we couldn't use. Try connecting again.");
          }
        } else {
          say("GitHub didn't return access. Try connecting again, or use a personal access token below.");
        }
        history.replaceState(null, "", location.pathname + (backTo ? `?next=${encodeURIComponent(backTo)}` : ""));
      }

      $("[data-gh-token-form]")?.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const input = $("#gh-token");
        try {
          GH.saveConn(await GH.verify(input.value.trim()));
          input.value = "";
          say("Token saved in this browser. GitHub is connected.");
          render();
        } catch {
          say("GitHub did not accept that token. Check it and its permissions.");
        }
      });
      render();
    })().catch(() => {});
  }

  // Dashboard: GitHub connection status.
  const ghCard = $("[data-github-card]");
  if (ghCard) {
    try {
      const c = JSON.parse(localStorage.getItem("upepo-github") || "null");
      if (c?.login) {
        $("[data-github-card-text]", ghCard).innerHTML = `Connected as <b>@${escapeHTML(c.login)}</b>. Use <b>Send to GitHub</b> at the end of any lab.`;
        $("[data-github-card-link]", ghCard).textContent = "Manage GitHub";
      }
    } catch {}
  }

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

    // Send to GitHub: builds a repository from the lab (README, screenshots,
    // the lab's files, check results) and commits it to the learner's
    // GitHub through github.js.
    const loadGitHub = () =>
      window.UpepoGitHub
        ? Promise.resolve(window.UpepoGitHub)
        : loadScript(new URL("github.js", $('script[src$="script.js"]')?.src || location.href).href).then(() => window.UpepoGitHub);
    const repoName = () =>
      `upepo-${provider}-lab-${labMeta?.num ?? ""}-${slugify(labMeta?.title || labTitle)}`.replace(/-+/g, "-").slice(0, 90).replace(/-$/, "");
    const mdText = (node) => {
      const c = node.cloneNode(true);
      $$("pre, ol, .copy-btn, button, .section-heading, .evidence-section, label, .check-work, .step-report, .block-done, .block-ask", c).forEach((x) => x.remove());
      return c.textContent.replace(/\s+/g, " ").trim();
    };

    const buildRepoFiles = async (onStep) => {
      const { ordered, shots, progress } = collect();
      const notes = Object.fromEntries(ordered);
      const checks = readJSON(`upepo-${labId}-checks`, {});
      const blocksDone = $$("[data-progress]");
      const files = [];
      const infos = $$(".lab-detail-section", labRoot).map(sectionInfo).filter((i) => i.title);
      const by = (e) => infos.find((i) => i.eyebrow === e);
      const pageUrl = `${location.origin}${location.pathname}`;

      // Screenshots, numbered in page order.
      onStep("Collecting screenshots…");
      const shotFiles = {};
      let k = 0;
      for (const input of $$("[data-screenshot]", labRoot)) {
        const key = input.dataset.screenshot;
        const src = $(`[data-preview="${CSS.escape(key)}"]`)?.getAttribute("src") || shots[key]?.image || "";
        if (!src) continue;
        try {
          const blob = await (await fetch(src)).blob();
          const ext = (blob.type.split("/")[1] || "png").replace("jpeg", "jpg").replace(/[^a-z]/g, "") || "png";
          const path = `screenshots/${String(++k).padStart(2, "0")}-${slugify(shotCaption(input)) || key}.${ext}`;
          files.push({ path, base64: await window.UpepoGitHub.blobToBase64(blob) });
          shotFiles[key] = { path, caption: shotCaption(input) };
        } catch {}
      }

      // The files the lab hands out (sample sites, data, code).
      onStep("Collecting lab files…");
      const assetLinks = [...new Set($$('a[href^="assets/labs/"]', labRoot).map((a) => a.getAttribute("href")))];
      for (const href of assetLinks.slice(0, 40)) {
        try {
          const res = await fetch(href);
          if (!res.ok) continue;
          const blob = await res.blob();
          if (blob.size > 1_000_000) continue;
          files.push({ path: `lab-files/${href.replace(/^assets\/labs\/[^/]+\//, "")}`, base64: await window.UpepoGitHub.blobToBase64(blob) });
        } catch {}
      }

      // README: the whole lab, told as a project.
      const cloud = providerName;
      const verifiedCount = Object.values(checks).filter((c) => c.passed).length;
      const totalChecks = ((window.UPEPO_CHECKS || {})[labId] || []).length;
      let md = `# ${labTitle}\n\n`;
      md += `![Upepo Labs](https://img.shields.io/badge/Upepo%20Labs-hands--on%20lab-2f80ff) ![${cloud}](https://img.shields.io/badge/cloud-${encodeURIComponent(cloud)}-555)`;
      if (totalChecks) md += ` ![checks](https://img.shields.io/badge/Check%20My%20Work-${verifiedCount}%2F${totalChecks}%20passed-${verifiedCount === totalChecks ? "2ea44f" : "orange"})`;
      md += `\n\n${/^[AEIOU]/i.test(cloud) ? "An" : "A"} ${cloud} project built in a real cloud account as part of the [Upepo Labs](${pageUrl}) ${labMeta?.level || "Foundational"} pathway.\n\n`;
      if (labMeta) md += `**Services:** ${labMeta.tags.join(" · ")}  \n**Time:** ${labMeta.time}\n\n`;
      md += `## The scenario\n\n`;
      const scen = by("The Scenario");
      md += `${scen ? mdText(scen.sec) : labMeta?.summary || ""}\n\n`;
      const mission = by("Your Mission");
      if (mission) md += `## The mission\n\n${mdText(mission.sec)}\n\n`;
      const arch = by("Architecture");
      const archPre = arch && $("pre", arch.sec);
      if (archPre) {
        const c = archPre.cloneNode(true);
        $$(".copy-btn", c).forEach((x) => x.remove());
        md += `## Architecture\n\n\`\`\`text\n${c.textContent.replace(/\s+$/, "")}\n\`\`\`\n\n`;
      }
      const brief = by("Executive Brief");
      const briefAns = brief ? answersIn(brief.sec, notes)[0] : null;
      if (briefAns?.value) md += `## Executive brief\n\n${briefAns.value}\n\n`;

      md += `## What I built\n\n`;
      infos.filter((i) => /^Block\s*\d+/i.test(i.eyebrow)).forEach((i) => {
        const n = Number(i.eyebrow.match(/\d+/)[0]);
        const box = blocksDone.find((b) => Number((b.dataset.progress.match(/\d+/) || [])[0]) === n);
        const done = box && progress[box.dataset.progress];
        md += `### ${done ? "✅" : "⬜"} Block ${n}: ${i.title}\n\n`;
        const result = $$(".success-card", i.sec).map(mdText).join(" ").replace(/^✅\s*/, "");
        if (result) md += `**Result:** ${result.replace(/^Check:\s*/i, "")}\n\n`;
        Object.values(checks).filter((c) => c.block === n).forEach((c) => {
          md += `- ${c.passed ? "✔" : "✖"} Check My Work: ${c.title}${c.mode === "live" ? " *(verified live)*" : ""}\n`;
        });
        answersIn(i.sec, notes).forEach((a) => {
          if (a.value) md += `\n> **${a.title}**\n>\n> ${a.value.replace(/\n/g, "\n> ")}\n`;
        });
        $$("[data-screenshot]", i.sec).forEach((input) => {
          const f = shotFiles[input.dataset.screenshot];
          if (f) md += `\n![${f.caption}](${f.path})\n`;
        });
        md += `\n`;
      });

      const other = infos.filter((i) => !/^Block\s*\d+/i.test(i.eyebrow) && i !== brief);
      const extra = other.flatMap((i) => answersIn(i.sec, notes).filter((a) => a.value));
      if (extra.length) {
        md += `## Decisions and reflections\n\n`;
        extra.forEach((a) => (md += `### ${a.title}\n\n${a.value}\n\n`));
      }
      const learned = by("What You Learned");
      if (learned) md += `## Skills demonstrated\n\n${$$("li", learned.sec).map((li) => `- ${li.textContent.replace(/\s+/g, " ").trim()}`).join("\n") || mdText(learned.sec)}\n\n`;
      md += `## Clean-up\n\nEvery resource from this lab was meant to be deleted afterwards to avoid charges. See the lab's clean-up section.\n\n`;
      if (assetLinks.length) md += `## Files\n\n\`lab-files/\` holds the files the lab provided. \`screenshots/\` holds my evidence.\n\n`;
      md += `---\n\nBuilt with [Upepo Labs](${location.origin}/): scenario-based cloud labs for builders, creators, developers and thinkers. *The breath between theory and mastery.*\n`;
      files.unshift({ path: "README.md", text: md });
      files.push({
        path: "verification.json",
        text: JSON.stringify({ lab: labId, title: labTitle, cloud, checks: Object.entries(checks).map(([id, c]) => ({ id, ...c })), exported_at: new Date().toISOString() }, null, 2) + "\n",
      });
      return files;
    };

    $$(".download-bar").forEach((bar) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "button button-secondary";
      btn.dataset.sendGithub = "";
      btn.innerHTML = `<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg> Send to GitHub`;
      bar.appendChild(btn);
      const panel = document.createElement("div");
      panel.className = "gh-send";
      panel.hidden = true;
      bar.after(panel);
      btn.addEventListener("click", async () => {
        const GH = await loadGitHub().catch(() => null);
        const conn = GH?.getConn();
        panel.hidden = false;
        if (!conn) {
          panel.innerHTML = `<p><b>Connect GitHub first.</b> It takes a minute and you only do it once. <a class="button button-primary button-sm" href="github.html?next=${encodeURIComponent(location.pathname.replace(/^\//, "") + "#" + (bar.closest("section")?.id || ""))}">Set up GitHub</a></p>`;
          return;
        }
        panel.innerHTML = `
          <p>Sending to <b>github.com/${escapeHTML(conn.login)}</b>. Your answers become public, so check they contain no keys, passwords or account IDs.</p>
          <label for="gh-repo-${labId}">Repository name</label>
          <div class="gh-repo-row"><span>${escapeHTML(conn.login)}/</span><input id="gh-repo-${labId}" type="text" value="${escapeHTML(repoName())}" pattern="[A-Za-z0-9._-]{1,100}" spellcheck="false"></div>
          <div class="gh-send-actions"><button type="button" class="button button-primary button-sm" data-gh-go>Create or update repository</button><span class="small" data-gh-step role="status"></span></div>`;
        const step = $("[data-gh-step]", panel);
        $("[data-gh-go]", panel).addEventListener("click", async (ev) => {
          const go = ev.currentTarget;
          const repo = $("input", panel).value.trim();
          if (!/^[A-Za-z0-9._-]{1,100}$/.test(repo)) {
            step.textContent = "Use letters, numbers, dots, hyphens or underscores.";
            return;
          }
          go.disabled = true;
          try {
            const files = await buildRepoFiles((t) => (step.textContent = t));
            const res = await GH.publish({
              token: conn.token,
              owner: conn.login,
              repo,
              description: `${providerName} hands-on lab: ${labMeta?.summary || labTitle} Built with Upepo Labs.`.slice(0, 340),
              homepage: `${location.origin}${location.pathname}`,
              files,
              message: `Upepo Labs: ${labTitle} (${new Date().toISOString().slice(0, 10)})`,
              onStep: (t) => (step.textContent = t),
            });
            step.innerHTML = `Done: ${files.length} files sent. <a href="${escapeHTML(res.url)}" target="_blank" rel="noopener">Open ${escapeHTML(conn.login)}/${escapeHTML(repo)} on GitHub</a>`;
          } catch (e) {
            step.innerHTML =
              e.status === 401
                ? `GitHub no longer accepts this connection. <a href="github.html">Reconnect GitHub</a>.`
                : e.status === 403 || e.status === 404
                  ? `GitHub refused: ${escapeHTML(e.message)}. <a href="github.html">Check your GitHub setup</a>.`
                  : `Could not send: ${escapeHTML(e.message || "network error")}. Try again.`;
          } finally {
            go.disabled = false;
          }
        });
      });
    });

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

    // ---- Turning the lab page into report content ----
    // Sections are copied from the page itself, so the report always
    // matches the lab: only safe structural tags are kept, interactive
    // parts are dropped, and very long code listings are shortened.
    const KEEP_TAGS = new Set(["P", "UL", "OL", "LI", "STRONG", "B", "EM", "I", "CODE", "PRE", "TABLE", "THEAD", "TBODY", "TR", "TH", "TD", "BR", "H3", "H4", "BLOCKQUOTE"]);
    const KEEP_CARDS = ["info-card", "success-card", "warning-card", "scenario-card", "architecture-card", "debug-card"];
    const DROP = "textarea, input, button, select, label.doc-card, label.upload-card, .evidence-section, .save-state, .step-report, .block-done, .block-ask, .copy-btn, .check-work, .quiz, script, style, svg, img, .section-heading, .code-card-header";
    const MAX_CODE_LINES = 16;
    const cleanHTML = (node) => {
      let out = "";
      node.childNodes.forEach((n) => {
        if (n.nodeType === 3) {
          out += escapeHTML(n.textContent);
          return;
        }
        if (n.nodeType !== 1 || n.matches(DROP)) return;
        const tag = n.tagName;
        if (tag === "PRE") {
          const copy = n.cloneNode(true);
          $$(".copy-btn, button", copy).forEach((b) => b.remove());
          const lines = copy.textContent.replace(/\s+$/, "").split("\n");
          const shown = lines.slice(0, MAX_CODE_LINES).join("\n");
          const more = lines.length > MAX_CODE_LINES ? `\n… ${lines.length - MAX_CODE_LINES} more lines in the lab` : "";
          out += `<pre>${escapeHTML(shown + more)}</pre>`;
          return;
        }
        if (KEEP_TAGS.has(tag)) {
          const start = tag === "OL" && n.getAttribute("start") ? ` start="${Number(n.getAttribute("start")) || 1}"` : "";
          out += tag === "BR" ? "<br>" : `<${tag.toLowerCase()}${start}>${cleanHTML(n)}</${tag.toLowerCase()}>`;
          return;
        }
        const card = KEEP_CARDS.find((c) => n.classList.contains(c));
        const inner = cleanHTML(n);
        out += card ? `<div class="k-${card}">${inner}</div>` : inner;
      });
      return out;
    };

    const sectionInfo = (sec) => ({
      sec,
      eyebrow: ($(".section-heading .eyebrow", sec)?.textContent || "").replace(/\s+/g, " ").trim(),
      title: ($(".section-heading h2", sec)?.textContent || "").replace(/\s+/g, " ").trim(),
    });
    const answersIn = (sec, notes) =>
      $$("textarea[data-doc-title]", sec).map((ta) => {
        const prompt = ta.closest("label")?.querySelector("span");
        return {
          title: ta.dataset.docTitle,
          prompt: prompt ? cleanHTML(prompt).replace(/^✍️\s*/, "") : "",
          value: (notes[ta.dataset.docTitle] ?? ta.value ?? "").trim(),
        };
      });
    const shotCaption = (input) => {
      const label = input?.closest(".upload-card")?.querySelector("span")?.textContent || input?.dataset.screenshot || "";
      return label.replace(/^[^\p{L}\p{N}]+/u, "").replace(/^Screenshot\s*\d*\s*(\([^)]*\))?\s*:\s*/i, "").trim();
    };
    // Screenshots come from the page's previews, so images synced from the
    // account are included as well as ones stored in this browser.
    const shotsIn = (sec, stored) =>
      $$("[data-screenshot]", sec)
        .map((input) => {
          const key = input.dataset.screenshot;
          const preview = $(`[data-preview="${CSS.escape(key)}"]`);
          const src = preview?.getAttribute("src") || stored[key]?.image || "";
          return { key, src, caption: shotCaption(input), uploaded: Boolean(src) };
        });

    // Concise walkthrough: per block, why it matters, the result and the
    // key insight. Steps, commands and expected output stay in the lab.
    const KEY_CARD = /^\s*(💡|🔍|👔|The key insight|Why\b|Honest note|The real-world comparison|Compare\b|Key point)/i;
    const SKIP_CARD = /^\s*(Do\b|Expected output|Like every Upepo lab|Write \d)/i;
    const noCode = (node) => {
      const c = node.cloneNode(true);
      $$("pre, .code-card, ol", c).forEach((x) => x.remove());
      return cleanHTML(c).replace(/<p>\s*<\/p>/g, "");
    };
    const outside = (el) => !el.closest(".info-card, .success-card, .warning-card, .debug-card, .evidence-section, .section-heading, label, .check-work, .step-report, .quiz, .architecture-card, li, td");
    const summarize = (sec) => {
      const why = $$("p", sec).filter(outside).filter((p) => p.textContent.trim().length > 30).slice(0, 2).map((p) => `<p>${cleanHTML(p)}</p>`).join("");
      const result = $$(".success-card", sec).map((c) => noCode(c)).join("");
      const insights = $$(".info-card, .warning-card, .debug-card", sec)
        .filter((c) => KEY_CARD.test(c.textContent) && !SKIP_CARD.test(c.textContent))
        .slice(0, 2)
        .map((c) => `<div class="k-info-card">${noCode(c)}</div>`)
        .join("");
      return (
        (why ? `<p class="label">Why it matters</p>${why}` : "") +
        (result ? `<p class="label">Result</p><div class="k-success-card">${result}</div>` : "") +
        (insights ? `<p class="label">Key point</p>${insights}` : "")
      );
    };

    const buildReport = (name) => {
      const { ordered, shots, progress } = collect();
      const notes = Object.fromEntries(ordered);
      const blocks = $$("[data-progress]");
      const done = blocks.filter((b) => progress[b.dataset.progress]).length;
      const total = blocks.length;
            const answeredCount = ordered.filter(([, v]) => v.trim()).length;
      const checks = readJSON(`upepo-${labId}-checks`, {});
      const checkRows = Object.values(checks);
      const track = TRACKS[provider] || {};
      const accent = { aws: "#ff9900", azure: "#0a84ff", gcp: "#34a853" }[provider] || "#2f80ff";
      const base = new URL(".", location.href).href;
      const date = new Date().toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" });
      const para = (v) =>
        escapeHTML(v.trim())
          .split(/\n{2,}/)
          .map((p) => `<p>${p.replace(/\n/g, "<br>")}</p>`)
          .join("");

      const infos = $$(".lab-detail-section", labRoot).map(sectionInfo).filter((i) => i.title);
      const by = (eyebrow) => infos.find((i) => i.eyebrow === eyebrow);
      const scenario = by("The Scenario");
      const CONTEXT = ["Real-World Context", "Your Mission", "What You'll Decide", "Services You'll Meet Today", "Architecture"];
      const SKIP = /^(Preparation|Before You Start|Quick Glossary|Exam Practice|Portfolio Export|What's Next|Architecture So Far|Clean-Up|The Scenario|Executive Brief)/i;
      let figure = 0;

      const renderShots = (list) => {
        const have = list.filter((x) => x.uploaded);
        const missing = list.filter((x) => !x.uploaded);
        return (
          (have.length
            ? `<div class="gallery">${have
                .map((x) => `<figure><img src="${escapeHTML(x.src)}" alt=""><figcaption><b>Figure ${++figure}.</b> ${escapeHTML(x.caption)}</figcaption></figure>`)
                .join("")}</div>`
            : "") +
          missing.map((x) => `<p class="missing">Screenshot not added: ${escapeHTML(x.caption)}</p>`).join("")
        );
      };
      const renderAnswers = (list) =>
        list
          .map(
            (a) => `<div class="qa"><h4>${escapeHTML(a.title)}</h4>${a.prompt ? `<p class="prompt">${a.prompt}</p>` : ""}${
              a.value ? `<div class="answer">${para(a.value)}</div>` : '<p class="empty">Not answered yet.</p>'
            }</div>`
          )
          .join("");

      // The report tells a short story: the problem, what was done in each
      // block (one line), the learner's own answers and screenshots, the
      // checks that proved it, and what was learned. Steps, commands, the
      // architecture and the exam questions stay in the lab.
      const firstSentence = (sec) => {
        const p = $$("p", sec).filter(outside).find((x) => x.textContent.trim().length > 30);
        if (!p) return "";
        const text = p.textContent.replace(/\s+/g, " ").trim();
        const cut = text.search(/[.!?](\s|$)/);
        return cut > 0 ? text.slice(0, cut + 1) : text;
      };
      const sentenceOf = (text) => {
        const s = text.replace(/\s+/g, " ").trim();
        const cut = s.search(/[.!?](\s|$)/);
        return cut > 0 ? s.slice(0, cut + 1) : s;
      };
      // One line per chapter: the block's "Why", else what its check proved.
      const leadFor = (sec) => {
        const why = $$(".info-card", sec).find((c) => /^\s*Why\s*$/.test($("strong", c)?.textContent || ""));
        const whyP = why && $("p", why);
        if (whyP) return sentenceOf(whyP.textContent);
        const ok = $(".success-card", sec);
        const okLine = ok && sentenceOf(ok.textContent.replace(/^\s*✅?\s*(Check|Expected)?\s*:?\s*/i, "").replace(/^./, (c) => c.toUpperCase()));
        if (okLine && /^[\p{L}\p{N}]/u.test(okLine)) return okLine;
        const any = firstSentence(sec);
        return /^[\p{L}\p{N}]/u.test(any) && !any.endsWith("?") ? any : "";
      };
      const mission = by("Your Mission");
      const missionLine = mission ? firstSentence(mission.sec) : "";
      const brief = by("Executive Brief");
      const briefAnswer = brief ? answersIn(brief.sec, notes)[0] : null;

      const chapters = infos
        .filter((i) => /^Block\s*\d+/i.test(i.eyebrow))
        .map((i) => {
          const n = Number(i.eyebrow.match(/\d+/)[0]);
          const answers = answersIn(i.sec, notes).filter((a) => a.value);
          const pics = shotsIn(i.sec, shots).filter((x) => x.uploaded);
          const blockChecks = checkRows.filter((c) => c.block === n);
          return `<section class="part block">
            <div class="part-head"><small>Chapter ${n}</small></div>
            <h3>${escapeHTML(i.title)}</h3>
            ${leadFor(i.sec) ? `<p class="lead-line">${escapeHTML(leadFor(i.sec))}</p>` : ""}
            ${answers.map((a) => `<div class="voice">${para(a.value)}</div>`).join("")}
            ${pics.length ? renderShots(pics) : ""}
            ${blockChecks.map((c) => `<p class="check-line ${c.passed ? "ok" : "no"}">${c.passed ? "✔ Proved" : "✖ Not yet proved"}: ${escapeHTML(c.title)}${c.mode === "live" ? " (verified live)" : ""}</p>`).join("")}
          </section>`;
        })
        .join("");

      // Reflections written outside the blocks: the decision before building,
      // the debrief and the consultant summary.
      const reflections = infos
        .filter((i) => /^(Before You Build|The Trade-off Debrief|Write This Before You Leave)/i.test(i.eyebrow))
        .flatMap((i) => answersIn(i.sec, notes).filter((a) => a.value))
        .map((a) => `<div class="qa"><h4>${escapeHTML(a.title.replace(/^.*? - /, ""))}</h4><div class="voice">${para(a.value)}</div></div>`)
        .join("");

      const learned = by("What You Learned");
      const learnedLine = learned ? firstSentence(learned.sec) : "";
      return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>${escapeHTML(labTitle)} | Upepo Labs report</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap">
<style>
  @page { size: A4; margin: 16mm 16mm 18mm; }
  @page :first { margin: 0; }
  * { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  :root { --navy:#0a1628; --blue:#2f80ff; --cyan:#3dd3f5; --ink:#0b1628; --muted:#52617b; --line:#dde5f0; --soft:#f3f7fd; --accent:${accent}; }
  body { margin:0; font-family:Inter,system-ui,sans-serif; color:var(--ink); font-size:10pt; line-height:1.55; background:#e9eef6; }
  .sheet { background:#fff; max-width:210mm; margin:0 auto; }
  h1,h2,h3 { font-family:"Plus Jakarta Sans",Inter,sans-serif; }
  .hint { max-width:210mm; margin:16px auto; background:#eef4ff; border:1px solid #c9dafc; padding:10px 14px; border-radius:8px; font-size:13px; }
  .cover { position:relative; min-height:297mm; padding:18mm 20mm 16mm; color:#fff; overflow:hidden; page-break-after:always; display:flex; flex-direction:column;
    background: radial-gradient(70% 55% at 85% 8%, rgba(61,211,245,.35), transparent 70%), radial-gradient(60% 50% at 0% 100%, rgba(47,128,255,.35), transparent 70%), linear-gradient(160deg,#0a1628 0%,#0d2148 60%,#0a1628 100%); }
  .brand { display:flex; align-items:center; gap:12px; }
  .brand img { width:44px; height:44px; }
  .brand b { font-family:"Plus Jakarta Sans",sans-serif; font-size:19pt; }
  .brand b span { background:linear-gradient(135deg,#3dd3f5,#2f80ff); -webkit-background-clip:text; background-clip:text; color:transparent; }
  .kicker { margin-top:22mm; align-self:flex-start; padding:5px 12px; border-radius:999px; font-size:8.5pt; font-weight:700; letter-spacing:.08em; text-transform:uppercase; background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.18); }
  .kicker i { display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--accent); margin-right:8px; }
  .cover h1 { font-size:28pt; line-height:1.1; margin:6mm 0 7mm; letter-spacing:-.02em; }
  .scenario-label { font-size:8.5pt; font-weight:700; letter-spacing:.1em; text-transform:uppercase; color:var(--cyan); margin:0 0 2mm; }
  .scenario-title { font-family:"Plus Jakarta Sans",sans-serif; font-size:14pt; margin:0 0 3mm; color:#fff; }
  .scenario { font-size:10.5pt; color:#d3def0; line-height:1.6; }
  .scenario p { margin:0 0 3mm; }
  .scenario em { color:#fff; }
  .who { margin-top:6mm; font-size:10pt; color:#c8d6ee; }
  .who b { display:block; color:#fff; font-size:15pt; font-family:"Plus Jakarta Sans",sans-serif; }
  .stats { margin-top:auto; padding-top:8mm; display:grid; grid-template-columns:repeat(4,1fr); gap:4mm; }
  .stat { padding:4mm; border-radius:4mm; background:rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.14); }
  .stat b { display:block; font-family:"Plus Jakarta Sans",sans-serif; font-size:18pt; color:#fff; }
  .stat span { font-size:8pt; color:#a9bad6; text-transform:uppercase; letter-spacing:.06em; }
  .cover-foot { margin-top:6mm; display:flex; justify-content:space-between; font-size:8pt; color:#8fa3c4; }
  .bar { height:3px; background:linear-gradient(90deg,var(--cyan),var(--blue),var(--accent)); }
  .page { padding:12mm 18mm 10mm; }
  .run { display:flex; justify-content:space-between; align-items:center; font-size:8.5pt; color:var(--muted); padding-bottom:4mm; border-bottom:1px solid var(--line); margin-bottom:6mm; }
  .run img { width:18px; height:18px; vertical-align:middle; margin-right:6px; }
  h2 { font-size:15pt; margin:10mm 0 3mm; color:var(--navy); display:flex; align-items:center; gap:10px; page-break-after:avoid; }
  h2::before { content:""; width:5px; height:20px; border-radius:3px; background:linear-gradient(var(--cyan),var(--blue)); }
  h2 + p.intro { color:var(--muted); margin-top:0; }
  h3 { font-size:11.5pt; margin:6mm 0 2mm; color:var(--navy); page-break-after:avoid; }
  h4 { font-size:10pt; margin:0 0 1.5mm; color:#1858c4; }
  .meta-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:4mm; }
  .meta-grid div { padding:4mm; border:1px solid var(--line); border-radius:3mm; background:var(--soft); }
  .meta-grid small { display:block; font-size:8pt; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
  .tags span { display:inline-block; margin:0 6px 6px 0; padding:2px 10px; border-radius:999px; background:#e8f1ff; color:#1858c4; font-size:8.5pt; font-weight:600; }
  .context p, .lab-text p { margin:0 0 2.5mm; }
  ul, ol { margin:0 0 3mm; padding-left:5mm; } li { margin:0 0 1mm; }
  code { font-family:"JetBrains Mono",ui-monospace,monospace; font-size:8.5pt; background:#eef3fa; padding:0 3px; border-radius:3px; }
  pre { font-family:"JetBrains Mono",ui-monospace,monospace; font-size:7.8pt; line-height:1.45; background:#0d1a2f; color:#dce7f7; padding:3mm 4mm; border-radius:2.5mm; white-space:pre-wrap; word-break:break-word; margin:0 0 3mm; page-break-inside:avoid; }
  pre code { background:none; color:inherit; padding:0; }
  table { width:100%; border-collapse:collapse; font-size:9pt; margin:0 0 3mm; }
  th { text-align:left; background:var(--navy); color:#fff; padding:2mm 3mm; font-weight:600; }
  td { padding:2mm 3mm; border-bottom:1px solid var(--line); vertical-align:top; }
  td.c { text-align:center; white-space:nowrap; font-weight:700; }
  .k-info-card, .k-architecture-card, .k-scenario-card, .k-debug-card { margin:0 0 3mm; }
  .k-info-card > strong:first-child { display:block; font-size:8.5pt; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin-bottom:1mm; }
  .k-success-card { margin:0 0 3mm; padding:2.5mm 4mm; border-left:3px solid #0f9d6b; background:#eefaf4; border-radius:2mm; }
  .k-warning-card { margin:0 0 3mm; padding:2.5mm 4mm; border-left:3px solid #e0a100; background:#fff8e6; border-radius:2mm; }
  .brief { padding:6mm 7mm; border-radius:4mm; background:linear-gradient(135deg,#f0f6ff,#eafaff); border:1px solid #cfe1fb; page-break-inside:avoid; }
  .brief p:first-child { margin-top:0; } .brief p:last-child { margin-bottom:0; }
  .part { margin:0 0 7mm; padding-top:5mm; border-top:1px solid var(--line); }
  .part-head { display:flex; justify-content:space-between; align-items:center; }
  .part-head small { font-size:8pt; font-weight:700; letter-spacing:.1em; text-transform:uppercase; color:var(--blue); }
  .part h3 { margin-top:1mm; }
  .st { font-size:8pt; font-weight:700; padding:1px 8px; border-radius:999px; }
  .st.ok { background:#e3f7ee; color:#0f7a54; } .st.todo { background:#f1f3f7; color:#7a8699; }
  .label { page-break-after:avoid; break-after:avoid; font-size:8pt; font-weight:700; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); margin:4mm 0 2mm; }
  .answers { padding:3mm 4mm; background:var(--soft); border:1px solid var(--line); border-radius:3mm; margin-top:3mm; }
  .answers .label { margin-top:0; }
  .qa { margin:0 0 3mm; page-break-inside:avoid; } .qa:last-child { margin-bottom:0; }
  .qa .prompt { color:var(--muted); font-size:9pt; margin:0 0 1.5mm; }
  .qa .answer p { margin:0 0 1.5mm; }
  .lead-line { margin:0 0 3mm; color:var(--ink); }
  .voice { margin:0 0 3mm; padding:3mm 4mm; border-left:3px solid var(--blue); background:var(--soft); border-radius:0 3mm 3mm 0; }
  .voice p { margin:0 0 1.5mm; } .voice p:last-child { margin-bottom:0; }
  .empty, .missing { color:#9aa6b8; font-style:italic; font-size:9pt; margin:1mm 0; }
  .check-line { font-size:9pt; font-weight:600; margin:1mm 0; } .check-line.ok { color:#0f7a54; } .check-line.no { color:#c23b3b; }
  .gallery { display:grid; grid-template-columns:1fr 1fr; gap:5mm; }
  .gallery figure:only-child { grid-column:1 / -1; }
  figure { margin:0; page-break-inside:avoid; border:1px solid var(--line); border-radius:3mm; overflow:hidden; background:var(--soft); }
  figure img { display:block; width:100%; max-height:95mm; object-fit:contain; background:#fff; }
  figcaption { padding:2mm 3mm; font-size:8.5pt; color:var(--muted); border-top:1px solid var(--line); }
  figcaption b { color:var(--ink); }
  .ok { color:#0f9d6b; } .no { color:#d64545; } .skip { color:#9aa6b8; }
  .end { margin-top:10mm; padding:6mm 7mm; border-radius:4mm; background:var(--navy); color:#c8d6ee; display:flex; align-items:center; gap:12px; page-break-inside:avoid; }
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
  ${scenario ? `<p class="scenario-label">The scenario</p><p class="scenario-title">${escapeHTML(scenario.title)}</p><div class="scenario">${cleanHTML(scenario.sec)}</div>` : `<div class="scenario"><p>${escapeHTML(labMeta?.summary || "")}</p></div>`}
  <div class="who">${name ? `Completed by<b>${escapeHTML(name)}</b>` : ""}${escapeHTML(date)}</div>
  <div class="stats">
    <div class="stat"><b>${done}/${total || "–"}</b><span>Blocks complete</span></div>
    <div class="stat"><b>${answeredCount}/${ordered.length}</b><span>Questions answered</span></div>
    <div class="stat"><b>${screenshotsAddedCount()}</b><span>Screenshots</span></div>
    <div class="stat"><b>${checkRows.filter((c) => c.passed).length}/${(window.UPEPO_CHECK_IDS || {})[labId]?.length || "–"}</b><span>Checks passed</span></div>
  </div>
  <div class="cover-foot"><span>Upepo Labs · the breath between theory and mastery</span><span>${escapeHTML(track.cert || "")}</span></div>
</section>
<div class="bar"></div>
<section class="page">
  <div class="run"><span><img src="${base}assets/brand/upepo-mark.png" alt="">Upepo Labs · ${escapeHTML(providerName)} Lab ${escapeHTML(String(labMeta?.num ?? ""))}</span><span>${escapeHTML(name || "")}</span></div>
  ${briefAnswer?.value ? `<h2>In short</h2><div class="brief">${para(briefAnswer.value)}</div>` : ""}
  <h2>The challenge</h2>
  <div class="context">${scenario ? `<p>${escapeHTML(firstSentence(scenario.sec))}</p>` : ""}${missionLine ? `<p>${escapeHTML(missionLine)}</p>` : ""}</div>
  <h2>What ${name ? escapeHTML(name.split(" ")[0]) : "the learner"} did</h2>
  ${chapters}
  ${reflections ? `<h2>Reflections</h2>${reflections}` : ""}
  ${learnedLine ? `<h2>What was learned</h2><p>${escapeHTML(learnedLine)}</p>` : ""}
  <div class="end"><img src="${base}assets/brand/upepo-mark.png" alt=""><div><b>Built hands-on with Upepo Labs.</b><br>The work in this story was done by the learner, and each check above was confirmed by Upepo Labs Check My Work. ${escapeHTML(location.href.split("#")[0].split("?")[0])}</div></div>
</section>
</div>
<script>
window.onload = function () {
  var imgs = Array.prototype.slice.call(document.images);
  var ready = Promise.all(imgs.map(function (i) { return i.complete ? 0 : new Promise(function (r) { i.onload = i.onerror = r; }); }));
  Promise.all([ready, document.fonts ? document.fonts.ready : 0]).then(function () { setTimeout(function () { window.print(); }, 400); });
};
<\/script>
</body></html>`;

      function screenshotsAddedCount() {
        // Counted before the build section renders, so count directly.
        return $$("[data-screenshot]", labRoot).filter((input) => {
          const key = input.dataset.screenshot;
          return $(`[data-preview="${CSS.escape(key)}"]`)?.getAttribute("src") || shots[key]?.image;
        }).length;
      }
    };

    $$("[data-download-pdf]").forEach((btn) =>
      btn.addEventListener("click", async () => {
        const w = window.open("", "_blank");
        if (!w) {
          alert("Please allow pop-ups for this site to create your PDF report.");
          return;
        }
        w.document.write('<p style="font:16px system-ui;padding:2rem">Preparing your report…</p>');
        const name = reportName();
        // Wait (briefly) for screenshots synced from the account.
        await Promise.race([accountSync, new Promise((r) => setTimeout(r, 5000))]);
        const html = buildReport(name);
        w.document.open();
        w.document.write(html);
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
      if (label && topic !== "other") label.textContent = `new ${option.textContent} labs`;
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

  // Upepo Kiota application: opens the learner's email app with the
  // application filled in, addressed to the Upepo ecosystem team.
  // Once the Kiota site is live (kiotaUrl in config.js), applications go
  // there: Apply buttons point to its /apply page and the email form is hidden.
  const KIOTA_URL = /^https:\/\//.test(CFG.kiotaUrl || "") ? CFG.kiotaUrl.replace(/\/+$/, "") : "";
  if (KIOTA_URL) {
    $$("[data-kiota-apply]").forEach((a) => { a.href = `${KIOTA_URL}/apply`; });
    $$("[data-kiota-site]").forEach((a) => { a.href = KIOTA_URL; });
    const moved = $("[data-kiota-moved]");
    if (moved) moved.hidden = false;
    const oldForm = $("[data-kiota-form]");
    if (oldForm) oldForm.hidden = true;
  }
  const kiotaForm = KIOTA_URL ? null : $("[data-kiota-form]");
  if (kiotaForm) {
    const KIOTA_EMAIL = CFG.kiotaEmail || "upepoecosystem@gmail.com";
    kiotaForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const f = kiotaForm;
      const v = (n) => f.elements[n].value.trim();
      if (!v("name") || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v("email")) || !v("project") || !v("pitch") || !v("problem"))
        return formAlert(f, "error", "Please add your name, a valid email, the project name, a one-sentence pitch and the problem.");
      if (v("link") && !/^https?:\/\/\S+$/i.test(v("link")))
        return formAlert(f, "error", "The link should start with https://");
      const body = [
        `Name: ${v("name")}`,
        `Email: ${v("email")}`,
        `Project: ${v("project")}`,
        `In one sentence: ${v("pitch")}`,
        `Stage: ${v("stage")}`,
        `Team: ${v("team")}`,
        `Link: ${v("link") || "-"}`,
        `Where it started: ${v("origin") || "-"}`,
        "",
        "The problem, and how we know it's real:",
        v("problem"),
      ].join("\n");
      location.href = `mailto:${KIOTA_EMAIL}?subject=${encodeURIComponent(`Upepo Kiota application: ${v("project")}`)}&body=${encodeURIComponent(body)}`;
      formAlert(f, "success", `Your email app should open with your application ready to send. If it doesn't, email ${KIOTA_EMAIL} with the same details.`);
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

  /* ---------------------------------------------------------------------
     Lab ratings, verified showcase, cohorts and email settings
  --------------------------------------------------------------------- */

  const fmtDay = (iso) =>
    iso ? new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "";
  const daysAgo = (iso) => (iso ? (Date.now() - Date.parse(iso)) / 864e5 : Infinity);

  // Public averages: only labs with at least three ratings, all from
  // learners who verified the lab. Cached for ten minutes.
  const RATINGS_KEY = "upepo-ratings";
  const loadRatings = async () => {
    try {
      const c = JSON.parse(sessionStorage.getItem(RATINGS_KEY) || "null");
      if (c && Date.now() - c.at < 6e5) return c.map;
    } catch {}
    const { data, error } = await publicRpc("get_lab_ratings");
    if (error) return {};
    const map = Object.fromEntries((Array.isArray(data) ? data : []).map((r) => [r.lab_id, r]));
    try { sessionStorage.setItem(RATINGS_KEY, JSON.stringify({ at: Date.now(), map })); } catch {}
    return map;
  };
  const ratingLabel = (r) => `${Number(r.average).toFixed(1)} out of 5 from ${r.ratings} verified learner${r.ratings === 1 ? "" : "s"}`;
  const paintRatings = (map) => {
    $$("[data-lab-card]").forEach((card) => {
      const r = map[card.dataset.labCard];
      const meta = $(".lab-meta", card);
      if (!r || !meta || $(".lab-rating", meta)) return;
      const s = document.createElement("span");
      s.className = "lab-rating";
      s.title = ratingLabel(r);
      s.innerHTML = `<span aria-hidden="true">★</span> ${Number(r.average).toFixed(1)}<span class="sr-only"> stars, ${escapeHTML(ratingLabel(r))}</span>`;
      meta.insertBefore(s, meta.lastElementChild);
    });
    const r = IS_LAB && map[labId];
    const heroMeta = r && $(".lab-detail-meta");
    if (heroMeta && !$(".lab-rating", heroMeta)) {
      const s = document.createElement("span");
      s.className = "lab-rating";
      s.innerHTML = `<span aria-hidden="true">★</span> ${Number(r.average).toFixed(1)} · ${r.ratings} ratings from verified learners`;
      heroMeta.appendChild(s);
    }
  };
  if (AUTH_ENABLED && ($("[data-lab-grid]") || $("[data-lab-card]") || IS_LAB)) {
    loadRatings().then((map) => {
      if (!Object.keys(map).length) return;
      paintRatings(map);
      // Lab grids re-render as progress changes; keep the stars on them.
      const main = $("main") || document.body;
      let queued = false;
      new MutationObserver(() => {
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => { queued = false; paintRatings(map); });
      }).observe(main, { childList: true, subtree: true });
    });
  }

  // "Rate this lab": open to signed-in learners once the lab is verified.
  if (IS_LAB && AUTH_ENABLED && labMeta && !labMeta.comingSoon) {
    (async () => {
      const user = await getUser();
      if (!user) return;
      const sb = await getSupabase();
      const sections = $$(":scope > section", labRoot);
      const anchor =
        sections.find((s) => $(".eyebrow", s)?.textContent.trim() === "What You Learned") ||
        $("#exam-practice", labRoot);
      const box = document.createElement("section");
      box.className = "lab-detail-section rate-lab";
      box.id = "rate-lab";
      if (anchor) anchor.before(box);
      else labRoot.appendChild(box);
      const head = `<div class="section-heading"><p class="eyebrow">Your verdict</p><h2>Rate This Lab</h2></div>`;

      const render = async () => {
        const [{ data: ver }, { data: mine }] = await Promise.all([
          sb.from("lab_verifications").select("lab_id").eq("user_id", user.id).eq("lab_id", labId).maybeSingle(),
          sb.from("lab_ratings").select("stars, comment").eq("user_id", user.id).eq("lab_id", labId).maybeSingle(),
        ]);
        if (!ver) {
          box.innerHTML = `${head}<p class="muted">Once Check My Work verifies this lab, you can rate it. Ratings come only from learners who finished the build, so they mean something.</p>`;
          return;
        }
        const stars = mine?.stars || 0;
        box.innerHTML = `${head}
          <form class="rate-form" data-rate-form>
            <fieldset class="star-input">
              <legend>How useful was this lab?</legend>
              ${[1, 2, 3, 4, 5].map((n) => `
                <label class="${n <= stars ? "on" : ""}"><input type="radio" name="stars" value="${n}" ${n === stars ? "checked" : ""} required><span aria-hidden="true">★</span><span class="sr-only">${n} star${n === 1 ? "" : "s"}</span></label>`).join("")}
            </fieldset>
            <label for="rate-comment">What would make it better? <span class="muted">(optional, only the Upepo team sees this)</span></label>
            <textarea id="rate-comment" name="comment" rows="3" maxlength="1000">${escapeHTML(mine?.comment || "")}</textarea>
            <div class="pc-actions">
              <button class="button button-primary button-sm" type="submit">${mine ? "Update rating" : "Send rating"}</button>
              <span class="small" data-rate-msg role="status">${mine ? "Thanks, your rating is saved." : ""}</span>
            </div>
          </form>`;
        const form = $("[data-rate-form]", box);
        const paint = (v) => $$(".star-input label", form).forEach((l, i) => l.classList.toggle("on", i < v));
        form.addEventListener("change", (e) => { if (e.target.name === "stars") paint(Number(e.target.value)); });
        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          const msg = $("[data-rate-msg]", form);
          const v = Number(form.elements.stars.value);
          if (!v) { msg.textContent = "Choose from 1 to 5 stars."; return; }
          msg.textContent = "Saving…";
          const { error } = await sb.from("lab_ratings").upsert(
            { user_id: user.id, lab_id: labId, stars: v, comment: form.elements.comment.value.trim() || null, updated_at: new Date().toISOString() },
            { onConflict: "user_id,lab_id" }
          );
          msg.textContent = error ? "Could not save your rating. Try again." : "Thanks, your rating is saved.";
          if (!error) { try { sessionStorage.removeItem(RATINGS_KEY); } catch {} }
        });
      };
      await render();
      // Verification can happen while the page is open (Check My Work).
      let t;
      labRoot.addEventListener("upepo:progress", () => {
        if ($("[data-rate-form]", box)) return;
        clearTimeout(t);
        t = setTimeout(render, 1500);
      });
    })().catch(() => {});
  }

  // Verified showcase
  const scRoot = $("[data-showcase]");
  if (scRoot) {
    (async () => {
      const alertEl = $("[data-sc-alert]");
      const say = (html) => { alertEl.innerHTML = html; alertEl.hidden = false; };
      if (!AUTH_ENABLED) { say("The showcase appears once accounts are switched on for this site."); return; }
      const B = await loadBadges();
      const { data, error } = await publicRpc("get_showcase", { p_limit: 200 });
      if (error || !data) { say("The showcase couldn't load. Refresh to try again."); return; }
      const stats = $("[data-sc-stats]");
      if (data.builders) {
        stats.innerHTML = `<span><b>${data.builders}</b> builder${data.builders === 1 ? "" : "s"}</span><span><b>${data.verified_labs}</b> verified lab${data.verified_labs === 1 ? "" : "s"}</span>`;
        stats.hidden = false;
      }
      const grid = $("[data-sc-grid]");
      const people = (data.people || []).map((p) => ({ ...p, labs: (p.labs || []).map((l) => ({ ...l, lab: labById(l.lab_id) })).filter((l) => l.lab) }));
      const card = (p) => {
        const shown = p.labs.slice(0, 8);
        const more = p.labs.length - shown.length;
        return `<a class="sc-card" href="portfolio.html?u=${encodeURIComponent(p.handle)}">
          <div class="sc-id">
            <span class="avatar">${escapeHTML(initials(p.name || p.handle))}</span>
            <div><h3>${escapeHTML(p.name || p.handle)}</h3>
              <p class="small muted">${p.verified} verified lab${p.verified === 1 ? "" : "s"}${p.live ? ` · ${p.live} verified live` : ""} · latest ${escapeHTML(fmtDay(p.latest))}</p></div>
          </div>
          ${(p.certificates || []).length ? `<p class="sc-certs">${p.certificates.map((c) => `<span class="pro-chip">🎓 ${escapeHTML(certTitle(B, c))}</span>`).join(" ")}</p>` : ""}
          <div class="sc-badges">${shown.map((l) => B.labSVG(l.lab, l.method, 46)).join("")}${more > 0 ? `<span class="sc-more">+${more}</span>` : ""}</div>
          <span class="text-link small">View portfolio</span>
        </a>`;
      };
      const draw = () => {
        const want = $("[data-sc-filter]").value;
        const list = want ? people.filter((p) => p.labs.some((l) => l.lab.provider === want)) : people;
        grid.innerHTML = list.map(card).join("");
        if (!people.length) say('No one is listed yet. <a href="dashboard.html#portfolio">Be the first</a>: verify a lab, then turn on the showcase listing on your dashboard.');
        else if (!list.length) say("No listed builders have verified labs in that area yet.");
        else alertEl.hidden = true;
      };
      $("[data-sc-filter]").addEventListener("change", draw);
      draw();
    })().catch(() => {});
  }

  // Cohorts: the instructor's view, and the page a join link opens.
  const coRoot = $("[data-cohort-page]");
  if (coRoot) {
    (async () => {
      const alertEl = $("[data-co-alert]");
      const say = (html, kind = "info") => { alertEl.className = `alert alert-${kind}`; alertEl.innerHTML = html; alertEl.hidden = false; };
      const params = new URLSearchParams(location.search);
      const code = (params.get("join") || "").trim().toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 8);
      if (!AUTH_ENABLED) { say("Cohorts need accounts, which aren't switched on for this site yet."); return; }
      const user = await getUser();
      if (!user) {
        const next = encodeURIComponent(`cohort.html${code ? `?join=${code}` : ""}`);
        say(`<a href="signin.html?next=${next}">Sign in</a> or <a href="signup.html?next=${next}">create a free account</a> to ${code ? "join this cohort" : "manage your cohorts"}.`);
        return;
      }
      const sb = await getSupabase();

      if (code) {
        const { data: peek } = await sb.rpc("peek_cohort", { p_code: code });
        if (!peek) { say("No cohort has that code. Check the link with your instructor: they may have issued a new one.", "error"); return; }
        $("[data-co-title]").textContent = `Join ${peek.name}`;
        $("[data-co-lead]").textContent = `${peek.instructor} invited you to follow the labs together.`;
        if (peek.member) { say(`You're already in <strong>${escapeHTML(peek.name)}</strong>. <a href="dashboard.html#cohorts">Go to your dashboard</a>.`, "success"); return; }
        const panel = $("[data-co-join]");
        $("[data-co-join-name]").textContent = peek.name;
        $("[data-co-join-instructor]").textContent = peek.instructor;
        panel.hidden = false;
        $("[data-co-join-btn]").addEventListener("click", async (e) => {
          e.target.disabled = true;
          const { data, error } = await sb.rpc("join_cohort", { p_code: code });
          if (error) { e.target.disabled = false; say(escapeHTML(error.message || "Could not join. Try again."), "error"); return; }
          panel.hidden = true;
          say(`You've joined <strong>${escapeHTML(data.name)}</strong>. <a href="labs.html">Pick a lab</a> or <a href="dashboard.html#cohorts">go to your dashboard</a>.`, "success");
        });
        return;
      }

      const { data: mine, error } = await sb.rpc("my_cohorts");
      if (error || !mine) { say("Your cohorts couldn't load. Refresh to try again.", "error"); return; }
      if (!mine.teams && !mine.owned.length) { $("[data-co-teams]").hidden = false; return; }
      $("[data-co-owner]").hidden = false;
      const newForm = $("[data-co-new]");
      if (!mine.teams) {
        newForm.hidden = true;
        say('Your Teams plan has ended, so you can\'t create new cohorts. Your existing cohorts stay visible. <a href="teams.html">Renew Teams</a>.');
      }
      const listEl = $("[data-co-list]");
      const reportEl = $("[data-co-report]");
      const inviteUrl = (c) => new URL(`cohort.html?join=${c.join_code}`, location.href).href;
      let owned = mine.owned;

      const drawList = () => {
        listEl.innerHTML = owned.length
          ? owned.map((c) => `
            <div class="co-item" data-id="${escapeHTML(c.id)}">
              <div><h3>${escapeHTML(c.name)}</h3>
                <p class="small muted">${c.members} learner${c.members === 1 ? "" : "s"} · created ${escapeHTML(fmtDay(c.created_at))} · join code <code>${escapeHTML(c.join_code)}</code></p></div>
              <div class="pc-actions">
                <button class="button button-primary button-sm" type="button" data-act="report">View progress</button>
                <button class="button button-secondary button-sm" type="button" data-act="copy">Copy invite link</button>
                <button class="button button-ghost button-sm" type="button" data-act="rotate">New code</button>
                <button class="button button-ghost button-sm" type="button" data-act="delete">Delete</button>
              </div>
            </div>`).join("")
          : '<p class="muted">No cohorts yet. Create one, then share its invite link with your learners.</p>';
      };

      const csvCell = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
      const drawReport = (r) => {
        const checkIds = window.UPEPO_CHECK_IDS || {};
        const order = new Map(LABS.map((l, i) => [l.id, i]));
        const labIds = [...new Set(r.members.flatMap((m) => Object.keys(m.labs || {})))]
          .filter((id) => labById(id))
          .sort((a, b) => order.get(a) - order.get(b));
        const lastActive = (m) => Object.values(m.labs || {}).map((x) => x.at).filter(Boolean).sort().pop();
        const cellFor = (m, id) => {
          const x = (m.labs || {})[id];
          const total = (checkIds[id] || []).length;
          if (!x) return `<td class="co-cell"><span class="sr-only">Not started</span></td>`;
          const when = x.at ? `, last active ${fmtDay(x.at)}` : "";
          if (x.v) return `<td class="co-cell is-verified" title="Verified${escapeHTML(when)}">✓<span class="sr-only"> verified</span></td>`;
          const stuck = daysAgo(x.at) > 7;
          const label = `${x.b} block${x.b === 1 ? "" : "s"} done, ${x.c} of ${total} checks passed${when}`;
          return `<td class="co-cell is-started${stuck ? " is-stuck" : ""}" title="${escapeHTML(label)}">${x.c}/${total}<span class="sr-only"> checks passed${stuck ? ", inactive for over a week" : ""}</span></td>`;
        };
        const stuckRows = labIds.map((id) => {
          const started = r.members.filter((m) => (m.labs || {})[id]);
          const verified = started.filter((m) => m.labs[id].v);
          const stuck = started.filter((m) => !m.labs[id].v && daysAgo(m.labs[id].at) > 7);
          return { id, started: started.length, verified: verified.length, stuck: stuck.length };
        }).filter((s) => s.stuck).sort((a, b) => b.stuck - a.stuck).slice(0, 5);
        const verifiedTotal = r.members.reduce((n, m) => n + Object.values(m.labs || {}).filter((x) => x.v).length, 0);
        const active7 = r.members.filter((m) => daysAgo(lastActive(m)) <= 7).length;

        reportEl.innerHTML = `
          <div class="co-report-head">
            <div><p class="eyebrow">Progress</p><h2>${escapeHTML(r.name)}</h2></div>
            <button class="button button-secondary button-sm" type="button" data-co-csv>Download CSV</button>
          </div>
          <div class="dash-grid">
            <div class="kpi"><span>Learners</span><strong>${r.members.length}</strong><small>in this cohort</small></div>
            <div class="kpi"><span>Active</span><strong>${active7}</strong><small>in the last 7 days</small></div>
            <div class="kpi"><span>Labs verified</span><strong>${verifiedTotal}</strong><small>across the cohort</small></div>
            <div class="kpi"><span>Labs in use</span><strong>${labIds.length}</strong><small>started by someone</small></div>
          </div>
          ${stuckRows.length ? `<div class="panel co-stuck"><h3>Where people are stuck</h3><ul>${stuckRows.map((s) =>
            `<li><a href="${escapeHTML(s.id)}.html">${escapeHTML(labById(s.id).title)}</a>: ${s.stuck} learner${s.stuck === 1 ? "" : "s"} started but inactive for over a week (${s.verified} of ${s.started} verified)</li>`).join("")}</ul></div>` : ""}
          ${r.members.length ? `
          <div class="co-table-wrap" tabindex="0" role="region" aria-label="Cohort progress by learner and lab">
            <table class="co-table">
              <thead><tr><th scope="col">Learner</th><th scope="col">Verified</th><th scope="col">Last active</th>
                ${labIds.map((id) => { const l = labById(id); return `<th scope="col" class="co-lab" title="${escapeHTML(l.title)}"><a href="${escapeHTML(id)}.html">${escapeHTML((TRACKS[l.provider]?.short || l.provider).replace("Microsoft ", ""))} ${l.num}</a></th>`; }).join("")}
                <th scope="col"><span class="sr-only">Remove</span></th></tr></thead>
              <tbody>${r.members.map((m) => `
                <tr><th scope="row"><span class="co-name">${escapeHTML(m.name)}</span><small>${escapeHTML(m.email || "")}</small></th>
                  <td>${Object.values(m.labs || {}).filter((x) => x.v).length}</td>
                  <td>${escapeHTML(fmtDay(lastActive(m)) || "–")}</td>
                  ${labIds.map((id) => cellFor(m, id)).join("")}
                  <td><button class="button button-ghost button-sm" type="button" data-remove="${escapeHTML(m.user_id)}" aria-label="Remove ${escapeHTML(m.name)} from the cohort">Remove</button></td></tr>`).join("")}
              </tbody>
            </table>
          </div>
          <p class="small muted co-legend"><span class="co-key is-verified">✓</span> verified · <span class="co-key is-started">2/3</span> checks passed so far · <span class="co-key is-started is-stuck">1/3</span> inactive for over a week. Learners appear here once they join with your invite link.</p>`
          : '<p class="muted">No learners yet. Copy the invite link above and share it with your cohort.</p>'}`;
        reportEl.hidden = false;

        $("[data-co-csv]", reportEl).addEventListener("click", () => {
          const rows = [["Learner", "Email", "Joined", "Lab", "Lab title", "Blocks done", "Checks passed", "Checks in lab", "Verified", "Last active"]];
          r.members.forEach((m) => {
            const ids = Object.keys(m.labs || {}).filter((id) => labById(id));
            if (!ids.length) rows.push([m.name, m.email, m.joined_at, "", "", "", "", "", "", ""]);
            ids.forEach((id) => {
              const x = m.labs[id];
              rows.push([m.name, m.email, m.joined_at, id, labById(id).title, x.b, x.c, (checkIds[id] || []).length, x.v ? "yes" : "no", x.at || ""]);
            });
          });
          const blob = new Blob([rows.map((row) => row.map(csvCell).join(",")).join("\r\n")], { type: "text/csv" });
          const a = document.createElement("a");
          a.href = URL.createObjectURL(blob);
          a.download = `${r.name.replace(/[^\w-]+/g, "-").toLowerCase()}-progress.csv`;
          a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 5000);
        });
        current = r;
      };

      let current = null;
      reportEl.addEventListener("click", async (e) => {
          const r = current;
          const id = r && e.target.closest("[data-remove]")?.dataset.remove;
          if (!id) return;
          const m = r.members.find((x) => x.user_id === id);
          if (!confirm(`Remove ${m?.name || "this learner"} from ${r.name}? Their own progress isn't deleted.`)) return;
          const { error: err } = await sb.rpc("leave_cohort", { p_cohort: r.id, p_user: id });
          if (err) { say("Could not remove the learner. Try again.", "error"); return; }
          openReport(r.id);
          const c = owned.find((x) => x.id === r.id);
          if (c) { c.members = Math.max(0, c.members - 1); drawList(); }
      });

      const openReport = async (id) => {
        reportEl.hidden = false;
        reportEl.innerHTML = '<p class="muted">Loading progress…</p>';
        const { data: r, error: err } = await sb.rpc("cohort_report", { p_cohort: id });
        if (err || !r) { reportEl.innerHTML = '<p class="muted">Progress couldn\'t load. Try again.</p>'; return; }
        drawReport(r);
      };

      listEl.addEventListener("click", async (e) => {
        const btn = e.target.closest("[data-act]");
        if (!btn) return;
        const c = owned.find((x) => x.id === btn.closest("[data-id]").dataset.id);
        const act = btn.dataset.act;
        if (act === "report") { await openReport(c.id); reportEl.scrollIntoView({ behavior: "smooth", block: "start" }); }
        if (act === "copy") copyText(inviteUrl(c), btn);
        if (act === "rotate") {
          if (!confirm(`Issue a new join code for ${c.name}? The old invite link stops working. Learners already in the cohort stay in it.`)) return;
          const { data: newCode, error: err } = await sb.rpc("rotate_cohort_code", { p_cohort: c.id });
          if (!err && newCode) { c.join_code = newCode; drawList(); }
        }
        if (act === "delete") {
          if (!confirm(`Delete ${c.name}? Learners keep their own progress, but you'll no longer see it here.`)) return;
          const { error: err } = await sb.rpc("delete_cohort", { p_cohort: c.id });
          if (!err) { owned = owned.filter((x) => x.id !== c.id); drawList(); reportEl.hidden = true; }
        }
      });

      newForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const name = newForm.elements.name.value.trim();
        if (name.length < 3) return;
        const { data: c, error: err } = await sb.rpc("create_cohort", { p_name: name });
        if (err || !c) { say(escapeHTML(err?.message || "Could not create the cohort."), "error"); return; }
        owned = [{ ...c, members: 0 }, ...owned];
        newForm.reset();
        drawList();
        say(`Created <strong>${escapeHTML(c.name)}</strong>. Share its invite link: <code>${escapeHTML(inviteUrl(c))}</code>`, "success");
      });

      drawList();
      if (owned.length === 1) openReport(owned[0].id);
    })().catch(() => {});
  }

  // Dashboard: cohorts you're in, and email settings.
  const settings = $("[data-dash-settings]");
  if (settings && AUTH_ENABLED) {
    (async () => {
      const user = await getUser();
      if (!user) return;
      const sb = await getSupabase();
      settings.hidden = false;

      const emailToggle = $("[data-email-toggle]");
      const emailMsg = $("[data-email-msg]");
      const { data: prof } = await sb.from("profiles").select("email_opt_out").eq("id", user.id).maybeSingle();
      emailToggle.checked = !prof?.email_opt_out;
      emailToggle.addEventListener("change", async () => {
        emailMsg.textContent = "Saving…";
        const { error } = await sb.from("profiles").update({ email_opt_out: !emailToggle.checked }).eq("id", user.id);
        emailMsg.textContent = error ? "Could not save. Try again." : emailToggle.checked ? "Progress emails are on." : "Progress emails are off.";
      });

      const listEl = $("[data-cc-list]");
      const msg = $("[data-cc-msg]");
      const draw = async () => {
        const { data: mine } = await sb.rpc("my_cohorts");
        if (!mine) return;
        $("[data-cc-run]").hidden = !(mine.teams || mine.owned.length);
        listEl.innerHTML = mine.joined.map((c) => `
          <li><span><strong>${escapeHTML(c.name)}</strong><small>Run by ${escapeHTML(c.instructor)}, who can see your lab progress</small></span>
            <button class="button button-ghost button-sm" type="button" data-leave="${escapeHTML(c.id)}" data-name="${escapeHTML(c.name)}">Leave</button></li>`).join("");
      };
      listEl.addEventListener("click", async (e) => {
        const btn = e.target.closest("[data-leave]");
        if (!btn) return;
        if (!confirm(`Leave ${btn.dataset.name}? Your instructor will no longer see your progress.`)) return;
        const { error } = await sb.rpc("leave_cohort", { p_cohort: btn.dataset.leave });
        msg.textContent = error ? "Could not leave. Try again." : `You've left ${btn.dataset.name}.`;
        draw();
      });
      $("[data-cc-join]").addEventListener("submit", (e) => {
        e.preventDefault();
        const code = e.target.elements.code.value.trim().toUpperCase().replace(/[^A-Z0-9]/g, "");
        if (code.length !== 8) { msg.textContent = "Join codes are 8 letters and numbers."; return; }
        // The join page shows what the instructor will see before joining.
        location.href = `cohort.html?join=${code}`;
      });
      draw();
    })().catch(() => {});
  }

  // Unsubscribe link from an email
  const unsubRoot = $("[data-unsubscribe]");
  if (unsubRoot) {
    const params = new URLSearchParams(location.search);
    const u = params.get("u") || "";
    const t = params.get("t") || "";
    const alertEl = $("[data-unsub-alert]");
    const say = (text, kind) => { alertEl.className = `alert alert-${kind}`; alertEl.textContent = text; alertEl.hidden = false; };
    if (!u || !t || !CFG.supabaseUrl) {
      $("[data-unsub-actions]").hidden = true;
      say("This page needs the link from one of our emails. You can also turn emails off on your dashboard.", "info");
    }
    $("[data-unsub-btn]").addEventListener("click", async (e) => {
      e.target.disabled = true;
      try {
        const res = await fetch(`${CFG.supabaseUrl}/functions/v1/learner-emails?u=${encodeURIComponent(u)}&t=${encodeURIComponent(t)}`, { method: "POST" });
        const body = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(body.error || "failed");
        $("[data-unsub-actions]").hidden = true;
        say("Done. We won't send you progress emails any more.", "success");
      } catch (err) {
        e.target.disabled = false;
        say(err.message && err.message !== "failed" ? err.message : "That didn't work. Try again, or turn emails off on your dashboard.", "error");
      }
    });
  }

  // Footer year
  $$("[data-year]").forEach((el) => (el.textContent = new Date().getFullYear()));
})();
