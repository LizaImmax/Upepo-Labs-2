BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/apis/partner-api"
V2 = '''# ------------------------------------------------------------ version 2
from fastapi import Query


@app.get("/v2/orders")
def list_orders_v2(
    limit: int = Query(50, ge=1, le=100, description="Orders per page (at most 100)"),
    after: int = Query(0, ge=0, description="Return orders with an id greater than this"),
    client: str = Depends(current_client),
):
    """Orders in id order, one page at a time. Pass next_after to get the following page."""
    page = [o for o in ORDERS if o["id"] &gt; after][:limit]
    return {"data": page, "next_after": page[-1]["id"] if len(page) == limit else None}'''
WALK = '''"""Fetches every order from /v2/orders, page by page, the way a partner should."""
import json, os, urllib.request

KEY = os.environ.get("KEY", "")
after, pages, orders, size = 0, 0, 0, 0
while after is not None:
    req = urllib.request.Request(f"http://localhost:8000/v2/orders?limit=100&amp;after={after}", headers={"X-API-Key": KEY})
    body = urllib.request.urlopen(req).read()
    page = json.loads(body)
    pages, orders, size = pages + 1, orders + len(page["data"]), size + len(body)
    after = page["next_after"]
print(f"{pages} pages, {orders} orders, {size / 1024:.0f} KB in total")'''
KEYS = '''"""API keys: every request must send a valid X-API-Key header."""
import hashlib
import json
from pathlib import Path

from fastapi import Header, HTTPException, Request

KEYS = json.loads(Path(__file__).with_name("keys.json").read_text())


def current_client(request: Request, x_api_key: str | None = Header(default=None)) -&gt; str:
    if not x_api_key:
        raise HTTPException(401, "Missing X-API-Key header", headers={"WWW-Authenticate": "ApiKey"})
    client = KEYS.get(hashlib.sha256(x_api_key.encode()).hexdigest())
    if client is None:
        raise HTTPException(401, "Invalid API key", headers={"WWW-Authenticate": "ApiKey"})
    request.state.client = client
    return client'''
LIMIT = '''# ------------------------------------------------- rate limit per minute
import time
from collections import defaultdict

from fastapi import Depends, Response

LIMIT = 60
_counts = defaultdict(int)


def rate_limited(response: Response, client: str = Depends(current_client)) -&gt; str:
    window = int(time.time() // 60)
    bucket = window
    _counts[bucket] += 1
    remaining = LIMIT - _counts[bucket]
    if remaining &lt; 0:
        retry_after = 60 - int(time.time() % 60)
        raise HTTPException(429, f"Rate limit exceeded: {LIMIT} requests per minute",
                            headers={"Retry-After": str(retry_after)})
    response.headers["X-RateLimit-Limit"] = str(LIMIT)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    return client'''
LOG = '''# ------------------------------------------------------------ request log
import json
import time
import uuid

from fastapi import Request


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    entry = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "request_id": request_id,
        "client": getattr(request.state, "client", "-"),
        "method": request.method,
        "path": request.url.path,
        "status": response.status_code,
        "ms": round((time.perf_counter() - start) * 1000, 1),
    }
    with open("api.log", "a") as log:
        log.write(json.dumps(entry) + "\\n")
    response.headers["X-Request-ID"] = request_id
    return response'''
DEPRECATE = '''# ------------------------------------------------- version 1 is retiring
@app.middleware("http")
async def deprecate_v1(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/v1/"):
        response.headers["Deprecation"] = "true"
        response.headers["Sunset"] = "Sun, 31 Jan 2027 23:59:59 GMT"
        response.headers["Link"] = '&lt;/v2/orders&gt;; rel="successor-version"'
    return response'''
LAB = {
"provider": "apis", "num": 2,
"title": "The Partner Who Called 50,000 Times an Hour",
"description": "A scenario-based API lab: harden a FastAPI partner API with paginated version 2 endpoints, hashed API keys, per-client rate limits with 429 responses (and fix the shared-counter bug), request IDs and logs, and a deprecation plan for version 1.",
"eyebrow": "Foundational plan • APIs • Keys, Rate Limits, Paging &amp; Versioning",
"hero": "A delivery company opened its orders API to partner apps. One partner polled it 50,000 times an hour for the full order list, and the company's own customers couldn't check out. Add the controls every public API needs, and prove each one works.",
"maps_to": "AWS Certified Developer – Associate, Azure Developer Associate (AZ-204) and Google Professional Cloud Developer: API authentication, throttling, pagination, versioning and observability",
"time": "90–105 Minutes", "cost_meta": "Free: Python and FastAPI on your computer or a GitHub Codespace", "level": "Foundational",
"builds_on": "APIs Lab 1, where you built a menu API with validation and tests. Today the API is used by other companies' apps, so the questions are who is calling, how often, and how to change the API without breaking them.",
"prep": [
 "Python 3.10 or newer, on your computer or in a free <a href=\"https://github.com/codespaces\" target=\"_blank\" rel=\"noopener\">GitHub Codespace</a>",
 "A text editor and two terminal windows",
 "APIs Lab 1, or comfort reading a small FastAPI app",
 "💰 Cost: <strong>free</strong>. Everything runs locally with open-source tools",
 "About 1 hour 45 minutes",
],
"before_start": ("Set Up and Download the Partner API", """<pre>mkdir -p ~/partner-api &amp;&amp; cd ~/partner-api
python3 -m venv .venv &amp;&amp; source .venv/bin/activate
pip install --quiet "fastapi[standard]"
for f in app.py orders.py security.py make_keys.py; do curl -fsSLO """ + BASE + """/$f; done
cat app.py security.py</pre>
<p>Start the API in the first terminal and leave it running (it reloads when you save a file):</p>
<pre>fastapi dev app.py</pre>
<div class="info-card"><p>💡 In the second terminal, run <code>cd ~/partner-api &amp;&amp; source .venv/bin/activate</code> first. The orders are synthetic.</p></div>"""),
"context": ("What Changes When Strangers Use Your API", [
 "An API used only by your own app can trust its caller. Once partners use it, you need to know <strong>who</strong> is calling (authentication with API keys), stop any one caller from overwhelming it (<strong>rate limiting</strong>), return large results in pieces (<strong>pagination</strong>), and change it without breaking apps you don't control (<strong>versioning</strong>).",
 "These controls are standard in every serious API, from M-Pesa's Daraja to Stripe and the cloud providers' own. API gateways such as Amazon API Gateway, Azure API Management and Google Apigee provide them as configuration, but building them yourself once is the best way to understand what those settings do.",
]),
"scenario": ("Chakula Express's Lost Lunch Hour", [
 "Chakula Express (from APIs Lab 1) now lets partner apps, such as office-catering platform Duka Connect, read order data through a partner API.",
 "Duka Connect's app asked for <em>every</em> order, all 1,200 of them, every few seconds, from every installed copy. During Tuesday's lunch rush that reached 50,000 requests an hour. The server slowed to a crawl, and Chakula Express's own customers couldn't place orders for 40 minutes. Nobody could even say who was calling: the API had no keys and no logs.",
 "Aline Uwase, the CTO, asks: <em>\"Every caller needs its own key. No partner should ever be able to slow down our own app. Big lists must come in pages. And when we change the API, partners need time to move, with a clear warning.\"</em>",
]),
"mission": ("Identify, Limit, Page, Version, Log", "Measure the cost of the full order list, add a version 2 endpoint with cursor pagination, require hashed API keys, add a per-client rate limit with proper 429 responses (and fix the shared counter that lets one partner block everyone), log every request with an ID, and mark version 1 as deprecated with a retirement date."),
"decide": [
 "How should a partner fetch 1,200 orders without asking for all of them every time?",
 "How do you tell callers apart, and how should their keys be stored?",
 "What should a caller receive when it's sending too many requests?",
 "How do you change an API that other companies' apps depend on?",
],
"services": ("Ideas and Tools", [
 "<strong>Cursor pagination</strong>: each page says where to continue (<code>next_after</code>), so results stay consistent while new orders arrive.",
 "<strong>API key</strong>: a long random secret identifying a client, sent in a header (<code>X-API-Key</code>); the server stores only its hash.",
 "<strong>Rate limit</strong>: a cap on requests per client per time window; over it, the API answers <code>429 Too Many Requests</code> with <code>Retry-After</code>.",
 "<strong>Versioning</strong>: changes that would break callers go in a new version (<code>/v2/</code>), while the old one keeps working for a while.",
 "<strong>Deprecation headers</strong>: <code>Deprecation</code>, <code>Sunset</code> and <code>Link</code> tell callers an endpoint is retiring, when, and what replaces it.",
 "<strong>Request ID and structured logs</strong>: one ID per request, logged as JSON, so a support ticket can be traced to one line.",
], "Amazon API Gateway usage plans, Azure API Management policies and Google Apigee products offer keys, quotas and throttling as configuration, priced per million calls. A shared store such as Redis replaces the in-memory counters when an API runs on several servers."),
"glossary": [
 "<strong>Authentication</strong>: proving who the caller is (here, with an API key)",
 "<strong>401 Unauthorized</strong>: no valid credentials; <strong>403 Forbidden</strong>: valid credentials, but not allowed",
 "<strong>Hash</strong>: a one-way fingerprint; the server can check a key against it but can't recover the key from it",
 "<strong>Fixed window</strong>: a rate limit that counts requests per calendar minute",
 "<strong>Breaking change</strong>: a change that makes existing callers fail, such as renaming a field",
 "<strong>Middleware</strong>: code that runs around every request, such as logging",
 "<strong>Polling</strong>: asking repeatedly whether something has changed",
],
"architecture": """ Partner app (duka-connect) ─┐                     ┌─ X-API-Key → sha256 → keys.json → client name
 Own app (chakula-mobile) ───┼─► FastAPI ──────────┤  rate_limited: 60 per client per minute → 429 + Retry-After
 Support / curl ─────────────┘   middleware:       └─ endpoints
                                  log_requests → api.log (JSON, X-Request-ID)
                                  deprecate_v1 → Deprecation, Sunset, Link headers on /v1/*
   /v1/orders          all 1,200 orders (retiring 31 Jan 2027)
   /v1/orders/{id}     one order
   /v2/orders          ?limit≤100&amp;after=N → {"data": [...], "next_after": N}""",
"before_build": ("Where Should These Controls Live?", """<table>
<thead><tr><th></th><th>In the API code (today)</th><th>In an API gateway</th></tr></thead>
<tbody>
<tr><td>Understand exactly what happens</td><td>Yes</td><td>Through settings</td></tr>
<tr><td>Works across many servers</td><td>Needs a shared store (Redis)</td><td>Built in</td></tr>
<tr><td>Cost</td><td>Free</td><td>Per million calls</td></tr>
<tr><td>Partner portal for keys</td><td>Build it yourself</td><td>Often included</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> the concepts are the same either way. Once you've built them, a gateway's settings will make sense immediately.</p></div>""",
 "Explain to Aline, without jargon, how one partner's app could stop Chakula Express's own customers from ordering."),
"blocks": [
{"title": "Measure the Problem", "short": "Measure",
 "why": "Start with numbers. How big is the response Duka Connect asked for every few seconds, and what does that add up to at 50,000 requests an hour?",
 "do": """<ol>
<li>Request the full list once and measure it:</li>
</ol>
<pre>curl -s -o /dev/null -w "%{http_code} %{size_download} bytes in %{time_total}s\\n" localhost:8000/v1/orders</pre>
<ol start="2">
<li>Work out the hourly traffic:</li>
</ol>
<pre>python3 -c "print(f'{137515 * 50000 / 1e9:.1f} GB an hour, mostly orders the partner had already seen')"</pre>""",
 "expected": "<pre>200 137515 bytes in 0.017s\n6.9 GB an hour, mostly orders the partner had already seen</pre>",
 "check": "One call returns about 134 KB. At 50,000 calls an hour, that's almost 7 GB of repeated data.",
 "evidence": [("doc", "Block 1 - The cost of polling", "Explain why sending every order on every request wastes the server's time and the partner's data, even though each call is fast on its own.")]},
{"title": "Version 2 With Pagination", "short": "Paging",
 "why": "Changing <code>/v1/orders</code> to return pages would break every partner already using it, so the new design goes in <code>/v2/</code>. Cursor pagination returns up to 100 orders at a time plus <code>next_after</code>, the id to continue from, so a partner can fetch everything once and then ask only for orders newer than the last one it saw.",
 "do": """<ol>
<li>Add the version 2 endpoint to <code>app.py</code>:</li>
</ol>
<pre>cat &gt;&gt; app.py &lt;&lt;'EOF'
""" + V2 + """
EOF</pre>
<ol start="2">
<li>Try a small page, an oversized page, then walk all pages the way a partner should:</li>
</ol>
<pre>curl -s "localhost:8000/v2/orders?limit=3"; echo
curl -s -o /dev/null -w "%{http_code}\\n" "localhost:8000/v2/orders?limit=500"
cat &gt; walk.py &lt;&lt;'EOF'
""" + WALK + """
EOF
python walk.py</pre>""",
 "expected": "<pre>{\"data\":[{\"id\":1,\"restaurant\":\"Nyamirambo Bites\",…},{\"id\":2,…},{\"id\":3,…}],\"next_after\":3}\n422\n13 pages, 1200 orders, 135 KB in total</pre>",
 "check": "A page of 3 ends with <code>\"next_after\":3</code>, a limit of 500 is refused with <code>422</code>, and walking all pages returns exactly 1,200 orders.",
 "evidence": [("doc", "Block 2 - Why a cursor?", "After the first full walk, how would Duka Connect fetch only new orders? Why is next_after safer than page numbers when new orders keep arriving?")]},
{"title": "Require API Keys", "short": "Keys",
 "why": "Every caller now needs its own key, so you know who is calling and can switch off one partner without affecting others. The server stores only a SHA-256 hash of each key: if <code>keys.json</code> leaks, the keys themselves don't.",
 "do": """<ol>
<li>Create a key for the company's own app and one for the partner. Keep them in shell variables for this lab:</li>
</ol>
<pre>python make_keys.py chakula-mobile duka-connect &gt; keys.txt
MOBILE=$(awk '/^chakula-mobile/{print $2}' keys.txt)
PARTNER=$(awk '/^duka-connect/{print $2}' keys.txt)
cat keys.json</pre>
<ol start="2">
<li>Replace <code>security.py</code> with a version that checks keys:</li>
</ol>
<pre>cat &gt; security.py &lt;&lt;'EOF'
""" + KEYS + """
EOF</pre>
<ol start="3">
<li>Call without a key, with a wrong key, and with the partner's key:</li>
</ol>
<pre>curl -s -w " %{http_code}\\n" "localhost:8000/v2/orders?limit=1"
curl -s -w " %{http_code}\\n" -H "X-API-Key: ck_wrong" "localhost:8000/v2/orders?limit=1"
curl -s -o /dev/null -w "%{http_code}\\n" -H "X-API-Key: $PARTNER" "localhost:8000/v2/orders?limit=1"
KEY=$PARTNER python walk.py</pre>""",
 "expected": "<pre>{\n \"5f0c…\": \"chakula-mobile\",\n \"a91e…\": \"duka-connect\"\n}\n{\"detail\":\"Missing X-API-Key header\"} 401\n{\"detail\":\"Invalid API key\"} 401\n200\n13 pages, 1200 orders, 135 KB in total</pre>",
 "check": "No key and a wrong key both get <code>401</code>; the partner's key gets <code>200</code>; <code>keys.json</code> contains hashes, not keys.",
 "extra": """<div class="info-card"><p>💡 <code>keys.txt</code> exists only so you can follow this lab: delete it at the end. In real life, each key is shown to its owner once, sent through a secure channel, and stored by them in a secrets manager.</p></div>""",
 "evidence": [("doc", "Block 3 - Storing keys", "Why store only a hash of each key? What would you do if Duka Connect told you their key had leaked?")]},
{"title": "Rate Limit Each Client (and Fix the Shared Counter)", "short": "Rate limit",
 "why": "This is Aline's main requirement: no partner can slow down the company's own app. The limiter below allows 60 requests per minute and answers <code>429</code> with <code>Retry-After</code> beyond that. It was adapted from a tutorial for a single-user API, and it has a flaw. This is the deliberate debug moment.",
 "do": """<ol>
<li>Add the limiter to <code>security.py</code> and use it on every endpoint:</li>
</ol>
<pre>cat &gt;&gt; security.py &lt;&lt;'EOF'
""" + LIMIT + """
EOF
sed -i 's/from security import current_client$/from security import current_client, rate_limited/; s/Depends(current_client)/Depends(rate_limited)/' app.py
grep -c rate_limited app.py</pre>
<ol start="2">
<li>Flood the API with the partner's key (65 requests in a few seconds), then make one request as the company's own app:</li>
</ol>
<pre>for i in $(seq 1 65); do curl -s -o /dev/null -w "%{http_code}\\n" -H "X-API-Key: $PARTNER" "localhost:8000/v2/orders?limit=1"; done | sort | uniq -c
curl -s -i -H "X-API-Key: $MOBILE" "localhost:8000/v2/orders?limit=1" | grep -iE "^HTTP|retry-after|^\\{"</pre>""",
 "expected": "<pre>4\n     60 200\n      5 429\nHTTP/1.1 429 Too Many Requests\nretry-after: 14\n{\"detail\":\"Rate limit exceeded: 60 requests per minute\"}</pre>",
 "check": "The partner is limited after 60 requests, which is right, but the company's own app is blocked too. That's Tuesday's outage again. Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: whose requests are being counted?</strong>
<p>Read <code>rate_limited</code> in <code>security.py</code>: the counter's key is <code>bucket = window</code>, the current minute, and nothing else. Every client shares one counter, so the partner used up the whole API's allowance. The count must be per client <em>and</em> per minute:</p>
<pre>sed -i 's/    bucket = window$/    bucket = (client, window)/' security.py
grep -n 'bucket =' security.py
for i in $(seq 1 65); do curl -s -o /dev/null -w "%{http_code}\\n" -H "X-API-Key: $PARTNER" "localhost:8000/v2/orders?limit=1"; done | sort | uniq -c
curl -s -i -H "X-API-Key: $MOBILE" "localhost:8000/v2/orders?limit=1" | grep -iE "^HTTP|x-ratelimit"</pre>
<p>Saving <code>security.py</code> reloads the server, which also resets the counters. Now the partner still gets 5 × 429, but the company's app gets <code>200</code> with <code>x-ratelimit-remaining: 59</code>. If the minute changes during the flood, the counts reset: run it again.</p></div>""",
 "manager": "Aline asks why partners don't just get blocked when they misbehave. A 429 with <code>Retry-After</code> tells a well-written app exactly when to try again, so it slows down by itself; blocking would break their customers too, and should be a last resort.",
 "evidence": [("doc", "Block 4 - The shared counter", "Explain the bug in one sentence, and why it recreated Tuesday's outage even though a limit existed."), ("shot", "block-4", "the fixed run: the partner gets 429 and the company's app gets 200")]},
{"title": "Log Every Request With an ID", "short": "Logs",
 "why": "On Tuesday nobody could say who was calling. A middleware now writes one JSON line per request (who, what, status, how long) and returns a request ID. When a partner reports a problem, they quote the ID and you find the exact line.",
 "do": """<ol>
<li>Add the logging middleware to <code>app.py</code>:</li>
</ol>
<pre>cat &gt;&gt; app.py &lt;&lt;'EOF'
""" + LOG + """
EOF</pre>
<ol start="2">
<li>Make some requests, including one where the caller sends its own ID, then summarise usage by client:</li>
</ol>
<pre>curl -s -o /dev/null -D - -H "X-API-Key: $MOBILE" "localhost:8000/v2/orders?limit=5" | grep -i x-request-id
curl -s -o /dev/null -D - -H "X-API-Key: $MOBILE" -H "X-Request-ID: support-ticket-4471" localhost:8000/v1/orders/42 | grep -i x-request-id
for i in 1 2 3 4 5; do curl -s -o /dev/null -H "X-API-Key: $PARTNER" localhost:8000/v1/orders; done
curl -s -o /dev/null localhost:8000/v2/orders
tail -2 api.log
python -c "import json, collections; c = collections.Counter((e['client'], e['path'].split('/')[1], e['status']) for e in map(json.loads, open('api.log'))); [print(f'{n:&gt;4}  {k[0]:&lt;16} {k[1]}  {k[2]}') for k, n in c.most_common()]"</pre>""",
 "expected": "<pre>x-request-id: 9044e5659fb4\nx-request-id: support-ticket-4471\n{\"time\": \"…\", \"request_id\": \"4305ae46dee2\", \"client\": \"duka-connect\", \"method\": \"GET\", \"path\": \"/v1/orders\", \"status\": 200, \"ms\": 6.3}\n{\"time\": \"…\", \"request_id\": \"09cd65e91ed1\", \"client\": \"-\", \"method\": \"GET\", \"path\": \"/v2/orders\", \"status\": 401, \"ms\": 0.5}\n   5  duka-connect     v1  200\n   1  chakula-mobile   v2  200\n   1  chakula-mobile   v1  200\n   1  -                v2  401</pre>",
 "check": "Every response has an <code>x-request-id</code> (yours is echoed back), and <code>api.log</code> shows each request's client, path, status and time.",
 "evidence": [("doc", "Block 5 - Tracing a request", "A partner reports an error with request ID support-ticket-4471. Write the command that finds it in api.log, and say what you'd learn from the line.")]},
{"title": "Retire Version 1 Gracefully", "short": "Deprecate",
 "why": "Version 1's \"send everything\" endpoint caused Tuesday's problem, so it must go, but Duka Connect's customers depend on it. Standard headers warn every caller that it's deprecated, give a <code>Sunset</code> date and point to the replacement, and the log tells you exactly who still needs to move.",
 "do": """<ol>
<li>Add the deprecation middleware:</li>
</ol>
<pre>cat &gt;&gt; app.py &lt;&lt;'EOF'
""" + DEPRECATE + """
EOF</pre>
<ol start="2">
<li>Compare a version 1 and a version 2 response, then list who used version 1 successfully:</li>
</ol>
<pre>curl -s -o /dev/null -D - -H "X-API-Key: $PARTNER" localhost:8000/v1/orders/42 | grep -iE "^deprecation|^sunset|^link"
curl -s -o /dev/null -D - -H "X-API-Key: $PARTNER" "localhost:8000/v2/orders?limit=1" | grep -ciE "^deprecation"
python -c "import json, collections; c = collections.Counter(e['client'] for e in map(json.loads, open('api.log')) if e['path'].startswith('/v1/') and e['status'] == 200); print(dict(c))"</pre>""",
 "expected": "<pre>deprecation: true\nsunset: Sun, 31 Jan 2027 23:59:59 GMT\nlink: &lt;/v2/orders&gt;; rel=\"successor-version\"\n0\n{'chakula-mobile': 1, 'duka-connect': 6}</pre>",
 "check": "Version 1 responses carry <code>Deprecation</code>, <code>Sunset</code> and <code>Link</code> headers, version 2 responses don't, and the log shows both clients still use version 1.",
 "extra": """<div class="info-card"><p>💡 Headers alone aren't enough: few developers read them. Use the log to email each client still calling version 1, with the date and a link to the version 2 documentation at <code>/docs</code>, and check the log again a week before the sunset.</p></div>""",
 "evidence": [("doc", "Block 6 - The migration plan", "Write the short email you'd send Duka Connect about version 1's retirement: what changes, why, the date, and how to move to version 2.")]},
],
"cost": {
 "rows": [("Python and FastAPI", "Open source, runs locally", "$0.00"), ("GitHub Codespace (optional)", "About 1.5 hours", "$0.00 within the free allowance")],
 "note": "Built into the code, these controls cost nothing extra. A managed API gateway charges roughly $1 to $4 per million calls for the same features. Tuesday's 40-minute outage cost every lunchtime order Chakula Express didn't take, and the partner's polling alone moved about 7 GB an hour.",
 "prompt": "Estimate the cost of the 40-minute lunchtime outage and compare it with running an API gateway for a month at 1 million calls."},
"debrief": [
 "Why does cursor pagination scale better than returning everything, for both sides?",
 "What's the difference between a 401 and a 429, and what should a client do after each?",
 "How did one shared counter recreate the outage the rate limit was meant to prevent?",
 "Why keep version 1 running at all instead of switching everyone to version 2 at once?",
],
"brief": "Explain to Aline, in four or five sentences, how the API now identifies callers, protects the company's own app, serves large lists, and handles the retirement of version 1.",
"arch_so_far": """ /v2/orders: limit 1–100, cursor next_after → 13 pages for 1,200 orders
 security.py: X-API-Key → SHA-256 → keys.json (hashes only) → 401 if missing or wrong
 rate_limited: 60 per (client, minute) → 429 + Retry-After; X-RateLimit-Remaining header
 middleware: log_requests → api.log (JSON) + X-Request-ID; deprecate_v1 → Deprecation, Sunset, Link
 Still in memory: counters reset on restart and aren't shared between servers""",
"learned": "You learned how to design cursor pagination, version an API without breaking callers, authenticate clients with hashed API keys, rate-limit per client with correct 429 responses and headers, trace requests with IDs and structured logs, and retire an old version using deprecation headers and usage data.",
"write_before": ("Your Consultant Summary", "Summarise for Aline what you added, what each control prevents, what the fixed rate limiter proved, and the plan for version 1.", "the counters and logs live in one server's memory and disk; with more than one server, the rate limits need a shared store such as Redis and the logs need a central log service."),
"stretch": ("Give Partners Different Limits", "<p>Chakula Express's own app should get 600 requests a minute and partners 60. Add a <code>LIMITS</code> dictionary in <code>security.py</code> (for example <code>{\"chakula-mobile\": 600}</code>, with 60 as the default) and use it in <code>rate_limited</code>. Prove it with the flood loop: 65 requests with the mobile key should all return 200. Then think about how you'd let a partner buy a higher limit.</p>"),
"cleanup": (["Stop the server with Ctrl+C", "Delete the lab keys file: <code>rm keys.txt</code>", "Leave the virtual environment: <code>deactivate</code>", "Delete the folder if you're finished: <code>rm -rf ~/partner-api</code>", "If you used a Codespace, stop it"], "Nothing to check: nothing was deployed, and the keys only ever worked on your machine.", "Keep <code>app.py</code> and <code>security.py</code> as a portfolio example of a hardened API."),
"next": ("Salesforce Lab 1: The Sacco Running on Spreadsheets", "A savings co-operative tracks members and loans in shared spreadsheets. You'll model its data in a free Salesforce Developer Edition org with custom objects, validation rules, list views and a report.", "salesforce-lab-1.html", "Continue to Salesforce Lab 1 →"),
}
