export interface BackendHealth {
  status: string;
  version?: string;
  research_protocol?: string;
  research_contract?: number;
  backend_build_id?: string;
  mcp_server_sha256?: string;
  research_entry_points?: Record<string, string>;
}

export const compatibleBackend = (health?: BackendHealth) =>
  health?.status === 'ready' &&
  health.research_protocol === 'autonomous-v4' &&
  health.research_contract === 1 &&
  /^(source-)?sha256:[a-f0-9]{64}$/.test(health.backend_build_id ?? '');

export const incompatibleMessage = 'Desktop và Backend không tương thích. Hãy cập nhật hoặc kết nối lại AgentScope.';
