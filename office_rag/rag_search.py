# rag_search.py — RAG 검색 (사용: python rag_search.py "질의" [top_k])
import json, sqlite3, struct, sys
import urllib.request
import numpy as np

CFG = json.load(open("config.json", encoding="utf-8"))
q, k = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5
body = json.dumps({"model": CFG.get("embedding_model", "embeddinggemma2"), "input": [q]}).encode()
req = urllib.request.Request(CFG["embedding_url"], data=body, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=120) as r:
    qv = np.array(json.loads(r.read())["embeddings"][0], dtype=np.float32)

con = sqlite3.connect(CFG["db_path"])
rows = [(p, t, np.frombuffer(v, dtype=np.float32)) for p, t, v in
        con.execute("SELECT path, text, vec FROM chunks")]
sims = sorted(((float(qv @ v / ((np.linalg.norm(qv) * np.linalg.norm(v)) + 1e-9)), p, t)
               for p, t, v in rows), reverse=True)[:k]
for i, (s, p, t) in enumerate(sims, 1):
    print(f"\n#{i} [{s:.3f}] {p}\n{'-' * 60}\n{t[:500]}")
