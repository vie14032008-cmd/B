import type { CoursePreset, OrgDepartment, OrgFaculty } from "../types/qt06";

/**
 * Normalize a raw backend or inferred course preset payload into the typed frontend CoursePreset.
 */
export function normalizeCoursePreset(raw: Record<string, unknown>): CoursePreset {
  const code = String(raw.code ?? raw.course_code ?? "CUSTOM").toUpperCase();
  return {
    code,
    name: String(raw.name ?? raw.course_name ?? code),
    english_name: raw.english_name ? String(raw.english_name) : undefined,
    credits: raw.credits ? String(raw.credits) : undefined,
    total_hours: raw.total_hours ? String(raw.total_hours) : undefined,
    version: String(raw.version ?? "1.0"),
    qt_weight: Number(raw.qt_weight ?? 0.4),
    ck_weight: Number(raw.ck_weight ?? 0.6),
    has_ck: raw.has_ck !== undefined ? Boolean(raw.has_ck) : Number(raw.ck_weight ?? 0.6) > 0,
    rounding_mode: String(raw.rounding_mode ?? "round_0.1"),
    individual_threshold: Number(raw.individual_threshold ?? 0.6),
    class_threshold: Number(raw.class_threshold ?? 0.7),
    criteria: Array.isArray(raw.criteria) ? (raw.criteria as CoursePreset["criteria"]) : [],
    clos: Array.isArray(raw.clos) ? (raw.clos as CoursePreset["clos"]) : [],
    plo_mappings: Array.isArray(raw.plo_mappings)
      ? (raw.plo_mappings as CoursePreset["plo_mappings"])
      : [],
    notes: Array.isArray(raw.notes) ? raw.notes.map(String) : [],
  };
}

/**
 * Serialize a frontend CoursePreset into the strict FastAPI CoursePreset JSON contract.
 */
export function toBackendCoursePreset(preset: CoursePreset): Record<string, unknown> {
  const qt = Number(preset.qt_weight ?? 0.5);
  const ck = Number(preset.ck_weight ?? 0.5);
  const criteria = (preset.criteria ?? []).map((cr) => {
    const compWeight = cr.component === "CK" ? ck : qt;
    const rawInComp = compWeight > 0 ? cr.weight_hp / compWeight : cr.weight_hp;
    const clampedInComp = Math.min(1, Math.max(0, Number.isFinite(rawInComp) ? rawInComp : 0));
    return {
      key: cr.key,
      label: cr.label,
      component: cr.component,
      weight_hp: cr.weight_hp,
      weight_in_component: Number(clampedInComp.toFixed(6)),
      max_raw: cr.max_raw ?? 10.0,
      scoring_mode: cr.scoring_mode === "additive" ? "additive" : "weighted_10",
      clo_splits: cr.clo_splits ?? {},
    };
  });
  const clos = (preset.clos ?? []).map((cl) => ({
    code: cl.code,
    weight: cl.weight,
    max_point: cl.max_point,
    description: cl.description ?? "",
    plo: cl.plo ?? "",
    pi: cl.pi ?? "",
  }));
  return {
    code: preset.code.trim().toUpperCase(),
    name: preset.name,
    english_name: preset.english_name ?? "",
    credits: preset.credits ?? "3 TC",
    total_hours: preset.total_hours ?? "45 tiết",
    version: preset.version || "2026.1",
    qt_weight: qt,
    ck_weight: ck,
    has_ck: preset.has_ck ?? ck > 0.001,
    rounding_mode: preset.rounding_mode === "mround_0.5" ? "mround_0.5" : "round_0.1",
    individual_threshold: preset.individual_threshold ?? 0.6,
    class_threshold: preset.class_threshold ?? 0.7,
    criteria,
    clos,
    plo_mappings: preset.plo_mappings ?? [],
    notes: preset.notes ?? [],
  };
}

/**
 * Normalize backend or offline HUTECH org-unit records into OrgFaculty[] ({ code, name, departments }).
 */
export function normalizeOrgUnits(raw: unknown, fallback: OrgFaculty[]): OrgFaculty[] {
  const list = Array.isArray(raw)
    ? raw
    : raw && typeof raw === "object"
      ? (raw as Record<string, unknown>).faculties ??
        (raw as Record<string, unknown>).org_units ??
        null
      : null;

  if (!Array.isArray(list) || list.length === 0) {
    return fallback;
  }

  return list
    .map((item): OrgFaculty | null => {
      if (!item || typeof item !== "object") return null;
      const obj = item as Record<string, unknown>;
      const code = String(obj.faculty_code ?? obj.code ?? "").trim();
      const name = String(obj.faculty_name ?? obj.name ?? code).trim();
      if (!code) return null;
      const rawDepts = Array.isArray(obj.departments) ? obj.departments : [];
      const departments: OrgDepartment[] = rawDepts
        .map((d): OrgDepartment | null => {
          if (!d || typeof d !== "object") return null;
          const dept = d as Record<string, unknown>;
          const dCode = String(dept.department_code ?? dept.code ?? "").trim();
          const dName = String(dept.department_name ?? dept.name ?? dCode).trim();
          return dCode ? { code: dCode, name: dName } : null;
        })
        .filter((d): d is OrgDepartment => d !== null);
      return { code, name, departments };
    })
    .filter((f): f is OrgFaculty => f !== null);
}
