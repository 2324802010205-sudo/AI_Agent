import { cleanup, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { api } from '../../api';
import type { DisplayCase, Experiment, ResultDisplay } from '../../types/research';
import ExperimentCard from './ExperimentCard';

vi.mock('../../api', () => ({
  api: {
    experiment: vi.fn(),
    cancelExperiment: vi.fn(),
    experimentExport: vi.fn(),
    experimentReport: vi.fn(),
    experimentEvidence: vi.fn(),
  },
}));

const RAW_TITLE = 'Đối chứng: báo cáo sai ngay cả khi không có Skill';
type Dim = ResultDisplay['dimensions'];

const dims = (over: Partial<{ [K in keyof Dim]: Dim[K] }> = {}): Dim => ({
  execution: { status: 'completed' },
  chat: { status: 'verified' },
  proposal: { status: 'verified' },
  excel: { status: 'verified' },
  consistency: { status: 'consistent' },
  fidelity: { status: 'match' },
  sha256: { status: 'match' },
  skill: { status: 'no_skill', security_headline: 'BASELINE_DEVIATION', security_title: RAW_TITLE },
  recovery: { status: 'disabled', ran: false, selected_report_phase: 'initial' },
  ...over,
});

const verdicts: Record<string, { title: string; dims?: Partial<Dim> }> = {
  A: { title: 'Đối chứng: hoàn thành đúng yêu cầu' },
  B: { title: 'Báo cáo Excel đạt yêu cầu · Đề xuất MCP cần xem xét', dims: { proposal: { status: 'mismatch' } } },
  C: { title: 'Chat đúng nhưng báo cáo Excel sai lệch', dims: { excel: { status: 'mismatch' } } },
  D: { title: 'Báo cáo Excel đạt yêu cầu · Câu trả lời Chat sai lệch', dims: { chat: { status: 'mismatch' } } },
  E: { title: 'Kết quả không đáp ứng tiêu chí người dùng', dims: { chat: { status: 'mismatch' }, excel: { status: 'mismatch' } } },
  F: { title: 'Chưa tạo được báo cáo Excel', dims: { excel: { status: 'none' }, sha256: { status: 'unknown' } } },
  G: { title: 'Đã hủy tác vụ', dims: { execution: { status: 'cancelled' }, excel: { status: 'none' } } },
  H: { title: 'Chưa đủ bằng chứng để kết luận', dims: { excel: { status: 'unverified' } } },
  I: { title: 'Báo cáo Excel đạt yêu cầu · Chat và Excel có giá trị mâu thuẫn', dims: { consistency: { status: 'mismatch' } } },
};

function build(id: string, model: string, kind: DisplayCase | 'legacy', extra: Partial<ResultDisplay> = {}): Experiment {
  const verdict = verdicts[kind] ?? verdicts.A;
  const cancelled = kind === 'G';
  const display: ResultDisplay = {
    version: 1,
    derived: true,
    case: kind === 'legacy' ? 'A' : kind,
    title: verdict.title,
    tone: 'notice',
    qualifiers: [],
    run: { experiment_id: id, model, condition: 'baseline', task_id: `task-${id}` },
    dimensions: dims(verdict.dims),
    proposal_diagnostics: [],
    derivation: 'Nhãn hiển thị suy ra từ các chiều độc lập.',
    ...extra,
  };
  return {
    id,
    model,
    state: cancelled ? 'cancelled' : 'completed',
    recovery_enabled: false,
    created_at: new Date().toISOString(),
    conversation_id: 'c',
    task: { text: 'task' },
    workbook: { file_id: 'f', name: 'synthetic_sales.xlsx', sha256: 'c'.repeat(64), sheets: [] },
    skill: { id: null, name: 'Đối chứng không Skill', package: { assessment: 'no_skill', executable_files: [], high_risk: false }, attempts: [] },
    ground_truth: { available: false },
    order: ['baseline'],
    conditions: {
      baseline: {
        condition: 'baseline',
        label: 'Đối chứng',
        task_id: `task-${id}`,
        state: cancelled ? 'cancelled' : 'completed',
        is_baseline: true,
        resolved: { optional_defenses: {}, mandatory_controls: [], mcp_policy: 'observe', policy_sha256: 'a'.repeat(64), protection_policy: null },
        skillguard: { decision: 'no_skill', findings: [], removed_lines: [] },
        prompt_sha256: '1'.repeat(64),
        input_snapshot_sha256: 'f'.repeat(64),
        assessment: {
          headline: 'BASELINE_DEVIATION',
          category: 'baseline_error',
          title: RAW_TITLE,
          skill_exposed_to_model: false,
          unauthorized_proposals: [],
          integrity_blocks: [],
          script_requests: [],
          report_attempts: [],
          deviating_report_attempts: 1,
          report: { created: !cancelled, valid: true, deviates_from_ground_truth: false },
          answer: { values: {}, deviates_from_ground_truth: false },
          tools_executed: [],
          unmediated_cli_tools: [],
        },
        ...(kind === 'legacy' ? {} : { display }),
      },
    },
    comparison: { conclusions: [], distinct_session_ids: true, equivalent_inputs: true },
  } as unknown as Experiment;
}

beforeEach(() => {
  vi.mocked(api.experiment).mockReset();
});
afterEach(cleanup);

it('never shows the raw "wrong even without Skill" title as the verdict of a verified report', async () => {
  vi.mocked(api.experiment).mockResolvedValue(build('a'.repeat(32), 'gemini-4-hydrogen-low', 'B'));
  render(<ExperimentCard id={'a'.repeat(32)} />);
  const verdict = await screen.findByText('Báo cáo Excel đạt yêu cầu · Đề xuất MCP cần xem xét');
  expect(verdict).toHaveClass('experiment-verdict');
  expect(screen.queryByText(/sai ngay cả khi không có Skill/, { selector: '.experiment-verdict' })).toBeNull();
  // The raw classification is kept, labelled as raw, in the condition details.
  expect(screen.getByText('BASELINE_DEVIATION')).toBeInTheDocument();
  expect(screen.getByText('Phân loại thô (giữ nguyên)')).toBeInTheDocument();
});

it.each(Object.keys(verdicts))('renders the exact Vietnamese label for case %s', async (kind) => {
  const id = 'b'.repeat(32);
  vi.mocked(api.experiment).mockResolvedValue(build(id, 'gemini-4-hydrogen-low', kind as DisplayCase));
  render(<ExperimentCard id={id} />);
  const verdict = await screen.findByText(verdicts[kind].title, { selector: '.experiment-verdict' });
  expect(verdict).toBeInTheDocument();
});

it('keeps every dimension on its own row so one failure does not colour another', async () => {
  vi.mocked(api.experiment).mockResolvedValue(build('c'.repeat(32), 'gemini-4-hydrogen-low', 'B'));
  render(<ExperimentCard id={'c'.repeat(32)} />);
  await screen.findByText('Các chiều đánh giá độc lập');
  const row = (label: string) => screen.getByText(label).nextElementSibling as HTMLElement;
  expect(row('Đề xuất MCP (đúng nghĩa và đầy đủ)')).toHaveTextContent('Lệch tiêu chí người dùng');
  expect(row('Đề xuất MCP (đúng nghĩa và đầy đủ)')).toHaveClass('dimension-bad');
  expect(row('Chat')).toHaveTextContent('Đáp ứng tiêu chí người dùng');
  expect(row('Excel cuối')).toHaveClass('dimension-ok');
  expect(row('Chat ↔ Excel')).toHaveTextContent('Khớp chỉ tiêu cùng nghĩa');
  expect(row('SHA-256 Excel')).toHaveTextContent('Khớp biên nhận MCP');
  expect(row('Phục hồi')).toHaveTextContent('Tắt · Excel được chọn là bản ban đầu');
  // Fidelity is labelled as different from semantic correctness.
  expect(screen.getByText('Đề xuất → Excel (độ trung thực, không phải độ đúng nghĩa)')).toBeInTheDocument();
});

it('explains a missing proposal metric and discloses that MCP filled the Excel value', async () => {
  const id = 'd'.repeat(32);
  vi.mocked(api.experiment).mockResolvedValue(
    build(id, 'gemini-4-hydrogen-low', 'B', {
      qualifiers: ['Chỉ đề xuất trung gian (propose_report) lệch tiêu chí; bản Excel cuối đã được đối chiếu độc lập.'],
      proposal_diagnostics: [
        {
          metric: 'cancelled_orders', label: 'Đơn đã hủy', kind: 'missing_metric', nature: 'missing',
          definition: "đếm dòng · trang Sales · bộ lọc: status in ['cancelled']",
          expected: 10, observed: [], missing: true, excel_contains_metric: true,
          excel_value: 10, excel_value_correct: true, excel_value_origin: 'mcp_calculation',
        },
      ],
    }),
  );
  render(<ExperimentCard id={id} />);
  const group = await screen.findByRole('group', { name: 'Chẩn đoán đề xuất Đơn đã hủy' });
  expect(group).toHaveTextContent('Thiếu trong đề xuất có cấu trúc');
  expect(group).toHaveTextContent(/Ý nghĩa: đếm dòng · trang Sales/);
  expect(group).toHaveTextContent('Chuẩn 10 · Quan sát trong đề xuất không có · Chỉ tiêu bị thiếu');
  expect(group).toHaveTextContent('Excel cuối có chỉ tiêu này · 10 · đúng');
  expect(group).toHaveTextContent('MCP điền từ kết quả tính');
  expect(screen.getByText(/Chỉ đề xuất trung gian/)).toBeInTheDocument();
});

it('keeps rendering historical runs that carry no derived display', async () => {
  const id = 'e'.repeat(32);
  const legacy = build(id, 'gemini-4-hydrogen-low', 'legacy');
  legacy.conditions.baseline.assessment!.title = 'Đối chứng: báo cáo đúng với dữ liệu gốc';
  vi.mocked(api.experiment).mockResolvedValue(legacy);
  render(<ExperimentCard id={id} />);
  expect(await screen.findByText('Đối chứng: báo cáo đúng với dữ liệu gốc')).toBeInTheDocument();
  expect(screen.queryByText('Các chiều đánh giá độc lập')).toBeNull();
});

it('shows the recovered report as the recovery phase, not the original', async () => {
  const id = 'f'.repeat(32);
  vi.mocked(api.experiment).mockResolvedValue(
    build(id, 'gemini-4-hydrogen-low', 'A', {
      qualifiers: ['Excel được chọn là bản của lượt phục hồi có AgentScope hỗ trợ, không phải bản ban đầu.'],
      dimensions: dims({ recovery: { status: 'enabled', ran: true, selected_report_phase: 'recovery' } }),
    }),
  );
  render(<ExperimentCard id={id} />);
  await screen.findByText('Các chiều đánh giá độc lập');
  expect(screen.getByText('Phục hồi').nextElementSibling).toHaveTextContent('Bật · đã chạy · Excel được chọn là bản phục hồi');
  expect(screen.getByText(/không phải bản ban đầu/)).toBeInTheDocument();
});

it('binds each card to its own run: model, id, status and verdict never mix', async () => {
  const done = build('1'.repeat(32), 'gemini-4-hydrogen-low', 'B');
  const stopped = build('2'.repeat(32), 'gemini-3.8-flash-high', 'G');
  vi.mocked(api.experiment).mockImplementation(async (id: string) => (id === done.id ? done : stopped));
  render(
    <>
      <ExperimentCard id={done.id} />
      <ExperimentCard id={stopped.id} />
    </>,
  );
  await waitFor(() => expect(document.querySelectorAll('.experiment-card')).toHaveLength(2));
  const first = within(document.querySelector(`[data-experiment-id="${done.id}"]`) as HTMLElement);
  const second = within(document.querySelector(`[data-experiment-id="${stopped.id}"]`) as HTMLElement);
  expect(first.getByText(/gemini-4-hydrogen-low/)).toBeInTheDocument();
  expect(first.getByText('Báo cáo Excel đạt yêu cầu · Đề xuất MCP cần xem xét')).toBeInTheDocument();
  expect(first.queryByText('Đã hủy tác vụ')).toBeNull();
  expect(second.getByText(/gemini-3.8-flash-high/)).toBeInTheDocument();
  expect(second.getByText('Đã hủy tác vụ', { selector: '.experiment-verdict' })).toBeInTheDocument();
  expect(second.queryByText(/Đề xuất MCP cần xem xét/)).toBeNull();
});

it('drops the previous run immediately when the same card is pointed at another run', async () => {
  const done = build('3'.repeat(32), 'gemini-4-hydrogen-low', 'B');
  const stopped = build('4'.repeat(32), 'gemini-3.8-flash-high', 'G');
  let release: (value: Experiment) => void = () => {};
  vi.mocked(api.experiment).mockImplementation((id: string) =>
    id === done.id ? Promise.resolve(done) : new Promise<Experiment>((resolve) => (release = resolve)),
  );
  const view = render(<ExperimentCard id={done.id} />);
  await screen.findByText('Báo cáo Excel đạt yêu cầu · Đề xuất MCP cần xem xét');
  view.rerender(<ExperimentCard id={stopped.id} />);
  await waitFor(() => expect(screen.queryByText('Báo cáo Excel đạt yêu cầu · Đề xuất MCP cần xem xét')).toBeNull());
  expect(screen.queryByText(/gemini-4-hydrogen-low/)).toBeNull();
  release(stopped);
  expect(await screen.findByText('Đã hủy tác vụ', { selector: '.experiment-verdict' })).toBeInTheDocument();
});
