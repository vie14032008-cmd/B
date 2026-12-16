# HUTECH (DKC) QT06 CLO Automation Platform — Cổng ĐBCL & Tự động hóa Đánh giá Chuẩn Đầu Ra Học Phần

> **HUTECH IT Got Talent · Bảng B** — Tự động hóa toàn bộ quy trình **QT06/ĐBCL** tại Trường Đại học Công nghệ TP.HCM (**HUTECH · Mã trường `DKC`**) từ Đề cương chi tiết (DCCT), Rubric, Chuẩn đầu ra Chương trình (PLO/PI) và Bảng điểm giảng viên đến trọn bộ **8 biểu mẫu chuẩn hóa** (`5 .xlsx + 2 .docx + 1 .pdf`: `TinhDiemCLO`, `BM02b`, `BM04`, `BM05a,b`, `BM06`, `Rubric.docx`, `So_theo_doi_KTDG.docx`, `[CODE]_Rubric_HP.pdf`), kèm đối soát truy vết tận ô nguồn và **Kiến trúc AI Lai Thực thụ (Hybrid Real AI)**.
>
> **Demo trực tiếp (Render Free):** https://qt06-clo-demo.onrender.com/ *(hỗ trợ đăng nhập 1 chạm 4 cấp: Giảng viên · Trưởng Bộ môn · Phòng ĐBCL; lần đầu truy cập sau 15 phút nghỉ chờ ~1 phút khởi động)*.

---

## 1. Tính năng Nổi bật & Học phần Hỗ trợ

- **Universal Zero-Template Schema Auto-Discovery (Mọi môn học bất kỳ)**: Không phụ thuộc mẫu lưu cứng! Giảng viên nạp bất kỳ bảng điểm `.xlsx` hoặc gói `.zip` của môn mới (số CLO `2..6+`, tỷ trọng `40/60`, `30/70`, `50/50` hoặc `100% QT`, thang 10 hoặc cộng gộp `additive`) với chế độ `AUTO` hoặc **Universal Auto-Infer Wizard** để tự suy luận cấu trúc, kiểm tra bất thường công thức, chỉnh trọng số và xuất trọn bộ 8 tệp QT06 chuẩn.
- **Kiểm chứng 100% Golden Cell-by-Cell trên 4 bộ học phần thực tế**:
  - **`CMP6086`** (*Nhập môn ngành Khoa học dữ liệu*, 10 SV, lớp `26DKHA1`): **40/40 ô CLO & 10/10 điểm HP `MROUND(0.5)` khớp 100%** (tỷ lệ đạt CLO1–4: `9/10, 10/10, 9/10, 10/10`), phát hiện lệch làm tròn kép `ROUND(..., 1)` vs `MROUND(..., 0.5)`.
  - **`CMP1048`** (*Mạng xã hội*, 29 SV, lớp `23DKHA1`): **116/116 ô CLO & 28/28 điểm HP dự thi khớp 100%**, xử lý `AT` (15%) ngoài 4 CLO, `PRE_TC1` (25%) tách đôi `20% CLO2 + 5% CLO4`, và trạng thái vắng `'V'`.
  - **`COS120`** (*Cấu trúc dữ liệu & Giải thuật*, 51 SV, lớp `25DTHB3`): QT (50%) + CK cộng gộp `Bài 1..4` phân bổ theo `Khung de thi 2026.txt`, cảnh báo sheet CK copy-paste header QT và phủ `51/51` MSSV trên `BM05a`/`BM05b`.
  - **`COS321`** (*Thực hành CTDL & Giải thuật*, 25 SV, lớp `25DTHD1`): 100% QT, `BM06` tự sinh động **3 CLO**, xử lý 4 SV vắng `'V'`, và **tự động phát hiện lỗi công thức Excel `Mẫu_bảng_điểm!L10` tráo trọng số `I10/J10` (`FORMULA_ANOMALY`)**.
- **Tính toán chuẩn `Decimal` (`ROUND_HALF_UP`), Kiến trúc Hybrid Polyglot (C# 13 / .NET 9 + Python) & Xuất 8/8 Tệp Chuẩn Mẫu ĐBCL**:
  - Ở chế độ Docker Compose (`distributed`), **`clo-engine-service (:8002)` chạy bằng C# 13 / .NET 9** (`128-bit decimal` `MidpointRounding.AwayFromZero`, zero NuGet packages, đọc chung SSoT `builtin_course_presets.json`), đạt **`12.21 ms` cho 1.000 SV** (**nhanh gấp `7.43×`** Python `90.74 ms`, với **`0 / 1.000` sai lệch**). Chế độ `embedded` dùng Python `engine.py` + `qt06_rules.py` tương đương toán học 100%.
  - Tự động gỡ bỏ `_external_links`, xóa dòng dữ liệu mẫu thừa, bảo toàn toàn bộ ô gộp khung chuẩn `Mẫu.zip` (`BM04` **`35/35` merges**, `BM05b` **`212/213` merges + 3 biểu đồ tự động dịch dòng dữ liệu**, `BM06` **`12` merges/sheet**), bổ sung biểu đồ đạt CLO trên `TinhDiemCLO`, nâng Bảng 1 Rubric lên **6 cột** kèm mô tả 4 mức chuyên biệt theo từng loại tiêu chí (`rubric_descriptors.py`), `Sổ theo dõi` nhóm QT/CK + tiêu đề 2 dòng gộp (`BM03a/QT08/ĐT`), gắn Logo HUTECH & Hình 1, **tự động nhúng chẩn đoán AI định lượng (Rủi ro, Z-score & Tương quan Pearson) vào mục Phân tích cải tiến**, và xuất gói `{CODE}_BM_QT06_TinhCLO.zip` sạch tuyệt đối (**`0` `__MACOSX` / `.DS_Store` / `._*`**).
  - Chuẩn hóa giải mã tên tệp trong gói `.zip` tiếng Việt CP437→UTF-8 + NFC (chấm dứt lỗi vỡ font mojibake) và lọc sạch rác macOS/Windows khi đọc đầu vào.
- **Nhận diện Thể chế HUTECH (`DKC`) & Danh mục 59 Ngành Đào tạo**:
  - Tích hợp **Logo HUTECH chính thức** (`343×119` PNG, nhúng tĩnh Base64 trong Web bundle `frontend-web/src/assets/hutech-logo.png`, đóng gói sẵn trong Flutter `mobile-flutter/assets/images/hutech_logo.png` và Export `services/shared/assets/hutech_logo.png`).
  - Đồng bộ **0 sai khác** toàn hệ thống: **59 mã ngành chính quy 7 chữ số Bộ GD&ĐT**, **16 tiền tố học phần**, **28 học phần tham chiếu** (`/api/v1/catalog/*`), kèm tài liệu kiến trúc mở rộng Cổng Học vụ & ĐBCL toàn trường (`40,000+` SV).
- **Xác thực, Tự đăng ký & Cô lập Dữ liệu 4 Tầng (`NFR01`)**:
  - Lưu tài khoản bền vững SQLite (`PBKDF2-HMAC-SHA256`), hỗ trợ **Tự đăng ký** (`POST /api/v1/auth/register`) chọn đúng **Khoa/Viện & Bộ môn**, đăng nhập nhanh 1 chạm theo vai trò, và cô lập lịch sử nghiêm ngặt: **Giảng viên** (`owner_username`) ↔ **Trưởng Bộ môn** (`department_code`) ↔ **Ban Chủ nhiệm Khoa** (`faculty_code`) ↔ **Phòng ĐBCL Trường** (`DKC`).
- **Kiến trúc AI Lai Thực thụ — Hybrid Real AI (`services/shared/ai_analytics.py` + `services/agent-service/llm_engine.py`)**:
  - **Tầng 1 — AI/ML Thống kê chạy nội bộ (<5 ms, không cần API key)**: phân nhóm rủi ro 3 mức (`Nguy cơ cao` / `Cần theo dõi` / `An toàn`, thang điểm `0–100`), phát hiện điểm lệch QT–CK & ngoại lai `modified Z-score`, tính tương quan **Pearson `r`** giữa từng tiêu chí và điểm HP (`GET /api/v1/batches/{id}/ai-insights`), hiển thị ngay trên tab *Kết quả CLO* và tự động chèn vào Word `Sổ theo dõi`.
  - **Tầng 2 — Trợ lý AI dùng LLM thật miễn phí (Gemini / Groq Function-Calling)**: chỉ cần gắn `GEMINI_API_KEY` (Google AI Studio) hoặc `GROQ_API_KEY` (Groq) để kích hoạt hội thoại nhiều lượt tự gọi 8 công cụ kiểm toán QT06 — trả lời tự nhiên mọi câu hỏi mở (soạn email nhắc nhở SV, lập giáo án phụ đạo, phân tích nguyên nhân rớt CLO) dựa trên 100% số liệu thật, kèm render Markdown đẹp và nút **Sao chép** 1 chạm.
- **Đa nền tảng với UX Luồng 3 Bước & Độ trễ Tối ưu**:
  - **Web WDS (`frontend-web/`)**: React 18 + TypeScript + Vite + `@wix/design-system`, luồng làm việc tinh gọn **3 bước** (`1. Nhập & Tính điểm` → `2. Kết quả & Xuất 8 file` → `3. Trợ lý AI`), vạch mốc dọc **70%** trên thanh CLO, biểu đồ cột **9 mức điểm chữ (`A` → `F`)**, nút **"Đi tới dòng lệch"**, cột MSSV ghim cố định (`sticky`), vùng bấm `44px` trên màn cảm ứng và `prefers-reduced-motion`.
  - **Flutter Mobile (`mobile-flutter/`)**: MVVM + Repository, tự thích ứng 3 ngưỡng Material 3 (`Compact <600`, `Medium 600–839`, `Expanded >=840dp`) với **0 ms độ trễ mạng ở tầng layout**, `?view=mobile` + GZip + `ETag 304` + Isolate `compute()`.

---

## 2. Cấu trúc Kho mã nguồn

```text
B/
├── docs/
│   ├── BA_System_Analysis_QT06.md                      # Kiểm toán BA, Pain Points AS-IS/TO-BE, BABOK Matrix, 4-Course Matrix
│   ├── Architecture_Microservices_Mobile_Latency.md      # Kiến trúc Microservices & giải đáp cơ chế màn hình + độ trễ Mobile/Web
│   ├── API_CONTRACT.md                                # Đặc tả chi tiết 20+ REST/SSE endpoints của API Gateway (gồm Auth & Catalog)
│   ├── HUTECH_University_Portal_Architecture_Analysis.md # Kiến trúc mở rộng thành Cổng Học vụ & ĐBCL toàn trường HUTECH (DKC)
│   ├── HUTECH_Majors_and_Courses_Catalog.md            # Danh mục 59 mã ngành MOET 7 số, 16 tiền tố HP & quy tắc CLO–PLO HUTECH
│   ├── Coding_Standards_and_Polyglot_Architecture.md   # Chuẩn Clean Code, kiến trúc Polyglot (.NET 9 + Python + TS + Dart) & Benchmark 1K SV
│   └── Verification_Evidence_Report.md                # Báo cáo bằng chứng kiểm thử độc lập, đối chiếu Golden & Benchmark .NET 9
├── services/                                     # Hybrid Polyglot Microservices (.NET 9 + FastAPI + Vercel Eve Agent)
│   ├── shared/                                   # DTOs, SSoT builtin_course_presets.json, qt06_rules.py, hutech_catalog.py, SQLite & Logo
│   ├── api-gateway/                              # Cổng :8000 (JWT, PBKDF2 Auth, 4-Tier RBAC, GZip, ETag, SSE)
│   ├── ingestion-service/                        # Cổng :8001 (Rust python-calamine fast_excel.py, ZIP/PDF/DOCX song song, Universal Inferrer)
│   ├── clo-engine-service/                       # Cổng :8002 Embedded Parity (Python Decimal engine.py + qt06_rules.py)
│   ├── clo-engine-service-dotnet/                # Cổng :8002 Docker Compose (C# 13 / .NET 9 128-bit decimal engine)
│   ├── export-service/                           # Cổng :8003 (5 XLSX giữ merge & chart + 2 DOCX/PDF rubric_descriptors.py + 8-file ZIP)
│   ├── agent-service/                            # Cổng :8004 (Trợ lý AI QT06 với 7 deterministic tools theo vai trò)
│   └── eve-agent/                                # Vercel Eve filesystem-first agent skills & tools
├── frontend-web/                                 # React 18 + TS + Vite + Wix Design System + Dockerfile + nginx.conf
├── mobile-flutter/                               # Flutter Cross-Platform (Android / iOS / Web)
├── Project/                                      # Django Core monolith gốc (tham chiếu + chứa excel_templates/)
├── sample_data/                                  # Điểm mount mặc định cho Docker khi không có ../data_GV
├── tests/                                        # 20 Pytest (E2E, RBAC, AI roles, Catalog, Branding, Universal, .NET 9 Parity)
├── docker-compose.yml                            # Triển khai trọn gói 6 container (Web + Gateway + 4 Microservices)
├── requirements.txt                              # Danh sách thư viện Python cho chạy cục bộ / kiểm thử
├── .env.example                                  # Mẫu cấu hình biến môi trường
├── .dockerignore                                 # Tối ưu Docker build context
└── .gitignore
```

---

## 3. Hướng dẫn Cài đặt & Chạy Hệ thống

### Cách 1 (Khuyên dùng): Chạy trọn bộ 1-lệnh bằng Docker Compose

Docker Compose đã đóng gói **đầy đủ cả 6 container** (Web Portal qua Nginx + API Gateway + 4 Microservices xử lý Ingestion, CLO Engine, Export Excel/Word/PDF kèm font tiếng Việt `fonts-liberation`, AI Agent) và tự động tạo volume bền vững lưu SQLite (`qt06_data`).

```bash
# 1. Clone repo về máy mới
git clone https://github.com/nhocacquyf1-svg/B.git
cd B

# 2. (Tùy chọn) Tạo file .env từ mẫu nếu muốn đổi cổng, mật khẩu hoặc trỏ DATA_GV_HOST_DIR
cp .env.example .env    # Trên Windows PowerShell: Copy-Item .env.example .env

# 3. Khởi dựng và chạy toàn bộ hệ thống (6 container)
docker compose up --build
```

Sau khi các healthcheck chuyển sang `healthy`:
- **Truy cập Web Portal chính**: mở trình duyệt tại **`http://localhost:4173`** (Nginx phục vụ React/WDS và tự động proxy `/api/*`, SSE `/api/v1/events/stream`, `/health` về `api-gateway:8000`).
- **Tài liệu Swagger OpenAPI**: **`http://localhost:8000/docs`**.

#### Bảng 6 Container & Cổng mặc định trong `docker-compose.yml`

| Service / Container | Cổng Host → Container | Vai trò | Healthcheck / Volume |
| :--- | :--- | :--- | :--- |
| `frontend-web` | `4173` (`${WEB_PORT}`) → `80` | Web WDS (Nginx + SPA + SSE/API proxy) | Phụ thuộc `api-gateway` healthy |
| `api-gateway` | `8000` (`${GATEWAY_PORT}`) → `8000` | JWT Auth, 4-Tier RBAC, SSE, điều phối `distributed` | `GET /health` · `qt06_data` |
| `ingestion-service` | `8001` → `8001` | Đọc XLSX/ZIP, giải mã UTF-8 NFC, suy luận tự động | `GET /health` · `:ro` `/data_GV` |
| `clo-engine-service` | `8002` → `8002` | Tính CLO/QT/CK/HP bằng **C# 13 / .NET 9** (`128-bit decimal`, `AwayFromZero`) | `GET /health` |
| `export-service` | `8003` → `8003` | Xuất 8 tệp (`5 XLSX + 2 DOCX + 1 PDF`, kèm font Linux) | `GET /health` |
| `agent-service` | `8004` → `8004` | Trợ lý AI QT06 (7 tool theo vai trò) | `GET /health` · `qt06_data` |

#### Các lệnh quản trị Docker thường dùng

```bash
docker compose ps                 # Xem trạng thái 6 container và healthcheck
docker compose logs -f api-gateway export-service   # Xem log thời gian thực
docker compose down               # Dừng hệ thống (giữ lại dữ liệu SQLite trong qt06_data)
docker compose down -v            # Dừng và xóa sạch volume SQLite để reset dữ liệu về mặc định
```

---

### Cách 2: Cài đặt & Chạy thủ công trên máy cá nhân (Không dùng Docker)

#### A. Backend Python + API Gateway (`:8000` — Chế độ `embedded`)

Yêu cầu: **Python 3.11 hoặc 3.12**. Chế độ mặc định `SERVICE_MODE=embedded` chạy toàn bộ 4 service + gateway trong 1 tiến trình duy nhất rất nhẹ.

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# (Tùy chọn) Nếu có thư mục data_GV bên ngoài để dùng nút Demo 4 môn thật:
# $env:DATA_GV_DIR="D:\duong_dan_toi\data_GV"

cd services\api-gateway
..\..\.venv\Scripts\uvicorn.exe main:app --host 127.0.0.1 --port 8000 --reload
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# (Tùy chọn) export DATA_GV_DIR="/path/to/data_GV"
cd services/api-gateway
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

#### B. Web Showcase & Lecturer Workspace (`frontend-web/` — `:5173` hoặc `:4173`)

Yêu cầu: **Node.js 18+ / 20+**. Vite đã cấu hình sẵn proxy `/api` và `/health` → `http://127.0.0.1:8000` cho cả `dev` lẫn `preview`.

```bash
cd frontend-web
npm install

# Chạy chế độ dev (http://localhost:5173)
npm run dev

# Hoặc build production & xem bản tối ưu (http://localhost:4173)
npx tsc --noEmit
npm run build
npm run preview -- --host 127.0.0.1 --port 4173
```

#### C. Ứng dụng Di động Flutter (`mobile-flutter/` — Android / iOS / Web)

```bash
cd mobile-flutter
flutter pub get

# Chạy trên Web / Emulator / Thiết bị thật
# Gateway mặc định: 10.0.2.2:8000 (Android Emulator) hoặc 127.0.0.1:8000 (Web/iOS)
flutter run
```

#### D. Django Core Monolith (`Project/` — Phiên bản Tham chiếu Gốc)

```bash
cd Project
python manage.py migrate
python manage.py seed_courses
python manage.py runserver 127.0.0.1:8080
```

---

## 4. Biến Môi trường & Dữ liệu Mẫu (`data_GV`)

Sao chép `.env.example` thành `.env` để tùy biến:

| Biến môi trường | Mặc định | Ý nghĩa |
| :--- | :--- | :--- |
| `WEB_PORT` / `GATEWAY_PORT` | `4173` / `8000` | Cổng mở ra máy host cho Web Portal và API Gateway |
| `SERVICE_MODE` | `distributed` (Docker) / `embedded` (Local) | `distributed` gọi HTTP tới 4 container `8001–8004`; `embedded` chạy trong 1 tiến trình |
| `QT06_JWT_SECRET` | khóa dev mặc định | Chuỗi ký JWT (`>= 32` ký tự, **bắt buộc đổi** khi triển khai production) |
| `QT06_DEMO_PASS` / `QT06_ADMIN_PASS` | `demo1234` / `admin1234` | Mật khẩu khởi tạo cho các tài khoản mẫu HUTECH |
| `QT06_DB_PATH` | `/app/services/data/qt06_platform.db` | Đường dẫn file SQLite lưu user, khóa học tùy biến & đợt nhập điểm |
| `DATA_GV_HOST_DIR` / `DATA_GV_DIR` | `./sample_data` → `/data_GV` | Thư mục chứa 4 bộ hồ sơ giảng viên thật (`Input_CMP6086.zip`, `Input_COS120...zip`, ...) |
| `QT06_TEMPLATES_DIR` | `/app/Project/excel_templates` | Thư mục chứa 4 biểu mẫu Excel gốc (`BM02b`, `BM04`, `BM05a,b`, `BM06`) |
| `UVICORN_WORKERS` / `GATEWAY_WORKERS` | `2` / `1` | Số worker Uvicorn cho `ingestion`/`export` và Gateway |
| `GATEWAY_LIMIT_CONCURRENCY` | `500` | Giới hạn kết nối đồng thời tại API Gateway (`backlog=2048`) |
| `QT06_MAX_CONCURRENT_INGEST` / `_EXPORT` | `8` / `6` | Semaphore giới hạn tác vụ nặng chạy song song tránh tràn RAM |
| `QT06_EXPORT_CACHE_MB` / `QT06_MAX_UPLOAD_MB` | `64` / `30` | Giới hạn bộ nhớ LRU Cache gói xuất (`64 MB`) và cỡ upload (`30 MB`) |

> **Lưu ý về dữ liệu điểm sinh viên (`data_GV`)**: Thư mục `data_GV/` không được đẩy lên GitHub để bảo vệ dữ liệu cá nhân. Khi mới clone repo, chức năng **Upload trực tiếp file `.xlsx` / `.zip` bất kỳ** (kể cả chế độ *Zero-Template Auto-Detect*) hoạt động bình thường **100%**. Nếu bạn sở hữu bộ `data_GV` để chạy nút *Demo 4 môn* hoặc test Golden, hãy đặt `DATA_GV_HOST_DIR=/duong/dan/toi/data_GV` trong `.env` (hoặc `export DATA_GV_DIR=...`).

---

## 5. Tài khoản Mẫu theo 4 Cấp Quản lý & Tự đăng ký (`NFR01`)

Ngoài tính năng **Tự đăng ký tài khoản** trực tiếp trên Web/Mobile (`POST /api/v1/auth/register`), hệ thống chuẩn bị sẵn **7 tài khoản mẫu** đại diện cho 4 cấp quản trị HUTECH:

| Tài khoản | Mật khẩu | Vai trò (`role`) | Khoa / Bộ môn | Phạm vi dữ liệu & Học phần |
| :--- | :--- | :--- | :--- | :--- |
| `gv_cmp6086` | `demo1234` | **Giảng viên** (`lecturer`) | `CNTT` / `BM_KHDL` | Chỉ xem lớp do mình tải lên · `CMP6086` |
| `gv_cmp1048` | `demo1234` | **Giảng viên** (`lecturer`) | `CNTT` / `BM_KHDL` | Chỉ xem lớp do mình tải lên · `CMP1048` |
| `gv_cos120` | `demo1234` | **Giảng viên** (`lecturer`) | `CNTT` / `BM_KHMT` | Chỉ xem lớp do mình tải lên · `COS120`, `COS321` |
| `tbm_khdl` | `demo1234` | **Trưởng Bộ môn** (`dept_head`) | `CNTT` / `BM_KHDL` | Toàn bộ lớp thuộc `BM_KHDL` (`CMP6086`, `CMP1048`) |
| `tbm_khmt` | `demo1234` | **Trưởng Bộ môn** (`dept_head`) | `CNTT` / `BM_KHMT` | Toàn bộ lớp thuộc `BM_KHMT` (`COS120`, `COS321`) |
| `khoa_cntt` | `demo1234` | **Ban Chủ nhiệm Khoa** (`faculty_admin`) | `CNTT` / `ALL` | Toàn bộ lớp & bộ môn thuộc Khoa CNTT |
| `admin` | `admin1234` | **Phòng ĐBCL / Admin** (`admin`) | `HUTECH` / `ALL` | Toàn trường `DKC` (`CMP6086`, `CMP1048`, `COS120`, `COS321` + mọi môn tùy chỉnh) |

---

## 6. Chạy Toàn bộ Bộ Kiểm thử (Verification Suites)

```bash
# 1. Microservices Pytest (20 test: 4-course Golden, Auth/RBAC, AI roles, Catalog, Logo PDF/DOCX, Universal, .NET 9 Parity & 1K SV Benchmark)
# Nếu chạy bộ Golden 4 môn, đặt thêm DATA_GV_DIR=/duong/dan/data_GV
pytest -v tests/

# 2. Django Core Tests (7 test)
python Project/manage.py test outcomes -v 2

# 3. Web WDS Type-check & Production Build
cd frontend-web && npx tsc --noEmit && npm run build

# 4. Flutter Static Analyze & 15 Widget/Logic Tests (5 kích thước màn hình)
cd mobile-flutter && flutter analyze && flutter test
```

---

## 7. Khắc phục Sự cố Thường gặp (Troubleshooting)

- **Bấm nút Demo báo `404 Không tìm thấy tệp demo`**: Do biến `DATA_GV_DIR` (hoặc `DATA_GV_HOST_DIR`) chưa trỏ tới bộ dữ liệu `data_GV`. Hãy dùng nút **Tải lên file `.xlsx` / `.zip`** của bạn hoặc cấu hình đường dẫn `data_GV` trong `.env`.
- **Trùng cổng `4173` hoặc `8000`**: Đổi `WEB_PORT=8088` hoặc `GATEWAY_PORT=18000` trong file `.env` rồi chạy lại `docker compose up --build`.
- **Chạy `flutter test` trên máy Windows công ty có HTTP Proxy gặp lỗi `403 Forbidden` khi mở WebSocket local**: Xóa proxy cho loopback trước khi chạy test:
  ```powershell
  $env:NO_PROXY="localhost,127.0.0.1,::1"; $env:HTTP_PROXY=""; $env:HTTPS_PROXY=""; flutter test
  ```
- **Xuất PDF trên Linux/Docker**: `services/export-service/Dockerfile` và `services/api-gateway/Dockerfile` đã cài sẵn `fonts-liberation` và `pdf_exporter.py` tự động ánh xạ sang `LiberationSerif` / `LiberationSans` để giữ đầy đủ dấu tiếng Việt trên Linux.

---

## 8. Tối ưu Hiệu năng & Chịu tải 100–1.000 Giảng viên Đồng thời

Hệ thống được tối ưu đồng bộ từ đọc tệp đầu vào, xử lý đồng thời ở Gateway/Database, xuất gói ZIP cho đến Web SPA & Nginx để không bị đơ hoặc khóa DB vào tuần cao điểm nhập điểm cuối kỳ:

- **Đầu vào tốc độ cao & an toàn RAM (`ingestion-service`)**: Đọc giá trị Excel bằng **`python-calamine` (lõi Rust)** qua `fast_excel.py`, mở kiểm tra công thức **lười (lazy)** riêng cho `COS120`/`COS321`, đọc PDF/DOCX đính kèm song song (`ThreadPoolExecutor`), kèm rào chống ZIP-bomb (`30 MB` nén / `100 MB` giải nén / tối đa `200` mục).
- **SQLite WAL Chịu tải Đa người dùng (`services/shared/db.py`)**: Chạy `init_db()` **đúng 1 lần** (`_INIT_LOCK`), tách kết nối `read_only=True`, bật `PRAGMA busy_timeout = 10000`, `synchronous = NORMAL`, `executemany()` và **5 Composite Index** cho phân quyền RBAC.
- **API Gateway Non-blocking & Chống tính trùng (`services/api-gateway/main.py`)**: Đưa toàn bộ đọc/xuất/tính toán khỏi Event Loop bằng `asyncio.to_thread` + Semaphore giới hạn tải; tái sử dụng connection pool `httpx.AsyncClient`; **Singleflight** gộp hàng chục yêu cầu tải cùng 1 ZIP thành **1 lần dựng duy nhất**; **Bounded LRU Export Cache (`64 MB`) + `ETag 304`**; **Scoped SSE** theo Khoa/Bộ môn/GV (triệt tiêu bão tải lại *Thundering Herd*) và sliding-window rate limiting.
- **Web Không Giật/Lag & Edge Scaling (`frontend-web/`, `nginx.conf`, `docker-compose.yml`)**: Tách chunk Vite (`index-*.js` giảm từ `828.64 kB` → **`107.39 kB`**, gzip **`39.83 kB`**), `React.lazy` 4 Tab phụ, debounce SSE `400 ms` + `AbortController`, khóa bấm đúp nút xuất tệp, phân trang 50 SV/trang trên bảng kết quả, Nginx `gzip` + `keepalive 64` + `limit_req`/`limit_conn`, và `mem_limit` từng container.

| Chỉ số đo kiểm chứng thực tế | Trước tối ưu | Sau tối ưu | Ghi chú |
|---|---:|---:|---|
| Đọc `Input_CMP6086.zip` / `COS321` / `COS120` | `118.4` / `422.2` / `645.6 ms` | **`58.2` / `224.9` / `417.5 ms`** | Nhanh `1.55× – 2.0×` |
| **50 GV tải CÙNG 1 ZIP `COS120` đồng thời** | ~`67s` (dựng 50 lần) | **`1,315.7 ms` tổng** | Singleflight (`1 MISS + 23 COALESCED + 26 HIT`) |
| Tải lại gói ZIP (Cache HIT / `ETag 304`) | `1,342.8 ms` | **`4.03 ms` / `3.27 ms`** | Nhanh `> 330×` |
| **100 GV thao tác đồng thời** (220 ops hỗn hợp) | Dễ nghẽn loop & lock DB | **`1.93s`**, **`0` lỗi** | Có 10 upload ZIP + 100 list + 100 detail + 10 ZIP |
| **Đợt bùng nổ 1.000 request** (`concurrency=150`) | Chưa kiểm chứng | **`1,000/1,000 OK`** (`155.5 req/s`) | **`0` lỗi 5xx**, hoàn tất `6.43s` |
| JS khởi động Web (`index-*.js`) | `828.64 kB` (1 cục) | **`107.39 kB`** (gzip `39.83 kB`) | Nhẹ hơn **`7.7×`** |

> **Lộ trình mở rộng > 1.000 GV ghi điểm đồng thời tại cùng 1 giây**: Chuyển SQLite sang **PostgreSQL**, dùng **Redis** chia sẻ Export Cache + SSE Pub/Sub giữa nhiều replica `api-gateway` và scale ngang container `ingestion-service` / `export-service`.

---

## 9. Tài liệu Kỹ thuật Chi tiết

- [Phân tích Nghiệp vụ & Hệ thống QT06 (BA & 4-Course Matrix)](docs/BA_System_Analysis_QT06.md)
- [Kiến trúc Microservices, Nhận diện Màn hình & Phân tích Độ trễ (Web + Mobile)](docs/Architecture_Microservices_Mobile_Latency.md)
- [Đặc tả Hợp đồng API Gateway (API Contract v1)](docs/API_CONTRACT.md)
- [Báo cáo Bằng chứng Kiểm thử & Benchmark](docs/Verification_Evidence_Report.md)
- [Phân tích Kiến trúc Cổng Học vụ & ĐBCL Toàn trường HUTECH (`DKC`)](docs/HUTECH_University_Portal_Architecture_Analysis.md)
- [Danh mục 59 Ngành Đào tạo (`DKC`) & Hệ thống Học phần HUTECH](docs/HUTECH_Majors_and_Courses_Catalog.md)
- [Chuẩn Clean Code & Kiến trúc Hybrid Polyglot (.NET 9 + Python + TS + Dart)](docs/Coding_Standards_and_Polyglot_Architecture.md)
- [Báo cáo Bằng chứng Kiểm thử Độc lập & Đối chiếu Golden](docs/Verification_Evidence_Report.md)
