# Chuẩn Mã nguồn (Clean Code) & Kiến trúc Đa ngôn ngữ (Hybrid Polyglot Microservices)

> **Phạm vi tài liệu**: Đặc tả kiến trúc **Hybrid Polyglot Microservices** trên cả 5 ngôn ngữ/runtime của nền tảng **HUTECH QT06 CLO Automation (`DKC`)** — gồm **C# 13 / .NET 9**, **Python 3.12**, **TypeScript / React 18 / Wix Design System**, **Dart / Flutter**, và **SQL / JSON Single Source of Truth (SSoT)** — cùng hệ thống Ngôn ngữ Chung (Ubiquitous Language), Bất biến Nghiệp vụ, Quy tắc Chất lượng Mã nguồn và Kết quả Benchmark 1.000 sinh viên.

---

## 1. Tổng quan Kiến trúc Hybrid Polyglot

Hệ thống áp dụng chiến lược **Polyglot by Strength** (chọn đúng runtime cho từng tầng nghiệp vụ) với một **Single Source of Truth (SSoT)** duy nhất cho quy tắc môn học (`services/shared/builtin_course_presets.json`, `28,715` bytes) và hợp đồng JSON/DTO thống nhất:

```mermaid
flowchart LR
    SSoT["SSoT Config & Rules<br/>services/shared/builtin_course_presets.json (28,715 B)<br/>services/shared/qt06_rules.py ↔ Domain/Qt06DomainRules.cs"]

    subgraph Engines["Lõi Tính Toán Song Song (Zero-Diff Decimal Parity)"]
        NET["C# 13 / .NET 9 (:8002 Docker)<br/>services/clo-engine-service-dotnet/<br/>128-bit decimal (AwayFromZero)<br/>1,000 SV: 12.21 ms server"]
        PY["Python 3.12 (:8002 Embedded)<br/>services/clo-engine-service/engine.py<br/>Decimal (ROUND_HALF_UP)<br/>1,000 SV: 90.74 ms in-process"]
    end

    subgraph Clients["Giao diện Đa Nền Tảng"]
        WEB["TypeScript / React 18 / WDS<br/>frontend-web/src/services/mappers.ts<br/>api.ts · CourseInferWizardModal.tsx"]
        MOB["Dart / Flutter (Material 3)<br/>mobile-flutter/lib/ (MVVM + Repository)<br/>Compact <600 · Medium 600-839 · Expanded >=840dp"]
    end

    SSoT --> NET
    SSoT --> PY
    NET & PY -->|DTO Contract Parity| WEB & MOB
```

### 1.1. C# 13 / .NET 9 (`services/clo-engine-service-dotnet/`) — Engine Hiệu năng Cao (Docker Compose)

Được thiết kế theo kiến trúc phân tầng sạch (`Domain` → `Application` → `API`), chạy trên `net9.0` (`Microsoft.NET.Sdk.Web`), **không phụ thuộc bất kỳ gói NuGet ngoài nào** (`Qt06CloEngine.csproj`), bật `<Nullable>enable</Nullable>`, `<ImplicitUsings>enable</ImplicitUsings>`, và `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>`:

| Tầng | Tệp / Symbol | Trách nhiệm |
| :--- | :--- | :--- |
| **Domain** | `Domain/Qt06DomainRules.cs` (`Qt06DomainRules`) | Chứa toàn bộ hằng số bất biến và hàm thuần 128-bit `decimal` dùng `MidpointRounding.AwayFromZero` (`MroundHalfStep`, `RoundOneDecimal`, `QuantizeFourDecimals`, `ScoreToLetterGrade`, `IsDiscrepant`, `EvaluateCloConclusion`). |
| **Domain** | `Domain/Models.cs` | Bộ `record` bất biến có `[JsonPropertyName]` khớp tuyệt đối Pydantic v2 (`CalculateRequest`, `CalculateResponse`, `CoursePreset`, `AssessmentCriterion`, `CloDefinition`, `ParsedStudentRecord`, `CalculatedStudentDto`, `CloSummaryItem`, `BatchSummaryDto`), bảo đảm an toàn null khi deserialize. |
| **Domain** | `Domain/CoursePresetCatalog.cs` (`CoursePresetCatalog`) | Nạp SSoT từ `builtin_course_presets.json` theo thứ tự `QT06_PRESETS_PATH` → `./builtin_course_presets.json` → `../../services/shared/builtin_course_presets.json`, hỗ trợ alias `COS120_CHECKLIST` và override `CoursePreset` inline cho chế độ Zero-Template. |
| **Application** | `Application/CloCalculationService.cs` (`CloCalculationService`) | Chia nhỏ từng bước tính toán thành các hàm đơn nhiệm (`ComputeComponentScores`, `ComputeCloTotals`, `AppendBm06DualSubscores`, `DetectDiscrepancies`, `SummarizeClassAttainment`), xử lý chính xác `clo_rational_splits` (phân số chính xác như `1/3`, `1/6` của `COS120`) và làm tròn `round(..., 2)` cho `threshold_point` / `average_score`. |
| **API** | `Program.cs` | Minimal API xuất `GET /health` (`runtime: "dotnet-9"`), `GET /courses`, `GET /courses/{courseCode}` (`404` JSON detail nếu thiếu), `POST /calculate` (`404` nếu môn không hợp lệ), tự động gắn header `X-Engine-Runtime: dotnet-9` và `X-Process-Time-Ms`. |
| **Container** | `Dockerfile` | Multi-stage Alpine (`mcr.microsoft.com/dotnet/sdk:9.0-alpine` → `aspnet:9.0-alpine`), copy `builtin_course_presets.json` vào `/app/builtin_course_presets.json`, `EXPOSE 8002`. |

### 1.2. Python 3.12 (`services/shared/qt06_rules.py`, `services/clo-engine-service/engine.py`)

- **Tách chính sách nghiệp vụ (`services/shared/qt06_rules.py`)**: Tập trung toàn bộ hằng số (`QT06_INDIVIDUAL_PASS_RATIO = Decimal("0.60")`, `QT06_CLASS_PASS_RATIO = Decimal("0.70")`, `QT06_DISCREPANCY_TOLERANCE = Decimal("0.001")`, `QT06_HALF_STEP = Decimal("0.5")`, `HUTECH_GRADE_ORDER`, `HUTECH_GRADE_UPPER_BOUNDS`) và hàm thuần (`mround_half_step`, `round_one_decimal`, `quantize_4`, `score_to_letter_grade`, `is_score_discrepant`, `evaluate_clo_conclusion`).
- **Tái cấu trúc Clean Code (`services/clo-engine-service/engine.py`)**: Re-export toàn bộ biểu tượng từ `qt06_rules.py` để giữ tương thích ngược 100%; tách `calculate_student` thành `_compute_component_scores`, `_compute_clo_scores`, `_append_bm06_dual_subscores`, `_detect_score_discrepancies`; khử trùng lặp giữa `calculate_batch` và `recalculate_raw_dict` qua hàm dùng chung `_summarize_class_attainment`.
- **Sinh SSoT (`services/shared/course_presets.py`)**: Hàm `export_builtin_presets_json()` xuất trực tiếp `services/shared/builtin_course_presets.json`, bảo đảm C# `.NET 9` và Python luôn đọc chung một cấu hình gốc.

### 1.3. TypeScript / React 18 / Wix Design System (`frontend-web/`)

- **Tách module đơn trách nhiệm**:
  - `src/services/mappers.ts`: `normalizeCoursePreset`, `toBackendCoursePreset`, `normalizeOrgUnits`.
  - `src/data/offlineOrgUnits.ts`: `OFFLINE_ORG_UNITS` và `OFFLINE_SEEDED_USERS`.
  - `src/services/api.ts`: Giảm tải từ `937` xuống `734` dòng, giữ re-export `OFFLINE_ORG_UNITS` tương thích ngược với `AuthGate.tsx`.
  - `src/components/CourseInferWizardModal.tsx`: Tách Wizard suy luận cấu trúc môn học Zero-Template khỏi `WorkspaceTab.tsx` (giảm `WorkspaceTab.tsx` từ `897` xuống `619` dòng).
- **Tuân thủ Wix Design System**: Import `@wix/design-system/styles.global.css` **duy nhất 1 lần** trong `src/main.tsx`, sử dụng token `SP1..SP6`, không ghi đè CSS token của WDS.

### 1.4. Dart / Flutter (`mobile-flutter/`)

- Kiến trúc **MVVM + Repository + Service** phân tách rõ `lib/domain/models/`, `lib/data/services/`, `lib/data/repositories/`, `lib/ui/core/`, `lib/ui/features/`.
- Thích ứng hình học 3 tầng Material 3 (`Compact < 600dp`, `Medium 600–839dp`, `Expanded >= 840dp`) dựa trên `MediaQuery.sizeOf` + `LayoutBuilder`, zero `RenderFlex overflow` trên cả 5 viewport kiểm thử.

---

## 2. Ngôn ngữ Chung & Bất biến Nghiệp vụ HUTECH (Ubiquitous Language & Invariants)

Mọi ngôn ngữ (C#, Python, TypeScript, Dart) phải giữ nguyên **chính xác từng bit/chữ số thập phân** đối với các bất biến sau:

| Bất biến nghiệp vụ | Giá trị / Quy tắc chuẩn | Python (`qt06_rules.py`) | C# 13 (`Qt06DomainRules.cs`) |
| :--- | :--- | :--- | :--- |
| **Làm tròn thành phần (`QT`, `CK`)** | Bội số `0.5` gần nhất (half-up) | `MROUND(..., 0.5)` / `ROUND_HALF_UP` | `Math.Round(v / 0.5m, 0, MidpointRounding.AwayFromZero) * 0.5m` |
| **Làm tròn điểm Học phần (`HP`)** | `1` chữ số thập phân (half-up) | `ROUND(..., 1)` / `Decimal("0.1")` | `Math.Round(v, 1, MidpointRounding.AwayFromZero)` |
| **Ngưỡng đạt CLO cá nhân** | `60%` điểm tối đa của CLO | `QT06_INDIVIDUAL_PASS_RATIO = Decimal("0.60")` | `IndividualPassRatio = 0.60m` |
| **Ngưỡng đạt CLO cấp lớp (`BM06`)** | `70%` sinh viên lấy mẫu đạt | `QT06_CLASS_PASS_RATIO = Decimal("0.70")` | `ClassPassRatio = 0.70m` |
| **Dung sai phát hiện chênh lệch** | Lệch `> 0.001` so với Excel | `QT06_DISCREPANCY_TOLERANCE = Decimal("0.001")` | `DiscrepancyTolerance = 0.001m` |
| **Thang xếp loại 9 bậc HUTECH (`BM05b`)** | `<3.0 F`, `<4.0 F+`, `<4.8 D`, `<5.5 D+`, `<6.3 C`, `<7.0 C+`, `<7.8 B`, `<8.5 B+`, `>=8.5 A` | `HUTECH_GRADE_UPPER_BOUNDS` | `GradeUpperBounds` (`V` / `isAbsent` → `"F"`) |

---

## 3. Quy tắc Chất lượng Mã nguồn (Clean Code Standards)

1. **Không sử dụng Magic Numbers**: Mọi ngưỡng (`0.60`, `0.70`, `0.001`, `0.5`, ngưỡng điểm chữ) phải đặt thành hằng số có tên tường minh ở tầng Domain (`qt06_rules.py`, `Qt06DomainRules.cs`).
2. **Không trùng lặp logic (DRY)**: Tổng hợp thống kê lớp (`_summarize_class_attainment` / `SummarizeClassAttainment`) và ánh xạ DTO (`mappers.ts`) chỉ viết 1 nơi duy nhất.
3. **Hàm nhỏ, đơn nhiệm, lồng nhau nông (Shallow Nesting)**: Tách luồng tính thành các hàm con (`_compute_component_scores`, `_compute_clo_scores`, `_append_bm06_dual_subscores`, `_detect_score_discrepancies`) với early return.
4. **Tính toán Tài chính / Điểm số bằng Số thập phân chuẩn (`Decimal` / `decimal`)**: Tuyệt đối không dùng `float`/`double` nhị phân cho phép cộng/trừ/làm tròn điểm để tránh lỗi làm tròn IEEE-754 (như `8.75` làm tròn sai thành `8.7` thay vì `8.8`).
5. **Vệ sinh Kho mã nguồn (`.gitignore` & `.dockerignore`)**: Không commit `.venv/`, `__pycache__/`, `*.pyc`, `node_modules/`, `dist/`, `mobile-flutter/build/`, `.dart_tool/`, `services/clo-engine-service-dotnet/bin/`, `services/clo-engine-service-dotnet/obj/`, `services/data/*.db`, `outputs_verified/`.

---

## 4. Benchmark Hiệu năng & Kiểm chứng Tương đương (1.000 Sinh viên — `CMP6086`)

Kiểm thử chéo tự động trong `tests/test_polyglot_dotnet_parity.py` khởi chạy tiến trình `.NET 9 Release` thực tế và đối chiếu từng trường điểm của **Python `engine.py`** với **C# 13 / `.NET 9`** trên cả 4 môn thực tế (`CMP6086`, `CMP1048`, `COS120`, `COS321`), môn 5-CLO `SE2026`, và bài kiểm thử tải **1.000 sinh viên**:

| Chỉ số đo đạc (`CMP6086` — 1.000 SV) | Python 3.12 (`engine.py`) | C# 13 / .NET 9 (`CloCalculationService`) | Kết luận |
| :--- | :---: | :---: | :--- |
| **Thời gian tính toán phía Engine** | `90.74 ms` *(in-process)* | **`12.21 ms`** *(server-side `X-Process-Time-Ms`)* | **.NET 9 nhanh hơn `7.43×`** |
| **Độ trễ HTTP End-to-End (qua loopback)** | — | `24.53 ms` *(full JSON round-trip)* | Đáp ứng tức thời cho lớp cực lớn |
| **Sai lệch điểm QT / CK / HP / CLO / Xếp loại** | Chuẩn tham chiếu | **`0 / 1.000` sinh viên lệch (`0 diffs`)** | Tương đương toán học 100% |
