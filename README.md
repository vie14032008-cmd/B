# QT06 CLO Automation Platform — Hệ thống Tự động hóa Đánh giá Chuẩn Đầu Ra Học Phần

> **HUTECH IT Got Talent · Bảng B** — Tự động hóa quy trình **QT06/ĐBCL** từ Đề cương chi tiết (DCCT), Rubric, Chuẩn đầu ra Chương trình (PLO/PI) và Bảng điểm giảng viên đến bộ biểu mẫu chuẩn hóa **BM02b, BM04, BM05a,b, BM06, TinhDiemCLO** (Excel) và **Rubric / Sổ theo dõi** (Word), kèm đối soát chênh lệch truy vết tận ô nguồn và Trợ lý AI kiểm toán (`eve-agent`).

---

## 1. Tính năng Nổi bật & Học phần Hỗ trợ

- **Universal Zero-Template Schema Auto-Discovery (Mọi môn học bất kỳ)**: Không còn phụ thuộc template lưu cứng! Giảng viên có thể nạp bất kỳ bảng điểm `.xlsx` hoặc gói `.zip` của môn mới (số CLO `2..6+`, tỷ trọng `40/60`, `30/70`, `50/50` hoặc `100% QT`, chế độ thang 10 hoặc cộng gộp `additive`) với chế độ `AUTO` hoặc **Universal Auto-Infer Wizard** để tự suy luận cấu trúc, kiểm tra bất thường công thức, chỉnh trọng số và xuất hồ sơ QT06 chuẩn.
- **Kiểm chứng 100% Golden trên 4 bộ học phần thực tế**:
  - **`CMP6086`** (*Nhập môn ngành Khoa học dữ liệu*, 10 SV): 8 cột điểm thang 10, phát hiện lệch làm tròn kép `ROUND(..., 1)` vs `MROUND(..., 0.5)`.
  - **`CMP1048`** (*Mạng xã hội*, 29 SV): 7 cột điểm, xử lý `AT` (15%) ngoài 4 CLO, `PRE_TC1` (25%) tách đôi `20% CLO2 + 5% CLO4`, và trạng thái vắng `'V'`.
  - **`COS120`** (*Cấu trúc dữ liệu & Giải thuật*, 51 SV): QT (50%) + CK cộng gộp `Bài 1..4` phân bổ theo `Khung de thi 2026.txt`, cảnh báo sheet CK copy-paste header QT và đối chiếu DCCT/PLO-PI.
  - **`COS321`** (*Thực hành CTDL & Giải thuật*, 25 SV): 100% QT, 3 CLO động trên `BM06`, xử lý 4 SV vắng `'V'`, và **tự động phát hiện lỗi công thức Excel `Mẫu_bảng_điểm!L10` tráo trọng số `I10/J10` (`FORMULA_ANOMALY`)**.
- **Tính toán chuẩn `Decimal` (`ROUND_HALF_UP`)**: Không phụ thuộc cache công thức của Excel; hỗ trợ đối soát 2 giá trị (App vs Excel) với lý do bắt buộc và khóa phiên bản khi chốt (`finalized`).
- **Xuất hồ sơ sạch 100%**: Tự động gỡ bỏ `_external_links` (`M1-MasterPlan_courses`, `TTNT.xlsx`), xóa sạch 30 dòng dữ liệu mẫu dư thừa, co giãn `BM06` theo 3 hoặc 4 CLO.
- **Đa nền tảng với Độ trễ Tối ưu**:
  - **Web WDS (`frontend-web/`)**: React 18 + `@wix/design-system`, CSS `@container`, `dvh`, `viewport-fit=cover`, đồng bộ SSE.
  - **Flutter Mobile (`mobile-flutter/`)**: Kiến trúc MVVM + Repository, tự thích ứng 3 ngưỡng Material 3 (`Compact <600`, `Medium 600–839`, `Expanded >=840dp`) với **0 ms độ trễ mạng ở tầng layout** (`< 2 ms` layout pass), `?view=mobile` + GZip + `ETag 304` + Isolate `compute()`, và `OfflineDemoService` chạy độc lập không cần mạng.

---

## 2. Cấu trúc Kho mã nguồn

```text
B/
├── docs/
│   ├── BA_System_Analysis_QT06.md                 # Kiểm toán BA, Pain Points AS-IS/TO-BE, BABOK Matrix, 4-Course Matrix
│   ├── Architecture_Microservices_Mobile_Latency.md # Kiến trúc Microservices & giải đáp cơ chế màn hình + độ trễ Mobile/Web
│   └── API_CONTRACT.md                           # Đặc tả chi tiết 12 REST/SSE endpoints của API Gateway
├── services/                                     # FastAPI Microservices + Vercel Eve Agent
│   ├── shared/                                   # Pydantic v2 DTOs, 4 Course Presets, SQLite persistence
│   ├── api-gateway/                              # Cổng :8000 (JWT, RBAC, GZip, ETag, SSE, embedded/distributed)
│   ├── ingestion-service/                        # Cổng :8001 (XLSX/ZIP/PDF/DOCX + Formula Anomaly Detector)
│   ├── clo-engine-service/                       # Cổng :8002 (Decimal CLO/QT/CK/HP & Letter Grade engine)
│   ├── export-service/                           # Cổng :8003 (5 XLSX + 2 DOCX + ZIP sạch external links)
│   ├── agent-service/                            # Cổng :8004 (QT06 AI Auditor với 5 typed tools)
│   └── eve-agent/                                # Vercel Eve filesystem-first agent skills & tools
├── frontend-web/                                 # React 18 + TypeScript + Vite + Wix Design System
├── mobile-flutter/                               # Flutter Cross-Platform (Android / iOS / Web)
├── Project/                                      # Django Core monolith gốc (tham chiếu + chứa excel_templates/)
├── scripts/                                      # Script khởi động nhanh trên Windows PowerShell
├── tests/                                        # Kiểm thử E2E trên cả 4 bộ dữ liệu thực tế
├── docker-compose.yml                            # Triển khai distributed microservices
└── .gitignore
```

---

## 3. Hướng dẫn Chạy nhanh (Quickstart)

### A. Microservices + API Gateway (`:8000`)

Chế độ mặc định `SERVICE_MODE=embedded` chạy toàn bộ 4 service + gateway trong 1 tiến trình cực nhẹ trên Windows:

```powershell
# 1. Kích hoạt môi trường ảo có sẵn (.venv)
.\.venv\Scripts\Activate.ps1

# 2. Khởi chạy API Gateway (embedded mode) qua script hoặc uvicorn
.\scripts\start_microservices.ps1
# Hoặc chạy trực tiếp:
# uvicorn services.api-gateway.main:app --host 127.0.0.1 --port 8000 --reload
```

Chế độ phân tán bằng Docker Compose (cổng `8000–8004`):
```powershell
docker compose up --build
```

Chạy bộ kiểm thử E2E cho cả 4 học phần (`CMP6086`, `CMP1048`, `COS120`, `COS321`):
```powershell
.\.venv\Scripts\pytest.exe tests/test_e2e_all_courses.py -v
```

### B. Web Showcase & Lecturer Workspace (`frontend-web/` — Wix Design System)

```powershell
cd frontend-web
$env:npm_config_cache="D:\antigravity\.cache\npm"
npm install
npm run dev
# Mở trình duyệt tại http://localhost:5173 (kết nối API Gateway http://127.0.0.1:8000)
```

Kiểm tra type & build production:
```powershell
npx tsc --noEmit
npm run build
```

### C. Ứng dụng Di động (`mobile-flutter/` — iOS / Android / Web)

```powershell
cd mobile-flutter
$env:PUB_CACHE="D:\antigravity\.cache\pub"
flutter pub get --suppress-analytics --no-version-check

# Chạy trên Web/Emulator/Device (API Gateway: 10.0.2.2:8000 trên Android Emulator, 127.0.0.1:8000 trên Web/iOS)
flutter run --suppress-analytics --no-version-check
```

Chạy phân tích tĩnh & unit/widget test thích ứng 5 kích thước màn hình:
```powershell
flutter analyze --suppress-analytics --no-version-check
flutter test --suppress-analytics --no-version-check
```

### D. Django Core Monolith (`Project/` — Phiên bản Tham chiếu Gốc)

```powershell
cd Project
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py seed_courses
..\.venv\Scripts\python.exe manage.py test outcomes
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8080
```

---

## 4. Tài khoản Demo & Phân quyền (`NFR01`)

| Tài khoản | Mật khẩu | Phạm vi học phần |
| :--- | :--- | :--- |
| `gv_cmp6086` | `demo1234` | `CMP6086` |
| `gv_cmp1048` | `demo1234` | `CMP1048` |
| `gv_cos120` | `demo1234` | `COS120`, `COS321` |
| `admin` | `admin1234` | Tất cả học phần (`CMP6086`, `CMP1048`, `COS120`, `COS321`) |

---

## 5. Tài liệu Kỹ thuật Chi tiết

- [Phân tích Nghiệp vụ & Hệ thống QT06 (BA & 4-Course Matrix)](docs/BA_System_Analysis_QT06.md)
- [Kiến trúc Microservices, Nhận diện Màn hình & Phân tích Độ trễ (Web + Mobile)](docs/Architecture_Microservices_Mobile_Latency.md)
- [Đặc tả Hợp đồng API Gateway (API Contract v1)](docs/API_CONTRACT.md)
