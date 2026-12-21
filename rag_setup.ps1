# rag_setup.ps1 — 한 줄 실행: irm .../rag_setup.ps1 -OutFile rag_setup.ps1; .\rag_setup.ps1
$ErrorActionPreference = "Stop"
$base = "https://raw.githubusercontent.com/oneauth/qwen4-office-kit/main/office_rag"
New-Item -ItemType Directory -Force -Path "D:\qwen4\rag\k8s" | Out-Null
cd D:\qwen4\rag
foreach ($f in "rag_index.py", "rag_search.py", "rag_ask.py", "rag_index_qdrant.py", "rag_search_qdrant.py", "mcp_rag_qdrant.py", "config.example.json", "k8s/qdrant.yaml") {
  irm "$base/$f" -OutFile $f
  Write-Host "받음: $f"
}
if (-not (Test-Path config.json)) { Copy-Item config.example.json config.json }
Write-Host "`n[1/3] Qdrant K8s 배포 (한 번만):  kubectl apply -f k8s\qdrant.yaml"
Write-Host "[2/3] config.json: sources(소스 폴더) + qdrant_url(노드IP:30833) 채우기"
Write-Host "[3/3] python rag_index_qdrant.py config.json  →  python rag_search_qdrant.py \"질의\" 5"
Write-Host "`n[1/2] config.json 채우기: embedding_url + sources 두 항목만"
notepad config.json
Write-Host "[2/2] 저장·닫은 후 아래 두 줄로 진행:"
Write-Host "  python rag_index.py config.json     # 인덱싱"
Write-Host "  python rag_ask.py "질의" 5   # 검색+답변
  python rag_search.py `"질의`" 5      # 검색"
