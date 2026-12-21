# rag_index_qdrant.py — 사내 RAG 인덱서 (Qdrant K8s 서버 버전)
# 임베딩: 사내 EmbeddingGemma2 게이트웨이 /v1/embeddings (768차원)
# 저장:   Qdrant (http://<노드IP>:30833) — REST API만 사용 (pip 불필요)
# 증분:   SQLite 해시 장부 (변경 청크만 재임베딩) + Qdrant upsert
# 사용:   python rag_index_qdrant.py [config.json]
import json, hashlib, os, re, sqlite3, struct, sys, time
import urllib.request

CFG = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "config.json", encoding="utf-8"))
QURL = CFG["qdrant_url"].rstrip("/")          # 예: http://10.x.x.x:30833
COLL = CFG.get("qdrant_collection", "office_docs")
DIM = CFG.get("vector_dim", 768)              # EmbeddingGemma2 MRL 768
DB = CFG["db_path"]; CH = CFG.get("chunk_chars", 2000); BATCH = CFG.get("batch", 32)

def http(method, path, payload=None, timeout=300):
    req = urllib.request.Request(QURL + path, method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
    return json.loads(body) if body else {}

def embed(texts):
    url = CFG["embedding_url"]
    body = json.dumps({"model": CFG.get("embedding_model", "embeddinggemma2"), "input": texts}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())["embeddings"]

def chunks_of(path):
    try: src = open(path, encoding="utf-8", errors="ignore").read()
    except Exception: return []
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

# 컬렉션 생성 (768차원 코사인)
try:
    http("GET", f"/collections/{COLL}")
except Exception:
    http("PUT", f"/collections/{COLL}", {
        "vectors": {"size": DIM, "distance": "Cosine"},
        "on_disk_payload": True})
    print(f"컬렉션 생성: {COLL} ({DIM}차원)")

# 해시 장부 (SQLite — 증분 판정 전용)
con = sqlite3.connect(DB)
con.execute("CREATE TABLE IF NOT EXISTS hashes(id TEXT PRIMARY KEY, hash TEXT, path TEXT)")
known = {r[0]: r[1] for r in con.execute("SELECT id, hash FROM hashes")}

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
    points = [{"id": int(r["id"][:12], 16) % (2**63), "vector": v,
               "payload": {"path": r["path"], "part": r["part"],
                           "text": r["text"], "hash": r["hash"], "id": r["id"]}}
              for r, v in zip(b, vecs)]
    http("PUT", f"/collections/{COLL}/points?wait=true", {"points": points})
    for r in b:
        con.execute("INSERT OR REPLACE INTO hashes(id, hash, path) VALUES(?,?,?)",
                    (r["id"], r["hash"], r["path"]))
    con.commit(); done += len(b)
    print(f"{done}/{len(todo)} {time.time()-t0:.0f}s", flush=True)

# 삭제된 파일 정리: 장부에 남아있는데 디스크에 없는 경로의 포인트 삭제
paths_alive = set()
for root in CFG["sources"]:
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if fn.endswith(exts): paths_alive.add(os.path.relpath(os.path.join(dp, fn)))
dead = [rid for rid, path in list(con.execute("SELECT id, path FROM hashes")) if path not in paths_alive]
if dead:
    ids = [int(rid[:12], 16) % (2**63) for rid in dead]
    http("POST", f"/collections/{COLL}/points/delete?wait=true", {"points": ids})
    con.executemany("DELETE FROM hashes WHERE id=?", [(d,) for d in dead])
    print(f"삭제반영: {len(dead)} 포인트")
con.commit()
info = http("GET", f"/collections/{COLL}")
print(f"완료: 컬렉션 총 {info['result'].get('points_count', '?')} 포인트", flush=True)
