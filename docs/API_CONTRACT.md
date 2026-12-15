# Đặc tả Hợp đồng API (QT06 API Gateway Contract v1)

> **Base URL mặc định**: `http://127.0.0.1:8000` (Android Emulator: `http://10.0.2.2:8000`)  
> **Định dạng dữ liệu**: `application/json; charset=utf-8` (hỗ trợ nén `Accept-Encoding: gzip` qua `GZipMiddleware`)  
> **Schemas tham chiếu**: `services/shared/schemas.py` (Pydantic v2)

---

## 1. Quy ước Chung, Headers & Bảo mật

### 1.1. Headers chuẩn
- **Request Headers**:
  - `Authorization: Bearer <access_token>` — Bắt buộc cho mọi endpoint nghiệp vụ (`/api/v1/batches*`, `/api/v1/agent/ask`).
  - `Accept-Encoding: gzip` — Khuyến nghị cho Mobile/Web để nén payload.
  - `If-None-Match: "<etag>"` — Tùy chọn trên `GET /api/v1/batches/{id}` để nhận `304 Not Modified` khi dữ liệu không đổi.
- **Response Headers**:
  - `X-Process-Time-Ms: <float>` — Thời gian xử lý thực tế ở server (ms), hiển thị trên Web & Mobile Telemetry HUD.
  - `ETag: "<hash>"` — Sinh trên `GET /api/v1/batches/{id}` phục vụ cơ chế cache Stale-While-Revalidate.

### 1.2. Phân quyền Đa cấp (`NFR01` — 4-Tier Institutional Isolation) & 7 Tài khoản Seeded

| Username | Password | Vai trò (`role`) | Khoa (`faculty_code`) | Bộ môn (`department_code`) | Học phần được phép (`allowed_courses`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `gv_cmp6086` | `demo1234` | `lecturer` | `CNTT` | `BM_KHDL` | `["CMP6086"]` |
| `gv_cmp1048` | `demo1234` | `lecturer` | `CNTT` | `BM_KHDL` | `["CMP1048"]` |
| `gv_cos120` | `demo1234` | `lecturer` | `CNTT` | `BM_KHMT` | `["COS120", "COS120_CHECKLIST", "COS321"]` |
| `tbm_khdl` | `demo1234` | `dept_head` | `CNTT` | `BM_KHDL` | `["CMP6086", "CMP1048"]` |
| `tbm_khmt` | `demo1234` | `dept_head` | `CNTT` | `BM_KHMT` | `["COS120", "COS120_CHECKLIST", "COS321"]` |
| `khoa_cntt` | `demo1234` | `faculty_admin` | `CNTT` | `ALL` | `["CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"]` |
| `admin` | `admin1234` | `admin` | `HUTECH` | `ALL` | `["CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"]` |

> **Quy tắc Cô lập Dữ liệu (`assert_batch_access`)**:
> - `lecturer`: Chỉ đọc/đối soát/chốt/xuất được các batch có `owner_username == user.username` (GV A tuyệt đối không xem được lịch sử của GV B) và chỉ nạp các môn trong `allowed_courses` (hoặc học phần mới tải lên theo chế độ Zero-Template).
> - `dept_head`: Xem & kiểm toán tất cả các batch có `department_code == user.department_code`.
> - `faculty_admin`: Xem & tổng hợp tất cả các batch có `faculty_code == user.faculty_code`.
> - `admin` / `qa_admin`: Xem & kiểm định toàn bộ batch toàn trường (`DKC`). Vi phạm trả **`403 Forbidden`**.

### 1.3. Mã lỗi HTTP chuẩn

| HTTP Status | Ý nghĩa |
| :--- | :--- |
| `200 OK` | Thành công. |
| `304 Not Modified` | `If-None-Match` khớp `ETag` hiện tại (body rỗng `0 byte`). |
| `400 Bad Request` | Dữ liệu đầu vào không hợp lệ (file không phải `.xlsx`/`.zip`, sai `kind` export, hoặc còn lỗi/chênh lệch mở khi `finalize`). |
| `401 Unauthorized` | Thiếu token, token hết hạn hoặc sai thông tin đăng nhập. |
| `403 Forbidden` | Vi phạm quyền sở hữu lớp/học phần (`NFR01`). |
| `404 Not Found` | Không tìm thấy `course_code`, `batch_id` hoặc `student_id`. |
| `422 Unprocessable Entity` | Lỗi validate schema Pydantic (ví dụ `reason` rỗng khi gọi `/reconcile`). |

---

## 2. Chi tiết Các Endpoint

### 2.1. `GET /health`
Kiểm tra trạng thái Gateway, chế độ vận hành (`embedded` / `distributed`) và kết nối SQLite.

- **Auth**: Không yêu cầu.
- **Response `200 OK`**:
```json
{
  "status": "ok",
  "service": "api-gateway",
  "mode": "embedded",
  "courses_loaded": 4
}
```

---

### 2.2. `POST /api/v1/auth/login`
Đăng nhập lấy JWT Bearer token.

- **Auth**: Không yêu cầu.
- **Request Body (`LoginRequest`)**:
```json
{
  "username": "gv_cmp6086",
  "password": "demo1234"
}
```
- **Response `200 OK` (`LoginResponse`)**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "username": "gv_cmp6086",
    "full_name": "GV. Bùi Danh Hường (CMP6086)",
    "email": "gv_cmp6086@hutech.edu.vn",
    "role": "lecturer",
    "faculty_code": "CNTT",
    "faculty_name": "Khoa Công nghệ Thông tin",
    "department_code": "BM_KHDL",
    "department_name": "Bộ môn Khoa học dữ liệu & AI",
    "allowed_courses": ["CMP6086"]
  }
}
```
- **Errors**: `401 Unauthorized` khi sai `username` hoặc `password`.

#### 2.2.1. `POST /api/v1/auth/register`
Tự đăng ký tài khoản Giảng viên / Trưởng Bộ môn / Ban Chủ nhiệm Khoa (lưu bền vững vào SQLite `users` với mật khẩu băm PBKDF2-HMAC-SHA256 kèm salt) và trả về ngay `LoginResponse` kèm JWT token.

- **Auth**: Không yêu cầu.
- **Request Body (`RegisterRequest`)**:
```json
{
  "username": "gv_nguyenvana",
  "password": "Secret123",
  "full_name": "ThS. Nguyễn Văn A",
  "email": "nguyenvana@hutech.edu.vn",
  "role": "lecturer",
  "faculty_code": "CNTT",
  "department_code": "BM_KHDL"
}
```
- **Validation**: `username` >= 3 ký tự (`[a-zA-Z0-9_]`), `password` >= 6 ký tự, `role` thuộc `["lecturer", "dept_head", "faculty_admin"]`.
- **Response `200 OK`**: `LoginResponse` (tương tự `/api/v1/auth/login`).
- **Errors**: `409 Conflict` / `400 Bad Request` nếu `username` đã tồn tại.

#### 2.2.2. `GET /api/v1/auth/org-units`
Trả về cây cơ cấu Khoa/Viện và Bộ môn (`HUTECH_ORG_UNITS`) phục vụ form Đăng ký tài khoản trên Web & Mobile.

- **Auth**: Không yêu cầu.
- **Response `200 OK`**: Danh sách các Khoa (`CNTT`, `KTQT`, `KTXD`, `LUAT`) và Bộ môn trực thuộc (`BM_KHDL`, `BM_KHMT`, `BM_CNPM`, `BM_ATTT`, `BM_QTKD`, `BM_TCNH`, `BM_OTO`, `BM_DDT`, `BM_LUAT`).

---

### 2.3. `GET /api/v1/courses` & `POST/PUT /api/v1/courses` & `POST /api/v1/courses/infer`
- **`GET /api/v1/courses`**: Trả về danh sách cấu hình chuẩn đầu ra (`CoursePreset`) gồm cả 4 học phần built-in (`CMP6086`, `CMP1048`, `COS120`, `COS321`) và mọi học phần tùy chỉnh đã lưu động trong SQLite (`course_meta`).
- **`POST /api/v1/courses` & `PUT /api/v1/courses/{course_code}`**: Tạo mới hoặc cập nhật quy tắc học phần động (`CoursePreset`: tỷ trọng `qt_weight/ck_weight`, `rounding_mode`, `criteria`, `clos`, `plo_mappings`). RBAC kiểm tra quyền sở hữu môn (`admin` hoặc chủ sở hữu môn tùy chỉnh).
- **`POST /api/v1/courses/infer`**: **Universal Zero-Template Schema Auto-Discovery** — Nhận tệp `.xlsx` hoặc `.zip` bất kỳ (`file`, tùy chọn `course_code`, `class_code`), tự động suy luận vai trò sheet (`QT`/`CK`/`COMBINED`), cột điểm, trọng số `%` từ tiêu đề hoặc công thức Excel, chế độ `weighted_10`/`additive`, `CLO1..CLOn`, thông tin từ PDF/DOCX và cảnh báo `FORMULA_ANOMALY`; trả về `CourseInferResponse`.

- **Auth**: `GET /api/v1/courses` tùy chọn; `POST`/`PUT` và `POST /infer` bắt buộc `Bearer`.
- **Response `200 OK` (`GET /api/v1/courses`)**: Mảng `list[CoursePreset]`:
```json
[
  {
    "code": "CMP6086",
    "name": "Nhập môn ngành Khoa học dữ liệu",
    "english_name": "Introduction to Data Science",
    "credits": "3",
    "total_hours": "45",
    "version": "2026.1",
    "qt_weight": 0.5,
    "ck_weight": 0.5,
    "has_ck": true,
    "rounding_mode": "mround_0.5",
    "individual_threshold": 0.6,
    "class_threshold": 0.7,
    "criteria": [
      {
        "key": "AT",
        "label": "Chuyên cần",
        "component": "QT",
        "weight_hp": 0.2,
        "weight_in_component": 0.4,
        "max_raw": 10.0,
        "scoring_mode": "weighted_10",
        "clo_splits": {"CLO4": 0.2},
        "clo_rational_splits": {}
      }
    ],
    "clos": [
      {
        "code": "CLO1",
        "weight": 0.1,
        "max_point": 1.0,
        "description": "Nhận biết được tổng quan về ngành học...",
        "plo": "PLO6",
        "pi": "PI6.1"
      }
    ],
    "plo_mappings": [],
    "notes": []
  }
]
```

---

### 2.4. `GET /api/v1/batches`
Liệt kê danh sách các lần nạp & tính điểm (`ImportBatch`) theo **phạm vi cô lập 4 tầng** của người dùng hiện tại:
- `lecturer`: Chỉ trả các batch có `owner_username == user.username`.
- `dept_head`: Trả các batch có `department_code == user.department_code`.
- `faculty_admin`: Trả các batch có `faculty_code == user.faculty_code`.
- `admin` / `qa_admin`: Trả toàn bộ batch.

- **Auth**: Bắt buộc (`Bearer`).
- **Response `200 OK`**: Mảng `list[BatchListItemDTO]`:
```json
[
  {
    "id": 1,
    "course_code": "CMP6086",
    "course_name": "Nhập môn ngành Khoa học dữ liệu",
    "class_code": "26DKHA1",
    "group_code": "01",
    "academic_year": "2026-2027",
    "semester": "1A",
    "lecturer_name": "Bùi Danh Hường",
    "owner_username": "gv_cmp6086",
    "status": "reconciling",
    "source_filename": "Input_CMP6086.zip",
    "student_count": 10,
    "discrepancy_count": 4,
    "anomaly_count": 0,
    "created_at": "2026-12-13T09:00:00Z",
    "updated_at": "2026-12-13T09:00:00Z"
  }
]
```

---

### 2.5. `POST /api/v1/batches/upload`
Tải lên tệp điểm `.xlsx` hoặc gói `.zip` (`Input_*.zip`), chạy `ingestion-service` (trích xuất + phát hiện `FORMULA_ANOMALY`) và `clo-engine-service` (tính `Decimal` CLO/QT/CK/HP/xếp loại), lưu vào SQLite và phát sự kiện SSE.

- **Auth**: Bắt buộc (`Bearer`) + kiểm tra `course_code` thuộc `allowed_courses`.
- **Content-Type**: `multipart/form-data`
- **Form Fields**:
  - `file`: Binary `.xlsx` hoặc `.zip` (bắt buộc).
  - `course_code`: Mã học phần built-in, mã tùy chỉnh, hoặc `"AUTO"` / bỏ trống để kích hoạt tự nhận diện **Zero-Template** (tùy chọn).
  - `class_code`: Chuỗi mã lớp (tùy chọn, ví dụ `"26DKHA1"`, `"25DTHB3"`, `"25DTHD1"`).
  - `custom_preset_json`: Chuỗi JSON `CoursePreset` tùy chỉnh từ Wizard (tùy chọn — tự động lưu vào DB và áp dụng tính CLO).
  - `group_code`: Nhóm (mặc định `"01"`).
  - `academic_year`: Năm học (mặc định `"2026-2027"`).
  - `semester`: Học kỳ (mặc định `"1A"`).
  - `lecturer_name`: Tên giảng viên (tùy chọn, tự trích từ file nếu bỏ trống).
- **Response `200 OK`**: `BatchDetailDTO` (xem mục 2.7).
- **Errors**: `400` nếu sai định dạng file; `403` nếu không có quyền môn học; `404` nếu `course_code` không tồn tại.

---

### 2.6. `POST /api/v1/batches/demo/{course_code}`
Kích hoạt 1-click nạp và tính toán trực tiếp trên bộ dữ liệu thực tế trong `D:\1.Cong_Viec\thi\Gotalent\data_GV` (hoặc fixture tương ứng).

- **Auth**: Bắt buộc (`Bearer`) + kiểm tra quyền `course_code`.
- **Path Param**: `course_code` ∈ `{CMP6086, CMP1048, COS120, COS321}`.
- **Response `200 OK`**: `BatchDetailDTO`:
  - `CMP6086`: 10 SV từ `Input_CMP6086` / `CMP6086_BM_QT06_TinhCLO`.
  - `CMP1048`: 29 SV từ `CMP1048_Tinh diem CLO` (gồm 1 SV vắng `'V'`: `2386400030`).
  - `COS120`: 51 SV từ `Input_COS120_Cau truc du lieu & Giai thuat.zip` (kèm cảnh báo header `Điểm thi CK` & `Khung de thi 2026.txt`).
  - `COS321`: 25 SV từ `Input_COS321_TH cau truc du lieu & Giai thuat.zip` (gồm 4 SV `'V'` và `FORMULA_ANOMALY` tại `Mẫu_bảng_điểm!L10`).

---

### 2.7. `GET /api/v1/batches/{id}`
Lấy chi tiết hồ sơ batch, danh sách sinh viên, chênh lệch, bất thường công thức và lịch sử quyết định đối soát.

- **Auth**: Bắt buộc (`Bearer`) + kiểm tra quyền sở hữu/môn (`NFR01`).
- **Query Parameters**:
  - `filter`: `"all"` (mặc định) | `"discrepancy"` (chỉ trả sinh viên có `has_discrepancy = true`).
  - `view`: `"full"` (mặc định) | `"mobile"` (chế độ BFF Compact DTO: lược bớt `extracted_documents` thô và metadata dài để tối ưu cho Mobile).
- **Headers**: Hỗ trợ `If-None-Match` → trả `304 Not Modified` nếu khớp `ETag`.
- **Response `200 OK` (`BatchDetailDTO`)**:
```json
{
  "id": 4,
  "course_code": "COS321",
  "course_name": "Thực hành cấu trúc dữ liệu và giải thuật",
  "class_code": "25DTHD1",
  "group_code": "12",
  "academic_year": "2026-2027",
  "semester": "1A",
  "lecturer_name": "Giảng viên Khoa CNTT",
  "owner_username": "gv_cos120",
  "status": "reconciling",
  "source_filename": "(2026) COS321-TH CTDL&GT_25DTHD1.xlsx",
  "student_count": 25,
  "discrepancy_count": 12,
  "anomaly_count": 1,
  "created_at": "2026-12-13T09:10:00Z",
  "updated_at": "2026-12-13T09:10:00Z",
  "errors": [],
  "warnings": ["Dòng 9 (Mẫu_bảng_điểm!M9): Sinh viên 1911061715 vắng (V)."],
  "anomalies": [
    {
      "code": "FORMULA_ANOMALY",
      "severity": "critical",
      "sheet": "Mẫu_bảng_điểm",
      "cell": "L10",
      "message": "Công thức L10 tráo trọng số Buổi 4 (I10) và Buổi 5 (J10) so với tiêu đề I8 (10%), J8 (15%).",
      "formula": "=F10*0.1+G10*0.1+H10*0.15+J10*0.1+I10*0.15+K10*0.1",
      "expected_formula": "=F10*0.1+G10*0.1+H10*0.15+I10*0.1+J10*0.15+K10*0.1",
      "details": {"affected_rows": 21}
    }
  ],
  "extracted_documents": [],
  "summary": {
    "total_students": 25,
    "absent_count": 4,
    "discrepancy_count": 12,
    "average_score": 7.6,
    "grade_distribution": {"A": 8, "B+": 5, "B": 4, "C+": 2, "C": 2, "D+": 0, "D": 0, "F+": 0, "F": 4},
    "clos": {
      "CLO1": {"clo_code": "CLO1", "max_point": 3.5, "threshold_point": 2.1, "passed": 21, "sample_size": 25, "rate": 0.84, "rate_pct": 84.0, "conclusion": "Đạt"}
    }
  },
  "students": [
    {
      "row_no": 2,
      "student_id": "25800600054",
      "last_name": "Nguyễn Huỳnh Gia",
      "first_name": "Bảo",
      "full_name": "Nguyễn Huỳnh Gia Bảo",
      "class_name": "25DTHD1",
      "raw_scores": {"AT": 10.0, "TH1": 10.0, "TH2": 10.0, "TH3": 10.0, "TH4": 10.0, "TH5": 10.0, "TH6": 10.0},
      "source_cells": {"AT": "Mẫu_bảng_điểm!E10", "TH1": "Mẫu_bảng_điểm!F10"},
      "absent_fields": [],
      "is_absent": false,
      "excel_qt": 10.0,
      "excel_ck": null,
      "excel_total": 10.0,
      "calc_qt_raw": 10.0,
      "calc_qt": 10.0,
      "calc_ck_raw": null,
      "calc_ck": null,
      "calc_total": 10.0,
      "calc_total_mround": 10.0,
      "letter_grade": "A",
      "clo_scores": {"CLO1": 3.5, "CLO2": 3.5, "CLO3": 3.0},
      "clo_passed": {"CLO1": true, "CLO2": true, "CLO3": true},
      "has_discrepancy": false,
      "discrepancy_fields": [],
      "reconciled_values": {}
    }
  ],
  "decisions": []
}
```

---

### 2.8. `POST /api/v1/batches/{id}/students/{sid}/reconcile`
Lưu quyết định đối soát cho 1 trường (`QT`, `CK`, hoặc `HP`) của sinh viên có `student_id = {sid}` trong batch `{id}`.

- **Auth**: Bắt buộc (`Bearer`) + kiểm tra quyền batch.
- **Path Params**:
  - `id`: ID của batch (`int`).
  - `sid`: Mã số sinh viên `student_id` (`str`, ví dụ `"26806400002"`).
- **Request Body (`ReconcileRequest`)**:
```json
{
  "field_name": "HP",
  "chosen_source": "app",
  "custom_value": null,
  "reason": "Dùng chuẩn ROUND((QT+CK)/2, 1) theo BM05a thay vì MROUND 0.5 ở TongHop_CLO."
}
```
  - `field_name`: `"QT" | "CK" | "HP"`
  - `chosen_source`: `"app" | "excel" | "custom"` (nếu `"custom"` phải truyền `custom_value` trong `[0, 10]`).
  - `reason`: Chuỗi **bắt buộc khác rỗng** (`min_length=1`). Nếu rỗng hoặc chỉ có khoảng trắng → trả `422` / `400`.
- **Response `200 OK` (`ReconcileDecisionDTO`)**:
```json
{
  "id": 1,
  "batch_id": 1,
  "student_id": "26806400002",
  "field_name": "HP",
  "chosen_source": "app",
  "chosen_value": 8.8,
  "reason": "Dùng chuẩn ROUND((QT+CK)/2, 1) theo BM05a thay vì MROUND 0.5 ở TongHop_CLO.",
  "decided_by": "gv_cmp6086",
  "decided_at": "2026-12-13T09:15:00Z"
}
```

---

### 2.9. `POST /api/v1/batches/{id}/finalize`
Chốt hồ sơ batch (`status -> "finalized"`). Chặn chốt nếu còn lỗi đầu vào nghiêm trọng hoặc còn sinh viên có `discrepancy_fields` chưa được đối soát.

- **Auth**: Bắt buộc (`Bearer`) + kiểm tra quyền batch.
- **Request Body**: Không yêu cầu (empty body).
- **Response `200 OK`**: Trả về `BatchDetailDTO` (hoặc trạng thái batch đã cập nhật `status: "finalized"`).
- **Errors**: `400 Bad Request` nếu còn chênh lệch mở chưa có `ReconciliationDecision` hoặc còn `errors`.

---

### 2.10. `GET /api/v1/batches/{id}/export/{kind}`
Xuất trực tiếp từng biểu mẫu QT06 (Excel / Word) hoặc gói `.zip` chứa toàn bộ hồ sơ sạch (đã xóa `_external_links`).

- **Auth**: Bắt buộc (`Bearer`) + kiểm tra quyền batch.
- **Path Param `kind`**:
  - `zip`: Gói `.zip` tổng hợp toàn bộ 8 tệp chuẩn (5 `.xlsx` + 2 `.docx` + 1 `.pdf` Rubric) (`application/zip`).
  - `tinh_clo`: Workbook tính trung gian 3 sheet `Bang1_QT`, `Bang2_CK`, `TongHop_CLO` với công thức liên sheet (`.xlsx`).
  - `bm02b`: `2024_BM02b_QT06_DBCL_KH danh gia CDR CTDT_{code}_{cls}.xlsx`.
  - `bm04`: `2024_BM04_QT06_DBCL_Tong hop KTDG dap ung CDR HP_{code}_{cls}.xlsx`.
  - `bm05ab`: `2024_BM05a,b_QT06_DBCL_Tong hop du lieu diem cac bai KTDG HP_{code}_{cls}.xlsx`.
  - `bm06`: `2024_BM06_QT06_DBCL_Danh gia CDR HP_{code}_{cls}.xlsx` (tự co giãn đúng số sheet CLO).
  - `rubric_docx`: Tài liệu Word Rubric đánh giá học phần đầy đủ 3 bảng (`.docx`).
  - `rubric_pdf`: Tài liệu PDF Rubric đánh giá học phần chuẩn in A4 (`.pdf`).
  - `so_theo_doi_docx`: Tài liệu Word Sổ theo dõi kiểm tra đánh giá đầy đủ 4 mục + biểu đồ Hình 1 (`.docx`).
- **Response `200 OK`**: Binary stream với `Content-Disposition: attachment; filename="..."`.

---

### 2.11. `POST /api/v1/agent/ask`
Gửi câu hỏi kiểm toán tới Trợ lý AI QT06 (`agent-service` + `eve-agent`). API Gateway kiểm tra `assert_batch_access` nếu có `batch_id` và tự động chèn ngữ cảnh phân quyền (`user_role`, `username`, `department_code`, `faculty_code`) vào `AgentAskRequest`.

- **Bộ 7 công cụ xác định (Deterministic Tools)**:
  1. `inspect_course_rules`: Tra cấu hình, trọng số, CLO/PLO của học phần.
  2. `audit_formula_anomalies`: Quét lỗi công thức Excel (`COS321!L10`), header copy-paste (`COS120`), ô `#REF!`.
  3. `trace_student_clo`: Truy vết 1 sinh viên theo `student_id` về từng tọa độ ô nguồn.
  4. `explain_discrepancy`: Giải thích nguyên nhân lệch App vs Excel (`ROUND 0.1` vs `MROUND 0.5`).
  5. `verify_qt06_readiness`: Kiểm tra điều kiện chốt hồ sơ (`errors`, `open_discrepancies`).
  6. `draft_improvement_report` *(Mới — Giảng viên)*: Tự động soạn đoạn văn học thuật *"Phân tích kết quả & Giải pháp cải tiến QT06"* từ tỷ lệ đạt CLO, số vắng `'V'`, tiêu chí yếu và bất thường công thức để dán vào Sổ theo dõi / `BM06`.
  7. `summarize_scope_governance` *(Mới — TBM / Khoa / ĐBCL)*: Tổng hợp tiến độ nộp hồ sơ, các lớp có `CLO < 70%` và bất thường công thức **chỉ trong phạm vi cô lập** của người gọi (`lecturer` / `dept_head` / `faculty_admin` / `admin`).

- **Auth**: Bắt buộc (`Bearer`).
- **Request Body (`AgentAskRequest`)**:
```json
{
  "batch_id": 4,
  "course_code": "COS321",
  "question": "Kiểm tra công thức bất thường và soạn giải pháp cải tiến QT06 cho lớp này.",
  "user_role": "lecturer",
  "username": "gv_cos120",
  "department_code": "BM_KHMT",
  "faculty_code": "CNTT"
}
```
*(Ghi chú: 4 trường `user_role`, `username`, `department_code`, `faculty_code` là tùy chọn trên client vì Gateway tự ghi đè từ JWT đã xác thực).*
- **Response `200 OK` (`AgentAskResponse`)**:
```json
{
  "answer": "Phát hiện 1 bất thường công thức nghiêm trọng tại Mẫu_bảng_điểm!L10: tráo trọng số I10 (10%) và J10 (15%)...",
  "tool_traces": [
    {
      "tool": "audit_formula_anomalies",
      "arguments": {"batch_id": 4},
      "result_summary": "Found 1 critical anomaly at Mẫu_bảng_điểm!L10 and 4 absent ('V') students."
    }
  ],
  "data": {
    "anomalies_count": 1,
    "absent_student_ids": ["1911061715", "25800600980", "25800600743", "2280603595"]
  }
}
```

---

### 2.13. `POST /api/v1/batches/{batch_id}/recalculate`
Tính toán lại toàn bộ bảng điểm CLO/QT/CK/HP của batch hiện có từ bảng điểm raw đã lưu (sau khi giảng viên chỉnh sửa quy tắc môn học hoặc gửi kèm `CoursePreset` JSON tùy chỉnh trong body).

- **Auth**: Bắt buộc (`Bearer`) + kiểm tra quyền sở hữu/môn (`NFR01`).
- **Request Body**: `{}` (dùng quy tắc mới nhất của môn trong DB) hoặc JSON `CoursePreset` đầy đủ để lưu & áp dụng tức thì.
- **Response `200 OK`**: `BatchDetailDTO` đã cập nhật.

---

### 2.12. `GET /api/v1/events/stream`
Luồng **Server-Sent Events (SSE)** giúp Web WDS và Flutter Mobile đồng bộ thời gian thực khi có thao tác nạp điểm mới, lưu quyết định đối soát hoặc chốt hồ sơ từ thiết bị khác.

- **Auth**: Hỗ trợ token qua header `Authorization: Bearer <token>` hoặc query param `?token=<token>` (cho `EventSource` trên trình duyệt).
- **Content-Type**: `text/event-stream; charset=utf-8`
- **Định dạng Event mẫu**:
```text
event: batch_updated
data: {"type": "reconciled", "batch_id": 1, "course_code": "CMP6086", "student_id": "26806400002", "timestamp": "2026-12-13T09:15:00Z"}

event: heartbeat
data: {"ts": "2026-12-13T09:15:15Z"}
```

---

### 2.14. Danh mục Ngành & Học phần HUTECH (`GET /api/v1/catalog/*`)

Bộ 3 endpoint đọc công khai (không yêu cầu Bearer token) cung cấp dữ liệu chuẩn hóa của **Trường Đại học Công nghệ TP.HCM (`DKC`)** gồm thông tin nhận diện thương hiệu, 3 cơ sở đào tạo, **59 ngành MOET 7 chữ số**, **16 tiền tố học phần**, và **28 học phần tham chiếu**.

#### 2.14.1. `GET /api/v1/catalog/summary`
Trả về siêu dữ liệu thương hiệu HUTECH (`DKC`), danh sách cơ sở, thống kê 5 khối ngành và 16 tiền tố học phần.

- **Auth**: Không yêu cầu.
- **Response `200 OK`**:
```json
{
  "school_code": "DKC",
  "short_name": "HUTECH",
  "name_vi": "Trường Đại học Công nghệ TP.HCM (HUTECH)",
  "name_en": "Ho Chi Minh City University of Technology",
  "website": "https://www.hutech.edu.vn",
  "colors": {
    "primary_blue": "#0063A7",
    "accent_gold": "#F7B500",
    "accent_red": "#E31E24"
  },
  "campuses": [
    {"code": "DBP", "name": "Trụ sở Điện Biên Phủ (Saigon Campus)", "address": "475A Điện Biên Phủ, P.25, Q. Bình Thạnh, TP.HCM"}
  ],
  "total_majors": 59,
  "total_clusters": 5,
  "total_faculties": 16,
  "total_prefixes": 16,
  "total_subjects": 28,
  "qt06_supported_subjects": 4,
  "clusters": [{"name": "CNTT & Trí tuệ nhân tạo", "count": 7}],
  "prefixes": [{"prefix": "CMP", "name": "Computing / CNTT ứng dụng", "faculty": "Khoa Công nghệ Thông tin"}]
}
```

#### 2.14.2. `GET /api/v1/catalog/majors`
Tìm kiếm và lọc danh sách 59 ngành đào tạo chính quy theo mã Bộ GD&ĐT (7 chữ số).

- **Auth**: Không yêu cầu.
- **Query Parameters**:
  - `q` (tùy chọn): Từ khóa tìm theo `code`, `name`, `faculty`, hoặc `cluster` (ví dụ `7480201` hoặc `Khoa học dữ liệu`).
  - `cluster` (tùy chọn): Lọc theo khối ngành (ví dụ `CNTT`).
  - `faculty` (tùy chọn): Lọc theo Khoa/Viện.
- **Response `200 OK`**:
```json
[
  {
    "code": "7480201",
    "name": "Công nghệ thông tin",
    "cluster": "CNTT & Trí tuệ nhân tạo",
    "faculty": "Khoa Công nghệ Thông tin",
    "degree": "Đại học"
  }
]
```

#### 2.14.3. `GET /api/v1/catalog/subjects`
Tra cứu danh mục học phần tham chiếu và trạng thái hỗ trợ preset QT06.

- **Auth**: Không yêu cầu.
- **Query Parameters**:
  - `q` (tùy chọn): Tìm theo `code`, `name`, hoặc `prefix`.
  - `prefix` (tùy chọn): Khớp chính xác tiền tố mã học phần (`CMP`, `COS`, `INT`, `MAT`, `BUS`, `FIN`, `LAW`, `MED`...).
  - `major_code` (tùy chọn): Lọc học phần thuộc mã ngành 7 chữ số (ví dụ `7460108`).
- **Response `200 OK`**:
```json
[
  {
    "code": "CMP6086",
    "name": "Nhập môn ngành Khoa học dữ liệu",
    "credits": 3,
    "prefix": "CMP",
    "major_codes": ["7460108", "7480201"],
    "qt06_supported": true,
    "preset_code": "CMP6086"
  }
]
```
