# rag_ask.py — RAG 검색 + 사내 LLM 답변 (사용: python rag_ask.py "질의" [top_k])
import json, sqlite3, struct, sys
import urllib.request
import numpy as np

CFG = json.load(open("config.json", encoding="utf-8"))
CHAT_URL = CFG.get("chat_url", CFG["embedding_url"].replace("/embeddings", "/chat/completions"))
CHAT_MODEL = CFG.get("chat_model", "")  # 빈값 = 게이트웨이 기본 모델
k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
q = sys.argv[1]

def post(url, payload, timeout=300):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

qv = np.array(post(CFG["embedding_url"], {"model": CFG.get("embedding_model", "embeddinggemma2"),
                                          "input": [q]})["embeddings"][0], dtype=np.float32)
con = sqlite3.connect(CFG["db_path"])
rows = [(p, t, np.frombuffer(v, dtype=np.float32)) for p, t, v in con.execute("SELECT path, text, vec FROM chunks")]
top = sorted(((float(qv @ v / ((np.linalg.norm(qv) * np.linalg.norm(v)) + 1e-9)), p, t)
              for p, t, v in rows), reverse=True)[:k]

ctx = "\n\n".join(f"[{i+1}] {p}\n{t[:800]}" for i, (s, p, t) in enumerate(top))
print("=== 검색 근거 ===")
for i, (s, p, t) in enumerate(top, 1): print(f"[{i}] {s:.3f} {p}")

payload = {"messages": [
    {"role": "system", "content": "다음 근거만 근거로 답변하라. 근거에 없으면 모른다고 답하라.\n\n" + ctx},
    {"role": "user", "content": q}]}
if CHAT_MODEL: payload["model"] = CHAT_MODEL
d = post(CHAT_URL, payload)
msg = d.get("choices", [{}])[0].get("message", {})
print("\n=== 답변 ===\n" + (msg.get("content") or msg.get("reasoning_content") or str(msg))[:2000])
