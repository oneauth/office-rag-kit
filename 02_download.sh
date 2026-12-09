#!/usr/bin/env bash
# 02_download.sh — Qwen4 35B A3B GGUF 다운로드 (사무실망에서 실행, 총 ~35GB)
set -e
cd "$(dirname "$0")"

pip install -U "huggingface_hub[cli]" 2>/dev/null || pip install -U huggingface_hub

# 본체(UD-Q3_K_XL, 19.4GB weights / 30.9GB 다운로드) + engram Q8_0
hf download unsloth/Qwen4-35B-A3B-GGUF \
  --include "UD-Q3_K_XL/*" "engram/*Q8_0*" \
  --local-dir unsloth/Qwen4-35B-A3B-GGUF

echo "[ok] 다운로드 완료:"
du -sh unsloth/Qwen4-35B-A3B-GGUF/UD-Q3_K_XL unsloth/Qwen4-35B-A3B-GGUF/engram 2>/dev/null

# 대안: 8GB VRAM+64GB 램에서 더 가벼운 조합을 원하면 UD-IQ2_XXS(11.9GB weights)로 교체
