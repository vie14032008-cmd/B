import type {
  AgentAskResponse,
  BatchDetailDTO,
  BatchListItemDTO,
  CalculatedStudentDTO,
  CloSummaryItem,
  CourseCode,
  CoursePreset,
} from "../types/qt06";

export const OFFLINE_COURSES: CoursePreset[] = [
  {
    code: "CMP6086",
    name: "Nhập môn ngành Khoa học dữ liệu",
    english_name: "Introduction to Data Science",
    credits: "3",
    total_hours: "45",
    version: "2026.1",
    qt_weight: 0.5,
    ck_weight: 0.5,
    has_ck: true,
    rounding_mode: "mround_0.5",
    individual_threshold: 0.6,
    class_threshold: 0.7,
    criteria: [
      { key: "AT", label: "Chuyên cần", component: "QT", weight_hp: 0.2, weight_in_component: 0.4, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO4: 0.2 } },
      { key: "CW1", label: "Bài tập cá nhân", component: "QT", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO1: 0.1 } },
      { key: "CW2", label: "Bài tập nhóm", component: "QT", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.1 } },
      { key: "EXAM", label: "Bài thu hoạch kiến tập", component: "QT", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO3: 0.1 } },
      { key: "PRE_TC1", label: "Nội dung báo cáo & trình bày", component: "CK", weight_hp: 0.15, weight_in_component: 0.3, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.15 } },
      { key: "PRE_TC2", label: "Ứng dụng AI & kỹ năng học tập", component: "CK", weight_hp: 0.15, weight_in_component: 0.3, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.15 } },
      { key: "PRE_TC3", label: "Phản ánh nghề nghiệp & kiến tập", component: "CK", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO3: 0.1 } },
      { key: "PRE_TC4", label: "Vấn đáp", component: "CK", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO3: 0.1 } },
    ],
    clos: [
      { code: "CLO1", weight: 0.1, max_point: 1.0, description: "Nhận biết tổng quan ngành KHDL & CTĐT", plo: "PLO6", pi: "PI6.1" },
      { code: "CLO2", weight: 0.4, max_point: 4.0, description: "Kỹ năng học đại học, năng lực số & ứng dụng AI", plo: "PLO4", pi: "PI4.1" },
      { code: "CLO3", weight: 0.3, max_point: 3.0, description: "Kiến tập & định hướng nghề nghiệp", plo: "PLO6", pi: "PI6.2" },
      { code: "CLO4", weight: 0.2, max_point: 2.0, description: "Thái độ chuyên cần & học tập suốt đời", plo: "PLO6", pi: "PI6.3" },
    ],
    plo_mappings: [
      { plo: "PLO6", pi: "PI6.1", description: "Nhận biết cơ hội khởi nghiệp", evidence: "CW1 (10%)", tool: "Rubric", standard: "≥ 70% SV đạt ≥ 60%" },
      { plo: "PLO4", pi: "PI4.1", description: "Ứng dụng công nghệ mới & AI", evidence: "CW2 + PRE_TC1 + PRE_TC2 (40%)", tool: "Rubric", standard: "≥ 70% SV đạt ≥ 60%" },
      { plo: "PLO6", pi: "PI6.2", description: "Tư duy nghề nghiệp & kiến tập", evidence: "EXAM + PRE_TC3 + PRE_TC4 (30%)", tool: "Rubric", standard: "≥ 70% SV đạt ≥ 60%" },
      { plo: "PLO6", pi: "PI6.3", description: "Thích ứng môi trường làm việc", evidence: "AT (20%)", tool: "Rubric", standard: "≥ 70% SV đạt ≥ 60%" },
    ],
    notes: [
      "QT = MROUND(qt_raw, 0.5); CK = MROUND(ck_raw, 0.5).",
      "BM05a dùng ROUND((QT+CK)/2, 1) còn TongHop_CLO dùng MROUND((QT+CK)/2, 0.5) (lệch tối đa 0.25 điểm).",
    ],
  },
  {
    code: "CMP1048",
    name: "Mạng xã hội",
    english_name: "Social Networks",
    credits: "3",
    total_hours: "45",
    version: "2026.1",
    qt_weight: 0.5,
    ck_weight: 0.5,
    has_ck: true,
    rounding_mode: "round_0.1",
    individual_threshold: 0.6,
    class_threshold: 0.7,
    criteria: [
      { key: "AT", label: "Chuyên cần (ngoài CLO)", component: "QT", weight_hp: 0.15, weight_in_component: 0.3, max_raw: 10, scoring_mode: "weighted_10", clo_splits: {} },
      { key: "CW", label: "Bài tập về nhà", component: "QT", weight_hp: 0.15, weight_in_component: 0.3, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO1: 0.15 } },
      { key: "EXAM", label: "Kiểm tra tại lớp", component: "QT", weight_hp: 0.2, weight_in_component: 0.4, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.2 } },
      { key: "PRE_TC1", label: "Nội dung báo cáo (tách CLO2 & CLO4)", component: "CK", weight_hp: 0.25, weight_in_component: 0.5, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.2, CLO4: 0.05 } },
      { key: "PRE_TC2", label: "Kỹ năng trình bày", component: "CK", weight_hp: 0.05, weight_in_component: 0.1, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO3: 0.05 } },
      { key: "PRE_TC3", label: "Trả lời câu hỏi", component: "CK", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.1 } },
      { key: "PRE_TC4", label: "Làm việc nhóm", component: "CK", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO3: 0.1 } },
    ],
    clos: [
      { code: "CLO1", weight: 0.15, max_point: 1.5, description: "Thiết kế, xây dựng mạng xã hội", plo: "PLO2", pi: "PI2.2" },
      { code: "CLO2", weight: 0.5, max_point: 5.0, description: "Đánh giá, khai thác mạng xã hội", plo: "PLO3", pi: "PI3.2" },
      { code: "CLO3", weight: 0.15, max_point: 1.5, description: "Phân tích & làm việc nhóm", plo: "PLO4", pi: "PI4.1" },
      { code: "CLO4", weight: 0.05, max_point: 0.5, description: "Đọc hiểu tài liệu tiếng Anh", plo: "PLO5", pi: "PI5.3" },
    ],
    plo_mappings: [],
    notes: [
      "AT (15%) nằm ngoài 4 CLO (tổng trọng số CLO = 85% -> 8.5 điểm tối đa).",
      "PRE_TC1 (25%) tách 20% sang CLO2 và 5% sang CLO4.",
    ],
  },
  {
    code: "COS120",
    name: "Cấu trúc dữ liệu & Giải thuật (Lý thuyết)",
    english_name: "Data Structures & Algorithms",
    credits: "3",
    total_hours: "45",
    version: "2026.1",
    qt_weight: 0.5,
    ck_weight: 0.5,
    has_ck: true,
    rounding_mode: "round_0.1",
    individual_threshold: 0.6,
    class_threshold: 0.7,
    criteria: [
      { key: "AT", label: "Chuyên cần", component: "QT", weight_hp: 0.2, weight_in_component: 0.4, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO4: 0.2 } },
      { key: "CW", label: "Bài tập", component: "QT", weight_hp: 0.15, weight_in_component: 0.3, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO1: 0.05, CLO2: 0.05, CLO3: 0.05 } },
      { key: "MID", label: "Kiểm tra giữa kỳ", component: "QT", weight_hp: 0.15, weight_in_component: 0.3, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO1: 0.1, CLO3: 0.05 } },
      { key: "BAI1", label: "CK Bài 1 (Max 2.0)", component: "CK", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 2, scoring_mode: "additive", clo_splits: { CLO1: 0.05, CLO3: 0.05 } },
      { key: "BAI2", label: "CK Bài 2 (Max 3.0)", component: "CK", weight_hp: 0.15, weight_in_component: 0.3, max_raw: 3, scoring_mode: "additive", clo_splits: { CLO1: 0.1, CLO2: 0.05 } },
      { key: "BAI3", label: "CK Bài 3 (Max 2.0)", component: "CK", weight_hp: 0.1, weight_in_component: 0.2, max_raw: 2, scoring_mode: "additive", clo_splits: { CLO1: 0.05, CLO3: 0.05 } },
      { key: "BAI4", label: "CK Bài 4 (Max 3.0)", component: "CK", weight_hp: 0.15, weight_in_component: 0.3, max_raw: 3, scoring_mode: "additive", clo_splits: { CLO1: 0.05, CLO3: 0.1 } },
    ],
    clos: [
      { code: "CLO1", weight: 0.4, max_point: 4.0, description: "CTDL tuyến tính, cây, đồ thị & tìm kiếm/sắp xếp", plo: "PLO2", pi: "PI2.1" },
      { code: "CLO2", weight: 0.1, max_point: 1.0, description: "Cài đặt và đánh giá độ phức tạp giải thuật", plo: "PLO2", pi: "PI2.3" },
      { code: "CLO3", weight: 0.3, max_point: 3.0, description: "Lựa chọn CTDL tối ưu cho bài toán", plo: "PLO2", pi: "PI2.2" },
      { code: "CLO4", weight: 0.2, max_point: 2.0, description: "Chuyên cần & kỷ luật học thuật", plo: "PLO6", pi: "PI6.3" },
    ],
    plo_mappings: [],
    notes: [
      "Điểm CK dạng cộng raw Bài 1..4 (2 + 3 + 2 + 3 = 10) chia tỷ lệ theo Khung đề thi 2026.",
      "Sheet 'Điểm thi CK' có header copy-paste từ Bảng điểm Quá trình; DCCT trang 1 ghi nhầm PLO3 cho PI2.3.",
    ],
  },
  {
    code: "COS321",
    name: "Thực hành Cấu trúc dữ liệu & Giải thuật",
    english_name: "Data Structures & Algorithms Lab",
    credits: "1",
    total_hours: "30",
    version: "2026.1",
    qt_weight: 1.0,
    ck_weight: 0.0,
    has_ck: false,
    rounding_mode: "round_0.1",
    individual_threshold: 0.6,
    class_threshold: 0.7,
    criteria: [
      { key: "AT", label: "Chuyên cần TH", component: "QT", weight_hp: 0.3, weight_in_component: 0.3, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO3: 0.3 } },
      { key: "TH1", label: "Buổi 1", component: "QT", weight_hp: 0.1, weight_in_component: 0.1, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO1: 0.1 } },
      { key: "TH2", label: "Buổi 2", component: "QT", weight_hp: 0.1, weight_in_component: 0.1, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO1: 0.1 } },
      { key: "TH3", label: "Buổi 3", component: "QT", weight_hp: 0.15, weight_in_component: 0.15, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO1: 0.15 } },
      { key: "TH4", label: "Buổi 4", component: "QT", weight_hp: 0.1, weight_in_component: 0.1, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.1 } },
      { key: "TH5", label: "Buổi 5", component: "QT", weight_hp: 0.15, weight_in_component: 0.15, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.15 } },
      { key: "TH6", label: "Buổi 6", component: "QT", weight_hp: 0.1, weight_in_component: 0.1, max_raw: 10, scoring_mode: "weighted_10", clo_splits: { CLO2: 0.1 } },
    ],
    clos: [
      { code: "CLO1", weight: 0.35, max_point: 3.5, description: "Thực hành CTDL cơ bản (Buổi 1–3)", plo: "PLO3", pi: "PI3.1" },
      { code: "CLO2", weight: 0.35, max_point: 3.5, description: "Thực hành cây & giải thuật nâng cao (Buổi 4–6)", plo: "PLO3", pi: "PI3.2" },
      { code: "CLO3", weight: 0.3, max_point: 3.0, description: "Chuyên cần & tác phong phòng máy", plo: "PLO6", pi: "PI6.3" },
    ],
    plo_mappings: [],
    notes: [
      "100% điểm Quá trình (không thi CK), chỉ gồm 3 CLO (tối đa 3.5 / 3.5 / 3.0).",
      "Ký tự 'V' đánh dấu vắng (tính 0 điểm, xếp loại F); cảnh báo lỗi đảo công thức L10 (I10 vs J10).",
    ],
  },
];

function computeGradeLetter(score: number, isAbsent?: boolean): string {
  if (isAbsent) return "F";
  if (score >= 8.5) return "A";
  if (score >= 7.8) return "B+";
  if (score >= 7.0) return "B";
  if (score >= 6.3) return "C+";
  if (score >= 5.5) return "C";
  if (score >= 4.8) return "D+";
  if (score >= 4.0) return "D";
  if (score >= 3.0) return "F+";
  return "F";
}

function round1(n: number): number {
  return Math.round(n * 10) / 10;
}

function mround05(n: number): number {
  return Math.round(n * 2) / 2;
}

function finalizeBatch(
  partial: Omit<
    BatchDetailDTO,
    "student_count" | "discrepancy_count" | "anomaly_count" | "summary"
  >,
  course: CoursePreset
): BatchDetailDTO {
  const students = partial.students;
  const clos: Record<string, CloSummaryItem> = {};
  for (const c of course.clos) {
    const passed = students.filter((s) => s.clo_passed[c.code]).length;
    const rate = students.length > 0 ? passed / students.length : 0;
    const pct = Number((rate * 100).toFixed(1));
    clos[c.code] = {
      clo_code: c.code,
      max_point: c.max_point,
      threshold_point: Number((c.max_point * course.individual_threshold).toFixed(2)),
      passed,
      sample_size: students.length,
      rate: Number(rate.toFixed(4)),
      rate_pct: pct,
      conclusion: pct >= course.class_threshold * 100 ? "Đạt chuẩn (≥70%)" : "Cần cải tiến (<70%)",
    };
  }
  const dist: Record<string, number> = { A: 0, "B+": 0, B: 0, "C+": 0, C: 0, "D+": 0, D: 0, "F+": 0, F: 0 };
  let sum = 0;
  for (const s of students) {
    const g = s.letter_grade || "F";
    dist[g] = (dist[g] ?? 0) + 1;
    sum += s.calc_total ?? 0;
  }
  const avg = students.length > 0 ? Number((sum / students.length).toFixed(2)) : 0;
  const discCount = students.filter((s) => s.has_discrepancy).length;
  return {
    ...partial,
    student_count: students.length,
    discrepancy_count: discCount,
    anomaly_count: partial.anomalies.length,
    summary: {
      total_students: students.length,
      absent_count: students.filter((s) => s.is_absent).length,
      discrepancy_count: discCount,
      clos,
      grade_distribution: dist,
      average_score: avg,
    },
  };
}

function buildCmp6086Offline(): BatchDetailDTO {
  const rawList = [
    { sid: "26806400002", ln: "Đỗ Minh", fn: "Chiến", at: 10, cw1: 7.5, cw2: 7.5, ex: 10, tc: 8.5, eq: 9.0, ec: 8.5 },
    { sid: "26806420001", ln: "Lê Gia", fn: "Hân", at: 10, cw1: 10, cw2: 10, ex: 10, tc: 10, eq: 10.0, ec: 10.0 },
    { sid: "26806400003", ln: "Vũ Trọng", fn: "Hiển", at: 10, cw1: 10, cw2: 10, ex: 10, tc: 8.5, eq: 10.0, ec: 8.5 },
    { sid: "26806420003", ln: "Lý Nguyễn", fn: "Khang", at: 10, cw1: 10, cw2: 10, ex: 10, tc: 9.5, eq: 10.0, ec: 9.5 },
    { sid: "26806400004", ln: "Trần Thục", fn: "Linh", at: 10, cw1: 10, cw2: 10, ex: 6.7, tc: 9.0, eq: 9.5, ec: 9.0 },
    { sid: "26806400006", ln: "Phạm Trần Hoàng", fn: "Lộc", at: 10, cw1: 10, cw2: 10, ex: 10, tc: 9.0, eq: 10.0, ec: 9.0 },
    { sid: "26806400011", ln: "Nguyễn Hoàng", fn: "Thiên", at: 10, cw1: 10, cw2: 10, ex: 10, tc: 9.0, eq: 10.0, ec: 9.0 },
    { sid: "26806400012", ln: "Nguyễn Huỳnh Nhật", fn: "Tiến", at: 10, cw1: 7.5, cw2: 7.5, ex: 10, tc: 9.5, eq: 9.0, ec: 9.5 },
    { sid: "26806420002", ln: "Phạm Trần Ngọc", fn: "Tú", at: 10, cw1: 0, cw2: 0, ex: 0, tc: 8.0, eq: 4.0, ec: 8.0 },
    { sid: "26806400014", ln: "Trần Phạm Thế", fn: "Vĩ", at: 10, cw1: 10, cw2: 10, ex: 10, tc: 10, eq: 10.0, ec: 10.0 },
  ];

  const students: CalculatedStudentDTO[] = rawList.map((s, idx) => {
    const row = 8 + idx;
    const qtRaw = 2 * (0.2 * s.at + 0.1 * s.cw1 + 0.1 * s.cw2 + 0.1 * s.ex);
    const ckRaw = 2 * (0.15 * s.tc + 0.15 * s.tc + 0.1 * s.tc + 0.1 * s.tc);
    const qt = mround05(qtRaw);
    const ck = mround05(ckRaw);
    const tot = round1((qt + ck) / 2);
    const totMround = mround05((qt + ck) / 2);
    const clo1 = Number((s.cw1 * 0.1).toFixed(3));
    const clo2 = Number((s.cw2 * 0.1 + s.tc * 0.3).toFixed(3));
    const clo3 = Number((s.ex * 0.1 + s.tc * 0.2).toFixed(3));
    const clo4 = Number((s.at * 0.2).toFixed(3));
    const disc: string[] = [];
    if (Math.abs(tot - totMround) > 0.01) disc.push("HP");
    return {
      row_no: idx + 1,
      student_id: s.sid,
      last_name: s.ln,
      first_name: s.fn,
      full_name: `${s.ln} ${s.fn}`,
      class_name: "26DKHA1",
      raw_scores: {
        AT: s.at,
        CW1: s.cw1,
        CW2: s.cw2,
        EXAM: s.ex,
        PRE_TC1: s.tc,
        PRE_TC2: s.tc,
        PRE_TC3: s.tc,
        PRE_TC4: s.tc,
      },
      source_cells: {
        AT: `Rubric QT!E${row}`,
        CW1: `Rubric QT!F${row}`,
        CW2: `Rubric QT!G${row}`,
        EXAM: `Rubric QT!H${row}`,
        PRE_TC1: `Rubric CK!E${row}`,
        PRE_TC2: `Rubric CK!F${row}`,
        PRE_TC3: `Rubric CK!G${row}`,
        PRE_TC4: `Rubric CK!H${row}`,
      },
      absent_fields: [],
      is_absent: false,
      excel_qt: s.eq,
      excel_ck: s.ec,
      excel_total: totMround,
      calc_qt_raw: Number(qtRaw.toFixed(4)),
      calc_qt: qt,
      calc_ck_raw: Number(ckRaw.toFixed(4)),
      calc_ck: ck,
      calc_total: tot,
      calc_total_mround: totMround,
      letter_grade: computeGradeLetter(tot),
      clo_scores: { CLO1: clo1, CLO2: clo2, CLO3: clo3, CLO4: clo4 },
      clo_passed: {
        CLO1: clo1 >= 0.6,
        CLO2: clo2 >= 2.4,
        CLO3: clo3 >= 1.8,
        CLO4: clo4 >= 1.2,
      },
      has_discrepancy: disc.length > 0,
      discrepancy_fields: disc,
      reconciled_values: {},
    };
  });

  return finalizeBatch(
    {
      id: 1001,
      course_code: "CMP6086",
      course_name: "Nhập môn ngành Khoa học dữ liệu",
      class_code: "26DKHA1",
      group_code: "01",
      academic_year: "2026 – 2027",
      semester: "1A",
      lecturer_name: "GV CMP6086",
      owner_username: "gv_cmp6086",
      status: "reconciling",
      source_filename: "Input_CMP6086/Rubric Bảng điểm QT-CK 26DKHA1.xlsx",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      errors: [],
      warnings: [
        "Phát hiện làm tròn kép (Dual Rounding): BM05a dùng ROUND((QT+CK)/2, 1) (8.8 / 9.3) còn TongHop_CLO dùng MROUND(..., 0.5) (9.0 / 9.5).",
      ],
      anomalies: [
        {
          code: "DUAL_ROUNDING",
          severity: "info",
          sheet: "BM05a vs TongHop_CLO",
          cell: "I10:I19",
          message:
            "Đỗ Minh Chiến (8.75 -> 8.8 vs 9.0) và Trần Thục Linh (9.25 -> 9.3 vs 9.5) có chênh lệch -0.25 điểm giữa BM05a và TongHop_CLO.",
          formula: "ROUND((QT+CK)/2, 1)",
          expected_formula: "MROUND((QT+CK)/2, 0.5)",
        },
      ],
      extracted_documents: [
        { filename: "Rubric Bảng điểm QT-CK 26DKHA1.xlsx", doc_type: "Excel Gradebook", summary: "10 SV, sheets Rubric QT + Rubric CK" },
        { filename: "[CMP6086] Đề cương HP Nhập môn ngành KHDL.pdf", doc_type: "DCCT PDF", summary: "4 CLO, QT 50% + CK 50%" },
        { filename: "[CMP6086] Rubric HP Nhập môn ngành KHDL.pdf", doc_type: "Rubric PDF", summary: "8 tiêu chí AT, CW1, CW2, EXAM, PRE_TC1..4" },
        { filename: "PLO - PI - KHDL.pdf", doc_type: "PLO-PI Matrix", summary: "Ánh xạ PLO4 (PI4.1), PLO6 (PI6.1, PI6.2, PI6.3)" },
      ],
      students,
      decisions: [],
    },
    OFFLINE_COURSES[0]
  );
}

function buildCos321Offline(): BatchDetailDTO {
  const sample = [
    { sid: "1911061715", ln: "Vương Kỳ", fn: "Anh", absent: true, at: 0, th: [0, 0, 0, 0, 0, 0] },
    { sid: "25800600054", ln: "Nguyễn Huỳnh Gia", fn: "Bảo", absent: false, at: 10, th: [10, 10, 10, 10, 10, 10] },
    { sid: "25800601187", ln: "Vũ Kiên", fn: "Cường", absent: false, at: 10, th: [10, 10, 10, 10, 10, 10] },
    { sid: "2380600292", ln: "Đỗ Tiến", fn: "Dũng", absent: false, at: 10, th: [10, 10, 10, 10, 10, 10] },
    { sid: "25800600850", ln: "Trần Duy", fn: "Đức", absent: false, at: 3.3, th: [10, 10, 10, 10, 10, 10] },
    { sid: "25800601296", ln: "Trần Võ Phước", fn: "Hải", absent: false, at: 10, th: [10, 10, 10, 10, 10, 10] },
    { sid: "25800600743", ln: "Lê Minh", fn: "Huy", absent: true, at: 0, th: [0, 0, 0, 0, 0, 0] },
    { sid: "2280603595", ln: "Phạm Quốc", fn: "Khánh", absent: true, at: 0, th: [0, 0, 0, 0, 0, 0] },
    { sid: "25800601311", ln: "Nguyễn Tấn", fn: "Lộc", absent: false, at: 10, th: [9, 8.5, 9, 7.5, 9.5, 9] },
    { sid: "25800601402", ln: "Trần Ngọc", fn: "Minh", absent: false, at: 10, th: [8.5, 9, 8, 6.5, 9.5, 8.5] },
  ];
  for (let i = sample.length; i < 25; i++) {
    sample.push({
      sid: `25800601${101 + i}`,
      ln: "Sinh viên",
      fn: `25DTHD1 #${i + 1}`,
      absent: false,
      at: 9.0,
      th: [8.5, 8.5, 9.0, 8.0, 9.0, 8.5],
    });
  }

  const students: CalculatedStudentDTO[] = sample.map((s, idx) => {
    const row = 9 + idx;
    const [th1, th2, th3, th4, th5, th6] = s.th;
    const qtRaw = s.absent
      ? 0
      : 0.3 * s.at + 0.1 * th1 + 0.1 * th2 + 0.15 * th3 + 0.1 * th4 + 0.15 * th5 + 0.1 * th6;
    const excelSwapped = s.absent
      ? 0
      : round1(0.3 * s.at + 0.1 * th1 + 0.1 * th2 + 0.15 * th3 + 0.15 * th4 + 0.1 * th5 + 0.1 * th6);
    const qt = round1(qtRaw);
    const clo1 = Number((0.1 * th1 + 0.1 * th2 + 0.15 * th3).toFixed(3));
    const clo2 = Number((0.1 * th4 + 0.15 * th5 + 0.1 * th6).toFixed(3));
    const clo3 = Number((0.3 * s.at).toFixed(3));
    const hasSwapDiff = !s.absent && Math.abs(qt - excelSwapped) > 0.01;
    return {
      row_no: idx + 1,
      student_id: s.sid,
      last_name: s.ln,
      first_name: s.fn,
      full_name: `${s.ln} ${s.fn}`,
      class_name: "25DTHD1",
      raw_scores: { AT: s.at, TH1: th1, TH2: th2, TH3: th3, TH4: th4, TH5: th5, TH6: th6 },
      source_cells: {
        AT: `Mẫu_bảng_điểm!E${row}`,
        TH1: `Mẫu_bảng_điểm!F${row}`,
        TH2: `Mẫu_bảng_điểm!G${row}`,
        TH3: `Mẫu_bảng_điểm!H${row}`,
        TH4: `Mẫu_bảng_điểm!I${row}`,
        TH5: `Mẫu_bảng_điểm!J${row}`,
        TH6: `Mẫu_bảng_điểm!K${row}`,
      },
      absent_fields: s.absent ? ["AT", "TH1", "TH2", "TH3", "TH4", "TH5", "TH6"] : [],
      is_absent: s.absent,
      excel_qt: hasSwapDiff ? excelSwapped : qt,
      excel_ck: null,
      excel_total: hasSwapDiff ? excelSwapped : qt,
      calc_qt_raw: Number(qtRaw.toFixed(4)),
      calc_qt: qt,
      calc_ck_raw: null,
      calc_ck: null,
      calc_total: qt,
      calc_total_mround: mround05(qtRaw),
      letter_grade: computeGradeLetter(qt, s.absent),
      clo_scores: { CLO1: clo1, CLO2: clo2, CLO3: clo3 },
      clo_passed: {
        CLO1: clo1 >= 3.5 * 0.6,
        CLO2: clo2 >= 3.5 * 0.6,
        CLO3: clo3 >= 3.0 * 0.6,
      },
      has_discrepancy: hasSwapDiff,
      discrepancy_fields: hasSwapDiff ? ["QT", "HP"] : [],
      reconciled_values: {},
    };
  });

  return finalizeBatch(
    {
      id: 1003,
      course_code: "COS321",
      course_name: "Thực hành Cấu trúc dữ liệu & Giải thuật",
      class_code: "25DTHD1",
      group_code: "01",
      academic_year: "2026 – 2027",
      semester: "1A",
      lecturer_name: "GV COS321",
      owner_username: "admin",
      status: "reconciling",
      source_filename: "Input_COS321/(2026) COS321-TH CTDL&GT_25DTHD1.xlsx",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      errors: [],
      warnings: [
        "3 sinh viên vắng ('V'): 1911061715, 25800600743, 2280603595 — quy 0 điểm và xếp loại F.",
      ],
      anomalies: [
        {
          code: "FORMULA_ANOMALY",
          severity: "critical",
          sheet: "Mẫu_bảng_điểm",
          cell: "L10",
          message:
            "Đảo trọng số công thức I10/J10: Header I8 ghi Buổi 4 (10%), J8 ghi Buổi 5 (15%), nhưng công thức Excel lại nhân J10*0.1 + I10*0.15.",
          formula: "=F10*0.1+G10*0.1+H10*0.15+J10*0.1+I10*0.15+K10*0.1",
          expected_formula: "=F10*0.1+G10*0.1+H10*0.15+I10*0.1+J10*0.15+K10*0.1",
        },
      ],
      extracted_documents: [
        { filename: "(2026) COS321-TH CTDL&GT_25DTHD1.xlsx", doc_type: "Excel Gradebook", summary: "25 SV, 100% QT, 3 SV vắng 'V', lỗi L10" },
        { filename: "[2026] COS321_DCCT TH CTDL_GT_R0.pdf", doc_type: "DCCT PDF", summary: "3 CLO (3.5 / 3.5 / 3.0), 100% QT" },
        { filename: "[2026] COS321_Rubric TH CTDL_GT_R0.pdf", doc_type: "Rubric PDF", summary: "Buổi 1..6 + Chuyên cần 30%" },
        { filename: "PLO-PI.pdf", doc_type: "PLO-PI Matrix", summary: "PLO3 (PI3.1, PI3.2) + PLO6 (PI6.3)" },
      ],
      students,
      decisions: [],
    },
    OFFLINE_COURSES[3]
  );
}

function buildCos120Offline(): BatchDetailDTO {
  const students: CalculatedStudentDTO[] = Array.from({ length: 51 }, (_, idx) => {
    const row = 8 + idx;
    const isLow = idx === 4 || idx === 19 || idx === 38;
    const at = isLow ? 6.0 : 9.5;
    const cw = isLow ? 5.0 : 8.5;
    const mid = isLow ? 4.5 : 8.0;
    const b1 = isLow ? 1.0 : 1.8;
    const b2 = isLow ? 1.2 : 2.5;
    const b3 = isLow ? 0.8 : 1.7;
    const b4 = isLow ? 1.0 : 2.4;
    const qtRaw = 0.4 * at + 0.3 * cw + 0.3 * mid;
    const ckRaw = b1 + b2 + b3 + b4;
    const qt = round1(qtRaw);
    const ck = round1(ckRaw);
    const tot = round1((qt + ck) / 2);
    const clo1 = Number((cw * 0.05 + mid * 0.1 + 0.25 * b1 + (1 / 3) * b2 + 0.25 * b3 + (1 / 6) * b4).toFixed(3));
    const clo2 = Number((cw * 0.05 + (1 / 6) * b2).toFixed(3));
    const clo3 = Number((cw * 0.05 + mid * 0.05 + 0.25 * b1 + 0.25 * b3 + (1 / 3) * b4).toFixed(3));
    const clo4 = Number((at * 0.2).toFixed(3));
    const sid =
      idx === 0 ? "2380600001" : idx === 1 ? "25800601092" : idx === 2 ? "25800601036" : `2580060${1100 + idx}`;
    return {
      row_no: idx + 1,
      student_id: sid,
      last_name: "Sinh viên",
      first_name: `25DTHB3 #${idx + 1}`,
      full_name: `Sinh viên 25DTHB3 #${idx + 1}`,
      class_name: "25DTHB3",
      raw_scores: { AT: at, CW: cw, MID: mid, BAI1: b1, BAI2: b2, BAI3: b3, BAI4: b4 },
      source_cells: {
        AT: `Điểm Quá trình!E${row}`,
        CW: `Điểm Quá trình!F${row}`,
        MID: `Điểm Quá trình!G${row}`,
        BAI1: `Điểm thi CK!E${row}`,
        BAI2: `Điểm thi CK!F${row}`,
        BAI3: `Điểm thi CK!G${row}`,
        BAI4: `Điểm thi CK!H${row}`,
      },
      absent_fields: [],
      is_absent: false,
      excel_qt: qt,
      excel_ck: ck,
      excel_total: tot,
      calc_qt_raw: Number(qtRaw.toFixed(4)),
      calc_qt: qt,
      calc_ck_raw: Number(ckRaw.toFixed(4)),
      calc_ck: ck,
      calc_total: tot,
      calc_total_mround: mround05((qt + ck) / 2),
      letter_grade: computeGradeLetter(tot),
      clo_scores: { CLO1: clo1, CLO2: clo2, CLO3: clo3, CLO4: clo4 },
      clo_passed: {
        CLO1: clo1 >= 2.4,
        CLO2: clo2 >= 0.6,
        CLO3: clo3 >= 1.8,
        CLO4: clo4 >= 1.2,
      },
      has_discrepancy: false,
      discrepancy_fields: [],
      reconciled_values: {},
    };
  });

  return finalizeBatch(
    {
      id: 1002,
      course_code: "COS120",
      course_name: "Cấu trúc dữ liệu & Giải thuật (Lý thuyết)",
      class_code: "25DTHB3",
      group_code: "01",
      academic_year: "2026 – 2027",
      semester: "1A",
      lecturer_name: "gv_cos120",
      owner_username: "gv_cos120",
      status: "calculated",
      source_filename: "Input_COS120/(2026) COS120-QT - LT CTDL &GT 25DTHB3.xlsx",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      errors: [],
      warnings: [
        "Sheet 'Điểm thi CK' có header copy-paste 'BẢNG ĐIỂM QUÁ TRÌNH' — hệ thống đã ánh xạ đúng Bài 1..4.",
        "DCCT trang 1 ghi PLO3 cho PI2.3 trong khi PLO-PI.pdf quy định PLO2.",
      ],
      anomalies: [
        {
          code: "CK_COPY_PASTE_HEADER",
          severity: "warning",
          sheet: "Điểm thi CK",
          cell: "A1:H6",
          message:
            "Header sheet 'Điểm thi CK' bị copy-paste nhãn 'BẢNG ĐIỂM QUÁ TRÌNH' và ghi điểm cộng tổng từng câu Bài 1..4 (2/3/2/3 = 10) nên tách CLO theo tỷ lệ Khung đề thi 2026.txt.",
        },
      ],
      extracted_documents: [
        { filename: "(2026) COS120-QT - LT CTDL &GT 25DTHB3.xlsx", doc_type: "Excel Gradebook", summary: "51 SV, QT + CK cộng raw Bài 1..4" },
        { filename: "[09.2026] [COS120]-Khung de thi 2026.txt", doc_type: "Exam Blueprint", summary: "Tách tỷ lệ CLO1/CLO2/CLO3 cho Bài 1..4" },
        { filename: "[2026] COS120 - DCCT CTDL_GT.pdf", doc_type: "DCCT PDF", summary: "Cảnh báo sai lệch PLO3 vs PLO2 tại PI2.3" },
        { filename: "PLO-PI.pdf", doc_type: "PLO-PI Matrix", summary: "Ma trận PLO2 / PLO6 chuẩn CTDT" },
      ],
      students,
      decisions: [],
    },
    OFFLINE_COURSES[2]
  );
}

function buildCmp1048Offline(): BatchDetailDTO {
  const students: CalculatedStudentDTO[] = Array.from({ length: 29 }, (_, idx) => {
    const row = 6 + idx;
    const isBorder = idx === 6 || idx === 18;
    const at = 9.0;
    const cw = isBorder ? 5.5 : 8.5;
    const ex = isBorder ? 5.0 : 8.0;
    const tc1 = isBorder ? 5.5 : 8.5;
    const tc2 = 8.0;
    const tc3 = 8.5;
    const tc4 = 8.0;
    const qtRaw = 2 * (0.15 * at + 0.15 * cw + 0.2 * ex);
    const ckRaw = 2 * (0.25 * tc1 + 0.05 * tc2 + 0.1 * tc3 + 0.1 * tc4);
    const qt = mround05(qtRaw);
    const ck = mround05(ckRaw);
    const tot = round1((qt + ck) / 2);
    const clo1 = Number((cw * 0.15).toFixed(3));
    const clo2 = Number((ex * 0.2 + tc1 * 0.2 + tc3 * 0.1).toFixed(3));
    const clo3 = Number((tc2 * 0.05 + tc4 * 0.1).toFixed(3));
    const clo4 = Number((tc1 * 0.05).toFixed(3));
    const sid = idx === 0 ? "2386400002" : idx === 1 ? "2386400003" : `2386400${700 + idx}`;
    return {
      row_no: idx + 1,
      student_id: sid,
      last_name: "Sinh viên",
      first_name: `CMP1048 #${idx + 1}`,
      full_name: `Sinh viên CMP1048 #${idx + 1}`,
      class_name: "23DKHA1",
      raw_scores: { AT: at, CW: cw, EXAM: ex, PRE_TC1: tc1, PRE_TC2: tc2, PRE_TC3: tc3, PRE_TC4: tc4 },
      source_cells: {
        AT: `Bang1_QT!E${row}`,
        CW: `Bang1_QT!F${row}`,
        EXAM: `Bang1_QT!G${row}`,
        PRE_TC1: `Bang2_CK!E${row}`,
        PRE_TC2: `Bang2_CK!F${row}`,
        PRE_TC3: `Bang2_CK!G${row}`,
        PRE_TC4: `Bang2_CK!H${row}`,
      },
      absent_fields: [],
      is_absent: false,
      excel_qt: qt,
      excel_ck: ck,
      excel_total: tot,
      calc_qt_raw: Number(qtRaw.toFixed(4)),
      calc_qt: qt,
      calc_ck_raw: Number(ckRaw.toFixed(4)),
      calc_ck: ck,
      calc_total: tot,
      calc_total_mround: mround05((qt + ck) / 2),
      letter_grade: computeGradeLetter(tot),
      clo_scores: { CLO1: clo1, CLO2: clo2, CLO3: clo3, CLO4: clo4 },
      clo_passed: {
        CLO1: clo1 >= 1.5 * 0.6,
        CLO2: clo2 >= 5.0 * 0.6,
        CLO3: clo3 >= 1.5 * 0.6,
        CLO4: clo4 >= 0.5 * 0.6,
      },
      has_discrepancy: false,
      discrepancy_fields: [],
      reconciled_values: {},
    };
  });

  return finalizeBatch(
    {
      id: 1004,
      course_code: "CMP1048",
      course_name: "Mạng xã hội",
      class_code: "23DKHA1",
      group_code: "01",
      academic_year: "2026 – 2027",
      semester: "1A",
      lecturer_name: "gv_cmp1048",
      owner_username: "gv_cmp1048",
      status: "calculated",
      source_filename: "CMP1048_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      errors: [],
      warnings: ["PRE_TC1 (25%) tách 20% vào CLO2 và 5% vào CLO4; AT (15%) nằm ngoài 4 CLO."],
      anomalies: [],
      extracted_documents: [
        { filename: "CMP1048_Tinh diem CLO.xlsx", doc_type: "Excel Gradebook", summary: "29 SV, tách PRE_TC1 20% CLO2 + 5% CLO4" },
        { filename: "[CMP1048] Rubric HP Mạng xã hội.docx", doc_type: "Rubric DOCX", summary: "7 tiêu chí đánh giá QT + Báo cáo" },
        { filename: "[CMP1048] Sổ theo dõi đánh giá.docx", doc_type: "Sổ theo dõi", summary: "Mẫu theo dõi tiến độ nhóm" },
        { filename: "2024_BM06_CMP1048.xlsx", doc_type: "BM06 Golden", summary: "Đối chiếu chuẩn 4 CLO (1.5 / 5.0 / 1.5 / 0.5)" },
      ],
      students,
      decisions: [],
    },
    OFFLINE_COURSES[1]
  );
}

export const OFFLINE_BATCH_MAP: Record<CourseCode, BatchDetailDTO> = {
  CMP6086: buildCmp6086Offline(),
  COS120: buildCos120Offline(),
  COS321: buildCos321Offline(),
  CMP1048: buildCmp1048Offline(),
};

export const OFFLINE_BATCH_LIST: BatchListItemDTO[] = Object.values(OFFLINE_BATCH_MAP).map((b) => ({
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
  student_count: b.student_count,
  discrepancy_count: b.discrepancy_count,
  anomaly_count: b.anomaly_count,
  created_at: b.created_at,
  updated_at: b.updated_at,
}));

export function buildOfflineAgentResponse(
  question: string,
  batch: BatchDetailDTO | null
): AgentAskResponse {
  const q = question.toLowerCase();
  const code = batch?.course_code ?? "COS321";
  if (q.includes("cải tiến") || q.includes("nhận xét") || q.includes("soạn báo cáo")) {
    const cls = batch?.class_code ?? "26DKHA1";
    const total = batch?.student_count ?? 10;
    return {
      answer: `Đoạn nhận xét & giải pháp cải tiến QT06 (Sổ theo dõi / BM06) cho ${code} — Lớp ${cls} (${total} SV):\n1) Phân tích kết quả: Tỷ lệ sinh viên đạt chuẩn đầu ra ở hầu hết các CLO vượt ngưỡng 70% theo quy định ĐBCL; điểm trung bình học phần đạt ${batch?.summary.average_score ?? 8.5}/10.\n2) Điểm cần lưu ý: ${batch?.summary.absent_count ?? 0} sinh viên vắng thi/thực hành và ${batch?.summary.discrepancy_count ?? 0} trường hợp chênh lệch làm tròn giữa bảng điểm Excel và công thức QT06 đã được ghi nhận.\n3) Giải pháp cải tiến kỳ tới: Rà soát tiêu chí rubric có điểm trung bình thấp, bổ sung bài tập hướng dẫn sớm trước tuần 6 và chuẩn hóa công thức kiểm toán tự động trước khi chốt sổ điểm.`,
      tool_traces: [
        {
          tool: "draft_improvement_report",
          arguments: { batch_id: batch?.id ?? 1001, course_code: code },
          result_summary: `Đã soạn báo cáo phân tích & giải pháp cải tiến cho ${code} (${cls}, ${total} SV).`,
        },
      ],
    };
  }
  if (
    q.includes("tổng hợp") ||
    q.includes("tiến độ") ||
    q.includes("bộ môn") ||
    q.includes("khoa") ||
    q.includes("toàn trường") ||
    q.includes("chưa chốt") ||
    q.includes("nghẽn")
  ) {
    return {
      answer:
        "Báo cáo Tổng hợp Quản trị & Điểm nghẽn CLO theo Phạm vi phân quyền:\n• Đã rà soát toàn bộ các lớp trong phạm vi quản lý của bạn.\n• Các lớp có chênh lệch làm tròn hoặc bất thường công thức (vd COS321 L10) cần giảng viên xác nhận lý do đối soát trước khi Chốt (Finalize).\n• Khuyến nghị ưu tiên xử lý các lớp đang ở trạng thái 'reconciling' và kiểm tra các CLO dưới ngưỡng 70% để kịp tiến độ nộp hồ sơ ĐBCL.",
      tool_traces: [
        {
          tool: "summarize_scope_governance",
          arguments: { scope: "role-scoped" },
          result_summary: "Đã tổng hợp tiến độ nộp hồ sơ, trạng thái Finalize và danh sách CLO < 70% trong phạm vi được phép.",
        },
      ],
    };
  }
  if (q.includes("cos321") || q.includes("l10") || q.includes("đảo") || q.includes("công thức")) {
    return {
      answer:
        "Kiểm toán công thức COS321 (Mẫu_bảng_điểm!L10): Phát hiện lỗi đảo trọng số tại L10 (`=F10*0.1+G10*0.1+H10*0.15+J10*0.1+I10*0.15+K10*0.1`). Tiêu đề I8 là Buổi 4 (10%) và J8 là Buổi 5 (15%), nhưng công thức Excel lại nhân nhầm I10*0.15 và J10*0.1. Ngoài ra có 3 SV vắng ('V'): 1911061715, 25800600743, 2280603595 được quy 0 điểm và xếp loại F.",
      tool_traces: [
        {
          tool: "audit_formula_anomalies",
          arguments: { course_code: "COS321", batch_id: batch?.id ?? 1003 },
          result_summary: "Phát hiện FORMULA_ANOMALY tại Mẫu_bảng_điểm!L10 (I10 vs J10 swap)",
        },
        {
          tool: "verify_qt06_readiness",
          arguments: { batch_id: batch?.id ?? 1003 },
          result_summary: "25 SV (3 SV vắng 'V'), 3 CLO: CLO1=3.5, CLO2=3.5, CLO3=3.0",
        },
      ],
    };
  }
  if (q.includes("cos120") || q.includes("ck") || q.includes("khung đề")) {
    return {
      answer:
        "Phân tích COS120 (51 SV, 25DTHB3): Sheet 'Điểm thi CK' bị copy-paste tiêu đề từ QT ('BẢNG ĐIỂM QUÁ TRÌNH') và chỉ ghi điểm tổng Bài 1..4 (max 2/3/2/3 = 10). Hệ thống tự động tách điểm từng câu về CLO1/CLO2/CLO3 theo [09.2026] COS120-Khung de thi 2026.txt và cảnh báo sai lệch DCCT (PLO3) vs PLO-PI.pdf (PLO2) ở PI2.3.",
      tool_traces: [
        {
          tool: "inspect_course_rules",
          arguments: { course_code: "COS120" },
          result_summary: "QT 50% + CK cộng raw Bài 1..4 (2/3/2/3) -> CLO1(4.0), CLO2(1.0), CLO3(3.0), CLO4(2.0)",
        },
      ],
    };
  }
  if (q.includes("chênh") || q.includes("cmp6086") || q.includes("làm tròn")) {
    return {
      answer:
        "Giải thích chênh lệch CMP6086: BM05a dùng `ROUND((QT+CK)/2, 1)` nên 8.75 -> 8.8 (Đỗ Minh Chiến) và 9.25 -> 9.3 (Trần Thục Linh), còn TongHop_CLO dùng `MROUND(..., 0.5)` cho ra 9.0 và 9.5 (chênh -0.25 điểm). Giảng viên có thể đối soát chọn nguồn chuẩn và ghi lý do bắt buộc trước khi Chốt (Finalize).",
      tool_traces: [
        {
          tool: "explain_discrepancy",
          arguments: { course_code: "CMP6086" },
          result_summary: "2 trường hợp làm tròn kép ROUND(...,1) vs MROUND(...,0.5)",
        },
      ],
    };
  }
  return {
    answer: `Trợ lý AI QT06 (Chế độ Offline Preview - ${code}): Đã kiểm tra cấu hình môn ${code}, quy tắc làm tròn, ngưỡng đạt cá nhân 60% và ngưỡng đạt lớp 70%. Hãy chọn chip kiểm toán nhanh hoặc khởi chạy API Gateway tại cổng 8000 để chạy truy vết trực tiếp trên SQLite.`,
    tool_traces: [
      {
        tool: "verify_qt06_readiness",
        arguments: { course_code: code },
        result_summary: `Sẵn sàng kiểm toán ${code} (Offline snapshot)`,
      },
    ],
  };
}
