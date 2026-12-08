BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/apis/chakula-api"
CREATE = '''# ---------------------------------------------------------------- changes
from typing import Literal

from fastapi import Response
from pydantic import BaseModel, Field


class ItemIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    category: Literal["food", "drinks", "extras"]
    price_rwf: int = Field(gt=0, le=100_000, description="Price in Rwandan francs, whole numbers only")
    available: bool = True


@app.post("/items", status_code=201)
def create_item(item: ItemIn, response: Response):
    """Add a menu item. Names must be unique."""
    if any(i["name"].lower() == item.name.lower() for i in MENU.values()):
        raise HTTPException(status_code=409, detail=f"An item called '{item.name}' already exists")
    new_id = max(MENU, default=0) + 1
    MENU[new_id] = {"id": new_id, **item.model_dump()}
    response.headers["Location"] = f"/items/{new_id}"
    return MENU[new_id]'''
UPDATE = '''class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=60)
    category: Literal["food", "drinks", "extras"] | None = None
    price_rwf: int | None = Field(default=None, gt=0, le=100_000)
    available: bool | None = None


@app.patch("/items/{item_id}")
def update_item(item_id: int, changes: ItemUpdate):
    """Change some fields of an item, such as its price or availability."""
    if item_id not in MENU:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    MENU[item_id].update(changes.model_dump(exclude_unset=True))
    return MENU[item_id]


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    """Remove an item from the menu."""
    if MENU.pop(item_id, None) is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")'''
TESTS = '''from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_list_drinks_only():
    r = client.get("/items", params={"category": "drinks"})
    assert r.status_code == 200
    assert {i["category"] for i in r.json()} == {"drinks"}


def test_missing_item_is_404():
    assert client.get("/items/999").status_code == 404


def test_search_finds_chips():
    names = [i["name"] for i in client.get("/items/search", params={"q": "CHIPS"}).json()]
    assert "Chips and salad" in names


def test_price_must_be_a_number():
    r = client.post("/items", json={"name": "Samosa", "category": "food", "price_rwf": "500 RWF"})
    assert r.status_code == 422


def test_create_then_duplicate():
    item = {"name": "Mandazi (3 pieces)", "category": "food", "price_rwf": 500}
    first = client.post("/items", json=item)
    assert first.status_code == 201
    assert first.headers["location"] == f"/items/{first.json()['id']}"
    assert client.post("/items", json=item).status_code == 409


def test_update_and_delete():
    new = client.post("/items", json={"name": "Ginger tea", "category": "drinks", "price_rwf": 1200}).json()
    changed = client.patch(f"/items/{new['id']}", json={"price_rwf": 1300})
    assert changed.json()["price_rwf"] == 1300
    assert changed.json()["name"] == "Ginger tea"
    assert client.delete(f"/items/{new['id']}").status_code == 204
    assert client.get(f"/items/{new['id']}").status_code == 404'''
LAB = {
"provider": "apis", "num": 1,
"title": "The Mobile App Reading a Spreadsheet",
"description": "A free scenario-based API lab: replace a shared spreadsheet with a REST API built in Python with FastAPI, fix a route-order bug, add validation, proper status codes and automatic documentation, and prove it works with automated tests.",
"eyebrow": "Free • APIs • REST with FastAPI",
"hero": "A food delivery app reads its menu straight from a shared spreadsheet, and it crashed on a Friday night when someone typed \"1500 RWF\" into a price cell. Build a real API between the app and the data, with rules that reject bad input and documentation the app team can trust.",
"maps_to": "API design and development skills used across AWS Certified Developer – Associate, Azure Developer Associate (AZ-204) and Google Professional Cloud Developer: REST, HTTP methods, status codes, validation and OpenAPI",
"time": "60–75 Minutes", "cost_meta": "Free: Python and FastAPI on your computer or a GitHub Codespace", "level": "Foundational",
"builds_on": "Nothing: this is the first APIs lab. Basic Python helps (functions and dictionaries); every line you add is explained.",
"prep": [
 "Python 3.10 or newer, on your computer or in a free <a href=\"https://github.com/codespaces\" target=\"_blank\" rel=\"noopener\">GitHub Codespace</a>",
 "A text editor (VS Code is ideal) and two terminal windows",
 "💰 Cost: <strong>free</strong>. FastAPI, its server and pytest are open source and run on your machine",
 "About 1 hour 15 minutes",
],
"before_start": ("Install FastAPI and Download the Starter", """<pre>mkdir -p ~/chakula &amp;&amp; cd ~/chakula
python3 -m venv .venv &amp;&amp; source .venv/bin/activate
pip install --quiet "fastapi[standard]" pytest
curl -fsSLO """ + BASE + """/app.py
curl -fsSLO """ + BASE + """/menu.json
cat app.py</pre>
<div class="info-card"><p>💡 You'll keep the API running in one terminal and send requests from a second one. In each new terminal, run <code>cd ~/chakula &amp;&amp; source .venv/bin/activate</code> first. The restaurant and menu are fictional.</p></div>"""),
"context": ("What an API Is, and Why Not a Spreadsheet", [
 "An <strong>API</strong> (application programming interface) is a doorway one program uses to talk to another. A <strong>REST API</strong> does it over HTTP, the same protocol as the web: the app sends a request such as <code>GET /items/3</code> and gets back data, usually as JSON, plus a <strong>status code</strong> that says what happened (200 OK, 201 Created, 404 Not Found, 422 invalid input).",
 "A spreadsheet has no doorway: anyone can type anything into any cell, and every app reading it must cope. An API puts rules in between. It decides what a valid price is, rejects anything else with a clear message, and publishes a description of itself (an <strong>OpenAPI</strong> document) so the app team knows exactly what to send and what they'll get back.",
]),
"scenario": ("Chakula Express's Friday Night Crash", [
 "Chakula Express delivers food from small restaurants across Kigali. Its mobile app reads the menu, prices and availability from a shared online spreadsheet that restaurant staff edit directly.",
 "Two Fridays ago, a cashier typed <em>1500 RWF</em> instead of <em>1500</em> into a price cell. The app couldn't read it and crashed for every customer for 50 minutes during the dinner rush. The week before, someone renamed a column and the drinks disappeared.",
 "The CTO, Aline Uwase, asks: <em>\"Put a proper API between the app and the menu. It should refuse bad data with a clear reason, never crash the app, and come with documentation my mobile developers can build against. And I want tests, so we know it still works after every change.\"</em>",
]),
"mission": ("Build a Menu API With Rules", "Run the starter API and explore it in its automatic documentation, fix the route-order bug that breaks search, add endpoints to create, update and delete menu items with validation and correct status codes, write automated tests with pytest, and publish the OpenAPI contract for the mobile team."),
"decide": [
 "Which HTTP method and status code fits each action on the menu?",
 "What makes a price or category valid, and who should enforce it?",
 "What should the app receive when something is wrong: a crash, or a clear message?",
 "How will the mobile team know what the API expects?",
],
"services": ("Tools and Ideas", [
 "<strong>FastAPI</strong>: a Python framework for building APIs; it reads your type hints to validate data and generate documentation.",
 "<strong>Pydantic</strong>: the library FastAPI uses to define the shape and rules of data, such as \"price is a whole number above 0\".",
 "<strong>HTTP methods</strong>: GET reads, POST creates, PATCH changes part of something, DELETE removes.",
 "<strong>Status codes</strong>: 200 OK, 201 Created, 204 No Content, 404 Not Found, 409 Conflict, 422 Unprocessable (invalid input).",
 "<strong>OpenAPI and /docs</strong>: a machine-readable description of every endpoint, shown as interactive documentation.",
 "<strong>pytest and TestClient</strong>: run requests against the API in code and check the answers automatically.",
], "In production this API would run on a service such as AWS App Runner or Lambda, Azure Container Apps or Google Cloud Run, often behind an API gateway, and store the menu in a database instead of memory. The code you write today wouldn't change much."),
"glossary": [
 "<strong>Endpoint</strong>: a URL path and method the API answers, such as <code>GET /items</code>",
 "<strong>Path parameter</strong>: part of the URL that varies, such as the <code>3</code> in <code>/items/3</code>",
 "<strong>Query parameter</strong>: an option after <code>?</code>, such as <code>?category=drinks</code>",
 "<strong>Request body</strong>: the JSON data sent with a POST or PATCH",
 "<strong>JSON</strong>: a text format for structured data that almost every language can read",
 "<strong>Validation</strong>: checking input against rules before using it",
 "<strong>Contract</strong>: the agreed shape of requests and responses between an API and its users",
],
"architecture": """ Mobile app / curl / pytest
   │  HTTP + JSON
   ▼
 FastAPI app (app.py) on http://127.0.0.1:8000
   ├─ GET    /items            list (filter: category, available_only)
   ├─ GET    /items/search?q=  search by name           ← must come before /items/{item_id}
   ├─ GET    /items/{item_id}  one item, or 404
   ├─ POST   /items            create: validated by ItemIn → 201 + Location, 409 duplicate, 422 invalid
   ├─ PATCH  /items/{item_id}  partial update (ItemUpdate) → 200 or 404
   └─ DELETE /items/{item_id}  → 204 or 404
   MENU (in memory, loaded from menu.json)
 /docs and /openapi.json ── generated automatically from the code""",
"before_build": ("Spreadsheet, Direct Database Access, or an API?", """<table>
<thead><tr><th></th><th>App reads a spreadsheet</th><th>App connects to a database</th><th>App calls an API</th></tr></thead>
<tbody>
<tr><td>Bad data rejected before it's saved</td><td>No</td><td>Partly (column types)</td><td>Yes, with a reason</td></tr>
<tr><td>Data layout can change without breaking the app</td><td>No</td><td>No</td><td>Yes, behind the same contract</td></tr>
<tr><td>Credentials in the mobile app</td><td>A shared link</td><td>Database password (dangerous)</td><td>None needed for a public menu</td></tr>
<tr><td>Documentation</td><td>None</td><td>Table definitions</td><td>OpenAPI, generated</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> the API is a promise. The data behind it can change; the promise to the app doesn't.</p></div>""",
 "Explain to Aline, without jargon, why typing \"1500 RWF\" crashed the app, and how an API stops that happening."),
"blocks": [
{"title": "Run the Starter and Explore It", "short": "Run",
 "why": "The starter already lists items and finds one by its id. Run it, call it with curl, and open the documentation FastAPI generates from the code, without writing any documentation yourself.",
 "do": """<ol>
<li>In the first terminal, start the API in development mode (it restarts automatically when you save <code>app.py</code>):</li>
</ol>
<pre>fastapi dev app.py</pre>
<ol start="2">
<li>In the second terminal, call it:</li>
</ol>
<pre>curl -s "localhost:8000/items?category=drinks"; echo
curl -s localhost:8000/items/3; echo
curl -s -w " %{http_code}\\n" localhost:8000/items/99</pre>
<ol start="3">
<li>Open <code>http://localhost:8000/docs</code> in your browser (in a Codespace, open the forwarded port 8000). Expand <strong>GET /items</strong>, click <strong>Try it out</strong>, then <strong>Execute</strong>.</li>
</ol>""",
 "expected": "<pre>[{\"id\":6,\"name\":\"Fresh passion juice\",\"category\":\"drinks\",\"price_rwf\":1500,\"available\":true},{\"id\":7,\"name\":\"African tea\",…}]\n{\"id\":3,\"name\":\"Isombe with rice\",\"category\":\"food\",\"price_rwf\":3000,\"available\":true}\n{\"detail\":\"Item 99 not found\"} 404</pre>",
 "check": "You get the two drinks, item 3, and a <code>404</code> with a JSON message for item 99. The /docs page lists three endpoints.",
 "evidence": [("shot", "block-1", "the /docs page with GET /items executed")]},
{"title": "Search Is Broken: Fix the Route Order", "short": "Route order",
 "why": "The app needs search, and <code>app.py</code> already has a search endpoint. Try it. FastAPI checks routes in the order they're written, and that order matters. This is the deliberate debug moment.",
 "do": """<ol>
<li>Search for chips:</li>
</ol>
<pre>curl -s -w " %{http_code}\\n" "localhost:8000/items/search?q=chips"</pre>""",
 "expected": "<pre>{\"detail\":[{\"type\":\"int_parsing\",\"loc\":[\"path\",\"item_id\"],\"msg\":\"Input should be a valid integer, unable to parse string as an integer\",\"input\":\"search\"}]} 422</pre>",
 "check": "Instead of search results you get <code>422</code>: FastAPI tried to read <code>search</code> as an item id. Fix it below.",
 "extra": """<div class="debug-card"><strong>🔍 Debug: the first matching route wins</strong>
<p>Read the error's <code>loc</code>: <code>[\"path\", \"item_id\"]</code>. The request <code>/items/search</code> matched <code>/items/{item_id}</code> first, because that route is written earlier in the file, and <code>search</code> isn't a whole number. Fixed paths must come before paths with variables that could swallow them.</p>
<p>In your editor, cut the whole <code>search_items</code> function (from <code>@app.get(\"/items/search\")</code> to its <code>return</code> line) and paste it <strong>above</strong> <code>@app.get(\"/items/{item_id}\")</code>. Save; the server reloads. Then:</p>
<pre>curl -s "localhost:8000/items/search?q=chips"; echo</pre>
<p>You should get <em>Chips and salad</em> and <em>Chicken chips</em>.</p></div>""",
 "evidence": [("doc", "Block 2 - Route order", "Explain the 422 error in your own words. Which part of the error message pointed to the cause?")]},
{"title": "Create Items, With Rules", "short": "Create",
 "why": "This is where the API earns its place. A Pydantic model states the rules once: names 2 to 60 characters, one of three categories, a whole-number price above 0. FastAPI enforces them on every request, so \"1500 RWF\" is rejected with a reason instead of crashing anything.",
 "do": """<ol>
<li>Add the model and the create endpoint to the end of <code>app.py</code> (in a bigger project the imports would go at the top):</li>
</ol>
<pre>cat &gt;&gt; app.py &lt;&lt;'EOF'
""" + CREATE + """
EOF</pre>
<ol start="2">
<li>Send Friday night's bad data, then a good item, then the same item again:</li>
</ol>
<pre>curl -s -w " %{http_code}\\n" -X POST localhost:8000/items -H "Content-Type: application/json" \\
  -d '{"name": "Rolex", "category": "snacks", "price_rwf": "1500 RWF"}'
curl -s -i -X POST localhost:8000/items -H "Content-Type: application/json" \\
  -d '{"name": "Rolex (chapati and egg)", "category": "food", "price_rwf": 1500}'
curl -s -w " %{http_code}\\n" -X POST localhost:8000/items -H "Content-Type: application/json" \\
  -d '{"name": "rolex (chapati and egg)", "category": "food", "price_rwf": 1500}'</pre>""",
 "expected": "<pre>{\"detail\":[{\"type\":\"literal_error\",\"loc\":[\"body\",\"category\"],\"msg\":\"Input should be 'food', 'drinks' or 'extras'\",…},{\"type\":\"int_parsing\",\"loc\":[\"body\",\"price_rwf\"],\"msg\":\"Input should be a valid integer, unable to parse string as an integer\",\"input\":\"1500 RWF\"}]} 422\nHTTP/1.1 201 Created\nlocation: /items/9\n{\"id\":9,\"name\":\"Rolex (chapati and egg)\",\"category\":\"food\",\"price_rwf\":1500,\"available\":true}\n{\"detail\":\"An item called 'rolex (chapati and egg)' already exists\"} 409</pre>",
 "check": "Bad data gets <code>422</code> listing <em>both</em> problems, a good item gets <code>201</code> with a <code>Location</code> header, and a duplicate gets <code>409</code>.",
 "manager": "Aline asks why the API lists every problem at once. So the restaurant's screen can show all the mistakes together, instead of making the cashier fix them one at a time.",
 "evidence": [("doc", "Block 3 - Status codes", "Why is 422 right for the bad price and 409 right for the duplicate, rather than 400 or 500 for both?")]},
{"title": "Update and Delete", "short": "Update",
 "why": "Restaurants change prices and run out of dishes daily. <code>PATCH</code> changes only the fields sent, so marking tilapia available doesn't require resending its name and price. <code>DELETE</code> answers <code>204 No Content</code>: success, with nothing to return.",
 "do": """<ol>
<li>Add the update model and both endpoints:</li>
</ol>
<pre>cat &gt;&gt; app.py &lt;&lt;'EOF'
""" + UPDATE + """
EOF</pre>
<ol start="2">
<li>The tilapia is back and costs a little more; the chilli sauce is discontinued:</li>
</ol>
<pre>curl -s -X PATCH localhost:8000/items/4 -H "Content-Type: application/json" \\
  -d '{"available": true, "price_rwf": 7000}'; echo
curl -s -o /dev/null -w "%{http_code}\\n" -X DELETE localhost:8000/items/8
curl -s -o /dev/null -w "%{http_code}\\n" -X DELETE localhost:8000/items/8</pre>""",
 "expected": "<pre>{\"id\":4,\"name\":\"Tilapia and plantain\",\"category\":\"food\",\"price_rwf\":7000,\"available\":true}\n204\n404</pre>",
 "check": "The tilapia now costs 7,000 and is available, with its name unchanged; the first delete returns <code>204</code> and the second <code>404</code>.",
 "extra": """<div class="info-card"><p>💡 The menu lives in memory, so restarting the server brings back the original items. That's fine for learning; a real API would save to a database.</p></div>""",
 "evidence": [("shot", "block-4", "the PATCH response and the two DELETE status codes")]},
{"title": "Write Automated Tests", "short": "Tests",
 "why": "You've checked the API by hand. Tests check it in under a second, every time anything changes, including the Friday-night case. FastAPI's <code>TestClient</code> sends requests to the app directly, without starting a server.",
 "do": """<ol>
<li>Create the tests:</li>
</ol>
<pre>cat &gt; test_api.py &lt;&lt;'EOF'
""" + TESTS + """
EOF
pytest -q</pre>""",
 "expected": "<pre>......                                                                   [100%]\n6 passed in 0.29s</pre>",
 "check": "All 6 tests pass. Try breaking something on purpose (for example, change <code>gt=0</code> to <code>ge=0</code> and test a price of 0) to see a test fail, then undo it.",
 "evidence": [("doc", "Block 5 - What the tests protect", "Which test would have caught the Friday-night crash, and which would catch the route-order bug coming back?")]},
{"title": "Publish the Contract", "short": "Contract",
 "why": "The mobile team shouldn't have to read Python to use the API. FastAPI generates an OpenAPI document from the code, listing every endpoint, parameter, rule and response. Saved and shared, it's the contract both teams build against.",
 "do": """<ol>
<li>Save the contract and list what it describes:</li>
</ol>
<pre>curl -s localhost:8000/openapi.json &gt; openapi.json
python3 -c "import json; d=json.load(open('openapi.json')); [print(m.upper(), p) for p, ms in d['paths'].items() for m in ms]"
python3 -c "import json; d=json.load(open('openapi.json')); print(json.dumps(d['components']['schemas']['ItemIn']['properties']['price_rwf'], indent=1))"</pre>
<ol start="2">
<li>Open <code>http://localhost:8000/redoc</code> for a reading-friendly version of the same documentation.</li>
</ol>""",
 "expected": "<pre>GET /items\nPOST /items\nGET /items/search\nGET /items/{item_id}\nPATCH /items/{item_id}\nDELETE /items/{item_id}\n{\n \"type\": \"integer\",\n \"maximum\": 100000.0,\n \"exclusiveMinimum\": 0.0,\n \"title\": \"Price Rwf\",\n \"description\": \"Price in Rwandan francs, whole numbers only\"\n}</pre>",
 "check": "The contract lists all six endpoints, and the price rules (whole number, above 0, at most 100,000) appear in it automatically.",
 "evidence": [("doc", "Block 6 - The contract", "How does the mobile team use openapi.json? What should happen to it when the API changes?")]},
],
"cost": {
 "rows": [("Python, FastAPI, pytest", "Open source, runs locally", "$0.00"), ("GitHub Codespace (optional)", "About 1 hour", "$0.00 within the free allowance")],
 "note": "Hosting an API this size costs little: serverless platforms such as AWS Lambda, Azure Container Apps and Google Cloud Run include free monthly allowances that a single restaurant menu would barely touch. The 50-minute Friday crash cost Chakula Express every order in the dinner rush.",
 "prompt": "Estimate the orders and fees lost in the 50-minute crash, and compare them with the cost of building and hosting the API."},
"debrief": [
 "Why did /items/search match the wrong route, and how would you avoid this in a bigger API?",
 "What's the difference between 404, 409 and 422, and why does the app care?",
 "Why validate in the API rather than trusting the app or the restaurant staff?",
 "What would you need to add before this API holds real data (hint: storage and who may change the menu)?",
],
"brief": "Explain to Aline, in four or five sentences, what the API does, how it handles bad data, how the mobile team knows how to use it, and what's needed before launch.",
"arch_so_far": """ app.py (FastAPI): GET /items, GET /items/search, GET /items/{id}, POST /items,
                  PATCH /items/{id}, DELETE /items/{id}
 ItemIn / ItemUpdate (Pydantic): name 2–60, category food|drinks|extras, price 1–100,000 RWF
 Status codes: 200, 201 + Location, 204, 404, 409, 422
 test_api.py: 6 tests (pytest + TestClient)
 openapi.json: the contract for the mobile team""",
"learned": "You learned how REST APIs use HTTP methods and status codes, how to build endpoints with FastAPI, why route order matters, how Pydantic models validate input and explain errors, how to write automated API tests with pytest, and how OpenAPI documentation is generated and shared as a contract.",
"write_before": ("Your Consultant Summary", "Summarise for Aline what you built, how it handles the Friday-night input, how the app team will use the contract, and what's left before launch.", "anyone who can reach this API can change the menu, and the data lives only in memory; before launch it needs authentication for changes and a database."),
"stretch": ("Add Paging to the List", "<p>When Chakula Express has 2,000 menu items across all restaurants, returning them all in one response will be slow on a mobile connection. Add <code>limit</code> (default 20, maximum 100) and <code>offset</code> (default 0) query parameters to <code>GET /items</code>, using <code>Query(ge=…, le=…)</code> from FastAPI so invalid values get a 422. Write two tests for it. You'll go much further with this in APIs Lab 2.</p>"),
"cleanup": (["Stop the server with Ctrl+C", "Leave the virtual environment: <code>deactivate</code>", "Delete the folder if you're finished: <code>rm -rf ~/chakula</code>", "If you used a Codespace, stop it"], "Nothing to check: nothing was deployed.", "Keep <code>app.py</code> and <code>test_api.py</code>: they're a complete small API for your portfolio."),
"next": ("APIs Lab 2: The Partner Who Called 50,000 Times an Hour", "One partner's app hammered an API until the company's own customers couldn't order. You'll add API keys, per-client rate limits, pagination, versioning and request logs.", "apis-lab-2.html", "Continue to APIs Lab 2 →"),
}
