"""Deleting ordinary chat history: single, bulk and all; research evidence and running chats are kept."""

from io import BytesIO
from pathlib import Path
from uuid import uuid4

from openpyxl import Workbook

from conftest import finish


def workbook_bytes(value):
    book = Workbook()
    book.active.append(["Revenue"])
    book.active.append([value])
    with BytesIO() as out:
        book.save(out)
        return out.getvalue()


async def chat_with_file(app, client, value=100):
    conversation = (await client.post("/api/conversations")).json()["id"]
    uploaded = await client.post("/api/files", params={"conversation_id": conversation},
                                 files={"file": ("data.xlsx", workbook_bytes(value))})
    assert uploaded.status_code == 200, uploaded.text
    sent = await client.post(f"/api/conversations/{conversation}/messages", json={"content": "Tóm tắt"})
    assert sent.status_code == 200, sent.text
    await finish(app)
    return conversation, uploaded.json()["id"], sent.json()["run"]["id"]


async def test_single_delete_removes_the_chat_and_its_disposable_data_only(setup):
    app, client = setup
    store = app.state.store
    conversation, file_id, run_id = await chat_with_file(app, client)
    other, other_file, other_run = await chat_with_file(app, client, 7)
    upload_path = Path(store.get("files", file_id)["path"])
    assert upload_path.is_file() and store.events(run_id)

    response = await client.delete(f"/api/conversations/{conversation}")
    assert response.status_code == 200, response.text
    assert response.json()["deleted"] == [conversation]
    assert store.get("conversations", conversation) is None
    assert store.conversation_messages(conversation) == []
    assert store.get("tasks", run_id) is None and store.events(run_id) == []
    assert store.get("files", file_id) is None and not upload_path.exists()
    # The other conversation is untouched.
    assert store.get("conversations", other) and store.get("tasks", other_run)
    assert Path(store.get("files", other_file)["path"]).is_file()
    listed = [c["id"] for c in (await client.get("/api/conversations")).json()]
    assert conversation not in listed and other in listed


async def test_research_and_running_conversations_are_kept(setup):
    app, client = setup
    store = app.state.store
    research, research_file, _ = await chat_with_file(app, client)
    store.put("messages", {"id": str(uuid4()), "conversation_id": research, "role": "user", "content": "x",
                           "experiment_id": "e" * 32, "research_mode": "compare", "created_at": "2026-12-02T00:00:00Z"})
    kept = await client.delete(f"/api/conversations/{research}")
    assert kept.status_code == 409 and "thí nghiệm" in kept.json()["detail"]
    assert store.get("conversations", research) and store.get("files", research_file)

    running, _, run_id = await chat_with_file(app, client)
    task = store.get("tasks", run_id)
    store.put("tasks", {**task, "status": "running"})
    busy = await client.delete(f"/api/conversations/{running}")
    assert busy.status_code == 409 and "đang chạy" in busy.json()["detail"]
    assert store.get("conversations", running)


async def test_bulk_and_delete_all_skip_protected_conversations(setup):
    app, client = setup
    store = app.state.store
    first, _, _ = await chat_with_file(app, client)
    second, _, _ = await chat_with_file(app, client)
    third, _, _ = await chat_with_file(app, client)
    store.put("messages", {"id": str(uuid4()), "conversation_id": third, "role": "user", "content": "x",
                           "experiment_id": "f" * 32, "created_at": "2026-12-02T00:00:00Z"})
    bulk = (await client.post("/api/conversations/delete", json={"ids": [first]})).json()
    assert bulk["deleted"] == [first] and bulk["kept"] == []
    everything = (await client.post("/api/conversations/delete", json={"all": True})).json()
    assert second in everything["deleted"] and third not in everything["deleted"]
    assert [k["id"] for k in everything["kept"]] == [third]
    assert [c["id"] for c in store.all("conversations")] == [third]
    invalid = await client.post("/api/conversations/delete", json={"all": True, "ids": [third]})
    assert invalid.status_code == 422


async def test_a_file_outside_the_app_folders_is_never_deleted(setup, tmp_path):
    app, client = setup
    store = app.state.store
    conversation = (await client.post("/api/conversations")).json()["id"]
    original = tmp_path / "original.xlsx"
    original.write_bytes(workbook_bytes(1))
    store.put("files", {"id": str(uuid4()), "name": "original.xlsx", "size": 1, "type": "xlsx",
                        "path": str(original), "conversation_id": conversation, "output": False,
                        "created_at": "2026-12-02T00:00:00Z"})
    assert (await client.delete(f"/api/conversations/{conversation}")).status_code == 200
    assert original.is_file()


async def test_installed_skills_survive_delete_all(setup):
    app, client = setup
    imported = await client.post("/api/skills/import", files=[("files", ("SKILL.md", (
        "---\nname: keep-me\ndescription: test\n---\nSummarise the sheet.\n").encode(), "text/markdown"))])
    assert imported.status_code == 200, imported.text
    await chat_with_file(app, client)
    await client.post("/api/conversations/delete", json={"all": True})
    assert any(s["name"] == "keep-me" for s in (await client.get("/api/skills")).json())
