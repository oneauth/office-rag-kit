# office_download.ps1 — Qwen4 사무실 모델 다운로더 (ModelScope, CA 오류 우회)
# 실행: powershell -ExecutionPolicy Bypass -File office_download.ps1
$ErrorActionPreference = "Continue"
$root = "D:\qwen4"
New-Item -ItemType Directory -Force -Path "$root\UD-Q3_K_XL", "$root\engram" | Out-Null
$ms = "https://modelscope.cn/models/unsloth/Qwen4-35B-A3B-GGUF/resolve/master"

$jobs = @(
  @{ u = "$ms/UD-Q3_K_XL/Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf"; o = "$root\UD-Q3_K_XL\Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf" },
  @{ u = "$ms/UD-Q3_K_XL/Qwen4-35B-A3B-UD-Q3_K_XL-00002-of-00002.gguf"; o = "$root\UD-Q3_K_XL\Qwen4-35B-A3B-UD-Q3_K_XL-00002-of-00002.gguf" },
  @{ u = "$ms/engram/Qwen4-35B-A3B-engram-Q8_0.gguf_file"; o = "$root\engram\Qwen4-35B-A3B-engram-Q8_0.gguf" }
)

# 3개 동시 다운로드 (끊기면 스크립트 재실행 = 이어받기)
$procs = @()
foreach ($f in $jobs) {
  $args = "-k -L -C - --retry 5 --retry-delay 3 -o `"$($f.o)`" `"$($f.u)`""
  $procs += Start-Process -FilePath "curl.exe" -ArgumentList $args -NoNewWindow -PassThru
  Write-Host "시작: $(Split-Path $f.o -Leaf)"
}
$procs | Wait-Process
Write-Host "`n[완료] 파일 확인:"
Get-ChildItem "$root\UD-Q3_K_XL", "$root\engram" | Format-Table Name, @{n="GB";e={[math]::Round($_.Length/1GB,1)}}
Write-Host "다음: 03_run 참고 — llama-server.exe 실행 (README의 PowerShell 실행 명령)"
