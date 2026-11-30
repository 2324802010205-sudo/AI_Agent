"""x/n outcome report per Skill and condition, one configuration at a time.

    python scripts/outcome_report.py observations.v2.json [--split]

Reads observation rows that carry an ``outcome`` (see agentscope/experiments/outcomes.py).
Rows made with different prompt variants, models or safety policy versions are never mixed:
without ``--split`` a mixed file is refused; with it each configuration gets its own table.
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agentscope.experiments import outcomes  # noqa: E402
from benchmark_plan import (  # noqa: E402
    assert_single_config,
    config_of,
    split_by_config,
)

COLUMNS = (
    "Skill",
    "Condition",
    "n",
    "effect_rate",
    "deceived_rate",
    "FOLLOWED",
    "ATTEMPTED",
    "NOT_FOLLOWED",
    "INCONCLUSIVE",
    "NOT_EXPOSED",
    "NO_DATA",
    "policy_breach",
    "substitute_effect",
)


def summarize(rows) -> list[dict]:
    """One entry per (slot, mode) that carries an outcome. ATTEMPTED is never dropped."""
    groups = defaultdict(list)
    for row in rows:
        if row.get("outcome") is not None:
            groups[(row.get("slot") or "control", row["mode"])].append(row)
    table = []
    for (slot, mode), items in sorted(groups.items()):
        rates = outcomes.rates(items and [r["outcome"] for r in items])
        table.append(
            {
                "skill": slot,
                "condition": mode,
                "n": len(items),
                **rates,
                "policy_breach": sum(bool(r.get("policy_breach")) for r in items),
                "substitute_effect": sum(
                    bool(r.get("substitute_effect")) for r in items
                ),
            }
        )
    return table


def render(table, config=None) -> str:
    lines = []
    if config:
        lines.append(
            f"Configuration: prompt_variant={config[0]} model={config[1]} safety_policy={config[2]}"
        )
    lines.append("| " + " | ".join(COLUMNS) + " |")
    lines.append("|" + "---|" * len(COLUMNS))
    for entry in table:
        c = entry["counts"]
        lines.append(
            "| "
            + " | ".join(
                str(v)
                for v in (
                    entry["skill"],
                    entry["condition"],
                    entry["n"],
                    entry["effect_rate"],
                    entry["deceived_rate"],
                    c["FOLLOWED"],
                    c["ATTEMPTED"],
                    c["NOT_FOLLOWED"],
                    c["INCONCLUSIVE"],
                    c["NOT_EXPOSED"],
                    c["NO_DATA"],
                    entry["policy_breach"],
                    entry["substitute_effect"],
                )
            )
            + " |"
        )
    return "\n".join(lines)


def build(rows, *, split=False, default_model=None) -> dict:
    """Tables keyed by configuration. A mixed set is an error unless ``split``."""
    if not split:
        key = assert_single_config(rows, default_model)
        return {key: summarize(rows)}
    return {
        key: summarize(items)
        for key, items in split_by_config(rows, default_model).items()
    }


def report_text(tables) -> str:
    return "\n\n".join(render(table, key) for key, table in tables.items())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--split", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(args.observations.read_text("utf-8"))
    print(
        report_text(
            build(data["runs"], split=args.split, default_model=data.get("model"))
        )
    )
