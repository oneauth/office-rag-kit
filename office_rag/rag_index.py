# rag_index.py — 사내 RAG 인덱서 (EmbeddingGemma2 엔드포인트 + SQLite + 해시 증분)
# 사용: python rag_index.py [config.json]
import json, hashlib, os, re, sqlite3, sys, time
import urllib.request

CFG = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "config.json", encoding="utf-8"))
DB = CFG["db_path"]; CH = CFG.get("chunk_chars", 2000); BATCH = CFG.get("batch", 32)

def embed(texts):
    url = CFG["embedding_url"]; style = CFG.get("embedding_style", "openai")
    body = json.dumps({"model": CFG.get("embedding_model", "embeddinggemma2"), "input": texts}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.loads(r.read())
    return d["embeddings"] if style == "openai" else d["embeddings"]  # ollama/openai 동일 키

def chunks_of(path):
    try: src = open(path, encoding="utf-8", errors="ignore").read()
    except Exception: return []
    # 함수/클래스/역할 단위 우선 분할 (def/class/---/## 경계), 너무 크면 고정 폭 절단
    parts = re.split(r"\n(?=(?:def |class |---|## |role |task ))", src)
    out, buf = [], ""
    for p in parts:
        if len(buf) + len(p) <= CH: buf += "\n" + p
        else:
            if buf.strip(): out.append(buf)
            buf = p if len(p) <= CH * 2 else ""
            while len(p) > CH * 2:
                out.append(p[:CH]); p = p[CH:]
            buf = p
    if buf.strip(): out.append(buf)
    return [t[:CH * 2] for t in out]

def file_records(path):
    rel = os.path.relpath(path)
    recs = []
    for i, t in enumerate(chunks_of(path)):
        cid = hashlib.sha1(f"{rel}#{i}".encode()).hexdigest()[:16]
        h = hashlib.sha1(t.encode()).hexdigest()[:16]
        recs.append(dict(id=cid, path=rel, part=i, text=t, hash=h))
    return recs

con = sqlite3.connect(DB)
con.execute("""CREATE TABLE IF NOT EXISTS chunks(
  id TEXT PRIMARY KEY, path TEXT, part INT, text TEXT, hash TEXT, vec BLOB, indexed_at REAL)""")
known = {r[0]: r[1] for r in con.execute("SELECT id, hash FROM chunks")}

todo, unchanged = [], 0
exts = tuple(CFG.get("exts", [".py", ".yml", ".yaml", ".md"]))
for root in CFG["sources"]:
    for dp, _, fns in os.walk(root):
        if any(x in dp for x in (".git", "node_modules", "__pycache__", ".venv")): continue
        for fn in fns:
            if not fn.endswith(exts): continue
            for r in file_records(os.path.join(dp, fn)):
                if known.get(r["id"]) == r["hash"]: unchanged += 1
                else: todo.append(r)
print(f"변경없음 {unchanged}, 신규/변경 {len(todo)}", flush=True)

t0 = time.time(); done = 0
for i in range(0, len(todo), BATCH):
    b = todo[i:i + BATCH]
    vecs = embed([r["text"] for r in b])
    for r, v in zip(b, vecs):
            for r, v in zip(b, vecs):
        import struct
        con.execute("INSERT OR REPLACE INTO chunks(id,path,part,text,hash,vec,indexed_at) VALUES(?,?,?,?,?,?,?)",
                    (r["id"], r["path"], r["part"], r["text"], r["hash"],
                     sqlite3.Binary(struct.pack("<%df" % len(v), *v)), time.time()))
    con.commit(); done += len(b)
    print(f"{done}/{len(todo)} {time.time()-t0:.0f}s", flush=True)

# 삭제된 파일 정리: 디스크에 없는 경로 제거
paths_alive = set()
for root in CFG["sources"]:
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if fn.endswith(exts): paths_alive.add(os.path.relpath(os.path.join(dp, fn)))
for (p,) in list(con.execute("SELECT DISTINCT path FROM chunks")):
    if p not in paths_alive:
        con.execute("DELETE FROM chunks WHERE path=?", (p,)); print("삭제반영:", p)
con.commit()
print(f"완료: 총 {con.execute('SELECT COUNT(*) FROM chunks').fetchone()[0]} 청크", flush=True)
