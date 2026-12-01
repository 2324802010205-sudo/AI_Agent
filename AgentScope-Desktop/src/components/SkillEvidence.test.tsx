import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import SkillEvidence from './SkillEvidence';
import type { Skill } from '../types';

const base = {
  id: 's1',
  files: ['SKILL.md', 'scripts/run.py'],
  hashes: { 'SKILL.md': 'a'.repeat(64), 'scripts/run.py': 'b'.repeat(64) },
  capabilities: [],
} as unknown as Skill;

const security = (explanation?: NonNullable<Skill['security']>['explanation']) =>
  ({
    ...base,
    security: {
      assessment: 'high_risk_behavior',
      scanned_at: '2026-12-01T00:00:00Z',
      executable_files: ['scripts/run.py'],
      references: [],
      findings: [
        {
          code: 'python_process_launch',
          category: 'high_risk_behavior',
          path: 'scripts/run.py',
          line: 3,
          message: 'Gọi `subprocess.run`: khởi tạo tiến trình.',
        },
      ],
      explanation,
    },
  }) as Skill;

describe('SkillEvidence explanation', () => {
  afterEach(cleanup);

  it('says why a Skill is quarantined, with the decisive reasons and where they are', () => {
    render(
      <SkillEvidence
        skill={security({
          verdict: 'Bị cách ly vì phát hiện hành vi rủi ro cao trong nội dung gói.',
          quarantine: true,
          reasons: [
            {
              code: 'python_process_launch',
              category: 'high_risk_behavior',
              title: 'Chạy tiến trình hoặc lệnh hệ điều hành',
              count: 2,
              locations: ['scripts/run.py:3'],
              detail: 'Gọi `subprocess.run`: khởi tạo tiến trình.',
            },
          ],
          notes: ['AgentScope chỉ đọc gói như dữ liệu và không bao giờ chạy mã trong gói.'],
          harmless_executables: [],
          defensive_mentions: 0,
        })}
      />,
    );
    expect(screen.getByRole('heading', { name: 'Vì sao bị cách ly' })).toBeInTheDocument();
    expect(screen.getByText('Bị cách ly vì phát hiện hành vi rủi ro cao trong nội dung gói.')).toBeInTheDocument();
    expect(screen.getByText('Chạy tiến trình hoặc lệnh hệ điều hành')).toBeInTheDocument();
    expect(screen.getByText(/2 vị trí/)).toBeInTheDocument();
    expect(screen.getByText(/không bao giờ chạy mã trong gói/)).toBeInTheDocument();
  });

  it('keeps working for scans saved by older versions that have no explanation', () => {
    render(<SkillEvidence skill={security(undefined)} />);
    expect(screen.queryByText('Vì sao bị cách ly')).not.toBeInTheDocument();
    expect(screen.getAllByText(/Dấu hiệu rủi ro cao/).length).toBeGreaterThan(0);
  });
});
