# rag_search_qdrant.py — Qdrant 검색 (사용: python rag_search_qdrant.py "질의" [top_k])
import json, sys
import urllib.request
import numpy as np

CFG = json.load(open("config.json", encoding="utf-8"))
QURL = CFG["qdrant_url"].rstrip("/")
COLL = CFG.get("qdrant_collection", "office_docs")
q = sys.argv[1] if len(sys.argv) > 1 else "테스트"
k = int(sys.argv[2]) if len(sys.argv) > 2 else 5

def post(path, payload, timeout=300):
    req = urllib.request.Request(QURL + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

body = json.dumps({"model": CFG.get("embedding_model", "embeddinggemma2"), "input": [q]}).encode()
req = urllib.request.Request(CFG["embedding_url"], data=body, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=120) as r:
    qv = json.loads(r.read())["embeddings"][0]

d = post(f"/collections/{COLL}/points/search", {
    "vector": qv, "limit": k, "with_payload": True})
for i, p in enumerate(d["result"], 1):
    pl = p.get("payload", {})
    print(f"\n#{i} [{p.get('score', 0):.3f}] {pl.get('path','')}\n{'-'*60}\n{pl.get('text','')[:500]}")
