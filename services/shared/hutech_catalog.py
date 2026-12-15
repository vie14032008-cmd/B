"""Authoritative HUTECH (DKC) University Catalog: brand metadata, 59 MOET 7-digit majors, 16 course prefixes, and reference subjects."""

from __future__ import annotations

from typing import Any


HUTECH_BRAND: dict[str, Any] = {
    "school_code": "DKC",
    "short_name": "HUTECH",
    "name_vi": "Trường Đại học Công nghệ TP.HCM (HUTECH)",
    "name_en": "Ho Chi Minh City University of Technology",
    "website": "https://www.hutech.edu.vn",
    "colors": {
        "primary_blue": "#0063A7",
        "accent_gold": "#F7B500",
        "accent_red": "#E31E24",
    },
    "campuses": [
        {
            "code": "DBP",
            "name": "Trụ sở Điện Biên Phủ (Saigon Campus)",
            "address": "475A Điện Biên Phủ, P.25, Q. Bình Thạnh, TP.HCM",
        },
        {
            "code": "SHTP-E",
            "name": "Trung tâm Đào tạo Nhân lực Chất lượng cao (Sai Gon Hi-Tech Park - Khu E)",
            "address": "Lô E1, Khu Công nghệ cao, P. Hiệp Phú, TP. Thủ Đức, TP.HCM",
        },
        {
            "code": "TDU",
            "name": "Viện Công nghệ Cao HUTECH (Thu Duc Campus - Khu U)",
            "address": "Phân khu Đào tạo E1, Khu Công nghệ cao, TP. Thủ Đức, TP.HCM",
        },
    ],
}


HUTECH_MAJORS: list[dict[str, str]] = [
    # 1. CNTT & Trí tuệ nhân tạo (7)
    {"code": "7480201", "name": "Công nghệ thông tin", "cluster": "CNTT & Trí tuệ nhân tạo", "faculty": "Khoa Công nghệ Thông tin", "degree": "Đại học"},
    {"code": "7460108", "name": "Khoa học dữ liệu", "cluster": "CNTT & Trí tuệ nhân tạo", "faculty": "Khoa Công nghệ Thông tin", "degree": "Đại học"},
    {"code": "7480202", "name": "An toàn thông tin", "cluster": "CNTT & Trí tuệ nhân tạo", "faculty": "Khoa Công nghệ Thông tin", "degree": "Đại học"},
    {"code": "7480208", "name": "An ninh mạng", "cluster": "CNTT & Trí tuệ nhân tạo", "faculty": "Khoa Công nghệ Thông tin", "degree": "Đại học"},
    {"code": "7480107", "name": "Trí tuệ nhân tạo", "cluster": "CNTT & Trí tuệ nhân tạo", "faculty": "Khoa Công nghệ Thông tin", "degree": "Đại học"},
    {"code": "7480101", "name": "Khoa học máy tính", "cluster": "CNTT & Trí tuệ nhân tạo", "faculty": "Khoa Công nghệ Thông tin", "degree": "Đại học"},
    {"code": "7510209", "name": "Robot và trí tuệ nhân tạo", "cluster": "CNTT & Trí tuệ nhân tạo", "faculty": "Viện Kỹ thuật HUTECH", "degree": "Đại học"},

    # 2. Kỹ thuật & Xây dựng (10)
    {"code": "7510205", "name": "Công nghệ kỹ thuật ô tô", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Viện Kỹ thuật HUTECH", "degree": "Đại học"},
    {"code": "7520141", "name": "Công nghệ ô tô điện", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Viện Kỹ thuật HUTECH", "degree": "Đại học"},
    {"code": "7520101", "name": "Kỹ thuật cơ khí", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Viện Kỹ thuật HUTECH", "degree": "Đại học"},
    {"code": "7520201", "name": "Kỹ thuật điện, điện tử", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Viện Kỹ thuật HUTECH", "degree": "Đại học"},
    {"code": "7520103", "name": "Kỹ thuật cơ điện tử", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Viện Kỹ thuật HUTECH", "degree": "Đại học"},
    {"code": "7520216", "name": "Kỹ thuật điều khiển và tự động hóa", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Viện Kỹ thuật HUTECH", "degree": "Đại học"},
    {"code": "7580201", "name": "Kỹ thuật xây dựng", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Khoa Xây dựng", "degree": "Đại học"},
    {"code": "7580302", "name": "Quản lý xây dựng", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Khoa Xây dựng", "degree": "Đại học"},
    {"code": "7520301", "name": "Kỹ thuật môi trường", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Viện Khoa học Ứng dụng HUTECH", "degree": "Đại học"},
    {"code": "7510601", "name": "Kỹ thuật công nghiệp", "cluster": "Kỹ thuật & Xây dựng", "faculty": "Viện Kỹ thuật HUTECH", "degree": "Đại học"},

    # 3. Kinh tế - Quản trị - Tài chính - Du lịch (16)
    {"code": "7340101", "name": "Quản trị kinh doanh", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Quản trị Kinh doanh", "degree": "Đại học"},
    {"code": "7340115", "name": "Marketing", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Marketing - Kinh doanh quốc tế", "degree": "Đại học"},
    {"code": "7340114", "name": "Digital Marketing", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Marketing - Kinh doanh quốc tế", "degree": "Đại học"},
    {"code": "7310101", "name": "Kinh doanh quốc tế", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Marketing - Kinh doanh quốc tế", "degree": "Đại học"},
    {"code": "7310106", "name": "Kinh tế quốc tế", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Tài chính - Thương mại", "degree": "Đại học"},
    {"code": "7310109", "name": "Kinh tế số", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Tài chính - Thương mại", "degree": "Đại học"},
    {"code": "7340201", "name": "Tài chính - Ngân hàng", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Tài chính - Thương mại", "degree": "Đại học"},
    {"code": "7340301", "name": "Kế toán", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Tài chính - Thương mại", "degree": "Đại học"},
    {"code": "7340205", "name": "Công nghệ tài chính - Fintech", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Tài chính - Thương mại", "degree": "Đại học"},
    {"code": "7810103", "name": "Quản trị dịch vụ du lịch và lữ hành", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Quản trị Du lịch - Nhà hàng - Khách sạn", "degree": "Đại học"},
    {"code": "7810201", "name": "Quản trị khách sạn", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Quản trị Du lịch - Nhà hàng - Khách sạn", "degree": "Đại học"},
    {"code": "7810202", "name": "Quản trị nhà hàng và dịch vụ ăn uống", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Quản trị Du lịch - Nhà hàng - Khách sạn", "degree": "Đại học"},
    {"code": "7510606", "name": "Logistics và Quản lý chuỗi cung ứng", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Quản trị Kinh doanh", "degree": "Đại học"},
    {"code": "7340404", "name": "Quản trị nhân lực", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Quản trị Kinh doanh", "degree": "Đại học"},
    {"code": "7340116", "name": "Bất động sản", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Quản trị Kinh doanh", "degree": "Đại học"},
    {"code": "7340122", "name": "Thương mại điện tử", "cluster": "Kinh tế - Quản trị - Tài chính - Du lịch", "faculty": "Khoa Tài chính - Thương mại", "degree": "Đại học"},

    # 4. Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật (18)
    {"code": "7380101", "name": "Luật", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Luật", "degree": "Đại học"},
    {"code": "7380107", "name": "Luật kinh tế", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Luật", "degree": "Đại học"},
    {"code": "7220201", "name": "Ngôn ngữ Anh", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Tiếng Anh", "degree": "Đại học"},
    {"code": "7220204", "name": "Ngôn ngữ Trung Quốc", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Trung Quốc học", "degree": "Đại học"},
    {"code": "7220209", "name": "Ngôn ngữ Nhật", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Nhật Bản học", "degree": "Đại học"},
    {"code": "7220210", "name": "Ngôn ngữ Hàn Quốc", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Hàn Quốc học", "degree": "Đại học"},
    {"code": "7310206", "name": "Quan hệ quốc tế", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Khoa học Xã hội & Nhân văn", "degree": "Đại học"},
    {"code": "7320108", "name": "Quan hệ công chúng", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Truyền thông & Thiết kế", "degree": "Đại học"},
    {"code": "7310401", "name": "Tâm lý học", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Khoa học Xã hội & Nhân văn", "degree": "Đại học"},
    {"code": "7310606", "name": "Đông phương học", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Khoa học Xã hội & Nhân văn", "degree": "Đại học"},
    {"code": "7310630", "name": "Việt Nam học", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Khoa học Xã hội & Nhân văn", "degree": "Đại học"},
    {"code": "7320106", "name": "Công nghệ truyền thông", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Truyền thông & Thiết kế", "degree": "Đại học"},
    {"code": "7210403", "name": "Thiết kế đồ họa", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Kiến trúc - Mỹ thuật", "degree": "Đại học"},
    {"code": "7210404", "name": "Thiết kế thời trang", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Kiến trúc - Mỹ thuật", "degree": "Đại học"},
    {"code": "7210405", "name": "Thiết kế nội thất", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Kiến trúc - Mỹ thuật", "degree": "Đại học"},
    {"code": "7580101", "name": "Kiến trúc", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Kiến trúc - Mỹ thuật", "degree": "Đại học"},
    {"code": "7210302", "name": "Công nghệ điện ảnh truyền hình", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Khoa Truyền thông & Thiết kế", "degree": "Đại học"},
    {"code": "7210205", "name": "Thanh nhạc", "cluster": "Luật - Ngoại ngữ - KHXH - Truyền thông - Kiến trúc Mỹ thuật", "faculty": "Viện Âm nhạc & Nghệ thuật", "degree": "Đại học"},

    # 5. Sức khỏe - Sinh học - Thực phẩm (8)
    {"code": "7720101", "name": "Y khoa", "cluster": "Sức khỏe - Sinh học - Thực phẩm", "faculty": "Khoa Y", "degree": "Đại học"},
    {"code": "7720201", "name": "Dược học", "cluster": "Sức khỏe - Sinh học - Thực phẩm", "faculty": "Khoa Dược", "degree": "Đại học"},
    {"code": "7720301", "name": "Điều dưỡng", "cluster": "Sức khỏe - Sinh học - Thực phẩm", "faculty": "Khoa Điều dưỡng - Xét nghiệm", "degree": "Đại học"},
    {"code": "7720601", "name": "Kỹ thuật xét nghiệm y học", "cluster": "Sức khỏe - Sinh học - Thực phẩm", "faculty": "Khoa Điều dưỡng - Xét nghiệm", "degree": "Đại học"},
    {"code": "7420201", "name": "Công nghệ sinh học", "cluster": "Sức khỏe - Sinh học - Thực phẩm", "faculty": "Viện Khoa học Ứng dụng HUTECH", "degree": "Đại học"},
    {"code": "7540101", "name": "Công nghệ thực phẩm", "cluster": "Sức khỏe - Sinh học - Thực phẩm", "faculty": "Viện Khoa học Ứng dụng HUTECH", "degree": "Đại học"},
    {"code": "7420207", "name": "Công nghệ thẩm mỹ", "cluster": "Sức khỏe - Sinh học - Thực phẩm", "faculty": "Viện Khoa học Ứng dụng HUTECH", "degree": "Đại học"},
    {"code": "7810301", "name": "Quản lý thể dục thể thao", "cluster": "Sức khỏe - Sinh học - Thực phẩm", "faculty": "Trung tâm Văn hóa - Nghệ thuật - Thể thao", "degree": "Đại học"},
]


HUTECH_COURSE_PREFIXES: list[dict[str, str]] = [
    {"prefix": "CMP", "name": "Computing / CNTT ứng dụng", "faculty": "Khoa Công nghệ Thông tin"},
    {"prefix": "COS", "name": "Computer Science / Khoa học máy tính", "faculty": "Khoa Công nghệ Thông tin"},
    {"prefix": "INT", "name": "Information Technology / Hệ thống thông tin & AI", "faculty": "Khoa Công nghệ Thông tin"},
    {"prefix": "MAT", "name": "Toán học & Xác suất thống kê", "faculty": "Viện Khoa học Ứng dụng / Bộ môn Toán"},
    {"prefix": "ENG", "name": "Tiếng Anh & Ngoại ngữ chuyên ngành", "faculty": "Khoa Tiếng Anh"},
    {"prefix": "SKL", "name": "Kỹ năng mềm & Nghề nghiệp", "faculty": "Trung tâm Kỹ năng mềm"},
    {"prefix": "BUS", "name": "Quản trị kinh doanh", "faculty": "Khoa Quản trị Kinh doanh"},
    {"prefix": "MKT", "name": "Marketing & Thương mại", "faculty": "Khoa Marketing - Kinh doanh quốc tế"},
    {"prefix": "FIN", "name": "Tài chính - Ngân hàng - Fintech", "faculty": "Khoa Tài chính - Thương mại"},
    {"prefix": "ACC", "name": "Kế toán - Kiểm toán", "faculty": "Khoa Tài chính - Thương mại"},
    {"prefix": "LAW", "name": "Luật & Pháp chế", "faculty": "Khoa Luật"},
    {"prefix": "MED", "name": "Y khoa & Điều dưỡng", "faculty": "Khoa Y / Khoa Điều dưỡng"},
    {"prefix": "PHA", "name": "Dược học", "faculty": "Khoa Dược"},
    {"prefix": "ARC", "name": "Kiến trúc - Mỹ thuật", "faculty": "Khoa Kiến trúc - Mỹ thuật"},
    {"prefix": "MEC", "name": "Cơ khí - Ô tô - Cơ điện tử", "faculty": "Viện Kỹ thuật HUTECH"},
    {"prefix": "ELC", "name": "Điện - Điện tử - Tự động hóa", "faculty": "Viện Kỹ thuật HUTECH"},
]


HUTECH_SUBJECTS: list[dict[str, Any]] = [
    # 4 active QT06 courses
    {"code": "CMP6086", "name": "Nhập môn ngành Khoa học dữ liệu", "credits": 3, "prefix": "CMP", "major_codes": ["7460108", "7480201"], "qt06_supported": True, "preset_code": "CMP6086"},
    {"code": "CMP1048", "name": "Mạng xã hội", "credits": 3, "prefix": "CMP", "major_codes": ["7480201", "7460108"], "qt06_supported": True, "preset_code": "CMP1048"},
    {"code": "COS120", "name": "Cấu trúc dữ liệu và giải thuật", "credits": 3, "prefix": "COS", "major_codes": ["7480201", "7460108", "7480107", "7480101"], "qt06_supported": True, "preset_code": "COS120"},
    {"code": "COS321", "name": "Thực hành Cấu trúc dữ liệu và giải thuật", "credits": 1, "prefix": "COS", "major_codes": ["7480201", "7460108", "7480107", "7480101"], "qt06_supported": True, "preset_code": "COS321"},
    # Additional HUTECH reference subjects (>= 24 total)
    {"code": "CMP164", "name": "Kỹ thuật lập trình", "credits": 3, "prefix": "CMP", "major_codes": ["7480201", "7460108", "7480107"], "qt06_supported": False, "preset_code": None},
    {"code": "CMP163", "name": "Cơ sở lập trình", "credits": 3, "prefix": "CMP", "major_codes": ["7480201", "7480202", "7480208"], "qt06_supported": False, "preset_code": None},
    {"code": "CMP175", "name": "Lập trình hướng đối tượng", "credits": 3, "prefix": "CMP", "major_codes": ["7480201", "7480101", "7480107"], "qt06_supported": False, "preset_code": None},
    {"code": "CMP1025", "name": "Phát triển ứng dụng trên thiết bị di động", "credits": 3, "prefix": "CMP", "major_codes": ["7480201"], "qt06_supported": False, "preset_code": None},
    {"code": "CMP1074", "name": "Phân tích dữ liệu lớn (Big Data)", "credits": 3, "prefix": "CMP", "major_codes": ["7460108", "7480107"], "qt06_supported": False, "preset_code": None},
    {"code": "COS136", "name": "Cơ sở dữ liệu", "credits": 3, "prefix": "COS", "major_codes": ["7480201", "7460108", "7480202"], "qt06_supported": False, "preset_code": None},
    {"code": "COS138", "name": "Mạng máy tính", "credits": 3, "prefix": "COS", "major_codes": ["7480201", "7480202", "7480208"], "qt06_supported": False, "preset_code": None},
    {"code": "COS141", "name": "Hệ điều hành", "credits": 3, "prefix": "COS", "major_codes": ["7480201", "7480101", "7480208"], "qt06_supported": False, "preset_code": None},
    {"code": "INT1408", "name": "Học máy (Machine Learning)", "credits": 3, "prefix": "INT", "major_codes": ["7460108", "7480107", "7480101"], "qt06_supported": False, "preset_code": None},
    {"code": "INT1420", "name": "An toàn bảo mật hệ thống thông tin", "credits": 3, "prefix": "INT", "major_codes": ["7480202", "7480208"], "qt06_supported": False, "preset_code": None},
    {"code": "MAT104", "name": "Đại số tuyến tính", "credits": 3, "prefix": "MAT", "major_codes": ["7480201", "7460108", "7520101"], "qt06_supported": False, "preset_code": None},
    {"code": "MAT107", "name": "Xác suất thống kê", "credits": 3, "prefix": "MAT", "major_codes": ["7460108", "7480107", "7340201"], "qt06_supported": False, "preset_code": None},
    {"code": "ENG101", "name": "Tiếng Anh 1 (Academic English)", "credits": 3, "prefix": "ENG", "major_codes": ["7480201", "7220201", "7340101"], "qt06_supported": False, "preset_code": None},
    {"code": "SKL101", "name": "Kỹ năng làm việc nhóm & Giao tiếp", "credits": 2, "prefix": "SKL", "major_codes": ["7480201", "7340101", "7810103"], "qt06_supported": False, "preset_code": None},
    {"code": "BUS101", "name": "Quản trị học đại cương", "credits": 3, "prefix": "BUS", "major_codes": ["7340101", "7310101", "7340404"], "qt06_supported": False, "preset_code": None},
    {"code": "MKT102", "name": "Nguyên lý Marketing", "credits": 3, "prefix": "MKT", "major_codes": ["7340115", "7340114", "7340122"], "qt06_supported": False, "preset_code": None},
    {"code": "FIN201", "name": "Tài chính doanh nghiệp & Fintech", "credits": 3, "prefix": "FIN", "major_codes": ["7340201", "7340205", "7310109"], "qt06_supported": False, "preset_code": None},
    {"code": "ACC101", "name": "Nguyên lý kế toán", "credits": 3, "prefix": "ACC", "major_codes": ["7340301", "7340201"], "qt06_supported": False, "preset_code": None},
    {"code": "LAW101", "name": "Pháp luật đại cương", "credits": 2, "prefix": "LAW", "major_codes": ["7380101", "7380107", "7480201"], "qt06_supported": False, "preset_code": None},
    {"code": "MED101", "name": "Giải phẫu học cơ bản", "credits": 3, "prefix": "MED", "major_codes": ["7720101", "7720301", "7720601"], "qt06_supported": False, "preset_code": None},
    {"code": "PHA101", "name": "Hóa dược đại cương", "credits": 3, "prefix": "PHA", "major_codes": ["7720201"], "qt06_supported": False, "preset_code": None},
    {"code": "ARC101", "name": "Cơ sở tạo hình & Thiết kế", "credits": 3, "prefix": "ARC", "major_codes": ["7580101", "7210403", "7210405"], "qt06_supported": False, "preset_code": None},
    {"code": "MEC201", "name": "Kết cấu động cơ đốt trong & Ô tô điện", "credits": 3, "prefix": "MEC", "major_codes": ["7510205", "7520141", "7520101"], "qt06_supported": False, "preset_code": None},
    {"code": "ELC201", "name": "Vi điều khiển & Hệ thống tự động hóa", "credits": 3, "prefix": "ELC", "major_codes": ["7520201", "7520216", "7520103"], "qt06_supported": False, "preset_code": None},
]


def get_catalog_summary() -> dict[str, Any]:
    clusters: dict[str, int] = {}
    faculties: set[str] = set()
    for m in HUTECH_MAJORS:
        clusters[m["cluster"]] = clusters.get(m["cluster"], 0) + 1
        faculties.add(m["faculty"])
    return {
        **HUTECH_BRAND,
        "total_majors": len(HUTECH_MAJORS),
        "total_clusters": len(clusters),
        "total_faculties": len(faculties),
        "total_prefixes": len(HUTECH_COURSE_PREFIXES),
        "total_subjects": len(HUTECH_SUBJECTS),
        "qt06_supported_subjects": sum(1 for s in HUTECH_SUBJECTS if s["qt06_supported"]),
        "clusters": [{"name": k, "count": v} for k, v in clusters.items()],
        "prefixes": HUTECH_COURSE_PREFIXES,
    }


def search_majors(q: str = "", cluster: str = "", faculty: str = "") -> list[dict[str, str]]:
    q_low = (q or "").strip().lower()
    cl_low = (cluster or "").strip().lower()
    fac_low = (faculty or "").strip().lower()
    results = []
    for m in HUTECH_MAJORS:
        if cl_low and cl_low not in m["cluster"].lower():
            continue
        if fac_low and fac_low not in m["faculty"].lower():
            continue
        if q_low and (
            q_low not in m["code"].lower()
            and q_low not in m["name"].lower()
            and q_low not in m["faculty"].lower()
            and q_low not in m["cluster"].lower()
        ):
            continue
        results.append(m)
    return results


def search_subjects(q: str = "", prefix: str = "", major_code: str = "") -> list[dict[str, Any]]:
    q_low = (q or "").strip().lower()
    px_up = (prefix or "").strip().upper()
    mj = (major_code or "").strip()
    results = []
    for s in HUTECH_SUBJECTS:
        if px_up and s["prefix"].upper() != px_up:
            continue
        if mj and mj not in s["major_codes"]:
            continue
        if q_low and (
            q_low not in s["code"].lower()
            and q_low not in s["name"].lower()
            and q_low not in s["prefix"].lower()
        ):
            continue
        results.append(s)
    return results
