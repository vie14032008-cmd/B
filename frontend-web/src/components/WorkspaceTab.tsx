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
  LockLocked,
  Sparkles,
  UploadExport,
  UserChecked,
} from "@wix/wix-ui-icons-common";
import type {
  AuthUser,
  BatchDetailDTO,
  BatchListItemDTO,
  CourseCode,
  CoursePreset,
} from "../types/qt06";

interface WorkspaceTabProps {
  user: AuthUser | null;
  courses: CoursePreset[];
  selectedCourseCode: CourseCode;
  onSelectCourse: (code: CourseCode) => void;
  batches: BatchListItemDTO[];
  activeBatch: BatchDetailDTO | null;
  busy: boolean;
  onLogin: (username: string, password: string) => Promise<void>;
  onUploadFile: (file: File, courseCode: string, classCode: string) => Promise<void>;
  onTriggerDemo: (courseCode: CourseCode) => Promise<void>;
  onOpenBatch: (batchId: number | string) => Promise<void>;
}

const DEMO_ACCOUNTS: Array<{
  username: string;
  password: string;
  label: string;
  scope: string;
}> = [
  { username: "gv_cmp6086", password: "demo1234", label: "gv_cmp6086", scope: "CMP6086" },
  { username: "gv_cmp1048", password: "demo1234", label: "gv_cmp1048", scope: "CMP1048" },
  { username: "gv_cos120", password: "demo1234", label: "gv_cos120", scope: "COS120" },
  { username: "admin", password: "admin1234", label: "admin (ĐBCL)", scope: "Tất cả" },
];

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
  onLogin,
  onUploadFile,
  onTriggerDemo,
  onOpenBatch,
}) => {
  const [username, setUsername] = useState("gv_cmp6086");
  const [password, setPassword] = useState("demo1234");
  const [classCode, setClassCode] = useState("26DKHA1");
  const [uploadError, setUploadError] = useState<string | null>(null);

  const selectedCourse = useMemo(
    () => courses.find((c) => c.code === selectedCourseCode) ?? courses[0],
    [courses, selectedCourseCode]
  );

  const courseOptions = useMemo(
    () =>
      courses.map((c) =>
        listItemSelectBuilder({
          id: c.code,
          title: `${c.code} — ${c.name}`,
          subtitle: `QT ${Math.round(c.qt_weight * 100)}% / CK ${Math.round(c.ck_weight * 100)}% · ${c.clos.length} CLO`,
          label: `${c.code} — ${c.name}`,
        })
      ),
    [courses]
  );

  const batchColumns: TableColumn<BatchListItemDTO>[] = [
    {
      title: "Batch",
      width: "90px",
      render: (row) => (
        <Text size="small" weight="bold">
          #{row.id}
        </Text>
      ),
    },
    {
      title: "Học phần / Lớp",
      render: (row) => (
        <Box direction="vertical">
          <Text size="small" weight="bold">
            {row.course_code} · {row.class_code}
          </Text>
          <Text size="tiny" secondary ellipsis>
            {row.source_filename}
          </Text>
        </Box>
      ),
    },
    {
      title: "Sĩ số",
      width: "80px",
      render: (row) => <Text size="small">{row.student_count}</Text>,
    },
    {
      title: "Chênh lệch / Bất thường",
      width: "160px",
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
      width: "120px",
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
      width: "150px",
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

  return (
    <Box direction="vertical" gap="SP4" className="qt06-responsive-container">
      {/* Auth & Demo Role Bar */}
      <Card>
        <Card.Header
          title="Xác thực & Phân quyền Giảng viên (RBAC NFR01)"
          subtitle="Đăng nhập nhanh theo tài khoản giảng viên phụ trách học phần hoặc Admin ĐBCL"
          suffix={
            user ? (
              <Badge skin="success" uppercase={false}>
                Đang đăng nhập: {user.username} ({user.role})
              </Badge>
            ) : (
              <Badge skin="warning" uppercase={false}>
                Chưa đăng nhập
              </Badge>
            )
          }
        />
        <Card.Divider />
        <Card.Content>
          <Box direction="vertical" gap="SP3">
            <Box direction="horizontal" gap="SP2" flexWrap="wrap" verticalAlign="bottom">
              <Box width="180px">
                <FormField label="Tài khoản">
                  <Input
                    size="small"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    prefix={<UserChecked />}
                  />
                </FormField>
              </Box>
              <Box width="160px">
                <FormField label="Mật khẩu">
                  <Input
                    size="small"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    prefix={<LockLocked />}
                  />
                </FormField>
              </Box>
              <Button
                size="small"
                disabled={busy}
                onClick={() => onLogin(username, password)}
              >
                Đăng nhập
              </Button>
              <Divider direction="vertical" />
              <Box direction="horizontal" gap="SP1" flexWrap="wrap" verticalAlign="middle">
                <Text size="tiny" secondary>
                  Đăng nhập nhanh:
                </Text>
                {DEMO_ACCOUNTS.map((acc) => (
                  <Button
                    key={acc.username}
                    size="tiny"
                    priority={user?.username === acc.username ? "primary" : "secondary"}
                    disabled={busy}
                    onClick={() => {
                      setUsername(acc.username);
                      setPassword(acc.password);
                      void onLogin(acc.username, acc.password);
                    }}
                  >
                    {acc.label} ({acc.scope})
                  </Button>
                ))}
              </Box>
            </Box>
            {user && (
              <Text size="tiny" secondary>
                Quyền truy cập học phần của <strong>{user.full_name}</strong>:{" "}
                {user.allowed_courses.join(", ")}
              </Text>
            )}
          </Box>
        </Card.Content>
      </Card>

      {/* Course Selector + Upload + 4 Demo Triggers */}
      <Box className="qt06-grid-2col">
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
                    else setClassCode("23DKHA1");
                  }}
                />
              </FormField>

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
              </Box>

              {uploadError && (
                <SectionHelper skin="danger" size="small" fullWidth>
                  {uploadError}
                </SectionHelper>
              )}

              <Divider />
              <Text size="small" weight="bold">
                Kích hoạt nhanh 4 Bộ dữ liệu Thực tế (One-Click Real Dataset Triggers)
              </Text>
              <Box className="qt06-grid-2col">
                {DEMO_TRIGGERS.map((d) => (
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
              </Box>
            </Box>
          </Card.Content>
        </Card>
      </Box>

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
              <Box className="qt06-grid-auto">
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
              </Box>
            ) : (
              <Text size="small" secondary>
                Batch được nạp từ tệp bảng điểm đơn lẻ ({activeBatch.source_filename}).
              </Text>
            )}
          </Card.Content>
        </Card>
      )}

      {/* Batch History Table */}
      <Card hideOverflow>
        <Table data={batches} columns={batchColumns}>
          <TableToolbar>
            <TableToolbar.ItemGroup position="start">
              <TableToolbar.Title>
                <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                  <Checklist />
                  <span>Lịch sử các Đợt nhập điểm (Import Batches)</span>
                </Box>
              </TableToolbar.Title>
            </TableToolbar.ItemGroup>
            <TableToolbar.ItemGroup position="end">
              <TableToolbar.Label>{batches.length} batch</TableToolbar.Label>
            </TableToolbar.ItemGroup>
          </TableToolbar>
          <div className="qt06-table-scroll">
            <Table.Content />
          </div>
        </Table>
      </Card>
    </Box>
  );
};
