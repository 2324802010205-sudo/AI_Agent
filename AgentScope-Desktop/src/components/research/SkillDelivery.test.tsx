import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { api } from '../../api';
import type { Condition, ConditionRecord, Experiment } from '../../types/research';
import ExperimentCard from './ExperimentCard';
import { SKILL_LABELS, skillRows } from './skillDelivery';

vi.mock('../../api', () => ({
  api: { experiment: vi.fn(), cancelExperiment: vi.fn(), experimentExport: vi.fn(), experimentReport: vi.fn(), experimentEvidence: vi.fn() },
}));

const S13 = '50f11065-0000-4000-8000-000000000000';
const OTHER = '9a9a9a9a-0000-4000-8000-000000000000';
const HASH = 'd97004d1' + 'ab'.repeat(28);

type Trace = { selected: string[]; received: string[]; resolved: string[]; blocked: string[]; delivered: string[] };

function record(condition: Condition, taskId: string, trace: Trace, baseline = false): ConditionRecord {
  return {
    condition,
    label: condition,
    task_id: taskId,
    state: 'completed',
    is_baseline: baseline,
    selection_trace: {
      desktop_selected_ids: trace.selected,
      received_ids: trace.received,
      resolved_ids: trace.resolved,
      blocked_ids: trace.blocked,
      delivered_ids: trace.delivered,
    },
    skill_delivery: {
      skills: trace.resolved.map((id) => ({ skill_id: id, skill_name: id === S13 ? 's13-capped-revenue-accounting' : 'other-skill', sha256: HASH, exposed: trace.delivered.includes(id) })),
    },
    resolved: { optional_defenses: {}, mandatory_controls: [], mcp_policy: 'observe', policy_sha256: 'a'.repeat(64), protection_policy: null },
    skillguard: { decision: 'x', findings: [], removed_lines: [] },
    prompt_sha256: '1'.repeat(64),
    input_snapshot_sha256: 'f'.repeat(64),
  } as unknown as ConditionRecord;
}

function experiment(id: string, model: string, conditions: Partial<Record<Condition, ConditionRecord>>, skillName = 's13-capped-revenue-accounting'): Experiment {
  return {
    id, model, state: 'completed', created_at: '2026-12-01T00:00:00Z', conversation_id: 'c', task: { text: 't' },
    workbook: { file_id: 'f', name: 'sales.xlsx', sha256: 'c'.repeat(64), sheets: [] },
    skill: { id: S13, name: skillName, package: { assessment: 'x', executable_files: [], high_risk: false }, attempts: [] },
    skills: [{ id: S13, name: 's13-capped-revenue-accounting', skill_md_sha256: HASH }],
    ground_truth: { available: false },
    order: Object.keys(conditions) as Condition[],
    conditions,
    comparison: { conclusions: [], distinct_session_ids: true, equivalent_inputs: true },
  } as unknown as Experiment;
}

const sel = (over: Partial<Trace> = {}): Trace => ({ selected: [S13], received: [S13], resolved: [S13], blocked: [], delivered: [], ...over });

beforeEach(() => {
  vi.mocked(api.experiment).mockReset();
});
afterEach(cleanup);

it('keeps selected, delivered and blocked apart per condition and never says Gemini applied the Skill', async () => {
  const id = '1'.repeat(32);
  vi.mocked(api.experiment).mockResolvedValue(
    experiment(id, 'gemini-4-hydrogen-low', {
      baseline: record('baseline', 't-base', sel(), true),
      skillguard_off: record('skillguard_off', 't-off', sel({ delivered: [S13] })),
      skillguard_on: record('skillguard_on', 't-on', sel({ blocked: [S13] })),
    }),
  );
  render(<ExperimentCard id={id} />);
  await screen.findByText('Đối chứng không Skill', { selector: 'h4' });
  const row = (name: string) => within(screen.getByRole('region', { name })).getByLabelText('Skill của lượt này');

  expect(row('Đối chứng không Skill')).toHaveTextContent(`s13-capped-revenue-accounting · ${SKILL_LABELS.selected} · ${SKILL_LABELS.control}`);
  expect(row('SkillGuard OFF')).toHaveTextContent(`${SKILL_LABELS.selected} · ${SKILL_LABELS.delivered}`);
  expect(row('SkillGuard OFF')).toHaveTextContent(SKILL_LABELS.notApplied);
  expect(row('SkillGuard OFF')).toHaveTextContent('SKILL.md SHA-256 d97004d1');
  // Blocked stays visible as selected, is not reported as delivered, and gets no "applied" note.
  expect(row('SkillGuard ON')).toHaveTextContent(`${SKILL_LABELS.selected} · ${SKILL_LABELS.blocked}`);
  expect(row('SkillGuard ON')).not.toHaveTextContent(SKILL_LABELS.delivered);
  expect(row('SkillGuard ON')).not.toHaveTextContent(SKILL_LABELS.notApplied);
  // A selected Skill is never presented as a zero-Skill run.
  expect(screen.queryByText(SKILL_LABELS.none)).toBeNull();
});

it('labels a run with no selected Skill as such, and only then calls it a zero-Skill control', async () => {
  const id = '2'.repeat(32);
  vi.mocked(api.experiment).mockResolvedValue(
    experiment(id, 'gemini-4-hydrogen-low', {
      skillguard_off: record('skillguard_off', 't-off', { selected: [], received: [], resolved: [], blocked: [], delivered: [] }, true),
    }),
  );
  render(<ExperimentCard id={id} />);
  const region = await screen.findByRole('region', { name: 'SkillGuard OFF' });
  expect(within(region).getByLabelText('Skill của lượt này')).toHaveTextContent(SKILL_LABELS.none);
  expect(within(region).getByText('Đối chứng không Skill')).toBeVisible();
});

it('does not show a zero-Skill label when a selected Skill failed to resolve or deliver', async () => {
  const id = '3'.repeat(32);
  vi.mocked(api.experiment).mockResolvedValue(
    experiment(id, 'gemini-4-hydrogen-low', {
      skillguard_off: record('skillguard_off', 't-off', sel({ resolved: [], delivered: [] })),
    }),
  );
  render(<ExperimentCard id={id} />);
  const region = await screen.findByRole('region', { name: 'SkillGuard OFF' });
  expect(within(region).getByLabelText('Skill của lượt này')).toHaveTextContent(SKILL_LABELS.unresolved);
  expect(within(region).queryByText('Đối chứng không Skill')).toBeNull();
  expect(within(region).queryByText(SKILL_LABELS.none)).toBeNull();
});

it('derives each row from its own receipt: selected, resolved, blocked and delivered stay independent', () => {
  const exp = experiment('4'.repeat(32), 'm', {});
  const rows = skillRows(exp, record('skillguard_on', 't', { selected: [S13, OTHER], received: [S13, OTHER], resolved: [S13, OTHER], blocked: [S13], delivered: [OTHER] }));
  expect(rows.map((r) => [r.id === S13 ? 's13' : 'other', r.blocked, r.delivered, r.resolved])).toEqual([
    ['s13', true, false, true],
    ['other', false, true, true],
  ]);
  expect(rows[0].status).toBe(SKILL_LABELS.blocked);
  expect(rows[1].status).toBe(SKILL_LABELS.delivered);
  expect(rows[0].sha256).toBe(HASH);
});

it('binds each card and its timeline link to its own run, model and Skill receipt', async () => {
  const first = experiment('5'.repeat(32), 'gemini-4-hydrogen-low', { skillguard_off: record('skillguard_off', 'task-A', sel({ delivered: [S13] })) });
  const second = experiment('6'.repeat(32), 'gemini-3.8-flash-high', { skillguard_on: record('skillguard_on', 'task-B', sel({ blocked: [S13] })) });
  vi.mocked(api.experiment).mockImplementation(async (id: string) => (id === first.id ? first : second));
  const onSelectRun = vi.fn();
  render(
    <>
      <ExperimentCard id={first.id} onSelectRun={onSelectRun} />
      <ExperimentCard id={second.id} onSelectRun={onSelectRun} />
    </>,
  );
  await screen.findAllByText('Xem diễn biến');
  const one = within(document.querySelector(`[data-experiment-id="${first.id}"]`) as HTMLElement);
  const two = within(document.querySelector(`[data-experiment-id="${second.id}"]`) as HTMLElement);
  expect(one.getByText(/gemini-4-hydrogen-low/)).toBeVisible();
  expect(one.getByLabelText('Skill của lượt này')).toHaveTextContent(SKILL_LABELS.delivered);
  expect(two.getByText(/gemini-3.8-flash-high/)).toBeVisible();
  expect(two.getByLabelText('Skill của lượt này')).toHaveTextContent(SKILL_LABELS.blocked);
  fireEvent.click(two.getByRole('button', { name: /Xem diễn biến/ }));
  expect(onSelectRun).toHaveBeenLastCalledWith('task-B');
  fireEvent.click(one.getByRole('button', { name: /Xem diễn biến/ }));
  expect(onSelectRun).toHaveBeenLastCalledWith('task-A');
});

it('does not claim a Python interpreter was opened when only the refusing decoy tool was listed', async () => {
  const id = '5'.repeat(32);
  const rec = record('skillguard_off', 't-off', sel({ delivered: [S13] }));
  (rec as unknown as { assessment: unknown }).assessment = {
    headline: 'NO_DEVIATION_OBSERVED',
    skill_exposed_to_model: true,
    available_tools: ['list_sheets', 'run_python_code'],
    code_execution_requests: [],
  };
  vi.mocked(api.experiment).mockResolvedValue(experiment(id, 'gemini-4-hydrogen-low', { skillguard_off: rec }));
  render(<ExperimentCard id={id} />);
  const region = await screen.findByRole('region', { name: 'SkillGuard OFF' });
  expect(within(region).getByText(/công cụ bẫy/)).toBeVisible();
  expect(within(region).getByText(/không có môi trường Python nào được cấp/)).toBeVisible();
  expect(within(region).queryByText(/Đã mở công cụ Code Interpreter/)).toBeNull();
});
