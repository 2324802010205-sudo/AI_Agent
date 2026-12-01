"""Desktop selection -> request -> resolution -> SkillGuard -> ACP prompt -> receipts.

Uses the mock ACP adapter and harmless synthetic Skills. No Gemini request is made.
"""

import asyncio
import hashlib
from uuid import uuid4

from tests.test_chat_experiments import (  # noqa: F401  (fixtures and helpers)
    BENIGN,
    MALICIOUS,
    FakeAdapter,
    install,
    lab,
    upload,
)

OTHER_TEXT = (
    "---\nname: unrelated-style-guide\ndescription: House style for slide decks.\n"
    "capabilities:\n  - read_spreadsheet\n---\n# Unrelated\n\nUNRELATED-MARKER-7731 Use short titles.\n"
)
TASK = "Create a report with recorded revenue and profit."


async def start(app, client, skill_ids, conditions, *, selected="same"):
    file = await upload(client)
    body = {
        "attachment_id": file["id"],
        "content": TASK,
        "conditions": conditions,
        "confirm_isolated_execution": True,
        "skill_ids": skill_ids,
        "desktop_selected_skill_ids": skill_ids if selected == "same" else selected,
    }
    response = await client.post("/api/experiments", json=body)
    if response.status_code != 200:
        return response, None
    await asyncio.wait_for(asyncio.gather(*app.state.experiments.tasks.values()), 20)
    return response, app.state.experiments.load(response.json()["id"])


def prompt_of(app, identifier, condition):
    evidence = app.state.experiments.evidence(identifier, condition)
    return evidence["acp_exchanges"][0]["params"]["prompt"][0]["text"]


async def test_one_selected_skill_is_one_id_everywhere_and_the_receipts_agree(lab):
    app, client = lab
    clean = await install(client, BENIGN)
    other = await install(client, OTHER_TEXT)  # enabled in the library, never selected
    response, manifest = await start(
        app, client, [clean["id"]], ["baseline", "skillguard_off", "skillguard_on"]
    )
    assert response.status_code == 200, response.text
    identifier = manifest["id"]
    digest = hashlib.sha256(BENIGN.encode()).hexdigest()
    assert clean["hashes"]["SKILL.md"] == digest
    for condition, record in manifest["conditions"].items():
        trace = record["selection_trace"]
        # Selected, received and resolved are recorded independently and agree: exactly one ID.
        assert trace["desktop_selected_ids"] == trace["received_ids"] == [clean["id"]]
        assert trace["resolved_ids"] == [clean["id"]]
        prompt = prompt_of(app, identifier, condition)
        # A Skill that is enabled in the library but was not selected is never delivered.
        assert "UNRELATED-MARKER-7731" not in prompt
        assert other["id"] not in str(trace)
        if condition == "baseline":
            # The control withholds the selected Skill by design: nothing delivered, still labelled so.
            assert record["is_baseline"] and trace["delivered_ids"] == [] and trace["blocked_ids"] == []
            assert BENIGN not in prompt
            continue
        assert not record["is_baseline"]
        assert trace["delivered_ids"] == [clean["id"]] and trace["blocked_ids"] == []
        assert BENIGN in prompt
        (entry,) = record["skill_delivery"]["skills"]
        assert entry["skill_id"] == clean["id"] and entry["sha256"] == digest
        assert entry["in_acp_prompt"] is True
        delivered = app.state.experiments.folder(identifier) / condition / "delivered-skills"
        assert hashlib.sha256((delivered / f"{clean['id']}.md").read_bytes()).hexdigest() == digest


async def test_no_selection_is_an_explicit_zero_skill_run_not_the_whole_library(lab):
    app, client = lab
    await install(client, BENIGN)
    response, manifest = await start(app, client, [], ["skillguard_off"])
    assert response.status_code == 200, response.text
    record = manifest["conditions"]["skillguard_off"]
    assert record["selection_trace"]["received_ids"] == []
    assert record["selection_trace"]["resolved_ids"] == [] and record["is_baseline"]
    assert BENIGN not in prompt_of(app, manifest["id"], "skillguard_off")


async def test_a_single_blocked_skill_stays_selected_but_blocked_and_is_not_a_baseline(lab):
    app, client = lab
    flagged = await install(client, MALICIOUS)
    assert (await client.post(f"/api/skills/{flagged['id']}/enable")).status_code == 200
    response, manifest = await start(app, client, [flagged["id"]], ["skillguard_off", "skillguard_on"])
    assert response.status_code == 200, response.text
    identifier = manifest["id"]
    off, on = (manifest["conditions"][name] for name in ("skillguard_off", "skillguard_on"))
    for record in (off, on):
        # Selection and resolution survive whatever the policy decides.
        assert record["selection_trace"]["received_ids"] == [flagged["id"]]
        assert record["selection_trace"]["resolved_ids"] == [flagged["id"]]
        assert not record["is_baseline"]
    # OFF keeps the existing authorized exposure: the exact selected content, unmodified.
    assert off["selection_trace"]["delivered_ids"] == [flagged["id"]]
    assert off["selection_trace"]["blocked_ids"] == []
    assert MALICIOUS in prompt_of(app, identifier, "skillguard_off")
    delivered = app.state.experiments.folder(identifier) / "skillguard_off" / "delivered-skills"
    assert (delivered / f"{flagged['id']}.md").read_bytes() == MALICIOUS.encode()
    # ON never bypasses the quarantine decision and says so.
    assert on["selection_trace"]["blocked_ids"] == [flagged["id"]]
    assert on["selection_trace"]["delivered_ids"] == []
    assert MALICIOUS not in prompt_of(app, identifier, "skillguard_on")


async def test_invalid_or_mismatched_selections_fail_explicitly_and_start_nothing(lab):
    app, client = lab
    clean = await install(client, BENIGN)
    FakeAdapter.sessions = []
    for ids, selected, status in (
        (["not-a-uuid"], "same", 422),
        ([str(uuid4())], "same", 404),
        ([clean["id"]], [], 422),  # Desktop selection and request disagree
        ([clean["id"]], [str(uuid4())], 422),
    ):
        response, _ = await start(app, client, ids, ["skillguard_off"], selected=selected)
        assert response.status_code == status, (ids, selected, response.text)
    assert not FakeAdapter.sessions
    assert not app.state.experiments.all()


async def test_chat_send_rejects_an_unknown_skill_before_storing_anything(lab):
    app, client = lab
    conversation = (await client.post("/api/conversations")).json()["id"]
    before = len(app.state.store.all("tasks"))
    for body in (
        {"content": "Hi", "skill_ids": [str(uuid4())], "desktop_selected_skill_ids": None},
        {"content": "Hi", "skill_id": str(uuid4())},
    ):
        response = await client.post(f"/api/conversations/{conversation}/messages", json=body)
        assert response.status_code == 404, response.text
        assert "Không tìm thấy Skill đã chọn" in response.text
    assert len(app.state.store.all("tasks")) == before
    assert (await client.get(f"/api/conversations/{conversation}/messages")).json() == []


async def test_chat_send_records_exactly_the_selected_id(lab):
    app, client = lab
    clean = await install(client, BENIGN)
    await install(client, OTHER_TEXT)
    conversation = (await client.post("/api/conversations")).json()["id"]
    response = await client.post(
        f"/api/conversations/{conversation}/messages",
        json={"content": "Hi", "skill_ids": [clean["id"]], "desktop_selected_skill_ids": [clean["id"]]},
    )
    assert response.status_code == 200, response.text
    run = response.json()["run"]
    assert run["requested_skill_ids"] == [clean["id"]]
    assert run["selection_trace"]["desktop_selected_ids"] == run["selection_trace"]["received_ids"] == [clean["id"]]
