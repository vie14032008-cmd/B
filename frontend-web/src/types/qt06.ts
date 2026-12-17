export type CourseCode = string;

export type GradeLetter =
  | "A"
  | "B+"
  | "B"
  | "C+"
  | "C"
  | "D+"
  | "D"
  | "F+"
  | "F";

export type UserRole =
  | "lecturer"
  | "dept_head"
  | "faculty_admin"
  | "qa_admin"
  | "admin";

export interface AuthUser {
  username: string;
  full_name: string;
  email?: string;
  role: UserRole | string;
  faculty_code?: string;
  faculty_name?: string;
  department_code?: string;
  department_name?: string;
  allowed_courses: string[];
}

export interface RegisterPayload {
  username: string;
  password: string;
  full_name: string;
  email?: string;
  role: "lecturer" | "dept_head" | "faculty_admin";
  faculty_code: string;
  department_code: string;
}

export interface OrgDepartment {
  code: string;
  name: string;
}

export interface OrgFaculty {
  code: string;
  name: string;
  departments: OrgDepartment[];
}

export interface AuthSession {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export interface AssessmentCriterion {
  key: string;
  label: string;
  component: "QT" | "CK";
  weight_hp: number;
  weight_in_component: number;
  max_raw: number;
  scoring_mode: "weighted_10" | "additive";
  clo_splits: Record<string, number>;
}

export interface CloDefinition {
  code: string;
  weight: number;
  max_point: number;
  description: string;
  plo?: string;
  pi?: string;
}

export interface PloMapping {
  plo: string;
  pi: string;
  description: string;
  evidence: string;
  tool: string;
  standard: string;
}

export interface CoursePreset {
  code: CourseCode | string;
  name: string;
  english_name?: string;
  credits?: string;
  total_hours?: string;
  version: string;
  qt_weight: number;
  ck_weight: number;
  has_ck: boolean;
  rounding_mode: "mround_0.5" | "round_0.1" | string;
  individual_threshold: number;
  class_threshold: number;
  criteria: AssessmentCriterion[];
  clos: CloDefinition[];
  plo_mappings: PloMapping[];
  notes: string[];
}

export interface FormulaAnomaly {
  code: string;
  severity: "critical" | "warning" | "info";
  sheet: string;
  cell: string;
  message: string;
  formula?: string | null;
  expected_formula?: string | null;
  details?: Record<string, unknown>;
}

export interface ReconcileDecisionDTO {
  id: number;
  batch_id: number;
  student_id: string;
  field_name: "QT" | "CK" | "HP" | string;
  chosen_source: "app" | "excel" | "custom" | string;
  chosen_value: number;
  reason: string;
  decided_by: string;
  decided_at: string;
}

export interface StudentCloDetail {
  clo_code: string;
  earned: number;
  max_point: number;
  pct: number;
  threshold_point: number;
  passed: boolean;
  status_label: "Đạt" | "Chưa đạt" | string;
}

export type ReconciliationStatus =
  | "full_match"
  | "partial_missing_total"
  | "partial_missing_excel"
  | "discrepancy"
  | "reconciled";

export interface CalculatedStudentDTO {
  row_no: number;
  student_id: string;
  last_name: string;
  first_name: string;
  full_name: string;
  class_name?: string;
  raw_scores: Record<string, number | null>;
  source_cells: Record<string, string>;
  absent_fields: string[];
  missing_fields?: string[];
  exempt_fields?: string[];
  is_absent: boolean;
  excel_qt: number | null;
  excel_ck: number | null;
  excel_total: number | null;
  calc_qt_raw: number | null;
  calc_qt: number | null;
  calc_ck_raw: number | null;
  calc_ck: number | null;
  calc_total_raw?: number | null;
  calc_total: number | null;
  calc_total_mround: number | null;
  letter_grade: GradeLetter | string;
  clo_scores: Record<string, number>;
  clo_passed: Record<string, boolean>;
  clo_details?: Record<string, StudentCloDetail>;
  has_discrepancy: boolean;
  discrepancy_fields: string[];
  missing_excel_fields?: string[];
  reconciliation_status?: ReconciliationStatus | string;
  reconciliation_label?: string;
  reconciled_values: Record<string, number>;
}

export interface CloSummaryItem {
  clo_code: string;
  max_point: number;
  threshold_point: number;
  passed: number;
  sample_size: number;
  rate: number;
  rate_pct: number;
  conclusion: string;
}

export interface BatchSummaryDTO {
  total_students: number;
  absent_count: number;
  missing_score_student_count?: number;
  exempt_student_count?: number;
  discrepancy_count: number;
  partial_reconciliation_count?: number;
  full_match_count?: number;
  individual_threshold_pct?: number;
  class_threshold_pct?: number;
  clos: Record<string, CloSummaryItem>;
  grade_distribution: Record<string, number>;
  average_score: number;
}

export interface BatchListItemDTO {
  id: number;
  course_code: string;
  course_name: string;
  class_code: string;
  group_code: string;
  academic_year: string;
  semester: string;
  lecturer_name: string;
  owner_username: string;
  faculty_code?: string;
  department_code?: string;
  status: string;
  source_filename: string;
  student_count: number;
  discrepancy_count: number;
  anomaly_count: number;
  created_at: string;
  updated_at: string;
}

export interface ExtractedDocumentPreview {
  filename: string;
  doc_type: string;
  summary: string;
  source?: string;
}

export interface BatchDetailDTO extends BatchListItemDTO {
  errors: string[];
  warnings: string[];
  anomalies: FormulaAnomaly[];
  extracted_documents: ExtractedDocumentPreview[];
  summary: BatchSummaryDTO;
  students: CalculatedStudentDTO[];
  decisions: ReconcileDecisionDTO[];
}

export interface AgentToolTrace {
  tool: string;
  arguments: Record<string, unknown>;
  result_summary: string;
}

export interface AgentChatTurn {
  role: "user" | "assistant";
  content: string;
}

export interface AgentAskResponse {
  answer: string;
  tool_traces: AgentToolTrace[];
  data?: Record<string, unknown>;
  engine_mode?: string;
  model_name?: string | null;
}

export interface AtRiskStudentDTO {
  student_id: string;
  full_name: string;
  risk_level: "high" | "medium" | "safe";
  risk_score: number;
  calc_qt?: number | null;
  calc_ck?: number | null;
  calc_total?: number | null;
  letter_grade: string;
  failed_clos: string[];
  reasons: string[];
}

export interface StatisticalOutlierDTO {
  student_id: string;
  full_name: string;
  outlier_type: string;
  calc_qt?: number | null;
  calc_ck?: number | null;
  calc_total?: number | null;
  qt_ck_gap?: number | null;
  z_score: number;
  explanation: string;
}

export interface CriterionImpactDTO {
  criterion_code: string;
  avg_score: number;
  max_score: number;
  avg_pct: number;
  pearson_r: number;
  below_60_count: number;
  sample_size: number;
}

export interface BatchAiInsightsDTO {
  batch_id: number;
  course_code: string;
  class_code: string;
  total_students: number;
  high_risk_count: number;
  medium_risk_count: number;
  safe_count: number;
  outlier_count: number;
  headline: string;
  at_risk_students: AtRiskStudentDTO[];
  outliers: StatisticalOutlierDTO[];
  criterion_impacts: CriterionImpactDTO[];
  recommendations: string[];
  llm_available: boolean;
  llm_provider?: string | null;
  llm_model?: string | null;
}

export interface CourseInferResponse {
  preset: CoursePreset;
  detected_sheets: Array<
    { name?: string; sheet?: string; role?: string; [key: string]: unknown } | string
  >;
  sample_students: Array<Record<string, unknown>>;
  student_count: number;
  anomalies: FormulaAnomaly[];
  errors?: string[];
  warnings: string[];
  inference_notes: string[];
  extracted_documents: ExtractedDocumentPreview[];
}

export interface TelemetryState {
  windowWidth: number;
  windowHeight: number;
  dpr: number;
  containerWidth: number;
  containerTier: "Compact (<600px)" | "Medium (600-959px)" | "Expanded (>=960px)";
  lastProcessTimeMs: number | null;
  lastRoundTripMs: number | null;
  sseStatus: "connected" | "connecting" | "offline" | "reconnecting";
  lastSseEvent: string | null;
  gatewayOnline: boolean;
}
