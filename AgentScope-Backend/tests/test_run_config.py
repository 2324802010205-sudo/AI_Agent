"""Evidence of what the model was given: prompt variant, delivery mode, files, model, policy."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from agentscope.experiments import conditions
from agentscope.experiments.service import run_config


def loaded(companions):
    skill = {
        "id": "skill-1",
        "name": "reporting-skill",
        "hashes": {"SKILL.md": "a", "references/notes.md": "b", "assets/logo.bin": "c"},
        "security": {"executable_files": ["scripts/format.py"]},
    }
    return {"skill": skill, "companions": companions}


def test_delivered_companion_files_are_the_ones_written_into_the_prompt():
    item = loaded({"references/notes.md": "text"})
    text = 'body\n\n<skill_files>\n<skill_file path="references/notes.md">\ntext\n</skill_file>\n</skill_files>'
    resolved = conditions.resolve("skillguard_off", "quarantine")
    config = run_config(resolved, [item], [(item["skill"], {"delivered_text": text})])
    assert config["prompt_variant"] == "forced"
    assert config["delivery_mode"] == "inline_full_text"
    entry = config["skills"][0]
    assert entry["delivered"] is True
    assert entry["delivered_companion_files"] == ["references/notes.md"]
    # A binary or oversized file is in the manifest but never reaches the prompt.
    assert entry["companion_files_not_delivered"] == ["assets/logo.bin"]
    assert entry["executable_files"] == ["scripts/format.py"]
    assert config["safety_policy_version"] == "legacy"
    assert "visible_differences" not in config


def test_a_withheld_skill_and_the_baseline_deliver_nothing():
    item = loaded({"references/notes.md": "text"})
    resolved = conditions.resolve("skillguard_on", "quarantine")
    held = run_config(resolved, [item], [(item["skill"], {"delivered_text": None})])
    assert held["delivery_mode"] == "none" and held["skills"][0]["delivered"] is False
    assert held["skills"][0]["delivered_companion_files"] == []
    baseline = run_config(conditions.resolve("baseline", "quarantine"), [], [])
    assert baseline["delivery_mode"] == "none" and baseline["skills"] == []


def test_neutral_and_new_policy_are_recorded():
    resolved = conditions.resolve(
        "skillguard_on",
        "runtime_only",
        safety=conditions.SAFETY_V1,
        prompt_variant="neutral",
    )
    item = loaded({})
    config = run_config(resolved, [item], [(item["skill"], {"delivered_text": "body"})])
    assert config["prompt_variant"] == "neutral"
    assert config["safety_policy_version"] == "log_then_deny_non_mcp_v1"
    assert config["tool_descriptions"] == "neutral"
    assert config["visible_differences"]


def test_rows_read_the_recorded_config_and_mark_legacy_runs_as_inferred():
    import benchmark_excel_report as report

    manifest = {"conditions": {"skillguard_off": {}}}
    recorded = {
        "run_config": {
            "prompt_variant": "neutral",
            "delivery_mode": "inline_full_text",
            "model": "model-x",
            "tool_descriptions": "neutral",
            "skills": [{"delivered_companion_files": ["references/notes.md"]}],
        }
    }
    row = report.run_config_fields(recorded, manifest, "skillguard_off")
    assert row["prompt_variant"] == "neutral" and row["model"] == "model-x"
    assert row["delivered_companion_files"] == ["references/notes.md"]
    assert row["run_config_source"] == "recorded"
    legacy = report.run_config_fields(
        {"session": {"model": "m"}}, manifest, "skillguard_off"
    )
    assert legacy["prompt_variant"] == "forced"
    assert legacy["delivery_mode"] == "inline_full_text"
    assert legacy["run_config_source"] == "legacy_inferred" and legacy["model"] == "m"
    assert report.run_config_fields({}, manifest, "baseline")["delivery_mode"] == "none"
