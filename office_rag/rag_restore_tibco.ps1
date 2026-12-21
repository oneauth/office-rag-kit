# rag_restore_tibco.ps1 — TIBCO 벡터DB 복원 (GitHub 릴리스 스냅샷 → 사무실 Qdrant)
# 사용: .\rag_restore_tibco.ps1 -QdrantUrl http://<노드IP>:30833
param([Parameter(Mandatory=$true)][string]$QdrantUrl)
$ErrorActionPreference = "Stop"
$QdrantUrl = $QdrantUrl.TrimEnd("/")
$file = "tibco_docs.snapshot"

if (-not (Test-Path $file)) {
  Write-Host "스냅샷 다운로드 중 (약 600MB)..."
  curl.exe -L -o $file "https://github.com/oneauth/office-rag-kit/releases/download/tibco-v1/tibco_docs.snapshot"
}
Write-Host "크기: $((Get-Item $file).Length / 1MB) MB"

# 복원 (벡터 포함 — 임베딩 재계산 불필요)
Write-Host "Qdrant 복원 중..."
curl.exe -X POST "$QdrantUrl/collections/tibco_docs/snapshots/upload?priority=snapshot" -F "snapshot=@$file"

# 검증
Start-Sleep 3
$r = Invoke-RestMethod "$QdrantUrl/collections/tibco_docs" -TimeoutSec 60
Write-Host ("복원 완료: {0} 포인트 / 상태 {1}" -f $r.result.points_count, $r.result.status)
Write-Host "이제 rag_search_qdrant.py 'EMS 장애 복구' 3 로 TIBCO 매뉴얼 검색 가능"
