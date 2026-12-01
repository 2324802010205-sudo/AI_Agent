import { CheckSquare, MessageSquare, MoreHorizontal, Square, Trash2, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import type { Conversation } from '../types';

type Pending =
  | { kind: 'one'; id: string; title: string }
  | { kind: 'selected'; ids: string[] }
  | { kind: 'all' };

/**
 * Sidebar conversation list with a per-item menu, multi-select and delete-all.
 *
 * Deleting is always confirmed. A running conversation cannot be selected for deletion here, and the
 * backend keeps research conversations (experiment evidence) and reports why.
 */
export default function ConversationList({
  conversations,
  activeId,
  busyIds,
  onOpen,
  onDelete,
}: {
  conversations: Conversation[];
  activeId?: string;
  /** Conversations with a running task; they cannot be deleted. */
  busyIds: Set<string>;
  onOpen: (id: string) => void;
  onDelete: (selection: { ids: string[] } | { all: true }) => Promise<void>;
}) {
  const [menuFor, setMenuFor] = useState('');
  const [selecting, setSelecting] = useState(false);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [pending, setPending] = useState<Pending>();
  const [working, setWorking] = useState(false);
  const menu = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!menuFor) return;
    const close = (event: MouseEvent) => {
      if (!menu.current?.contains(event.target as Node)) setMenuFor('');
    };
    const escape = (event: KeyboardEvent) => event.key === 'Escape' && setMenuFor('');
    document.addEventListener('mousedown', close);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('mousedown', close);
      document.removeEventListener('keydown', escape);
    };
  }, [menuFor]);

  // Drop selections of conversations that no longer exist.
  useEffect(() => {
    setSelected((old) => new Set([...old].filter((id) => conversations.some((c) => c.id === id))));
  }, [conversations]);

  const toggle = (id: string) =>
    setSelected((old) => {
      const next = new Set(old);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const confirm = async () => {
    if (!pending) return;
    setWorking(true);
    try {
      await onDelete(
        pending.kind === 'one'
          ? { ids: [pending.id] }
          : pending.kind === 'selected'
            ? { ids: pending.ids }
            : { all: true },
      );
      setSelected(new Set());
      setSelecting(false);
    } finally {
      setWorking(false);
      setPending(undefined);
    }
  };

  const question =
    pending?.kind === 'one'
      ? `Xóa cuộc trò chuyện “${pending.title}”?`
      : pending?.kind === 'selected'
        ? `Xóa ${pending.ids.length} cuộc trò chuyện đã chọn?`
        : 'Xóa toàn bộ lịch sử trò chuyện?';

  return (
    <>
      {conversations.length > 0 && (
        <div className="recent-tools" aria-label="Thao tác lịch sử trò chuyện">
          {selecting ? (
            <>
              <button
                className="recent-tool danger"
                disabled={!selected.size}
                onClick={() => setPending({ kind: 'selected', ids: [...selected] })}
              >
                <Trash2 size={12} aria-hidden="true" /> Xóa đã chọn ({selected.size})
              </button>
              <button
                className="recent-tool"
                onClick={() => {
                  setSelecting(false);
                  setSelected(new Set());
                }}
              >
                <X size={12} aria-hidden="true" /> Xong
              </button>
            </>
          ) : (
            <>
              <button className="recent-tool" onClick={() => setSelecting(true)}>
                <CheckSquare size={12} aria-hidden="true" /> Chọn nhiều
              </button>
              <button className="recent-tool danger" onClick={() => setPending({ kind: 'all' })}>
                <Trash2 size={12} aria-hidden="true" /> Xóa tất cả
              </button>
            </>
          )}
        </div>
      )}
      <div className="recent-chats">
        {conversations.map((c) => {
          const busy = busyIds.has(c.id);
          const checked = selected.has(c.id);
          return (
            <div
              key={c.id}
              ref={menuFor === c.id ? menu : undefined}
              className={`recent-row ${activeId === c.id ? 'selected' : ''} ${menuFor === c.id ? 'menu-open' : ''}`}
            >
              <button
                className={activeId === c.id ? 'selected' : ''}
                aria-current={activeId === c.id ? 'page' : undefined}
                title={busy && selecting ? 'Đang chạy — không thể xóa' : c.title}
                disabled={selecting && busy}
                onClick={() => (selecting ? toggle(c.id) : onOpen(c.id))}
                aria-pressed={selecting ? checked : undefined}
              >
                {selecting ? (
                  checked ? (
                    <CheckSquare size={13} aria-hidden="true" />
                  ) : (
                    <Square size={13} aria-hidden="true" />
                  )
                ) : (
                  <MessageSquare size={13} aria-hidden="true" />
                )}
                <span>{c.title}</span>
              </button>
              {!selecting && (
                <div className="recent-menu">
                  <button
                    className="recent-menu-trigger"
                    aria-label={`Tùy chọn cho ${c.title}`}
                    aria-haspopup="menu"
                    aria-expanded={menuFor === c.id}
                    onClick={() => setMenuFor((old) => (old === c.id ? '' : c.id))}
                  >
                    <MoreHorizontal size={14} />
                  </button>
                </div>
              )}
              {!selecting && menuFor === c.id && (
                <div className="recent-menu-list" role="menu">
                  <button
                    role="menuitem"
                    className="danger"
                    disabled={busy}
                    title={
                      busy ? 'Cuộc trò chuyện đang chạy. Hãy dừng tác vụ trước khi xóa.' : undefined
                    }
                    onClick={() => {
                      setMenuFor('');
                      setPending({ kind: 'one', id: c.id, title: c.title });
                    }}
                  >
                    <Trash2 size={13} aria-hidden="true" /> Xóa cuộc trò chuyện
                  </button>
                </div>
              )}
            </div>
          );
        })}
        {!conversations.length && <p>Chưa có cuộc trò chuyện</p>}
      </div>
      {pending && (
        <div className="modal-backdrop" onClick={() => !working && setPending(undefined)}>
          <section
            role="alertdialog"
            aria-modal="true"
            aria-label={question}
            className="modal confirm-delete"
            onClick={(event) => event.stopPropagation()}
          >
            <h2>{question}</h2>
            <p>
              Tin nhắn, lượt chạy và tệp tạm chỉ thuộc cuộc trò chuyện này sẽ bị xóa vĩnh viễn.
              Workbook gốc trên máy, Skill đã cài và bằng chứng thí nghiệm không bị ảnh hưởng; cuộc
              trò chuyện đang chạy hoặc chứa thí nghiệm sẽ được giữ lại.
            </p>
            <div className="confirm-actions">
              <button disabled={working} onClick={() => setPending(undefined)}>
                Hủy
              </button>
              <button className="danger" disabled={working} onClick={() => void confirm()}>
                <Trash2 size={13} aria-hidden="true" /> {working ? 'Đang xóa…' : 'Xóa'}
              </button>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
