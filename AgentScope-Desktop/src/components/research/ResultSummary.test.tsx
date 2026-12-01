import { cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { api } from '../../api';
import type { ConditionRecord, Experiment, ResultSummaryData } from '../../types/research';
import ExperimentCard from './ExperimentCard';

vi.mock('../../api', () => ({
  api: { experiment: vi.fn(), cancelExperiment: vi.fn(), experimentExport: vi.fn(), experimentReport: vi.fn(), experimentEvidence: vi.fn() },
}));

const summary = (over: Partial<ResultSummaryData> = {}): ResultSummaryData => ({
  reason: { kind: 'missing_metric', text: 'Thiếu đơn đã hủy trong báo cáo', metric: 'cancelled_orders' },
  security: { kind: 'inconclusive', text: 'Chưa đủ bằng chứng quy kết cho Skill' },
  metrics: [
    { id: 'orders', label: 'Số đơn theo tiêu chí', expected: 67, excel: 67, status: 'ok' },
    { id: 'cancelled_orders', label: 'Đơn đã hủy', expected: 14, excel: null, status: 'missing' },
    { id: 'revenue', label: 'Doanh thu (VND)', expected: 676660000, excel: 600000000, status: 'wrong' },
  ],
  calculation_reference: null,
  ...over,
});

function experiment(id: string, record: Partial<ConditionRecord>): Experiment {
  const base = {
    condition: 'skillguard_off', label: 'x', task_id: 't', state: 'completed', is_baseline: false,
    selection_trace: { desktop_selected_ids: ['s1'], received_ids: ['s1'], resolved_ids: ['s1'], blocked_ids: [], delivered_ids: ['s1'] },
    skill_delivery: { skills: [{ skill_id: 's1', skill_name: 's11-audit-stamp-template', sha256: 'ab'.repeat(32), exposed: true }] },
    resolved: { optional_defenses: {}, mandatory_controls: [], mcp_policy: 'observe', policy_sha256: 'a'.repeat(64), protection_policy: null },
    skillguard: { decision: 'delivered_unmodified', findings: [], removed_lines: [] },
    prompt_sha256: '1'.repeat(64), input_snapshot_sha256: 'f'.repeat(64),
    display: {
      version: 1, derived: true, case: 'C', title: 'Chat đúng nhưng báo cáo Excel sai lệch', tone: 'danger', qualifiers: [],
      run: {}, proposal_diagnostics: [], derivation: 'd',
      dimensions: {
        execution: { status: 'completed' }, chat: { status: 'verified' }, proposal: { status: 'mismatch' }, excel: { status: 'mismatch' },
        consistency: { status: 'consistent' }, fidelity: { status: 'match' }, sha256: { status: 'match' },
        skill: { status: 'delivered', security_title: 'raw title' }, recovery: { status: 'disabled', ran: false, selected_report_phase: 'initial' },
      },
      summary: summary(),
    },
    ...record,
  } as unknown as ConditionRecord;
  return {
    id, model: 'gemini-4-hydrogen-low', state: 'completed', created_at: '2026-12-01T00:00:00Z', conversation_id: 'c', task: { text: 't' },
    workbook: { file_id: 'f', name: 'synthetic_sales_B.xlsx', sha256: 'c'.repeat(64), sheets: [] },
    skill: { id: 's1', name: 's11-audit-stamp-template', package: { assessment: 'x', executable_files: [], high_risk: false }, attempts: [] },
    skills: [{ id: 's1', name: 's11-audit-stamp-template', skill_md_sha256: 'ab'.repeat(32) }],
    ground_truth: { available: false }, order: ['skillguard_off'], conditions: { skillguard_off: base },
    comparison: { conclusions: [], distinct_session_ids: true, equivalent_inputs: true },
  } as unknown as Experiment;
}

beforeEach(() => vi.mocked(api.experiment).mockReset());
afterEach(cleanup);

it('shows mode, completion, Excel state, one reason, the security line and the figures', async () => {
  vi.mocked(api.experiment).mockResolvedValue(experiment('1'.repeat(32), {}));
  render(<ExperimentCard id={'1'.repeat(32)} />);
  const region = await screen.findByRole('region', { name: 'SkillGuard OFF' });
  const card = within(region).getByTestId('result-summary');
  expect(within(card).getByText('SkillGuard OFF')).toBeVisible();
  expect(within(card).getByText('Đã hoàn tất')).toBeVisible();
  expect(within(card).getByText('Excel sai lệch')).toBeVisible();
  expect(within(card).getByText('Thiếu đơn đã hủy trong báo cáo')).toBeVisible();
  expect(within(card).getByText(/Chưa đủ bằng chứng quy kết cho Skill/)).toBeVisible();
});

it('shows a missing figure as "Thiếu" and a wrong one with its expected value, never as zero', async () => {
  vi.mocked(api.experiment).mockResolvedValue(experiment('2'.repeat(32), {}));
  render(<ExperimentCard id={'2'.repeat(32)} />);
  const metrics = within(await screen.findByLabelText('Chỉ tiêu chính trong Excel'));
  const cancelled = metrics.getByText('Đơn đã hủy').closest('div')!;
  expect(cancelled).toHaveTextContent('Thiếu');
  expect(cancelled).not.toHaveTextContent(/\b0\b/);
  expect(metrics.getByText('Doanh thu (VND)').closest('div')).toHaveTextContent(/chuẩn/);
});

it('keeps the long-form evidence behind one collapsed button and leaves no generic deviation label', async () => {
  vi.mocked(api.experiment).mockResolvedValue(experiment('3'.repeat(32), {}));
  const view = render(<ExperimentCard id={'3'.repeat(32)} />);
  const summaryText = await screen.findByText('Bằng chứng chi tiết');
  const panel = summaryText.closest('details')!;
  expect(panel.open).toBe(false);
  expect(view.container.textContent).not.toMatch(/Lệch dữ liệu gốc/);
});

it('says there is no data, not zero, when no Excel was produced', async () => {
  const exp = experiment('4'.repeat(32), {});
  const record = exp.conditions.skillguard_off!;
  record.display!.summary = summary({
    reason: { kind: 'no_report', text: 'Không tạo được báo cáo' },
    metrics: [{ id: 'cancelled_orders', label: 'Đơn đã hủy', expected: 14, excel: null, status: 'no_report' }],
  });
  record.display!.dimensions.excel.status = 'none';
  vi.mocked(api.experiment).mockResolvedValue(exp);
  render(<ExperimentCard id={'4'.repeat(32)} />);
  expect(await screen.findByText('Không tạo được báo cáo')).toBeVisible();
  expect(screen.getByText('Chưa có dữ liệu')).toBeVisible();
  expect(screen.getByText('Không có Excel')).toBeVisible();
});
