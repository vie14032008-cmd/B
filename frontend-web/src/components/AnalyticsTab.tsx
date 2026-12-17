import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  CustomModalLayout,
  Divider,
  Dropdown,
  FormField,
  Input,
  LinearProgressBar,
  Modal,
  RadioGroup,
  Search,
  SectionHelper,
  SegmentedToggle,
  StatisticsWidget,
  Table,
  TableToolbar,
  Text,
  Tooltip,
  listItemSelectBuilder,
} from "@wix/design-system";
import type { BadgeSkin, TableColumn } from "@wix/design-system";
import {
  Check,
  DocDownload,
  Download,
  InfoCircle,
  LockLocked,
  Sparkles,
} from "@wix/wix-ui-icons-common";
import type {
  BatchAiInsightsDTO,
  BatchDetailDTO,
  CalculatedStudentDTO,
  CoursePreset,
} from "../types/qt06";

interface AnalyticsTabProps {
  batch: BatchDetailDTO | null;
  coursePreset?: CoursePreset | null;
  aiInsights?: BatchAiInsightsDTO | null;
  busy: boolean;
  exportingKind?: string | null;
  onReconcile: (
    batchId: number | string,
    studentId: string,
    payload: {
      field_name: "QT" | "CK" | "HP";
      chosen_source: "app" | "excel" | "custom";
      custom_value?: number;
      reason: string;
    }
  ) => Promise<void>;
  onFinalize: (
    batchId: number | string,
    options?: { confirm_missing_scores?: boolean; missing_score_rule?: string }
  ) => Promise<void>;
  onExport: (batchId: number | string, kind: string) => Promise<void>;
  onGoWorkspace: () => void;
  onAskAiWithPrompt?: (prompt: string) => void;
}

const EXPORT_BUTTONS: Array<{ kind: string; label: string; primary?: boolean }> = [
  { kind: "zip", label: "Trọn bộ ZIP (5 Excel + 2 Word + 1 PDF)", primary: true },
  { kind: "tinh_clo", label: "TinhDiemCLO.xlsx" },
  { kind: "bm02b", label: "BM02b" },
  { kind: "bm04", label: "BM04" },
  { kind: "bm05ab", label: "BM05a,b" },
  { kind: "bm06", label: "BM06" },
  { kind: "rubric_docx", label: "Rubric.docx" },
  { kind: "rubric_pdf", label: "Rubric.pdf" },
  { kind: "so_theo_doi_docx", label: "Sổ theo dõi.docx" },
];

function getBatchStatusBadgeLabel(status: string): string {
  switch (status) {
    case "finalized":
      return "Đã chốt sổ";
    case "calculated":
      return "Đã tính điểm";
    case "reconciling":
      return "Cần đối soát";
    default:
      return "Nháp";
  }
}

function formatCompactNum(val: number | null | undefined, digits = 2): string {
  if (val === null || val === undefined || !Number.isFinite(val)) return "—";
  return String(Number(val.toFixed(digits)));
}

function resolveReconciliationBadge(row: CalculatedStudentDTO): {
  skin: BadgeSkin;
  label: string;
} {
  const status = row.reconciliation_status;
  if (status === "discrepancy") {
    return {
      skin: "warning",
      label: row.reconciliation_label || `Lệch ${row.discrepancy_fields.join(", ")}`,
    };
  }
  if (status === "reconciled") {
    return {
      skin: "success",
      label: row.reconciliation_label || "Đã đối soát",
    };
  }
  if (status === "partial_missing_total" || status === "partial_missing_excel") {
    return {
      skin: "warningLight",
      label:
        row.reconciliation_label ||
        "Khớp một phần – thiếu điểm học phần từ Excel",
    };
  }
  if (status === "full_match") {
    return {
      skin: "neutralSuccess",
      label: row.reconciliation_label || "Khớp hoàn toàn",
    };
  }
  // Fallback for offline snapshots without explicit reconciliation_status
  if (row.has_discrepancy) {
    return {
      skin: "warning",
      label: `Lệch ${row.discrepancy_fields.join(", ")}`,
    };
  }
  if (Object.keys(row.reconciled_values).length > 0) {
    return { skin: "success", label: "Đã đối soát" };
  }
  if (row.excel_total === null) {
    return {
      skin: "warningLight",
      label: "Khớp một phần – thiếu điểm học phần từ Excel",
    };
  }
  return { skin: "neutralSuccess", label: "Khớp hoàn toàn" };
}

export const AnalyticsTab: React.FC<AnalyticsTabProps> = ({
  batch,
  coursePreset = null,
  aiInsights = null,
  busy,
  exportingKind = null,
  onReconcile,
  onFinalize,
  onExport,
  onGoWorkspace,
  onAskAiWithPrompt,
}) => {
  const PAGE_SIZE = 50;
  const [filterMode, setFilterMode] = useState<"all" | "discrepancy">("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [pageIndex, setPageIndex] = useState(0);
  const [showAllRows, setShowAllRows] = useState(false);
  const [modalStudent, setModalStudent] = useState<CalculatedStudentDTO | null>(null);
  const [recField, setRecField] = useState<"QT" | "CK" | "HP">("HP");
  const [recSource, setRecSource] = useState<"app" | "excel" | "custom">("app");
  const [customVal, setCustomVal] = useState("");
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [formulaModalOpen, setFormulaModalOpen] = useState(false);
  const [formulaStudentId, setFormulaStudentId] = useState<string>("");
  const [confirmFinalizeOpen, setConfirmFinalizeOpen] = useState(false);
  const [finalizeRuleNote, setFinalizeRuleNote] = useState(
    "Xác nhận giữ nguyên xử lý hiện hành cho ô Thiếu điểm / Miễn (M) theo quy định học phần."
  );
  const tableSectionRef = useRef<HTMLDivElement | null>(null);

  const jumpToDiscrepancies = () => {
    setFilterMode("discrepancy");
    setPageIndex(0);
    requestAnimationFrame(() => {
      const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
      tableSectionRef.current?.scrollIntoView({
        behavior: reduce ? "auto" : "smooth",
        block: "start",
      });
    });
  };

  const cloList = useMemo(() => {
    if (!batch) return [];
    return Object.values(batch.summary.clos);
  }, [batch]);

  const missingOrExemptStudents = useMemo(() => {
    if (!batch) return [];
    return batch.students.filter(
      (st) => (st.missing_fields?.length ?? 0) > 0 || (st.exempt_fields?.length ?? 0) > 0
    );
  }, [batch]);

  const partialReconciliationCount = useMemo(() => {
    if (!batch) return 0;
    if (typeof batch.summary.partial_reconciliation_count === "number") {
      return batch.summary.partial_reconciliation_count;
    }
    return batch.students.filter(
      (st) =>
        st.reconciliation_status === "partial_missing_total" ||
        st.reconciliation_status === "partial_missing_excel" ||
        (!st.has_discrepancy && st.excel_total === null)
    ).length;
  }, [batch]);

  const defaultFormulaStudent = useMemo(() => {
    if (!batch || batch.students.length === 0) return null;
    // Prefer a student demonstrating dual rounding (e.g. QT=9, CK=8.5 -> 8.75 -> BM05a 8.8 vs TongHop_CLO 9.0)
    const dualRounding = batch.students.find(
      (st) =>
        st.calc_total !== null &&
        st.calc_total_mround !== null &&
        Math.abs(st.calc_total - st.calc_total_mround) > 0.01
    );
    return dualRounding ?? batch.students[0];
  }, [batch]);

  const selectedFormulaStudent = useMemo(() => {
    if (!batch || batch.students.length === 0) return null;
    return (
      batch.students.find((s) => s.student_id === formulaStudentId) ??
      defaultFormulaStudent
    );
  }, [batch, formulaStudentId, defaultFormulaStudent]);

  const openFormulaModalFor = (studentId?: string) => {
    setFormulaStudentId(studentId || defaultFormulaStudent?.student_id || "");
    setFormulaModalOpen(true);
  };

  const filteredStudents = useMemo(() => {
    if (!batch) return [];
    const q = searchQuery.trim().toLowerCase();
    return batch.students.filter((st) => {
      if (filterMode === "discrepancy" && !st.has_discrepancy) return false;
      if (!q) return true;
      return (
        st.student_id.toLowerCase().includes(q) ||
        st.full_name.toLowerCase().includes(q) ||
        `${st.last_name} ${st.first_name}`.toLowerCase().includes(q)
      );
    });
  }, [batch, filterMode, searchQuery]);

  useEffect(() => {
    setPageIndex(0);
    setShowAllRows(false);
  }, [batch?.id, filterMode, searchQuery]);

  const totalPages = Math.max(1, Math.ceil(filteredStudents.length / PAGE_SIZE));
  const safePage = Math.min(pageIndex, totalPages - 1);
  const visibleStudents = useMemo(() => {
    if (showAllRows || filteredStudents.length <= PAGE_SIZE) {
      return filteredStudents;
    }
    const start = safePage * PAGE_SIZE;
    return filteredStudents.slice(start, start + PAGE_SIZE);
  }, [filteredStudents, safePage, showAllRows]);

  if (!batch) {
    return (
      <Card>
        <Card.Content>
          <Box direction="vertical" gap="SP2" align="center" padding="SP6">
            <Text size="medium" weight="bold">
              Chưa chọn Batch nào để phân tích
            </Text>
            <Text size="small" secondary>
              Hãy sang Không gian Giảng viên để nạp tệp Excel/ZIP hoặc kích hoạt 1 bộ dữ liệu Demo.
            </Text>
            <Button onClick={onGoWorkspace}>Về Không gian Giảng viên</Button>
          </Box>
        </Card.Content>
      </Card>
    );
  }

  const indThresholdPct = batch.summary.individual_threshold_pct ?? Math.round((coursePreset?.individual_threshold ?? 0.6) * 100);
  const clsThresholdPct = batch.summary.class_threshold_pct ?? Math.round((coursePreset?.class_threshold ?? 0.7) * 100);
  const cloPassCount = cloList.filter((c) => c.rate_pct >= clsThresholdPct).length;
  const gradeOrder = ["A", "B+", "B", "C+", "C", "D+", "D", "F+", "F"];
  const totalDistCount = Math.max(1, batch.summary.total_students);

  const openReconcileModal = (st: CalculatedStudentDTO) => {
    const defaultField = (st.discrepancy_fields[0] as "QT" | "CK" | "HP") || "HP";
    setModalStudent(st);
    setRecField(defaultField);
    setRecSource("app");
    setCustomVal(String(st.calc_total ?? ""));
    setReason("");
    setReasonError(null);
  };

  const handleSaveReconcile = async () => {
    if (!modalStudent) return;
    if (!reason.trim()) {
      setReasonError("Bắt buộc nhập lý do đối soát trước khi lưu (QT06 Audit Trail).");
      return;
    }
    let parsedCustom: number | undefined;
    if (recSource === "custom") {
      parsedCustom = Number.parseFloat(customVal);
      if (!Number.isFinite(parsedCustom) || parsedCustom < 0 || parsedCustom > 10) {
        setReasonError("Giá trị tùy chỉnh phải là số trong thang [0, 10].");
        return;
      }
    }
    await onReconcile(batch.id, modalStudent.student_id, {
      field_name: recField,
      chosen_source: recSource,
      custom_value: parsedCustom,
      reason: reason.trim(),
    });
    setModalStudent(null);
  };

  const handleFinalizeClick = () => {
    if (missingOrExemptStudents.length > 0) {
      setConfirmFinalizeOpen(true);
      return;
    }
    void onFinalize(batch.id);
  };

  const studentColumns: TableColumn<CalculatedStudentDTO>[] = [
    {
      title: "#",
      width: "28px",
      render: (row) => <Text size="tiny">{row.row_no}</Text>,
    },
    {
      title: "MSSV & Họ tên",
      width: "142px",
      render: (row) => {
        const missingList = row.missing_fields ?? [];
        const exemptList = row.exempt_fields ?? [];
        return (
          <Box direction="vertical" gap="3px">
            <Box direction="horizontal" gap="SP1" verticalAlign="middle" flexWrap="wrap">
              <Text size="small" weight="bold">
                {row.student_id}
              </Text>
              {row.is_absent && (
                <Badge size="tiny" skin="danger" uppercase={false}>
                  Vắng (V)
                </Badge>
              )}
              {missingList.length > 0 && (
                <Tooltip content={`Thiếu điểm (ô trống, khác điểm 0 hợp lệ): ${missingList.join(", ")}`}>
                  <Badge size="tiny" skin="warning" uppercase={false}>
                    Thiếu điểm ({missingList.length})
                  </Badge>
                </Tooltip>
              )}
              {exemptList.length > 0 && (
                <Tooltip content={`Miễn đánh giá (M): ${exemptList.join(", ")}`}>
                  <Badge size="tiny" skin="neutralStandard" uppercase={false}>
                    Miễn (M)
                  </Badge>
                </Tooltip>
              )}
            </Box>
            <Text size="tiny" secondary ellipsis>
              {row.full_name || `${row.last_name} ${row.first_name}`}
            </Text>
          </Box>
        );
      },
    },
    {
      title: "Ô nguồn",
      width: "76px",
      render: (row) => {
        const entries = Object.entries(row.source_cells);
        const missingSet = new Set(row.missing_fields ?? []);
        const absentSet = new Set(row.absent_fields ?? []);
        const exemptSet = new Set(row.exempt_fields ?? []);
        const preview = entries
          .slice(0, 1)
          .map(([k, v]) => `${k}:${v}`)
          .join(" · ");
        const fullTrace = entries
          .map(([k, v]) => {
            let valLabel: string;
            if (missingSet.has(k)) valLabel = "Thiếu điểm (ô trống)";
            else if (exemptSet.has(k)) valLabel = "Miễn (M)";
            else if (absentSet.has(k)) valLabel = "Vắng (quy đổi 0)";
            else valLabel = String(row.raw_scores[k] ?? "Thiếu điểm");
            return `${k}=${valLabel} (${v})`;
          })
          .join(" | ");
        return (
          <Tooltip content={fullTrace || "Không có vị trí ô nguồn"} maxWidth={420}>
            <Box direction="horizontal" gap="SP1" verticalAlign="middle">
              <InfoCircle />
              <Text size="tiny" ellipsis>
                {preview || "—"}
              </Text>
            </Box>
          </Tooltip>
        );
      },
    },
    {
      title: "QT",
      width: "62px",
      render: (row) => (
        <Box direction="vertical">
          <Text size="small" weight="bold">
            {row.reconciled_values.QT ?? row.calc_qt ?? "—"}
          </Text>
          <Text size="tiny" secondary>
            XL: {row.excel_qt ?? "—"}
          </Text>
        </Box>
      ),
    },
    {
      title: "CK",
      width: "62px",
      render: (row) => (
        <Box direction="vertical">
          <Text size="small" weight="bold">
            {row.reconciled_values.CK ?? row.calc_ck ?? "—"}
          </Text>
          <Text size="tiny" secondary>
            XL: {row.excel_ck ?? "—"}
          </Text>
        </Box>
      ),
    },
    {
      title: "HP & Chữ",
      width: "90px",
      render: (row) => (
        <Box direction="horizontal" gap="4px" verticalAlign="middle">
          <Box direction="vertical">
            <Text size="small" weight="bold">
              {row.reconciled_values.HP ?? row.calc_total ?? "—"}
            </Text>
            <Text size="tiny" secondary>
              XL: {row.excel_total ?? "Chưa có"}
            </Text>
          </Box>
          <Badge
            size="small"
            skin={row.letter_grade.startsWith("F") ? "danger" : "neutralSuccess"}
            uppercase={false}
          >
            {row.letter_grade}
          </Badge>
        </Box>
      ),
    },
    {
      title: `Kết quả từng CLO (Ngưỡng SV ≥${indThresholdPct}%)`,
      width: "260px",
      render: (row) => (
        <Box direction="horizontal" gap="4px" flexWrap="wrap">
          {cloList.map((cloMeta) => {
            const detail = row.clo_details?.[cloMeta.clo_code];
            const earned = detail ? detail.earned : (row.clo_scores[cloMeta.clo_code] ?? 0);
            const maxPt = detail ? detail.max_point : cloMeta.max_point;
            const pct =
              detail !== undefined
                ? detail.pct
                : maxPt > 0
                  ? Math.round((earned / maxPt) * 1000) / 10
                  : 0;
            const passed = detail ? detail.passed : Boolean(row.clo_passed[cloMeta.clo_code]);
            const statusLabel = detail?.status_label || (passed ? "Đạt" : "Chưa đạt");
            return (
              <Tooltip
                key={cloMeta.clo_code}
                content={`${cloMeta.clo_code}: ${formatCompactNum(earned)} / ${formatCompactNum(maxPt)} điểm (${pct}%) · Ngưỡng cá nhân: ≥${formatCompactNum(cloMeta.threshold_point)}đ (${indThresholdPct}%) · Kết quả: ${statusLabel}`}
              >
                <Badge
                  size="tiny"
                  skin={passed ? "neutralSuccess" : "danger"}
                  uppercase={false}
                >
                  {cloMeta.clo_code}: {formatCompactNum(earned)}/{formatCompactNum(maxPt)} ({pct}%) · {statusLabel}
                </Badge>
              </Tooltip>
            );
          })}
        </Box>
      ),
    },
    {
      title: "Đối soát & Công thức",
      width: "200px",
      align: "end",
      render: (row) => {
        const rec = resolveReconciliationBadge(row);
        const pillVariant =
          rec.skin === "warning"
            ? "discrepancy"
            : rec.skin === "success"
              ? "reconciled"
              : rec.skin === "warningLight"
                ? "partial"
                : "full";
        return (
          <Box direction="vertical" gap="4px" align="right">
            <span className={`qt06-status-pill qt06-status-pill--${pillVariant}`}>
              {rec.label}
            </span>
            <Box direction="horizontal" gap="SP1" align="right" verticalAlign="middle">
              <Button
                size="tiny"
                priority="secondary"
                onClick={() => openFormulaModalFor(row.student_id)}
              >
                Công thức
              </Button>
              <Button
                size="tiny"
                priority={row.has_discrepancy ? "primary" : "secondary"}
                disabled={batch.status === "finalized"}
                onClick={() => openReconcileModal(row)}
              >
                Đối soát
              </Button>
            </Box>
          </Box>
        );
      },
    },
  ];

  return (
    <Box direction="vertical" gap="SP4" className="qt06-responsive-container">
      {/* Batch Header + Finalize + Export Bar */}
      <Card>
        <Card.Header
          title={`${batch.course_code} — ${batch.course_name} (Lớp ${batch.class_code})`}
          subtitle={`Nguồn: ${batch.source_filename} · Đợt #${batch.id}`}
          suffix={
            <Box direction="horizontal" gap="SP2" verticalAlign="middle" flexWrap="wrap">
              <Badge
                skin={batch.status === "finalized" ? "success" : "standard"}
                uppercase={false}
              >
                {getBatchStatusBadgeLabel(batch.status)}
              </Badge>
              <Button
                size="small"
                priority="secondary"
                prefixIcon={<InfoCircle />}
                onClick={() => openFormulaModalFor()}
              >
                Xem công thức
              </Button>
              <Button
                size="small"
                prefixIcon={batch.status === "finalized" ? <Check /> : <LockLocked />}
                disabled={busy || batch.status === "finalized"}
                onClick={handleFinalizeClick}
              >
                {batch.status === "finalized" ? "Đã Chốt Sổ Điểm" : "Chốt Hồ Sơ Điểm"}
              </Button>
            </Box>
          }
        />
        <Card.Divider />
        <Card.Content>
          <Box direction="vertical" gap="SP2">
            <Text size="small" weight="bold">
              Xuất Trọn Bộ Hồ Sơ QT06 (5 Excel + 2 Word + 1 PDF)
            </Text>
            <Box direction="horizontal" gap="SP1" flexWrap="wrap">
              {EXPORT_BUTTONS.map((btn) => (
                <Button
                  key={btn.kind}
                  size="small"
                  priority={btn.primary ? "primary" : "secondary"}
                  prefixIcon={btn.primary ? <Download /> : <DocDownload />}
                  disabled={exportingKind !== null}
                  onClick={() => void onExport(batch.id, btn.kind)}
                >
                  {exportingKind === btn.kind ? "Đang tạo tệp..." : btn.label}
                </Button>
              ))}
            </Box>
          </Box>
        </Card.Content>
      </Card>

      {/* Formula Anomaly & Validation SectionHelper Alerts */}
      {batch.anomalies.map((anom, idx) => (
        <SectionHelper
          key={idx}
          skin={anom.severity === "critical" ? "danger" : anom.severity === "warning" ? "warning" : "standard"}
          title={`${anom.code}: ${anom.sheet}!${anom.cell}`}
          fullWidth
        >
          <Box direction="vertical" gap="SP1">
            <Text size="small">{anom.message}</Text>
            {anom.formula && (
              <Text size="tiny">
                Công thức Excel hiện tại: <code>{anom.formula}</code>
                {anom.expected_formula ? (
                  <>
                    {" "}
                    | Đúng chuẩn: <code>{anom.expected_formula}</code>
                  </>
                ) : null}
              </Text>
            )}
          </Box>
        </SectionHelper>
      ))}

      {missingOrExemptStudents.length > 0 && batch.status !== "finalized" && (
        <SectionHelper
          skin="warning"
          title={`Có ${missingOrExemptStudents.length} sinh viên có ô "Thiếu điểm" (ô trống) hoặc "Miễn (M)" — cần xác nhận trước khi chốt`}
          fullWidth
        >
          Hệ thống phân biệt rõ điểm <strong>0</strong> hợp lệ với ô trống (<strong>Thiếu điểm</strong>).
          Vui lòng bổ sung điểm hoặc bấm <strong>Chốt Hồ Sơ Điểm</strong> để xác nhận quy tắc xử lý tường minh.
        </SectionHelper>
      )}

      {partialReconciliationCount > 0 && (
        <SectionHelper
          skin="standard"
          title={`Đối soát một phần (${partialReconciliationCount}/${batch.students.length} SV): Thiếu điểm học phần từ Excel`}
          actionText="Xem công thức làm tròn"
          onAction={() => openFormulaModalFor()}
          fullWidth
        >
          Tệp Excel đầu vào chỉ có cột điểm QT và CK (chưa có cột điểm học phần HP), nên trạng thái đối soát
          được ghi nhận là <strong>Khớp một phần – thiếu điểm học phần từ Excel</strong> thay vì &ldquo;Khớp hoàn toàn&rdquo;.
        </SectionHelper>
      )}

      {batch.warnings.length > 0 && (
        <SectionHelper skin="warning" title="Cảnh báo kiểm tra dữ liệu" fullWidth>
          <Box direction="vertical" gap="SP1">
            {batch.warnings.map((w, i) => (
              <Text key={i} size="small">
                • {w}
              </Text>
            ))}
          </Box>
        </SectionHelper>
      )}

      {batch.summary.discrepancy_count > 0 && batch.status !== "finalized" && (
        <SectionHelper
          skin="warning"
          title={`Còn ${batch.summary.discrepancy_count} sinh viên có điểm chênh lệch cần đối soát trước khi chốt`}
          actionText="Đi tới dòng lệch"
          onAction={jumpToDiscrepancies}
          fullWidth
        >
          Hệ thống đã đánh dấu sẵn các dòng có khác biệt giữa điểm tính lại và tệp Excel giảng viên để bạn duyệt nhanh.
        </SectionHelper>
      )}

      {/* KPI StatisticsWidget */}
      <Card hideOverflow>
        <div className="qt06-table-scroll">
          <StatisticsWidget
            items={[
              {
                value: String(batch.summary.total_students),
                description: "Tổng sinh viên",
                descriptionInfo: `Vắng (V): ${batch.summary.absent_count} SV · Thiếu điểm: ${batch.summary.missing_score_student_count ?? 0} SV`,
              },
              {
                value: batch.summary.average_score.toFixed(2),
                description: "Điểm TB Học phần",
                descriptionInfo: "BM05a: ROUND(..., 1) · TongHop_CLO: MROUND(..., 0.5)",
              },
              {
                value: `${cloPassCount}/${cloList.length}`,
                description: `CLO đạt ngưỡng lớp ≥${clsThresholdPct}%`,
                descriptionInfo: `Ngưỡng cá nhân SV ≥${indThresholdPct}% điểm tối đa CLO · Ngưỡng lớp ≥${clsThresholdPct}% SV đạt`,
              },
              {
                value: String(batch.summary.discrepancy_count),
                description: "Sinh viên chênh lệch",
                descriptionInfo:
                  partialReconciliationCount > 0
                    ? `${partialReconciliationCount} SV khớp một phần (thiếu HP từ Excel)`
                    : "Khác biệt giữa hệ thống tính và tệp Excel giảng viên",
              },
            ]}
          />
        </div>
      </Card>

      {/* CLO Achievement Bars + Grade Distribution */}
      <div className="qt06-grid-2col">
        <Card>
          <Card.Header
            title={`Mức độ Đạt Chuẩn Đầu Ra (Ngưỡng lớp ≥ ${clsThresholdPct}%)`}
            subtitle={`Phân tách 2 ngưỡng QT06: Cá nhân ≥ ${indThresholdPct}% điểm tối đa CLO · Lớp ≥ ${clsThresholdPct}% sinh viên đạt`}
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP4">
              <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                <Badge size="small" skin="standard" uppercase={false}>
                  Ngưỡng cá nhân (SV): ≥ {indThresholdPct}% điểm tối đa CLO
                </Badge>
                <Badge size="small" skin="neutralSuccess" uppercase={false}>
                  Ngưỡng lớp (Học phần): ≥ {clsThresholdPct}% SV đạt ngưỡng cá nhân
                </Badge>
              </Box>
              {cloList.map((clo) => {
                const meets = clo.rate_pct >= clsThresholdPct;
                return (
                  <Box key={clo.clo_code} direction="vertical" gap="SP2">
                    <Box direction="horizontal" align="space-between" verticalAlign="middle" gap="SP1" flexWrap="wrap">
                      <Text size="small" weight="bold">
                        {clo.clo_code} (Tối đa {formatCompactNum(clo.max_point)}đ · Ngưỡng SV ≥{formatCompactNum(clo.threshold_point)}đ [{indThresholdPct}%])
                      </Text>
                      <Badge skin={meets ? "success" : "warning"} uppercase={false}>
                        {clo.passed}/{clo.sample_size} SV ({clo.rate_pct}%) · {clo.conclusion}
                      </Badge>
                    </Box>
                    <div className="qt06-clo-bar-wrap">
                      <span className="qt06-clo-threshold-70" aria-hidden="true" />
                      <LinearProgressBar
                        value={clo.rate_pct}
                        max={100}
                        skin={meets ? "success" : "warning"}
                        showProgressIndication
                      />
                    </div>
                  </Box>
                );
              })}
            </Box>
          </Card.Content>
        </Card>

        <Card>
          <Card.Header
            title="Phân bố Điểm Chữ Học Phần (A .. F)"
            subtitle="Biểu đồ trực quan & tỉ lệ quy đổi thang điểm chữ theo quy chế đào tạo"
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP3">
              <div
                className="qt06-grade-chart"
                role="img"
                aria-label={`Biểu đồ phân bố điểm chữ: ${gradeOrder
                  .map((g) => `${g} ${batch.summary.grade_distribution[g] ?? 0} SV`)
                  .join(", ")}`}
              >
                {gradeOrder.map((g) => {
                  const cnt = batch.summary.grade_distribution[g] ?? 0;
                  const maxCnt = Math.max(
                    1,
                    ...gradeOrder.map((code) => batch.summary.grade_distribution[code] ?? 0)
                  );
                  const barHeight = cnt === 0 ? 4 : Math.max(10, Math.round((cnt / maxCnt) * 68));
                  const barClass =
                    cnt === 0
                      ? "is-zero"
                      : g.startsWith("F")
                        ? "is-fail"
                        : g === "A" || g === "B+"
                          ? "is-high"
                          : "";
                  return (
                    <div key={g} className="qt06-grade-col" title={`${g}: ${cnt} SV`}>
                      <span className="qt06-grade-col__cnt">{cnt}</span>
                      <span
                        className={`qt06-grade-col__bar ${barClass}`}
                        style={{ height: `${barHeight}px` }}
                      />
                      <span className="qt06-grade-col__lbl">{g}</span>
                    </div>
                  );
                })}
              </div>

              <Box direction="vertical" gap="SP1">
                {gradeOrder.map((g) => {
                  const cnt = batch.summary.grade_distribution[g] ?? 0;
                  const pct = Math.round((cnt / totalDistCount) * 100);
                  return (
                    <Box
                      key={g}
                      direction="horizontal"
                      verticalAlign="middle"
                      gap="SP2"
                    >
                      <Box width="44px">
                        <Badge
                          size="small"
                          skin={g.startsWith("F") ? "danger" : g === "A" ? "success" : "neutralStandard"}
                          uppercase={false}
                        >
                          {g}
                        </Badge>
                      </Box>
                      <Box flexGrow={1}>
                        <LinearProgressBar
                          value={pct}
                          max={100}
                          skin={g.startsWith("F") ? "warning" : "standard"}
                        />
                      </Box>
                      <Box width="86px">
                        <Text size="tiny">
                          {cnt} SV ({pct}%)
                        </Text>
                      </Box>
                    </Box>
                  );
                })}
              </Box>
            </Box>
          </Card.Content>
        </Card>
      </div>

      {/* AI Risk Clustering, Statistical Outliers & Pearson Correlation Card */}
      {aiInsights && (
        <Card>
          <Card.Header
            title="AI Phân tích Rủi ro, Điểm bất thường & Tương quan CLO"
            subtitle={aiInsights.headline}
            suffix={
              <Box direction="horizontal" gap="SP1" verticalAlign="middle" flexWrap="wrap">
                <Badge skin={aiInsights.llm_available ? "success" : "premium"} uppercase={false}>
                  {aiInsights.llm_available
                    ? `LLM: ${aiInsights.llm_model || aiInsights.llm_provider}`
                    : "AI Thống kê Nội bộ (Z-score · Pearson)"}
                </Badge>
                {onAskAiWithPrompt && (
                  <Button
                    size="small"
                    priority="secondary"
                    prefixIcon={<Sparkles />}
                    onClick={() =>
                      onAskAiWithPrompt(
                        `Phân tích sâu rủi ro sinh viên yếu, điểm bất thường Z-score của lớp ${batch.course_code} (${batch.class_code}) và đề xuất kế hoạch phụ đạo 2 tuần.`
                      )
                    }
                  >
                    Nhờ Trợ lý AI soạn phụ đạo
                  </Button>
                )}
              </Box>
            }
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP3">
              {/* 4-tier Risk & Outlier Summary Strip */}
              <Box direction="horizontal" gap="SP2" flexWrap="wrap" verticalAlign="middle">
                <Badge skin={aiInsights.high_risk_count > 0 ? "danger" : "neutralLight"} uppercase={false}>
                  Nguy cơ cao: {aiInsights.high_risk_count} SV
                </Badge>
                <Badge skin={aiInsights.medium_risk_count > 0 ? "warning" : "neutralLight"} uppercase={false}>
                  Cần theo dõi: {aiInsights.medium_risk_count} SV
                </Badge>
                <Badge skin="success" uppercase={false}>
                  An toàn: {aiInsights.safe_count} SV
                </Badge>
                <Badge skin={aiInsights.outlier_count > 0 ? "warningLight" : "neutralLight"} uppercase={false}>
                  Bất thường QT–CK / Z-score: {aiInsights.outlier_count} SV
                </Badge>
              </Box>

              <div className="qt06-grid-2col">
                {/* At-risk students */}
                <Box direction="vertical" gap="SP2" padding="SP2" backgroundColor="D70" borderRadius="8px">
                  <Text size="small" weight="bold">
                    Nhóm Sinh viên Cần Ưu tiên Hỗ trợ ({aiInsights.at_risk_students.length})
                  </Text>
                  {aiInsights.at_risk_students.length === 0 ? (
                    <Text size="tiny" secondary>
                      Không có sinh viên nào thuộc nhóm nguy cơ cao hoặc cần theo dõi.
                    </Text>
                  ) : (
                    <Box direction="vertical" gap="SP1">
                      {aiInsights.at_risk_students.slice(0, 5).map((st) => (
                        <Box
                          key={st.student_id}
                          direction="horizontal"
                          align="space-between"
                          verticalAlign="middle"
                          gap="SP1"
                          flexWrap="wrap"
                        >
                          <Text size="tiny">
                            <strong>{st.student_id}</strong> {st.full_name} — {st.reasons.slice(0, 2).join("; ")}
                          </Text>
                          <Badge
                            size="tiny"
                            skin={st.risk_level === "high" ? "danger" : "warning"}
                            uppercase={false}
                          >
                            Rủi ro {st.risk_score}/100
                          </Badge>
                        </Box>
                      ))}
                    </Box>
                  )}
                </Box>

                {/* Bottleneck criteria + Outliers */}
                <Box direction="vertical" gap="SP2" padding="SP2" backgroundColor="D70" borderRadius="8px">
                  <Text size="small" weight="bold">
                    Tương quan Tiêu chí ↔ Điểm HP (Pearson r) &amp; Bất thường
                  </Text>
                  {aiInsights.criterion_impacts.length > 0 && (
                    <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                      {aiInsights.criterion_impacts.slice(0, 5).map((c) => (
                        <Badge
                          key={c.criterion_code}
                          size="tiny"
                          skin={c.avg_pct < 60 ? "danger" : c.avg_pct < 75 ? "warning" : "neutralStandard"}
                          uppercase={false}
                        >
                          {c.criterion_code}: TB {c.avg_pct}% · r={c.pearson_r >= 0 ? `+${c.pearson_r}` : c.pearson_r}
                        </Badge>
                      ))}
                    </Box>
                  )}
                  {aiInsights.outliers.length > 0 ? (
                    <Box direction="vertical" gap="SP1">
                      {aiInsights.outliers.slice(0, 3).map((o) => (
                        <Text key={o.student_id} size="tiny">
                          • <strong>{o.student_id}</strong> ({o.full_name}): {o.explanation}
                        </Text>
                      ))}
                    </Box>
                  ) : (
                    <Text size="tiny" secondary>
                      Không phát hiện điểm lệch QT–CK bất thường hoặc ngoại lai Z-score.
                    </Text>
                  )}
                </Box>
              </div>

              {aiInsights.recommendations.length > 0 && (
                <Box direction="vertical" gap="SP1">
                  {aiInsights.recommendations.map((rec, i) => (
                    <Text key={i} size="tiny" secondary>
                      • {rec}
                    </Text>
                  ))}
                </Box>
              )}
            </Box>
          </Card.Content>
        </Card>
      )}

      {/* Student Score Table + Filter + Source Cell Traceability */}
      <div ref={tableSectionRef}>
      <Card hideOverflow>
        <Table data={visibleStudents} columns={studentColumns}>
          <TableToolbar>
            <TableToolbar.ItemGroup position="start">
              <TableToolbar.Title>
                Bảng điểm &amp; Đối soát ({filteredStudents.length}/{batch.students.length})
              </TableToolbar.Title>
            </TableToolbar.ItemGroup>
          </TableToolbar>
          <Box
            padding="SP2 SP3"
            direction="horizontal"
            gap="SP2"
            flexWrap="wrap"
            align="space-between"
            verticalAlign="middle"
          >
            <Box direction="horizontal" gap="SP1" flexWrap="wrap">
              <Button
                size="small"
                priority={filterMode === "all" ? "primary" : "secondary"}
                onClick={() => setFilterMode("all")}
              >
                Tất cả ({batch.students.length})
              </Button>
              <Button
                size="small"
                priority={filterMode === "discrepancy" ? "primary" : "secondary"}
                onClick={() => setFilterMode("discrepancy")}
              >
                Chênh lệch ({batch.students.filter((s) => s.has_discrepancy).length})
              </Button>
            </Box>
            <Box width="100%" maxWidth="280px" minWidth="180px">
              <Search
                size="small"
                placeholder="Tìm MSSV hoặc họ tên..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onClear={() => setSearchQuery("")}
              />
            </Box>
          </Box>
          <div className="qt06-table-scroll qt06-table-scroll--students">
            <Table.Content />
          </div>
          {filteredStudents.length > PAGE_SIZE && (
            <Box
              padding="SP2 SP3"
              direction="horizontal"
              align="space-between"
              verticalAlign="middle"
              flexWrap="wrap"
              gap="SP2"
            >
              <Text size="tiny" secondary>
                {showAllRows
                  ? `Đang hiển thị toàn bộ ${filteredStudents.length} sinh viên`
                  : `Trang ${safePage + 1}/${totalPages} (${safePage * PAGE_SIZE + 1}–${Math.min(
                      filteredStudents.length,
                      (safePage + 1) * PAGE_SIZE
                    )} / ${filteredStudents.length} sinh viên)`}
              </Text>
              <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                {!showAllRows && (
                  <>
                    <Button
                      size="tiny"
                      priority="secondary"
                      disabled={safePage === 0}
                      onClick={() => setPageIndex((p) => Math.max(0, p - 1))}
                    >
                      Trang trước
                    </Button>
                    <Button
                      size="tiny"
                      priority="secondary"
                      disabled={safePage >= totalPages - 1}
                      onClick={() => setPageIndex((p) => Math.min(totalPages - 1, p + 1))}
                    >
                      Trang sau
                    </Button>
                  </>
                )}
                <Button
                  size="tiny"
                  priority="secondary"
                  onClick={() => setShowAllRows((v) => !v)}
                >
                  {showAllRows ? "Phân trang (50 SV)" : `Hiện tất cả (${filteredStudents.length})`}
                </Button>
              </Box>
            </Box>
          )}
        </Table>
      </Card>
      </div>

      {/* Reconciliation Decision History */}
      {batch.decisions.length > 0 && (
        <Card>
          <Card.Header
            title="Nhật ký Quyết định Đối soát"
            subtitle="Ghi nhận đầy đủ người quyết định, giá trị chọn và lý do"
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP2">
              {batch.decisions.map((d) => (
                <Box
                  key={d.id}
                  padding="SP2"
                  backgroundColor="D70"
                  borderRadius="6px"
                  direction="horizontal"
                  align="space-between"
                  flexWrap="wrap"
                  gap="SP2"
                >
                  <Text size="small">
                    <strong>SV {d.student_id}</strong> · Cột <strong>{d.field_name}</strong> → Chọn{" "}
                    <Badge size="tiny" skin="standard" uppercase={false}>
                      {d.chosen_source}: {d.chosen_value}
                    </Badge>
                  </Text>
                  <Text size="small" secondary>
                    Lý do: {d.reason} ({d.decided_by})
                  </Text>
                </Box>
              ))}
            </Box>
          </Card.Content>
        </Card>
      )}

      {/* Reconciliation Modal + CustomModalLayout */}
      <Modal
        isOpen={Boolean(modalStudent)}
        onRequestClose={() => setModalStudent(null)}
        shouldCloseOnOverlayClick
        contentLabel="Đối soát điểm sinh viên"
      >
        {modalStudent && (
          <CustomModalLayout
            title={`Đối soát điểm — ${modalStudent.student_id}`}
            subtitle={`${modalStudent.full_name || `${modalStudent.last_name} ${modalStudent.first_name}`} · Lớp ${batch.class_code}`}
            primaryButtonText="Lưu quyết định đối soát"
            secondaryButtonText="Hủy"
            onCloseButtonClick={() => setModalStudent(null)}
            primaryButtonOnClick={() => void handleSaveReconcile()}
            secondaryButtonOnClick={() => setModalStudent(null)}
            footnote="Mọi quyết định đối soát bắt buộc có lý do để lưu Audit Trail khi kiểm định ĐBCL."
            content={
              <Box direction="vertical" gap="SP3">
                <div className="qt06-formula-box">
                  <Box direction="vertical" gap="SP1">
                    <Text size="tiny" weight="bold">
                      Trạng thái đối soát: {resolveReconciliationBadge(modalStudent).label}
                    </Text>
                    <Text size="tiny">
                      Điểm HP gốc chưa làm tròn:{" "}
                      <strong>
                        {formatCompactNum(
                          modalStudent.calc_total_raw ??
                            (modalStudent.calc_qt !== null && modalStudent.calc_ck !== null
                              ? modalStudent.calc_qt * (coursePreset?.qt_weight ?? 0.5) +
                                modalStudent.calc_ck * (coursePreset?.ck_weight ?? 0.5)
                              : modalStudent.calc_qt),
                          2
                        )}
                      </strong>{" "}
                      → <strong>BM05a</strong> (<code>ROUND(..., 1)</code>):{" "}
                      <strong>{modalStudent.calc_total ?? "—"}</strong> ·{" "}
                      <strong>TongHop_CLO</strong> (<code>MROUND(..., 0.5)</code>):{" "}
                      <strong>{modalStudent.calc_total_mround ?? "—"}</strong>
                    </Text>
                  </Box>
                </div>

                <FormField label="Chọn thành phần điểm đối soát">
                  <SegmentedToggle
                    size="small"
                    selected={recField}
                    onClick={(_, v) => setRecField(v as "QT" | "CK" | "HP")}
                  >
                    <SegmentedToggle.Button value="QT">
                      QT (App: {modalStudent.calc_qt ?? "—"} / Excel: {modalStudent.excel_qt ?? "—"})
                    </SegmentedToggle.Button>
                    <SegmentedToggle.Button value="CK">
                      CK (App: {modalStudent.calc_ck ?? "—"} / Excel: {modalStudent.excel_ck ?? "—"})
                    </SegmentedToggle.Button>
                    <SegmentedToggle.Button value="HP">
                      HP (App: {modalStudent.calc_total ?? "—"} / Excel: {modalStudent.excel_total ?? "Chưa có"})
                    </SegmentedToggle.Button>
                  </SegmentedToggle>
                </FormField>

                <FormField label="Chọn nguồn điểm chuẩn">
                  <RadioGroup
                    value={recSource}
                    onChange={(v) => setRecSource(v as "app" | "excel" | "custom")}
                  >
                    <RadioGroup.Radio value="app">
                      Dùng điểm Hệ thống QT06 tính (Decimal chuẩn xác)
                    </RadioGroup.Radio>
                    <RadioGroup.Radio value="excel">
                      Giữ nguyên điểm từ tệp Excel gốc
                    </RadioGroup.Radio>
                    <RadioGroup.Radio value="custom">
                      Nhập giá trị điều chỉnh thủ công
                    </RadioGroup.Radio>
                  </RadioGroup>
                </FormField>

                {recSource === "custom" && (
                  <FormField label="Giá trị điều chỉnh (0.0 – 10.0)" required>
                    <Input
                      value={customVal}
                      onChange={(e) => setCustomVal(e.target.value)}
                      placeholder="Ví dụ: 9.0"
                    />
                  </FormField>
                )}

                <Divider />

                <FormField
                  label="Lý do đối soát (Bắt buộc)"
                  required
                  status={reasonError ? "error" : undefined}
                  statusMessage={reasonError ?? undefined}
                >
                  <Input
                    value={reason}
                    onChange={(e) => {
                      setReason(e.target.value);
                      if (e.target.value.trim()) setReasonError(null);
                    }}
                    placeholder="Ví dụ: Theo chuẩn MROUND 0.5 của TongHop_CLO / Đã sửa lỗi công thức L10"
                  />
                </FormField>
              </Box>
            }
          />
        )}
      </Modal>

      {/* Formula & Rounding Verification Modal ("Xem công thức" — Item 05) */}
      <Modal
        isOpen={formulaModalOpen}
        onRequestClose={() => setFormulaModalOpen(false)}
        shouldCloseOnOverlayClick
        scrollableContent
        contentLabel="Xem công thức tính & Quy chuẩn làm tròn QT06"
      >
        {formulaModalOpen && (
          <CustomModalLayout
            title={`Xem công thức & Quy chuẩn làm tròn — ${batch.course_code}`}
            subtitle={`Lớp ${batch.class_code} · Phân tách ngưỡng cá nhân ≥${indThresholdPct}% & ngưỡng lớp ≥${clsThresholdPct}%`}
            width="min(820px, 94vw)"
            maxHeight="86dvh"
            showHeaderDivider
            showFooterDivider
            onCloseButtonClick={() => setFormulaModalOpen(false)}
            primaryButtonText="Đóng"
            primaryButtonOnClick={() => setFormulaModalOpen(false)}
            content={
              <Box direction="vertical" gap="SP3">
                {/* Dual-rounding specification box */}
                <div className="qt06-formula-box">
                  <Box direction="vertical" gap="SP2">
                    <Text size="small" weight="bold">
                      1. Quy tắc làm tròn trên các biểu mẫu xuất QT06 (giải thích chênh lệch giữa BM05a &amp; TongHop_CLO)
                    </Text>
                    <Text size="small">
                      • <strong>Điểm Quá trình (QT)</strong>:{" "}
                      <span className="qt06-formula-code">MROUND(Tổng trọng số tiêu chí QT, 0.5)</span>
                    </Text>
                    {coursePreset?.has_ck !== false && (
                      <Text size="small">
                        • <strong>Điểm Cuối kỳ (CK)</strong>:{" "}
                        <span className="qt06-formula-code">
                          {coursePreset?.criteria.some(
                            (c) => c.component === "CK" && c.scoring_mode === "additive"
                          )
                            ? "MROUND(SUM(Các bài/câu CK), 0.5)"
                            : "MROUND(Tổng trọng số tiêu chí CK, 0.5)"}
                        </span>
                      </Text>
                    )}
                    <Text size="small">
                      • <strong>Điểm học phần gốc (chưa làm tròn)</strong>:{" "}
                      <span className="qt06-formula-code">
                        {coursePreset?.has_ck !== false
                          ? `QT × ${coursePreset?.qt_weight ?? 0.5} + CK × ${coursePreset?.ck_weight ?? 0.5}`
                          : "QT (100% quá trình)"}
                      </span>
                    </Text>
                    <Box direction="horizontal" gap="SP2" flexWrap="wrap">
                      <Badge size="small" skin="standard" uppercase={false}>
                        BM05a: ROUND(Điểm gốc, 1) — làm tròn 1 chữ số thập phân
                      </Badge>
                      <Badge size="small" skin="neutralStandard" uppercase={false}>
                        TongHop_CLO: MROUND(Điểm gốc, 0.5) — làm tròn bội số 0,5
                      </Badge>
                    </Box>
                    <SectionHelper skin="standard" size="tiny" fullWidth>
                      <strong>Ví dụ chuẩn mẫu CMP6086:</strong> Khi <strong>QT = 9</strong> và{" "}
                      <strong>CK = 8,5</strong> → điểm gốc = (9 + 8,5)/2 = <strong>8,75</strong>. Khi đó, biểu mẫu{" "}
                      <strong>BM05a</strong> hiển thị <strong>8,8</strong> (<code>ROUND(8.75, 1)</code>), còn biểu mẫu{" "}
                      <strong>TongHop_CLO</strong> hiển thị <strong>9,0</strong> (<code>MROUND(8.75, 0.5)</code>). Chênh lệch{" "}
                      <strong>0,2</strong> là do hai biểu mẫu áp dụng hai chuẩn làm tròn khác nhau, không phải lỗi tính điểm.
                    </SectionHelper>
                  </Box>
                </div>

                {/* Threshold separation box */}
                <div className="qt06-formula-box">
                  <Box direction="vertical" gap="SP1">
                    <Text size="small" weight="bold">
                      2. Hai ngưỡng đánh giá Chuẩn đầu ra (CLO)
                    </Text>
                    <Text size="small">
                      • <strong>Ngưỡng cá nhân (mỗi sinh viên)</strong>: Đạt <strong>≥ {indThresholdPct}%</strong> điểm tối đa của từng CLO
                      {" "}({cloList.map((c) => `${c.clo_code} ≥ ${formatCompactNum(c.threshold_point)}/${formatCompactNum(c.max_point)}`).join(" · ")}).
                    </Text>
                    <Text size="small">
                      • <strong>Ngưỡng lớp (kết luận CLO học phần)</strong>: Có <strong>≥ {clsThresholdPct}%</strong> tổng số sinh viên đạt ngưỡng cá nhân của CLO đó.
                    </Text>
                  </Box>
                </div>

                {/* Interactive per-student calculation trace */}
                {selectedFormulaStudent && (
                  <Box direction="vertical" gap="SP2">
                    <FormField label="3. Soi công thức chi tiết của một sinh viên trong lớp">
                      <Dropdown
                        size="small"
                        selectedId={selectedFormulaStudent.student_id}
                        options={batch.students.map((st) =>
                          listItemSelectBuilder({
                            id: st.student_id,
                            title: `${st.student_id} — ${st.full_name || `${st.last_name} ${st.first_name}`}`,
                            subtitle: `QT=${st.calc_qt ?? "—"} · CK=${st.calc_ck ?? "—"} · BM05a=${st.calc_total ?? "—"} · TongHop_CLO=${st.calc_total_mround ?? "—"}`,
                            label: `${st.student_id} — ${st.full_name || `${st.last_name} ${st.first_name}`}`,
                          })
                        )}
                        valueParser={(opt) => String(opt.label ?? opt.id)}
                        onSelect={(opt) => setFormulaStudentId(String(opt.id))}
                      />
                    </FormField>

                    {(() => {
                      const st = selectedFormulaStudent;
                      const wQt = coursePreset?.qt_weight ?? 0.5;
                      const wCk = coursePreset?.ck_weight ?? 0.5;
                      const rawHp =
                        st.calc_total_raw ??
                        (st.calc_qt !== null && st.calc_ck !== null
                          ? Number((st.calc_qt * wQt + st.calc_ck * wCk).toFixed(4))
                          : st.calc_qt);
                      const diffDual =
                        st.calc_total !== null && st.calc_total_mround !== null
                          ? Number(Math.abs(st.calc_total_mround - st.calc_total).toFixed(2))
                          : 0;
                      const missingSet = new Set(st.missing_fields ?? []);
                      const absentSet = new Set(st.absent_fields ?? []);
                      const exemptSet = new Set(st.exempt_fields ?? []);

                      return (
                        <div className="qt06-formula-box">
                          <Box direction="vertical" gap="SP2">
                            <Box direction="horizontal" gap="SP1" flexWrap="wrap" verticalAlign="middle">
                              <Badge size="small" skin="standard" uppercase={false}>
                                QT gốc: {formatCompactNum(st.calc_qt_raw, 4)} → MROUND 0.5 = {formatCompactNum(st.calc_qt)}
                              </Badge>
                              {st.calc_ck !== null && (
                                <Badge size="small" skin="neutralStandard" uppercase={false}>
                                  CK gốc: {formatCompactNum(st.calc_ck_raw, 4)} → MROUND 0.5 = {formatCompactNum(st.calc_ck)}
                                </Badge>
                              )}
                              <Badge size="small" skin="neutralSuccess" uppercase={false}>
                                HP gốc: {formatCompactNum(rawHp, 4)}
                              </Badge>
                              <Badge size="small" skin="success" uppercase={false}>
                                BM05a (ROUND 0.1): {formatCompactNum(st.calc_total, 1)}
                              </Badge>
                              <Badge size="small" skin={diffDual > 0 ? "warningLight" : "neutralLight"} uppercase={false}>
                                TongHop_CLO (MROUND 0.5): {formatCompactNum(st.calc_total_mround, 1)}
                                {diffDual > 0 ? ` (chênh ${diffDual} do chuẩn làm tròn)` : ""}
                              </Badge>
                            </Box>

                            <Text size="tiny" weight="bold">
                              Điểm thành phần (phân biệt điểm 0 hợp lệ với ô Thiếu điểm / Vắng / Miễn):
                            </Text>
                            <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                              {Object.entries(st.raw_scores).map(([k, v]) => {
                                const isMiss = missingSet.has(k);
                                const isAbs = absentSet.has(k);
                                const isEx = exemptSet.has(k);
                                const skin: BadgeSkin = isMiss
                                  ? "warning"
                                  : isAbs
                                    ? "danger"
                                    : isEx
                                      ? "neutralStandard"
                                      : "neutralLight";
                                const label = isMiss
                                  ? `${k}: Thiếu điểm`
                                  : isAbs
                                    ? `${k}: Vắng (0)`
                                    : isEx
                                      ? `${k}: Miễn (M)`
                                      : `${k}: ${v ?? "—"}${v === 0 ? " (0 hợp lệ)" : ""}`;
                                return (
                                  <Badge key={k} size="tiny" skin={skin} uppercase={false}>
                                    {label}
                                  </Badge>
                                );
                              })}
                            </Box>

                            <Divider />
                            <Text size="tiny" weight="bold">
                              Kết quả từng CLO của sinh viên {st.student_id} (Ngưỡng cá nhân ≥ {indThresholdPct}%):
                            </Text>
                            <Box direction="vertical" gap="4px">
                              {cloList.map((cloMeta) => {
                                const d = st.clo_details?.[cloMeta.clo_code];
                                const earned = d ? d.earned : (st.clo_scores[cloMeta.clo_code] ?? 0);
                                const maxPt = d ? d.max_point : cloMeta.max_point;
                                const pct = d
                                  ? d.pct
                                  : maxPt > 0
                                    ? Math.round((earned / maxPt) * 1000) / 10
                                    : 0;
                                const passed = d ? d.passed : Boolean(st.clo_passed[cloMeta.clo_code]);
                                return (
                                  <Box
                                    key={cloMeta.clo_code}
                                    direction="horizontal"
                                    align="space-between"
                                    verticalAlign="middle"
                                    gap="SP1"
                                    flexWrap="wrap"
                                  >
                                    <Text size="tiny">
                                      <strong>{cloMeta.clo_code}</strong>: {formatCompactNum(earned)} / {formatCompactNum(maxPt)} điểm ({pct}%) · Ngưỡng SV ≥ {formatCompactNum(cloMeta.threshold_point)}đ ({indThresholdPct}%)
                                    </Text>
                                    <Badge
                                      size="tiny"
                                      skin={passed ? "neutralSuccess" : "danger"}
                                      uppercase={false}
                                    >
                                      {passed ? "Đạt" : "Chưa đạt"}
                                    </Badge>
                                  </Box>
                                );
                              })}
                            </Box>
                          </Box>
                        </div>
                      );
                    })()}
                  </Box>
                )}
              </Box>
            }
          />
        )}
      </Modal>

      {/* Finalize Confirmation Modal for Blank ("Thiếu điểm") / Exempt ("Miễn (M)") Cells — Item 02 */}
      <Modal
        isOpen={confirmFinalizeOpen}
        onRequestClose={() => setConfirmFinalizeOpen(false)}
        shouldCloseOnOverlayClick
        contentLabel="Xác nhận chốt hồ sơ khi còn ô Thiếu điểm hoặc Miễn (M)"
      >
        {confirmFinalizeOpen && (
          <CustomModalLayout
            title="Xác nhận quy tắc xử lý ô Thiếu điểm / Miễn (M) trước khi chốt"
            subtitle={`Phát hiện ${missingOrExemptStudents.length} sinh viên có ô trống ("Thiếu điểm") hoặc "Miễn (M)"`}
            primaryButtonText="Xác nhận quy tắc & Chốt sổ"
            secondaryButtonText="Hủy để bổ sung điểm"
            onCloseButtonClick={() => setConfirmFinalizeOpen(false)}
            secondaryButtonOnClick={() => setConfirmFinalizeOpen(false)}
            primaryButtonProps={{ disabled: busy || !finalizeRuleNote.trim() }}
            primaryButtonOnClick={async () => {
              await onFinalize(batch.id, {
                confirm_missing_scores: true,
                missing_score_rule: finalizeRuleNote.trim(),
              });
              setConfirmFinalizeOpen(false);
            }}
            footnote="Điểm 0 hợp lệ luôn được giữ nguyên. Chỉ các ô trống (Thiếu điểm) hoặc Miễn (M) mới cần xác nhận tường minh trước khi chốt."
            content={
              <Box direction="vertical" gap="SP3">
                <SectionHelper skin="warning" size="small" fullWidth>
                  Các sinh viên dưới đây có ô trống (<strong>Thiếu điểm</strong>) hoặc <strong>Miễn (M)</strong> chưa có quy tắc quy đổi tự động:
                </SectionHelper>
                <Box direction="vertical" gap="SP1">
                  {missingOrExemptStudents.slice(0, 10).map((st) => (
                    <Text key={st.student_id} size="small">
                      • <strong>{st.student_id}</strong> ({st.full_name}):{" "}
                      {(st.missing_fields?.length ?? 0) > 0
                        ? `Thiếu điểm [${st.missing_fields?.join(", ")}]`
                        : ""}
                      {(st.missing_fields?.length ?? 0) > 0 && (st.exempt_fields?.length ?? 0) > 0
                        ? " · "
                        : ""}
                      {(st.exempt_fields?.length ?? 0) > 0
                        ? `Miễn (M) [${st.exempt_fields?.join(", ")}]`
                        : ""}
                    </Text>
                  ))}
                </Box>
                <FormField label="Ghi chú xác nhận quy tắc xử lý (lưu Audit Trail)" required>
                  <Input
                    value={finalizeRuleNote}
                    onChange={(e) => setFinalizeRuleNote(e.target.value)}
                    placeholder="Ví dụ: Sinh viên bỏ thi/chưa nộp bài — xác nhận tính 0 cho ô trống theo quy chế học phần."
                  />
                </FormField>
              </Box>
            }
          />
        )}
      </Modal>
    </Box>
  );
};
