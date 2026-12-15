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

interface WorkspaceTabProps {
  user: AuthUser;
  courses: CoursePreset[];
  selectedCourseCode: CourseCode;
  onSelectCourse: (code: CourseCode) => void;
  batches: BatchListItemDTO[];
  activeBatch: BatchDetailDTO | null;
  busy: boolean;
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
  { code: "CMP6086", title: "Demo Input_CMP6086", subtitle: "10 SV · Rubric QT/CK · Làm tròn kép" },
  { code: "COS120", title: "Demo Input_COS120", subtitle: "51 SV · Bài 1..4 cộng raw · 25DTHB3" },
  { code: "COS321", title: "Demo Input_COS321", subtitle: "25 SV · 100% QT · Lỗi L10 & Vắng 'V'" },
  { code: "CMP1048", title: "Demo CMP1048", subtitle: "29 SV · PRE_TC1 tách CLO2 + CLO4" },
];

export const WorkspaceTab: React.FC<WorkspaceTabProps> = ({
  user,
  courses,
  selectedCourseCode,
  onSelectCourse,
  batches,
  activeBatch,
  busy,
  onUploadFile,
  onInferCourse,
  onUploadWithPreset,
  onTriggerDemo,
  onOpenBatch,
}) => {
  const [classCode, setClassCode] = useState("26DKHA1");
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [inferWizard, setInferWizard] = useState<InferWizardState | null>(null);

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
        title: "AUTO — Tự động nhận diện Môn mới (Auto-Detect)",
        subtitle: "Phân tích tự động mọi môn học không cần lưu mẫu trước",
        label: "Tự động nhận diện Môn mới (Auto-Detect)",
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
      title: "Batch",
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
              {row.anomaly_count} anomaly
            </Badge>
          )}
        </Box>
      ),
    },
    {
      title: "Trạng thái",
      width: "104px",
      render: (row) => (
        <Badge
          size="small"
          skin={row.status === "finalized" ? "success" : "standard"}
          uppercase={false}
        >
          {row.status === "finalized" ? "Đã chốt" : row.status}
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
      {/* Role Scope & Governance Banner */}
      <SectionHelper
        skin="standard"
        title={`Phạm vi dữ liệu & Quản trị — ${scopeInfo.badge}`}
        fullWidth
      >
        <Box direction="vertical" gap="SP1">
          <Text size="small">{scopeInfo.text}</Text>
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
      </SectionHelper>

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
                  Chế độ <strong>Zero-Template Auto-Detect</strong> đang bật: tải lên bất kỳ
                  tệp bảng điểm <code>.xlsx</code> hoặc gói <code>.zip</code> nào (kể cả môn
                  hoàn toàn mới, số CLO 2..6+, tỷ trọng 40/60, 30/70, 50/50 hay 100% QT).
                  Hệ thống tự suy luận schema từ tiêu đề cột, công thức Excel và đề cương PDF/Word.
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
                      Làm tròn: {selectedCourse.rounding_mode}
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
                      return (
                        <Text key={cr.key} size="tiny">
                          • <strong>{cr.key}</strong> ({cr.component}, {Math.round(cr.weight_hp * 100)}% HP, max {cr.max_raw},{" "}
                          {cr.scoring_mode}) → {splits || "Ngoài CLO"}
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
            title="Nạp Bảng điểm (.xlsx / .zip) hoặc Demo Thực tế"
            subtitle="Hỗ trợ cả bảng điểm đơn lẻ lẫn trọn gói .zip chứa DCCT, Rubric, Khung đề"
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
                      Tải lên .xlsx / .zip ({selectedCourseCode})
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
                      Phân tích cấu trúc trước (Wizard)
                    </Button>
                  )}
                </FileUpload>
              </Box>

              {uploadError && (
                <SectionHelper skin="danger" size="small" fullWidth>
                  {uploadError}
                </SectionHelper>
              )}

              <Divider />
              {visibleDemoTriggers.length > 0 ? (
                <>
                  <Text size="small" weight="bold">
                    Kích hoạt nhanh Bộ dữ liệu Thực tế trong phạm vi của bạn
                  </Text>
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
                          Chạy {d.code}
                        </Button>
                      </Box>
                    ))}
                  </div>
                </>
              ) : (
                <SectionHelper
                  skin="standard"
                  title="Chế độ Zero-Template Upload & Auto-Infer Wizard"
                  fullWidth
                >
                  Tài khoản giảng viên mới đăng ký có toàn quyền tải lên tệp bảng điểm{" "}
                  <code>.xlsx</code> hoặc trọn gói <code>.zip</code> của bất kỳ học phần nào.
                  Chọn <strong>Tự động nhận diện (AUTO)</strong> hoặc{" "}
                  <strong>Phân tích cấu trúc trước (Wizard)</strong> ở trên để hệ thống suy luận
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
                Batch được nạp từ tệp bảng điểm đơn lẻ ({activeBatch.source_filename}).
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
                Chưa có đợt nhập điểm nào trong phạm vi của bạn
              </Text>
              <Text size="small" secondary>
                Hãy tải lên tệp bảng điểm <code>.xlsx</code> hoặc gói hồ sơ <code>.zip</code> ở
                khung phía trên (hoặc chọn phân tích bằng Auto-Infer Wizard) để bắt đầu tính CLO.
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
                    <span>Lịch sử Đợt nhập điểm</span>
                  </Box>
                </TableToolbar.Title>
              </TableToolbar.ItemGroup>
              <TableToolbar.ItemGroup position="end">
                <TableToolbar.Label>{batches.length} batch</TableToolbar.Label>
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
