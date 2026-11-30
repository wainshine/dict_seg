#!/usr/bin/env bash
# dict-seg 本地门禁（治理 TST-14）：pytest 全量，退出码 0 即通过。
# 用法：bash scripts/check.sh
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pytest tests/ -q
