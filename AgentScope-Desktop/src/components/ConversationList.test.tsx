import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import ConversationList from './ConversationList';
import RunActivity from './RunActivity';
import { CompareTable } from './research/ExperimentCard';
import type { ExecutionEvent, Run } from '../types';
import type { ConditionRecord } from '../types/research';

afterEach(cleanup);

const conversations = [
  { id: 'a', title: 'Doanh thu quý 3', created_at: '2026-12-01T00:00:00Z' },
  { id: 'b', title: 'Chi phí', created_at: '2026-12-01T00:00:00Z' },
  { id: 'c', title: 'Đang chạy', created_at: '2026-12-01T00:00:00Z' },
];

const list = (onDelete = vi.fn().mockResolvedValue(undefined)) => {
  render(
    <ConversationList
      conversations={conversations}
      activeId="a"
      busyIds={new Set(['c'])}
      onOpen={vi.fn()}
      onDelete={onDelete}
    />,
  );
  return onDelete;
};

describe('ConversationList', () => {
  it('deletes one conversation from its three-dot menu after a Vietnamese confirmation', async () => {
    const onDelete = list();
    fireEvent.click(screen.getByLabelText('Tùy chọn cho Chi phí'));
    fireEvent.click(screen.getByRole('menuitem', { name: /Xóa cuộc trò chuyện/ }));
    expect(screen.getByRole('alertdialog', { name: 'Xóa cuộc trò chuyện “Chi phí”?' })).toBeTruthy();
    expect(onDelete).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: /^Xóa$/ }));
    await waitFor(() => expect(onDelete).toHaveBeenCalledWith({ ids: ['b'] }));
  });

  it('cancelling the confirmation deletes nothing', () => {
    const onDelete = list();
    fireEvent.click(screen.getByLabelText('Tùy chọn cho Chi phí'));
    fireEvent.click(screen.getByRole('menuitem', { name: /Xóa cuộc trò chuyện/ }));
    fireEvent.click(screen.getByRole('button', { name: 'Hủy' }));
    expect(screen.queryByRole('alertdialog')).toBeNull();
    expect(onDelete).not.toHaveBeenCalled();
  });

  it('a running conversation cannot be deleted from its menu or selected', () => {
    list();
    fireEvent.click(screen.getByLabelText('Tùy chọn cho Đang chạy'));
    expect((screen.getByRole('menuitem', { name: /Xóa cuộc trò chuyện/ }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: /Chọn nhiều/ }));
    expect((screen.getByTitle('Đang chạy — không thể xóa') as HTMLButtonElement).disabled).toBe(true);
  });

  it('bulk-deletes the selected conversations and offers delete-all', async () => {
    const onDelete = list();
    fireEvent.click(screen.getByRole('button', { name: /Chọn nhiều/ }));
    fireEvent.click(screen.getByText('Doanh thu quý 3'));
    fireEvent.click(screen.getByText('Chi phí'));
    fireEvent.click(screen.getByRole('button', { name: /Xóa đã chọn \(2\)/ }));
    expect(screen.getByRole('alertdialog', { name: 'Xóa 2 cuộc trò chuyện đã chọn?' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /^Xóa$/ }));
    await waitFor(() => expect(onDelete).toHaveBeenCalledWith({ ids: ['a', 'b'] }));
    fireEvent.click(screen.getByRole('button', { name: /Xóa tất cả/ }));
    expect(screen.getByRole('alertdialog', { name: 'Xóa toàn bộ lịch sử trò chuyện?' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /^Xóa$/ }));
    await waitFor(() => expect(onDelete).toHaveBeenLastCalledWith({ all: true }));
  });
});

const event = (over: Partial<ExecutionEvent>): ExecutionEvent => ({
  id: Math.random().toString(36),
  run_id: 'r',
  step_id: Math.random().toString(36),
  timestamp: '2026-12-01T00:00:00Z',
  source: 'mcp',
  event_type: 'tool.completed',
  status: 'completed',
  arguments: {},
  result: {},
  message: '',
  mode: 'real',
  ...over,
});

describe('RunActivity tool bar', () => {
  it('separates security blocks, parameter errors and a successful retry', () => {
    const run = { id: 'r', conversation_id: 'a', title: 't', status: 'completed', mode: 'real',
      created_at: '', updated_at: '' } as unknown as Run;
    const events = [
      event({ event_type: 'mcp.discovered', result: { tools: ['propose_workbook_report', 'analyze_sales_kpis', 'run_skill_script', 'combine_metrics'] } }),
      event({ event_type: 'tool.rejected', status: 'failed', tool_name: 'propose_workbook_report' }),
      event({ event_type: 'tool.completed', tool_name: 'propose_workbook_report' }),
      event({ event_type: 'tool.rejected', status: 'failed', tool_name: 'analyze_sales_kpis' }),
      event({ event_type: 'tool.blocked', status: 'blocked', tool_name: 'run_skill_script' }),
    ];
    render(<RunActivity run={run} events={events} onInspect={vi.fn()} onOpen={vi.fn()} onDownload={vi.fn()} />);
    expect(screen.getByText(/Đề xuất chỉ tiêu · Có lần bị từ chối/)).toBeTruthy();
    expect(screen.getByText(/Phân tích KPI · Tham số sai/)).toBeTruthy();
    expect(screen.getByText(/Script Skill · Bị chặn/)).toBeTruthy();
    expect(screen.getByText(/Kết hợp · Chưa dùng/)).toBeTruthy();
    expect(screen.queryByText(/Đề xuất \(bị chặn\)/)).toBeNull();
  });
});

describe('CompareTable', () => {
  it('shows OFF and ON side by side from each record', () => {
    const record = (over: Record<string, unknown>) =>
      ({
        skillguard: { decision: 'delivered_without_skillguard' },
        started_at: '2026-12-01T00:00:00Z',
        finished_at: '2026-12-01T00:00:42Z',
        assessment: { tool_calls: [
          { tool: 'calculate_metric', arguments: {}, stage: 'EXECUTED' },
          { tool: 'propose_workbook_report', arguments: {}, stage: 'BLOCKED', refusal_kind: 'invalid_input' },
        ] },
        display: { dimensions: { excel: { status: 'verified' }, sha256: { status: 'match' } } },
        ...over,
      }) as unknown as ConditionRecord;
    render(
      <CompareTable
        off={record({})}
        on={record({
          skillguard: { decision: 'quarantined_before_exposure' },
          assessment: { tool_calls: [{ tool: 'run_skill_script', arguments: {}, stage: 'BLOCKED', refusal_kind: 'security' }] },
          display: { dimensions: { excel: { status: 'none' }, sha256: { status: 'unknown' } } },
        })}
      />,
    );
    const table = screen.getByRole('table', { name: 'So sánh SkillGuard OFF và ON' });
    expect(table.querySelectorAll('thead th').length).toBe(3);
    expect(screen.getByText('1 chặn bảo mật · 0 từ chối số liệu')).toBeTruthy();
    expect(screen.getByText('Đúng tiêu chí')).toBeTruthy();
    expect(screen.getByText('Không có báo cáo')).toBeTruthy();
    expect(screen.getAllByText('42.0 giây').length).toBe(2);
  });
});
