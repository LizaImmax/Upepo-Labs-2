/* Upepo Labs → GitHub: keeps the learner's GitHub connection in this
   browser and publishes a lab as a repository through GitHub's REST API.
   The token only ever goes to api.github.com. */
(function () {
  const KEY = "upepo-github";
  const API = "https://api.github.com";

  const getConn = () => {
    try {
      const c = JSON.parse(localStorage.getItem(KEY) || "null");
      return c && c.token ? c : null;
    } catch {
      return null;
    }
  };
  const saveConn = (c) => localStorage.setItem(KEY, JSON.stringify(c));
  const clear = () => localStorage.removeItem(KEY);

  async function api(token, path, init = {}) {
    const res = await fetch(API + path, {
      ...init,
      headers: {
        Accept: "application/vnd.github+json",
        Authorization: `Bearer ${token}`,
        "X-GitHub-Api-Version": "2022-11-28",
        ...(init.body ? { "Content-Type": "application/json" } : {}),
      },
    });
    if (res.status === 204) return null;
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      const err = new Error((data && data.message) || `GitHub returned ${res.status}`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  // Checks a token and returns { token, login, avatar, name }.
  async function verify(token) {
    const me = await api(token, "/user");
    return { token, login: me.login, avatar: me.avatar_url, name: me.name || me.login, at: new Date().toISOString() };
  }

  const toBase64 = (text) => {
    const bytes = new TextEncoder().encode(text);
    let bin = "";
    for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(bin);
  };
  const blobToBase64 = (blob) =>
    new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result).split(",")[1] || "");
      r.onerror = reject;
      r.readAsDataURL(blob);
    });

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  // files: [{ path, text } | { path, base64 }]. Creates the repository if it
  // doesn't exist, then commits every file on top of the default branch.
  async function publish({ token, owner, repo, description, homepage, files, message, onStep = () => {} }) {
    let info;
    try {
      info = await api(token, `/repos/${owner}/${repo}`);
    } catch (e) {
      if (e.status !== 404) throw e;
      onStep("Creating the repository…");
      info = await api(token, "/user/repos", {
        method: "POST",
        body: JSON.stringify({ name: repo, description, homepage, auto_init: true, private: false, has_wiki: false }),
      });
    }
    const branch = info.default_branch || "main";

    // A brand-new repository can take a moment before its branch exists.
    let ref = null;
    for (let i = 0; i < 6 && !ref; i++) {
      try {
        ref = await api(token, `/repos/${owner}/${repo}/git/ref/heads/${branch}`);
      } catch (e) {
        if (i === 5) throw e;
        await sleep(1200);
      }
    }
    const parent = ref.object.sha;
    const parentCommit = await api(token, `/repos/${owner}/${repo}/git/commits/${parent}`);

    const tree = [];
    let n = 0;
    for (const f of files) {
      onStep(`Uploading ${++n} of ${files.length}: ${f.path}`);
      const blob = await api(token, `/repos/${owner}/${repo}/git/blobs`, {
        method: "POST",
        body: JSON.stringify({ content: f.base64 ?? toBase64(f.text ?? ""), encoding: "base64" }),
      });
      tree.push({ path: f.path, mode: "100644", type: "blob", sha: blob.sha });
    }
    onStep("Committing…");
    const newTree = await api(token, `/repos/${owner}/${repo}/git/trees`, {
      method: "POST",
      body: JSON.stringify({ base_tree: parentCommit.tree.sha, tree }),
    });
    const commit = await api(token, `/repos/${owner}/${repo}/git/commits`, {
      method: "POST",
      body: JSON.stringify({ message, tree: newTree.sha, parents: [parent] }),
    });
    await api(token, `/repos/${owner}/${repo}/git/refs/heads/${branch}`, {
      method: "PATCH",
      body: JSON.stringify({ sha: commit.sha }),
    });
    return { url: info.html_url, commit: commit.sha, created: !info.pushed_at || info.size === 0 };
  }

  window.UpepoGitHub = { getConn, saveConn, clear, verify, publish, blobToBase64, toBase64 };
})();
