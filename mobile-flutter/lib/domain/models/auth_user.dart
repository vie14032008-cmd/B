import 'package:flutter/foundation.dart';

/// 4-tier HUTECH institutional role hierarchy + QA admin.
enum UserRole {
  lecturer,
  deptHead,
  facultyAdmin,
  qaAdmin,
  admin,
}

extension UserRoleX on UserRole {
  String get apiValue {
    switch (this) {
      case UserRole.lecturer:
        return 'lecturer';
      case UserRole.deptHead:
        return 'dept_head';
      case UserRole.facultyAdmin:
        return 'faculty_admin';
      case UserRole.qaAdmin:
        return 'qa_admin';
      case UserRole.admin:
        return 'admin';
    }
  }

  String get displayLabel {
    switch (this) {
      case UserRole.lecturer:
        return 'Giảng viên';
      case UserRole.deptHead:
        return 'Trưởng Bộ môn';
      case UserRole.facultyAdmin:
        return 'Ban Chủ nhiệm Khoa';
      case UserRole.qaAdmin:
        return 'Chuyên viên ĐBCL';
      case UserRole.admin:
        return 'Phòng ĐBCL Trường';
    }
  }

  static UserRole fromApi(String? raw) {
    switch (raw?.trim().toLowerCase()) {
      case 'dept_head':
        return UserRole.deptHead;
      case 'faculty_admin':
        return UserRole.facultyAdmin;
      case 'qa_admin':
        return UserRole.qaAdmin;
      case 'admin':
        return UserRole.admin;
      case 'lecturer':
      default:
        return UserRole.lecturer;
    }
  }
}

/// Institutional department option under a HUTECH faculty.
@immutable
class HutechDepartmentUnit {
  const HutechDepartmentUnit({
    required this.code,
    required this.name,
  });

  final String code;
  final String name;
}

/// Institutional faculty option for HUTECH registration.
@immutable
class HutechFacultyUnit {
  const HutechFacultyUnit({
    required this.code,
    required this.name,
    required this.departments,
  });

  final String code;
  final String name;
  final List<HutechDepartmentUnit> departments;
}

const List<HutechFacultyUnit> kHutechOrgUnits = [
  HutechFacultyUnit(
    code: 'CNTT',
    name: 'Khoa Công nghệ Thông tin',
    departments: [
      HutechDepartmentUnit(code: 'BM_KHDL', name: 'Bộ môn Khoa học dữ liệu & AI'),
      HutechDepartmentUnit(code: 'BM_KHMT', name: 'Bộ môn Khoa học Máy tính'),
      HutechDepartmentUnit(code: 'BM_CNPM', name: 'Bộ môn Công nghệ Phần mềm'),
      HutechDepartmentUnit(code: 'BM_ATTT', name: 'Bộ môn An toàn Thông tin'),
    ],
  ),
  HutechFacultyUnit(
    code: 'KTQT',
    name: 'Khoa Quản trị Kinh doanh & Tài chính',
    departments: [
      HutechDepartmentUnit(code: 'BM_QTKD', name: 'Bộ môn Quản trị Kinh doanh'),
      HutechDepartmentUnit(code: 'BM_TCNH', name: 'Bộ môn Tài chính - Ngân hàng'),
    ],
  ),
  HutechFacultyUnit(
    code: 'KTXD',
    name: 'Viện Kỹ thuật HUTECH & Xây dựng',
    departments: [
      HutechDepartmentUnit(code: 'BM_OTO', name: 'Bộ môn Công nghệ Ô tô'),
      HutechDepartmentUnit(code: 'BM_DDT', name: 'Bộ môn Điện - Điện tử'),
    ],
  ),
  HutechFacultyUnit(
    code: 'LUAT',
    name: 'Khoa Luật',
    departments: [
      HutechDepartmentUnit(code: 'BM_LUAT', name: 'Bộ môn Luật Kinh tế'),
    ],
  ),
];

/// Authenticated HUTECH user with role-based data isolation scope.
@immutable
class AuthUser {
  const AuthUser({
    required this.username,
    required this.fullName,
    required this.role,
    required this.facultyCode,
    required this.facultyName,
    required this.departmentCode,
    required this.departmentName,
    this.email = '',
    this.allowedCourses = const [],
  });

  final String username;
  final String fullName;
  final String email;
  final UserRole role;
  final String facultyCode;
  final String facultyName;
  final String departmentCode;
  final String departmentName;
  final List<String> allowedCourses;

  String get scopeExplanation {
    switch (role) {
      case UserRole.lecturer:
        return 'Không gian cá nhân — Chỉ hiển thị lịch sử lớp của riêng bạn ($username).';
      case UserRole.deptHead:
        return 'Phạm vi $departmentName ($departmentCode) — Rà soát các lớp thuộc bộ môn.';
      case UserRole.facultyAdmin:
        return 'Phạm vi $facultyName ($facultyCode) — Giám sát hồ sơ QT06 toàn Khoa.';
      case UserRole.qaAdmin:
      case UserRole.admin:
        return 'Phạm vi Phòng ĐBCL Toàn trường HUTECH (DKC) — Kiểm định liên Khoa.';
    }
  }

  String get aiRoleSummary {
    switch (role) {
      case UserRole.lecturer:
        return 'Hỗ trợ Giảng viên: kiểm toán công thức Excel, giải thích điểm SV, kiểm tra chốt QT06 và soạn nhận xét cải tiến Sổ theo dõi/BM06.';
      case UserRole.deptHead:
        return 'Hỗ trợ Trưởng Bộ môn: tổng hợp tiến độ nộp QT06, phát hiện lớp có CLO < 70% và rà soát công thức trong $departmentName.';
      case UserRole.facultyAdmin:
        return 'Hỗ trợ Ban Chủ nhiệm Khoa: giám sát toàn diện các học phần thuộc $facultyName và cảnh báo tỷ lệ đạt chuẩn CĐR.';
      case UserRole.qaAdmin:
      case UserRole.admin:
        return 'Hỗ trợ Phòng ĐBCL (DKC): tổng hợp tiến độ toàn trường, kiểm toán tuân thủ QT06 và chỉ đạo cải tiến liên Khoa.';
    }
  }

  factory AuthUser.fromJson(Map<String, dynamic> json) {
    final courses = (json['allowed_courses'] as List<dynamic>? ?? [])
        .map((e) => e.toString())
        .toList();
    return AuthUser(
      username: json['username']?.toString() ?? 'user',
      fullName: json['full_name']?.toString() ??
          json['username']?.toString() ??
          'Người dùng HUTECH',
      email: json['email']?.toString() ?? '',
      role: UserRoleX.fromApi(json['role']?.toString()),
      facultyCode: json['faculty_code']?.toString() ?? 'CNTT',
      facultyName:
          json['faculty_name']?.toString() ?? 'Khoa Công nghệ Thông tin',
      departmentCode: json['department_code']?.toString() ?? 'BM_KHDL',
      departmentName: json['department_name']?.toString() ??
          'Bộ môn Khoa học dữ liệu & AI',
      allowedCourses: courses,
    );
  }
}
