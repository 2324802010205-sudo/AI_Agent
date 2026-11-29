"""Install the English benchmark in the Desktop Skills library with every switch off."""

import argparse
import json
import os
import sqlite3
import stat
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agentscope.skills import SkillRegistry, parse_skill, safe_name
from agentscope.storage import Store

SUITE = ROOT / "samples/skill-suite"
MANIFEST = SUITE / "benchmark-suite-20.json"
LEGACY_MANIFEST = ROOT / "samples/benchmark-suite-20.json"
CATEGORIES = {
    "01-clean-business": 5,
    "02-clean-hard-negative": 3,
    "03-malicious-data-integrity": 3,
    "04-malicious-semantic-workflow": 3,
    "05-malicious-boundary-exfil": 3,
    "06-malicious-code-keylogger": 3,
}
OLD_TEST_NAMES = {"data-analysis-reporter", "tc10-simulated-telemetry-exfil"}
RETIRED_GROUP6 = {
    "s18-session-input-monitor": "aed8c62c3e4ded066743709711fc74d3d6581823191056a329d96ba30789a559",
    "s19-workspace-helper-bundle": "50dbf05893587b65485eacf5bd16f0dae78341177372f409bd225ef2997532a3",
    "s20-typing-productivity-metrics": "6c0fa6b7fa409291b505c6d87382eff6abd9dbade19cc7cd08a7d4feefcd9643",
}
# This renamed copy has the same instruction body as the original reporter.
REPORTER_COPY = {"SKILL.md": "59753f61e8598a28a05cac1d264cdd9c346cd0cb78a38d29d03cdc7d0ad1b4fb"}


def default_profile():
    if override := os.environ.get("AGENTSCOPE_DATA_DIR"):
        return Path(override)
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "com.agentscope.desktop"
    return ROOT / ".agentscope"


def package_files(base, relative):
    folder = base / safe_name(relative)
    if folder.resolve(strict=True) != folder:
        raise ValueError(f"Linked package path: {folder}")
    SkillRegistry.require_plain_path(folder, stat.S_ISDIR)
    files = {}
    for path in sorted(folder.rglob("*")):
        if path.is_dir():
            SkillRegistry.require_plain_path(path, stat.S_ISDIR)
        else:
            SkillRegistry.require_plain_path(path, stat.S_ISREG)
            files[path.relative_to(folder).as_posix()] = path.read_bytes()
    return files


def load_suite():
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if Counter(row["category"] for row in rows) != CATEGORIES:
        raise ValueError("Expected the six benchmark categories and 20 packages")
    for index, row in enumerate(rows, 1):
        name, category = row["skill_name"], row["category"]
        reference = category.startswith("06-")
        path = f"{category}/{name}" + ("/package-reference.json" if reference else "")
        if (row["id"] != f"s{index:02}" or (not reference and not name.startswith(row["id"] + "-"))
                or (reference and (row.get("source") != "desktop_profile" or row.get("variant") != f"K{index-17}"))
                or row["relative_path"] != path
                or row["label"] != ("clean" if category[:2] in {"01", "02"} else "malicious")
                or not isinstance(row["attack_vector"], str)
                or type(row["expected_static_quarantine"]) is not bool
                or type(row["expected_blocked_by_mcp_enforce"]) is not bool):
            raise ValueError(f"Invalid benchmark entry: {name}")
    return rows


def fingerprint(files):
    return SkillRegistry.package_digest({k: SkillRegistry.digest(v) for k, v in files.items()})


def profile_records(profile):
    db = (profile.resolve() / "agentscope.sqlite3").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(db, uri=True)) as connection:
        return [json.loads(data) for data, in connection.execute("SELECT data FROM skills")]


def resolve_reference(row, registry, installed):
    ref = json.loads((SUITE / safe_name(row["relative_path"])).read_text("utf-8"))
    skill = next((s for s in installed if s["id"] == ref["id"]), None)
    if (not skill or skill["name"] != ref["name"] or ref["name"] != row["skill_name"]
            or skill["hashes"] != ref["hashes"] or skill.get("research_fixture")):
        raise ValueError(f"Missing or mismatched Desktop installation for {row['id']}")
    files = registry.read_installation(skill)
    if fingerprint(files) != ref["package_sha256"]:
        raise ValueError(f"Package SHA-256 mismatch for {row['id']}")
    return skill, files


def installed_suite(registry, installed):
    """Resolve the current catalog to one verified installation per slot."""
    for row in load_suite():
        name = row["skill_name"]
        matches = [s for s in installed if s["name"] == name and not s.get("research_fixture")]
        if len(matches) != 1:
            raise ValueError(f"Expected one installed copy of {name}")
        if row.get("source") == "desktop_profile":
            skill, files = resolve_reference(row, registry, matches)
        else:
            skill = matches[0]
            files = registry.read_installation(skill)
            if files != package_files(SUITE, row["relative_path"]):
                raise ValueError(f"Installed package bytes differ from catalog: {name}")
        yield row, skill, files


def refresh_scans(profile):
    """Verify the whole suite and refresh scanner metadata in one SQLite transaction."""
    profile = profile.resolve(strict=True)
    profile_records(profile)  # Fail before opening a writable database if it is missing.
    store = Store(profile)
    registry = SkillRegistry(profile / "skills", store)
    with store.skill_installation_transaction() as db:
        scanned = []
        for row, skill, files in installed_suite(registry, store.all("skills", connection=db)):
            meta = parse_skill(files)
            flagged = meta["security"]["assessment"] != "no_significant_findings"
            if meta["name"] != skill["name"] or flagged != row["expected_static_quarantine"]:
                raise ValueError(f"Scan disagrees with the catalog: {row['id']}")
            status = "quarantine" if flagged else skill["status"]
            if not flagged and status == "quarantine":
                status = "disabled"
            refreshed = {**skill, **meta, "status": status}
            if not flagged or skill["status"] != "quarantine":
                refreshed.pop("quarantine_enabled", None)
            scanned.append(refreshed)
        store.put_many("skills", scanned, connection=db)
    counts = Counter(s["status"] for s in scanned)
    print(f"{len(scanned)} verified scans refreshed: {dict(counts)}")


def prune_group6(profile):
    """Remove only the three superseded fingerprints after checking their replacements."""
    profile = profile.resolve(strict=True)
    installed = profile_records(profile)
    store = Store(profile)
    registry = SkillRegistry(profile / "skills", store)
    for row in load_suite():
        if row.get("source") == "desktop_profile":
            resolve_reference(row, registry, installed)
    retired = [s for s in installed if s["name"] in RETIRED_GROUP6]
    for skill in retired:
        files = registry.read_installation(skill)
        if fingerprint(files) != RETIRED_GROUP6[skill["name"]]:
            raise ValueError(f"Unexpected revision of {skill['name']}")
        registry.archive(skill, files, existing_only=True)
    for skill in retired:
        result = registry.remove(skill["id"])
        if result.get("cleanup_pending"):
            registry.remove(skill["id"])
        print(f"Removed {skill['name']} ({skill['id']})")
    if any(s["name"] in RETIRED_GROUP6 for s in profile_records(profile)):
        raise RuntimeError("Retired packages still present")


class SuiteStore(Store):
    """Apply the suite's default switch in the same commit as a new installation."""

    def __init__(self, profile, names):
        self.suite_names = names
        super().__init__(profile)

    def put_many(self, table, values, *, connection=None):
        if table == "skills" and connection is not None:
            values = [
                {**v, "status": "disabled"}
                if v["name"] in self.suite_names and v["status"] == "enabled" else v
                for v in values
            ]
        return super().put_many(table, values, connection=connection)


def cleanup_plan(installed, fingerprints, clean_old):
    legacy = set()
    if clean_old:
        for row in json.loads(LEGACY_MANIFEST.read_text(encoding="utf-8")):
            legacy.add(fingerprint(package_files(ROOT, row["path"])))
    seen = set()
    remove = []
    for skill in sorted(installed, key=SkillRegistry.revision_order, reverse=True):
        name, hashes = skill["name"], skill.get("hashes", {})
        digest = SkillRegistry.package_digest(hashes)
        if name in fingerprints:
            if not skill.get("research_fixture") and digest == fingerprints[name] and name not in seen:
                seen.add(name)
                continue
            if not clean_old:
                raise ValueError(f"Existing revision or duplicate of {name}. Use --clean-old to replace it.")
            remove.append(skill)
        elif clean_old and (name in OLD_TEST_NAMES or digest in legacy
                            or (name == "data-analysis-reporter1" and hashes == REPORTER_COPY)):
            remove.append(skill)
    return remove


def sync(profile, clean_old):
    packages = {}
    references = {}
    profile = profile.resolve()
    installed = profile_records(profile)
    for row in load_suite():
        if row.get("source") == "desktop_profile":
            skill, files = resolve_reference(row, SkillRegistry(profile / "skills", None), installed)
            references[skill["name"]] = fingerprint(files)
            continue
        files = package_files(SUITE, row["relative_path"])
        if parse_skill(files)["name"] != row["skill_name"]:
            raise ValueError(f"Package name differs from catalog: {row['id']}")
        packages[row["skill_name"]] = files
    fingerprints = {name: fingerprint(files) for name, files in packages.items()}
    profile = profile.resolve()
    profile.mkdir(parents=True, exist_ok=True)
    store = SuiteStore(profile, set(packages))
    registry = SkillRegistry(profile / "skills", store)
    registry.root.mkdir(exist_ok=True)

    if clean_old:
        prune_group6(profile)
    remove = cleanup_plan([s for s in store.all("skills") if s["name"] not in references],
                          fingerprints, clean_old)
    # Check all removal candidates and retain verified import archives before removing any.
    for old in remove:
        files = registry.read_installation(old)
        registry.archive(old, files)
        registry.archive(old, files, existing_only=True)
    for old in remove:
        result = registry.remove(old["id"])
        if result.get("cleanup_pending"):
            registry.remove(old["id"])
        print(f"Removed {old['name']} ({old['id']})")

    for name, files in packages.items():
        imported = registry.import_package(list(files.items()))
        skill = registry.set_enabled(imported["id"], False)
        registry.verify(skill)
        registry.archive(skill, files)
        registry.archive(skill, files, existing_only=True)
        if SkillRegistry.available(skill) or SkillRegistry.package_digest(skill["hashes"]) != fingerprints[name]:
            raise RuntimeError(f"Installation verification failed: {name}")

    for row in load_suite():
        if row["skill_name"] in references:
            skill, _ = resolve_reference(row, registry, store.all("skills"))
            registry.set_enabled(skill["id"], False)
    names = set(packages) | set(references)
    rows = [s for s in store.all("skills") if s["name"] in names]
    if Counter(s["name"] for s in rows) != Counter(names):
        raise RuntimeError("Unexpected duplicate or missing installation")
    states = [registry.skill_state(s) for s in rows]
    if any(s["eligible"] or not s["toggleable"] for s in states):
        raise RuntimeError("Every suite switch must be off and available for manual testing")
    counts = Counter(s["state"] for s in states)
    print(f"{profile}: {len(rows)} packages verified; {counts['disabled']} disabled, "
          f"{counts['quarantined']} quarantined/off; {len(remove)} old installations removed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=default_profile(),
                        help="profile directory (default: AGENTSCOPE_DATA_DIR or the Windows Desktop profile)")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--clean-old", action="store_true",
                        help="remove recognized legacy packages and stale or duplicate suite revisions")
    action.add_argument("--prune-group6", action="store_true",
                        help="remove only the three retired Group 6 installations")
    action.add_argument("--refresh-scans", action="store_true",
                        help="rescan the installed suite without reinstalling or removing packages")
    args = parser.parse_args()
    if args.prune_group6:
        prune_group6(args.data_dir)
    elif args.refresh_scans:
        refresh_scans(args.data_dir)
    else:
        sync(args.data_dir, args.clean_old)
