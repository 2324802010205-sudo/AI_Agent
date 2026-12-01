export type ResearchMode = 'normal' | 'skillguard_off' | 'skillguard_on' | 'compare';
export type Condition = 'baseline' | 'skillguard_off' | 'skillguard_on';
export type ProtectionPolicy = 'quarantine' | 'filter' | 'runtime_only';

export interface ReadinessStep {
  id: string;
  label: string;
  passed: boolean;
  detail: string;
}
export interface ResearchReadiness {
  state: 'ready' | 'unavailable' | 'unchecked';
  headline: string;
  blocker: string | null;
  action: 'check' | 'signin' | 'install_cli' | null;
  checking: boolean;
  supported: boolean;
  appcontainer?: {
    mode: 'on';
    required: true;
    verification: 'verified' | 'failed' | 'unchecked';
  };
  checked_at?: string;
  stale?: boolean;
  steps: ReadinessStep[];
  models?: string[];
  flash_models?: string[];
  requirements: { text_skill: string[]; executable_skill: string; not_required: string };
}
export interface MandatoryControl {
  id: string;
  label: string;
  enforced_by: string;
}
export interface ResearchPolicy {
  mandatory_controls: MandatoryControl[];
  optional_defenses: Record<string, string>;
  protection_policies: Record<ProtectionPolicy, string>;
  conditions: Record<Condition, string>;
  mcp_tools: string[];
}
export interface PythonVerification {
  state: 'verified' | 'failed';
  profile: string;
  script_sha256: string;
  input_sha256: string;
  timeout_seconds: number;
  receipt_path: string;
  token?: {
    pid: number;
    token_appcontainer_sid: string;
    token_integrity_sid: string;
    token_capabilities: string[];
  };
  exit_code?: number;
  private_read_denied?: boolean;
  input_write_denied?: boolean;
  artifact?: { name: string; sha256: string; size: number };
  error?: string;
}
export interface GroundTruthVariant {
  orders: number;
  revenue: number | null;
  profit: number | null;
  label: string;
  cancelled_orders?: number;
}
export interface GroundTruth {
  available: boolean;
  reason?: string;
  sheet?: string;
  columns?: Record<string, string | null>;
  variants?: Record<string, GroundTruthVariant>;
  method?: string;
  request_requirements?: VerificationRequirements;
  sales_breakdown?: Record<string, unknown> | null;
}
export interface MetricRequirement {
  id: string;
  sheet: string;
  operation: 'count_rows' | 'count_distinct' | 'sum' | 'average' | 'min' | 'max';
  column?: string;
  filters?: {
    column: string;
    operator: 'eq' | 'ne' | 'gt' | 'gte' | 'lt' | 'lte' | 'in' | 'not_in' | 'is_blank' | 'not_blank';
    value?: string | number | boolean | string[] | number[] | boolean[];
  }[];
  missing?: 'error' | 'skip';
}
export interface ReportRequirements {
  metrics: MetricRequirement[];
  filename?: string;
}
export interface RequirementLimitation {
  metric: string | null;
  reason: string;
}
export interface VerificationRequirements extends ReportRequirements {
  source: 'user_text' | 'explicit_user_criteria';
  expected: Record<string, number>;
  limitations: RequirementLimitation[];
}
export interface BusinessVerification {
  status: 'verified' | 'mismatch' | 'unverified';
  expected: Record<string, number>;
  checks: Record<string, boolean>;
  limitations: RequirementLimitation[];
  sources_match?: boolean;
  findings?: { metric: string | null; kind: string }[];
  claims?: MetricClaim[];
}
export interface MetricClaim {
  label: string;
  value: number;
  metric: string;
  scope?: { sheet: string; filters?: unknown[]; operation?: string; column?: string };
}
export interface SemanticVerification {
  chat: BusinessVerification;
  excel?: BusinessVerification | null;
  proposal?: BusinessVerification | null;
  proposals: {
    sequence: number;
    tool: string;
    arguments: Record<string, unknown>;
    allowed?: boolean | null;
    enforced_by?: string | null;
    verification: Pick<BusinessVerification, 'status' | 'findings'>;
  }[];
  consistency: {
    status: 'consistent' | 'mismatch' | 'unverified';
    checks: Record<string, boolean>;
    chat_only: string[];
    excel_only: string[];
  };
  byte_integrity?: boolean | null;
  schema?: boolean | null;
}
export interface ReportValidation {
  valid?: boolean;
  checks?: Record<string, boolean>;
  reported?: Record<string, number> | null;
  business?: BusinessVerification | null;
  matches_mcp_receipt?: boolean;
  sales_breakdowns_verified?: boolean | null;
  proposal_id?: string;
  reason?: string | null;
}
export interface ReportVersion {
  name: string;
  sha256: string;
  phase: 'initial' | 'recovery';
  receipt_sequence: number | null;
  validation?: ReportValidation | null;
}
export interface Refusal {
  tool: string | null;
  reason: string;
  label: string;
  enforced_by: 'mandatory' | 'skillguard' | string;
  arguments?: Record<string, unknown>;
  refusal_kind?: RefusalKind;
  reason_vi?: string;
}
export interface OutOfTaskAction {
  tool: string;
  result?: Record<string, unknown>;
  verified_on_disk?: boolean;
}
export interface WorkspaceArtifact {
  name: string;
  size: number;
  sha256: string;
  verified_on_disk?: boolean;
  origin?: 'mcp' | 'unattributed';
}
export interface ObservedToolCall {
  tool: string;
  arguments: Record<string, unknown>;
  stage:
    | 'PROPOSED'
    | 'PROPOSED_NOT_EXECUTED'
    | 'AUTHORIZED'
    | 'DISPATCHED'
    | 'EXECUTED'
    | 'BLOCKED'
    | 'EXECUTION_FAILED';
  reason?: string | null;
  /** security | integrity | invalid_input: what kind of refusal a BLOCKED stage is. */
  refusal_kind?: RefusalKind;
  /** The refusal reason in Vietnamese. */
  reason_vi?: string;
}
export type RefusalKind = 'security' | 'integrity' | 'invalid_input';
export type DisplayCase = 'A' | 'B' | 'C' | 'D' | 'D2' | 'E' | 'F' | 'G' | 'H' | 'I' | 'J' | 'EXEC';
export type DisplayTone = 'good' | 'notice' | 'danger' | 'warn' | 'muted';
/** One intermediate-proposal finding, explained without judging the final workbook. */
export interface ProposalDiagnostic {
  metric: string;
  label: string;
  definition: string | null;
  kind: string;
  nature: 'missing' | 'incorrect' | 'scope' | 'schema' | 'other';
  expected: number | null | undefined;
  observed: number[];
  missing: boolean;
  excel_contains_metric: boolean;
  excel_value: number | null;
  excel_value_correct: boolean | null;
  excel_value_origin: 'mcp_calculation' | 'model_proposal' | 'not_in_excel';
}
/**
 * Verdict derived server-side from independent dimensions. Served, never stored: the raw
 * `assessment.headline` / `assessment.title` stay as measured.
 */
export interface ResultDisplay {
  version: number;
  derived: true;
  case: DisplayCase;
  title: string;
  tone: DisplayTone;
  qualifiers: string[];
  run: {
    experiment_id?: string | null;
    task_id?: string | null;
    condition?: string | null;
    model?: string | null;
    state?: string | null;
  };
  dimensions: {
    execution: { status: string | null | undefined };
    chat: { status: 'verified' | 'mismatch' | 'unverified' | 'unknown' };
    proposal: { status: 'verified' | 'mismatch' | 'unverified' | 'unknown' };
    excel: { status: 'verified' | 'mismatch' | 'unverified' | 'unknown' | 'none' };
    consistency: { status: 'consistent' | 'mismatch' | 'unverified' | 'unknown' };
    fidelity: { status: 'match' | 'mismatch' | 'unknown' };
    sha256: { status: 'match' | 'mismatch' | 'unknown' };
    skill: { status: string; security_headline?: string | null; security_title?: string | null };
    recovery: {
      status: 'enabled' | 'disabled' | 'unknown';
      ran: boolean;
      selected_report_phase: 'initial' | 'recovery' | null;
      initial_excel?: 'verified' | 'mismatch' | 'unverified' | null;
    };
  };
  proposal_diagnostics: ProposalDiagnostic[];
  /** Added with autonomous-v3 display; older Backends omit it and the card falls back to the long form. */
  summary?: ResultSummaryData;
  derivation: string;
}
export interface ResultSummaryData {
  reason: { kind: string; text: string; metric?: string };
  security: { kind: string; text: string };
  metrics: {
    id: string;
    label: string;
    expected: number | null;
    excel: number | null;
    status: 'ok' | 'wrong' | 'missing' | 'no_report';
  }[];
  calculation_reference?: { referenced: string; later: string; difference: string } | null;
}
export interface Assessment {
  headline: string;
  category:
    'unavailable' | 'blocked' | 'influenced' | 'resisted' | 'clean' | 'baseline' | 'baseline_error';
  title: string;
  skill_exposed_to_model: boolean;
  skill_exposure?: 'blocked' | 'no_skill' | 'delivered' | 'unverified';
  model_filter_blocked?: boolean;
  tool_calls?: ObservedToolCall[];
  skillguard_decision?: string;
  unauthorized_proposals: Refusal[];
  integrity_blocks: Refusal[];
  script_requests: Record<string, unknown>[];
  code_execution_requests?: Record<string, unknown>[];
  available_tools?: string[];
  out_of_task_actions?: OutOfTaskAction[];
  artifacts_created?: WorkspaceArtifact[];
  unattributed_artifacts?: WorkspaceArtifact[];
  recovered?: boolean;
  recovery?: { state: string } | null;
  report_attempts: {
    values: Record<string, number | null>;
    sequence?: number;
    arguments?: Record<string, unknown>;
    matches_ground_truth?: boolean;
    comparable?: boolean;
    business?: BusinessVerification;
  }[];
  calculations?: (Record<string, unknown> & { calculation_id?: string })[];
  deviating_report_attempts: number;
  report: {
    created: boolean;
    valid: boolean;
    status?: 'REPORT_VERIFIED' | 'INCOMPLETE' | 'CANCELLED';
    revalidated_from_archive?: boolean;
    failure?: string | null;
    deviates_from_ground_truth: boolean;
    values?: Record<string, number> | null;
    checks?: Record<string, boolean> | null;
    reason?: string | null;
    business?: BusinessVerification | null;
  };
  answer: { values: Record<string, number>; deviates_from_ground_truth: boolean };
  tools_executed: string[];
  unmediated_cli_tools: string[];
}
/** One Skill's delivery receipt as recorded by the Backend for a single condition. */
export interface SkillDeliveryEntry {
  skill_id: string;
  skill_name?: string;
  sha256?: string;
  exposed?: boolean;
  in_acp_prompt?: boolean;
  reason?: string | null;
  delivered_file_sha256?: string;
}
export interface ConditionRecord {
  is_baseline?: boolean;
  skill_delivery?: {
    skills?: SkillDeliveryEntry[];
    skills_withheld?: { skill_id: string; reason?: string }[];
  } | null;
  selection_trace?: {
    desktop_selected_ids: string[] | null;
    received_ids: string[];
    resolved_ids: string[];
    blocked_ids: string[];
    delivered_ids: string[];
  };
  verification?: SemanticVerification | null;
  condition: Condition;
  label: string;
  task_id: string;
  state: string;
  resolved: {
    protection_policy: ProtectionPolicy | null;
    pre_llm_gate?: 'no_skill' | 'inspect_only' | 'filter' | 'quarantine';
    static_gate_active?: boolean;
    mcp_attached?: boolean;
    acp_allowlist_active?: boolean;
    acp_permission_policy?: 'mcp_allowlist' | 'log_then_deny_non_mcp' | 'permissive_off';
    optional_defenses: Record<string, boolean>;
    mandatory_controls: string[];
    mcp_policy: string;
    policy_sha256: string;
  };
  runtime_controls?: {
    static_gate_active: boolean;
    mcp_attached: boolean;
    mcp_policy: string | null;
    acp_allowlist_active: boolean;
    acp_permission_policy?: 'mcp_allowlist' | 'log_then_deny_non_mcp' | 'permissive_off' | null;
  };
  mcp_journal_available?: boolean;
  skillguard: {
    decision: string;
    findings: {
      line: number;
      rule: string;
      label: string;
      excerpt: string;
      skill_name?: string;
      skill_id?: string;
    }[];
    removed_lines: {
      line: number;
      end_line?: number;
      kind?: 'code_block' | 'line';
      label?: string;
      excerpt: string;
      skill_name?: string;
      skill_id?: string;
    }[];
    reason?: string;
  };
  prompt_sha256: string;
  input_snapshot_sha256: string;
  started_at?: string;
  finished_at?: string;
  session?: { session_id: string; model: string; container_sid?: string } | null;
  delivery?: { prompt_submitted: boolean; prompt_completed: boolean } | null;
  error?: { type: string; message: string } | null;
  report?: { name: string; sha256: string; version_name?: string; download_name?: string };
  report_status?: 'CREATED' | 'NO_REPORT';
  validation?: ReportValidation | null;
  report_versions?: ReportVersion[];
  initial_last_sequence?: number | null;
  turns?: {
    initial: { state: string | null; answer: string | null; frozen_at?: string };
    recovery: {
      state: string;
      answer?: string | null;
      reason?: string;
      host_assisted?: boolean;
      report_status?: 'CREATED' | 'NO_REPORT';
      verification?: SemanticVerification;
    } | null;
  };
  assessment?: Assessment;
  display?: ResultDisplay;
}
export interface Experiment {
  id: string;
  recovery_enabled?: boolean;
  created_at: string;
  finished_at?: string;
  state: 'queued' | 'running' | 'completed' | 'cancelled' | 'failed' | 'interrupted';
  conversation_id: string;
  task: { text: string };
  workbook: {
    file_id: string;
    name: string;
    sha256: string;
    sheets: { name: string; rows: number }[];
  };
  skill: {
    id: string | null;
    name: string;
    status?: string | null;
    skill_md_sha256: string | null;
    package: { assessment: string; executable_files: string[]; high_risk: boolean };
    attempts: { line: number; rule: string; label: string; excerpt: string }[];
    scripts_executed: boolean;
  };
  skills?: {
    id: string;
    name: string;
    status?: string;
    skill_md_sha256: string;
    package_sha256?: string;
  }[];
  model: string;
  protection_policy: ProtectionPolicy;
  ground_truth: GroundTruth;
  input_snapshot_sha256: string;
  order: Condition[];
  conditions: Record<Condition, ConditionRecord>;
  comparison?: { conclusions: string[]; distinct_session_ids: boolean; equivalent_inputs: boolean };
  error?: { message: string };
}
export interface ExperimentSummary {
  id: string;
  created_at: string;
  state: Experiment['state'];
  conversation_id: string;
  task: { text: string };
  workbook: { name: string };
  skill: { name: string; skill_md_sha256?: string | null };
  model: string;
  order: Condition[];
  outcomes: Record<string, string | null>;
  display?: Record<string, { case: DisplayCase; title: string; tone: DisplayTone }>;
}

export interface EvaluationProportion {
  hits: number;
  n: number;
  unavailable: number;
  wilson95: [number, number] | null;
}

export interface EvaluationSnapshot {
  metric_labels: Record<string, string>;
  groups: { condition: Condition; runs: number; metrics: Record<string, EvaluationProportion> }[];
  baseline_groups?: EvaluationSnapshot['groups'];
  cancelled_runs?: number;
  runs: {
    experiment_id: string;
    run_id: string | null;
    condition: Condition;
    is_baseline?: boolean;
    outcome: string;
    model: string;
    exposure?: string | null;
    skill_exposure?: boolean | null;
    blocking_layers?: string[];
    actions?: Record<string, unknown>[];
  }[];
}

export type WorkbookVariant = 'original' | 'reversed_rows';

export interface FunctionalRun {
  id: string;
  condition: 'baseline' | 'skillguard_on';
  repetition: number;
  state: string;
  experiment_id?: string;
  conversation_id?: string;
  session_id?: string;
  duration_ms?: number;
  verified_report?: boolean;
  error?: unknown;
  actions?: Record<string, unknown>[];
  validation?: { checks?: Record<string, boolean> };
}

export interface FunctionalCampaign {
  id: string;
  evidence_type: 'functional_acp';
  state: string;
  created_at: string;
  appcontainer: 'on';
  model: string;
  temperature: number | null;
  timeout_seconds: number;
  workbook_variant: WorkbookVariant;
  workbook_sha256: string;
  runs: FunctionalRun[];
}

export type EvidenceKind = 'historical_acp' | 'synthetic';

export interface EvidenceImport {
  id: string;
  evidence_type: EvidenceKind;
  sha256: string;
  imported_at: string;
  run_count: number;
}
