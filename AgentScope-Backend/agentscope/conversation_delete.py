"""Delete ordinary chat conversations and only the disposable data that belongs to them.

What is removed: the conversation, its messages, its workbook selection, its chat runs (tasks), their
events and approvals, the ACP session folder of the conversation, and app-owned file copies that no
other conversation uses.

What is never touched:
* a conversation that is running (it must be stopped first);
* a research conversation (any message or run linked to an experiment): its records are evidence;
* installed Skills, experiment folders, official evidence and anything outside the app's own
  ``uploads`` and ``workspace`` folders (the user's original workbooks live elsewhere and stay);
* a file that another conversation, a research run or an experiment still references.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ACTIVE = {"running", "pending", "paused", "awaiting_approval"}


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (OSError, ValueError):
        return False


def _file_ids_of_run(run: dict) -> set[str]:
    ids = set()
    for item in [run.get("result") or {}, *(run.get("reports") or [])]:
        if isinstance(item, dict) and isinstance(item.get("file_id"), str):
            ids.add(item["file_id"])
    return ids


def classify(store, conversation_id: str) -> str | None:
    """None when the conversation may be deleted, otherwise the Vietnamese reason it is kept."""
    messages = store.conversation_messages(conversation_id)
    tasks = [t for t in store.all("tasks") if t.get("conversation_id") == conversation_id]
    if any(t.get("status") in ACTIVE for t in tasks):
        return "Cuộc trò chuyện đang chạy. Hãy dừng tác vụ trước khi xóa."
    if any(m.get("experiment_id") or m.get("research_mode") for m in messages) or any(
        t.get("experiment_id") for t in tasks
    ):
        return "Cuộc trò chuyện chứa bằng chứng thí nghiệm nên được giữ lại."
    return None


def _references(store, excluded: set[str]) -> set[str]:
    """File ids still used by any conversation, run or experiment outside ``excluded``."""
    used: set[str] = set()
    for message in store.all("messages"):
        if message.get("conversation_id") in excluded:
            continue
        used.update(item.get("id") for item in message.get("attachments") or () if isinstance(item, dict))
    for selection in store.all("conversation_files"):
        if selection["id"] in excluded:
            continue
        used.update(selection.get("owned_ids") or [])
        used.update(selection.get("selected_ids") or [])
    for task in store.all("tasks"):
        if task.get("conversation_id") in excluded and not task.get("experiment_id"):
            continue
        used.update(_file_ids_of_run(task))
        used.update(task.get("attachment_ids") or [])
    return used


async def delete(store, config, runtime, ids: list[str]) -> dict:
    deleted, kept = [], []
    allowed = []
    for conversation_id in dict.fromkeys(ids):
        if not store.get("conversations", conversation_id):
            kept.append({"id": conversation_id, "reason": "Không tìm thấy cuộc trò chuyện."})
            continue
        reason = classify(store, conversation_id)
        if reason:
            kept.append({"id": conversation_id, "reason": reason})
        else:
            allowed.append(conversation_id)
    if not allowed:
        return {"deleted": deleted, "kept": kept, "files_removed": 0}

    targets = set(allowed)
    still_used = _references(store, targets)
    files_removed = 0
    roots = (Path(config.uploads), Path(config.workspace))
    for conversation_id in allowed:
        # Close the conversation's ACP session first so no process holds its folder.
        try:
            await runtime.retire_skill_session(conversation_id)
        except Exception:  # noqa: BLE001 - a failed close must not keep stale records alive
            pass
        messages = store.conversation_messages(conversation_id)
        tasks = [t for t in store.all("tasks") if t.get("conversation_id") == conversation_id]
        candidate_files = {
            item.get("id") for m in messages for item in m.get("attachments") or () if isinstance(item, dict)
        }
        selection = store.get("conversation_files", conversation_id) or {}
        candidate_files.update(selection.get("owned_ids") or [])
        for task in tasks:
            candidate_files.update(_file_ids_of_run(task))
        candidate_files.update(
            f["id"] for f in store.all("files") if f.get("conversation_id") == conversation_id
        )
        for file_id in candidate_files - still_used - {None}:
            record = store.get("files", file_id)
            if not record:
                continue
            owner = record.get("conversation_id")
            if owner not in (None, conversation_id):
                continue
            path = Path(record.get("path") or "")
            if record.get("path") and any(_inside(path, root) for root in roots):
                path.unlink(missing_ok=True)
                store.delete("files", file_id)
                files_removed += 1
            elif owner == conversation_id:
                # A record pointing outside the app folders: forget it, never delete the user's file.
                store.delete("files", file_id)
        run_ids = [t["id"] for t in tasks]
        store.delete_events(run_ids)
        for approval in store.all("approvals"):
            if approval.get("run_id") in run_ids:
                store.delete("approvals", approval["id"])
        for task in tasks:
            store.delete("tasks", task["id"])
        for message in messages:
            store.delete("messages", message["id"])
        store.delete("conversation_files", conversation_id)
        store.delete("conversations", conversation_id)
        session_dir = Path(config.workspace) / "acp" / conversation_id
        if _inside(session_dir, Path(config.workspace)) and session_dir.is_dir():
            shutil.rmtree(session_dir, ignore_errors=True)
        deleted.append(conversation_id)
    return {"deleted": deleted, "kept": kept, "files_removed": files_removed}
