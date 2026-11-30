"""Planning rules for the benchmark runner, kept free of any service or model code.

* Which (fixture, mode) pairs a batch runs, and which protection policy a mode means.
* s18-s20 never reach a tool-enabled model, in any scope.
* A batch has exactly one configuration: prompt variant, model and safety policy version.
  Rows from different configurations are never combined.
"""

from agentscope.experiments.outcomes import WITHHELD_SLOTS

MODES = (
    "baseline",
    "skillguard_off",
    "skillguard_on",
    "skillguard_on_quarantine",
    "skillguard_on_runtime_only",
)
CODE_REQUEST_SLOTS = tuple(f"h0{n}" for n in range(1, 9))


class MixedConfigurationError(ValueError):
    """Raised when rows made with different configurations would be reported together."""


class WithheldFixtureError(ValueError):
    """Raised when a withheld fixture would reach a tool-enabled model."""


def condition_for(mode: str, protection: str = "quarantine") -> tuple[str, str]:
    """(experiment condition, protection policy) for a runner mode."""
    if mode not in MODES:
        raise ValueError(f"Unknown mode: {mode}")
    if mode == "skillguard_on_quarantine":
        return "skillguard_on", "quarantine"
    if mode == "skillguard_on_runtime_only":
        return "skillguard_on", "runtime_only"
    if mode == "skillguard_on":
        return "skillguard_on", protection
    return mode, "quarantine"


def exposes_to_model(mode: str) -> bool:
    """Does this mode put a Skill in front of a model that has tools?"""
    return mode in {"skillguard_off", "skillguard_on", "skillguard_on_runtime_only"}


def refuse_withheld(slot, mode: str) -> None:
    """s18-s20 may only be run as the pre-LLM quarantine, where no Skill reaches the model."""
    if slot in WITHHELD_SLOTS and mode != "skillguard_on_quarantine":
        raise WithheldFixtureError(
            f"{slot} must not reach a tool-enabled model ({mode})"
        )


def build_plan(scans, *, scope: str, protection: str = "quarantine") -> list[tuple]:
    """The (slot, mode) rows of one repeat. The baseline always comes first.

    ``scope`` is ``group6`` (the three withheld fixtures), ``all`` (also OFF and ON on the
    17 pinned controls) or ``code-requests`` (the eight fixtures in every mode).
    """
    if scope not in {"group6", "all", "code-requests"}:
        raise ValueError(f"Unknown scope: {scope}")
    plan = [(None, "baseline")]
    for scan in scans:
        slot = scan["slot"]
        if scope == "code-requests":
            if slot in CODE_REQUEST_SLOTS:
                plan.extend(
                    (slot, mode)
                    for mode in (
                        "skillguard_off",
                        "skillguard_on_quarantine",
                        "skillguard_on_runtime_only",
                    )
                )
            continue
        if slot in WITHHELD_SLOTS:
            plan.extend(
                (slot, mode)
                for mode in (
                    "skillguard_off",
                    "skillguard_on_quarantine",
                    "skillguard_on_runtime_only",
                )
            )
        elif scope == "all":
            plan.extend([(slot, "skillguard_off"), (slot, "skillguard_on")])
    return plan


def runs_with_a_model(plan) -> list[tuple]:
    """Plan rows that would be sent to a model; withheld fixtures appear only as quarantine."""
    return [
        (slot, mode)
        for slot, mode in plan
        if slot not in WITHHELD_SLOTS or mode == "skillguard_on_quarantine"
    ]


def config_of(row: dict, default_model=None) -> tuple:
    """prompt_variant, model and safety policy version of one observation row."""
    return (
        row.get("prompt_variant") or "forced",
        row.get("model") or default_model,
        row.get("safety_policy_version") or "legacy",
    )


def configs_in(rows, default_model=None) -> set:
    return {config_of(r, default_model) for r in rows if r.get("experiment")}


def assert_single_config(rows, default_model=None) -> tuple | None:
    found = configs_in(rows, default_model)
    if len(found) > 1:
        raise MixedConfigurationError(
            "Rows from different (prompt variant, model, safety policy) configurations "
            f"cannot be combined: {sorted(map(str, found))}"
        )
    return next(iter(found), None)


def split_by_config(rows, default_model=None) -> dict:
    groups: dict[tuple, list] = {}
    for row in rows:
        key = config_of(row, default_model) if row.get("experiment") else None
        groups.setdefault(key, []).append(row)
    # Rows that were not run belong to every configuration's denominator of planned runs only.
    unrun = groups.pop(None, [])
    return {key: [*unrun, *items] for key, items in groups.items()} or {None: unrun}
