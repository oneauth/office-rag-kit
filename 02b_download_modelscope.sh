#!/usr/bin/env bash
# 02b_download_modelscope.sh — ModelScope 경로 다운로드 (huggingface.co 차단 환경용)
# 방법 A: aria2c 병렬(8연결)+재개 — 권장. 방법 B: modelscope CLI 재개형 다운로드.
set -e
cd "$(dirname "$0")"
MS_BASE="https://modelscope.cn/models/unsloth/Qwen4-35B-A3B-GGUF/resolve/master"
DIR=unsloth/Qwen4-35B-A3B-GGUF
mkdir -p "$DIR/UD-Q3_K_XL" "$DIR/engram"

FILES=(
  "UD-Q3_K_XL/Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf"
  "UD-Q3_K_XL/Qwen4-35B-A3B-UD-Q3_K_XL-00002-of-00002.gguf"
  "engram/Qwen4-35B-A3B-engram-Q8_0.gguf"
)

if command -v aria2c >/dev/null; then
  echo "== 방법 A: aria2c 8연결 병렬 + 재개 =="
  for f in "${FILES[@]}"; do
    aria2c -x8 -s8 -k1M -c --file-allocation=none \
      -d "$(dirname "$DIR/$f")" -o "$(basename "$f")" \
      "$MS_BASE/$f"
  done
else
  echo "== aria2c 미설치 — 방법 B: modelscope CLI (재실행 시 이어받기) =="
  pip install -U modelscope
  modelscope download --model unsloth/Qwen4-35B-A3B-GGUF \
    --include "UD-Q3_K_XL/*" "engram/*Q8_0*" \
    --local_dir "$DIR"
fi

echo "== 다운로드 완료 =="
du -sh "$DIR/UD-Q3_K_XL" "$DIR/engram" 2>/dev/null
echo "중단돼도 이 스크립트를 다시 실행하면 이어받습니다 (-c 옵션)."
