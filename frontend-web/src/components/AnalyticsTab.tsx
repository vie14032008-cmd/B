import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  CustomModalLayout,
  Divider,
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
} from "@wix/design-system";
import type { TableColumn } from "@wix/design-system";
import {
  Check,
  DocDownload,
  Download,
  InfoCircle,
  LockLocked,
  Sparkles,
} from "@wix/wix-ui-icons-common";
import type { BatchAiInsightsDTO, BatchDetailDTO, CalculatedStudentDTO } from "../types/qt06";

interface AnalyticsTabProps {
  batch: BatchDetailDTO | null;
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
  onFinalize: (batchId: number | string) => Promise<void>;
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

export const AnalyticsTab: React.FC<AnalyticsTabProps> = ({
  batch,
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

  const cloPassCount = cloList.filter((c) => c.rate_pct >= 70).length;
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

  const studentColumns: TableColumn<CalculatedStudentDTO>[] = [
    {
      title: "#",
      width: "52px",
      render: (row) => <Text size="tiny">{row.row_no}</Text>,
    },
    {
      title: "MSSV & Họ tên",
      width: "210px",
      render: (row) => (
        <Box direction="vertical">
          <Box direction="horizontal" gap="SP1" verticalAlign="middle">
            <Text size="small" weight="bold">
              {row.student_id}
            </Text>
            {row.is_absent && (
              <Badge size="tiny" skin="danger" uppercase={false}>
                Vắng (V)
              </Badge>
            )}
          </Box>
          <Text size="tiny" secondary>
            {row.full_name || `${row.last_name} ${row.first_name}`}
          </Text>
        </Box>
      ),
    },
    {
      title: "Truy vết Ô nguồn",
      width: "160px",
      render: (row) => {
        const entries = Object.entries(row.source_cells);
        const preview = entries
          .slice(0, 3)
          .map(([k, v]) => `${k}:${v}`)
          .join(" · ");
        const fullTrace = entries
          .map(([k, v]) => `${k}=${row.raw_scores[k] ?? "V"} (${v})`)
          .join(" | ");
        return (
          <Tooltip content={fullTrace || "Không có vị trí ô nguồn"} maxWidth={360}>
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
      title: "QT (Hệ thống / Tệp GV)",
      width: "120px",
      render: (row) => (
        <Box direction="vertical">
          <Text size="small" weight="bold">
            {row.reconciled_values.QT ?? row.calc_qt ?? "—"}
          </Text>
          <Text size="tiny" secondary>
            Excel: {row.excel_qt ?? "—"}
          </Text>
        </Box>
      ),
    },
    {
      title: "CK (Hệ thống / Tệp GV)",
      width: "120px",
      render: (row) => (
        <Box direction="vertical">
          <Text size="small" weight="bold">
            {row.reconciled_values.CK ?? row.calc_ck ?? "—"}
          </Text>
          <Text size="tiny" secondary>
            Excel: {row.excel_ck ?? "—"}
          </Text>
        </Box>
      ),
    },
    {
      title: "HP & Chữ",
      width: "130px",
      render: (row) => (
        <Box direction="horizontal" gap="SP1" verticalAlign="middle">
          <Box direction="vertical">
            <Text size="small" weight="bold">
              {row.reconciled_values.HP ?? row.calc_total ?? "—"}
            </Text>
            <Text size="tiny" secondary>
              Excel: {row.excel_total ?? "—"}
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
      title: "Điểm CLO",
      width: "210px",
      render: (row) => (
        <Box direction="horizontal" gap="SP1" flexWrap="wrap">
          {Object.entries(row.clo_scores).map(([clo, val]) => (
            <Badge
              key={clo}
              size="tiny"
              skin={row.clo_passed[clo] ? "neutralSuccess" : "warningLight"}
              uppercase={false}
            >
              {clo}: {val.toFixed(2)}
            </Badge>
          ))}
        </Box>
      ),
    },
    {
      title: "Đối soát",
      width: "150px",
      align: "end",
      render: (row) => (
        <Box direction="horizontal" gap="SP1" align="right" verticalAlign="middle">
          {row.has_discrepancy ? (
            <Badge size="small" skin="warning" uppercase={false}>
              Lệch {row.discrepancy_fields.join(",")}
            </Badge>
          ) : Object.keys(row.reconciled_values).length > 0 ? (
            <Badge size="small" skin="success" uppercase={false}>
              Đã xử lý
            </Badge>
          ) : (
            <Badge size="small" skin="neutralLight" uppercase={false}>
              Khớp
            </Badge>
          )}
          <Button
            size="tiny"
            priority={row.has_discrepancy ? "primary" : "secondary"}
            disabled={batch.status === "finalized"}
            onClick={() => openReconcileModal(row)}
          >
            Đối soát
          </Button>
        </Box>
      ),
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
                prefixIcon={batch.status === "finalized" ? <Check /> : <LockLocked />}
                disabled={busy || batch.status === "finalized"}
                onClick={() => void onFinalize(batch.id)}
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
                descriptionInfo: `Vắng (V): ${batch.summary.absent_count} SV`,
              },
              {
                value: batch.summary.average_score.toFixed(2),
                description: "Điểm TB Học phần",
                descriptionInfo: "Tính theo quy chuẩn làm tròn QT06",
              },
              {
                value: `${cloPassCount}/${cloList.length}`,
                description: "CLO đạt ngưỡng ≥70%",
                descriptionInfo: "Tỷ lệ SV đạt ≥60% điểm tối đa từng CLO",
              },
              {
                value: String(batch.summary.discrepancy_count),
                description: "Sinh viên chênh lệch",
                descriptionInfo: "Khác biệt giữa hệ thống tính và tệp Excel giảng viên",
              },
            ]}
          />
        </div>
      </Card>

      {/* CLO Achievement Bars + Grade Distribution */}
      <div className="qt06-grid-2col">
        <Card>
          <Card.Header
            title="Mức độ Đạt Chuẩn Đầu Ra (Ngưỡng ≥ 70%)"
            subtitle="Mỗi sinh viên cần đạt ≥ 60% điểm tối đa CLO; vạch dọc đánh dấu chuẩn lớp 70%"
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP4">
              {cloList.map((clo) => {
                const meets = clo.rate_pct >= 70;
                return (
                  <Box key={clo.clo_code} direction="vertical" gap="SP2">
                    <Box direction="horizontal" align="space-between" verticalAlign="middle" gap="SP1" flexWrap="wrap">
                      <Text size="small" weight="bold">
                        {clo.clo_code} (Max {clo.max_point}đ · Ngưỡng SV ≥{clo.threshold_point}đ)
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
                      HP (App: {modalStudent.calc_total ?? "—"} / Excel: {modalStudent.excel_total ?? "—"})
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
    </Box>
  );
};
