#!/bin/sh
# Kairos の画面の自動回帰テスト（Playwright / Chromium）
#   export KAIROS_PASS=...   （パスフレーズ。リポジトリには書かない）
#   python3 -m http.server 8765 &   （リポジトリの直下で）
#   sh tests/run_all.sh
cd "$(dirname "$0")"
fail=0
for t in t_srch t_cv t_p0 t_rx2 t_p1b t_p2 t_ccr t_sc t_ix t_pt t_q t_p1 t_gs t_mn; do
  r=$(python3 "$t.py" 2>&1 | grep -E '^PASS' | tail -1)
  echo "$t: $r"
  echo "$r" | grep -qE "FAIL (0|\[\])$" || fail=1
done
exit $fail
