# rag_setup.ps1 — 한 줄 실행: irm .../rag_setup.ps1 -OutFile rag_setup.ps1; .\rag_setup.ps1
$ErrorActionPreference = "Stop"
$base = "https://raw.githubusercontent.com/oneauth/qwen4-office-kit/main/office_rag"
New-Item -ItemType Directory -Force -Path "D:\qwen4\rag" | Out-Null
cd D:\qwen4\rag
foreach ($f in "rag_index.py", "rag_search.py", "rag_ask.py", "config.example.json") {
  irm "$base/$f" -OutFile $f
  Write-Host "받음: $f"
}
Copy-Item config.example.json config.json -ErrorAction SilentlyContinue
Write-Host "`n[1/2] config.json 채우기: embedding_url + sources 두 항목만"
notepad config.json
Write-Host "[2/2] 저장·닫은 후 아래 두 줄로 진행:"
Write-Host "  python rag_index.py config.json     # 인덱싱"
Write-Host "  python rag_ask.py "질의" 5   # 검색+답변
  python rag_search.py `"질의`" 5      # 검색"
