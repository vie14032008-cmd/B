import React, { Suspense, lazy, useCallback, useEffect, useRef, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Loader,
  Page,
  SectionHelper,
  Tabs,
  Text,
} from "@wix/design-system";
import { AuthGate } from "./components/AuthGate";
import { WorkspaceTab, type UploadValidationReport } from "./components/WorkspaceTab";
import { apiClient, Qt06ApiError } from "./services/api";
import { OFFLINE_COURSES } from "./data/offlineFallback";
import hutechLogoUrl from "./assets/hutech-logo.png";
import type {
  AgentChatTurn,
  AuthUser,
  BatchAiInsightsDTO,
  BatchDetailDTO,
  BatchListItemDTO,
  CourseCode,
  CoursePreset,
  RegisterPayload,
} from "./types/qt06";
import type { HutechSubject } from "./components/HutechCatalogTab";

const ShowcaseTab = lazy(() =>
  import("./components/ShowcaseTab").then((m) => ({ default: m.ShowcaseTab }))
);
const AnalyticsTab = lazy(() =>
  import("./components/AnalyticsTab").then((m) => ({ default: m.AnalyticsTab }))
);
const AgentConsoleTab = lazy(() =>
  import("./components/AgentConsoleTab").then((m) => ({ default: m.AgentConsoleTab }))
);
const HutechCatalogTab = lazy(() =>
  import("./components/HutechCatalogTab").then((m) => ({ default: m.HutechCatalogTab }))
);

function getRoleLabelVi(role: string): string {
  switch (role) {
    case "dept_head":
      return "Trưởng Bộ môn";
    case "faculty_admin":
      return "Ban Chủ nhiệm Khoa";
    case "qa_admin":
    case "admin":
      return "Phòng ĐBCL Trường";
    default:
      return "Giảng viên";
  }
}

export const App: React.FC = () => {
  const [activeTabId, setActiveTabId] = useState<number>(1);
  const [user, setUser] = useState<AuthUser | null>(
    () => apiClient.getStoredSession()?.user ?? null
  );
  const [authError, setAuthError] = useState<string | null>(null);
  const [courses, setCourses] = useState<CoursePreset[]>(OFFLINE_COURSES);
  const [selectedCourseCode, setSelectedCourseCode] = useState<CourseCode>("CMP6086");
  const [batches, setBatches] = useState<BatchListItemDTO[]>([]);
  const [activeBatch, setActiveBatch] = useState<BatchDetailDTO | null>(null);
  const [aiInsights, setAiInsights] = useState<BatchAiInsightsDTO | null>(null);
  const [pendingAgentPrompt, setPendingAgentPrompt] = useState<string | null>(null);
  const [uploadValidationReport, setUploadValidationReport] =
    useState<UploadValidationReport | null>(null);
  const [busy, setBusy] = useState(false);
  const [exportingKind, setExportingKind] = useState<string | null>(null);
  const sseDebounceRef = useRef<number | null>(null);
  const sseAbortRef = useRef<AbortController | null>(null);
  const [banner, setBanner] = useState<{
    skin: "success" | "warning" | "danger" | "standard";
    text: string;
  } | null>(null);

  useEffect(() => {
    if (!user || !activeBatch?.id) {
      setAiInsights(null);
      return;
    }
    let cancelled = false;
    apiClient
      .getBatchAiInsights(Number(activeBatch.id))
      .then((res) => {
        if (!cancelled) setAiInsights(res.data);
      })
      .catch(() => {
        if (!cancelled) setAiInsights(null);
      });
    return () => {
      cancelled = true;
    };
  }, [user, activeBatch?.id, activeBatch?.status]);

  const loadScopedWorkspace = useCallback(async (currentUser: AuthUser) => {
    setBusy(true);
    try {
      const [cRes, bRes] = await Promise.all([
        apiClient.getCourses(),
        apiClient.getBatches(),
      ]);
      if (cRes.data.length > 0) setCourses(cRes.data);
      setBatches(bRes.data);
      if (bRes.data.length > 0) {
        const detailRes = await apiClient.getBatchDetail(bRes.data[0].id);
        setActiveBatch(detailRes.data);
      } else {
        setActiveBatch(null);
      }
      if (currentUser.allowed_courses?.length > 0) {
        setSelectedCourseCode(currentUser.allowed_courses[0] as CourseCode);
      } else {
        setSelectedCourseCode("AUTO");
      }
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    if (user) {
      void loadScopedWorkspace(user);
    }
  }, [user, loadScopedWorkspace]);

  // Auto-dismiss transient toast notifications while preserving manual close
  useEffect(() => {
    if (!banner) return;
    const delayMs =
      banner.skin === "danger" ? 8000 : banner.skin === "warning" ? 6000 : 4000;
    const timer = window.setTimeout(() => setBanner(null), delayMs);
    return () => window.clearTimeout(timer);
  }, [banner]);

  // Scoped SSE live sync with 400ms debounce & AbortController (zero thundering herd)
  useEffect(() => {
    if (!user) return;
    let sse: EventSource | null = null;
    try {
      sse = new EventSource(apiClient.getSseUrl());
      const scheduleRefreshBatches = () => {
        if (sseDebounceRef.current !== null) {
          window.clearTimeout(sseDebounceRef.current);
        }
        sseDebounceRef.current = window.setTimeout(() => {
          sseAbortRef.current?.abort();
          const controller = new AbortController();
          sseAbortRef.current = controller;
          void apiClient
            .getBatches(controller.signal)
            .then((res) => {
              if (!controller.signal.aborted) {
                setBatches(res.data);
              }
            })
            .catch(() => {
              // ignore aborted/offline refreshes
            });
        }, 400);
      };
      sse.addEventListener("batch_created", scheduleRefreshBatches);
      sse.addEventListener("batch_updated", scheduleRefreshBatches);
      sse.addEventListener("batch_recalculated", scheduleRefreshBatches);
      sse.addEventListener("batch_finalized", scheduleRefreshBatches);
    } catch {
      // ignore when gateway offline
    }
    return () => {
      if (sseDebounceRef.current !== null) {
        window.clearTimeout(sseDebounceRef.current);
        sseDebounceRef.current = null;
      }
      sseAbortRef.current?.abort();
      sse?.close();
    };
  }, [user]);

  const handleLogin = async (username: string, password: string) => {
    setBusy(true);
    setAuthError(null);
    try {
      const res = await apiClient.login(username, password);
      setActiveBatch(null);
      setBatches([]);
      setBanner(null);
      setUploadValidationReport(null);
      setUser(res.data.user);
      setActiveTabId(2);
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Tên đăng nhập hoặc mật khẩu không đúng.";
      setAuthError(msg);
    } finally {
      setBusy(false);
    }
  };

  const handleRegister = async (payload: RegisterPayload) => {
    setBusy(true);
    setAuthError(null);
    try {
      const res = await apiClient.register(payload);
      setActiveBatch(null);
      setBatches([]);
      setUploadValidationReport(null);
      setUser(res.data.user);
      setActiveTabId(2);
      setBanner({
        skin: "success",
        text: `Đăng ký thành công tài khoản ${res.data.user.full_name} (${getRoleLabelVi(
          res.data.user.role
        )}).`,
      });
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Không thể đăng ký tài khoản.";
      setAuthError(msg);
    } finally {
      setBusy(false);
    }
  };

  const handleLogout = () => {
    apiClient.logout();
    setUser(null);
    setActiveBatch(null);
    setBatches([]);
    setBanner(null);
    setUploadValidationReport(null);
    setAuthError(null);
    setActiveTabId(1);
  };

  const handleTriggerDemo = async (courseCode: CourseCode) => {
    setBusy(true);
    setUploadValidationReport(null);
    try {
      const res = await apiClient.triggerDemoBatch(courseCode);
      setActiveBatch(res.data);
      const bRes = await apiClient.getBatches();
      setBatches(bRes.data);
      setActiveTabId(3);
      setBanner({
        skin: "success",
        text: `Đã nạp dữ liệu thực tế ${courseCode} (${res.data.student_count} sinh viên) — chuyển sang tab Kết quả CLO.`,
      });
    } catch (err) {
      if (err instanceof Qt06ApiError && err.errors.length > 0) {
        setUploadValidationReport({
          message: err.message,
          errors: err.errors,
          warnings: err.warnings,
        });
      }
      setBanner({
        skin: "danger",
        text: `Không thể nạp demo ${courseCode}: ${
          err instanceof Error ? err.message : "Lỗi quyền truy cập hoặc dữ liệu"
        }`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleUploadFile = async (
    file: File,
    courseCode: string,
    classCode: string
  ) => {
    setBusy(true);
    setUploadValidationReport(null);
    try {
      const res = await apiClient.uploadBatch(file, courseCode, classCode);
      setActiveBatch(res.data);
      setSelectedCourseCode(res.data.course_code);
      const [cRes, bRes] = await Promise.all([
        apiClient.getCourses(),
        apiClient.getBatches(),
      ]);
      if (cRes.data.length > 0) setCourses(cRes.data);
      setBatches(bRes.data);
      setActiveTabId(3);
      setBanner({
        skin: res.metric.offline ? "warning" : "success",
        text: `Đã xử lý tệp ${file.name} cho ${res.data.course_code} (${res.data.student_count} sinh viên).`,
      });
    } catch (err) {
      if (err instanceof Qt06ApiError && err.errors.length > 0) {
        setUploadValidationReport({
          message: err.message,
          errors: err.errors,
          warnings: err.warnings,
        });
      } else {
        setUploadValidationReport({
          message: err instanceof Error ? err.message : "Tệp đầu vào không hợp lệ.",
          errors: [err instanceof Error ? err.message : "Lỗi định dạng hoặc quyền truy cập."],
        });
      }
      setBanner({
        skin: "danger",
        text: `Đã chặn tính điểm: ${
          err instanceof Error ? err.message : "Lỗi định dạng hoặc quyền"
        }`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleInferCourse = async (
    file: File,
    courseCode: string,
    classCode: string
  ) => {
    setBusy(true);
    try {
      const res = await apiClient.inferCourse(file, courseCode, classCode);
      return res.data;
    } finally {
      setBusy(false);
    }
  };

  const handleUploadWithPreset = async (
    file: File,
    preset: CoursePreset,
    classCode: string
  ) => {
    setBusy(true);
    setUploadValidationReport(null);
    try {
      await apiClient.saveCoursePreset(preset);
      const res = await apiClient.uploadBatch(file, preset.code, classCode, preset);
      setActiveBatch(res.data);
      setSelectedCourseCode(res.data.course_code);
      const [cRes, bRes] = await Promise.all([
        apiClient.getCourses(),
        apiClient.getBatches(),
      ]);
      if (cRes.data.length > 0) setCourses(cRes.data);
      setBatches(bRes.data);
      setActiveTabId(3);
      setBanner({
        skin: "success",
        text: `Đã lưu quy tắc ${preset.code} và tính CLO thành công (${res.data.student_count} sinh viên).`,
      });
    } catch (err) {
      if (err instanceof Qt06ApiError && err.errors.length > 0) {
        setUploadValidationReport({
          message: err.message,
          errors: err.errors,
          warnings: err.warnings,
        });
      }
      setBanner({
        skin: "danger",
        text: `Lưu quy tắc & nạp tệp thất bại: ${
          err instanceof Error ? err.message : "Lỗi định dạng hoặc quyền"
        }`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleOpenBatch = async (batchId: number | string) => {
    setBusy(true);
    try {
      const res = await apiClient.getBatchDetail(batchId);
      setActiveBatch(res.data);
      setActiveTabId(3);
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Không thể mở Đợt #${batchId}: ${
          err instanceof Error ? err.message : "Lỗi truy cập"
        }`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleReconcile = async (
    batchId: number | string,
    studentId: string,
    payload: {
      field_name: "QT" | "CK" | "HP";
      chosen_source: "app" | "excel" | "custom";
      custom_value?: number;
      reason: string;
    }
  ) => {
    setBusy(true);
    try {
      await apiClient.reconcileStudent(batchId, studentId, payload);
      const detail = await apiClient.getBatchDetail(batchId);
      setActiveBatch(detail.data);
      setBanner({
        skin: "success",
        text: `Đã lưu quyết định đối soát cho SV ${studentId} (${payload.field_name} -> ${payload.chosen_source}).`,
      });
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Lưu đối soát thất bại: ${
          err instanceof Error ? err.message : "Lỗi dữ liệu"
        }`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleFinalize = async (
    batchId: number | string,
    options?: { confirm_missing_scores?: boolean; missing_score_rule?: string }
  ) => {
    setBusy(true);
    try {
      await apiClient.finalizeBatch(batchId, options);
      const detail = await apiClient.getBatchDetail(batchId);
      setActiveBatch(detail.data);
      const bRes = await apiClient.getBatches();
      setBatches(bRes.data);
      setBanner({
        skin: "success",
        text: `Đã Chốt hồ sơ điểm Đợt #${batchId} thành công! Sẵn sàng xuất biểu mẫu QT06.`,
      });
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Không thể Chốt hồ sơ Đợt #${batchId}: ${
          err instanceof Error ? err.message : "Còn chênh lệch chưa đối soát"
        }`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleExport = async (batchId: number | string, kind: string) => {
    if (exportingKind !== null) return;
    setExportingKind(kind);
    try {
      const res = await apiClient.downloadExport(batchId, kind);
      if (res.offline) {
        setBanner({
          skin: "warning",
          text: `Hệ thống xuất tệp '${kind}' cần kết nối máy chủ QT06 ĐBCL.`,
        });
      } else {
        setBanner({
          skin: "success",
          text: `Đang tải xuống biểu mẫu '${kind}' từ Đợt #${batchId}.`,
        });
      }
    } finally {
      setExportingKind(null);
    }
  };

  const handleAskAgent = async (question: string, history: AgentChatTurn[]) => {
    setBusy(true);
    try {
      const res = await apiClient.askAgent(question, activeBatch?.id, activeBatch, history);
      return {
        answer: res.data.answer,
        tool_traces: res.data.tool_traces,
        engine_mode: res.data.engine_mode,
        model_name: res.data.model_name,
      };
    } finally {
      setBusy(false);
    }
  };

  const handleOpenSubjectInQt06 = (subject: HutechSubject) => {
    if (subject.qt06_supported && subject.preset_code) {
      setSelectedCourseCode(subject.preset_code);
      setBanner({
        skin: "success",
        text: `Đã chọn học phần chuẩn ${subject.code} — ${subject.name}. Bạn có thể bấm chạy Demo hoặc tải lên tệp .xlsx/.zip ngay trong Không gian Giảng viên.`,
      });
    } else {
      setSelectedCourseCode("AUTO");
      setBanner({
        skin: "standard",
        text: `Học phần ${subject.code} — ${subject.name} đã bật chế độ Tự động nhận diện: hãy tải lên tệp Excel hoặc gói hồ sơ ZIP của môn học.`,
      });
    }
    setActiveTabId(2);
  };

  if (!user) {
    return (
      <div className="qt06-app-shell">
        <Page height="100dvh" minWidth={0}>
          <Page.Headnote removePadding>
            <div className="qt06-hutech-brand-bar">
              <div className="qt06-hutech-brand-left">
                <img
                  src={hutechLogoUrl}
                  alt="HUTECH Logo"
                  className="qt06-hutech-logo"
                />
                <div className="qt06-hutech-brand-text">
                  <Text size="small" weight="bold">
                    TRƯỜNG ĐẠI HỌC CÔNG NGHỆ TP.HCM (HUTECH · DKC)
                  </Text>
                  <br />
                  <Text size="tiny" secondary>
                    Hệ thống Đảm bảo Chất lượng &amp; Tự động hóa Đánh giá CLO (QT06)
                  </Text>
                </div>
              </div>
              <Badge size="small" skin="standard" uppercase={false}>
                DKC Portal
              </Badge>
            </div>
          </Page.Headnote>
          <Page.Content>
            <AuthGate
              busy={busy}
              onLogin={handleLogin}
              onRegister={handleRegister}
              errorMessage={authError}
            />
          </Page.Content>
        </Page>
      </div>
    );
  }

  const unitLabel = user.department_name || user.faculty_name || "HUTECH";

  const isWorkflowTab = activeTabId === 2 || activeTabId === 3 || activeTabId === 4;
  const step1Done = Boolean(activeBatch);
  const step2Done = Boolean(activeBatch && activeBatch.status === "finalized");

  return (
    <div className="qt06-app-shell">
      <a className="qt06-skip-link" href="#qt06-main">
        Bỏ qua tới nội dung
      </a>
      <Page height="100dvh" minWidth={0}>
        <Page.Headnote removePadding>
          <div className="qt06-hutech-brand-bar">
            <div className="qt06-hutech-brand-left">
              <img
                src={hutechLogoUrl}
                alt="HUTECH Logo"
                className="qt06-hutech-logo"
              />
              <div className="qt06-hutech-brand-text">
                <Text size="small" weight="bold">
                  TRƯỜNG ĐẠI HỌC CÔNG NGHỆ TP.HCM (HUTECH · DKC)
                </Text>
                <br />
                <Text size="tiny" secondary>
                  Hệ thống Đảm bảo Chất lượng &amp; Tự động hóa Đánh giá CLO (QT06)
                </Text>
              </div>
            </div>
            <Box direction="horizontal" gap="SP1" verticalAlign="middle" flexWrap="wrap">
              <Badge size="small" skin="standard" uppercase={false}>
                {user.full_name} · {getRoleLabelVi(user.role)}
              </Badge>
              <Badge size="small" skin="neutralStandard" uppercase={false}>
                {unitLabel}
              </Badge>
            </Box>
          </div>
        </Page.Headnote>

        <Page.Header
          title="HUTECH QT06 CLO Portal"
          subtitle="Hệ thống ĐBCL · Đo lường Chuẩn Đầu Ra (DKC)"
          actionsBar={
            <Box direction="horizontal" gap="SP1" verticalAlign="middle" flexWrap="wrap">
              {activeBatch && (
                <Badge skin="standard" uppercase={false}>
                  {activeBatch.course_code} · {activeBatch.class_code} ({activeBatch.student_count} SV)
                </Badge>
              )}
              <Button
                size="small"
                priority={activeTabId === 5 ? "primary" : "secondary"}
                onClick={() => setActiveTabId(5)}
              >
                Danh mục DKC
              </Button>
              <Button
                size="small"
                priority={activeTabId === 1 ? "primary" : "secondary"}
                onClick={() => setActiveTabId(1)}
              >
                Giới thiệu
              </Button>
              <Button size="small" priority="secondary" onClick={handleLogout}>
                Đăng xuất
              </Button>
            </Box>
          }
        />

        <Page.Tail>
          <Tabs
            activeId={isWorkflowTab ? activeTabId : undefined}
            type="compactSide"
            scrollOnOverflow
            onClick={(tab) => setActiveTabId(Number(tab.id))}
            items={[
              { id: 2, title: "1. Nhập & Tính điểm" },
              { id: 3, title: "2. Kết quả & Xuất 8 file" },
              { id: 4, title: "3. Trợ lý AI" },
            ]}
          />
        </Page.Tail>

        <Page.Content>
          <main id="qt06-main" tabIndex={-1} aria-label="Nội dung chính">
          <Box direction="vertical" gap="SP3" paddingBottom="SP6">
            {isWorkflowTab && (
              <nav className="qt06-stepper" aria-label="Tiến trình QT06 3 bước">
                <button
                  type="button"
                  className={`qt06-step ${activeTabId === 2 ? "is-active" : ""} ${step1Done ? "is-done" : ""}`}
                  onClick={() => setActiveTabId(2)}
                >
                  <span className="qt06-step__num">{step1Done ? "✓" : "1"}</span>
                  <span className="qt06-step__body">
                    <strong>Tải file &amp; Tính CLO</strong>
                    <span>{step1Done ? `Đã tải ${activeBatch?.course_code}` : "Tải Excel/ZIP hoặc chạy mẫu"}</span>
                  </span>
                </button>
                <button
                  type="button"
                  className={`qt06-step ${activeTabId === 3 ? "is-active" : ""} ${step2Done ? "is-done" : ""}`}
                  onClick={() => setActiveTabId(3)}
                >
                  <span className="qt06-step__num">{step2Done ? "✓" : "2"}</span>
                  <span className="qt06-step__body">
                    <strong>Đối soát &amp; Xuất 8 tệp</strong>
                    <span>
                      {step2Done
                        ? "Đã chốt hồ sơ điểm"
                        : activeBatch
                          ? `${activeBatch.summary.discrepancy_count} chênh lệch · sẵn sàng xem`
                          : "Kiểm tra CLO ≥ 70% & tải ZIP"}
                    </span>
                  </span>
                </button>
                <button
                  type="button"
                  className={`qt06-step ${activeTabId === 4 ? "is-active" : ""}`}
                  onClick={() => setActiveTabId(4)}
                >
                  <span className="qt06-step__num">3</span>
                  <span className="qt06-step__body">
                    <strong>Kiểm toán &amp; Trợ lý AI</strong>
                    <span>Hỏi lỗi công thức, soạn cải tiến</span>
                  </span>
                </button>
              </nav>
            )}
            <Suspense
              fallback={
                <Box align="center" padding="SP6">
                  <Loader size="medium" text="Đang tải phân hệ QT06..." />
                </Box>
              }
            >
              {activeTabId === 1 && (
                <ShowcaseTab
                  courses={courses}
                  onGoWorkspace={() => setActiveTabId(2)}
                  onGoAnalytics={() => setActiveTabId(3)}
                  onGoAgent={() => setActiveTabId(4)}
                  onGoCatalog={() => setActiveTabId(5)}
                />
              )}

              {activeTabId === 2 && (
                <WorkspaceTab
                  user={user}
                  courses={courses}
                  selectedCourseCode={selectedCourseCode}
                  onSelectCourse={setSelectedCourseCode}
                  batches={batches}
                  activeBatch={activeBatch}
                  busy={busy}
                  uploadValidationReport={uploadValidationReport}
                  onClearUploadValidation={() => setUploadValidationReport(null)}
                  onUploadFile={handleUploadFile}
                  onInferCourse={handleInferCourse}
                  onUploadWithPreset={handleUploadWithPreset}
                  onTriggerDemo={handleTriggerDemo}
                  onOpenBatch={handleOpenBatch}
                />
              )}

              {activeTabId === 3 && (
                <AnalyticsTab
                  batch={activeBatch}
                  coursePreset={
                    activeBatch
                      ? courses.find(
                          (c) =>
                            c.code.toUpperCase() === activeBatch.course_code.toUpperCase()
                        ) ?? null
                      : null
                  }
                  aiInsights={aiInsights}
                  busy={busy}
                  exportingKind={exportingKind}
                  onReconcile={handleReconcile}
                  onFinalize={handleFinalize}
                  onExport={handleExport}
                  onGoWorkspace={() => setActiveTabId(2)}
                  onAskAiWithPrompt={(prompt) => {
                    setPendingAgentPrompt(prompt);
                    setActiveTabId(4);
                  }}
                />
              )}

              {activeTabId === 4 && (
                <AgentConsoleTab
                  user={user}
                  activeBatch={activeBatch}
                  busy={busy}
                  pendingPrompt={pendingAgentPrompt}
                  onClearPendingPrompt={() => setPendingAgentPrompt(null)}
                  onAskAgent={handleAskAgent}
                />
              )}

              {activeTabId === 5 && (
                <HutechCatalogTab onOpenSubjectInQt06={handleOpenSubjectInQt06} />
              )}
            </Suspense>
          </Box>
          </main>
        </Page.Content>
      </Page>
      {banner && (
        <div className="qt06-toast-anchor" role="status" aria-live="polite">
          <SectionHelper
            skin={banner.skin}
            size="small"
            showCloseButton
            onClose={() => setBanner(null)}
            fullWidth
          >
            {banner.text}
          </SectionHelper>
        </div>
      )}
    </div>
  );
};

export default App;
