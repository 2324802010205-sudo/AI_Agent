import json, sys
from pathlib import Path
sys.path.insert(0, "AgentScope-Backend/scripts")
import official_matrix as M
plan = json.loads(Path("outputs/experiments/plan-v3.0/plan.json").read_text("utf-8"))
api = M.Api("http://127.0.0.1:8777", Path("/mnt/c/Users/ADMIN/AgentScope-Official-v3/data/session-token").read_text().strip())
ledger = Path("outputs/experiments/official-v3/smoke-ledger.jsonl")
runner = M.Runner(api, plan, ledger, Path("/mnt/c/Users/ADMIN/Downloads/synthetic_sales_B.xlsx").read_bytes())
result = runner.execute("S01-r1")
print(json.dumps(result, ensure_ascii=False))
