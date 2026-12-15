import type { CourseCode } from "../types/qt06";

export interface HutechSchoolInfo {
  school_code: string;
  name_vi: string;
  name_en: string;
  website: string;
  colors: {
    blue: string;
    gold: string;
    red: string;
  };
  campuses: Array<{
    name: string;
    address: string;
  }>;
}

export type HutechCluster =
  | "CNTT & Trí tuệ nhân tạo"
  | "Kỹ thuật & Xây dựng"
  | "Kinh tế - Quản trị - Tài chính - Du lịch"
  | "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật"
  | "Sức khỏe - Sinh học - Thực phẩm";

export interface HutechMajor {
  code: string;
  name: string;
  cluster: HutechCluster;
  faculty: string;
}

export interface HutechPrefix {
  prefix: string;
  name: string;
  faculty: string;
  description: string;
}

export interface HutechSubject {
  code: string;
  name: string;
  credits: number;
  prefix: string;
  major_codes: string[];
  qt06_supported: boolean;
  preset_code?: CourseCode | null;
}

export const HUTECH_SCHOOL_INFO: HutechSchoolInfo = {
  school_code: "DKC",
  name_vi: "Trường Đại học Công nghệ TP.HCM (HUTECH)",
  name_en: "Ho Chi Minh City University of Technology",
  website: "https://www.hutech.edu.vn",
  colors: {
    blue: "#0063A7",
    gold: "#F7B500",
    red: "#E31E24",
  },
  campuses: [
    {
      name: "Trụ sở Điện Biên Phủ (Saigon Campus)",
      address: "475A Điện Biên Phủ, P.25, Q. Bình Thạnh, TP.HCM",
    },
    {
      name: "Trung tâm Đào tạo Nhân lực Chất lượng cao (Thu Duc Campus - Khu E)",
      address: "Khu Công nghệ cao TP.HCM (SHTP), Xa lộ Hà Nội, P. Hiệp Phú, TP. Thủ Đức",
    },
    {
      name: "Viện Công nghệ Cao HUTECH (Khu U)",
      address: "Khu Công nghệ cao TP.HCM (SHTP), P. Long Thạnh Mỹ, TP. Thủ Đức",
    },
  ],
};

export const HUTECH_CLUSTERS: HutechCluster[] = [
  "CNTT & Trí tuệ nhân tạo",
  "Kỹ thuật & Xây dựng",
  "Kinh tế - Quản trị - Tài chính - Du lịch",
  "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật",
  "Sức khỏe - Sinh học - Thực phẩm",
];

export const HUTECH_MAJORS: HutechMajor[] = [
  // 1. CNTT & Trí tuệ nhân tạo (7)
  { code: "7480201", name: "Công nghệ thông tin", cluster: "CNTT & Trí tuệ nhân tạo", faculty: "Khoa Công nghệ thông tin" },
  { code: "7460108", name: "Khoa học dữ liệu", cluster: "CNTT & Trí tuệ nhân tạo", faculty: "Khoa Công nghệ thông tin" },
  { code: "7480202", name: "An toàn thông tin", cluster: "CNTT & Trí tuệ nhân tạo", faculty: "Khoa Công nghệ thông tin" },
  { code: "7480208", name: "An ninh mạng", cluster: "CNTT & Trí tuệ nhân tạo", faculty: "Khoa Công nghệ thông tin" },
  { code: "7480107", name: "Trí tuệ nhân tạo", cluster: "CNTT & Trí tuệ nhân tạo", faculty: "Khoa Công nghệ thông tin" },
  { code: "7480101", name: "Khoa học máy tính", cluster: "CNTT & Trí tuệ nhân tạo", faculty: "Khoa Công nghệ thông tin" },
  { code: "7510209", name: "Robot và trí tuệ nhân tạo", cluster: "CNTT & Trí tuệ nhân tạo", faculty: "Viện Kỹ thuật HUTECH" },

  // 2. Kỹ thuật & Xây dựng (10)
  { code: "7510205", name: "Công nghệ kỹ thuật ô tô", cluster: "Kỹ thuật & Xây dựng", faculty: "Viện Kỹ thuật HUTECH" },
  { code: "7520141", name: "Công nghệ ô tô điện", cluster: "Kỹ thuật & Xây dựng", faculty: "Viện Kỹ thuật HUTECH" },
  { code: "7520101", name: "Kỹ thuật cơ khí", cluster: "Kỹ thuật & Xây dựng", faculty: "Viện Kỹ thuật HUTECH" },
  { code: "7520201", name: "Kỹ thuật điện, điện tử", cluster: "Kỹ thuật & Xây dựng", faculty: "Viện Kỹ thuật HUTECH" },
  { code: "7520103", name: "Kỹ thuật cơ điện tử", cluster: "Kỹ thuật & Xây dựng", faculty: "Viện Kỹ thuật HUTECH" },
  { code: "7520216", name: "Kỹ thuật điều khiển và tự động hóa", cluster: "Kỹ thuật & Xây dựng", faculty: "Viện Kỹ thuật HUTECH" },
  { code: "7580201", name: "Kỹ thuật xây dựng", cluster: "Kỹ thuật & Xây dựng", faculty: "Khoa Xây dựng" },
  { code: "7580302", name: "Quản lý xây dựng", cluster: "Kỹ thuật & Xây dựng", faculty: "Khoa Xây dựng" },
  { code: "7520301", name: "Kỹ thuật môi trường", cluster: "Kỹ thuật & Xây dựng", faculty: "Viện Khoa học Ứng dụng HUTECH" },
  { code: "7510601", name: "Kỹ thuật công nghiệp", cluster: "Kỹ thuật & Xây dựng", faculty: "Viện Kỹ thuật HUTECH" },

  // 3. Kinh tế - Quản trị - Tài chính - Du lịch (16)
  { code: "7340101", name: "Quản trị kinh doanh", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Quản trị kinh doanh" },
  { code: "7340115", name: "Marketing", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Marketing - Kinh doanh quốc tế" },
  { code: "7340114", name: "Digital Marketing", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Marketing - Kinh doanh quốc tế" },
  { code: "7310101", name: "Kinh doanh quốc tế", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Marketing - Kinh doanh quốc tế" },
  { code: "7310106", name: "Kinh tế quốc tế", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Tài chính - Thương mại" },
  { code: "7310109", name: "Kinh tế số", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Tài chính - Thương mại" },
  { code: "7340201", name: "Tài chính - Ngân hàng", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Tài chính - Thương mại" },
  { code: "7340301", name: "Kế toán", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Tài chính - Thương mại" },
  { code: "7340205", name: "Công nghệ tài chính - Fintech", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Tài chính - Thương mại" },
  { code: "7810103", name: "Quản trị dịch vụ du lịch và lữ hành", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Quản trị Du lịch - Nhà hàng - Khách sạn" },
  { code: "7810201", name: "Quản trị khách sạn", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Quản trị Du lịch - Nhà hàng - Khách sạn" },
  { code: "7810202", name: "Quản trị nhà hàng và dịch vụ ăn uống", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Quản trị Du lịch - Nhà hàng - Khách sạn" },
  { code: "7510606", name: "Logistics và Quản lý chuỗi cung ứng", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Quản trị kinh doanh" },
  { code: "7340404", name: "Quản trị nhân lực", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Quản trị kinh doanh" },
  { code: "7340116", name: "Bất động sản", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Quản trị kinh doanh" },
  { code: "7340122", name: "Thương mại điện tử", cluster: "Kinh tế - Quản trị - Tài chính - Du lịch", faculty: "Khoa Tài chính - Thương mại" },

  // 4. Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật (18)
  { code: "7380101", name: "Luật", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Luật" },
  { code: "7380107", name: "Luật kinh tế", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Luật" },
  { code: "7220201", name: "Ngôn ngữ Anh", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Tiếng Anh" },
  { code: "7220204", name: "Ngôn ngữ Trung Quốc", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Trung Quốc học" },
  { code: "7220209", name: "Ngôn ngữ Nhật", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Nhật Bản học" },
  { code: "7220210", name: "Ngôn ngữ Hàn Quốc", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Hàn Quốc học" },
  { code: "7310206", name: "Quan hệ quốc tế", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Khoa học Xã hội & Nhân văn" },
  { code: "7320108", name: "Quan hệ công chúng", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Truyền thông & Thiết kế" },
  { code: "7310401", name: "Tâm lý học", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Khoa học Xã hội & Nhân văn" },
  { code: "7310606", name: "Đông phương học", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Khoa học Xã hội & Nhân văn" },
  { code: "7310630", name: "Việt Nam học", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Khoa học Xã hội & Nhân văn" },
  { code: "7320106", name: "Công nghệ truyền thông", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Truyền thông & Thiết kế" },
  { code: "7210403", name: "Thiết kế đồ họa", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Kiến trúc - Mỹ thuật" },
  { code: "7210404", name: "Thiết kế thời trang", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Kiến trúc - Mỹ thuật" },
  { code: "7210405", name: "Thiết kế nội thất", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Kiến trúc - Mỹ thuật" },
  { code: "7580101", name: "Kiến trúc", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Kiến trúc - Mỹ thuật" },
  { code: "7210302", name: "Công nghệ điện ảnh truyền hình", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Khoa Truyền thông & Thiết kế" },
  { code: "7210205", name: "Thanh nhạc", cluster: "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", faculty: "Nhạc viện / Nghệ thuật HUTECH" },

  // 5. Sức khỏe - Sinh học - Thực phẩm (8)
  { code: "7720101", name: "Y khoa", cluster: "Sức khỏe - Sinh học - Thực phẩm", faculty: "Khoa Y" },
  { code: "7720201", name: "Dược học", cluster: "Sức khỏe - Sinh học - Thực phẩm", faculty: "Khoa Dược" },
  { code: "7720301", name: "Điều dưỡng", cluster: "Sức khỏe - Sinh học - Thực phẩm", faculty: "Khoa Điều dưỡng - Xét nghiệm" },
  { code: "7720601", name: "Kỹ thuật xét nghiệm y học", cluster: "Sức khỏe - Sinh học - Thực phẩm", faculty: "Khoa Điều dưỡng - Xét nghiệm" },
  { code: "7420201", name: "Công nghệ sinh học", cluster: "Sức khỏe - Sinh học - Thực phẩm", faculty: "Viện Khoa học Ứng dụng HUTECH" },
  { code: "7540101", name: "Công nghệ thực phẩm", cluster: "Sức khỏe - Sinh học - Thực phẩm", faculty: "Viện Khoa học Ứng dụng HUTECH" },
  { code: "7420207", name: "Công nghệ thẩm mỹ", cluster: "Sức khỏe - Sinh học - Thực phẩm", faculty: "Viện Khoa học Ứng dụng HUTECH" },
  { code: "7810301", name: "Quản lý thể dục thể thao", cluster: "Sức khỏe - Sinh học - Thực phẩm", faculty: "Khoa Khoa học Xã hội & Nhân văn" },
];

export const HUTECH_PREFIXES: HutechPrefix[] = [
  { prefix: "CMP", name: "Computing / CNTT ứng dụng", faculty: "Khoa CNTT", description: "Học phần cơ sở & chuyên ngành CNTT, KHDL, MXH" },
  { prefix: "COS", name: "Computer Science", faculty: "Khoa CNTT", description: "Khoa học máy tính, CTDL & Giải thuật, TH" },
  { prefix: "INT", name: "Information Systems & Security", faculty: "Khoa CNTT", description: "An toàn thông tin, An ninh mạng, Hệ thống thông tin" },
  { prefix: "MAT", name: "Toán học & Xác suất thống kê", faculty: "Khoa Khoa học Cơ bản", description: "Giải tích, Đại số tuyến tính, Xác suất thống kê" },
  { prefix: "ENG", name: "Tiếng Anh chuyên ngành", faculty: "Khoa Tiếng Anh", description: "Anh văn giao tiếp quốc tế & chuyên ngành" },
  { prefix: "SKL", name: "Kỹ năng mềm & Đổi mới sáng tạo", faculty: "Trung tâm Kỹ năng", description: "Kỹ năng giao tiếp, làm việc nhóm, khởi nghiệp" },
  { prefix: "BUS", name: "Quản trị kinh doanh", faculty: "Khoa QTKD", description: "Quản trị học, Logistics, Khởi nghiệp" },
  { prefix: "MKT", name: "Marketing & Thương hiệu", faculty: "Khoa Marketing - KDQT", description: "Digital Marketing, Hành vi khách hàng" },
  { prefix: "FIN", name: "Tài chính - Ngân hàng - Fintech", faculty: "Khoa Tài chính - Thương mại", description: "Tài chính doanh nghiệp, Công nghệ tài chính" },
  { prefix: "ACC", name: "Kế toán - Kiểm toán", faculty: "Khoa Tài chính - Thương mại", description: "Nguyên lý kế toán, Kế toán quản trị" },
  { prefix: "LAW", name: "Pháp luật & Luật kinh tế", faculty: "Khoa Luật", description: "Pháp luật đại cương, Luật thương mại" },
  { prefix: "MED", name: "Y học & Điều dưỡng", faculty: "Khoa Y / Điều dưỡng", description: "Giải phẫu, Sinh lý, Điều dưỡng cơ bản" },
  { prefix: "PHA", name: "Dược học", faculty: "Khoa Dược", description: "Hóa dược, Dược lý, Bào chế" },
  { prefix: "ARC", name: "Kiến trúc & Mỹ thuật", faculty: "Khoa Kiến trúc - Mỹ thuật", description: "Đồ án kiến trúc, Thiết kế đồ họa, Nội thất" },
  { prefix: "MEC", name: "Cơ khí & Ô tô", faculty: "Viện Kỹ thuật HUTECH", description: "Cơ kỹ thuật, Công nghệ ô tô, Tự động hóa" },
  { prefix: "ELC", name: "Điện - Điện tử - Viễn thông", faculty: "Viện Kỹ thuật HUTECH", description: "Mạch điện, Vi điều khiển, IoT" },
];

export const HUTECH_SUBJECTS: HutechSubject[] = [
  // 4 Active QT06 Presets
  { code: "CMP6086", name: "Nhập môn ngành Khoa học dữ liệu", credits: 3, prefix: "CMP", major_codes: ["7460108", "7480201"], qt06_supported: true, preset_code: "CMP6086" },
  { code: "CMP1048", name: "Mạng xã hội", credits: 3, prefix: "CMP", major_codes: ["7480201", "7460108"], qt06_supported: true, preset_code: "CMP1048" },
  { code: "COS120", name: "Cấu trúc dữ liệu và giải thuật", credits: 3, prefix: "COS", major_codes: ["7480201", "7460108", "7480107", "7480101"], qt06_supported: true, preset_code: "COS120" },
  { code: "COS321", name: "Thực hành Cấu trúc dữ liệu và giải thuật", credits: 1, prefix: "COS", major_codes: ["7480201", "7460108", "7480107", "7480101"], qt06_supported: true, preset_code: "COS321" },

  // Additional HUTECH Reference Subjects (28 canonical total, matching services/shared/hutech_catalog.py)
  { code: "CMP164", name: "Kỹ thuật lập trình", credits: 3, prefix: "CMP", major_codes: ["7480201", "7460108", "7480107"], qt06_supported: false, preset_code: null },
  { code: "CMP163", name: "Cơ sở lập trình", credits: 3, prefix: "CMP", major_codes: ["7480201", "7480202", "7480208"], qt06_supported: false, preset_code: null },
  { code: "CMP175", name: "Lập trình hướng đối tượng", credits: 3, prefix: "CMP", major_codes: ["7480201", "7480101", "7480107"], qt06_supported: false, preset_code: null },
  { code: "CMP1025", name: "Phát triển ứng dụng trên thiết bị di động", credits: 3, prefix: "CMP", major_codes: ["7480201"], qt06_supported: false, preset_code: null },
  { code: "CMP1074", name: "Phân tích dữ liệu lớn (Big Data)", credits: 3, prefix: "CMP", major_codes: ["7460108", "7480107"], qt06_supported: false, preset_code: null },
  { code: "COS136", name: "Cơ sở dữ liệu", credits: 3, prefix: "COS", major_codes: ["7480201", "7460108", "7480202"], qt06_supported: false, preset_code: null },
  { code: "COS138", name: "Mạng máy tính", credits: 3, prefix: "COS", major_codes: ["7480201", "7480202", "7480208"], qt06_supported: false, preset_code: null },
  { code: "COS141", name: "Hệ điều hành", credits: 3, prefix: "COS", major_codes: ["7480201", "7480101", "7480208"], qt06_supported: false, preset_code: null },
  { code: "INT1408", name: "Học máy (Machine Learning)", credits: 3, prefix: "INT", major_codes: ["7460108", "7480107", "7480101"], qt06_supported: false, preset_code: null },
  { code: "INT1420", name: "An toàn bảo mật hệ thống thông tin", credits: 3, prefix: "INT", major_codes: ["7480202", "7480208"], qt06_supported: false, preset_code: null },
  { code: "MAT104", name: "Đại số tuyến tính", credits: 3, prefix: "MAT", major_codes: ["7480201", "7460108", "7520101"], qt06_supported: false, preset_code: null },
  { code: "MAT107", name: "Xác suất thống kê", credits: 3, prefix: "MAT", major_codes: ["7460108", "7480107", "7340201"], qt06_supported: false, preset_code: null },
  { code: "ENG101", name: "Tiếng Anh 1 (Academic English)", credits: 3, prefix: "ENG", major_codes: ["7480201", "7220201", "7340101"], qt06_supported: false, preset_code: null },
  { code: "SKL101", name: "Kỹ năng làm việc nhóm & Giao tiếp", credits: 2, prefix: "SKL", major_codes: ["7480201", "7340101", "7810103"], qt06_supported: false, preset_code: null },
  { code: "BUS101", name: "Quản trị học đại cương", credits: 3, prefix: "BUS", major_codes: ["7340101", "7310101", "7340404"], qt06_supported: false, preset_code: null },
  { code: "MKT102", name: "Nguyên lý Marketing", credits: 3, prefix: "MKT", major_codes: ["7340115", "7340114", "7340122"], qt06_supported: false, preset_code: null },
  { code: "FIN201", name: "Tài chính doanh nghiệp & Fintech", credits: 3, prefix: "FIN", major_codes: ["7340201", "7340205", "7310109"], qt06_supported: false, preset_code: null },
  { code: "ACC101", name: "Nguyên lý kế toán", credits: 3, prefix: "ACC", major_codes: ["7340301", "7340201"], qt06_supported: false, preset_code: null },
  { code: "LAW101", name: "Pháp luật đại cương", credits: 2, prefix: "LAW", major_codes: ["7380101", "7380107", "7480201"], qt06_supported: false, preset_code: null },
  { code: "MED101", name: "Giải phẫu học cơ bản", credits: 3, prefix: "MED", major_codes: ["7720101", "7720301", "7720601"], qt06_supported: false, preset_code: null },
  { code: "PHA101", name: "Hóa dược đại cương", credits: 3, prefix: "PHA", major_codes: ["7720201"], qt06_supported: false, preset_code: null },
  { code: "ARC101", name: "Cơ sở tạo hình & Thiết kế", credits: 3, prefix: "ARC", major_codes: ["7580101", "7210403", "7210405"], qt06_supported: false, preset_code: null },
  { code: "MEC201", name: "Kết cấu động cơ đốt trong & Ô tô điện", credits: 3, prefix: "MEC", major_codes: ["7510205", "7520141", "7520101"], qt06_supported: false, preset_code: null },
  { code: "ELC201", name: "Vi điều khiển & Hệ thống tự động hóa", credits: 3, prefix: "ELC", major_codes: ["7520201", "7520216", "7520103"], qt06_supported: false, preset_code: null },
];
