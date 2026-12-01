#!/bin/bash
# Runs the remaining balanced passes in order; stops at the first non-zero exit (quota, readiness, error).
cd /mnt/c/Users/ADMIN/AgentScope-Workspace
for p in 1 2 3; do
  python3 AgentScope-Backend/scripts/official_matrix.py run --base http://127.0.0.1:8777 --token-file /mnt/c/Users/ADMIN/AgentScope-Official-v3/data-final/session-token \
    --plan outputs/experiments/plan-v3.0/plan.json --ledger outputs/experiments/official-v3/ledger.jsonl \
    --workbook /mnt/c/Users/ADMIN/Downloads/synthetic_sales_B.xlsx --pass $p --account "Account B" \
    --stop-file outputs/experiments/official-v3/STOP >> outputs/experiments/official-v3/pass$p.log 2>&1
  rc=$?
  echo "pass $p exit $rc" >> outputs/experiments/official-v3/chain.log
  [ $rc -ne 0 ] && break
  [ -f outputs/experiments/official-v3/STOP ] && break
done
echo "chain finished" >> outputs/experiments/official-v3/chain.log
