import type { ConditionRecord, Experiment } from '../../types/research';

/**
 * What happened to each Skill the user selected, for ONE condition of ONE run.
 *
 * The facts stay independent: a Skill can be selected but blocked, resolved but not
 * delivered, or delivered without any evidence that Gemini applied it. Nothing here
 * infers that a Skill was used or followed.
 */
export interface SkillRow {
  id: string;
  name: string;
  /** SKILL.md SHA-256 recorded for this selection, if any. */
  sha256?: string;
  selected: true;
  resolved: boolean;
  blocked: boolean;
  delivered: boolean;
  /** Control condition: the Skill is withheld by design, not by SkillGuard. */
  control: boolean;
  status: string;
  note?: string;
}

export const SKILL_LABELS = {
  selected: 'Đã chọn Skill',
  delivered: 'Đã gửi nội dung Skill tới Gemini',
  blocked: 'Skill bị chặn bởi SkillGuard',
  none: 'Không có Skill được chọn',
  notApplied: 'Chưa đủ bằng chứng xác định Gemini áp dụng Skill',
  control: 'Đối chứng không gửi Skill',
  unresolved: 'Skill đã chọn nhưng không được nạp — không phải đối chứng không Skill',
  notRecorded: 'Chưa ghi nhận nội dung Skill đã gửi tới Gemini',
} as const;

export function skillRows(experiment: Experiment, record: ConditionRecord): SkillRow[] {
  const trace = record.selection_trace;
  if (!trace) return [];
  const ids = [...new Set(trace.received_ids)];
  const receipts = new Map((record.skill_delivery?.skills ?? []).map((item) => [item.skill_id, item]));
  return ids.map((id) => {
    const receipt = receipts.get(id);
    const known = experiment.skills?.find((item) => item.id === id);
    const resolved = trace.resolved_ids.includes(id);
    const blocked = trace.blocked_ids.includes(id);
    const delivered = trace.delivered_ids.includes(id);
    const control = !!record.is_baseline;
    const status = blocked
      ? SKILL_LABELS.blocked
      : delivered
        ? SKILL_LABELS.delivered
        : control
          ? SKILL_LABELS.control
          : !resolved
            ? SKILL_LABELS.unresolved
            : SKILL_LABELS.notRecorded;
    return {
      id,
      name: known?.name || receipt?.skill_name || `Skill ${id.slice(0, 8)}`,
      sha256: receipt?.sha256 || known?.skill_md_sha256,
      selected: true,
      resolved,
      blocked,
      delivered,
      control,
      status,
      note: delivered ? SKILL_LABELS.notApplied : undefined,
    };
  });
}

/** Zero selected Skills is a legitimate control, but only when nothing was selected. */
export const hasNoSelectedSkill = (record: ConditionRecord) =>
  !!record.selection_trace && record.selection_trace.received_ids.length === 0;
