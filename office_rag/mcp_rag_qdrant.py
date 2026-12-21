# mcp_rag_qdrant.py — 사무실 RAG MCP 서버 (Qdrant K8s + 사내 EmbeddingGemma2, stdlib만)
# 등록 예: claude add-mcp / hermes config.yaml 등 — stdio 서버
#   command: python  args: [mcp_rag_qdrant.py]  (config.json이 같은 폴더에 있어야 함)
import json, os, sys

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8"))
QURL = CFG["qdrant_url"].rstrip("/")
COLL = CFG.get("qdrant_collection", "office_docs")

def _post(url, payload, timeout=300):
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def embed(text):
    return _post(CFG["embedding_url"], {"model": CFG.get("embedding_model", "embeddinggemma2"),
                                        "input": [text]})["embeddings"][0]

def rag_search(query, top_k=5):
    qv = embed(query)
    d = _post(f"{QURL}/collections/{COLL}/points/search",
              {"vector": qv, "limit": top_k, "with_payload": True})
    lines = []
    for i, p in enumerate(d["result"], 1):
        pl = p.get("payload", {})
        lines.append(f"#{i} [{p.get('score', 0):.3f}] {pl.get('path','')}\n{pl.get('text','')[:400]}")
    return "\n\n".join(lines) if lines else "결과 없음 (인덱싱 먼저: rag_index_qdrant.py)"

TOOLS = [{
    "name": "rag_search",
    "description": "사내 RAG 벡터검색 (회사 소스·문서·매뉴얼, Qdrant K8s 서버). 경로·청크 근거 반환.",
    "inputSchema": {"type": "object", "properties": {
        "query": {"type": "string"},
        "top_k": {"type": "integer", "description": "반환 개수 (기본 5)"}},
        "required": ["query"]}
}]

def handle(msg):
    m = msg.get("method", "")
    if m == "initialize":
        return {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                "serverInfo": {"name": "office-rag", "version": "1.0.0"}}
    if m == "tools/list":
        return {"tools": TOOLS}
    if m == "tools/call":
        a = msg.get("params", {}).get("arguments", {})
        try:
            out = rag_search(a.get("query", ""), int(a.get("top_k", 5)))
            return {"content": [{"type": "text", "text": out}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"오류: {e}"}], "isError": True}
    return None

for raw in sys.stdin:
    line = raw.strip()
    if not line: continue
    try: msg = json.loads(line)
    except Exception: continue
    if msg.get("method", "").startswith("notifications/"): continue
    resp = handle(msg)
    if resp is not None:
        print(json.dumps({"jsonrpc": "2.0", "id": msg.get("id"), "result": resp}), flush=True)
