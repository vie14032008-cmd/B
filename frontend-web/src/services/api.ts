import type {
  AgentAskResponse,
  AuthSession,
  BatchDetailDTO,
  BatchListItemDTO,
  CourseCode,
  CourseInferResponse,
  CoursePreset,
  OrgFaculty,
  RegisterPayload,
} from "../types/qt06";
import {
  HUTECH_MAJORS,
  HUTECH_SUBJECTS,
  type HutechMajor,
  type HutechSubject,
} from "../data/hutechCatalogData";
import {
  OFFLINE_BATCH_MAP,
  OFFLINE_COURSES,
  buildOfflineAgentResponse,
} from "../data/offlineFallback";
import { OFFLINE_ORG_UNITS, OFFLINE_SEEDED_USERS } from "../data/offlineOrgUnits";
import {
  normalizeCoursePreset,
  normalizeOrgUnits,
  toBackendCoursePreset,
} from "./mappers";

export { OFFLINE_ORG_UNITS };

export interface ApiMetric {
  processTimeMs: number | null;
  roundTripMs: number;
  offline: boolean;
}

export interface ApiResult<T> {
  data: T;
  metric: ApiMetric;
}

export class Qt06ApiError extends Error {
  status: number;
  code?: string;
  errors: string[];
  warnings: string[];

  constructor(
    message: string,
    status: number,
    errors: string[] = [],
    warnings: string[] = [],
    code?: string
  ) {
    super(message);
    this.name = "Qt06ApiError";
    this.status = status;
    this.code = code;
    this.errors = errors;
    this.warnings = warnings;
  }
}

const DEFAULT_GATEWAY = import.meta.env.VITE_API_URL ?? "";
const TOKEN_STORAGE_KEY = "qt06_auth_token";
const USER_STORAGE_KEY = "qt06_auth_user";

export class Qt06ApiClient {
  private baseUrl: string;
  private token: string | null = null;
  private currentUser: AuthSession["user"] | null = null;
  private offlineBatches: Map<string, BatchDetailDTO> = new Map();
  private offlineUsers: Map<string, AuthSession["user"]> = new Map(
    Object.entries(OFFLINE_SEEDED_USERS)
  );

  constructor(baseUrl = DEFAULT_GATEWAY) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    for (const b of Object.values(OFFLINE_BATCH_MAP)) {
      const copy = structuredClone(b);
      copy.faculty_code = copy.faculty_code ?? "CNTT";
      copy.department_code =
        copy.course_code === "COS120" || copy.course_code === "COS321"
          ? "BM_KHMT"
          : "BM_KHDL";
      if (copy.course_code === "COS321") {
        copy.owner_username = "gv_cos120";
      } else if (copy.course_code === "CMP1048") {
        copy.owner_username = "gv_cmp1048";
      }
      this.offlineBatches.set(String(copy.id), copy);
    }
    if (typeof window !== "undefined") {
      try {
        const savedToken = window.sessionStorage.getItem(TOKEN_STORAGE_KEY);
        const savedUser = window.sessionStorage.getItem(USER_STORAGE_KEY);
        if (savedToken && savedUser) {
          this.token = savedToken;
          this.currentUser = JSON.parse(savedUser) as AuthSession["user"];
        }
      } catch {
        this.token = null;
        this.currentUser = null;
      }
    }
  }

  getStoredSession(): AuthSession | null {
    if (this.token && this.currentUser) {
      return {
        access_token: this.token,
        token_type: "bearer",
        user: this.currentUser,
      };
    }
    return null;
  }

  private persistSession(session: AuthSession | null) {
    this.token = session?.access_token ?? null;
    this.currentUser = session?.user ?? null;
    if (typeof window === "undefined") return;
    try {
      if (session) {
        window.sessionStorage.setItem(TOKEN_STORAGE_KEY, session.access_token);
        window.sessionStorage.setItem(
          USER_STORAGE_KEY,
          JSON.stringify(session.user)
        );
      } else {
        window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
        window.sessionStorage.removeItem(USER_STORAGE_KEY);
      }
    } catch {
      // ignore storage quota errors
    }
  }

  logout() {
    this.persistSession(null);
  }

  setBaseUrl(url: string) {
    this.baseUrl = url.replace(/\/+$/, "");
  }

  getBaseUrl(): string {
    return this.baseUrl;
  }

  setToken(token: string | null) {
    this.token = token;
  }

  getSseUrl(): string {
    const base = `${this.baseUrl}/api/v1/events/stream`;
    return this.token ? `${base}?token=${encodeURIComponent(this.token)}` : base;
  }

  private async request<T>(
    path: string,
    init: RequestInit = {},
    timeoutMs = 15000
  ): Promise<{ json: T; metric: ApiMetric }> {
    const headers = new Headers(init.headers ?? {});
    if (this.token) {
      headers.set("Authorization", `Bearer ${this.token}`);
    }
    const t0 = performance.now();
    const controller = new AbortController();
    const onExtAbort = () => controller.abort();
    if (init.signal) {
      if (init.signal.aborted) {
        controller.abort();
      } else {
        init.signal.addEventListener("abort", onExtAbort, { once: true });
      }
    }
    const timer = window.setTimeout(() => controller.abort(), timeoutMs);
    try {
      const res = await fetch(`${this.baseUrl}${path}`, {
        ...init,
        headers,
        signal: controller.signal,
      });
      const rt = Math.round(performance.now() - t0);
      const procRaw = res.headers.get("X-Process-Time-Ms");
      const proc = procRaw ? Number.parseFloat(procRaw) : null;
      if (!res.ok) {
        const rawText = await res.text().catch(() => res.statusText);
        try {
          const parsed = JSON.parse(rawText) as {
            detail?:
              | string
              | {
                  code?: string;
                  message?: string;
                  errors?: string[];
                  warnings?: string[];
                };
          };
          if (parsed?.detail && typeof parsed.detail === "object") {
            const d = parsed.detail;
            throw new Qt06ApiError(
              d.message || `HTTP ${res.status}`,
              res.status,
              Array.isArray(d.errors) ? d.errors : [],
              Array.isArray(d.warnings) ? d.warnings : [],
              d.code
            );
          }
          if (typeof parsed?.detail === "string") {
            throw new Qt06ApiError(parsed.detail, res.status);
          }
        } catch (parseErr) {
          if (parseErr instanceof Qt06ApiError) {
            throw parseErr;
          }
        }
        throw new Qt06ApiError(`HTTP ${res.status}: ${rawText}`, res.status);
      }
      const json = (await res.json()) as T;
      return {
        json,
        metric: {
          processTimeMs: Number.isFinite(proc) ? proc : null,
          roundTripMs: rt,
          offline: false,
        },
      };
    } finally {
      window.clearTimeout(timer);
      if (init.signal) {
        init.signal.removeEventListener("abort", onExtAbort);
      }
    }
  }

  async login(username: string, password: string): Promise<ApiResult<AuthSession>> {
    try {
      const res = await this.request<AuthSession>("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      this.persistSession(res.json);
      return { data: res.json, metric: res.metric };
    } catch (err) {
      if (err instanceof Qt06ApiError && (err.status === 401 || err.status === 403)) {
        throw err;
      }
      const msg = err instanceof Error ? err.message : "";
      if (msg.startsWith("HTTP 401") || msg.startsWith("HTTP 403")) {
        throw err;
      }
      const seeded = this.offlineUsers.get(username);
      const userObj: AuthSession["user"] = seeded ?? {
        username,
        full_name: `Giảng viên (${username})`,
        email: `${username}@hutech.edu.vn`,
        role: "lecturer",
        faculty_code: "CNTT",
        faculty_name: "Khoa Công nghệ Thông tin",
        department_code: "BM_KHDL",
        department_name: "Bộ môn Khoa học dữ liệu & AI",
        allowed_courses: [],
      };
      const session: AuthSession = {
        access_token: `offline-demo-${username}`,
        token_type: "bearer",
        user: userObj,
      };
      this.persistSession(session);
      return {
        data: session,
        metric: { processTimeMs: 1.2, roundTripMs: 2, offline: true },
      };
    }
  }

  async register(payload: RegisterPayload): Promise<ApiResult<AuthSession>> {
    try {
      const res = await this.request<AuthSession>("/api/v1/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      this.persistSession(res.json);
      return { data: res.json, metric: res.metric };
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      if (msg.startsWith("HTTP 4")) {
        throw err;
      }
      const faculty =
        OFFLINE_ORG_UNITS.find((f) => f.code === payload.faculty_code) ??
        OFFLINE_ORG_UNITS[0];
      const dept =
        faculty.departments.find((d) => d.code === payload.department_code) ??
        faculty.departments[0];
      const newUser: AuthSession["user"] = {
        username: payload.username,
        full_name: payload.full_name,
        email: payload.email || `${payload.username}@hutech.edu.vn`,
        role: payload.role,
        faculty_code: faculty.code,
        faculty_name: faculty.name,
        department_code: payload.role === "faculty_admin" ? "ALL" : dept.code,
        department_name:
          payload.role === "faculty_admin" ? `Toàn ${faculty.name}` : dept.name,
        allowed_courses: [],
      };
      this.offlineUsers.set(payload.username, newUser);
      const session: AuthSession = {
        access_token: `offline-demo-${payload.username}`,
        token_type: "bearer",
        user: newUser,
      };
      this.persistSession(session);
      return {
        data: session,
        metric: { processTimeMs: 1.5, roundTripMs: 3, offline: true },
      };
    }
  }

  async getOrgUnits(): Promise<ApiResult<OrgFaculty[]>> {
    try {
      const res = await this.request<unknown>("/api/v1/auth/org-units");
      return {
        data: normalizeOrgUnits(res.json, OFFLINE_ORG_UNITS),
        metric: res.metric,
      };
    } catch {
      return {
        data: OFFLINE_ORG_UNITS,
        metric: { processTimeMs: 0.4, roundTripMs: 1, offline: true },
      };
    }
  }

  async getCourses(): Promise<ApiResult<CoursePreset[]>> {
    try {
      const res = await this.request<
        Array<Record<string, unknown>> | { courses: Array<Record<string, unknown>> }
      >("/api/v1/courses");
      const rawList = Array.isArray(res.json) ? res.json : res.json.courses ?? [];
      return { data: rawList.map(normalizeCoursePreset), metric: res.metric };
    } catch {
      return {
        data: OFFLINE_COURSES,
        metric: { processTimeMs: 0.8, roundTripMs: 1, offline: true },
      };
    }
  }

  async inferCourse(
    file: File,
    courseCode?: string,
    classCode?: string
  ): Promise<ApiResult<CourseInferResponse>> {
    const form = new FormData();
    form.append("file", file);
    if (courseCode && courseCode.trim() && courseCode.trim().toUpperCase() !== "AUTO") {
      form.append("course_code", courseCode.trim().toUpperCase());
    }
    if (classCode && classCode.trim()) {
      form.append("class_code", classCode.trim());
    }
    const res = await this.request<
      Omit<CourseInferResponse, "preset"> & {
        preset: Record<string, unknown>;
      }
    >("/api/v1/courses/infer", {
      method: "POST",
      body: form,
    });
    return {
      data: {
        ...res.json,
        preset: normalizeCoursePreset(res.json.preset),
      },
      metric: res.metric,
    };
  }

  async saveCoursePreset(preset: CoursePreset): Promise<ApiResult<CoursePreset>> {
    const code = preset.code.trim().toUpperCase();
    const res = await this.request<Record<string, unknown>>(
      `/api/v1/courses/${encodeURIComponent(code)}`,
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(toBackendCoursePreset(preset)),
      }
    );
    return { data: normalizeCoursePreset(res.json), metric: res.metric };
  }

  async recalculateBatch(
    batchId: number | string,
    preset?: CoursePreset
  ): Promise<ApiResult<BatchDetailDTO>> {
    const res = await this.request<BatchDetailDTO>(
      `/api/v1/batches/${batchId}/recalculate`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: preset ? JSON.stringify(toBackendCoursePreset(preset)) : undefined,
      }
    );
    return { data: res.json, metric: res.metric };
  }

  async getBatches(signal?: AbortSignal): Promise<ApiResult<BatchListItemDTO[]>> {
    try {
      const res = await this.request<BatchListItemDTO[] | { batches: BatchListItemDTO[] }>(
        "/api/v1/batches",
        { signal }
      );
      const list = Array.isArray(res.json) ? res.json : res.json.batches ?? [];
      return { data: list, metric: res.metric };
    } catch {
      const u = this.currentUser;
      const allBatches = Array.from(this.offlineBatches.values());
      const scoped = u
        ? allBatches.filter((b) => {
            if (u.role === "admin" || u.role === "qa_admin") return true;
            if (u.role === "faculty_admin") {
              return (b.faculty_code ?? "CNTT") === (u.faculty_code ?? "CNTT");
            }
            if (u.role === "dept_head") {
              return (b.department_code ?? "BM_KHDL") === (u.department_code ?? "BM_KHDL");
            }
            return b.owner_username === u.username;
          })
        : [];
      const list: BatchListItemDTO[] = scoped.map((b) => ({
        id: b.id,
        course_code: b.course_code,
        course_name: b.course_name,
        class_code: b.class_code,
        group_code: b.group_code,
        academic_year: b.academic_year,
        semester: b.semester,
        lecturer_name: b.lecturer_name,
        owner_username: b.owner_username,
        faculty_code: b.faculty_code,
        department_code: b.department_code,
        status: b.status,
        source_filename: b.source_filename,
        student_count: b.students.length,
        discrepancy_count: b.discrepancy_count,
        anomaly_count: b.anomaly_count,
        created_at: b.created_at,
        updated_at: b.updated_at,
      }));
      return {
        data: list,
        metric: { processTimeMs: 1.0, roundTripMs: 2, offline: true },
      };
    }
  }

  async triggerDemoBatch(courseCode: CourseCode): Promise<ApiResult<BatchDetailDTO>> {
    try {
      const res = await this.request<BatchDetailDTO>(
        `/api/v1/batches/demo/${encodeURIComponent(courseCode)}`,
        { method: "POST" }
      );
      return { data: res.json, metric: res.metric };
    } catch (err) {
      if (err instanceof Qt06ApiError && err.status >= 400 && err.status < 500) {
        throw err;
      }
      const snap = structuredClone(OFFLINE_BATCH_MAP[courseCode]);
      this.offlineBatches.set(String(snap.id), snap);
      return {
        data: snap,
        metric: { processTimeMs: 2.5, roundTripMs: 4, offline: true },
      };
    }
  }

  async uploadBatch(
    file: File,
    courseCode: string,
    classCode: string,
    customPreset?: CoursePreset
  ): Promise<ApiResult<BatchDetailDTO>> {
    const form = new FormData();
    form.append("file", file);
    if (courseCode && courseCode.trim() && courseCode.trim().toUpperCase() !== "AUTO") {
      form.append("course_code", courseCode.trim().toUpperCase());
    }
    if (classCode && classCode.trim()) {
      form.append("class_code", classCode.trim());
    }
    if (customPreset) {
      form.append("custom_preset_json", JSON.stringify(toBackendCoursePreset(customPreset)));
    }
    try {
      const res = await this.request<BatchDetailDTO>(
        "/api/v1/batches/upload",
        {
          method: "POST",
          body: form,
        },
        30000
      );
      return { data: res.json, metric: res.metric };
    } catch (err) {
      if (err instanceof Qt06ApiError && err.status >= 400 && err.status < 500) {
        throw err;
      }
      const code = (["CMP6086", "CMP1048", "COS120", "COS321"].includes(courseCode)
        ? courseCode
        : "CMP6086") as CourseCode;
      const snap = structuredClone(OFFLINE_BATCH_MAP[code]);
      snap.id = Date.now();
      snap.class_code = classCode || snap.class_code;
      snap.owner_username = this.currentUser?.username ?? snap.owner_username;
      snap.lecturer_name = this.currentUser?.full_name ?? snap.lecturer_name;
      snap.faculty_code = this.currentUser?.faculty_code ?? "CNTT";
      snap.department_code = this.currentUser?.department_code ?? "BM_KHDL";
      snap.source_filename = `${file.name} (Offline Preview)`;
      snap.warnings = [
        `API Gateway chưa phản hồi (${err instanceof Error ? err.message : "offline"}). Hiển thị bản xem trước chuẩn hóa cho ${code}.`,
        ...snap.warnings,
      ];
      this.offlineBatches.set(String(snap.id), snap);
      return {
        data: snap,
        metric: { processTimeMs: 3.1, roundTripMs: 5, offline: true },
      };
    }
  }

  async getBatchDetail(
    batchId: number | string,
    filter: "all" | "discrepancy" = "all"
  ): Promise<ApiResult<BatchDetailDTO>> {
    try {
      const res = await this.request<BatchDetailDTO>(
        `/api/v1/batches/${encodeURIComponent(String(batchId))}?filter=${filter}`
      );
      return { data: res.json, metric: res.metric };
    } catch {
      const found =
        this.offlineBatches.get(String(batchId)) ??
        structuredClone(OFFLINE_BATCH_MAP.CMP6086);
      const copy = structuredClone(found);
      if (filter === "discrepancy") {
        copy.students = copy.students.filter((s) => s.has_discrepancy);
      }
      return {
        data: copy,
        metric: { processTimeMs: 1.4, roundTripMs: 2, offline: true },
      };
    }
  }

  async reconcileStudent(
    batchId: number | string,
    studentId: string,
    payload: {
      field_name: "QT" | "CK" | "HP";
      chosen_source: "app" | "excel" | "custom";
      custom_value?: number;
      reason: string;
    }
  ): Promise<ApiResult<BatchDetailDTO | { ok: boolean }>> {
    try {
      const res = await this.request<BatchDetailDTO | { ok: boolean }>(
        `/api/v1/batches/${encodeURIComponent(String(batchId))}/students/${encodeURIComponent(
          studentId
        )}/reconcile`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      );
      return { data: res.json, metric: res.metric };
    } catch (err) {
      if (err instanceof Qt06ApiError && err.status >= 400 && err.status < 500) {
        throw err;
      }
      const batch = this.offlineBatches.get(String(batchId));
      if (batch) {
        const st = batch.students.find((s) => s.student_id === studentId);
        if (st) {
          const calcVal =
            payload.field_name === "QT"
              ? st.calc_qt
              : payload.field_name === "CK"
                ? st.calc_ck
                : st.calc_total;
          const excelVal =
            payload.field_name === "QT"
              ? st.excel_qt
              : payload.field_name === "CK"
                ? st.excel_ck
                : st.excel_total;
          const chosenValue =
            payload.chosen_source === "app"
              ? (calcVal ?? 0)
              : payload.chosen_source === "excel"
                ? (excelVal ?? 0)
                : (payload.custom_value ?? 0);

          st.reconciled_values = {
            ...st.reconciled_values,
            [payload.field_name]: chosenValue,
          };
          batch.decisions = [
            ...batch.decisions.filter(
              (d) => !(d.student_id === studentId && d.field_name === payload.field_name)
            ),
            {
              id: Date.now(),
              batch_id: Number(batchId),
              student_id: studentId,
              field_name: payload.field_name,
              chosen_source: payload.chosen_source,
              chosen_value: chosenValue,
              reason: payload.reason,
              decided_by: "offline-lecturer",
              decided_at: new Date().toISOString(),
            },
          ];
          const decided = new Set(
            batch.decisions
              .filter((d) => d.student_id === studentId)
              .map((d) => d.field_name)
          );
          if (!st.discrepancy_fields.some((f) => !decided.has(f))) {
            st.has_discrepancy = false;
          }
          batch.discrepancy_count = batch.students.filter((s) => s.has_discrepancy).length;
          batch.summary.discrepancy_count = batch.discrepancy_count;
        }
        return {
          data: structuredClone(batch),
          metric: { processTimeMs: 1.5, roundTripMs: 3, offline: true },
        };
      }
      return {
        data: { ok: true },
        metric: { processTimeMs: 1.5, roundTripMs: 3, offline: true },
      };
    }
  }

  async finalizeBatch(
    batchId: number | string,
    options?: { confirm_missing_scores?: boolean; missing_score_rule?: string }
  ): Promise<ApiResult<BatchDetailDTO | { status: string }>> {
    try {
      const hasBody = Boolean(options);
      const res = await this.request<BatchDetailDTO | { status: string }>(
        `/api/v1/batches/${encodeURIComponent(String(batchId))}/finalize`,
        {
          method: "POST",
          ...(hasBody
            ? {
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  confirm_missing_scores: Boolean(options?.confirm_missing_scores),
                  missing_score_rule: options?.missing_score_rule ?? "",
                }),
              }
            : {}),
        }
      );
      return { data: res.json, metric: res.metric };
    } catch (err) {
      if (err instanceof Qt06ApiError && err.status >= 400 && err.status < 500) {
        throw err;
      }
      const batch = this.offlineBatches.get(String(batchId));
      if (batch) {
        batch.status = "finalized";
        return {
          data: structuredClone(batch),
          metric: { processTimeMs: 1.1, roundTripMs: 2, offline: true },
        };
      }
      return {
        data: { status: "finalized" },
        metric: { processTimeMs: 1.1, roundTripMs: 2, offline: true },
      };
    }
  }

  async downloadExport(batchId: number | string, kind: string): Promise<{ offline: boolean }> {
    const url = `${this.baseUrl}/api/v1/batches/${encodeURIComponent(
      String(batchId)
    )}/export/${encodeURIComponent(kind)}`;
    try {
      const headers = new Headers();
      if (this.token) headers.set("Authorization", `Bearer ${this.token}`);
      const controller = new AbortController();
      const timer = window.setTimeout(() => controller.abort(), 30000);
      let res: Response;
      try {
        res = await fetch(url, { headers, signal: controller.signal });
      } finally {
        window.clearTimeout(timer);
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const cd = res.headers.get("Content-Disposition") ?? "";
      const match = /filename="?([^";]+)"?/i.exec(cd);
      const filename = match?.[1] ?? `qt06_${batchId}_${kind}`;
      const blobUrl = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
      return { offline: false };
    } catch {
      return { offline: true };
    }
  }

  async askAgent(
    question: string,
    batchId?: number | string | null,
    activeBatch?: BatchDetailDTO | null,
    history?: Array<{ role: "user" | "assistant"; content: string }>
  ): Promise<ApiResult<AgentAskResponse>> {
    try {
      const res = await this.request<AgentAskResponse>(
        "/api/v1/agent/ask",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            batch_id: batchId ? Number(batchId) : null,
            course_code: activeBatch?.course_code ?? null,
            question,
            history: (history ?? []).slice(-8),
          }),
        },
        45000
      );
      return { data: res.json, metric: res.metric };
    } catch {
      return {
        data: buildOfflineAgentResponse(question, activeBatch ?? null),
        metric: { processTimeMs: 2.0, roundTripMs: 3, offline: true },
      };
    }
  }

  async getBatchAiInsights(batchId: number): Promise<ApiResult<import("../types/qt06").BatchAiInsightsDTO>> {
    const res = await this.request<import("../types/qt06").BatchAiInsightsDTO>(
      `/api/v1/batches/${batchId}/ai-insights`
    );
    return { data: res.json, metric: res.metric };
  }

  async getCatalogMajors(params?: {
    q?: string;
    cluster?: string;
    faculty?: string;
  }): Promise<ApiResult<HutechMajor[]>> {
    const qs = new URLSearchParams();
    if (params?.q?.trim()) qs.set("q", params.q.trim());
    if (params?.cluster?.trim()) qs.set("cluster", params.cluster.trim());
    if (params?.faculty?.trim()) qs.set("faculty", params.faculty.trim());
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    try {
      const res = await this.request<
        HutechMajor[] | { majors?: HutechMajor[]; items?: HutechMajor[] }
      >(`/api/v1/catalog/majors${suffix}`);
      const list = Array.isArray(res.json)
        ? res.json
        : res.json.majors ?? res.json.items ?? HUTECH_MAJORS;
      return { data: list, metric: res.metric };
    } catch {
      const q = (params?.q ?? "").trim().toLowerCase();
      const cluster = (params?.cluster ?? "").trim().toLowerCase();
      const faculty = (params?.faculty ?? "").trim().toLowerCase();
      const filtered = HUTECH_MAJORS.filter((m) => {
        if (cluster && m.cluster.toLowerCase() !== cluster) return false;
        if (faculty && !m.faculty.toLowerCase().includes(faculty)) return false;
        if (
          q &&
          !m.code.toLowerCase().includes(q) &&
          !m.name.toLowerCase().includes(q) &&
          !m.faculty.toLowerCase().includes(q)
        ) {
          return false;
        }
        return true;
      });
      return {
        data: filtered,
        metric: { processTimeMs: 0.4, roundTripMs: 1, offline: true },
      };
    }
  }

  async getCatalogSubjects(params?: {
    q?: string;
    prefix?: string;
    major_code?: string;
  }): Promise<ApiResult<HutechSubject[]>> {
    const qs = new URLSearchParams();
    if (params?.q?.trim()) qs.set("q", params.q.trim());
    if (params?.prefix?.trim()) qs.set("prefix", params.prefix.trim());
    if (params?.major_code?.trim()) qs.set("major_code", params.major_code.trim());
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    try {
      const res = await this.request<
        HutechSubject[] | { subjects?: HutechSubject[]; items?: HutechSubject[] }
      >(`/api/v1/catalog/subjects${suffix}`);
      const list = Array.isArray(res.json)
        ? res.json
        : res.json.subjects ?? res.json.items ?? HUTECH_SUBJECTS;
      return { data: list, metric: res.metric };
    } catch {
      const q = (params?.q ?? "").trim().toLowerCase();
      const prefix = (params?.prefix ?? "").trim().toUpperCase();
      const majorCode = (params?.major_code ?? "").trim();
      const filtered = HUTECH_SUBJECTS.filter((s) => {
        if (prefix && s.prefix.toUpperCase() !== prefix) return false;
        if (majorCode && !s.major_codes.includes(majorCode)) return false;
        if (
          q &&
          !s.code.toLowerCase().includes(q) &&
          !s.name.toLowerCase().includes(q) &&
          !s.prefix.toLowerCase().includes(q)
        ) {
          return false;
        }
        return true;
      });
      return {
        data: filtered,
        metric: { processTimeMs: 0.4, roundTripMs: 1, offline: true },
      };
    }
  }
}

export const apiClient = new Qt06ApiClient();
