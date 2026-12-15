# Phân tích Kiến trúc Mở rộng thành Cổng Học vụ, ĐBCL & Chuẩn Đầu Ra Toàn trường HUTECH (`DKC` University-Scale Portal)

> **Phạm vi tài liệu**: Phân tích kiến trúc hệ thống, mô hình đa cấp (Multi-Tenant), tích hợp hạ tầng đại học (SSO, SIS, LMS, Chữ ký số), năng lực chịu tải mùa thi cao điểm, tuân thủ Nghị định 13/2023/NĐ-CP và lộ trình 3 giai đoạn khi nâng cấp nền tảng **QT06 CLO Automation** hiện tại thành **Cổng Web & Mobile Chính thức toàn Trường Đại học Công nghệ TP.HCM (HUTECH — Mã trường `DKC`)**.

---

## 1. Nhận diện Thể chế & Mô hình Phân cấp Đa tầng (Institutional Identity & Multi-Tenant Hierarchy)

### 1.1. Bộ nhận diện chuẩn HUTECH (`DKC`)

| Thuộc tính | Giá trị chuẩn hóa | Áp dụng trong hệ thống |
| :--- | :--- | :--- |
| **Tên đơn vị** | Trường Đại học Công nghệ TP.HCM (**HUTECH**) | Tiêu đề biểu mẫu `BM02b`, `BM04`, `BM05a,b`, `BM06`, `Rubric`, `Sổ theo dõi`, Web & Mobile Header |
| **Mã trường (MOET)** | **`DKC`** | Định danh tenant gốc (`tenant_id = "DKC"`), mã hóa báo cáo Bộ GD&ĐT & Kiểm định |
| **Cơ sở đào tạo (3 Campuses)** | 1. **Saigon Campus** (475A Điện Biên Phủ, Bình Thạnh)<br/>2. **Thu Duc Campus (Khu U)** (Xa lộ Hà Nội, TP. Thủ Đức)<br/>3. **Sai Gon Hi-Tech Park (Khu E)** (Khu Công nghệ cao, TP. Thủ Đức) | Gắn `campus_code` theo từng Lớp học phần (`ClassSection`) để đồng bộ lịch thi & phòng khảo thí |
| **Bảng màu chuẩn** | Xanh HUTECH `#0063A7` (Primary), Vàng `#F7B500` (Accent/Gold), Đỏ `#E31E24` (Alert/Highlight) | Theme Flutter (`app_theme.dart`), Web Hero & Brand Bar (`responsive.css`), PDF/DOCX Header |
| **Biểu tượng chính thức** | Logo Khiên & Ngọn đuốc tri thức (`hutech_logo.png`) | Staged tại `services/shared/assets/hutech_logo.png`, `frontend-web/public/hutech-logo.png`, `mobile-flutter/assets/images/hutech_logo.png` |

### 1.2. Cây phân cấp Multi-Tenant Toàn trường

Để phục vụ toàn bộ 12+ Khoa/Viện và 59 mã ngành trình độ Đại học (chi tiết tại [HUTECH_Majors_and_Courses_Catalog.md](HUTECH_Majors_and_Courses_Catalog.md)), dữ liệu bắt buộc tổ chức theo cấu trúc cây 7 tầng có phân lập dữ liệu (`tenant_id` / `faculty_id` / `program_version`):

```mermaid
flowchart TD
    U["1. Trường ĐH Công nghệ TP.HCM (DKC)<br/>3 Cơ sở: Điện Biên Phủ · Khu E · Khu U"] --> F["2. Khoa / Viện (12+ đơn vị)<br/>CNTT, Kỹ thuật, QTKD, Tài chính, Luật, Ngoại ngữ, Y-Dược..."]
    F --> M["3. Ngành Đào tạo (59 mã ngành 7 số Bộ GD&ĐT)<br/>VD: 7480201 (CNTT), 7460108 (KHDL), 7340101 (QTKD)..."]
    M --> P["4. Chương trình Đào tạo (CTĐT) & Phiên bản<br/>Khung PLO / Chỉ báo PI theo Khóa tuyển sinh (K2023–K2026)"]
    P --> C["5. Học phần (Course Master + Versioned Config)<br/>Prefix: CMP, COS, INT, MAT, BUS, FIN, LAW, MED..."]
    C --> S["6. Lớp Học phần (ClassSection)<br/>Mã lớp + Nhóm + Học kỳ + Năm học + Cơ sở"]
    S --> A["7. Chủ thể Tác nghiệp<br/>Giảng viên phụ trách (NFR01) ↔ Danh sách Sinh viên (MSSV)"]
```

---

## 2. Kiến trúc Hệ thống & Tích hợp Toàn trường

### 2.1. Sơ đồ Kiến trúc Mục tiêu (HUTECH University-Scale Architecture)

```mermaid
flowchart TB
    subgraph Clients["Kênh Truy cập Đa thiết bị"]
        W["Web Portal (React + WDS)<br/>Mobile/Tablet/Desktop"]
        M["Mobile App (Flutter iOS/Android)<br/>Adaptive Material 3 + Offline Cache"]
    end

    subgraph SecurityEdge["Tầng Bảo mật & Xác thực Tập trung"]
        WAF["API Gateway / Reverse Proxy<br/>TLS 1.3 · Rate Limiting · GZip · ETag"]
        SSO["HUTECH SSO (OAuth2 / OIDC)<br/>@hutech.edu.vn · Azure AD / Keycloak"]
    end

    subgraph CoreServices["Tầng Microservices Nghiệp vụ"]
        ING["ingestion-service<br/>Universal Zero-Template + Anomaly Detector"]
        CLO["clo-engine-service<br/>Decimal Engine + PLO Aggregation"]
        EXP["export-service + Worker Queue<br/>Celery/ARQ: 5 XLSX + 2 DOCX + PDF + CA"]
        AGT["agent-service + eve-agent<br/>AI Auditor + Chuẩn hóa đối soát"]
        CAT["catalog-service<br/>59 Ngành DKC · Khung PLO/PI · Học phần"]
    end

    subgraph Integrations["Hệ sinh thái CNTT Nội bộ HUTECH"]
        SIS["Hệ thống Quản lý Đào tạo (SIS)<br/>Sync TKB, Danh sách SV, Điểm chính thức"]
        LMS["LMS (Canvas / Moodle)<br/>Kéo điểm thành phần QT, Quiz, Rubric"]
        CA["Dịch vụ Chữ ký số (VNPT-CA / Viettel-CA)<br/>Ký số BM04, BM05a,b, BM06"]
    end

    subgraph DataPlane["Tầng Dữ liệu Phân tán & Chịu tải Cao"]
        PG[("PostgreSQL Primary + Read Replicas<br/>Partitioned theo Năm học / Học kỳ")]
        RD[("Redis Cluster<br/>Session · Rate Limit · ETag · Pub/Sub SSE")]
        S3[("MinIO / S3 Object Storage<br/>Input XLSX/ZIP · Export Archive 5+ năm")]
    end

    W & M --> WAF
    WAF <--> SSO
    WAF --> ING & CLO & EXP & AGT & CAT
    ING <--> SIS & LMS
    EXP <--> CA
    CLO & CAT & ING <--> PG
    WAF <--> RD
    EXP <--> S3
    ING --> S3
```

### 2.2. Mô hình Phân quyền 6 Cấp & Cô lập Dữ liệu 4 Tầng Đã Triển khai (`4-Tier Data Isolation`)

Trên nền tảng hiện tại, hệ thống đã chuyển từ 2 vai trò cơ bản sang **Mô hình Cô lập Dữ liệu 4 Tầng (4-Tier Institutional Isolation)** lưu trữ bền vững trong SQLite (`users` & `batches` với `faculty_code`, `department_code`, `owner_username`), hỗ trợ tự đăng ký tài khoản giảng viên/cán bộ (`POST /api/v1/auth/register`) theo đơn vị `HUTECH_ORG_UNITS` (`GET /api/v1/auth/org-units`):

| Tầng cô lập | Vai trò (`role`) | Tài khoản mẫu | Phạm vi truy vấn `GET /api/v1/batches` & `assert_batch_access` |
| :--- | :--- | :--- | :--- |
| **Tầng 1 (Cá nhân)** | `lecturer` | `gv_cmp6086`, `gv_cmp1048`, `gv_cos120`, hoặc GV tự đăng ký | **Chỉ xem & thao tác batch của chính mình** (`WHERE owner_username = user.username`). Giảng viên A tuyệt đối không thấy lịch sử hay điểm lớp của Giảng viên B (`403 Forbidden`). |
| **Tầng 2 (Bộ môn)** | `dept_head` | `tbm_khdl` (`BM_KHDL`), `tbm_khmt` (`BM_KHMT`) | Xem & rà soát toàn bộ lớp thuộc Bộ môn của mình (`WHERE department_code = user.department_code`). Lớp thuộc Bộ môn khác bị chặn (`403`). |
| **Tầng 3 (Khoa / Viện)** | `faculty_admin` | `khoa_cntt` (`CNTT`) | Tổng hợp & giám sát tất cả các Bộ môn thuộc Khoa/Viện của mình (`WHERE faculty_code = user.faculty_code`). |
| **Tầng 4 (Toàn trường)** | `admin` / `qa_admin` | `admin` (`HUTECH`) | Toàn quyền kiểm định chất lượng và đối soát liên Khoa toàn trường (`DKC`). |

Khi mở rộng đầy đủ lên Cổng toàn trường (Giai đoạn 2–3), ma trận RBAC 6 cấp bổ sung thêm **Sinh viên** (chỉ xem kết quả CLO của chính `student_id`) và **Ban Giám hiệu** (Dashboard điều hành toàn trường chỉ đọc):

| Cấp | Vai trò | Phạm vi dữ liệu (`Scope`) | Quyền hạn cốt lõi trong quy trình QT06 |
| :--- | :--- | :--- | :--- |
| **1** | **Sinh viên** | Hồ sơ cá nhân (`student_id` khớp SSO) | Xem điểm thành phần, mức đạt từng CLO của bản thân và phản hồi khảo sát `BM07` (không xem điểm người khác). |
| **2** | **Giảng viên** | Các `ClassSection` được phân công | Nạp bảng điểm, xử lý `FORMULA_ANOMALY`, đối soát chênh lệch (bắt buộc lý do), xem trước & chốt hồ sơ lớp (`finalize`), gửi duyệt Bộ môn. |
| **3** | **Trưởng Bộ môn** | Toàn bộ lớp thuộc các học phần của Bộ môn | Rà soát độ đồng nhất cách chấm giữa các giảng viên cùng môn (BM03), duyệt hoặc trả sửa (`return_for_fix`) hồ sơ lớp trước khi lên Khoa. |
| **4** | **Ban Chủ nhiệm Khoa / Viện** | Toàn bộ CTĐT & Lớp thuộc Khoa/Viện | Quản lý ma trận PLO/PI theo khóa, chọn lớp lấy mẫu (`BM01`, `BM02b`), tổng hợp kết quả đánh giá cấp CTĐT (`BM08–BM10`) và ký duyệt cấp Khoa. |
| **5** | **Phòng ĐBCL / Phòng Khảo thí** | Toàn trường (`DKC`) — Chế độ Giám sát & Kiểm định | Audit log đối soát bất biến, kiểm tra tỷ lệ đạt CLO/PLO toàn trường, xuất hồ sơ kiểm định AUN-QA / MOET / FIBAA, khóa kỳ học. |
| **6** | **Ban Giám hiệu** | Dashboard Điều hành Toàn trường (`Read-Only Executive`) | Xem bản đồ nhiệt (heatmap) mức đạt PLO/CLO theo Khoa/Ngành/Học kỳ và kế hoạch cải tiến (`BM11–BM12`). |

### 2.3. Chuẩn Tích hợp Hạ tầng HUTECH

1. **HUTECH SSO (OAuth2 / OIDC)**:
   - Thay thế JWT cục bộ (`demo1234`) bằng OIDC Authorization Code + PKCE liên thông tài khoản `@hutech.edu.vn` / `@sv.hutech.edu.vn`.
   - Ánh xạ claim `faculty_code`, `department_code`, `lecturer_code`, `roles` từ Active Directory / Keycloak vào JWT token nội bộ.
2. **Đồng bộ Hệ thống Đào tạo (SIS)**:
   - **Inbound Sync (Webhook / Scheduled REST)**: Tự động kéo Danh sách sinh viên chuẩn (bảo toàn MSSV 10–11 chữ số dạng chuỗi), TKB lớp học phần, và bảng điểm chính thức để đối soát tự động mà không cần giảng viên xuất Excel trung gian.
   - **Outbound Push**: Đẩy điểm QT/CK/HP đã đối soát và tỷ lệ đạt CLO về SIS khi hồ sơ đạt trạng thái `approved_by_faculty`.
3. **Đồng bộ LMS (Canvas / Moodle)**:
   - Kéo trực tiếp điểm Quiz, Assignment và Rubric từng tiêu chí qua LTI 1.3 hoặc REST API của LMS, giữ nguyên tọa độ minh chứng (`lms_assignment_id`, `rubric_criterion_id`) thay cho `source_cells`.
4. **Chữ ký số Doanh nghiệp (VNPT-CA / Viettel-CA / Remote Signing)**:
   - Tích hợp ký số chuẩn PAdES/XAdES lên các tệp đầu ra chính thức (`BM04`, `BM05a,b`, `BM06` PDF/XLSX) kèm mã QR xác thực toàn vẹn nội dung lưu trữ lâu dài tại Phòng ĐBCL.

---

## 3. Phân tích Tải, Đồng thời & Mùa thi Cao điểm (Scale & Concurrency)

### 3.1. Ước tính Quy mô Dữ liệu Thực tế Toàn trường

| Chỉ số ước tính | Giá trị quy mô HUTECH | Tác động kỹ thuật |
| :--- | :--- | :--- |
| **Tổng quy mô sinh viên** | `40,000+` sinh viên chính quy | Mật độ bản ghi `StudentScore` tăng mạnh theo từng học kỳ |
| **Số lượt học phần / kỳ** | Trung bình `6` môn/SV/học kỳ → **`240,000+` bản ghi điểm SV / học kỳ** (`~480,000+` bản ghi/năm) | Vượt xa ngưỡng tối ưu của 1 tệp SQLite đơn lẻ khi có hàng trăm giảng viên ghi đồng thời |
| **Số lớp học phần / kỳ** | `~3,500 – 4,500` lớp học phần (sĩ số 25–90 SV/lớp) | Tạo đỉnh ghi đồng thời vào **2 tuần cuối mỗi học kỳ** (mùa nộp điểm & chốt QT06) |
| **Dung lượng tệp sinh ra** | `~8` tệp (`5 XLSX + 2 DOCX + 1 PDF` + `.zip`) ≈ `1.5–2.5 MB / lớp` → **`~7–10 GB / học kỳ`** | Cần Object Storage (MinIO/S3) tách khỏi DB quan hệ để backup và lưu trữ tối thiểu 5–7 năm kiểm định |

### 3.2. Điểm nghẽn của Kiến trúc Hiện tại (`SQLite + Synchronous Export`) vs Giải pháp Mở rộng

1. **Chuyển đổi Database: SQLite WAL → PostgreSQL (Partitioned)**:
   - *Hiện trạng*: `services/data/qt06_platform.db` dùng SQLite WAL rất nhanh cho 1–20 giảng viên hoặc chế độ demo/embedded (`< 100ms` tính toán), nhưng SQLite chỉ cho phép **1 writer tại một thời điểm** (`database is locked` khi 200+ giảng viên upload và finalize cùng phút).
   - *Giải pháp*: Chuyển sang **PostgreSQL 16+** kết hợp `PgBouncer` connection pooling, chia **Table Partitioning theo `academic_year` + `semester`** cho bảng `student_scores` và `reconciliation_decisions`, giúp truy vấn lịch sử của `240,000+` bản ghi/kỳ vẫn dưới `20 ms`.
2. **Tách Xử lý Tệp Nặng ra Hàng đợi Bất đồng bộ (Redis + Celery / ARQ Worker)**:
   - *Hiện trạng*: Sinh đồng thời 5 XLSX + 2 DOCX + 1 PDF (`pymupdf.Story`) tốn ~1–3 giây CPU trên mỗi yêu cầu `/export/zip`. Nếu 150 giảng viên bấm tải ZIP cùng lúc ở tuần chốt điểm, web worker bị nghẽn.
   - *Giải pháp*: Đưa tác vụ `export_zip` và `bulk_ingest` vào **Worker Queue** chạy trên container `export-service` có thể auto-scale ngang; thông báo tiến độ tải về Web/Mobile qua **Redis Pub/Sub → SSE (`/api/v1/events/stream`)**, và cache tệp đã tạo trên **MinIO/S3** theo khóa `(batch_id, updated_at_hash)`.
3. **Cache Đa tầng với Redis**:
   - Cache cấu hình `hutech_catalog` (`59` ngành, danh mục môn) và `CoursePreset` trên Redis (`TTL 1h`) để mọi truy vấn danh mục đạt `< 5 ms`.
   - Lưu `ETag` của `BatchDetailDTO` trong Redis giúp nhiều thiết bị cùng mở 1 lớp nhận `304 Not Modified` mà không phải truy vấn lại bảng `student_scores`.

---

## 4. Kiến trúc Trợ lý AI QT06 theo Vai trò (AI Governance & Operational Matrix)

Khác với chatbot hỏi–đáp tự do dễ sinh ảo giác (hallucination), Trợ lý AI QT06 (`agent-service :8004` + `services/eve-agent/`) được thiết kế theo mô hình **Deterministic Tool-Grounded Auditor**: mọi câu trả lời đều phải gọi một hoặc nhiều công cụ có kiểu dữ liệu tường minh, thực thi trên dữ liệu thật thuộc đúng phạm vi phân quyền của người gọi.

### 4.1. Ai dùng AI & AI thực hiện việc gì theo từng cấp quản lý

| Vai trò sử dụng | Công cụ AI được kích hoạt | Tác vụ AI thực hiện & Giá trị nghiệp vụ mang lại |
| :--- | :--- | :--- |
| **Giảng viên (`lecturer`)** | `inspect_course_rules`<br/>`audit_formula_anomalies`<br/>`trace_student_clo`<br/>`explain_discrepancy`<br/>`verify_qt06_readiness`<br/>`draft_improvement_report` | 1. **Kiểm toán công thức Excel**: Bắt lỗi tráo trọng số (`COS321!L10`), header copy-paste (`COS120`), ô `#REF!`.<br/>2. **Truy vết & giải thích điểm SV**: Truy từng CLO về tọa độ ô nguồn (`Bang1_QT!E5`), giải thích lệch `ROUND 0.1` vs `MROUND 0.5`.<br/>3. **Soạn nhận xét & giải pháp cải tiến (`draft_improvement_report`)**: Tự đọc tỷ lệ đạt CLO, số SV vắng `'V'`, tiêu chí yếu và bất thường công thức để soạn đoạn văn học thuật *"Phân tích kết quả & Giải pháp cải tiến QT06"* dán thẳng vào **Sổ theo dõi / BM06**.<br/>4. **Kiểm tra điều kiện chốt (`verify_qt06_readiness`)**: Rà lỗi chặn & số dòng chênh lệch còn mở trước khi nộp Khoa. |
| **Trưởng Bộ môn (`dept_head`)** | `summarize_scope_governance`<br/>+ bộ công cụ kiểm toán lớp trong Bộ môn | **Rà soát tiến độ & điểm nghẽn Bộ môn**: Tổng hợp tức thì số lớp đã chốt vs đang đối soát trong `department_code`, liệt kê các lớp có `CLO < 70%` và danh sách bất thường công thức cần nhắc giảng viên xử lý. |
| **Ban Chủ nhiệm Khoa (`faculty_admin`)** | `summarize_scope_governance`<br/>+ kiểm tra chéo các lớp trong Khoa | **Giám sát chất lượng cấp Khoa/Viện**: Thống kê tỷ lệ hoàn thành hồ sơ QT06 toàn `faculty_code`, phát hiện các học phần có nhiều CLO dưới ngưỡng `70%` để lập kế hoạch cải tiến CTĐT (`BM11–BM12`). |
| **Phòng ĐBCL / Admin (`qa_admin` / `admin`)** | `summarize_scope_governance`<br/>+ toàn bộ công cụ kiểm toán liên Khoa | **Kiểm toán tuân thủ QT06 / AUN-QA toàn trường (`DKC`)**: Tổng hợp trạng thái chốt hồ sơ, chênh lệch chưa giải trình và bất thường công thức trên toàn trường để khóa kỳ học & phục vụ kiểm định. |

### 4.2. Nguyên tắc An toàn AI (Zero-Hallucination & Deterministic Guardrails)

1. **Không tự bịa hoặc tự sửa điểm số**: AI không thực hiện phép tính số học bằng LLM; toàn bộ điểm CLO/QT/CK/HP được tính trước bằng `clo-engine-service` (`Decimal` `ROUND_HALF_UP`). AI chỉ đọc, đối chiếu và diễn giải kết quả đã kiểm chứng.
2. **Cô lập phạm vi phân quyền chặt chẽ (Scope-Enforced Context)**:
   - `api-gateway` trích xuất `user_role`, `username`, `department_code`, `faculty_code` từ JWT đã xác thực và tự động chèn vào `AgentAskRequest` (client không thể giả mạo vai trò khác).
   - Trước khi chạy bất kỳ tool nào gắn `batch_id`, Gateway gọi `assert_batch_access(user, detail)`: một `lecturer` **không thể** hỏi AI để xem điểm hay nhận xét lớp của giảng viên khác (`403 Forbidden`).
   - Tool `summarize_scope_governance` truy vấn SQLite với đúng bộ lọc phạm vi (`owner_username` cho GV, `department_code` cho TBM, `faculty_code` cho Khoa, không giới hạn chỉ cho `admin`/`qa_admin`).
3. **Truy vết minh bạch (Auditability)**: Mọi phản hồi trả về kèm `tool_traces` ghi rõ tên công cụ, tham số và tóm tắt kết quả; giao diện mặc định hiển thị câu trả lời học thuật sạch sẽ, cho phép mở rộng nhật ký kiểm toán khi cần đối chiếu.

---

## 5. Bảo mật, Kiểm toán & Tuân thủ Nghị định 13/2023/NĐ-CP

| Yêu cầu tuân thủ | Giải pháp kỹ thuật bắt buộc |
| :--- | :--- |
| **Bảo vệ Dữ liệu Cá nhân (NĐ 13/2023/NĐ-CP)** | Điểm số, MSSV, họ tên, trạng thái vắng thuộc dữ liệu cá nhân cần bảo vệ. Mã hóa đường truyền `TLS 1.3`, mã hóa lưu trữ (`AES-256` trên S3/PostgreSQL TDE), **tuyệt đối không ghi họ tên hoặc điểm SV vào log kỹ thuật** (`NFR01`), ẩn danh hóa (`anonymizer`) tự động khi trích dữ liệu huấn luyện/demo. |
| **Tính Bất biến Kiểm toán (`Immutable Audit Trail`)** | Bảng `reconciliation_decisions` và bảng bổ sung `audit_events` hoạt động theo chế độ **append-only** (không `DELETE`, mọi thay đổi tạo phiên bản mới gắn `decided_by`, `decided_at`, `ip_address`, `reason`), đáp ứng truy vết của Phòng ĐBCL và đoàn đánh giá ngoài. |
| **Chống Tấn công Tệp Excel & Upload** | Quét MIME type + magic bytes, giới hạn dung lượng upload (vd `20 MB`), mở workbook bằng `openpyxl` chế độ **không thực thi macro** (từ chối `.xlsm` hoặc vô hiệu hóa VBA), chặn Zip Bomb (kiểm tra tỷ lệ giải nén & số file tối đa trong `.zip`). |
| **Kiểm soát Tốc độ & Chống Quét Dữ liệu** | Rate limiting theo User/IP tại API Gateway (Redis token bucket), chống brute-force đăng nhập và chống cào hàng loạt MSSV qua API. |

---

## 6. Phân tích Khoảng trống (Gap Analysis) & Lộ trình 3 Giai đoạn

| Khía cạnh | Giai đoạn 1: Hiện tại (`QT06 Zero-Template`) | Giai đoạn 2: Cổng Khoa & Phòng ĐBCL | Giai đoạn 3: Cổng Toàn trường HUTECH (`DKC`) |
| :--- | :--- | :--- | :--- |
| **Phạm vi người dùng** | Giảng viên cá nhân + Trưởng Bộ môn + Ban Chủ nhiệm Khoa + ĐBCL (4 môn chuẩn + `AUTO` mọi môn) | 12+ Khoa/Viện + Ký duyệt Bộ môn/Khoa đầy đủ | Toàn thể `40,000+` Sinh viên, Giảng viên, Lãnh đạo, Khảo thí |
| **Xác thực & Quyền** | JWT nội bộ + Tự đăng ký + Cô lập dữ liệu 4 tầng (`users` SQLite) | HUTECH SSO (OIDC) + RBAC 5 cấp (thêm luồng trả sửa Bộ môn/Khoa) | SSO toàn trường + RBAC 6 cấp (thêm Cổng Sinh viên & BGH) |
| **Nguồn dữ liệu** | Upload `.xlsx` / `.zip` thủ công | Upload + Webhook đồng bộ danh sách lớp từ SIS & điểm từ LMS | Đồng bộ hai chiều thời gian thực SIS ↔ LMS ↔ QT06 |
| **Hạ tầng Lưu trữ** | SQLite WAL (`qt06_platform.db`) + Embedded/Compose | PostgreSQL + Redis + MinIO (Docker/K8s nội bộ trường) | PostgreSQL Partitioned + Read Replica + Auto-scaling Workers |
| **Phê duyệt & Ký số** | Trạng thái `finalized` cấp giảng viên + xuất 8 tệp sạch | Luồng duyệt 3 bước (GV → Bộ môn → Khoa) + Chữ ký số VNPT/Viettel-CA | Lưu trữ chuẩn kiểm định AUN-QA/MOET, tự động tổng hợp `BM08–BM12` |
| **Trợ lý AI (`eve-agent`)** | 5 công cụ kiểm toán 1 lớp (công thức, lệch điểm, truy vết CLO) | Phân tích so sánh đa lớp cùng học phần, phát hiện lệch chuẩn giữa các GV | Dự báo nguy cơ không đạt PLO theo khóa & gợi ý cải tiến CTĐT (`BM11–12`) |
