import type {
  AgentAskResponse,
  AuthSession,
  BatchDetailDTO,
  BatchListItemDTO,
  CourseCode,
  CoursePreset,
} from "../types/qt06";
import {
  OFFLINE_BATCH_LIST,
  OFFLINE_BATCH_MAP,
  OFFLINE_COURSES,
  buildOfflineAgentResponse,
} from "../data/offlineFallback";

export interface ApiMetric {
  processTimeMs: number | null;
  roundTripMs: number;
  offline: boolean;
}

export interface ApiResult<T> {
  data: T;
  metric: ApiMetric;
}

const DEFAULT_GATEWAY = "http://127.0.0.1:8000";

export class Qt06ApiClient {
  private baseUrl: string;
  private token: string | null = null;
  private offlineBatches: Map<string, BatchDetailDTO> = new Map();

  constructor(baseUrl = DEFAULT_GATEWAY) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    for (const b of Object.values(OFFLINE_BATCH_MAP)) {
      this.offlineBatches.set(String(b.id), structuredClone(b));
    }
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
    init: RequestInit = {}
  ): Promise<{ json: T; metric: ApiMetric }> {
    const headers = new Headers(init.headers ?? {});
    if (this.token) {
      headers.set("Authorization", `Bearer ${this.token}`);
    }
    const t0 = performance.now();
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 5000);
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
        const msg = await res.text().catch(() => res.statusText);
        throw new Error(`HTTP ${res.status}: ${msg}`);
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
    }
  }

  async login(username: string, password: string): Promise<ApiResult<AuthSession>> {
    try {
      const res = await this.request<AuthSession>("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      this.token = res.json.access_token;
      return { data: res.json, metric: res.metric };
    } catch {
      const role = username === "admin" ? "admin" : "lecturer";
      const session: AuthSession = {
        access_token: `offline-demo-${username}`,
        token_type: "bearer",
        user: {
          username,
          full_name:
            username === "admin"
              ? "Quản trị viên ĐBCL"
              : `Giảng viên (${username})`,
          role,
          allowed_courses:
            username === "admin"
              ? ["CMP6086", "CMP1048", "COS120", "COS321"]
              : [username.replace("gv_", "").toUpperCase()],
        },
      };
      this.token = session.access_token;
      return {
        data: session,
        metric: { processTimeMs: 1.2, roundTripMs: 2, offline: true },
      };
    }
  }

  async getCourses(): Promise<ApiResult<CoursePreset[]>> {
    try {
      const res = await this.request<CoursePreset[] | { courses: CoursePreset[] }>(
        "/api/v1/courses"
      );
      const list = Array.isArray(res.json) ? res.json : res.json.courses ?? [];
      return { data: list, metric: res.metric };
    } catch {
      return {
        data: OFFLINE_COURSES,
        metric: { processTimeMs: 0.8, roundTripMs: 1, offline: true },
      };
    }
  }

  async getBatches(): Promise<ApiResult<BatchListItemDTO[]>> {
    try {
      const res = await this.request<BatchListItemDTO[] | { batches: BatchListItemDTO[] }>(
        "/api/v1/batches"
      );
      const list = Array.isArray(res.json) ? res.json : res.json.batches ?? [];
      return { data: list, metric: res.metric };
    } catch {
      const list: BatchListItemDTO[] = Array.from(this.offlineBatches.values()).map((b) => ({
        id: b.id,
        course_code: b.course_code,
        course_name: b.course_name,
        class_code: b.class_code,
        group_code: b.group_code,
        academic_year: b.academic_year,
        semester: b.semester,
        lecturer_name: b.lecturer_name,
        owner_username: b.owner_username,
        status: b.status,
        source_filename: b.source_filename,
        student_count: b.students.length,
        discrepancy_count: b.discrepancy_count,
        anomaly_count: b.anomaly_count,
        created_at: b.created_at,
        updated_at: b.updated_at,
      }));
      return {
        data: list.length ? list : OFFLINE_BATCH_LIST,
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
    } catch {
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
    classCode: string
  ): Promise<ApiResult<BatchDetailDTO>> {
    const form = new FormData();
    form.append("file", file);
    form.append("course_code", courseCode);
    form.append("class_code", classCode);
    try {
      const res = await this.request<BatchDetailDTO>("/api/v1/batches/upload", {
        method: "POST",
        body: form,
      });
      return { data: res.json, metric: res.metric };
    } catch (err) {
      const code = (["CMP6086", "CMP1048", "COS120", "COS321"].includes(courseCode)
        ? courseCode
        : "CMP6086") as CourseCode;
      const snap = structuredClone(OFFLINE_BATCH_MAP[code]);
      snap.id = Date.now();
      snap.class_code = classCode || snap.class_code;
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
    } catch {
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

  async finalizeBatch(batchId: number | string): Promise<ApiResult<BatchDetailDTO | { status: string }>> {
    try {
      const res = await this.request<BatchDetailDTO | { status: string }>(
        `/api/v1/batches/${encodeURIComponent(String(batchId))}/finalize`,
        { method: "POST" }
      );
      return { data: res.json, metric: res.metric };
    } catch {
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
      const res = await fetch(url, { headers });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const cd = res.headers.get("Content-Disposition") ?? "";
      const match = /filename="?([^";]+)"?/i.exec(cd);
      const filename = match?.[1] ?? `qt06_${batchId}_${kind}`;
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(a.href);
      return { offline: false };
    } catch {
      return { offline: true };
    }
  }

  async askAgent(
    question: string,
    batchId?: number | string | null,
    activeBatch?: BatchDetailDTO | null
  ): Promise<ApiResult<AgentAskResponse>> {
    try {
      const res = await this.request<AgentAskResponse>("/api/v1/agent/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          batch_id: batchId ? Number(batchId) : null,
          course_code: activeBatch?.course_code ?? null,
          question,
        }),
      });
      return { data: res.json, metric: res.metric };
    } catch {
      return {
        data: buildOfflineAgentResponse(question, activeBatch ?? null),
        metric: { processTimeMs: 2.0, roundTripMs: 3, offline: true },
      };
    }
  }
}

export const apiClient = new Qt06ApiClient();
