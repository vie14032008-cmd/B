import '../../domain/models/models.dart';
import 'offline_demo_data.dart';

/// Stateless offline snapshot & deterministic QT06 auditor service.
/// Ensures the Flutter app runs immediately on any device without a running backend.
class OfflineDemoService {
  const OfflineDemoService();

  static const List<AuthUser> demoAccounts = [
    AuthUser(
      username: 'gv_cmp6086',
      fullName: 'Bùi Danh Hường',
      email: 'huongbd@hutech.edu.vn',
      role: UserRole.lecturer,
      facultyCode: 'CNTT',
      facultyName: 'Khoa Công nghệ Thông tin',
      departmentCode: 'BM_KHDL',
      departmentName: 'Bộ môn Khoa học dữ liệu & AI',
      allowedCourses: ['CMP6086'],
    ),
    AuthUser(
      username: 'gv_cmp1048',
      fullName: 'ThS. Lê Minh Hải',
      email: 'hailm@hutech.edu.vn',
      role: UserRole.lecturer,
      facultyCode: 'CNTT',
      facultyName: 'Khoa Công nghệ Thông tin',
      departmentCode: 'BM_KHDL',
      departmentName: 'Bộ môn Khoa học dữ liệu & AI',
      allowedCourses: ['CMP1048'],
    ),
    AuthUser(
      username: 'gv_cos120',
      fullName: 'ThS. Phạm Quốc Bảo',
      email: 'baopq@hutech.edu.vn',
      role: UserRole.lecturer,
      facultyCode: 'CNTT',
      facultyName: 'Khoa Công nghệ Thông tin',
      departmentCode: 'BM_KHMT',
      departmentName: 'Bộ môn Khoa học Máy tính',
      allowedCourses: ['COS120', 'COS321'],
    ),
    AuthUser(
      username: 'tbm_khdl',
      fullName: 'TS. Nguyễn Hoàng Nam (TBM KHDL)',
      email: 'namnh@hutech.edu.vn',
      role: UserRole.deptHead,
      facultyCode: 'CNTT',
      facultyName: 'Khoa Công nghệ Thông tin',
      departmentCode: 'BM_KHDL',
      departmentName: 'Bộ môn Khoa học dữ liệu & AI',
      allowedCourses: ['CMP6086', 'CMP1048'],
    ),
    AuthUser(
      username: 'tbm_khmt',
      fullName: 'TS. Đặng Thị Lan (TBM KHMT)',
      email: 'landt@hutech.edu.vn',
      role: UserRole.deptHead,
      facultyCode: 'CNTT',
      facultyName: 'Khoa Công nghệ Thông tin',
      departmentCode: 'BM_KHMT',
      departmentName: 'Bộ môn Khoa học Máy tính',
      allowedCourses: ['COS120', 'COS321'],
    ),
    AuthUser(
      username: 'khoa_cntt',
      fullName: 'PGS.TS. Trần Văn Khoa (BCN Khoa CNTT)',
      email: 'khoacntt@hutech.edu.vn',
      role: UserRole.facultyAdmin,
      facultyCode: 'CNTT',
      facultyName: 'Khoa Công nghệ Thông tin',
      departmentCode: 'ALL',
      departmentName: 'Toàn Khoa CNTT',
      allowedCourses: ['CMP6086', 'CMP1048', 'COS120', 'COS321'],
    ),
    AuthUser(
      username: 'admin',
      fullName: 'Phòng ĐBCL HUTECH (DKC)',
      email: 'dbcl@hutech.edu.vn',
      role: UserRole.admin,
      facultyCode: 'HUTECH',
      facultyName: 'Trường Đại học Công nghệ TP.HCM',
      departmentCode: 'ALL',
      departmentName: 'Phòng Đảm bảo Chất lượng',
      allowedCourses: ['CMP6086', 'CMP1048', 'COS120', 'COS321'],
    ),
  ];

  static const List<CourseConfig> coursePresets = [
    CourseConfig(
      courseCode: 'CMP6086',
      courseName: 'Kiến tập nghề nghiệp',
      version: '2026.1',
      qtRatio: 0.50,
      ckRatio: 0.50,
      roundingMode: 'dual_round_0.1_and_mround_0.5',
      individualThreshold: 0.60,
      classThreshold: 0.70,
      cloDefinitions: [
        CloDefinition(
          cloCode: 'CLO1',
          weight: 0.10,
          maxPoint: 1.0,
          description: 'Thực hiện bài tập cá nhân theo yêu cầu nghề nghiệp',
          ploCode: 'PLO1',
          piCode: 'PI1.1',
        ),
        CloDefinition(
          cloCode: 'CLO2',
          weight: 0.40,
          maxPoint: 4.0,
          description: 'Làm việc nhóm, nội dung báo cáo & ứng dụng công cụ AI',
          ploCode: 'PLO2',
          piCode: 'PI2.2',
        ),
        CloDefinition(
          cloCode: 'CLO3',
          weight: 0.30,
          maxPoint: 3.0,
          description: 'Thu hoạch kiến tập, phản ánh nghề nghiệp và vấn đáp',
          ploCode: 'PLO3',
          piCode: 'PI3.1',
        ),
        CloDefinition(
          cloCode: 'CLO4',
          weight: 0.20,
          maxPoint: 2.0,
          description: 'Chuyên cần, thái độ tích cực và tác phong chuyên nghiệp',
          ploCode: 'PLO4',
          piCode: 'PI4.2',
        ),
      ],
      criteria: [
        AssessmentCriterion(
            code: 'AT',
            label: 'Chuyên cần (40% QT)',
            phase: 'QT',
            weight: 0.20,
            cloTargets: {'CLO4': 0.20}),
        AssessmentCriterion(
            code: 'CW1',
            label: 'Bài tập cá nhân (20% QT)',
            phase: 'QT',
            weight: 0.10,
            cloTargets: {'CLO1': 0.10}),
        AssessmentCriterion(
            code: 'CW2',
            label: 'Bài tập nhóm (20% QT)',
            phase: 'QT',
            weight: 0.10,
            cloTargets: {'CLO2': 0.10}),
        AssessmentCriterion(
            code: 'EXAM',
            label: 'Thu hoạch kiến tập (20% QT)',
            phase: 'QT',
            weight: 0.10,
            cloTargets: {'CLO3': 0.10}),
        AssessmentCriterion(
            code: 'PRE_TC1',
            label: 'Nội dung báo cáo & trình bày (30% CK)',
            phase: 'CK',
            weight: 0.15,
            cloTargets: {'CLO2': 0.15}),
        AssessmentCriterion(
            code: 'PRE_TC2',
            label: 'Ứng dụng công cụ AI (30% CK)',
            phase: 'CK',
            weight: 0.15,
            cloTargets: {'CLO2': 0.15}),
        AssessmentCriterion(
            code: 'PRE_TC3',
            label: 'Phản ánh nghề nghiệp (20% CK)',
            phase: 'CK',
            weight: 0.10,
            cloTargets: {'CLO3': 0.10}),
        AssessmentCriterion(
            code: 'PRE_TC4',
            label: 'Vấn đáp (20% CK)',
            phase: 'CK',
            weight: 0.10,
            cloTargets: {'CLO3': 0.10}),
      ],
      notes: 'Dual rounding: ROUND((QT+CK)/2, 1) (BM05a) vs MROUND((QT+CK)/2, 0.5) (TongHop_CLO).',
    ),
    CourseConfig(
      courseCode: 'COS120',
      courseName: 'Cấu trúc dữ liệu & Giải thuật',
      version: '2026.1',
      qtRatio: 0.50,
      ckRatio: 0.50,
      roundingMode: 'round_0.1',
      individualThreshold: 0.60,
      classThreshold: 0.70,
      cloDefinitions: [
        CloDefinition(
          cloCode: 'CLO1',
          weight: 0.40,
          maxPoint: 4.0,
          description: 'Phân tích độ phức tạp và cài đặt cấu trúc dữ liệu tuyến tính/phi tuyến',
          ploCode: 'PLO2',
          piCode: 'PI2.3',
        ),
        CloDefinition(
          cloCode: 'CLO2',
          weight: 0.10,
          maxPoint: 1.0,
          description: 'Áp dụng giải thuật tìm kiếm, sắp xếp vào bài toán thực tế',
          ploCode: 'PLO2',
          piCode: 'PI2.1',
        ),
        CloDefinition(
          cloCode: 'CLO3',
          weight: 0.30,
          maxPoint: 3.0,
          description: 'Thiết kế và tối ưu giải thuật trên cây, đồ thị và bảng băm',
          ploCode: 'PLO3',
          piCode: 'PI3.2',
        ),
        CloDefinition(
          cloCode: 'CLO4',
          weight: 0.20,
          maxPoint: 2.0,
          description: 'Chuyên cần và tinh thần học tập tại lớp',
          ploCode: 'PLO4',
          piCode: 'PI4.1',
        ),
      ],
      criteria: [
        AssessmentCriterion(
            code: 'AT',
            label: 'Chuyên cần (40% QT)',
            phase: 'QT',
            weight: 0.20,
            cloTargets: {'CLO4': 0.20}),
        AssessmentCriterion(
            code: 'CW',
            label: 'Bài tập về nhà (30% QT)',
            phase: 'QT',
            weight: 0.15,
            cloTargets: {'CLO1': 0.05, 'CLO2': 0.05, 'CLO3': 0.05}),
        AssessmentCriterion(
            code: 'MID',
            label: 'Kiểm tra giữa kỳ (30% QT)',
            phase: 'QT',
            weight: 0.15,
            cloTargets: {'CLO1': 0.10, 'CLO3': 0.05}),
        AssessmentCriterion(
            code: 'BAI1',
            label: 'Bài 1 CK (max 2.0)',
            phase: 'CK',
            weight: 0.10,
            cloTargets: {'CLO1': 0.05, 'CLO3': 0.05}),
        AssessmentCriterion(
            code: 'BAI2',
            label: 'Bài 2 CK (max 3.0)',
            phase: 'CK',
            weight: 0.15,
            cloTargets: {'CLO1': 0.10, 'CLO2': 0.05}),
        AssessmentCriterion(
            code: 'BAI3',
            label: 'Bài 3 CK (max 2.0)',
            phase: 'CK',
            weight: 0.10,
            cloTargets: {'CLO1': 0.05, 'CLO3': 0.05}),
        AssessmentCriterion(
            code: 'BAI4',
            label: 'Bài 4 CK (max 3.0)',
            phase: 'CK',
            weight: 0.15,
            cloTargets: {'CLO1': 0.05, 'CLO3': 0.10}),
      ],
      notes: 'CK sử dụng điểm cộng Bài 1..4 (2+3+2+3=10) chia tỉ lệ theo Khung đề thi 2026.',
    ),
    CourseConfig(
      courseCode: 'COS321',
      courseName: 'Thực hành Cấu trúc dữ liệu & Giải thuật',
      version: '2026.1',
      qtRatio: 1.00,
      ckRatio: 0.00,
      roundingMode: 'mround_0.5',
      individualThreshold: 0.60,
      classThreshold: 0.70,
      cloDefinitions: [
        CloDefinition(
          cloCode: 'CLO1',
          weight: 0.35,
          maxPoint: 3.5,
          description: 'Cài đặt và kiểm thử các cấu trúc dữ liệu cơ bản (Buổi 1–3)',
          ploCode: 'PLO2',
          piCode: 'PI2.2',
        ),
        CloDefinition(
          cloCode: 'CLO2',
          weight: 0.35,
          maxPoint: 3.5,
          description: 'Cài đặt cây tìm kiếm, đồ thị và giải thuật nâng cao (Buổi 4–6)',
          ploCode: 'PLO3',
          piCode: 'PI3.1',
        ),
        CloDefinition(
          cloCode: 'CLO3',
          weight: 0.30,
          maxPoint: 3.0,
          description: 'Chuyên cần thực hành tại phòng máy',
          ploCode: 'PLO4',
          piCode: 'PI4.1',
        ),
      ],
      criteria: [
        AssessmentCriterion(
            code: 'AT',
            label: 'Chuyên cần thực hành (30%)',
            phase: 'QT',
            weight: 0.30,
            cloTargets: {'CLO3': 0.30}),
        AssessmentCriterion(
            code: 'TH1',
            label: 'Buổi 1 (10%)',
            phase: 'QT',
            weight: 0.10,
            cloTargets: {'CLO1': 0.10}),
        AssessmentCriterion(
            code: 'TH2',
            label: 'Buổi 2 (10%)',
            phase: 'QT',
            weight: 0.10,
            cloTargets: {'CLO1': 0.10}),
        AssessmentCriterion(
            code: 'TH3',
            label: 'Buổi 3 (15%)',
            phase: 'QT',
            weight: 0.15,
            cloTargets: {'CLO1': 0.15}),
        AssessmentCriterion(
            code: 'TH4',
            label: 'Buổi 4 (10%)',
            phase: 'QT',
            weight: 0.10,
            cloTargets: {'CLO2': 0.10}),
        AssessmentCriterion(
            code: 'TH5',
            label: 'Buổi 5 (15%)',
            phase: 'QT',
            weight: 0.15,
            cloTargets: {'CLO2': 0.15}),
        AssessmentCriterion(
            code: 'TH6',
            label: 'Buổi 6 (10%)',
            phase: 'QT',
            weight: 0.10,
            cloTargets: {'CLO2': 0.10}),
      ],
      notes: '100% Quá trình (3 CLOs). Phát hiện hoán đổi công thức I10/J10 tại cột L và 4 SV vắng (V).',
    ),
    CourseConfig(
      courseCode: 'CMP1048',
      courseName: 'Mạng xã hội',
      version: '2026.1',
      qtRatio: 0.50,
      ckRatio: 0.50,
      roundingMode: 'round_0.1',
      individualThreshold: 0.60,
      classThreshold: 0.70,
      cloDefinitions: [
        CloDefinition(
          cloCode: 'CLO1',
          weight: 0.15,
          maxPoint: 1.5,
          description: 'Thiết kế, xây dựng mạng xã hội phục vụ mục đích cụ thể',
          ploCode: 'PLO2',
          piCode: 'PI2.2',
        ),
        CloDefinition(
          cloCode: 'CLO2',
          weight: 0.50,
          maxPoint: 5.0,
          description: 'Đánh giá, khai thác mạng xã hội và phản biện học thuật',
          ploCode: 'PLO3',
          piCode: 'PI3.2',
        ),
        CloDefinition(
          cloCode: 'CLO3',
          weight: 0.15,
          maxPoint: 1.5,
          description: 'Kỹ năng trình bày và làm việc nhóm',
          ploCode: 'PLO4',
          piCode: 'PI4.1',
        ),
        CloDefinition(
          cloCode: 'CLO4',
          weight: 0.05,
          maxPoint: 0.5,
          description: 'Đọc hiểu tài liệu tiếng Anh chuyên ngành',
          ploCode: 'PLO5',
          piCode: 'PI5.3',
        ),
      ],
      criteria: [
        AssessmentCriterion(
            code: 'AT',
            label: 'Chuyên cần (15% - ngoài CLO)',
            phase: 'QT',
            weight: 0.15,
            cloTargets: {}),
        AssessmentCriterion(
            code: 'CW',
            label: 'Bài tập về nhà (15%)',
            phase: 'QT',
            weight: 0.15,
            cloTargets: {'CLO1': 0.15}),
        AssessmentCriterion(
            code: 'EXAM',
            label: 'Kiểm tra tại lớp (20%)',
            phase: 'QT',
            weight: 0.20,
            cloTargets: {'CLO2': 0.20}),
        AssessmentCriterion(
            code: 'PRE_TC1',
            label: 'Nội dung báo cáo (25% -> 20% CLO2 + 5% CLO4)',
            phase: 'CK',
            weight: 0.25,
            cloTargets: {'CLO2': 0.20, 'CLO4': 0.05}),
        AssessmentCriterion(
            code: 'PRE_TC2',
            label: 'Kỹ năng trình bày (5%)',
            phase: 'CK',
            weight: 0.05,
            cloTargets: {'CLO3': 0.05}),
        AssessmentCriterion(
            code: 'PRE_TC3',
            label: 'Trả lời câu hỏi (10%)',
            phase: 'CK',
            weight: 0.10,
            cloTargets: {'CLO2': 0.10}),
        AssessmentCriterion(
            code: 'PRE_TC4',
            label: 'Làm việc nhóm (10%)',
            phase: 'CK',
            weight: 0.10,
            cloTargets: {'CLO3': 0.10}),
      ],
      notes: 'AT (15%) nằm ngoài 4 CLOs; PRE_TC1 (25%) tách 20% CLO2 + 5% CLO4.',
    ),
  ];

  List<CourseConfig> getCourses() => coursePresets;

  List<BatchDetail> getAllDemoBatches() => [
        getDemoBatch('CMP6086'),
        getDemoBatch('COS120'),
        getDemoBatch('COS321'),
        getDemoBatch('CMP1048'),
      ];

  BatchDetail getDemoBatch(String courseCode) {
    final normalized = courseCode.toUpperCase();
    final config = coursePresets.firstWhere(
      (c) => c.courseCode == normalized,
      orElse: () => coursePresets.first,
    );

    final List<StudentCloRow> students;
    final String classCode;
    final String sourceFilename;
    final List<FormulaAnomaly> anomalies;

    final String ownerUsername;
    final String departmentCode;
    const String facultyCode = 'CNTT';

    switch (normalized) {
      case 'COS120':
        students = OfflineDemoData.cos120Students;
        classCode = '25DTHB3';
        sourceFilename = '(2026) COS120-QT - LT CTDL &GT 25DTHB3.xlsx';
        ownerUsername = 'gv_cos120';
        departmentCode = 'BM_KHMT';
        anomalies = const [
          FormulaAnomaly(
            code: 'HEADER_COPY_PASTE',
            severity: 'warning',
            sheetName: 'Điểm thi CK',
            cellRef: 'A3:E4',
            expectedFormula: 'BẢNG ĐIỂM THI CUỐI KỲ | Lớp 25DTHB3',
            actualFormula: 'BẢNG ĐIỂM QUÁ TRÌNH | Lớp: 25DTH',
            message:
                'Sheet "Điểm thi CK" còn tiêu đề copy-paste từ bảng quá trình và dùng điểm cộng Bài 1..4 (2/3/2/3=10) chưa tách câu phụ; Engine đã tự động nội suy tỷ lệ theo Khung đề thi 2026.',
          ),
          FormulaAnomaly(
            code: 'DCCT_TYPO_PLO',
            severity: 'info',
            sheetName: 'DCCT & PLO-PI',
            cellRef: 'Trang 1',
            expectedFormula: 'PI2.3 -> PLO2',
            actualFormula: 'PI2.3 -> PLO3 (DCCT)',
            message:
                'Phát hiện lỗi đánh máy PLO3 thay vì PLO2 cho PI2.3 trên trang 1 DCCT; đã đối chiếu chuẩn hóa theo PLO-PI.pdf.',
          ),
        ];
        break;
      case 'COS321':
        students = OfflineDemoData.cos321Students;
        classCode = '25DTHD1';
        sourceFilename = '(2026) COS321-TH CTDL&GT_25DTHD1.xlsx';
        ownerUsername = 'gv_cos120';
        departmentCode = 'BM_KHMT';
        anomalies = const [
          FormulaAnomaly(
            code: 'FORMULA_ANOMALY',
            severity: 'critical',
            sheetName: 'Mẫu_bảng_điểm',
            cellRef: 'L10:L33',
            expectedFormula: '=F10*0.1+G10*0.1+H10*0.15+I10*0.1+J10*0.15+K10*0.1',
            actualFormula: '=F10*0.1+G10*0.1+H10*0.15+J10*0.1+I10*0.15+K10*0.1',
            message:
                'Cảnh báo sai công thức tại cột L (L10..L33): Tiêu đề I8 ghi Buổi 4 (10%) & J8 ghi Buổi 5 (15%), nhưng công thức Excel lại hoán đổi thành J10*0.1 + I10*0.15! Engine tính lại theo trọng số đúng của Rubric.',
          ),
          FormulaAnomaly(
            code: 'ABSENT_MARKS',
            severity: 'warning',
            sheetName: 'Mẫu_bảng_điểm',
            cellRef: 'M9,M19,M31,M32',
            expectedFormula: 'Điểm số 0..10',
            actualFormula: 'V (Vắng)',
            message:
                'Có 4 sinh viên mang ký hiệu "V" (1911061715, 25800600980, 25800600743, 2280603595): ghi nhận vắng thi, điểm tính = 0, xếp loại F.',
          ),
        ];
        break;
      case 'CMP1048':
        students = OfflineDemoData.cmp1048Students;
        classCode = '23DKHA1';
        sourceFilename = 'CMP1048_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx';
        ownerUsername = 'gv_cmp1048';
        departmentCode = 'BM_KHDL';
        anomalies = const [
          FormulaAnomaly(
            code: 'MULTI_CLO_SPLIT',
            severity: 'info',
            sheetName: 'Bang2_CK',
            cellRef: 'D5:K33',
            expectedFormula: 'PRE_TC1 (25%) -> 20% CLO2 + 5% CLO4',
            actualFormula: 'CLO2 = ND*0.2 + TL*0.1; CLO4 = ND*0.05',
            message:
                'Chuyên cần AT (15%) nằm ngoài 4 CLOs; tiêu chí Nội dung báo cáo (25%) được tách chuẩn xác 20% vào CLO2 và 5% vào CLO4.',
          ),
        ];
        break;
      case 'CMP6086':
      default:
        students = OfflineDemoData.cmp6086Students;
        classCode = '26DKHA1';
        sourceFilename = 'Rubric Bảng điểm QT-CK 26DKHA1.xlsx';
        ownerUsername = 'gv_cmp6086';
        departmentCode = 'BM_KHDL';
        anomalies = const [
          FormulaAnomaly(
            code: 'DUAL_ROUNDING_DIFF',
            severity: 'warning',
            sheetName: 'BM05a vs TongHop_CLO',
            cellRef: 'QT-CK Round',
            expectedFormula: 'ROUND((QT+CK)/2, 1)',
            actualFormula: 'MROUND((QT+CK)/2, 0.5)',
            message:
                'Phát hiện sai khác làm tròn kép giữa BM05a (ROUND 0.1, vd 8.8) và TongHop_CLO (MROUND 0.5, vd 9.0) trên 5/10 sinh viên. Cần giảng viên đối soát xác nhận.',
          ),
        ];
        break;
    }

    final cloSummaries = _computeCloSummaries(config, students);
    final grades = <String, int>{
      'A': 0,
      'B+': 0,
      'B': 0,
      'C+': 0,
      'C': 0,
      'D+': 0,
      'D': 0,
      'F': 0,
    };
    for (final s in students) {
      grades[s.letterGrade] = (grades[s.letterGrade] ?? 0) + 1;
    }

    return BatchDetail(
      batchId: 'demo-$normalized',
      courseCode: config.courseCode,
      courseName: config.courseName,
      classCode: classCode,
      semester: 'HK1 2026-2027',
      sourceFilename: sourceFilename,
      status: 'reconciling',
      totalStudents: students.length,
      discrepancyCount: students.where((s) => s.hasDiscrepancy).length,
      absentCount: students.where((s) => s.isAbsent).length,
      cloSummaries: cloSummaries,
      anomalies: anomalies,
      students: students,
      gradeDistribution: grades,
      etag: 'offline-$normalized-v1',
      isFromOfflineSnapshot: true,
      updatedAtLabel: 'Snapshot Offline (${students.length} SV)',
      ownerUsername: ownerUsername,
      departmentCode: departmentCode,
      facultyCode: facultyCode,
    );
  }

  List<CloSummary> _computeCloSummaries(
    CourseConfig config,
    List<StudentCloRow> students,
  ) {
    final total = students.length;
    return config.cloDefinitions.map((def) {
      final passed = students.where((s) => s.cloPassed[def.cloCode] == true).length;
      final sumScore = students.fold<double>(
        0.0,
        (acc, s) => acc + (s.cloScores[def.cloCode] ?? 0.0),
      );
      final avg = total > 0 ? sumScore / total : 0.0;
      final rate = total > 0 ? passed / total : 0.0;
      return CloSummary(
        cloCode: def.cloCode,
        maxPoint: def.maxPoint,
        thresholdPoint: def.maxPoint * config.individualThreshold,
        passedCount: passed,
        totalCount: total,
        passRate: rate,
        averageScore: avg,
        classTargetRate: config.classThreshold,
        ploMapping: '${def.ploCode} / ${def.piCode}',
      );
    }).toList();
  }

  AgentMessage answerOffline({
    required String question,
    BatchDetail? activeBatch,
    AuthUser? currentUser,
    List<BatchDetail> scopedBatches = const [],
  }) {
    final q = question.toLowerCase();
    final batch = activeBatch ??
        (scopedBatches.isNotEmpty ? scopedBatches.first : getDemoBatch('COS321'));
    final traces = <String>['inspect_course_rules(${batch.courseCode})'];
    final buffer = StringBuffer();

    if (q.contains('cải tiến') ||
        q.contains('nhận xét') ||
        q.contains('soạn báo cáo') ||
        q.contains('sổ theo dõi') ||
        q.contains('bm06')) {
      traces.add('draft_improvement_report(${batch.batchId})');
      final weakClos = batch.cloSummaries.where((c) => !c.isAchieved).toList();
      final achievedClos = batch.cloSummaries.where((c) => c.isAchieved).toList();
      buffer.writeln(
        'Phân tích kết quả & Giải pháp cải tiến QT06 (${batch.courseCode} - Lớp ${batch.classCode}, ${batch.totalStudents} SV):',
      );
      buffer.writeln(
        '• Kết quả đạt CĐR: ${achievedClos.length}/${batch.cloSummaries.length} CLO đạt ngưỡng >=70% '
        '(${batch.cloSummaries.map((c) => "${c.cloCode}: ${(c.passRate * 100).toStringAsFixed(1)}%").join(", ")}).',
      );
      if (batch.absentCount > 0) {
        buffer.writeln(
          '• Ghi nhận ${batch.absentCount} sinh viên vắng thi/vắng thực hành (V -> F), cần nhắc nhở chuyên cần sớm ở tuần giữa kỳ.',
        );
      }
      if (weakClos.isNotEmpty) {
        buffer.writeln(
          '• Giải pháp cải tiến cho ${weakClos.map((c) => c.cloCode).join(", ")}: tăng bài tập thực hành có hướng dẫn trên lớp, bổ sung rubric phản hồi nhanh trước tuần 10 và rà soát đối chiếu câu hỏi đánh giá.',
        );
      } else {
        buffer.writeln(
          '• Giải pháp duy trì & nâng cao: chuẩn hóa ngân hàng rubric theo Khung đề thi 2026 và giữ tỷ trọng thực hành/đánh giá quá trình.',
        );
      }
      if (batch.anomalies.isNotEmpty) {
        buffer.writeln(
          '• Lưu ý kỹ thuật: đã kiểm toán và hiệu chỉnh ${batch.anomalies.length} cảnh báo công thức/dữ liệu nguồn trước khi xuất BM04/BM05a,b/BM06.',
        );
      }
    } else if (q.contains('tổng hợp') ||
        q.contains('tiến độ') ||
        q.contains('bộ môn') ||
        q.contains('khoa') ||
        q.contains('toàn trường') ||
        q.contains('chưa chốt') ||
        q.contains('< 70%') ||
        q.contains('<70%')) {
      final role = currentUser?.role ?? UserRole.lecturer;
      final scopeList = scopedBatches;
      traces.add(
        'summarize_scope_governance(role=${role.apiValue}, scope=${currentUser?.departmentCode ?? "ALL"})',
      );
      final finalizedCount = scopeList.where((b) => b.isFinalized).length;
      final pendingCount = scopeList.length - finalizedCount;
      final weakBatches = scopeList
          .where((b) => b.cloSummaries.any((c) => !c.isAchieved))
          .toList();
      final anomalyBatches =
          scopeList.where((b) => b.anomalies.any((a) => a.isCritical)).toList();

      buffer.writeln(
        'Tổng hợp quản trị QT06 — ${role.displayLabel} (${currentUser?.fullName ?? "HUTECH"}):',
      );
      buffer.writeln(
        '• Phạm vi hiển thị: ${scopeList.length} lớp học phần ($finalizedCount đã chốt QT06, $pendingCount đang rà soát/chờ chốt).',
      );
      if (weakBatches.isEmpty) {
        buffer.writeln('• Chuẩn đầu ra: 100% lớp trong phạm vi đạt >=70% ở tất cả CLO.');
      } else {
        buffer.writeln(
          '• Lớp có CLO < 70%: ${weakBatches.map((b) => "${b.courseCode}(${b.classCode})").join(", ")}.',
        );
      }
      if (anomalyBatches.isNotEmpty) {
        buffer.writeln(
          '• Cảnh báo công thức nghiêm trọng: ${anomalyBatches.map((b) => "${b.courseCode} (${b.anomalies.first.cellRef})").join(", ")} — cần kiểm tra trước khi chốt.',
        );
      }
    } else if (q.contains('l10') ||
        q.contains('công thức') ||
        q.contains('formula') ||
        q.contains('cos321') ||
        q.contains('hoán đổi') ||
        q.contains('bất thường')) {
      traces.add('audit_formula_anomalies(${batch.batchId})');
      if (batch.anomalies.isEmpty) {
        buffer.writeln('Không phát hiện bất thường công thức trong lô ${batch.courseCode}.');
      } else {
        buffer.writeln('Kết quả kiểm toán công thức cho ${batch.courseCode} (${batch.classCode}):');
        for (final a in batch.anomalies) {
          buffer.writeln('• [${a.severity.toUpperCase()}] ${a.sheetName}!${a.cellRef}: ${a.message}');
        }
      }
    } else if (q.contains('chênh') ||
        q.contains('lệch') ||
        q.contains('đối soát') ||
        q.contains('discrepancy') ||
        q.contains('round')) {
      traces.add('explain_discrepancy(${batch.batchId})');
      final diffs = batch.students.where((s) => s.hasDiscrepancy).toList();
      buffer.writeln(
          'Lô ${batch.courseCode} có ${diffs.length}/${batch.totalStudents} sinh viên cần đối soát:');
      for (final s in diffs.take(5)) {
        buffer.writeln(
            '• ${s.studentId} (${s.fullName}): App=${s.calcTotal} | MROUND=${s.calcTotalMround} | Excel=${s.excelTotal ?? "N/A"} — ${s.discrepancyNote}');
      }
      if (diffs.length > 5) {
        buffer.writeln('... và ${diffs.length - 5} sinh viên khác trong danh sách lọc "Chênh lệch".');
      }
    } else if (q.contains('clo') ||
        q.contains('đạt') ||
        q.contains('sẵn sàng') ||
        q.contains('qt06') ||
        q.contains('readiness')) {
      traces.add('verify_qt06_readiness(${batch.batchId})');
      buffer.writeln('Đánh giá mức độ đạt CĐR (${batch.courseCode} - ${batch.totalStudents} SV):');
      for (final c in batch.cloSummaries) {
        final pct = (c.passRate * 100).toStringAsFixed(1);
        final status = c.isAchieved ? 'ĐẠT >=70%' : 'CẦN CẢI TIẾN (<70%)';
        buffer.writeln(
            '• ${c.cloCode} (${c.ploMapping}): ${c.passedCount}/${c.totalCount} SV ($pct%) — $status');
      }
      buffer.writeln(
          'Còn ${batch.unresolvedDiscrepancyCount} chênh lệch chưa đối soát trước khi Chốt điểm.');
    } else {
      traces.add('trace_student_clo(${batch.courseCode})');
      buffer.writeln(
          'Trợ lý QT06 đang theo dõi lô ${batch.courseCode} (${batch.classCode}, ${batch.totalStudents} SV, ${batch.anomalies.length} cảnh báo công thức).');
      buffer.writeln(
          'Bạn có thể yêu cầu: "Soạn nhận xét & giải pháp cải tiến QT06", "Tổng hợp tiến độ & CLO < 70%", hoặc "Kiểm tra lỗi công thức L10".');
    }

    return AgentMessage(
      id: 'agent-${DateTime.now().microsecondsSinceEpoch}',
      isUser: false,
      text: buffer.toString().trim(),
      timestamp: DateTime.now(),
      toolTraces: traces,
      isFromOffline: true,
    );
  }
}
