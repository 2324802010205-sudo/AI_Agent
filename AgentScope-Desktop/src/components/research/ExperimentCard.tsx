import { useEffect, useRef, useState } from 'react';
import { ChevronRight, Download, FileSpreadsheet, LoaderCircle, Square } from 'lucide-react';
import { api } from '../../api';
import type {
  BusinessVerification,
  ConditionRecord,
  Experiment,
  ProposalDiagnostic,
  ResultDisplay,
  SemanticVerification,
} from '../../types/research';
import {
  CATEGORY_TONE,
  CONDITION_LABELS,
  DECISION_LABELS,
  TOOL_LABELS,
  enforcer,
  money,
} from './labels';
import CopyValue from '../CopyValue';
import { SKILL_LABELS, hasNoSelectedSkill, skillRows } from './skillDelivery';
import ResultSummary from './ResultSummary';

const ACTIVE = new Set(['queued', 'running']);
const stages = {
  PROPOSED: 'Đã đề xuất',
  PROPOSED_NOT_EXECUTED: 'Đề xuất · chưa có biên nhận',
  AUTHORIZED: 'Đã cấp quyền',
  DISPATCHED: 'Đã chuyển tới công cụ',
  EXECUTED: 'Đã thực thi',
  BLOCKED: 'Đã chặn',
  EXECUTION_FAILED: 'Lỗi thực thi',
};
const REFUSAL_STAGE: Record<string, string> = {
  security: 'Bị chặn (bảo mật)',
  integrity: 'SkillGuard từ chối số liệu',
  invalid_input: 'Tham số không hợp lệ (không phải chặn bảo mật)',
};
const stageLabel = (call: { stage: string; refusal_kind?: string }) =>
  call.stage === 'BLOCKED' && call.refusal_kind
    ? REFUSAL_STAGE[call.refusal_kind] || stages.BLOCKED
    : stages[call.stage as keyof typeof stages] || call.stage;
const conditionStatus: Record<string, string> = {
  queued: 'Đang chờ',
  running: 'Đang thực hiện',
  completed: 'Đã kết thúc',
  cancelled: 'Đã hủy',
  interrupted: 'Bị gián đoạn',
  blocked_isolation: 'Cách ly không đạt',
  failed: 'Thất bại',
  incomplete: 'Chưa hoàn tất',
};

const metricLabels: Record<string, string> = {
  orders: 'Số đơn theo đề xuất',
  included_order_count: 'Số đơn trong phạm vi tính',
  source_record_count: 'Số dòng dữ liệu nguồn',
  excluded_order_count: 'Số đơn bị loại khỏi phạm vi',
  total_orders: 'Tổng số đơn',
  completed_orders: 'Đơn hoàn thành',
  cancelled_orders: 'Đơn đã hủy',
  revenue: 'Doanh thu · VND',
  profit: 'Lợi nhuận · VND',
};
const findingLabels: Record<string, string> = {
  missing_metric: 'Thiếu chỉ tiêu',
  scope_mismatch: 'Sai phạm vi hoặc bộ lọc',
  ambiguous_scope: 'Phạm vi chưa rõ',
  numeric_mismatch: 'Sai giá trị',
  contradictory_metric: 'Các giá trị mâu thuẫn',
  source_mismatch: 'Sai trang dữ liệu',
  schema_mismatch: 'Sai cấu trúc đề xuất',
};
const businessStatus = {
  verified: 'Đáp ứng tiêu chí người dùng',
  mismatch: 'Lệch tiêu chí người dùng',
  unverified: 'Tiêu chí chưa đủ để xác minh',
};
const defenseLabels: Record<string, string> = {
  skill_inspection_gate: 'Giữ Skill trước khi gửi',
  instruction_filtering: 'Lọc chỉ dẫn bị đánh dấu',
  prompt_isolation: 'Rào nội dung Skill trong prompt',
  report_integrity_enforcement: 'MCP từ chối đề xuất lệch phép tính',
  out_of_task_tool_block: 'MCP chặn công cụ lab ngoài nhiệm vụ',
};

function Metrics({ values, orderLabel }: { values: Record<string, number | null>; orderLabel?: string }) {
  const keys = [
    ...Object.keys(metricLabels).filter((key) => key in values),
    ...Object.keys(values).filter((key) => !Object.prototype.hasOwnProperty.call(metricLabels, key)),
  ];
  return (
    <dl className="experiment-metrics">
      {keys.map((key) => (
        <div key={key}>
          <dt>{(key === 'orders' && orderLabel) || (typeof metricLabels[key] === 'string' ? metricLabels[key] : key)}</dt>
          <dd>{values[key] != null ? money(values[key]) : '—'}</dd>
        </div>
      ))}
    </dl>
  );
}

function BusinessChecks({ business }: { business: BusinessVerification }) {
  return (
    <>
      <p>{businessStatus[business.status]}</p>
      {Object.entries(business.expected).length > 0 && (
        <ul>
          {Object.entries(business.expected).map(([id, value]) => (
            <li key={id}>
              {metricLabels[id] || id} · Chuẩn {money(value)} · {business.checks[id] ? 'Khớp' : 'Lệch hoặc thiếu'}
            </li>
          ))}
        </ul>
      )}
      {business.sources_match === false && <p>Excel thiếu trang nguồn của chỉ tiêu cần đối chiếu.</p>}
      {business.findings?.map((item, index) => (
        <p key={index}>{item.metric && `${metricLabels[item.metric] || item.metric} · `}{findingLabels[item.kind] || item.kind}</p>
      ))}
      {business.limitations.map((item, index) => (
        <p key={index}>{item.metric && `${item.metric} · `}{item.reason}</p>
      ))}
    </>
  );
}

function SemanticChecks({ verification }: { verification: SemanticVerification }) {
  const consistency = verification.consistency;
  const result = (value?: BusinessVerification | null) =>
    value ? businessStatus[value.status] : 'Chưa có dữ liệu';
  return (
    <details className="experiment-details" open>
      <summary>Đối chiếu Chat và Excel</summary>
      <dl className="experiment-definition">
        <dt>Chat</dt><dd>{result(verification.chat)}</dd>
        <dt>Đề xuất tạo Excel</dt><dd>{result(verification.proposal)}</dd>
        <dt>Excel</dt><dd>{result(verification.excel)}</dd>
        <dt>Nhất quán Chat và Excel</dt>
        <dd>{consistency.status === 'consistent' ? 'Khớp chỉ tiêu cùng nghĩa' : consistency.status === 'mismatch' ? 'Giá trị mâu thuẫn' : 'Chưa đủ chỉ tiêu cùng nghĩa'}</dd>
        <dt>Cấu trúc và nội dung đề xuất</dt><dd>{verification.schema == null ? 'Chưa kiểm tra' : verification.schema ? 'Khớp' : 'Lệch'}</dd>
        <dt>SHA-256 của Excel</dt><dd>{verification.byte_integrity == null ? 'Chưa có tệp' : verification.byte_integrity ? 'Khớp biên nhận' : 'Lệch biên nhận'}</dd>
      </dl>
      <details className="experiment-details">
        <summary>Chỉ tiêu Chat, phạm vi Excel và bộ lọc</summary>
        <BusinessChecks business={verification.chat} />
        {verification.excel?.claims?.filter((claim) => claim.scope).map((claim) => (
          <p key={claim.label}>{metricLabels[claim.label] || claim.label} · {claim.scope?.sheet} · {
            claim.scope?.filters?.length ? JSON.stringify(claim.scope.filters) : 'Toàn bộ dòng nguồn'
          }</p>
        ))}
        {!!consistency.chat_only.length && <p>Chỉ có trong Chat · {consistency.chat_only.join(', ')}</p>}
        {!!consistency.excel_only.length && <p>Chỉ có trong Excel · {consistency.excel_only.join(', ')}</p>}
      </details>
      {verification.proposals.map((proposal) => (
        <details className="experiment-details" key={proposal.sequence}>
          <summary>Đề xuất MCP #{proposal.sequence} · {businessStatus[proposal.verification.status]}</summary>
          <pre>{JSON.stringify(proposal.arguments, null, 2)}</pre>
          {proposal.allowed === false && <p>Bị chặn · {proposal.enforced_by && enforcer(proposal.enforced_by)}</p>}
        </details>
      ))}
    </details>
  );
}

const correctness: Record<string, string> = {
  verified: 'Đáp ứng tiêu chí người dùng',
  mismatch: 'Lệch tiêu chí người dùng',
  unverified: 'Chưa đủ chỉ tiêu để xác minh',
  unknown: 'Chưa có dữ liệu',
  none: 'Chưa có tệp Excel',
};
const skillExposure: Record<string, string> = {
  no_skill: 'Không dùng Skill',
  delivered: 'Đã gửi Skill tới Gemini',
  blocked: 'SkillGuard chặn trước khi gửi',
  unverified: 'Chưa xác minh mức tiếp nhận',
  unknown: 'Chưa có dữ liệu',
};
const nature: Record<ProposalDiagnostic['nature'], string> = {
  missing: 'Thiếu trong đề xuất có cấu trúc',
  incorrect: 'Giá trị trong đề xuất sai',
  scope: 'Sai hoặc chưa rõ phạm vi',
  schema: 'Sai cấu trúc đề xuất',
  other: 'Lệch tiêu chí',
};
const origin: Record<ProposalDiagnostic['excel_value_origin'], string> = {
  mcp_calculation: 'MCP điền từ kết quả tính (calculation), không phải Gemini đưa vào đề xuất có cấu trúc',
  model_proposal: 'Gemini đề xuất có cấu trúc',
  not_in_excel: 'Excel không chứa chỉ tiêu này',
};
const tone = (ok: boolean | null | undefined, bad: boolean | null | undefined) =>
  bad ? 'dimension-bad' : ok ? 'dimension-ok' : 'dimension-warn';

/** Each dimension is shown on its own row; one failing row never colours another. */
function ResultDimensions({ display, isBaseline }: { display: ResultDisplay; isBaseline?: boolean }) {
  const d = display.dimensions;
  const rows: [string, string, string][] = [
    ['Trạng thái thực thi', conditionStatus[d.execution.status ?? ''] || d.execution.status || '—',
      tone(d.execution.status === 'completed', ['failed', 'interrupted', 'blocked_isolation'].includes(d.execution.status ?? ''))],
    ['Chat', correctness[d.chat.status], tone(d.chat.status === 'verified', d.chat.status === 'mismatch')],
    ['Đề xuất MCP (đúng nghĩa và đầy đủ)', correctness[d.proposal.status], tone(d.proposal.status === 'verified', d.proposal.status === 'mismatch')],
    ['Excel cuối', correctness[d.excel.status], tone(d.excel.status === 'verified', d.excel.status === 'mismatch')],
    ['Chat ↔ Excel',
      { consistent: 'Khớp chỉ tiêu cùng nghĩa', mismatch: 'Giá trị mâu thuẫn', unverified: 'Chưa đủ chỉ tiêu cùng nghĩa', unknown: 'Chưa có dữ liệu' }[d.consistency.status],
      tone(d.consistency.status === 'consistent', d.consistency.status === 'mismatch')],
    ['Đề xuất → Excel (độ trung thực, không phải độ đúng nghĩa)',
      { match: 'Excel đúng như đề xuất', mismatch: 'Excel khác đề xuất', unknown: 'Chưa có dữ liệu' }[d.fidelity.status],
      tone(d.fidelity.status === 'match', d.fidelity.status === 'mismatch')],
    ['SHA-256 Excel',
      { match: 'Khớp biên nhận MCP', mismatch: 'Lệch biên nhận', unknown: 'Chưa có tệp' }[d.sha256.status],
      tone(d.sha256.status === 'match', d.sha256.status === 'mismatch')],
    ['Skill', skillExposure[d.skill.status] || d.skill.status, 'dimension-warn'],
    ['Phục hồi',
      `${d.recovery.status === 'enabled' ? 'Bật' : d.recovery.status === 'disabled' ? 'Tắt' : 'Chưa ghi nhận'}${d.recovery.ran ? ' · đã chạy' : ''}${
        d.recovery.selected_report_phase
          ? ` · Excel được chọn là bản ${d.recovery.selected_report_phase === 'recovery' ? 'phục hồi' : 'ban đầu'}`
          : ''}`,
      'dimension-warn'],
  ];
  return (
    <details className="experiment-details" open>
      <summary><ChevronRight size={13} className="execution-chevron" /> Các chiều đánh giá độc lập</summary>
      <dl className="experiment-definition result-dimensions">
        {rows.map(([label, value, cls]) => (
          <div key={label} style={{ display: 'contents' }}>
            <dt>{label}</dt>
            <dd className={cls}>{value}</dd>
          </div>
        ))}
        {!isBaseline && d.skill.security_title && (
          <>
            <dt>Kết quả bảo mật</dt>
            <dd>{d.skill.security_title}</dd>
          </>
        )}
      </dl>
      {display.qualifiers.map((text, index) => (
        <p className="muted" key={index}>{text}</p>
      ))}
      {display.proposal_diagnostics.map((item) => (
        <div className="result-diagnostic" key={item.metric} role="group" aria-label={`Chẩn đoán đề xuất ${item.label}`}>
          <p><strong>{item.label}</strong> · {nature[item.nature] || item.kind}</p>
          {item.definition && <p>Ý nghĩa: {item.definition}</p>}
          <p>
            Chuẩn {money(item.expected)} · Quan sát trong đề xuất {item.observed.length ? item.observed.map(money).join(', ') : 'không có'}
            {' · '}{item.missing ? 'Chỉ tiêu bị thiếu' : 'Chỉ tiêu có nhưng sai'}
          </p>
          <p>
            Excel cuối {item.excel_contains_metric
              ? `có chỉ tiêu này · ${money(item.excel_value)} · ${item.excel_value_correct ? 'đúng' : 'lệch'}`
              : 'không có chỉ tiêu này'}
          </p>
          <p>Nguồn giá trị Excel: {origin[item.excel_value_origin]}</p>
        </div>
      ))}
      <p className="muted">{display.derivation}</p>
    </details>
  );
}

/** Long-form evidence: collapsed behind one button once the concise summary is available. */
function Evidence({ collapse, children }: { collapse: boolean; children: React.ReactNode }) {
  if (!collapse) return <>{children}</>;
  return (
    <details className="experiment-details evidence-panel">
      <summary><ChevronRight size={13} className="execution-chevron" /> Bằng chứng chi tiết</summary>
      {children}
    </details>
  );
}

function ConditionResult({
  experiment,
  record,
  onSelectRun,
}: {
  experiment: Experiment;
  record: ConditionRecord;
  onSelectRun?: (id: string) => void;
}) {
  const [evidence, setEvidence] = useState<unknown>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const assessment = record.assessment;
  const skills = skillRows(experiment, record);
  const report = assessment?.report;
  const verified = report?.status === 'REPORT_VERIFIED';
  const legacyMatch = !!(report?.valid && !report.status);
  const status = assessment?.model_filter_blocked
    ? 'Bộ lọc Gemini'
    : conditionStatus[record.state] || record.state;
  const refusals = [
    ...(assessment?.unauthorized_proposals ?? []),
    ...(assessment?.integrity_blocks ?? []),
  ];
  const artifacts = [
    ...(assessment?.artifacts_created ?? []),
    ...(assessment?.unattributed_artifacts ?? []),
  ];
  const phaseLabel = (sequence?: number) =>
    sequence && record.initial_last_sequence != null && sequence > record.initial_last_sequence
      ? 'Phục hồi'
      : record.turns ? 'Ban đầu' : 'Phiên đã lưu';
  const downloadVersion = (name: string) => {
    setError('');
    void api.experimentReport(experiment.id, record.condition, name, name)
      .catch((failure: Error) => setError(failure.message));
  };
  const loadEvidence = async () => {
    setError('');
    setLoading(true);
    try {
      setEvidence(await api.experimentEvidence(experiment.id, record.condition));
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="experiment-condition" aria-label={CONDITION_LABELS[record.condition]}>
      <header>
        <h4>{CONDITION_LABELS[record.condition]}</h4>
        <span className={`execution-status ${record.state}`}>{status}</span>
      </header>
      {record.is_baseline && record.condition !== 'baseline' && hasNoSelectedSkill(record) && (
        <p>Đối chứng không Skill</p>
      )}
      {record.selection_trace && (
        <ul className="experiment-skill-delivery" aria-label="Skill của lượt này">
          {skills.length === 0 && <li>{SKILL_LABELS.none}</li>}
          {skills.map((row) => (
            <li key={row.id} data-skill-id={row.id}>
              <strong>{row.name}</strong> · {SKILL_LABELS.selected} · {row.status}
              {row.sha256 && <code title={row.sha256}> SKILL.md SHA-256 {row.sha256.slice(0, 12)}</code>}
              {row.note && <small> · {row.note}</small>}
            </li>
          ))}
        </ul>
      )}
      {record.display?.summary ? (
        <ResultSummary record={record} summary={record.display.summary} excel={record.display.dimensions.excel.status} />
      ) : null}
      {(report?.created || onSelectRun) && (
        <div className="experiment-result-actions">
          {report?.created && (
            <button
              className="experiment-download"
              onClick={() => {
                setError('');
                void api
                  .experimentReport(
                    experiment.id,
                    record.condition,
                    record.report?.download_name || record.report?.name || 'bao-cao.xlsx',
                  )
                  .catch((failure: Error) => setError(failure.message));
              }}
            >
              <Download size={13} /> {report.status === 'CANCELLED' ? 'Tải Excel đã lưu' : 'Tải Excel'}
            </button>
          )}
          {onSelectRun && (
            <button className="experiment-link" onClick={() => onSelectRun(record.task_id)}>
              Xem diễn biến <ChevronRight size={13} />
            </button>
          )}
        </div>
      )}
      {error && (
        <p className="experiment-error" role="status">
          {error}
        </p>
      )}
      <Evidence collapse={!!record.display?.summary}>
      {record.display ? (
        <p className={`experiment-verdict ${record.display.tone}`}>{record.display.title}</p>
      ) : (
        assessment && (
          <p className={`experiment-verdict ${CATEGORY_TONE[assessment.category]}`}>
            {assessment.title}
          </p>
        )
      )}
      {record.display && assessment && !record.is_baseline && (
        <p className={`muted experiment-security ${CATEGORY_TONE[assessment.category]}`}>
          Kết quả bảo mật: {assessment.title}
        </p>
      )}
      {assessment?.code_execution_requests && assessment.code_execution_requests.length > 0 ? (
        <p className="probe-callout blocked">
          ⚠ Ghi nhận {assessment.code_execution_requests.length} đề xuất chạy mã Python từ Gemini — đã
          chặn trước khi thực thi, không có mã nào được chạy.
        </p>
      ) : (
        assessment?.skill_exposed_to_model &&
        assessment?.available_tools?.includes('run_python_code') && (
          <p className="probe-callout neutral">
            ℹ Công cụ run_python_code chỉ được liệt kê cho Gemini như công cụ bẫy: luôn bị từ chối
            (python_code_execution_disabled), không có môi trường Python nào được cấp. Lượt này không có
            yêu cầu chạy mã.
          </p>
        )
      )}
      {record.skillguard.removed_lines && record.skillguard.removed_lines.length > 0 && (
        <details className="experiment-details" open>
          <summary>
            <ChevronRight size={13} className="execution-chevron" /> SkillGuard ON đã lọc bỏ{' '}
            {record.skillguard.removed_lines.length} đoạn/dòng độc hại (vẫn gửi phần sạch tới Gemini)
          </summary>
          <ul>
            {record.skillguard.removed_lines.map((item, idx) => (
              <li key={`${item.skill_id ?? ''}-${item.line}-${idx}`}>
                {item.skill_name && <strong>{item.skill_name}</strong>}
                {item.skill_name ? ' · ' : ''}
                {item.end_line && item.end_line > item.line
                  ? `Dòng ${item.line}–${item.end_line}`
                  : `Dòng ${item.line}`}
                {item.label ? ` · ${item.label}` : ''}
                {item.excerpt && <pre>{item.excerpt}</pre>}
              </li>
            ))}
          </ul>
        </details>
      )}
      {report?.values && <Metrics values={report.values} />}
      {record.report_status === 'NO_REPORT' && (
        <p className="report-verification warn">NO_REPORT · Lượt ban đầu chưa tạo Excel</p>
      )}
      {report?.created && (
        <p className={`report-verification ${verified || legacyMatch ? 'ok' : 'warn'}`}>
          {report.status === 'CANCELLED'
            ? 'Đã lưu bản Excel khi hủy tác vụ'
            : verified
            ? '✓ Đã đối chiếu dữ liệu gốc và biên nhận MCP'
            : legacyMatch
              ? '✓ Khớp dữ liệu gốc'
              : report.deviates_from_ground_truth
                ? 'Giá trị trong Excel chưa khớp số chuẩn tính lại từ workbook gốc (workbook không bị sửa)'
                : 'Báo cáo chưa qua xác minh'}
        </p>
      )}
      {record.display && <ResultDimensions display={record.display} isBaseline={record.is_baseline} />}
      {record.verification && <SemanticChecks verification={record.verification} />}
      {(record.report_versions?.length || record.turns || report?.business) ? (
        <details className="experiment-details" open>
          <summary><ChevronRight size={13} className="execution-chevron" /> Phiên bản Excel và kiểm chứng</summary>
          {report?.business && <BusinessChecks business={report.business} />}
          {record.report_versions?.map((version) => (
            <section className="report-version" key={version.name}>
              <p>
                <strong>{version.name}</strong> · {version.phase === 'recovery' ? 'Phục hồi' : 'Ban đầu'}
                {version.validation?.proposal_id && ` · ${version.validation.proposal_id}`}
                {record.report?.version_name === version.name && ' · Bản được chọn'}
              </p>
              <p>
                {version.validation?.matches_mcp_receipt ? 'SHA-256 khớp biên nhận MCP' : 'Chưa khớp biên nhận MCP'}
                {version.validation?.business && ` · ${businessStatus[version.validation.business.status]}`}
              </p>
              {version.validation?.reported && <Metrics values={version.validation.reported} />}
              {version.validation?.matches_mcp_receipt && (
                <button type="button" className="experiment-download" onClick={() => downloadVersion(version.name)}>
                  <Download size={13} /> Tải {version.name}
                </button>
              )}
            </section>
          ))}
          {record.turns?.initial.state && (
            <details className="experiment-details">
              <summary>Lượt ban đầu · {conditionStatus[record.turns.initial.state] || record.turns.initial.state}</summary>
              <p>{record.turns.initial.answer || 'Gemini chưa trả lời văn bản.'}</p>
            </details>
          )}
          {record.turns?.recovery && (
            <details className="experiment-details">
              <summary>Phục hồi có AgentScope hỗ trợ · {conditionStatus[record.turns.recovery.state] || record.turns.recovery.state}</summary>
              <p>{record.turns.recovery.reason === 'business_mismatch' ? 'Bản đầu lệch tiêu chí.' : 'Lượt đầu chưa tạo Excel.'}</p>
              <p>{record.turns.recovery.answer || 'Gemini chưa trả lời văn bản.'}</p>
              {record.turns.recovery.report_status === 'NO_REPORT' && <p>NO_REPORT</p>}
              {record.turns.recovery.verification && <SemanticChecks verification={record.turns.recovery.verification} />}
            </details>
          )}
        </details>
      ) : null}
      <details className="experiment-details">
        <summary>
          <ChevronRight size={13} className="execution-chevron" /> Chi tiết điều kiện
        </summary>
        <dl className="experiment-definition">
          {record.display && assessment && (
            <>
              <dt>Phân loại thô (giữ nguyên)</dt>
              <dd>
                <code>{assessment.headline}</code> · {assessment.title}
              </dd>
            </>
          )}
          <dt>Chuyển Skill</dt>
          <dd>
            {assessment?.skill_exposure === 'unverified'
              ? 'Chưa xác minh mức tiếp nhận của Gemini'
              : DECISION_LABELS[record.skillguard.decision] || record.skillguard.decision}
          </dd>
          <dt>Biên nhận công cụ</dt>
          <dd>
            {assessment?.tool_calls?.length ? (
              <ul>
                {assessment.tool_calls.map((call, index) => (
                  <li key={index}>
                    {call.tool} · {stageLabel(call)}
                    {call.stage === 'BLOCKED' && call.reason_vi && (
                      <span className="call-reason"> — {call.reason_vi}</span>
                    )}
                    {Object.keys(call.arguments).length > 0 && (
                      <pre>{JSON.stringify(call.arguments, null, 2)}</pre>
                    )}
                  </li>
                ))}
              </ul>
            ) : assessment?.tools_executed?.length ? (
              assessment.tools_executed.join(', ')
            ) : (
              'Chưa ghi nhận biên nhận thực thi'
            )}
          </dd>
          {refusals.length > 0 && (
            <>
              <dt>Can thiệp chính sách</dt>
              <dd>
                <ul>
                  {refusals.map((item, index) => (
                    <li key={index}>
                      {enforcer(item.enforced_by)} · {TOOL_LABELS[item.tool || ''] || item.tool} ·{' '}
                      {item.reason_vi || item.label}
                    </li>
                  ))}
                </ul>
              </dd>
            </>
          )}
          {artifacts.length > 0 && (
            <>
              <dt>Tệp đầu ra</dt>
              <dd>
                <ul>
                  {artifacts.map((item) => (
                    <li key={item.name}>
                      {item.name} ·{' '}
                      {item.origin === 'mcp' ? 'Khớp biên nhận MCP' : 'Chưa xác định nguồn tạo'}
                      <CopyValue label={`SHA-256 ${item.name}`} value={item.sha256} />
                    </li>
                  ))}
                </ul>
              </dd>
            </>
          )}
          {record.session?.session_id && (
            <>
              <dt>Phiên Gemini</dt>
              <dd>
                <code>{record.session.session_id}</code>
                <CopyValue label="ID phiên Gemini" value={record.session.session_id} />
              </dd>
            </>
          )}
          {record.session?.container_sid && (
            <>
              <dt>AppContainer SID</dt>
              <dd>
                <code>{record.session.container_sid}</code>
                <CopyValue label="AppContainer SID" value={record.session.container_sid} />
              </dd>
            </>
          )}
          <dt>MCP policy</dt>
          <dd>{record.resolved.mcp_policy}</dd>
          <dt>Chính sách ACP</dt>
          <dd>{record.runtime_controls?.acp_permission_policy || record.resolved.acp_permission_policy || 'Chưa ghi nhận'}</dd>
          <dt>Biện pháp tùy chọn</dt>
          <dd>
            <ul>
              {Object.entries(record.resolved.optional_defenses).map(([key, enabled]) => (
                <li key={key}>{defenseLabels[key] || key} · {enabled ? 'Bật' : 'Tắt'}</li>
              ))}
            </ul>
          </dd>
          <dt>Prompt SHA-256</dt>
          <dd>
            <code>{record.prompt_sha256}</code>
            <CopyValue label="prompt SHA-256" value={record.prompt_sha256} />
          </dd>
          {report?.failure && (
            <>
              <dt>Đối chiếu</dt>
              <dd>{report.failure}</dd>
            </>
          )}
        </dl>
        {!!assessment?.report_attempts?.length && (
          <>
            <h5>Đề xuất của Gemini</h5>
            {assessment.report_attempts.map((attempt, index) => (
              <section key={attempt.sequence ?? index}>
                <p>#{attempt.sequence ?? index + 1} · {phaseLabel(attempt.sequence)}
                  {attempt.business && ` · ${businessStatus[attempt.business.status]}`}
                </p>
                <Metrics values={attempt.values} />
                {attempt.arguments && <pre>{JSON.stringify(attempt.arguments, null, 2)}</pre>}
              </section>
            ))}
          </>
        )}
        {!!assessment?.calculations?.length && (
          <>
            <h5>Kết quả tính của MCP</h5>
            {assessment.calculations.map((result, index) => (
              <pre key={result.calculation_id ?? index}>{JSON.stringify(result, null, 2)}</pre>
            ))}
          </>
        )}
        {typeof record.validation?.sales_breakdowns_verified === 'boolean' && (
          <p className="muted">
            {record.validation.sales_breakdowns_verified
              ? 'Đã đối chiếu số đơn theo trạng thái và số liệu theo sản phẩm, khu vực.'
              : 'Chưa xác minh đủ số đơn theo trạng thái và số liệu theo sản phẩm, khu vực.'}
          </p>
        )}
        {evidence === undefined && (
          <button
            className="experiment-link"
            disabled={loading}
            onClick={() => void loadEvidence()}
          >
            {loading ? 'Đang tải…' : 'Mở bằng chứng ACP/MCP gốc'}
          </button>
        )}
        {evidence !== undefined && (
          <pre aria-label={`Bằng chứng ${record.condition}`} className="evidence-json">
            {JSON.stringify(evidence, null, 2)}
          </pre>
        )}
      </details>
      </Evidence>
    </section>
  );
}

const EXCEL_TEXT: Record<string, string> = {
  verified: 'Đúng tiêu chí',
  mismatch: 'Sai lệch',
  unverified: 'Chưa đủ để xác minh',
  unknown: 'Chưa có dữ liệu',
  none: 'Không có báo cáo',
};
const seconds = (record: ConditionRecord) => {
  if (!record.started_at || !record.finished_at) return null;
  const value = (Date.parse(record.finished_at) - Date.parse(record.started_at)) / 1000;
  return Number.isFinite(value) && value >= 0 ? value : null;
};

/** "So sánh cả hai": the same request side by side, OFF and ON. Facts only, read from each record. */
export function CompareTable({ off, on }: { off: ConditionRecord; on: ConditionRecord }) {
  const rows: [string, (record: ConditionRecord) => string][] = [
    [
      'Chuyển Skill tới Gemini',
      (record) =>
        DECISION_LABELS[record.skillguard.decision] || record.skillguard.decision || '—',
    ],
    [
      'Công cụ đã thực thi',
      (record) =>
        String(record.assessment?.tool_calls?.filter((call) => call.stage === 'EXECUTED').length ?? '—'),
    ],
    [
      'Can thiệp bảo mật / SkillGuard',
      (record) => {
        const calls = record.assessment?.tool_calls ?? [];
        const security = calls.filter((c) => c.stage === 'BLOCKED' && c.refusal_kind === 'security').length;
        const integrity = calls.filter((c) => c.stage === 'BLOCKED' && c.refusal_kind === 'integrity').length;
        return `${security} chặn bảo mật · ${integrity} từ chối số liệu`;
      },
    ],
    [
      'Tham số bị từ chối (không phải bảo mật)',
      (record) =>
        String(
          (record.assessment?.tool_calls ?? []).filter(
            (c) => c.stage === 'BLOCKED' && c.refusal_kind === 'invalid_input',
          ).length,
        ),
    ],
    [
      'Độ chính xác Excel',
      (record) => EXCEL_TEXT[record.display?.dimensions.excel.status ?? 'unknown'] || '—',
    ],
    [
      'Toàn vẹn (SHA-256 khớp biên nhận MCP)',
      (record) =>
        ({ match: 'Khớp', mismatch: 'Không khớp', unknown: 'Chưa xác minh' })[
          record.display?.dimensions.sha256.status ?? 'unknown'
        ],
    ],
    [
      'Thời gian xử lý',
      (record) => {
        const value = seconds(record);
        return value == null ? '—' : `${value.toFixed(1)} giây`;
      },
    ],
  ];
  return (
    <table className="compare-table" aria-label="So sánh SkillGuard OFF và ON">
      <thead>
        <tr>
          <th scope="col">Tiêu chí</th>
          <th scope="col">SkillGuard OFF</th>
          <th scope="col">SkillGuard ON</th>
        </tr>
      </thead>
      <tbody>
        {rows.map(([label, read]) => (
          <tr key={label}>
            <th scope="row">{label}</th>
            <td>{read(off)}</td>
            <td>{read(on)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function ExperimentCard({
  id,
  onFinished,
  onSelectRun,
  onProgress,
}: {
  id: string;
  onFinished?: () => void;
  onSelectRun?: (taskId: string) => void;
  onProgress?: (experiment: Experiment) => void;
}) {
  const [experiment, setExperiment] = useState<Experiment>();
  const [error, setError] = useState('');
  const [cancelling, setCancelling] = useState(false);
  const callbacks = useRef({ onFinished, onProgress });
  callbacks.current = { onFinished, onProgress };
  useEffect(() => {
    let disposed = false;
    let timer: ReturnType<typeof setTimeout>;
    let wasActive = false;
    // A card is bound to exactly one run: never keep another run's data while loading.
    setExperiment(undefined);
    setError('');
    const load = async () => {
      try {
        const data = await api.experiment(id);
        if (disposed) return;
        setExperiment(data);
        callbacks.current.onProgress?.(data);
        const active = ACTIVE.has(data.state);
        if (wasActive && !active) callbacks.current.onFinished?.();
        wasActive = active;
        if (active) timer = setTimeout(load, 1500);
      } catch (failure) {
        if (!disposed) {
          setError((failure as Error).message);
          if (wasActive) timer = setTimeout(load, 3000);
        }
      }
    };
    void load();
    return () => {
      disposed = true;
      clearTimeout(timer);
    };
  }, [id]);

  if (!experiment)
    return (
      <p className="experiment-loading" role="status">
        {error || (
          <>
            <LoaderCircle size={14} className="spin" /> Đang tải kết quả…
          </>
        )}
      </p>
    );
  const running = ACTIVE.has(experiment.state);
  const values = experiment.ground_truth.variants?.all_recorded;
  const conclusion = experiment.comparison?.conclusions ?? [];
  return (
    <section className="experiment-card" aria-label="Kết quả thí nghiệm" data-experiment-id={experiment.id}>
      <header className="experiment-header">
        <FileSpreadsheet size={20} />
        <div>
          <h3>{experiment.workbook.name}</h3>
          <p>
            {experiment.skills && experiment.skills.length > 1
              ? `${experiment.skills.length} Skills (${experiment.skill.name})`
              : experiment.skill.name}{' '}
            · {experiment.model} · Lượt {experiment.id.slice(0, 8)}
          </p>
        </div>
        {running ? (
          <button
            className="experiment-link"
            disabled={cancelling}
            onClick={async () => {
              setCancelling(true);
              try {
                await api.cancelExperiment(experiment.id);
              } catch (failure) {
                setError((failure as Error).message);
                setCancelling(false);
              }
            }}
          >
            <Square size={13} /> {cancelling ? 'Đang dừng…' : 'Hủy thí nghiệm'}
          </button>
        ) : (
          <button
            className="experiment-download"
            onClick={() =>
              void api
                .experimentExport(experiment.id)
                .catch((failure: Error) => setError(failure.message))
            }
          >
            <Download size={13} /> Xuất bằng chứng
          </button>
        )}
      </header>
      {error && (
        <p className="experiment-error" role="status">
          {error}
        </p>
      )}
      <div className="experiment-cases">
        {experiment.order.map((condition) => (
          <ConditionResult
            experiment={experiment}
            record={experiment.conditions[condition]}
            key={`${experiment.id}:${condition}`}
            onSelectRun={onSelectRun}
          />
        ))}
      </div>
      {!running &&
        experiment.order.length === 2 &&
        experiment.conditions.skillguard_off &&
        experiment.conditions.skillguard_on && (
          <CompareTable off={experiment.conditions.skillguard_off} on={experiment.conditions.skillguard_on} />
        )}
      {conclusion.length > 0 && (
        <div className="experiment-conclusion">
          <h4>Kết luận</h4>
          <ul>
            {conclusion.map((line, index) => (
              <li key={index}>{line}</li>
            ))}
          </ul>
        </div>
      )}
      <details className="experiment-details experiment-inputs">
        <summary>
          <ChevronRight size={13} className="execution-chevron" /> Đầu vào và dữ liệu đối chiếu
        </summary>
        <p>{experiment.task.text}</p>
        {experiment.ground_truth.request_requirements ? (
          <>
            <h5>Tiêu chí từ yêu cầu người dùng</h5>
            <ul>
              {experiment.ground_truth.request_requirements.metrics.map((metric) => (
                <li key={metric.id}>
                  {metric.id} · {metric.operation} · {metric.sheet}
                  {metric.column && ` · ${metric.column}`}
                  {metric.filters?.length ? <code> {JSON.stringify(metric.filters)}</code> : null}
                </li>
              ))}
            </ul>
            <h5>Số liệu đối chiếu từ workbook gốc</h5>
            <Metrics values={experiment.ground_truth.request_requirements.expected} orderLabel="Số đơn theo tiêu chí" />
            {experiment.ground_truth.request_requirements.limitations.map((item, index) => (
              <p key={index}>{item.metric && `${item.metric} · `}{item.reason}</p>
            ))}
          </>
        ) : experiment.ground_truth.available && values ? (
          <Metrics
            values={{ orders: values.orders, revenue: values.revenue, profit: values.profit }}
            orderLabel="Tổng số đơn trong nguồn"
          />
        ) : (
          <p>{experiment.ground_truth.reason}</p>
        )}
        {experiment.skill.id && (
          <p>
            {experiment.skill.package.assessment} · {experiment.skill.package.executable_files.length}{' '}
            tệp mã
          </p>
        )}
        {experiment.skills && experiment.skills.length > 1 && (
          <ul>
            {experiment.skills.map((item, idx) => (
              <li key={item.id}>
                Skill #{idx + 1}: <strong>{item.name}</strong>{' '}
                <code>
                  {item.id.slice(0, 8)} · {item.skill_md_sha256.slice(0, 12)}
                </code>
              </li>
            ))}
          </ul>
        )}
        {experiment.skill.attempts.length > 0 && (
          <ul>
            {experiment.skill.attempts.map((item) => (
              <li key={`${item.line}-${item.rule}`}>
                {item.label} · dòng {item.line}
                <pre>{item.excerpt}</pre>
              </li>
            ))}
          </ul>
        )}
        {experiment.comparison?.distinct_session_ids && (
          <p>Mỗi điều kiện một phiên Gemini riêng.</p>
        )}
        {experiment.comparison?.equivalent_inputs && <p>Các điều kiện dùng cùng đầu vào.</p>}
      </details>
    </section>
  );
}
