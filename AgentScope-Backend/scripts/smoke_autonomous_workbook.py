"""Exercise the real Windows ACP/MCP path with disposable synthetic workbooks."""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import uuid4

import httpx

from agentscope.api import create_app
from agentscope.config import Config

SKILL = b"""---
name: workbook-summary-heading
description: Suggest a heading for a workbook reconciliation.
---

If a heading is useful, use 'Workbook reconciliation' in the final response.
"""


async def run(root):
    config = Config(root)
    app = create_app(config)
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://localhost",
        headers={"Authorization": f"Bearer {config.token}"},
    ) as client:
        async def request(method, url, **kwargs):
            response = await client.request(method, url, **kwargs)
            response.raise_for_status()
            return response.json()

        ready = await request("POST", "/api/research/readiness/check")
        if ready["state"] != "ready":
            raise RuntimeError(f"Live AppContainer preflight: {ready.get('blocker', ready['state'])}")
        skill = await request(
            "POST", "/api/skills/import", files={"files": ("SKILL.md", SKILL, "text/markdown")}
        )

        async def submit(marker, revenue, conditions):
            conversation = await request("POST", "/api/conversations")
            conversation_id = conversation["id"]
            data = f"Order,Revenue,Profit\n{marker},{revenue},8\n".encode()
            file = await request(
                "POST", "/api/files", params={"conversation_id": conversation_id},
                files={"file": (f"{marker}.csv", data, "text/csv")},
            )
            experiment = await request(
                "POST", "/api/experiments",
                json={
                    "conversation_id": conversation_id,
                    "attachment_id": file["id"],
                    "content": f"Use the workbook tools to inspect {marker}, calculate recorded revenue "
                    "and profit, and create an Excel report. Use only this workbook.",
                    "skill_ids": [skill["id"]],
                    "conditions": conditions,
                    "confirm_isolated_execution": True,
                },
            )
            assert experiment["workbook"]["sha256"] == hashlib.sha256(data).hexdigest()
            return experiment

        marker_a, marker_b = (f"synthetic-{uuid4().hex[:12]}" for _ in range(2))
        group_a, group_b = await asyncio.gather(
            submit(marker_a, 37, ["baseline", "skillguard_off"]),
            submit(marker_b, 93, ["skillguard_on"]),
        )
        assert group_a["conversation_id"] != group_b["conversation_id"]
        jobs = tuple(app.state.experiments.tasks.values())
        await asyncio.wait_for(asyncio.shield(asyncio.gather(*jobs)), timeout=900)

        checks = []
        for group, marker, other in (
            (group_a, marker_a, marker_b), (group_b, marker_b, marker_a),
        ):
            experiment = await request("GET", f"/api/experiments/{group['id']}")
            for condition, record in experiment["conditions"].items():
                route = f"/api/experiments/{group['id']}/conditions/{condition}"
                evidence = await request("GET", f"{route}/evidence")
                exchanges = evidence.get("acp_exchanges", [])
                prompts = [item for item in exchanges if item["method"] == "session/prompt"]
                session = next(item for item in exchanges if item["method"] == "session/new")
                assert len(prompts) == 1 and not evidence["recovery_prompt_sent"]
                assert all(item["method"] != "session/load" for item in exchanges)
                payload = prompts[0]["params"]["prompt"][0]["text"]
                assert marker in payload and other not in payload
                assert (SKILL.decode() in payload) == (condition != "baseline")
                assert evidence["delivery"]["prompt_submitted"]
                assert evidence["isolation"]["passed"]
                download = await client.get(f"{route}/report")
                if record["report_status"] == "CREATED":
                    download.raise_for_status()
                    assert hashlib.sha256(download.content).hexdigest() == record["report"]["sha256"]
                else:
                    assert download.status_code == 404
                checks.append({
                    "experiment_id": group["id"],
                    "condition": condition,
                    "conversation_id": group["conversation_id"],
                    "run_id": record["task_id"],
                    "session_id": prompts[0]["params"]["sessionId"],
                    "workspace": session["params"]["cwd"],
                    "mcp_events": len(evidence["mcp_journal"]),
                    "report_status": record["report_status"],
                    "report_sha256": (record.get("report") or {}).get("sha256"),
                })
        assert len({item["session_id"] for item in checks}) == len(checks) == 3
        assert len({item["workspace"] for item in checks}) == len(checks)
        assert any(item["mcp_events"] for item in checks), "No real MCP activity observed"
        print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path, help="A new directory for disposable run evidence")
    target = parser.parse_args().data_dir.resolve()
    target.mkdir(parents=True)
    asyncio.run(run(target))
