import React, { useMemo, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Divider,
  Dropdown,
  FileUpload,
  FormField,
  Input,
  SectionHelper,
  Table,
  TableToolbar,
  Text,
  TextButton,
  listItemSelectBuilder,
} from "@wix/design-system";
import type { TableColumn } from "@wix/design-system";
import {
  Checklist,
  Document,
  Sparkles,
  UploadExport,
} from "@wix/wix-ui-icons-common";
import {
  CourseInferWizardModal,
  type InferWizardState,
} from "./CourseInferWizardModal";
import type {
  AuthUser,
  BatchDetailDTO,
  BatchListItemDTO,
  CourseCode,
  CourseInferResponse,
  CoursePreset,
} from "../types/qt06";

export interface UploadValidationReport {
  message: string;
  errors: string[];
  warnings?: string[];
}

interface WorkspaceTabProps {
  user: AuthUser;
  courses: CoursePreset[];
  selectedCourseCode: CourseCode;
  onSelectCourse: (code: CourseCode) => void;
  batches: BatchListItemDTO[];
  activeBatch: BatchDetailDTO | null;
  busy: boolean;
  uploadValidationReport?: UploadValidationReport | null;
  onClearUploadValidation?: () => void;
  onUploadFile: (file: File, courseCode: string, classCode: string) => Promise<void>;
  onInferCourse: (
    file: File,
    courseCode: string,
    classCode: string
  ) => Promise<CourseInferResponse>;
  onUploadWithPreset: (
    file: File,
    preset: CoursePreset,
    classCode: string
  ) => Promise<void>;
  onTriggerDemo: (courseCode: CourseCode) => Promise<void>;
  onOpenBatch: (batchId: number | string) => Promise<void>;
}

const DEMO_TRIGGERS: Array<{
  code: CourseCode;
  title: string;
  subtitle: string;
}> = [
  { code: "CMP6086", title: "Dữ liệu mẫu CMP6086", subtitle: "10 SV · Đánh giá QT/CK · Làm tròn 0.5" },
  { code: "COS120", title: "Dữ liệu mẫu COS120", subtitle: "51 SV · Cộng điểm Bài 1..4 · Lớp 25DTHB3" },
  { code: "COS321", title: "Dữ liệu mẫu COS321", subtitle: "25 SV · 100% QT · Cảnh báo công thức & Vắng 'V'" },
  { code: "CMP1048", title: "Dữ liệu mẫu CMP1048", subtitle: "29 SV · Tiêu chí tách CLO2 & CLO4" },
];

function getBatchStatusLabel(status: string): string {
  switch (status) {
    case "finalized":
      return "Đã chốt";
    case "calculated":
      return "Đã tính";
    case "reconciling":
      return "Cần đối soát";
    default:
      return "Nháp";
  }
}

export const WorkspaceTab: React.FC<WorkspaceTabProps> = ({
  user,
  courses,
  selectedCourseCode,
  onSelectCourse,
  batches,
  activeBatch,
  busy,
  uploadValidationReport = null,
  onClearUploadValidation,
  onUploadFile,
  onInferCourse,
  onUploadWithPreset,
  onTriggerDemo,
  onOpenBatch,
}) => {
  const [classCode, setClassCode] = useState("26DKHA1");
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [inferWizard, setInferWizard] = useState<InferWizardState | null>(null);
  const [showSampleDatasets, setShowSampleDatasets] = useState(false);

  const isManagerRole =
    user.role === "dept_head" ||
    user.role === "faculty_admin" ||
    user.role === "qa_admin" ||
    user.role === "admin";

  const visibleDemoTriggers = useMemo(() => {
    if (
      user.role === "faculty_admin" ||
      user.role === "qa_admin" ||
      user.role === "admin"
    ) {
      return DEMO_TRIGGERS;
    }
    const allowed = new Set((user.allowed_courses ?? []).map((c) => c.toUpperCase()));
    return DEMO_TRIGGERS.filter((d) => allowed.has(d.code.toUpperCase()));
  }, [user]);

  const scopeInfo = useMemo(() => {
    if (user.role === "dept_head") {
      return {
        badge: "Trưởng Bộ môn",
        text: `Phạm vi Bộ môn (${user.department_name || user.department_code || "Bộ môn"}) — Xem & rà soát các lớp của giảng viên thuộc bộ môn.`,
      };
    }
    if (user.role === "faculty_admin") {
      return {
        badge: "Ban Chủ nhiệm Khoa",
        text: `Phạm vi Khoa (${user.faculty_name || user.faculty_code || "Khoa"}) — Tổng hợp & giám sát hồ sơ QT06 toàn Khoa.`,
      };
    }
    if (user.role === "admin" || user.role === "qa_admin") {
      return {
        badge: "Phòng ĐBCL Trường",
        text: "Phạm vi Phòng ĐBCL Toàn trường HUTECH (DKC) — Kiểm định chất lượng liên Khoa.",
      };
    }
    return {
      badge: "Giảng viên",
      text: `Không gian cá nhân — Chỉ hiển thị các lớp học phần và lịch sử nhập điểm của riêng bạn (${user.full_name}).`,
    };
  }, [user]);

  const selectedCourse = useMemo(
    () =>
      selectedCourseCode === "AUTO"
        ? null
        : courses.find((c) => c.code === selectedCourseCode) ?? courses[0] ?? null,
    [courses, selectedCourseCode]
  );

  const courseOptions = useMemo(
    () => [
      listItemSelectBuilder({
        id: "AUTO",
        title: "Tự động nhận diện mọi học phần (Không cần mẫu trước)",
        subtitle: "Phân tích tự động cấu trúc cột điểm từ Excel hoặc gói hồ sơ ZIP",
        label: "Tự động nhận diện mọi học phần",
      }),
      ...courses.map((c) =>
        listItemSelectBuilder({
          id: c.code,
          title: `${c.code} — ${c.name}`,
          subtitle: `QT ${Math.round(c.qt_weight * 100)}% / CK ${Math.round(c.ck_weight * 100)}% · ${c.clos.length} CLO`,
          label: `${c.code} — ${c.name}`,
        })
      ),
    ],
    [courses]
  );

  const batchColumns: TableColumn<BatchListItemDTO>[] = [
    {
      title: "Đợt",
      width: "68px",
      render: (row) => (
        <Text size="small" weight="bold">
          #{row.id}
        </Text>
      ),
    },
    {
      title: "Học phần / Lớp",
      width: isManagerRole ? "24%" : "34%",
      render: (row) => (
        <Box direction="vertical" minWidth={0}>
          <Text size="small" weight="bold" ellipsis>
            {row.course_code} · {row.class_code}
          </Text>
          <Text size="tiny" secondary ellipsis>
            {row.source_filename}
          </Text>
        </Box>
      ),
    },
    ...(isManagerRole
      ? [
          {
            title: "Người phụ trách",
            width: "150px",
            render: (row: BatchListItemDTO) => (
              <Box direction="vertical" minWidth={0}>
                <Text size="small" ellipsis>
                  {row.owner_username}
                </Text>
                {row.department_code && (
                  <Text size="tiny" secondary ellipsis>
                    {row.department_code}
                  </Text>
                )}
              </Box>
            ),
          } satisfies TableColumn<BatchListItemDTO>,
        ]
      : []),
    {
      title: "Sĩ số",
      width: "68px",
      render: (row) => <Text size="small">{row.student_count}</Text>,
    },
    {
      title: "Chênh lệch / Bất thường",
      width: "152px",
      render: (row) => (
        <Box direction="horizontal" gap="SP1" flexWrap="wrap">
          <Badge
            size="small"
            skin={row.discrepancy_count > 0 ? "warning" : "neutralSuccess"}
            uppercase={false}
          >
            {row.discrepancy_count} lệch
          </Badge>
          {row.anomaly_count > 0 && (
            <Badge size="small" skin="danger" uppercase={false}>
              {row.anomaly_count} cảnh báo
            </Badge>
          )}
        </Box>
      ),
    },
    {
      title: "Trạng thái",
      width: "112px",
      render: (row) => (
        <Badge
          size="small"
          skin={row.status === "finalized" ? "success" : "standard"}
          uppercase={false}
        >
          {getBatchStatusLabel(row.status)}
        </Badge>
      ),
    },
    {
      title: "Thao tác",
      width: "148px",
      align: "end",
      render: (row) => (
        <Button
          size="tiny"
          priority={activeBatch?.id === row.id ? "primary" : "secondary"}
          onClick={() => onOpenBatch(row.id)}
        >
          Mở phân tích CLO
        </Button>
      ),
    },
  ];

  const handleFilePick = async (files: FileList | null) => {
    setUploadError(null);
    if (!files || files.length === 0) return;
    const file = files[0];
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".xlsx") && !lower.endsWith(".zip")) {
      setUploadError("Chỉ hỗ trợ định dạng .xlsx hoặc gói hồ sơ .zip.");
      return;
    }
    await onUploadFile(file, selectedCourseCode, classCode);
  };

  const handleWizardPick = async (files: FileList | null) => {
    setUploadError(null);
    if (!files || files.length === 0) return;
    const file = files[0];
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".xlsx") && !lower.endsWith(".zip")) {
      setUploadError("Chỉ hỗ trợ định dạng .xlsx hoặc gói hồ sơ .zip.");
      return;
    }
    try {
      const res = await onInferCourse(file, selectedCourseCode, classCode);
      setInferWizard({
        file,
        inferResult: res,
        draft: structuredClone(res.preset),
      });
    } catch (err) {
      setUploadError(
        err instanceof Error
          ? err.message
          : "Không thể phân tích tự động cấu trúc tệp."
      );
    }
  };

  return (
    <Box direction="vertical" gap="SP4" className="qt06-responsive-container">
      {/* Compact Role Scope Bar */}
      <Box
        padding="SP2 SP3"
        backgroundColor="D70"
        borderRadius="8px"
        direction="horizontal"
        align="space-between"
        verticalAlign="middle"
        flexWrap="wrap"
        gap="SP2"
      >
        <Box direction="horizontal" gap="SP1" verticalAlign="middle" flexWrap="wrap">
          <Badge size="small" skin="standard" uppercase={false}>
            {scopeInfo.badge}
          </Badge>
          <Text size="small">{scopeInfo.text}</Text>
        </Box>
        <Box direction="horizontal" gap="SP1" flexWrap="wrap">
          {user.faculty_name && (
            <Badge size="small" skin="neutralStandard" uppercase={false}>
              {user.faculty_name}
            </Badge>
          )}
          {user.department_name && (
            <Badge size="small" skin="neutral" uppercase={false}>
              {user.department_name}
            </Badge>
          )}
        </Box>
      </Box>

      {/* Course Selector + Upload + 4 Demo Triggers */}
      <div className="qt06-grid-2col">
        <Card>
          <Card.Header
            title="Cấu hình Học phần & Công thức QT06"
            subtitle="Chọn học phần để xem quy tắc trọng số, tách CLO và chế độ làm tròn"
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP3">
              <FormField label="Chọn học phần chuẩn hóa">
                <Dropdown
                  placeholder="Chọn học phần"
                  selectedId={selectedCourseCode}
                  valueParser={(opt) => String(opt.label ?? opt.id)}
                  options={courseOptions}
                  onSelect={(opt) => {
                    const code = String(opt.id) as CourseCode;
                    onSelectCourse(code);
                    if (code === "CMP6086") setClassCode("26DKHA1");
                    else if (code === "COS120") setClassCode("25DTHB3");
                    else if (code === "COS321") setClassCode("25DTHD1");
                    else if (code === "AUTO") setClassCode("");
                    else setClassCode("23DKHA1");
                  }}
                />
              </FormField>

              {selectedCourseCode === "AUTO" && (
                <SectionHelper skin="standard" size="small" fullWidth>
                  Chế độ <strong>Tự nhận diện mọi môn học</strong> đang bật: tải lên bất kỳ tệp
                  bảng điểm <code>.xlsx</code> hoặc gói hồ sơ <code>.zip</code> nào (từ 2 đến 6+ CLO,
                  mọi tỷ trọng QT/CK). Hệ thống tự phân tích tiêu đề cột, công thức và đề cương.
                </SectionHelper>
              )}

              {selectedCourse && (
                <Box direction="vertical" gap="SP2">
                  <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                    <Badge skin="standard" uppercase={false}>
                      QT: {Math.round(selectedCourse.qt_weight * 100)}%
                    </Badge>
                    <Badge skin="neutralStandard" uppercase={false}>
                      CK: {Math.round(selectedCourse.ck_weight * 100)}%
                    </Badge>
                    <Badge skin="neutral" uppercase={false}>
                      {selectedCourse.rounding_mode === "mround_0.5"
                        ? "Làm tròn 0.5"
                        : "Làm tròn 0.1"}
                    </Badge>
                    <Badge skin="neutralSuccess" uppercase={false}>
                      Ngưỡng: SV ≥60% / Lớp ≥70%
                    </Badge>
                  </Box>
                  <Divider />
                  <Text size="small" weight="bold">
                    Tiêu chí đánh giá &amp; Ánh xạ CLO ({selectedCourse.criteria.length} cột)
                  </Text>
                  <Box direction="vertical" gap="SP1">
                    {selectedCourse.criteria.map((cr) => {
                      const splits = Object.entries(cr.clo_splits)
                        .map(([k, v]) => `${k}: ${Math.round(v * 100)}%`)
                        .join(", ");
                      const modeText =
                        cr.scoring_mode === "additive" ? "Cộng điểm" : "Thang 10";
                      return (
                        <Text key={cr.key} size="tiny">
                          • <strong>{cr.key}</strong> ({cr.component}, {Math.round(cr.weight_hp * 100)}% HP, tối đa {cr.max_raw},{" "}
                          {modeText}) → {splits || "Ngoài CLO"}
                        </Text>
                      );
                    })}
                  </Box>
                  {selectedCourse.notes.map((n, idx) => (
                    <SectionHelper key={idx} skin="standard" size="tiny" fullWidth>
                      {n}
                    </SectionHelper>
                  ))}
                </Box>
              )}
            </Box>
          </Card.Content>
        </Card>

        <Card>
          <Card.Header
            title="Nạp Bảng điểm (.xlsx) hoặc Gói Hồ sơ (.zip)"
            subtitle="Hỗ trợ tệp điểm đơn lẻ lẫn trọn gói hồ sơ môn học (Đề cương, Rubric, Khung đề)"
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP3">
              <Box direction="horizontal" gap="SP2" verticalAlign="bottom" flexWrap="wrap">
                <Box width="160px">
                  <FormField label="Mã lớp học phần">
                    <Input
                      size="small"
                      value={classCode}
                      onChange={(e) => setClassCode(e.target.value)}
                      placeholder="26DKHA1"
                    />
                  </FormField>
                </Box>
                <FileUpload
                  accept=".xlsx,.zip"
                  onChange={(files) => {
                    void handleFilePick(files);
                  }}
                >
                  {({ openFileUploadDialog }) => (
                    <Button
                      prefixIcon={<UploadExport />}
                      disabled={busy}
                      onClick={openFileUploadDialog}
                    >
                      Tải lên .xlsx / .zip ({selectedCourseCode === "AUTO" ? "Tự nhận diện" : selectedCourseCode})
                    </Button>
                  )}
                </FileUpload>
                <FileUpload
                  accept=".xlsx,.zip"
                  onChange={(files) => {
                    void handleWizardPick(files);
                  }}
                >
                  {({ openFileUploadDialog }) => (
                    <Button
                      priority="secondary"
                      prefixIcon={<Sparkles />}
                      disabled={busy}
                      onClick={openFileUploadDialog}
                    >
                      Kiểm tra cấu trúc trước khi tính
                    </Button>
                  )}
                </FileUpload>
              </Box>

              {uploadError && (
                <SectionHelper skin="danger" size="small" fullWidth>
                  {uploadError}
                </SectionHelper>
              )}

              {uploadValidationReport && (
                <SectionHelper
                  skin="danger"
                  title={`Đã chặn tính điểm — ${uploadValidationReport.message}`}
                  size="small"
                  showCloseButton={Boolean(onClearUploadValidation)}
                  onClose={onClearUploadValidation}
                  fullWidth
                >
                  <Box direction="vertical" gap="SP1">
                    {uploadValidationReport.errors.map((errItem, idx) => (
                      <Text key={idx} size="small">
                        • {errItem}
                      </Text>
                    ))}
                    {(uploadValidationReport.warnings?.length ?? 0) > 0 && (
                      <>
                        <Divider />
                        <Text size="tiny" weight="bold">
                          Cảnh báo kèm theo ({uploadValidationReport.warnings?.length}):
                        </Text>
                        {uploadValidationReport.warnings?.slice(0, 6).map((w, idx) => (
                          <Text key={idx} size="tiny">
                            – {w}
                          </Text>
                        ))}
                      </>
                    )}
                  </Box>
                </SectionHelper>
              )}

              <Divider />
              {visibleDemoTriggers.length > 0 ? (
                <Box direction="vertical" gap="SP2">
                  <TextButton
                    size="small"
                    onClick={() => setShowSampleDatasets((v) => !v)}
                  >
                    {showSampleDatasets
                      ? `Ẩn bộ dữ liệu mẫu kiểm thử (${visibleDemoTriggers.length} học phần)`
                      : `Dùng bộ dữ liệu mẫu kiểm thử (${visibleDemoTriggers.length} học phần)`}
                  </TextButton>
                  {showSampleDatasets && (
                    <div className="qt06-grid-2col">
                      {visibleDemoTriggers.map((d) => (
                        <Box
                          key={d.code}
                          padding="SP2"
                          backgroundColor="D70"
                          borderRadius="8px"
                          direction="vertical"
                          gap="SP1"
                        >
                          <Text size="small" weight="bold">
                            {d.title}
                          </Text>
                          <Text size="tiny" secondary>
                            {d.subtitle}
                          </Text>
                          <Button
                            size="tiny"
                            priority="secondary"
                            prefixIcon={<Sparkles />}
                            disabled={busy}
                            onClick={() => {
                              onSelectCourse(d.code);
                              void onTriggerDemo(d.code);
                            }}
                          >
                            Chạy mẫu {d.code}
                          </Button>
                        </Box>
                      ))}
                    </div>
                  )}
                </Box>
              ) : (
                <SectionHelper
                  skin="standard"
                  title="Tải lên bảng điểm hoặc gói hồ sơ bất kỳ"
                  fullWidth
                >
                  Bạn có thể tải lên tệp bảng điểm <code>.xlsx</code> hoặc gói hồ sơ{" "}
                  <code>.zip</code> của mọi học phần. Chọn{" "}
                  <strong>Tự động nhận diện mọi học phần</strong> hoặc{" "}
                  <strong>Kiểm tra cấu trúc trước khi tính</strong> ở trên để hệ thống phân tích
                  cột điểm và CLO ngay lập tức.
                </SectionHelper>
              )}
            </Box>
          </Card.Content>
        </Card>
      </div>

      {/* 4-Source Extraction Preview */}
      {activeBatch && (
        <Card>
          <Card.Header
            title={`Xem trước Trích xuất 4 Nguồn — ${activeBatch.course_code} (${activeBatch.class_code})`}
            subtitle="Hệ thống tự tổng hợp dữ liệu từ Excel, Đề cương (DCCT), Rubric & Khung đề / PLO-PI"
            suffix={
              <Badge skin="neutralStandard" uppercase={false}>
                {activeBatch.extracted_documents.length} tài liệu nguồn
              </Badge>
            }
          />
          <Card.Divider />
          <Card.Content>
            {activeBatch.extracted_documents.length > 0 ? (
              <div className="qt06-grid-auto">
                {activeBatch.extracted_documents.map((doc, idx) => (
                  <Box
                    key={idx}
                    padding="SP3"
                    backgroundColor="D70"
                    borderRadius="8px"
                    direction="vertical"
                    gap="SP1"
                  >
                    <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                      <Document />
                      <Badge size="small" skin="standard" uppercase={false}>
                        {doc.doc_type}
                      </Badge>
                    </Box>
                    <Text size="small" weight="bold" ellipsis>
                      {doc.filename}
                    </Text>
                    <Text size="tiny" secondary>
                      {doc.summary}
                    </Text>
                  </Box>
                ))}
              </div>
            ) : (
              <Text size="small" secondary>
                Đợt đánh giá được nạp từ tệp bảng điểm đơn lẻ ({activeBatch.source_filename}).
              </Text>
            )}
          </Card.Content>
        </Card>
      )}

      {/* Batch History Table */}
      {batches.length === 0 ? (
        <Card>
          <Card.Content>
            <Box direction="vertical" gap="SP2" align="center" padding="SP5">
              <Text size="medium" weight="bold">
                Chưa có đợt đánh giá nào trong phạm vi của bạn
              </Text>
              <Text size="small" secondary>
                Hãy tải lên tệp bảng điểm <code>.xlsx</code> hoặc gói hồ sơ <code>.zip</code> ở
                khung phía trên để bắt đầu tính điểm CLO.
              </Text>
            </Box>
          </Card.Content>
        </Card>
      ) : (
        <Card hideOverflow>
          <Table data={batches} columns={batchColumns}>
            <TableToolbar>
              <TableToolbar.ItemGroup position="start">
                <TableToolbar.Title>
                  <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                    <Checklist />
                    <span>Lịch sử Đợt đánh giá CLO</span>
                  </Box>
                </TableToolbar.Title>
              </TableToolbar.ItemGroup>
              <TableToolbar.ItemGroup position="end">
                <TableToolbar.Label>{batches.length} đợt</TableToolbar.Label>
              </TableToolbar.ItemGroup>
            </TableToolbar>
            <div className="qt06-table-scroll qt06-table-scroll--wide">
              <Table.Content />
            </div>
          </Table>
        </Card>
      )}

      {/* Universal Auto-Infer Wizard Modal */}
      <CourseInferWizardModal
        inferWizard={inferWizard}
        classCode={classCode}
        busy={busy}
        onClose={() => setInferWizard(null)}
        onChange={setInferWizard}
        onConfirm={(file, preset, cls) => {
          setInferWizard(null);
          void onUploadWithPreset(file, preset, cls);
        }}
      />
    </Box>
  );
};
