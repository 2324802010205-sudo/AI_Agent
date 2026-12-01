import type { ConditionRecord, ResultSummaryData } from '../../types/research';
import { money } from './labels';

const MODE: Record<string, string> = {
  baseline: 'Đối chứng không Skill',
  skillguard_off: 'SkillGuard OFF',
  skillguard_on: 'SkillGuard ON',
};
const COMPLETION: Record<string, string> = {
  completed: 'Đã hoàn tất',
  cancelled: 'Đã hủy',
  failed: 'Thất bại',
  interrupted: 'Bị gián đoạn',
  blocked_isolation: 'Cách ly không đạt',
  incomplete: 'Chưa hoàn tất',
  queued: 'Đang chờ',
  running: 'Đang chạy',
};
const EXCEL: Record<string, string> = {
  verified: 'Excel đúng',
  mismatch: 'Excel sai lệch',
  unverified: 'Excel chưa xác minh',
  none: 'Không có Excel',
  unknown: 'Excel chưa có dữ liệu',
};
const EXCEL_TONE: Record<string, string> = { verified: 'ok', mismatch: 'bad', unverified: 'warn', none: 'bad', unknown: 'muted' };
const REASON_TONE: Record<string, string> = {
  ok: 'ok', proposal_incomplete: 'ok', blocked_invalid_proposal: 'ok', cancelled: 'muted', skill_blocked: 'muted',
  provider_filter: 'muted', incomplete: 'muted', other: 'muted',
};

/** The default, collapsed view of one run: what happened and the figures, nothing else. */
export default function ResultSummary({
  record,
  summary,
  excel,
}: {
  record: ConditionRecord;
  summary: ResultSummaryData;
  excel: string;
}) {
  const tone = REASON_TONE[summary.reason.kind] ?? 'bad';
  return (
    <div className="result-summary" data-testid="result-summary">
      <ul className="result-chips" aria-label="Tóm tắt lượt chạy">
        <li>{MODE[record.condition] ?? record.condition}</li>
        <li>{COMPLETION[record.state] ?? record.state}</li>
        <li className={EXCEL_TONE[excel] ?? 'muted'}>{EXCEL[excel] ?? EXCEL.unknown}</li>
      </ul>
      <p className={`result-reason ${tone}`}>{summary.reason.text}</p>
      <p className="result-security muted">Bảo mật: {summary.security.text}</p>
      {summary.metrics.length > 0 && (
        <dl className="result-metrics" aria-label="Chỉ tiêu chính trong Excel">
          {summary.metrics.map((metric) => (
            <div key={metric.id} data-status={metric.status}>
              <dt>{metric.label}</dt>
              <dd>
                {metric.status === 'no_report'
                  ? 'Chưa có dữ liệu'
                  : metric.excel == null
                    ? 'Thiếu'
                    : money(metric.excel)}
                {metric.status === 'wrong' && <small> · chuẩn {money(metric.expected)}</small>}
              </dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}
