"""Documentation that describes what the model receives must match what the code sends."""

from pathlib import Path

from agentscope import skill_context
from agentscope.experiments import conditions
from agentscope.skills import SkillRegistry

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_companion_text_files_are_written_into_the_prompt():
    text = SkillRegistry.format_materials("body", {"references/notes.md": "rates"})
    assert '<skill_file path="references/notes.md">' in text and "rates" in text


def test_the_runtime_document_says_companion_files_are_sent_not_only_skill_md():
    text = (DOCS / "MULTI_SKILL_RUNTIME_VI.md").read_text("utf-8")
    assert "Chỉ văn bản `SKILL.md` được gửi" not in text
    assert "<skill_files>" in text and "128 KB" in text
    assert "run_skill_script" in text and "luôn bị từ chối" in text


def test_the_module_docstring_and_the_control_description_agree():
    doc = " ".join(skill_context.__doc__.split())
    assert "Only ``SKILL.md`` text is ever delivered" not in doc
    assert "<skill_files>" in doc and "128 KB" in doc
    control = next(c for c in conditions.MANDATORY_CONTROLS if c["id"] == "no_bundled_code_execution")
    assert "only SKILL.md text is snapshotted" not in control["enforced_by"]
    assert "companion files are sent as text" in control["enforced_by"]
    assert "run_skill_script always refuses" in control["enforced_by"]
