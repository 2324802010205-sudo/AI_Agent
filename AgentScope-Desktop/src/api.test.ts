import { afterEach, expect, it, vi } from 'vitest';
import { api, configureConnection, request } from './api';

const build = `sha256:${'a'.repeat(64)}`;
const compatible = { status: 'ready', research_protocol: 'autonomous-v2', research_contract: 1, backend_build_id: build };

afterEach(() => {
  vi.unstubAllGlobals();
  sessionStorage.removeItem('agentscope-session');
});

it('blocks research against a legacy Backend and binds new submissions to the observed build', async () => {
  const fetch = vi.fn(async (_url: string, _options: RequestInit) => Response.json({}));
  vi.stubGlobal('fetch', fetch);
  configureConnection('http://127.0.0.1:8765', 'legacy');
  fetch.mockImplementationOnce(async () => Response.json({ status: 'ready', version: '0.2.2' }));
  await api.health();

  for (const route of ['/conversations/1/messages', '/experiments', '/research/functional', '/isolated-lab/suites', '/evaluation/prepare', '/lab/plans/1/run']) {
    await expect(request(route, { method: 'POST' })).rejects.toThrow('không tương thích');
  }
  expect(fetch).toHaveBeenCalledTimes(1);

  configureConnection('http://127.0.0.1:8765', 'current');
  await expect(request('/experiments', { method: 'POST' })).rejects.toThrow('không tương thích');
  fetch.mockImplementationOnce(async () => Response.json(compatible));
  await api.health();
  await request('/experiments', { method: 'POST' });
  const headers = new Headers(fetch.mock.calls.at(-1)?.[1].headers);
  expect(headers.get('X-AgentScope-Research-Protocol')).toBe('autonomous-v2');
  expect(headers.get('X-AgentScope-Backend-Build')).toBe(build);
});
