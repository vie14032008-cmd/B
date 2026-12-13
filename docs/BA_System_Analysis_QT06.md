# Phân tích Nghiệp vụ & Hệ thống Tự động hóa Đánh giá Chuẩn Đầu Ra Học Phần (QT06 / CLO Automation)

> **Phạm vi tài liệu**: Kiểm toán toàn diện tài liệu thiết kế ban đầu (`Ke hoach BA Bang B.docx`), hiện trạng mã nguồn Django Core (`Project/`), dữ liệu thực tế của giảng viên (`D:\1.Cong_Viec\thi\Gotalent\data_GV`), phân tích nỗi đau giảng viên (AS-IS vs TO-BE), ma trận yêu cầu BABOK (`FR01–FR08`, `NFR01–NFR05`, `IN01`, `OUT01–OUT05`, `E2E`), và ma trận đối chiếu 4 học phần (`CMP6086`, `CMP1048`, `COS120`, `COS321`).

---

## 1. Kiểm toán Tài liệu BA & Hiện trạng Mã nguồn Django (`Project/`)

### 1.1. Tóm tắt kiểm toán `Ke hoach BA Bang B.docx`

Tài liệu `Ke hoach BA Bang B.docx` xác định bài toán cốt lõi của Khoa Công nghệ Thông tin (HUTECH) theo quy trình **QT06/ĐBCL**:
- **Đầu vào (4 nguồn)**: (1) Đề cương chi tiết học phần (DCCT), (2) Rubric đánh giá, (3) Chuẩn đầu ra Chương trình đào tạo (PLO/PI), (4) Bảng điểm quá trình/cuối kỳ từ giảng viên.
- **Đầu ra bắt buộc (Bộ 4 biểu mẫu QT06)**: `BM02b` (Kế hoạch đánh giá CĐR CTĐT), `BM04` (Tổng hợp kiểm tra đánh giá đáp ứng CĐR HP), `BM05a,b` (Dữ liệu điểm các bài KTDG & Phân bố xếp loại), `BM06` (Đánh giá từng CLO — chuẩn `70%` người học đạt `>= 60%` điểm của tiêu chí/câu hỏi đáp ứng CLO).
- **Quy tắc nghiệp vụ trọng yếu**:
  - Giảng viên chỉ nhập điểm gốc 1 lần (7 cột đối với `CMP1048`, 8 cột đối với `CMP6086`), hệ thống tự phân bổ vào các CLO, tính QT/CK/HP và sinh đủ bộ biểu mẫu sạch (không còn liên kết ngoài `M1-MasterPlan_courses`, không còn 30 dòng dữ liệu mẫu).
  - Hỗ trợ **đối soát chênh lệch (Reconciliation)** giữa giá trị ứng dụng tính lại và giá trị Excel sẵn có, bắt buộc nhập lý do trước khi chốt hồ sơ (`finalized`).
  - Bảo toàn số `0` thực tế phân biệt với ô trống và trạng thái vắng (`V`), giữ MSSV dạng chuỗi (`@`) để không mất số `0` đầu.

### 1.2. Hiện trạng Django Core (`Project/`) đã hoàn thành vs Khoảng trống (Gaps)

Qua kiểm tra trực tiếp `git log` (`da6a600 Initial commit`, `c695693 Add files via upload`) và toàn bộ mã nguồn `Project/outcomes/`:

| Hạng mục | Đã có trong `Project/` (Django Core) | Khoảng trống (Gaps) cần nền tảng Microservices + Web/Mobile xử lý |
| :--- | :--- | :--- |
| **Mô hình dữ liệu (`models.py`)** | 5 model cốt lõi: `CourseConfig`, `ClassSection`, `ImportBatch` (5 trạng thái `draft -> validated -> calculated -> reconciling -> finalized`), `StudentScore`, `ReconciliationDecision` (unique theo `student_score + field_name`). | Chỉ lưu cấu hình tĩnh dạng JSON cho 2 môn; chưa lưu `anomalies` (lỗi công thức Excel), `extracted_documents` (metadata từ PDF/DOCX/ZIP), `letter_grade`, và chưa tách `absent_fields` riêng với điểm `0`. |
| **Bộ tính toán (`calculator.py`, `cmp6086_calculator.py`)** | Tính chuẩn `Decimal` (`ROUND_HALF_UP`, `MROUND 0.5`, `ROUND 0.1`) cho `CMP6086` (8 tiêu chí) và `CMP1048` (7 tiêu chí, `PRE_TC1` tách 20% CLO2 + 5% CLO4). | Hardcode 2 hàm `calculate_cmp6086_student` và `calculate_cmp1048_student`; **chưa hỗ trợ** `COS120` (CK cộng điểm `Bài 1..4` theo khung đề thi) và `COS321` (100% QT, 3 CLO). Chưa tính phân bố xếp loại chữ (`A, B+, B, C+, C, D+, D, F+, F`). |
| **Bộ nạp dữ liệu (`excel_importer.py`)** | Đọc `Bang1_QT + Bang2_CK` hoặc `BM05a` bằng `openpyxl(data_only=True)` cho `CMP6086` và `CMP1048`; phát hiện sai mã môn (`FR01`), trùng/thiếu MSSV, truy vết `source_cells`. | Chưa đọc tệp gốc thực tế của giảng viên (`Rubric QT`/`Rubric CK` trong `Input_CMP6086`, `Điểm Quá trình`+`Điểm thi CK` của `COS120`, `Mẫu_bảng_điểm` của `COS321`), chưa giải nén `.zip` bundle, chưa trích xuất PDF/DOCX, và **không mở `data_only=False` nên bỏ sót lỗi công thức Excel** (như `COS321!L10`). |
| **Bộ xuất biểu mẫu (`excel_exporter.py`)** | Đã loại bỏ `_external_links`, unmerge trước khi `_ensure_capacity`, xuất đủ 4 file `BM02b`, `BM04`, `BM05a,b`, `BM06` (4 sheet CLO) + `ZIP`. | Chưa xuất workbook trung gian `TinhDiemCLO` (`Bang1_QT`, `Bang2_CK`, `TongHop_CLO`) và 2 tài liệu Word (`Rubric.docx`, `So_theo_doi_KTDG.docx`); `BM06` cố định 4 CLO (lỗi cấu trúc khi xuất môn 3 CLO như `COS321`). |
| **Giao diện & Phân quyền (`views.py`, `tests.py`)** | SSR Django template + session login (`gv_cmp6086`, `gv_cmp1048`), `_check_section_access` (`NFR01`), `tests.py` đạt chuẩn `FR01/FR03/FR05/NFR01/NFR02/E2E`. | Không có REST API / JWT / OpenAPI cho Web SPA và Flutter Mobile; không có đồng bộ thời gian thực (SSE); không có AI Agent kiểm toán dữ liệu và giải thích chênh lệch. |

---

## 2. Phân tích Nỗi đau Giảng viên (Pain Points) & Phân loại Lỗi Thủ công

### 2.1. Thực trạng công việc cuối kỳ của giảng viên

Cuối mỗi học kỳ, giảng viên phụ trách học phần phải tự tổng hợp hồ sơ từ ít nhất **5–8 tệp rời rạc** (Đề cương chi tiết PDF, Rubric DOCX/PDF, CheckList PDF, Bảng PLO-PI PDF, Sổ theo dõi DOCX, Bảng điểm thành phần XLSX) để tạo ra bộ **4–5 workbook Excel QT06**. Toàn bộ quá trình hiện tại phụ thuộc vào thao tác sao chép thủ công, kéo công thức Excel, và đối chiếu chéo bằng mắt thường.

### 2.2. Sơ đồ Quy trình Hiện trạng (AS-IS) vs Đề xuất (TO-BE)

#### Quy trình AS-IS (Thủ công Excel/Word — Nhiều điểm đứt gãy & rủi ro sai số)

```mermaid
flowchart TD
    A["1. Thu thập hồ sơ rời rạc<br/>(DCCT PDF, Rubric DOCX, PLO-PI PDF,<br/>Bảng điểm danh/QT/CK XLSX)"] --> B["2. Tự quy đổi tỷ trọng & tách cột<br/>(Copy/Paste giữa các sheet/file)"]
    B --> C{"3. Kéo công thức Excel thủ công<br/>(Bang1_QT, Bang2_CK, TongHop_CLO)"}
    C -->|Lỗi ẩn| E1["Nhầm trọng số I8/J8 (COS321)<br/>hoặc sai mẫu số khi có 'V'"]
    C --> D["4. Copy dữ liệu vào Mẫu.zip<br/>(BM02b, BM04, BM05a,b, BM06)"]
    D -->|Lỗi ẩn| E2["Dính External Link (/Volumes/.../TTNT.xlsx)<br/>& sót 30 dòng dữ liệu mẫu"]
    D --> F["5. Tự kiểm tra lệch làm tròn<br/>(ROUND 0.1 vs MROUND 0.5)"]
    F -->|Mất nhiều giờ dò từng ô| G["6. Nộp hồ sơ Khoa<br/>(Dễ bị trả sửa do lệch số liệu/header)"]
```

#### Quy trình TO-BE (Nền tảng QT06 Microservices — Nhập một lần, truy vết toàn trình)

```mermaid
flowchart LR
    T1["1. Chọn Học phần & Lớp<br/>(CMP6086 / CMP1048 / COS120 / COS321)<br/>Xem trước trọng số & cách làm tròn"] --> T2["2. Nạp 1 lần (.xlsx hoặc .zip)<br/>ingestion-service đọc giá trị + công thức<br/>+ PDF/DOCX metadata"]
    T2 --> T3["3. Formula Anomaly Detector<br/>Cảnh báo công thức tráo cột,<br/>copy-paste header, thiếu cấu trúc"]
    T3 --> T4["4. CLO Engine (Decimal)<br/>Tính chính xác QT/CK/HP/CLO,<br/>tách 1-nhiều, xử lý 'V', xếp loại A..F"]
    T4 --> T5{"5. Đối soát & Trợ lý AI<br/>(Web WDS / Mobile Flutter)"}
    T5 -->|Có chênh lệch| T6["Xem 2 giá trị + ô nguồn + AI trace<br/>Nhập lý do bắt buộc & chọn giá trị"]
    T6 --> T7["6. Chốt & Xuất đồng bộ<br/>5 XLSX + 2 DOCX (ZIP sạch 100%)"]
    T5 -->|Khớp 100%| T7
```

### 2.3. Phân loại Lỗi Thủ công Thực chứng (Manual Error Taxonomy từ `data_GV`)

Mọi sai sót dưới đây đều được xác minh trực tiếp trên các tệp thực tế trong `D:\1.Cong_Viec\thi\Gotalent\data_GV`:

| Mã loại lỗi | Tên nhóm lỗi | Bằng chứng thực tế trong `data_GV` (Đường dẫn, Sheet, Ô, Công thức) | Tác động nghiệp vụ nếu không tự động hóa |
| :--- | :--- | :--- | :--- |
| **ERR-01** | **Tráo trọng số trong công thức Excel** (*Formula Weight Swap*) | **`COS321`**: `(2026) COS321-TH CTDL&GT_25DTHD1.xlsx`, sheet `Mẫu_bảng_điểm`. Tiêu đề `I8` ghi `Buổi 4\nCLO2\n(10%)`, `J8` ghi `Buổi 5\nCLO2\n(15%)`. Tuy nhiên công thức tại `L10` (và các dòng SV khác) viết: `=F10*0.1+G10*0.1+H10*0.15+J10*0.1+I10*0.15+K10*0.1` — đã **tráo hệ số** nhân `J10` (Buổi 5) với `0.1` và `I10` (Buổi 4) với `0.15`. | Sai điểm TB thực hành (70%) và điểm quá trình (`M10`) của toàn bộ sinh viên có điểm Buổi 4 ≠ Buổi 5; mắt thường nhìn giá trị hiển thị rất khó phát hiện. |
| **ERR-02** | **Copy-paste nhầm tiêu đề & lớp** (*Header & Sheet Copy-Paste Drift*) | **`COS120`**: `(2026) COS120-QT - LT CTDL &GT 25DTHB3.xlsx` (51 SV). Sheet `Điểm thi CK` vẫn giữ tiêu đề copy từ sheet QT: `A3 = "BẢNG  ĐIỂM QUÁ TRÌNH"`, `E4 = "Lớp: 25DTH"` (thiếu `B3`), `I6 = "Điểm quá trình"`, thậm chí còn sót công thức tính nháp ở `M7 = "=8-12/4+4*2+(4*9/3)/3"`. Các sheet `Điểm chuyên cần`, `Điểm bài tập`, `Điểm kiểm tra giữa kỳ` cũng ghi `Lớp: 25DTH`. | Nhầm lẫn hồ sơ khi thanh tra/kiểm định chất lượng; parser ngây thơ đọc chuỗi `"BẢNG ĐIỂM QUÁ TRÌNH"` sẽ nhận diện nhầm sheet CK thành QT. |
| **ERR-03** | **Mâu thuẫn tài liệu đầu vào** (*Cross-Document Drift*) | **`COS120`**: Trang 1 `[2026] COS120 - DCCT CTDL_GT.pdf` mục 9 đánh dấu `PI2.3` dưới cột `PLO2`, nhưng mục 10 lại ghi `CLO3 -> PI2.3 -> PLO3` (lỗi gõ `PLO3`), trong khi `PLO-PI.pdf` quy định `PLO2` (`PI2.1, PI2.2`) còn `PLO3` là `PI3.1, PI3.2`. Ngoài ra, tỷ trọng CK giữa `Rubric` (30%/40%/30%), `CheckList` (CLO1 30%, CLO3 20%) và `[09.2026] [COS120]-Khung de thi 2026.txt` (CLO1=5đ, CLO2=1đ, CLO3=4đ) cũng khác nhau. | Giảng viên không biết căn cứ bộ trọng số nào để lập `BM02b`, `BM04` và `BM06`, dẫn đến sai lệch liên hoàn giữa kế hoạch và báo cáo CLO. |
| **ERR-04** | **Làm tròn kép gây sai lệch giữa các biểu mẫu** (*Dual Rounding Discrepancy*) | **`CMP6086`**: `2024_BM05a,b...` dùng `=ROUND((N29+O29)/2,1)` nên SV `26806400002` (QT=9.0, CK=8.5) có `BM05a!P29 = 8.8`. Trong khi `CMP6086_Tinh diem CLO` sheet `TongHop_CLO!K5` dùng `=MROUND((Bang1_QT!I5+Bang2_CK!I5)/2,0.5)` ra `9.0`, tạo ra `L5 = J5 - K5 = -0.25` (với `J5 = 8.75`). Tương tự SV `26806400004` (`TongHop_CLO!J9 = 9.17`, `K9 = 9.5`, `L9 = -0.33`). | Bảng `BM05a` ghi `8.8` nhưng bảng `TongHop_CLO` ghi `9.0`; cần đối soát có minh chứng và giữ đồng thời giá trị `calc_total` (`8.8`) lẫn `calc_total_mround` (`9.0`). |
| **ERR-05** | **Tiêu chí ngoài CLO & Tách 1-nhiều CLO** (*Out-of-CLO & 1-to-Many Split*) | **`CMP1048`**: Tổng 4 CLO chỉ đạt **85%** (`CLO1=15%`, `CLO2=50%`, `CLO3=15%`, `CLO4=5%`), còn `AT` (Chuyên cần **15%**) nằm **ngoài 4 CLO**. Tiêu chí `PRE_TC1` (Nội dung bài trình bày, **25%** HP) tách từ cùng 1 ô điểm (`Bang2_CK!D5`) thành `20%` vào `CLO2` (`D5*0.2`) và `5%` vào `CLO4` (`D5*0.05`). | Rất dễ cộng trùng hoặc bỏ sót `15% AT` khi kiểm tra tổng `100%` điểm HP, hoặc gõ lặp điểm `PRE_TC1` vào hai nơi dẫn tới lệch dữ liệu giữa `BM05a` và `BM06`. |
| **ERR-06** | **Điểm thi CK cộng gộp không có cột ý nhỏ** (*Additive Scores Without Sub-Questions*) | **`COS120`**: Sheet `Điểm thi CK` chỉ có 4 cột điểm cộng gộp: `Bài 1` (tối đa `2.0`), `Bài 2` (tối đa `3.0`), `Bài 3` (tối đa `2.0`), `Bài 4` (tối đa `3.0`), `I8 = SUM(E8:H8) = 10`. Không có cột chi tiết `1.1, 1.2, 2.1, 2.2, 2.3...`. | Không thể tính trực tiếp CLO từ từng ý nhỏ trên Excel; phải phân bổ theo tỷ lệ từ `[09.2026] [COS120]-Khung de thi 2026.txt` (vd `Bài 1` chia 50% CLO1 / 50% CLO3). |
| **ERR-07** | **Xử lý vắng thi `'V'` và mẫu số đánh giá** (*Absent Marker & Denominator Error*) | **`COS321`**: 25 SV có 4 dòng ghi `'V'` ở cột `M` (`M9`: `1911061715`, `M19`: `25800600980`, `M31`: `25800600743`, `M32`: `2280603595`). **`CMP1048`**: 29 SV có 1 dòng `'V'` tại dòng 23 (`2386400030` — toàn bộ `QT`, `CK`, `TongHop_CLO` là `'V'`). | Nếu không chuẩn hóa `'V'` thành trạng thái `is_absent=True` (điểm tính toán = `0`, xếp loại `'F'`), công thức Excel dễ báo `#VALUE!` hoặc tính sai mẫu số lớp ở `BM06`. |
| **ERR-08** | **Liên kết ngoài hỏng & Dữ liệu mẫu tồn dư** (*Broken External Links & Sample Residue*) | **`Mẫu.zip`**: `2024_BM05a,b...xlsx` chứa `ext_link` tới `/Volumes/Data/Hien/.../2024_BM04...xlsx` (`E24 = =[1]Sheet1!$G$18`); `2024_BM06...xlsx` chứa `ext_link` tới `/Volumes/Data/Hien/.../TTNT.xlsx` và 11 công thức `='[1]M1-MasterPlan_courses'!$F$7`, `='[1]M2-Plan_1course'!B26` kèm **30 dòng sinh viên mẫu** trong `BM05a`. | Khi mở trên máy người khác hoặc nộp về Khoa sẽ hiện cảnh báo *"Update Links"* hỏng, hoặc sót tên sinh viên/mã môn của lớp khác (`TTNT`) nếu lớp mới có ít hơn 30 SV. |

---

## 3. Ma trận Yêu cầu Nghiệp vụ Theo Chuẩn BABOK

### 3.1. Yêu cầu Chức năng (`FR01–FR08`)

| Mã | Tên yêu cầu | Mô tả chi tiết & Tiêu chí chấp nhận | Trạng thái triển khai (Microservices) |
| :--- | :--- | :--- | :--- |
| **FR01** | **Chọn & Kiểm chứng Cấu hình Môn học** | Hệ thống nạp sẵn cấu hình cho `CMP6086`, `CMP1048`, `COS120`, `COS321` (hiển thị trọng số QT/CK, ánh xạ tiêu chí-CLO, phép làm tròn, ngưỡng đạt cá nhân `60%` và lớp `70%`). Nếu tệp tải lên chứa mã môn khác với môn đã chọn, cảnh báo/từ chối rõ ràng. | Đã hỗ trợ cả 4 môn trong `services/shared/course_presets.py` và API `/api/v1/courses`. |
| **FR02** | **Nạp Dữ liệu Đa định dạng & Kiểm tra Ô nguồn** | Hỗ trợ `.xlsx` (cả file gốc giảng viên lẫn file `TinhDiemCLO` / `BM05a`) và gói `.zip` (`Input_*.zip` gồm XLSX + PDF + DOCX + TXT). Giữ MSSV dạng chuỗi (bảo toàn số `0` đầu), tách/gộp Họ và Tên, phân biệt `0` vs ô trống vs `'V'`, chặn trùng MSSV và điểm ngoài thang `[0, max_raw]`, lưu `source_cells` (tên sheet + tọa độ ô). | Triển khai tại `ingestion-service (:8001)` qua `excel_parser.py`, `doc_parser.py`, `zip_bundle_parser.py`. |
| **FR03** | **Tính toán CLO/QT/CK/HP bằng `Decimal`** | Thực hiện phép tính số học chính xác (`Decimal` + `ROUND_HALF_UP`), hỗ trợ đồng thời chế độ `weighted_10` và `additive` (`COS120` CK `Bài 1..4`), phân bổ 1 tiêu chí vào nhiều CLO (`PRE_TC1` của `CMP1048`, `CW`/`MID`/`BAI1..4` của `COS120`), xử lý môn chỉ có QT (`COS321` 3 CLO), tính điểm chữ (`A..F`). | Triển khai tại `clo-engine-service (:8002)` trong `engine.py`. |
| **FR04** | **Phát hiện Bất thường Công thức & Đối soát Lệch** | Quét workbook với `data_only=False` để bắt lỗi công thức (`COS321!L10` tráo `I/J`, `COS120` copy-paste header). So sánh giá trị app tính với giá trị Excel (`excel_qt`, `excel_ck`, `excel_total`), cho phép lọc sinh viên có chênh lệch và truy nguyên từng điểm CLO về ô nguồn. | `FormulaAnomaly` từ `ingestion-service` + lọc `?filter=discrepancy` tại `api-gateway`. |
| **FR05** | **Xác nhận Ngoại lệ Có Lý do Bắt buộc** | Khi điểm tính toán lệch với Excel, giảng viên chọn `app` / `excel` / `custom`, **bắt buộc nhập `reason` khác rỗng** (`min_length=1`). Chặn thao tác chốt hồ sơ (`finalize`) nếu còn dòng chênh lệch chưa có quyết định hoặc còn lỗi dữ liệu nghiêm trọng. | Endpoint `POST /api/v1/batches/{id}/students/{sid}/reconcile` & `finalize`. |
| **FR06** | **Xuất Đủ Bộ Hồ sơ QT06 Sạch & Đồng bộ** | Sinh đủ bộ biểu mẫu từ cùng 1 phiên bản dữ liệu đã chốt/tính: `BM02b`, `BM04`, `BM05a,b` (công thức `COUNTIF`/`AVERAGE` sạch), `BM06` (tự động co giãn số sheet theo 3 hoặc 4 CLO), `TinhDiemCLO`, cộng thêm 2 DOCX (`Rubric`, `Sổ theo dõi`) và gói `.zip` tổng hợp. Tuyệt đối sạch `_external_links` và sạch dòng thừa khi lớp `< 30` SV. | Triển khai tại `export-service (:8003)` trong `excel_exporter.py` & `docx_exporter.py`. |
| **FR07** | **Trợ lý AI Kiểm toán QT06 (`eve-agent`)** | Giảng viên hỏi bằng tiếng Việt tự nhiên về quy tắc môn, giải thích chênh lệch của từng MSSV, kiểm tra công thức bất thường hoặc mức độ sẵn sàng nộp Khoa. Agent gọi 5 công cụ có kiểu rõ ràng (`inspect_course_rules`, `audit_formula_anomalies`, `trace_student_clo`, `explain_discrepancy`, `verify_qt06_readiness`) và trả kèm `tool_traces` minh bạch. | Triển khai tại `agent-service (:8004)` & `services/eve-agent/`. |
| **FR08** | **Đồng bộ Đa thiết bị & Demo 1-Click** | Cho phép kích hoạt nhanh 4 bộ dữ liệu thực tế qua 1 nút bấm (`POST /api/v1/batches/demo/{course_code}`) trên cả Web (WDS) và Mobile (Flutter), phát sự kiện SSE (`/api/v1/events/stream`) khi có thay đổi đối soát hoặc chốt hồ sơ. | Triển khai tại `api-gateway (:8000)` + `frontend-web` + `mobile-flutter`. |

### 3.2. Yêu cầu Phi chức năng (`NFR01–NFR05`)

| Mã | Tên yêu cầu | Chỉ tiêu & Cơ chế đảm bảo |
| :--- | :--- | :--- |
| **NFR01** | **Phân quyền Giảng viên & Bảo mật Dữ liệu** | Xác thực JWT Bearer (`gv_cmp6086`, `gv_cmp1048`, `gv_cos120`, `admin`). Mỗi giảng viên chỉ truy cập, đối soát, chốt và xuất được hồ sơ của lớp/môn mình được phân quyền (`allowed_courses` / `owner_username`). Không thực thi macro Excel; không ghi họ tên/điểm sinh viên vào log kỹ thuật. |
| **NFR02** | **Tính Tái lập & Bất biến Phiên bản (Idempotency)** | Mỗi lần tải tệp tạo một `ImportBatch` độc lập trong SQLite (`services/data/qt06_platform.db`). Tải lại tệp không nhân dòng dữ liệu, không làm mất lịch sử quyết định của phiên bản trước; xuất lại cùng batch trả về kết quả nghiệp vụ đồng nhất. |
| **NFR03** | **Hiệu năng Xử lý Lô lớn** | Tính toán CLO và tạo DTO cho lớp 100 sinh viên đạt `< 100ms` ở `clo-engine-service`; nén phản hồi HTTP bằng `GZipMiddleware`; hỗ trợ `ETag` / `If-None-Match` (`304 Not Modified`) và `?view=mobile` cắt giảm kích thước payload. |
| **NFR04** | **Khả năng Thích ứng Màn hình & Độ trễ UI Bằng 0** | Giao diện Mobile Flutter phản ứng theo `MediaQuery.sizeOf` / `LayoutBuilder` cho 3 ngưỡng Material 3 (`<600`, `600–839`, `>=840dp`) trong `< 2ms` layout pass cục bộ; Web dùng WDS + `viewport-fit=cover`, `env(safe-area-inset-*)`, `@container`, `dvh`. |
| **NFR05** | **Khả năng Chạy Offline / Chuyển chế độ Linh hoạt** | `api-gateway` hỗ trợ `SERVICE_MODE=embedded` (chạy đồng bộ trong 1 tiến trình không cần Docker) hoặc `distributed` (qua HTTP tới các cổng `8001–8004`). Mobile Flutter tích hợp `OfflineDemoService` để hoạt động ngay cả khi mất kết nối Gateway. |

### 3.3. Ma trận Ca Nghiệm thu Đầu vào – Đầu ra (`IN01`, `OUT01–OUT05`, `E2E`)

| Mã ca | Mục tiêu kiểm chứng | Bằng chứng & Điều kiện đạt |
| :--- | :--- | :--- |
| **IN01** | Kiểm chứng 4 nguồn & cảnh báo sai môn/sai công thức | Nạp thành công `.xlsx` và `.zip` của 4 môn; phát hiện sai môn (`FR01`), bắt được lỗi `COS321!L10` tráo `I10/J10` (`FORMULA_ANOMALY`), và ghi nhận cảnh báo `'V'` + `COS120` CK header. |
| **OUT01** | Xuất `BM02b` sạch & đúng chuẩn CTĐT | Khớp PLO/PI, mã học phần, giảng viên, kỳ/khóa; không còn dữ liệu mẫu hoặc ô trống bất thường. |
| **OUT02** | Xuất `BM04` đúng ma trận đánh giá – CLO | Khớp thang điểm, tỷ trọng bài QT/CK, và tách đúng tỷ lệ đóng góp của bài đa CLO (`PRE_TC1` của `CMP1048`; `CW`/`MID`/`BAI1..4` của `COS120`). |
| **OUT03** | Xuất `BM05a,b` khớp từng sinh viên & phân bố xếp loại | Giữ đúng MSSV dạng chuỗi, ghép đúng STT, tính đúng `COUNTIF` phân bố `A..F` và `AVERAGE`; không còn 30 dòng mẫu hay công thức kéo sang lớp khác. |
| **OUT04** | Xuất `BM06` động theo số CLO & chuẩn ngưỡng `70% / 60%` | `CMP6086`/`CMP1048`/`COS120` xuất 4 sheet `CLO1..CLO4`; `COS321` xuất 3 sheet `CLO1..CLO3`; công thức `COUNTIF`, mẫu số, tỷ lệ đạt và kết luận `"Đạt"`/`"Không đạt"` sạch external link `M1-MasterPlan_courses`. |
| **OUT05** | Xuất `TinhDiemCLO` + 2 tài liệu DOCX (`Rubric`, `Sổ theo dõi`) | Mở được trong Excel/Word; tái hiện đầy đủ `Bang1_QT`, `Bang2_CK`, `TongHop_CLO` (bao gồm cột kiểm tra làm tròn) và bảng rubric/theo dõi theo lớp. |
| **E2E** | Kiểm thử toàn trình cả 4 bộ dữ liệu thực tế | Chạy `pytest tests/test_e2e_all_courses.py`: `CMP6086` (10 SV, khớp Golden), `CMP1048` (29 SV, gồm 1 `'V'`), `COS120` (51 SV), `COS321` (25 SV, gồm 4 `'V'` + cảnh báo `L10`), RBAC 403, đối soát bắt buộc lý do, `ETag 304`, `?view=mobile`, `< 100ms` cho 100 SV. |

---

## 4. Ma trận Đối chiếu Nghiệp vụ 4 Học phần (`CMP6086`, `CMP1048`, `COS120`, `COS321`)

| Tiêu chí so sánh | `CMP6086` — Nhập môn ngành KHDL | `CMP1048` — Mạng xã hội | `COS120` — Cấu trúc dữ liệu & Giải thuật (LT) | `COS321` — Thực hành CTDL & Giải thuật (TH) |
| :--- | :--- | :--- | :--- | :--- |
| **Số tín chỉ / Loại HP** | 3 TC (Lý thuyết + Đồ án/Kiến tập) | 3 TC (Lý thuyết + Đồ án) | 3 (3, 0) TC (Lý thuyết) | 1 (0, 1) TC (Thực hành 100% QT) |
| **Tỷ trọng QT / CK** | **50% QT / 50% CK** | **50% QT / 50% CK** | **50% QT / 50% CK** | **100% QT / 0% CK** (`has_ck = False`) |
| **Số lượng CLO** | **4 CLO** (`CLO1` 10%, `CLO2` 40%, `CLO3` 30%, `CLO4` 20%) | **4 CLO** (`CLO1` 15%, `CLO2` 50%, `CLO3` 15%, `CLO4` 5% + `AT` 15% ngoài CLO) | **4 CLO** (`CLO1` 40%, `CLO2` 10%, `CLO3` 30%, `CLO4` 20%) | **3 CLO** (`CLO1` 35%, `CLO2` 35%, `CLO3` 30%) |
| **Điểm tối đa từng CLO** | CLO1=`1.0`, CLO2=`4.0`, CLO3=`3.0`, CLO4=`2.0` | CLO1=`1.5`, CLO2=`5.0`, CLO3=`1.5`, CLO4=`0.5` | CLO1=`4.0`, CLO2=`1.0`, CLO3=`3.0`, CLO4=`2.0` | CLO1=`3.5`, CLO2=`3.5`, CLO3=`3.0` |
| **Ánh xạ PLO / PI** | `CLO1→PI6.1(PLO6)`, `CLO2→PI4.1(PLO4)`, `CLO3→PI6.2(PLO6)`, `CLO4→PI6.3(PLO6)` | `CLO1→PI2.2(PLO2)`, `CLO2→PI3.2(PLO3)`, `CLO3→PI4.1(PLO4)`, `CLO4→PI5.3(PLO5)` | `CLO1→PI2.1(PLO2)`, `CLO2→PI2.2(PLO2)`, `CLO3→PI2.3(PLO2*)`, `CLO4→PI6.3(PLO6)` *(DCCT ghi nhầm PLO3)* | `CLO1→PI2.1(PLO2)`, `CLO2→PI2.2(PLO2)`, `CLO3→PI6.3(PLO6)` |
| **Cột điểm gốc (Đầu vào)** | **8 cột (thang 10)**: `AT`(20%), `CW1`(10%), `CW2`(10%), `EXAM`(10%), `PRE_TC1`(15%), `PRE_TC2`(15%), `PRE_TC3`(10%), `PRE_TC4`(10%) | **7 cột (thang 10)**: `AT`(15%), `CW`(15%), `EXAM`(20%), `PRE_TC1`(25%), `PRE_TC2`(5%), `PRE_TC3`(10%), `PRE_TC4`(10%) | **7 cột hỗn hợp**: QT thang 10 (`AT` 20%, `CW` 15%, `MID` 15%) + CK **cộng gộp** (`BAI1` max 2.0, `BAI2` max 3.0, `BAI3` max 2.0, `BAI4` max 3.0) | **7 cột (thang 10)**: `AT`(30%), `TH1`(10%), `TH2`(10%), `TH3`(15%), `TH4`(10%), `TH5`(15%), `TH6`(10%) |
| **Quy tắc tách 1-nhiều CLO** | Không có (mỗi tiêu chí vào đúng 1 CLO) | `PRE_TC1` (25% HP) → `20% CLO2` + `5% CLO4` | `CW`(15%) → `5% CLO1 + 5% CLO2 + 5% CLO3`; `MID`(15%) → `10% CLO1 + 5% CLO3`; `BAI1` → `0.25*B1 CLO1 + 0.25*B1 CLO3`; `BAI2` → `(1/3)*B2 CLO1 + (1/6)*B2 CLO2`; `BAI3` → `0.25*B3 CLO1 + 0.25*B3 CLO3`; `BAI4` → `(1/6)*B4 CLO1 + (1/3)*B4 CLO3` | Không có (`TH1..3 → CLO1`, `TH4..6 → CLO2`, `AT → CLO3`) |
| **Quy tắc làm tròn** | `QT, CK`: `MROUND(..., 0.5)`; `BM05a HP`: `ROUND((QT+CK)/2, 1)`; `TongHop_CLO HP`: `MROUND(..., 0.5)` | `QT, CK`: `MROUND(..., 0.5)`; `HP`: `ROUND((QT+CK)/2, 1)` | `QT`: `MROUND(E*0.4+F*0.3+G*0.3, 0.5)`; `CK`: `SUM(Bài 1..4)`; `HP`: `ROUND((QT+CK)/2, 1)` | `QT = MROUND(E*0.3 + L, 0.5)` (với `L` là tổng trọng số `70%` của 6 buổi TH) |
| **Dữ liệu thực tế `data_GV`** | **10 SV** (`Input_CMP6086` + Golden `CMP6086_BM_QT06_TinhCLO`), tách Họ và Tên | **29 SV** (`CMP1048_Tinh diem CLO`), Họ và tên gộp 1 cột, **1 SV `'V'`** (`2386400030`) | **51 SV** (`(2026) COS120-QT - LT CTDL &GT 25DTHB3.xlsx`), 6 sheet | **25 SV** (`(2026) COS321-TH CTDL&GT_25DTHD1.xlsx`), **4 SV `'V'`** (`1911061715`, `25800600980`, `25800600743`, `2280603595`) |
| **Bất thường đặc trưng đã phát hiện** | Làm tròn kép `8.8` vs `9.0` (`Lệch -0.25` tại SV `26806400002`); `9.17` vs `9.5` (`Lệch -0.33` tại `26806400004`) | `AT` (15%) ngoài 4 CLO; `PRE_TC1` tách đôi CLO2 & CLO4; dòng 23 vắng `'V'` toàn phần | Sheet `Điểm thi CK` copy-paste header `BẢNG ĐIỂM QUÁ TRÌNH` & `Lớp: 25DTH`; `Bài 1..4` không tách ý nhỏ; DCCT ghi nhầm `PLO3` cho `PI2.3` | Công thức `L10` tráo trọng số `I10*0.15 + J10*0.1` ngược với header `I8=10%, J8=15%`; chỉ có 3 CLO; 4 dòng `'V'` |

---

## 5. Kiến trúc Zero-Template Universal Schema Auto-Discovery (Cho Mọi Môn Học Bất Kỳ)

Để giải quyết dứt điểm bài toán khi giảng viên đưa vào một môn học hoàn toàn mới (khác mã môn, khác số cột điểm, khác số lượng `CLO` từ `2..6+`, khác tỷ trọng `QT/CK` như `40/60`, `30/70`, `50/50` hoặc `100% QT`) mà không cần lập trình viên hay giảng viên tạo/lưu mẫu từ trước:

1. **Tự động Suy luận Cấu trúc Đa tầng (`universal_inferrer.py`)**:
   - **Ưu tiên 1 — Tài liệu Đề cương / Rubric PDF & Word (`doc_parser.py`)**: Trích xuất mã/tên học phần, tỷ trọng `QT/CK`, danh sách `CLO1..CLOn` và ánh xạ `PLO/PI` từ `.pdf`/`.docx`/`.txt` trong gói `.zip`.
   - **Ưu tiên 2 — Ngữ nghĩa Tiêu đề Bảng điểm Excel**: Phân loại vai trò sheet (`QT`, `CK`, `COMBINED`), định vị động hàng tiêu đề & cột MSSV/Họ tên, nhận diện `%` trọng số tiêu đề và chế độ cộng gộp điểm thành phần (`additive`, ví dụ `(3.0đ)` + `=SUM(...)`).
   - **Ưu tiên 3 — Suy luận ngược Công thức Excel (`data_only=False`)**: Mở rộng tuyến tính công thức ở cột Tổng để trích xuất hệ số thực nhân (`=D3*0.3+E3*0.7`) khi tiêu đề không ghi `%`, đồng thời kích hoạt `FORMULA_ANOMALY` nếu tiêu đề `%` mâu thuẫn với công thức Excel.
2. **Dynamic Course Registry & Recalculate Pipeline (`course_meta` SQLite + API Gateway)**:
   - Quy tắc suy luận tự động được lưu động vào SQLite (`POST/PUT /api/v1/courses`), hỗ trợ xem trước & chỉnh sửa trực quan qua **Universal Auto-Infer Wizard** (Web WDS) và tính toán lại tức thì (`POST /api/v1/batches/{batch_id}/recalculate`) với độ chính xác `Decimal` (`ROUND_HALF_UP`).
   - Toàn bộ Exporters (`BM04`, `BM05a,b`, `BM06`, `TinhDiemCLO`, DOCX) tự co giãn theo `N` CLO và `qt_weight/ck_weight` động, giữ nguyên 100% độ chuẩn Golden trên `CMP6086`, `CMP1048`, `COS120` và `COS321`.
