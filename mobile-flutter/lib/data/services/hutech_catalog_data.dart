import 'package:flutter/foundation.dart';

/// HUTECH University institutional metadata (Mã trường DKC).
@immutable
class HutechSchoolInfo {
  const HutechSchoolInfo._();

  static const String schoolCode = 'DKC';
  static const String schoolName =
      'Trường Đại học Công nghệ TP.HCM (HUTECH)';
  static const String website = 'https://www.hutech.edu.vn';
  static const List<String> campuses = [
    'Cơ sở Điện Biên Phủ (475A Điện Biên Phủ, P.25, Q.Bình Thạnh)',
    'Khu Công nghệ cao TP.HCM — Sai Gon Hi-Tech Park (Campus E)',
    'Cơ sở Thủ Đức — Ung Văn Khiêm / Xa lộ Hà Nội (Campus U)',
  ];
}

/// Official MOET 7-digit HUTECH training major.
@immutable
class HutechMajor {
  const HutechMajor({
    required this.code,
    required this.name,
    required this.cluster,
    required this.faculty,
  });

  final String code;
  final String name;
  final String cluster;
  final String faculty;
}

/// Official HUTECH course code prefix taxonomy.
@immutable
class HutechCoursePrefix {
  const HutechCoursePrefix({
    required this.prefix,
    required this.meaning,
  });

  final String prefix;
  final String meaning;
}

/// Reference subject in HUTECH curriculum catalog.
@immutable
class HutechSubject {
  const HutechSubject({
    required this.code,
    required this.name,
    required this.credits,
    required this.prefix,
    required this.majorCodes,
    this.qt06Supported = false,
    this.presetCode,
  });

  final String code;
  final String name;
  final int credits;
  final String prefix;
  final List<String> majorCodes;
  final bool qt06Supported;
  final String? presetCode;
}

/// Authoritative offline catalog of HUTECH (DKC) 59 official MOET majors,
/// 16 course prefixes, and reference subjects for 0ms instant search.
class HutechCatalogData {
  HutechCatalogData._();

  static const String clusterCntt = 'CNTT & Trí tuệ nhân tạo';
  static const String clusterKyThuat = 'Kỹ thuật & Xây dựng';
  static const String clusterKinhTe = 'Kinh tế - Quản trị - Tài chính - Du lịch';
  static const String clusterLuatXaHoi =
      'Luật - Ngoại ngữ - KHXH - Truyền thông - Nghệ thuật';
  static const String clusterSucKhoe = 'Sức khỏe - Sinh học - Thực phẩm';

  static const List<String> clusters = [
    clusterCntt,
    clusterKyThuat,
    clusterKinhTe,
    clusterLuatXaHoi,
    clusterSucKhoe,
  ];

  static const List<HutechMajor> majors = [
    // 1. CNTT & Trí tuệ nhân tạo (7)
    HutechMajor(
      code: '7480201',
      name: 'Công nghệ thông tin',
      cluster: clusterCntt,
      faculty: 'Khoa Công nghệ thông tin',
    ),
    HutechMajor(
      code: '7460108',
      name: 'Khoa học dữ liệu',
      cluster: clusterCntt,
      faculty: 'Khoa Công nghệ thông tin',
    ),
    HutechMajor(
      code: '7480202',
      name: 'An toàn thông tin',
      cluster: clusterCntt,
      faculty: 'Khoa Công nghệ thông tin',
    ),
    HutechMajor(
      code: '7480208',
      name: 'An ninh mạng',
      cluster: clusterCntt,
      faculty: 'Khoa Công nghệ thông tin',
    ),
    HutechMajor(
      code: '7480107',
      name: 'Trí tuệ nhân tạo',
      cluster: clusterCntt,
      faculty: 'Khoa Công nghệ thông tin',
    ),
    HutechMajor(
      code: '7480101',
      name: 'Khoa học máy tính',
      cluster: clusterCntt,
      faculty: 'Khoa Công nghệ thông tin',
    ),
    HutechMajor(
      code: '7510209',
      name: 'Robot và trí tuệ nhân tạo',
      cluster: clusterCntt,
      faculty: 'Viện Kỹ thuật HUTECH',
    ),

    // 2. Kỹ thuật & Xây dựng (10)
    HutechMajor(
      code: '7510205',
      name: 'Công nghệ kỹ thuật ô tô',
      cluster: clusterKyThuat,
      faculty: 'Viện Kỹ thuật HUTECH',
    ),
    HutechMajor(
      code: '7520141',
      name: 'Công nghệ ô tô điện',
      cluster: clusterKyThuat,
      faculty: 'Viện Kỹ thuật HUTECH',
    ),
    HutechMajor(
      code: '7520101',
      name: 'Kỹ thuật cơ khí',
      cluster: clusterKyThuat,
      faculty: 'Viện Kỹ thuật HUTECH',
    ),
    HutechMajor(
      code: '7520201',
      name: 'Kỹ thuật điện, điện tử',
      cluster: clusterKyThuat,
      faculty: 'Viện Kỹ thuật HUTECH',
    ),
    HutechMajor(
      code: '7520103',
      name: 'Kỹ thuật cơ điện tử',
      cluster: clusterKyThuat,
      faculty: 'Viện Kỹ thuật HUTECH',
    ),
    HutechMajor(
      code: '7520216',
      name: 'Kỹ thuật điều khiển và tự động hóa',
      cluster: clusterKyThuat,
      faculty: 'Viện Kỹ thuật HUTECH',
    ),
    HutechMajor(
      code: '7580201',
      name: 'Kỹ thuật xây dựng',
      cluster: clusterKyThuat,
      faculty: 'Khoa Xây dựng',
    ),
    HutechMajor(
      code: '7580302',
      name: 'Quản lý xây dựng',
      cluster: clusterKyThuat,
      faculty: 'Khoa Xây dựng',
    ),
    HutechMajor(
      code: '7520301',
      name: 'Kỹ thuật môi trường',
      cluster: clusterKyThuat,
      faculty: 'Viện Khoa học Ứng dụng HUTECH',
    ),
    HutechMajor(
      code: '7510601',
      name: 'Kỹ thuật công nghiệp',
      cluster: clusterKyThuat,
      faculty: 'Viện Kỹ thuật HUTECH',
    ),

    // 3. Kinh tế - Quản trị - Tài chính - Du lịch (16)
    HutechMajor(
      code: '7340101',
      name: 'Quản trị kinh doanh',
      cluster: clusterKinhTe,
      faculty: 'Khoa Quản trị kinh doanh',
    ),
    HutechMajor(
      code: '7340115',
      name: 'Marketing',
      cluster: clusterKinhTe,
      faculty: 'Khoa Marketing - Kinh doanh quốc tế',
    ),
    HutechMajor(
      code: '7340114',
      name: 'Digital Marketing',
      cluster: clusterKinhTe,
      faculty: 'Khoa Marketing - Kinh doanh quốc tế',
    ),
    HutechMajor(
      code: '7310101',
      name: 'Kinh doanh quốc tế',
      cluster: clusterKinhTe,
      faculty: 'Khoa Marketing - Kinh doanh quốc tế',
    ),
    HutechMajor(
      code: '7310106',
      name: 'Kinh tế quốc tế',
      cluster: clusterKinhTe,
      faculty: 'Khoa Tài chính - Thương mại',
    ),
    HutechMajor(
      code: '7310109',
      name: 'Kinh tế số',
      cluster: clusterKinhTe,
      faculty: 'Khoa Tài chính - Thương mại',
    ),
    HutechMajor(
      code: '7340201',
      name: 'Tài chính - Ngân hàng',
      cluster: clusterKinhTe,
      faculty: 'Khoa Tài chính - Thương mại',
    ),
    HutechMajor(
      code: '7340301',
      name: 'Kế toán',
      cluster: clusterKinhTe,
      faculty: 'Khoa Tài chính - Thương mại',
    ),
    HutechMajor(
      code: '7340205',
      name: 'Công nghệ tài chính (Fintech)',
      cluster: clusterKinhTe,
      faculty: 'Khoa Tài chính - Thương mại',
    ),
    HutechMajor(
      code: '7810103',
      name: 'Quản trị dịch vụ du lịch và lữ hành',
      cluster: clusterKinhTe,
      faculty: 'Khoa Quản trị Du lịch - Nhà hàng - Khách sạn',
    ),
    HutechMajor(
      code: '7810201',
      name: 'Quản trị khách sạn',
      cluster: clusterKinhTe,
      faculty: 'Khoa Quản trị Du lịch - Nhà hàng - Khách sạn',
    ),
    HutechMajor(
      code: '7810202',
      name: 'Quản trị nhà hàng và dịch vụ ăn uống',
      cluster: clusterKinhTe,
      faculty: 'Khoa Quản trị Du lịch - Nhà hàng - Khách sạn',
    ),
    HutechMajor(
      code: '7510606',
      name: 'Logistics và Quản lý chuỗi cung ứng',
      cluster: clusterKinhTe,
      faculty: 'Khoa Quản trị kinh doanh',
    ),
    HutechMajor(
      code: '7340404',
      name: 'Quản trị nhân lực',
      cluster: clusterKinhTe,
      faculty: 'Khoa Quản trị kinh doanh',
    ),
    HutechMajor(
      code: '7340116',
      name: 'Bất động sản',
      cluster: clusterKinhTe,
      faculty: 'Khoa Quản trị kinh doanh',
    ),
    HutechMajor(
      code: '7340122',
      name: 'Thương mại điện tử',
      cluster: clusterKinhTe,
      faculty: 'Khoa Tài chính - Thương mại',
    ),

    // 4. Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật (18)
    HutechMajor(
      code: '7380101',
      name: 'Luật',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Luật',
    ),
    HutechMajor(
      code: '7380107',
      name: 'Luật kinh tế',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Luật',
    ),
    HutechMajor(
      code: '7220201',
      name: 'Ngôn ngữ Anh',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Tiếng Anh',
    ),
    HutechMajor(
      code: '7220204',
      name: 'Ngôn ngữ Trung Quốc',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Trung Quốc học',
    ),
    HutechMajor(
      code: '7220209',
      name: 'Ngôn ngữ Nhật',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Nhật Bản học',
    ),
    HutechMajor(
      code: '7220210',
      name: 'Ngôn ngữ Hàn Quốc',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Hàn Quốc học',
    ),
    HutechMajor(
      code: '7310206',
      name: 'Quan hệ quốc tế',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Khoa học Xã hội & Quan hệ công chúng',
    ),
    HutechMajor(
      code: '7320108',
      name: 'Quan hệ công chúng',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Khoa học Xã hội & Quan hệ công chúng',
    ),
    HutechMajor(
      code: '7310401',
      name: 'Tâm lý học',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Khoa học Xã hội & Quan hệ công chúng',
    ),
    HutechMajor(
      code: '7310606',
      name: 'Đông phương học',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Đông phương học',
    ),
    HutechMajor(
      code: '7310630',
      name: 'Việt Nam học',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Khoa học Xã hội & Quan hệ công chúng',
    ),
    HutechMajor(
      code: '7320106',
      name: 'Công nghệ truyền thông',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Truyền thông & Thiết kế',
    ),
    HutechMajor(
      code: '7210403',
      name: 'Thiết kế đồ họa',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Kiến trúc - Mỹ thuật',
    ),
    HutechMajor(
      code: '7210404',
      name: 'Thiết kế thời trang',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Kiến trúc - Mỹ thuật',
    ),
    HutechMajor(
      code: '7210405',
      name: 'Thiết kế nội thất',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Kiến trúc - Mỹ thuật',
    ),
    HutechMajor(
      code: '7580101',
      name: 'Kiến trúc',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Kiến trúc - Mỹ thuật',
    ),
    HutechMajor(
      code: '7210302',
      name: 'Công nghệ điện ảnh truyền hình',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Truyền thông & Thiết kế',
    ),
    HutechMajor(
      code: '7210205',
      name: 'Thanh nhạc',
      cluster: clusterLuatXaHoi,
      faculty: 'Khoa Truyền thông & Thiết kế',
    ),

    // 5. Sức khỏe - Sinh học - Thực phẩm (8)
    HutechMajor(
      code: '7720101',
      name: 'Y khoa',
      cluster: clusterSucKhoe,
      faculty: 'Khoa Y',
    ),
    HutechMajor(
      code: '7720201',
      name: 'Dược học',
      cluster: clusterSucKhoe,
      faculty: 'Khoa Dược',
    ),
    HutechMajor(
      code: '7720301',
      name: 'Điều dưỡng',
      cluster: clusterSucKhoe,
      faculty: 'Khoa Điều dưỡng - Kỹ thuật Y học',
    ),
    HutechMajor(
      code: '7720601',
      name: 'Kỹ thuật xét nghiệm y học',
      cluster: clusterSucKhoe,
      faculty: 'Khoa Điều dưỡng - Kỹ thuật Y học',
    ),
    HutechMajor(
      code: '7420201',
      name: 'Công nghệ sinh học',
      cluster: clusterSucKhoe,
      faculty: 'Viện Khoa học Ứng dụng HUTECH',
    ),
    HutechMajor(
      code: '7540101',
      name: 'Công nghệ thực phẩm',
      cluster: clusterSucKhoe,
      faculty: 'Viện Khoa học Ứng dụng HUTECH',
    ),
    HutechMajor(
      code: '7420207',
      name: 'Công nghệ thẩm mỹ',
      cluster: clusterSucKhoe,
      faculty: 'Viện Khoa học Ứng dụng HUTECH',
    ),
    HutechMajor(
      code: '7810301',
      name: 'Quản lý thể dục thể thao',
      cluster: clusterSucKhoe,
      faculty: 'Khoa Quản trị kinh doanh',
    ),
  ];

  static const List<HutechCoursePrefix> prefixes = [
    HutechCoursePrefix(prefix: 'CMP', meaning: 'Học phần chuyên ngành CNTT / Tin học ứng dụng'),
    HutechCoursePrefix(prefix: 'COS', meaning: 'Cơ sở ngành Khoa học Máy tính & Thuật toán'),
    HutechCoursePrefix(prefix: 'INT', meaning: 'Thực tập doanh nghiệp / Đồ án chuyên ngành'),
    HutechCoursePrefix(prefix: 'MAT', meaning: 'Toán học & Xác suất Thống kê'),
    HutechCoursePrefix(prefix: 'ENG', meaning: 'Tiếng Anh chuyên ngành & Ngoại ngữ'),
    HutechCoursePrefix(prefix: 'SKL', meaning: 'Kỹ năng mềm & Khởi nghiệp'),
    HutechCoursePrefix(prefix: 'BUS', meaning: 'Quản trị kinh doanh & Thương mại'),
    HutechCoursePrefix(prefix: 'MKT', meaning: 'Marketing & Truyền thông số'),
    HutechCoursePrefix(prefix: 'FIN', meaning: 'Tài chính - Ngân hàng & Fintech'),
    HutechCoursePrefix(prefix: 'ACC', meaning: 'Kế toán & Kiểm toán'),
    HutechCoursePrefix(prefix: 'LAW', meaning: 'Luật & Pháp lý doanh nghiệp'),
    HutechCoursePrefix(prefix: 'MED', meaning: 'Y khoa & Khoa học Sức khỏe'),
    HutechCoursePrefix(prefix: 'PHA', meaning: 'Dược học & Hóa dược'),
    HutechCoursePrefix(prefix: 'ARC', meaning: 'Kiến trúc & Thiết kế Mỹ thuật'),
    HutechCoursePrefix(prefix: 'MEC', meaning: 'Cơ khí - Ô tô & Tự động hóa'),
    HutechCoursePrefix(prefix: 'ELC', meaning: 'Kỹ thuật Điện - Điện tử'),
  ];

  static const List<HutechSubject> subjects = [
    // 4 active QT06 courses
    HutechSubject(
      code: 'CMP6086',
      name: 'Nhập môn ngành Khoa học dữ liệu',
      credits: 3,
      prefix: 'CMP',
      majorCodes: ['7460108', '7480201'],
      qt06Supported: true,
      presetCode: 'CMP6086',
    ),
    HutechSubject(
      code: 'CMP1048',
      name: 'Mạng xã hội',
      credits: 3,
      prefix: 'CMP',
      majorCodes: ['7480201', '7460108'],
      qt06Supported: true,
      presetCode: 'CMP1048',
    ),
    HutechSubject(
      code: 'COS120',
      name: 'Cấu trúc dữ liệu và giải thuật',
      credits: 3,
      prefix: 'COS',
      majorCodes: ['7480201', '7460108', '7480107', '7480101'],
      qt06Supported: true,
      presetCode: 'COS120',
    ),
    HutechSubject(
      code: 'COS321',
      name: 'Thực hành Cấu trúc dữ liệu và giải thuật',
      credits: 1,
      prefix: 'COS',
      majorCodes: ['7480201', '7460108', '7480107', '7480101'],
      qt06Supported: true,
      presetCode: 'COS321',
    ),
    // Additional HUTECH reference subjects (28 total matching services/shared/hutech_catalog.py)
    HutechSubject(
      code: 'CMP164',
      name: 'Kỹ thuật lập trình',
      credits: 3,
      prefix: 'CMP',
      majorCodes: ['7480201', '7460108', '7480107'],
    ),
    HutechSubject(
      code: 'CMP163',
      name: 'Cơ sở lập trình',
      credits: 3,
      prefix: 'CMP',
      majorCodes: ['7480201', '7480202', '7480208'],
    ),
    HutechSubject(
      code: 'CMP175',
      name: 'Lập trình hướng đối tượng',
      credits: 3,
      prefix: 'CMP',
      majorCodes: ['7480201', '7480101', '7480107'],
    ),
    HutechSubject(
      code: 'CMP1025',
      name: 'Phát triển ứng dụng trên thiết bị di động',
      credits: 3,
      prefix: 'CMP',
      majorCodes: ['7480201'],
    ),
    HutechSubject(
      code: 'CMP1074',
      name: 'Phân tích dữ liệu lớn (Big Data)',
      credits: 3,
      prefix: 'CMP',
      majorCodes: ['7460108', '7480107'],
    ),
    HutechSubject(
      code: 'COS136',
      name: 'Cơ sở dữ liệu',
      credits: 3,
      prefix: 'COS',
      majorCodes: ['7480201', '7460108', '7480202'],
    ),
    HutechSubject(
      code: 'COS138',
      name: 'Mạng máy tính',
      credits: 3,
      prefix: 'COS',
      majorCodes: ['7480201', '7480202', '7480208'],
    ),
    HutechSubject(
      code: 'COS141',
      name: 'Hệ điều hành',
      credits: 3,
      prefix: 'COS',
      majorCodes: ['7480201', '7480101', '7480208'],
    ),
    HutechSubject(
      code: 'INT1408',
      name: 'Học máy (Machine Learning)',
      credits: 3,
      prefix: 'INT',
      majorCodes: ['7460108', '7480107', '7480101'],
    ),
    HutechSubject(
      code: 'INT1420',
      name: 'An toàn bảo mật hệ thống thông tin',
      credits: 3,
      prefix: 'INT',
      majorCodes: ['7480202', '7480208'],
    ),
    HutechSubject(
      code: 'MAT104',
      name: 'Đại số tuyến tính',
      credits: 3,
      prefix: 'MAT',
      majorCodes: ['7480201', '7460108', '7520101'],
    ),
    HutechSubject(
      code: 'MAT107',
      name: 'Xác suất thống kê',
      credits: 3,
      prefix: 'MAT',
      majorCodes: ['7460108', '7480107', '7340201'],
    ),
    HutechSubject(
      code: 'ENG101',
      name: 'Tiếng Anh 1 (Academic English)',
      credits: 3,
      prefix: 'ENG',
      majorCodes: ['7480201', '7220201', '7340101'],
    ),
    HutechSubject(
      code: 'SKL101',
      name: 'Kỹ năng làm việc nhóm & Giao tiếp',
      credits: 2,
      prefix: 'SKL',
      majorCodes: ['7480201', '7340101', '7810103'],
    ),
    HutechSubject(
      code: 'BUS101',
      name: 'Quản trị học đại cương',
      credits: 3,
      prefix: 'BUS',
      majorCodes: ['7340101', '7310101', '7340404'],
    ),
    HutechSubject(
      code: 'MKT102',
      name: 'Nguyên lý Marketing',
      credits: 3,
      prefix: 'MKT',
      majorCodes: ['7340115', '7340114', '7340122'],
    ),
    HutechSubject(
      code: 'FIN201',
      name: 'Tài chính doanh nghiệp & Fintech',
      credits: 3,
      prefix: 'FIN',
      majorCodes: ['7340201', '7340205', '7310109'],
    ),
    HutechSubject(
      code: 'ACC101',
      name: 'Nguyên lý kế toán',
      credits: 3,
      prefix: 'ACC',
      majorCodes: ['7340301', '7340201'],
    ),
    HutechSubject(
      code: 'LAW101',
      name: 'Pháp luật đại cương',
      credits: 2,
      prefix: 'LAW',
      majorCodes: ['7380101', '7380107', '7480201'],
    ),
    HutechSubject(
      code: 'MED101',
      name: 'Giải phẫu học cơ bản',
      credits: 3,
      prefix: 'MED',
      majorCodes: ['7720101', '7720301', '7720601'],
    ),
    HutechSubject(
      code: 'PHA101',
      name: 'Hóa dược đại cương',
      credits: 3,
      prefix: 'PHA',
      majorCodes: ['7720201'],
    ),
    HutechSubject(
      code: 'ARC101',
      name: 'Cơ sở tạo hình & Thiết kế',
      credits: 3,
      prefix: 'ARC',
      majorCodes: ['7580101', '7210403', '7210405'],
    ),
    HutechSubject(
      code: 'MEC201',
      name: 'Kết cấu động cơ đốt trong & Ô tô điện',
      credits: 3,
      prefix: 'MEC',
      majorCodes: ['7510205', '7520141', '7520101'],
    ),
    HutechSubject(
      code: 'ELC201',
      name: 'Vi điều khiển & Hệ thống tự động hóa',
      credits: 3,
      prefix: 'ELC',
      majorCodes: ['7520201', '7520216', '7520103'],
    ),
  ];

  static List<HutechMajor> searchMajors({
    String query = '',
    String? cluster,
  }) {
    final q = query.trim().toLowerCase();
    return majors.where((m) {
      if (cluster != null && cluster.isNotEmpty && m.cluster != cluster) {
        return false;
      }
      if (q.isEmpty) return true;
      return m.code.toLowerCase().contains(q) ||
          m.name.toLowerCase().contains(q) ||
          m.faculty.toLowerCase().contains(q);
    }).toList();
  }

  static List<HutechSubject> searchSubjects({
    String query = '',
    String? prefix,
  }) {
    final q = query.trim().toLowerCase();
    return subjects.where((s) {
      if (prefix != null && prefix.isNotEmpty && s.prefix != prefix) {
        return false;
      }
      if (q.isEmpty) return true;
      return s.code.toLowerCase().contains(q) ||
          s.name.toLowerCase().contains(q) ||
          s.majorCodes.any((mc) => mc.contains(q));
    }).toList();
  }
}
