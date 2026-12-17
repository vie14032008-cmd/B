"""Pydantic v2 DTOs and schemas shared across all QT06 microservices."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class AssessmentCriterion(BaseModel):
    key: str
    label: str
    component: Literal["QT", "CK"]
    weight_hp: float = Field(..., ge=0.0, le=1.0)
    weight_in_component: float = Field(..., ge=0.0, le=1.0)
    max_raw: float = 10.0
    scoring_mode: Literal["weighted_10", "additive"] = "weighted_10"
    clo_splits: dict[str, float] = Field(default_factory=dict)
    # Optional exact rational splits (numerator, denominator) per CLO for exact Decimal arithmetic
    clo_rational_splits: dict[str, tuple[int, int]] = Field(default_factory=dict)


class CloDefinition(BaseModel):
    code: str
    weight: float
    max_point: float
    description: str
    plo: str = ""
    pi: str = ""


class PloMapping(BaseModel):
    plo: str
    pi: str
    description: str
    evidence: str
    tool: str = "Rubric"
    standard: str = "Tối thiểu 70% người học đáp ứng"


class CoursePreset(BaseModel):
    code: str
    name: str
    english_name: str = ""
    credits: str = "3"
    total_hours: str = "45"
    version: str = "2026.1"
    qt_weight: float = 0.5
    ck_weight: float = 0.5
    has_ck: bool = True
    rounding_mode: Literal["mround_0.5", "round_0.1"] = "mround_0.5"
    individual_threshold: float = 0.60
    class_threshold: float = 0.70
    criteria: list[AssessmentCriterion]
    clos: list[CloDefinition]
    plo_mappings: list[PloMapping] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class FormulaAnomaly(BaseModel):
    code: str = "FORMULA_ANOMALY"
    severity: Literal["critical", "warning", "info"] = "warning"
    sheet: str
    cell: str
    message: str
    formula: Optional[str] = None
    expected_formula: Optional[str] = None
    details: dict[str, Any] = Field(default_factory=dict)


class ParsedStudentRecord(BaseModel):
    row_no: int
    student_id: str
    last_name: str
    first_name: str
    class_name: str = ""
    raw_scores: dict[str, Optional[float]] = Field(default_factory=dict)
    source_cells: dict[str, str] = Field(default_factory=dict)
    absent_fields: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    exempt_fields: list[str] = Field(default_factory=list)
    is_absent: bool = False
    excel_qt: Optional[float] = None
    excel_ck: Optional[float] = None
    excel_total: Optional[float] = None


class IngestionResult(BaseModel):
    course_code: str
    detected_course_code: Optional[str] = None
    class_code: str = ""
    group_code: str = "01"
    academic_year: str = "2026-2027"
    semester: str = "1A"
    lecturer_name: str = ""
    lecturer_code: str = ""
    source_filename: str = ""
    source_format: str = "xlsx"
    extracted_documents: list[dict[str, Any]] = Field(default_factory=list)
    students: list[ParsedStudentRecord] = Field(default_factory=list)
    anomalies: list[FormulaAnomaly] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    inferred_preset: Optional[CoursePreset] = None
    auto_inferred: bool = False
    inference_notes: list[str] = Field(default_factory=list)


class CourseInferResponse(BaseModel):
    preset: CoursePreset
    detected_sheets: list[dict[str, Any]] = Field(default_factory=list)
    sample_students: list[ParsedStudentRecord] = Field(default_factory=list)
    student_count: int = 0
    anomalies: list[FormulaAnomaly] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    inference_notes: list[str] = Field(default_factory=list)
    extracted_documents: list[dict[str, Any]] = Field(default_factory=list)


class StudentCloDetail(BaseModel):
    clo_code: str
    earned: float
    max_point: float
    pct: float
    threshold_point: float
    passed: bool
    status_label: Literal["Đạt", "Chưa đạt"]


class CalculatedStudentDTO(BaseModel):
    row_no: int
    student_id: str
    last_name: str
    first_name: str
    full_name: str = ""
    class_name: str = ""
    raw_scores: dict[str, Optional[float]] = Field(default_factory=dict)
    source_cells: dict[str, str] = Field(default_factory=dict)
    absent_fields: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    exempt_fields: list[str] = Field(default_factory=list)
    is_absent: bool = False
    excel_qt: Optional[float] = None
    excel_ck: Optional[float] = None
    excel_total: Optional[float] = None
    calc_qt_raw: Optional[float] = None
    calc_qt: Optional[float] = None
    calc_ck_raw: Optional[float] = None
    calc_ck: Optional[float] = None
    calc_total_raw: Optional[float] = None
    calc_total: Optional[float] = None
    calc_total_mround: Optional[float] = None
    letter_grade: str = "F"
    clo_scores: dict[str, float] = Field(default_factory=dict)
    clo_passed: dict[str, bool] = Field(default_factory=dict)
    clo_details: dict[str, StudentCloDetail] = Field(default_factory=dict)
    has_discrepancy: bool = False
    discrepancy_fields: list[str] = Field(default_factory=list)
    missing_excel_fields: list[str] = Field(default_factory=list)
    reconciliation_status: Literal[
        "full_match",
        "partial_missing_total",
        "partial_missing_excel",
        "discrepancy",
        "reconciled",
    ] = "full_match"
    reconciliation_label: str = "Khớp hoàn toàn"
    reconciled_values: dict[str, float] = Field(default_factory=dict)


class CloSummaryItem(BaseModel):
    clo_code: str
    max_point: float
    threshold_point: float
    passed: int
    sample_size: int
    rate: float
    rate_pct: float
    conclusion: str


class BatchSummaryDTO(BaseModel):
    total_students: int
    absent_count: int = 0
    missing_score_student_count: int = 0
    exempt_student_count: int = 0
    discrepancy_count: int = 0
    partial_reconciliation_count: int = 0
    full_match_count: int = 0
    individual_threshold_pct: float = 60.0
    class_threshold_pct: float = 70.0
    clos: dict[str, CloSummaryItem] = Field(default_factory=dict)
    grade_distribution: dict[str, int] = Field(default_factory=dict)
    average_score: float = 0.0


class FinalizeBatchRequest(BaseModel):
    confirm_missing_scores: bool = False
    missing_score_rule: str = ""


class ReconcileRequest(BaseModel):
    field_name: Literal["QT", "CK", "HP"]
    chosen_source: Literal["app", "excel", "custom"]
    custom_value: Optional[float] = None
    reason: str = Field(..., min_length=1)


class ReconcileDecisionDTO(BaseModel):
    id: int
    batch_id: int
    student_id: str
    field_name: str
    chosen_source: str
    chosen_value: float
    reason: str
    decided_by: str
    decided_at: str


class BatchListItemDTO(BaseModel):
    id: int
    course_code: str
    course_name: str
    class_code: str
    group_code: str
    academic_year: str
    semester: str
    lecturer_name: str
    owner_username: str
    faculty_code: str = "CNTT"
    department_code: str = "BM_KHDL"
    status: str
    source_filename: str
    student_count: int
    discrepancy_count: int
    anomaly_count: int
    created_at: str
    updated_at: str


class BatchDetailDTO(BatchListItemDTO):
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    anomalies: list[FormulaAnomaly] = Field(default_factory=list)
    extracted_documents: list[dict[str, Any]] = Field(default_factory=list)
    summary: BatchSummaryDTO
    students: list[CalculatedStudentDTO] = Field(default_factory=list)
    decisions: list[ReconcileDecisionDTO] = Field(default_factory=list)


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=1)
    email: str = ""
    role: Literal["lecturer", "dept_head", "faculty_admin"] = "lecturer"
    faculty_code: str = "CNTT"
    department_code: str = "BM_KHDL"


class UserDTO(BaseModel):
    username: str
    full_name: str
    email: str = ""
    role: Literal["lecturer", "dept_head", "faculty_admin", "qa_admin", "admin"] = "lecturer"
    faculty_code: str = "CNTT"
    faculty_name: str = "Khoa Công nghệ Thông tin"
    department_code: str = "BM_KHDL"
    department_name: str = "Bộ môn Khoa học dữ liệu & AI"
    allowed_courses: list[str] = Field(default_factory=list)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserDTO


class AgentChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)


class AgentAskRequest(BaseModel):
    batch_id: Optional[int] = None
    course_code: Optional[str] = None
    question: str = Field(..., min_length=1)
    history: list[AgentChatTurn] = Field(default_factory=list)
    user_role: str = "lecturer"
    username: str = ""
    department_code: str = ""
    faculty_code: str = ""


class AgentToolTrace(BaseModel):
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result_summary: str = ""


class AgentAskResponse(BaseModel):
    answer: str
    tool_traces: list[AgentToolTrace] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)
    engine_mode: str = "deterministic-offline"
    model_name: Optional[str] = None


class AtRiskStudentDTO(BaseModel):
    student_id: str
    full_name: str
    risk_level: Literal["high", "medium", "safe"]
    risk_score: int
    calc_qt: Optional[float] = None
    calc_ck: Optional[float] = None
    calc_total: Optional[float] = None
    letter_grade: str = ""
    failed_clos: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)


class StatisticalOutlierDTO(BaseModel):
    student_id: str
    full_name: str
    outlier_type: str
    calc_qt: Optional[float] = None
    calc_ck: Optional[float] = None
    calc_total: Optional[float] = None
    qt_ck_gap: Optional[float] = None
    z_score: float = 0.0
    explanation: str


class CriterionImpactDTO(BaseModel):
    criterion_code: str
    avg_score: float
    max_score: float
    avg_pct: float
    pearson_r: float
    below_60_count: int
    sample_size: int


class BatchAiInsightsDTO(BaseModel):
    batch_id: int
    course_code: str
    class_code: str
    total_students: int
    high_risk_count: int
    medium_risk_count: int
    safe_count: int
    outlier_count: int
    headline: str
    at_risk_students: list[AtRiskStudentDTO] = Field(default_factory=list)
    outliers: list[StatisticalOutlierDTO] = Field(default_factory=list)
    criterion_impacts: list[CriterionImpactDTO] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    llm_available: bool = False
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
