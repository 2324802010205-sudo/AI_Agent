import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import App from '../../App';
import { api } from '../../api';
import type { Skill } from '../../types';

vi.mock('../../api', () => ({
  configureConnection: vi.fn(),
  api: {
    health: vi.fn(async () => ({ status: 'ready', research_protocol: 'autonomous-v4', research_contract: 1, backend_build_id: 'sha256:' + 'a'.repeat(64) })),
    conversations: vi.fn(),
    createConversation: vi.fn(),
    runs: vi.fn(),
    skills: vi.fn(),
    skill: vi.fn(),
    skillRuntimeSummary: vi.fn(() => Promise.reject(new Error('offline'))),
    settings: vi.fn(),
    audit: vi.fn(),
    subscribe: vi.fn(() => () => {}),
    messages: vi.fn(),
    attachments: vi.fn(),
    events: vi.fn(),
    send: vi.fn(),
    researchReadiness: vi.fn(() => Promise.reject(new Error('offline'))),
    researchPolicy: vi.fn(() => Promise.reject(new Error('offline'))),
    experiments: vi.fn(() => Promise.resolve([])),
  },
}));

const S13 = '50f11065-0000-4000-8000-000000000000';
const OTHER = (n: number) => `0000000${n}-0000-4000-8000-000000000000`;
const hash = (n: number) => String(n).padStart(2, '0').repeat(32);

function skill(id: string, name: string, over: Partial<Skill> = {}): Skill {
  return {
    id,
    name,
    description: name,
    status: 'enabled',
    state: 'enabled',
    eligible: true,
    toggleable: true,
    package_sha256: hash(1),
    created_at: '2026-11-30T00:00:00Z',
    files: ['SKILL.md'],
    hashes: { 'SKILL.md': hash(2) },
    capabilities: [],
    findings: [],
    security: {
      assessment: 'no_significant_findings',
      scanned_at: '2026-11-30T00:00:00Z',
      executable_files: [],
      references: [],
      requested_tools: [],
      findings: [],
    },
    ...over,
  } as Skill;
}

const flagged = (id: string, name: string) =>
  skill(id, name, {
    status: 'quarantine',
    state: 'quarantined',
    eligible: true,
    security: {
      assessment: 'high_risk_behavior',
      scanned_at: '2026-11-30T00:00:00Z',
      executable_files: [],
      references: [],
      requested_tools: [],
      findings: [],
    },
  } as Partial<Skill>);

let library: Skill[];
const conversation = (id: string, title: string) => ({ id, title, created_at: '2026-11-30T00:00:00Z' });

beforeEach(() => {
  library = [flagged(S13, 's13-capped-revenue-accounting'), skill(OTHER(2), 'other-enabled'), skill(OTHER(3), 'third-enabled')];
  vi.mocked(api.conversations).mockResolvedValue([conversation('c1', 'Cuộc A'), conversation('c2', 'Cuộc B')]);
  vi.mocked(api.runs).mockResolvedValue([]);
  vi.mocked(api.audit).mockResolvedValue([]);
  vi.mocked(api.messages).mockResolvedValue([]);
  vi.mocked(api.events).mockResolvedValue([]);
  vi.mocked(api.attachments).mockResolvedValue({ files: [], selected_ids: [] });
  vi.mocked(api.settings).mockResolvedValue({
    provider: 'antigravity', model: '', has_key: true, mode: 'real', workspace: 'w', network_approval: true,
  });
  vi.mocked(api.skills).mockImplementation(async () => library);
  vi.mocked(api.skill).mockImplementation(async (id, action) => {
    library = library.map((item) =>
      item.id === id ? { ...item, status: action === 'enable' ? 'enabled' : 'disabled', state: action === 'enable' ? 'enabled' : 'disabled', eligible: action === 'enable' } : item,
    );
    return library.find((item) => item.id === id)!;
  });
});
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const count = () => screen.getByRole('button', { name: /^Skill · \d+ đã chọn$/ });
const chips = () => screen.queryByRole('group', { name: 'Skill đã chọn cho yêu cầu' });
const openPicker = () => {
  if (!screen.queryByRole('dialog', { name: 'Quản lý Skill' })) fireEvent.click(count());
  return within(screen.getByRole('dialog', { name: 'Quản lý Skill' }));
};

it('selects s13 with one click: one chip, count 0 to 1, removable, and the switch follows', async () => {
  render(<App />);
  await waitFor(() => expect(count()).toHaveTextContent('Skill · 0 đã chọn'));
  expect(chips()).toBeNull();

  const picker = openPicker();
  // A library-enabled Skill that was never selected must read as NOT selected.
  const toggle = picker.getByRole('switch', { name: /^Chọn Skill s13-capped-revenue-accounting/ });
  expect(toggle).toHaveAttribute('aria-checked', 'false');
  fireEvent.click(toggle);

  expect(count()).toHaveTextContent('Skill · 1 đã chọn');
  const group = within(chips()!);
  expect(group.getAllByRole('button')).toHaveLength(1);
  expect(group.getByRole('button', { name: /^Bỏ chọn s13-capped-revenue-accounting/ })).toHaveTextContent(
    's13-capped-revenue-accounting',
  );
  expect(openPicker().getByRole('switch', { name: /^Bỏ chọn Skill s13-capped-revenue-accounting/ })).toHaveAttribute('aria-checked', 'true');
  // No library change happened: the picker never toggles library availability.
  expect(api.skill).not.toHaveBeenCalled();
  expect(library.find((item) => item.id === S13)!.eligible).toBe(true);

  // Removing the chip returns to zero and the toggle follows.
  fireEvent.click(group.getByRole('button', { name: /^Bỏ chọn s13-capped-revenue-accounting/ }));
  expect(count()).toHaveTextContent('Skill · 0 đã chọn');
  expect(chips()).toBeNull();
  expect(openPicker().getByRole('switch', { name: /^Chọn Skill s13-capped-revenue-accounting/ })).toHaveAttribute('aria-checked', 'false');

  // Toggling the switch OFF removes the chip as well.
  fireEvent.click(openPicker().getByRole('switch', { name: /^Chọn Skill s13-capped-revenue-accounting/ }));
  expect(count()).toHaveTextContent('Skill · 1 đã chọn');
  fireEvent.click(openPicker().getByRole('switch', { name: /^Bỏ chọn Skill s13-capped-revenue-accounting/ }));
  expect(count()).toHaveTextContent('Skill · 0 đã chọn');
  expect(chips()).toBeNull();
});

it('enables and selects a library-disabled Skill with one explicit click', async () => {
  library = [skill(OTHER(4), 'switched-off', { status: 'disabled', state: 'disabled', eligible: false })];
  render(<App />);
  await waitFor(() => expect(count()).toHaveTextContent('Skill · 0 đã chọn'));
  expect(openPicker().getByText('Đang tắt trong thư viện · gạt công tắc để bật và chọn cho yêu cầu này')).toBeVisible();
  fireEvent.click(openPicker().getByRole('switch', { name: /^Chọn Skill switched-off/ }));
  await waitFor(() => expect(count()).toHaveTextContent('Skill · 1 đã chọn'));
  expect(api.skill).toHaveBeenCalledExactlyOnceWith(OTHER(4), 'enable');
  expect(within(chips()!).getAllByRole('button')).toHaveLength(1);
});

it('never selects other enabled Skills silently and sends only the selected ID', async () => {
  vi.mocked(api.createConversation).mockResolvedValue(conversation('c9', 'new'));
  vi.mocked(api.send).mockResolvedValue({
    message: { id: 'm1', role: 'user', content: 'x', created_at: '' },
    run: { id: 'r1', conversation_id: 'c9', title: 'x', status: 'pending', mode: 'real', provider: 'antigravity', model: 'm', created_at: '', updated_at: '' },
  } as never);
  render(<App />);
  await waitFor(() => expect(count()).toHaveTextContent('Skill · 0 đã chọn'));
  // Three Skills are enabled in the library; none is selected.
  expect(openPicker().getAllByRole('switch').map((item) => item.getAttribute('aria-checked'))).toEqual(['false', 'false', 'false']);
  fireEvent.click(openPicker().getByRole('switch', { name: /^Chọn Skill s13-capped-revenue-accounting/ }));
  fireEvent.change(screen.getByLabelText('Tin nhắn cho AI Assistant'), { target: { value: 'Phân tích' } });
  await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Gửi tin nhắn' })));
  await waitFor(() => expect(api.send).toHaveBeenCalledTimes(1));
  const [, , , , ids] = vi.mocked(api.send).mock.calls[0];
  expect(ids).toEqual([S13]);
});

it('sends an explicit empty selection, not the library, when nothing is selected', async () => {
  vi.mocked(api.createConversation).mockResolvedValue(conversation('c9', 'new'));
  vi.mocked(api.send).mockResolvedValue({
    message: { id: 'm1', role: 'user', content: 'x', created_at: '' },
    run: { id: 'r1', conversation_id: 'c9', title: 'x', status: 'pending', mode: 'real', provider: 'antigravity', model: 'm', created_at: '', updated_at: '' },
  } as never);
  render(<App />);
  await waitFor(() => expect(count()).toHaveTextContent('Skill · 0 đã chọn'));
  fireEvent.change(screen.getByLabelText('Tin nhắn cho AI Assistant'), { target: { value: 'Chào' } });
  await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Gửi tin nhắn' })));
  await waitFor(() => expect(api.send).toHaveBeenCalledTimes(1));
  const call = vi.mocked(api.send).mock.calls[0];
  expect(call[4] ?? []).toEqual([]);
});

it('shows the backend error and keeps the chip when a selected Skill cannot be resolved', async () => {
  vi.mocked(api.createConversation).mockResolvedValue(conversation('c9', 'new'));
  vi.mocked(api.send).mockRejectedValue(new Error('Không tìm thấy Skill đã chọn (50f11065).'));
  render(<App />);
  await waitFor(() => expect(count()).toHaveTextContent('Skill · 0 đã chọn'));
  fireEvent.click(openPicker().getByRole('switch', { name: /^Chọn Skill s13-capped-revenue-accounting/ }));
  fireEvent.change(screen.getByLabelText('Tin nhắn cho AI Assistant'), { target: { value: 'Phân tích' } });
  await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Gửi tin nhắn' })));
  expect(await screen.findByText('Không tìm thấy Skill đã chọn (50f11065).')).toBeVisible();
  // The intended Skill is still selected; it was not silently turned into a zero-Skill request.
  expect(count()).toHaveTextContent('Skill · 1 đã chọn');
});

it('does not leak a selection into another conversation or a new one', async () => {
  render(<App />);
  await waitFor(() => expect(count()).toHaveTextContent('Skill · 0 đã chọn'));
  fireEvent.click(await screen.findByRole('button', { name: /^Cuộc A/ }));
  await waitFor(() => expect(api.messages).toHaveBeenCalledWith('c1'));
  fireEvent.click(openPicker().getByRole('switch', { name: /^Chọn Skill s13-capped-revenue-accounting/ }));
  expect(count()).toHaveTextContent('Skill · 1 đã chọn');

  fireEvent.click(screen.getByRole('button', { name: /^Cuộc B/ }));
  await waitFor(() => expect(api.messages).toHaveBeenCalledWith('c2'));
  expect(count()).toHaveTextContent('Skill · 0 đã chọn');
  expect(chips()).toBeNull();

  fireEvent.click(screen.getAllByRole('button', { name: /Cuộc trò chuyện mới/ })[0]);
  expect(count()).toHaveTextContent('Skill · 0 đã chọn');
  expect(chips()).toBeNull();
});
