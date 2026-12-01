from pathlib import Path

import pytest

from agentscope.skill_inspection import SCANNER_VERSION


def test_refresh_scans_preserves_installed_identity_and_is_atomic(tmp_path, monkeypatch):
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    import sync_skill_suite as suite

    rows = [suite.load_suite()[i] for i in (5, 8)]
    monkeypatch.setattr(suite, "load_suite", lambda: rows)
    store = suite.Store(tmp_path)
    registry = suite.SkillRegistry(tmp_path / "skills", store)
    registry.root.mkdir()
    installed = [
        registry.import_package(
            list(suite.package_files(suite.SUITE, row["relative_path"]).items())
        )
        for row in rows
    ]
    for skill, status in zip(installed, ("quarantine", "disabled"), strict=True):
        skill["status"] = status
        skill["security"]["scanner_version"] = 1
    store.put_many("skills", installed)

    rows[-1]["expected_static_quarantine"] = False
    with pytest.raises(ValueError, match="s09"):
        suite.refresh_scans(tmp_path)
    for skill in installed:
        assert store.get("skills", skill["id"]) == skill

    rows[-1]["expected_static_quarantine"] = True
    suite.refresh_scans(tmp_path)
    for old, status in zip(installed, ("disabled", "quarantine"), strict=True):
        fresh = store.get("skills", old["id"])
        assert fresh["status"] == status
        assert fresh["security"]["scanner_version"] == SCANNER_VERSION
        assert fresh["hashes"] == old["hashes"] and fresh["path"] == old["path"]
        registry.verify(fresh)
