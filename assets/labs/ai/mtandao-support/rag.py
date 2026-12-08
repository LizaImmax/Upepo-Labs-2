"""Mtandao Fibre support assistant: retrieval-augmented generation (RAG)
with a local model served by Ollama. Standard library only.

  python rag.py ingest              read policies/, split, embed, save index.json
  python rag.py search "question"   show the chunks that best match a question
  python rag.py ask "question"      answer from the policies, with sources
"""
import json, math, os, sys, urllib.request

OLLAMA = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "llama3.2:3b")
EMBED_MODEL = "nomic-embed-text"
TOP_K = 3          # how many chunks to give the model
MIN_SCORE = 0.0    # below this similarity, refuse instead of answering
CHUNK_SIZE = 200   # characters per chunk (used by chunk_fixed)


def call(path, payload):
    req = urllib.request.Request(OLLAMA + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def embed(texts):
    return call("/api/embed", {"model": EMBED_MODEL, "input": texts})["embeddings"]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


# ---------------------------------------------------------------- chunking
def chunk_fixed(text):
    """Cut the text every CHUNK_SIZE characters."""
    return [text[i:i + CHUNK_SIZE].strip() for i in range(0, len(text), CHUNK_SIZE)]


def chunk_paragraphs(text):
    """One chunk per paragraph, each starting with the document's heading."""
    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
    title = parts[0].lstrip("# ") if parts and parts[0].startswith("#") else ""
    return [f"{title}: {p}" if title else p for p in parts if not p.startswith("#")]


CHUNKER = chunk_fixed


# ---------------------------------------------------------------- commands
def ingest():
    chunks = []
    for name in sorted(os.listdir("policies")):
        text = open(os.path.join("policies", name), encoding="utf-8").read()
        for n, piece in enumerate(CHUNKER(text), 1):
            chunks.append({"source": f"{name}#{n}", "text": piece})
    vectors = embed(["search_document: " + c["text"] for c in chunks])
    for c, v in zip(chunks, vectors):
        c["vector"] = v
    json.dump(chunks, open("index.json", "w"))
    docs = len({c["source"].split("#")[0] for c in chunks})
    print(f"{docs} documents -> {len(chunks)} chunks, embedded with {EMBED_MODEL}, saved to index.json")


def search(question):
    chunks = json.load(open("index.json"))
    q = embed(["search_query: " + question])[0]
    for c in chunks:
        c["score"] = cosine(q, c["vector"])
    return sorted(chunks, key=lambda c: c["score"], reverse=True)[:TOP_K]


PROMPT = """You are the support assistant for Mtandao Fibre, a home internet provider.
Answer the customer's question using ONLY the policy extracts below.
After each fact, cite its source in square brackets, like [refunds.md#2].
If the extracts do not contain the answer, reply exactly:
"I don't know. I'll pass your question to a member of our team."
Keep the answer short and friendly.

Policy extracts:
{context}

Customer question: {question}"""


def ask(question):
    hits = search(question)
    if not hits or hits[0]["score"] < MIN_SCORE:
        print(f"(best match {hits[0]['score']:.2f} is below MIN_SCORE {MIN_SCORE}; not asking the model)")
        print("I don't know. I'll pass your question to a member of our team.")
        return
    context = "\n\n".join(f"[{h['source']}] {h['text']}" for h in hits)
    reply = call("/api/chat", {
        "model": CHAT_MODEL, "stream": False,
        "options": {"temperature": 0, "seed": 42},
        "messages": [{"role": "user", "content": PROMPT.format(context=context, question=question)}],
    })
    print(reply["message"]["content"].strip())
    print("\nSources used:", ", ".join(f"{h['source']} ({h['score']:.2f})" for h in hits))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("ingest", "search", "ask"):
        sys.exit(__doc__)
    if sys.argv[1] == "ingest":
        ingest()
    elif sys.argv[1] == "search":
        for h in search(" ".join(sys.argv[2:])):
            print(f"{h['score']:.2f}  {h['source']:<18} {h['text']!r}")
    else:
        ask(" ".join(sys.argv[2:]))
