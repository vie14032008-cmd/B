import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Badge,
  Box,
  Page,
  SectionHelper,
  Tabs,
} from "@wix/design-system";
import { TelemetryBar } from "./components/TelemetryBar";
import { ShowcaseTab } from "./components/ShowcaseTab";
import { WorkspaceTab } from "./components/WorkspaceTab";
import { AnalyticsTab } from "./components/AnalyticsTab";
import { AgentConsoleTab } from "./components/AgentConsoleTab";
import { apiClient, type ApiMetric } from "./services/api";
import { OFFLINE_BATCH_LIST, OFFLINE_BATCH_MAP, OFFLINE_COURSES } from "./data/offlineFallback";
import type {
  AuthUser,
  BatchDetailDTO,
  BatchListItemDTO,
  CourseCode,
  CoursePreset,
  TelemetryState,
} from "./types/qt06";

function getContainerTier(
  width: number
): TelemetryState["containerTier"] {
  if (width < 600) return "Compact (<600px)";
  if (width < 960) return "Medium (600-959px)";
  return "Expanded (>=960px)";
}

export const App: React.FC = () => {
  const shellRef = useRef<HTMLDivElement | null>(null);
  const [activeTabId, setActiveTabId] = useState<number>(1);
  const [gatewayUrl, setGatewayUrl] = useState<string>("http://127.0.0.1:8000");
  const [user, setUser] = useState<AuthUser | null>(null);
  const [courses, setCourses] = useState<CoursePreset[]>(OFFLINE_COURSES);
  const [selectedCourseCode, setSelectedCourseCode] = useState<CourseCode>("CMP6086");
  const [batches, setBatches] = useState<BatchListItemDTO[]>(OFFLINE_BATCH_LIST);
  const [activeBatch, setActiveBatch] = useState<BatchDetailDTO | null>(
    OFFLINE_BATCH_MAP.CMP6086
  );
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<{
    skin: "success" | "warning" | "danger" | "standard";
    text: string;
  } | null>(null);

  const [telemetry, setTelemetry] = useState<TelemetryState>(() => ({
    windowWidth: typeof window !== "undefined" ? window.innerWidth : 1280,
    windowHeight: typeof window !== "undefined" ? window.innerHeight : 800,
    dpr: typeof window !== "undefined" ? window.devicePixelRatio || 1 : 1,
    containerWidth: typeof window !== "undefined" ? window.innerWidth : 1280,
    containerTier: getContainerTier(
      typeof window !== "undefined" ? window.innerWidth : 1280
    ),
    lastProcessTimeMs: null,
    lastRoundTripMs: null,
    sseStatus: "connecting",
    lastSseEvent: null,
    gatewayOnline: false,
  }));

  const applyMetric = useCallback((metric: ApiMetric) => {
    setTelemetry((prev) => ({
      ...prev,
      lastProcessTimeMs: metric.processTimeMs ?? prev.lastProcessTimeMs,
      lastRoundTripMs: metric.roundTripMs,
      gatewayOnline: !metric.offline,
    }));
  }, []);

  // Viewport & @container ResizeObserver telemetry
  useEffect(() => {
    const updateWindowMetrics = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      const cw = shellRef.current?.clientWidth ?? w;
      setTelemetry((prev) => ({
        ...prev,
        windowWidth: w,
        windowHeight: h,
        dpr: window.devicePixelRatio || 1,
        containerWidth: cw,
        containerTier: getContainerTier(cw),
      }));
    };

    updateWindowMetrics();
    window.addEventListener("resize", updateWindowMetrics);
    let ro: ResizeObserver | null = null;
    if (shellRef.current && typeof ResizeObserver !== "undefined") {
      ro = new ResizeObserver((entries) => {
        const entry = entries[0];
        if (entry) {
          const cw = Math.round(entry.contentRect.width);
          setTelemetry((prev) => ({
            ...prev,
            containerWidth: cw,
            containerTier: getContainerTier(cw),
          }));
        }
      });
      ro.observe(shellRef.current);
    }
    return () => {
      window.removeEventListener("resize", updateWindowMetrics);
      ro?.disconnect();
    };
  }, []);

  const bootstrapData = useCallback(async () => {
    setBusy(true);
    try {
      // Auto login admin for demo showcase so all 4 courses/batches are immediately accessible
      const loginRes = await apiClient.login("admin", "admin1234");
      applyMetric(loginRes.metric);
      setUser(loginRes.data.user);

      const [cRes, bRes] = await Promise.all([
        apiClient.getCourses(),
        apiClient.getBatches(),
      ]);
      applyMetric(cRes.metric);
      applyMetric(bRes.metric);
      if (cRes.data.length > 0) setCourses(cRes.data);
      if (bRes.data.length > 0) {
        setBatches(bRes.data);
        const detailRes = await apiClient.getBatchDetail(bRes.data[0].id);
        applyMetric(detailRes.metric);
        setActiveBatch(detailRes.data);
      }
    } finally {
      setBusy(false);
    }
  }, [applyMetric]);

  useEffect(() => {
    void bootstrapData();
  }, [bootstrapData]);

  // SSE Live Sync (/api/v1/events/stream)
  useEffect(() => {
    if (!telemetry.gatewayOnline) {
      setTelemetry((prev) => ({ ...prev, sseStatus: "offline" }));
      return;
    }

    setTelemetry((prev) => ({ ...prev, sseStatus: "connecting" }));
    const sse = new EventSource(apiClient.getSseUrl());

    sse.onopen = () => {
      setTelemetry((prev) => ({ ...prev, sseStatus: "connected" }));
    };

    sse.onmessage = (ev) => {
      setTelemetry((prev) => ({
        ...prev,
        sseStatus: "connected",
        lastSseEvent: ev.data?.slice(0, 60) || "sync",
      }));
      void apiClient.getBatches().then((res) => {
        applyMetric(res.metric);
        setBatches(res.data);
      });
    };

    const handleNamedEvent = (ev: MessageEvent) => {
      setTelemetry((prev) => ({
        ...prev,
        sseStatus: "connected",
        lastSseEvent: `${ev.type}: ${String(ev.data ?? "").slice(0, 48)}`,
      }));
    };

    sse.addEventListener("batch_created", handleNamedEvent);
    sse.addEventListener("batch_updated", handleNamedEvent);
    sse.addEventListener("batch_recalculated", handleNamedEvent);
    sse.addEventListener("batch_finalized", handleNamedEvent);
    sse.addEventListener("course_saved", handleNamedEvent);
    sse.addEventListener("heartbeat", handleNamedEvent);

    sse.onerror = () => {
      setTelemetry((prev) => ({
        ...prev,
        sseStatus: "reconnecting",
      }));
    };

    return () => {
      sse.close();
    };
  }, [telemetry.gatewayOnline, gatewayUrl, applyMetric]);

  const handleGatewayUrlChange = (url: string) => {
    apiClient.setBaseUrl(url);
    setGatewayUrl(url);
    void bootstrapData();
  };

  const handleLogin = async (username: string, password: string) => {
    setBusy(true);
    try {
      const res = await apiClient.login(username, password);
      applyMetric(res.metric);
      setUser(res.data.user);
      const bRes = await apiClient.getBatches();
      applyMetric(bRes.metric);
      setBatches(bRes.data);
      setBanner({
        skin: "success",
        text: `Đã đăng nhập với tài khoản ${res.data.user.username} (${res.data.user.role}).`,
      });
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Đăng nhập thất bại: ${err instanceof Error ? err.message : "Lỗi xác thực"}`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleTriggerDemo = async (courseCode: CourseCode) => {
    setBusy(true);
    try {
      const res = await apiClient.triggerDemoBatch(courseCode);
      applyMetric(res.metric);
      setActiveBatch(res.data);
      const bRes = await apiClient.getBatches();
      applyMetric(bRes.metric);
      setBatches(bRes.data);
      setActiveTabId(3);
      setBanner({
        skin: "success",
        text: `Đã nạp dữ liệu thực tế ${courseCode} (${res.data.student_count} sinh viên) — chuyển sang tab Phân tích CLO.`,
      });
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Không thể nạp demo ${courseCode}: ${err instanceof Error ? err.message : "Lỗi quyền truy cập hoặc dữ liệu"}`,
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
    try {
      const res = await apiClient.uploadBatch(file, courseCode, classCode);
      applyMetric(res.metric);
      setActiveBatch(res.data);
      setSelectedCourseCode(res.data.course_code);
      const [cRes, bRes] = await Promise.all([
        apiClient.getCourses(),
        apiClient.getBatches(),
      ]);
      applyMetric(cRes.metric);
      applyMetric(bRes.metric);
      if (cRes.data.length > 0) setCourses(cRes.data);
      setBatches(bRes.data);
      setActiveTabId(3);
      setBanner({
        skin: res.metric.offline ? "warning" : "success",
        text: `Đã xử lý tệp ${file.name} cho ${res.data.course_code} (${res.data.student_count} sinh viên).`,
      });
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Nạp tệp thất bại: ${err instanceof Error ? err.message : "Lỗi định dạng hoặc quyền"}`,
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
      applyMetric(res.metric);
      return res.data;
    } finally {
      setBusy(false);
    }
  };

  const handleUploadWithPreset = async (
    file: File,
    preset: (typeof courses)[number],
    classCode: string
  ) => {
    setBusy(true);
    try {
      try {
        const saveRes = await apiClient.saveCoursePreset(preset);
        applyMetric(saveRes.metric);
      } catch {
        // Fallback: uploadBatch also transmits custom_preset_json and upserts in Gateway
      }
      const res = await apiClient.uploadBatch(file, preset.code, classCode, preset);
      applyMetric(res.metric);
      setActiveBatch(res.data);
      setSelectedCourseCode(res.data.course_code);
      const [cRes, bRes] = await Promise.all([
        apiClient.getCourses(),
        apiClient.getBatches(),
      ]);
      applyMetric(cRes.metric);
      applyMetric(bRes.metric);
      if (cRes.data.length > 0) setCourses(cRes.data);
      setBatches(bRes.data);
      setActiveTabId(3);
      setBanner({
        skin: "success",
        text: `Đã lưu quy tắc ${preset.code} và tính CLO thành công (${res.data.student_count} sinh viên).`,
      });
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Lưu quy tắc & nạp tệp thất bại: ${err instanceof Error ? err.message : "Lỗi định dạng hoặc quyền"}`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleOpenBatch = async (batchId: number | string) => {
    setBusy(true);
    try {
      const res = await apiClient.getBatchDetail(batchId);
      applyMetric(res.metric);
      setActiveBatch(res.data);
      setActiveTabId(3);
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Không thể mở Batch #${batchId}: ${err instanceof Error ? err.message : "Lỗi truy cập"}`,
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
      const res = await apiClient.reconcileStudent(batchId, studentId, payload);
      applyMetric(res.metric);
      const detail = await apiClient.getBatchDetail(batchId);
      applyMetric(detail.metric);
      setActiveBatch(detail.data);
      setBanner({
        skin: "success",
        text: `Đã lưu quyết định đối soát cho SV ${studentId} (${payload.field_name} -> ${payload.chosen_source}).`,
      });
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Lưu đối soát thất bại: ${err instanceof Error ? err.message : "Lỗi dữ liệu"}`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleFinalize = async (batchId: number | string) => {
    setBusy(true);
    try {
      const res = await apiClient.finalizeBatch(batchId);
      applyMetric(res.metric);
      const detail = await apiClient.getBatchDetail(batchId);
      applyMetric(detail.metric);
      setActiveBatch(detail.data);
      const bRes = await apiClient.getBatches();
      setBatches(bRes.data);
      setBanner({
        skin: "success",
        text: `Đã Chốt (Finalize) Batch #${batchId} thành công! Sẵn sàng xuất hồ sơ QT06.`,
      });
    } catch (err) {
      setBanner({
        skin: "danger",
        text: `Không thể Chốt (Finalize) Batch #${batchId}: ${err instanceof Error ? err.message : "Còn chênh lệch chưa đối soát"}`,
      });
    } finally {
      setBusy(false);
    }
  };

  const handleExport = async (batchId: number | string, kind: string) => {
    const res = await apiClient.downloadExport(batchId, kind);
    if (res.offline) {
      setBanner({
        skin: "warning",
        text: `Gateway (${gatewayUrl}) chưa chạy nên chưa thể tải file nhị phân '${kind}'. Hãy chạy FastAPI Gateway cổng 8000 để xuất Excel/Word thật.`,
      });
    } else {
      setBanner({
        skin: "success",
        text: `Đang tải xuống biểu mẫu '${kind}' từ Batch #${batchId}.`,
      });
    }
  };

  const handleAskAgent = async (question: string) => {
    setBusy(true);
    try {
      const res = await apiClient.askAgent(question, activeBatch?.id, activeBatch);
      applyMetric(res.metric);
      return {
        answer: res.data.answer,
        tool_traces: res.data.tool_traces,
      };
    } finally {
      setBusy(false);
    }
  };

  return (
    <div ref={shellRef} className="qt06-app-shell">
      <Page height="100dvh">
        <Page.Header
          title="QT06 CLO Automation Portal"
          subtitle="Nền tảng Đánh giá Chuẩn Đầu Ra Học Phần · Microservices + WDS + Cross-Device"
          actionsBar={
            <Box direction="horizontal" gap="SP1" verticalAlign="middle" flexWrap="wrap">
              {user && (
                <Badge skin="neutralStandard" uppercase={false}>
                  {user.username}
                </Badge>
              )}
              {activeBatch && (
                <Badge skin="standard" uppercase={false}>
                  Active: {activeBatch.course_code} ({activeBatch.student_count} SV)
                </Badge>
              )}
            </Box>
          }
        />

        <Page.Tail>
          <Tabs
            activeId={activeTabId}
            type="compactSide"
            scrollOnOverflow
            onClick={(tab) => setActiveTabId(Number(tab.id))}
            items={[
              { id: 1, title: "1. Giới thiệu Nền tảng (Showcase)" },
              { id: 2, title: "2. Không gian Giảng viên (Workspace)" },
              { id: 3, title: "3. Kết quả CLO & Đối soát" },
              { id: 4, title: "4. Trợ lý AI QT06 (Agent)" },
            ]}
          />
        </Page.Tail>

        <Page.Content>
          <Box direction="vertical" gap="SP3" paddingBottom="SP6">
            <TelemetryBar
              telemetry={telemetry}
              gatewayUrl={gatewayUrl}
              onGatewayUrlChange={handleGatewayUrlChange}
              onRetryConnection={() => void bootstrapData()}
            />

            {banner && (
              <SectionHelper
                skin={banner.skin}
                size="small"
                showCloseButton
                onClose={() => setBanner(null)}
                fullWidth
              >
                {banner.text}
              </SectionHelper>
            )}

            {activeTabId === 1 && (
              <ShowcaseTab
                courses={courses}
                onGoWorkspace={() => setActiveTabId(2)}
                onGoAnalytics={() => setActiveTabId(3)}
                onGoAgent={() => setActiveTabId(4)}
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
                onLogin={handleLogin}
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
                busy={busy}
                onReconcile={handleReconcile}
                onFinalize={handleFinalize}
                onExport={handleExport}
                onGoWorkspace={() => setActiveTabId(2)}
              />
            )}

            {activeTabId === 4 && (
              <AgentConsoleTab
                activeBatch={activeBatch}
                busy={busy}
                onAskAgent={handleAskAgent}
              />
            )}
          </Box>
        </Page.Content>
      </Page>
    </div>
  );
};

export default App;
