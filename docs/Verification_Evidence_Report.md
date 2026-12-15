# QT06 CLO Automation — Independent Verification Evidence Report

**Verifier:** Independent QA `verifier` (read-only on source code)  
**Workspace:** `D:\1.Cong_Viec\thi\Gotalent\B`  
**Verification Scope:** All 6 end-to-end checks (Microservices Pytest, Live API Gateway E2E + Golden Output Spot-Check, Django Core Tests, Wix Design System Web Build, Flutter Mobile Analyze & Tests, D-Drive & Repo Hygiene).  
**Overall Result:** **PASS (6 / 6 Checks Passed)**

---

## Executive Summary & Defect Resolution Trail

During initial execution of **Check 2** against the live API Gateway on port `18000`, the independent verifier caught **3 defects** in `services/export-service/excel_exporter.py` (`export_bm05ab`) that had not been caught by the existing test suite:
1. `_unmerge_rows(ws_a, 24, 58)` stopped at row 58, leaving template merged ranges (`A60:C60`, `O60:P60`, `A61:M61`, `O61:P61`) intact. When `COS120` (`n=51`) inserted 21 rows at row 59, student rows 60–61 became `MergedCell`s (`MSSV=None`, producing `49/51` MSSVs and `=COUNTA(B29:B79)` = `49`).
2. `_unmerge_rows(ws_b, 11, 48)` stopped at row 48, leaving template merged ranges in rows `51..120` intact. On `COS120` (`n=51`), 9 even rows (`52, 54, 56, 58, 60, 62, 64, 66, 68`) lost `MSSV` and `Tổng` formulas (`42/51` MSSVs).
3. Header clearing in `BM05a` (`range(5, 18)`) left template sample student `[1, 2011068944, 'Nguyễn Quốc', 'Anh']` in `BM05a!A28:D28`, and `ws.cell(r, c, None)` was a no-op in `openpyxl`.

All 3 defects were reported to `@microservices` (board message `#15`), fixed in `services/export-service/excel_exporter.py`, reinforced with regression assertions in `tests/test_e2e_all_courses.py` (`#16`), and **both Check 1 and Check 2 were re-run after the final edit** and passed 100%.

---

## Check 1: Microservices Pytest Suite

**Command:**
```powershell
$env:PYTHONPYCACHEPREFIX="D:\antigravity\.cache\pycache"
D:\1.Cong_Viec\thi\Gotalent\B\.venv\Scripts\pytest.exe -v D:\1.Cong_Viec\thi\Gotalent\B\tests
```
**Result (re-run post-fix):** `7 passed, 1 warning in 7.79s` (exit code `0`)

| Test Case | Status | Verified Coverage |
|---|---|---|
| `test_health_and_courses` | PASSED | `/health` (`service_mode=embedded`, `X-Process-Time-Ms`), `/api/v1/courses` presets (`CMP6086`, `CMP1048`, `COS120`, `COS120_CHECKLIST`, `COS321`) |
| `test_cmp6086_xlsx_and_zip_match_golden` | PASSED | `Input_CMP6086.zip` & raw `.xlsx` (`10` SV), dual-rounding (`8.8` vs `9.0`), golden CLO match (`9/10`, `10/10`, `9/10`, `10/10`) |
| `test_cos120_51_students_and_anomalies` | PASSED | `51` SV, `5` absent, `FORMULA_ANOMALY`, `MISSING_SUBQUESTION_COLUMNS`, `COS120_CHECKLIST` preset, `BM05a`/`BM05b` `51/51` MSSV & blank `BM05a!B28` |
| `test_cos321_25_students_formula_swap_and_reconcile` | PASSED | `25` SV, 3 CLOs, `4` absent (`'V'`), `Mẫu_bảng_điểm!L10` critical formula swap, `2` discrepancies (`2380602307` `7.0` vs `6.5`), mandatory reconciliation reason, 5 Excel + 2 DOCX + ZIP exports |
| `test_cmp1048_29_students_and_exports` | PASSED | `29` SV, `0` discrepancies, 4-CLO `BM06` export |
| `test_rbac_etag_mobile_dto_and_agent_tools` | PASSED | Per-lecturer RBAC (`403` cross-course), `admin` access, `ETag` `304`, `?view=mobile` `<` `?view=full`, `?filter=discrepancy`, all 5 AI agent tools |
| `test_100_student_clo_engine_performance` | PASSED | 100-student CLO engine calculation `< 100ms` |

---

## Check 2: Live API Gateway E2E + Golden Output Spot-Check

**Runtime:** `uvicorn main:app --host 127.0.0.1 --port 18000` (`SERVICE_MODE=embedded`, temporary SQLite DB in conversation scratch dir, terminated cleanly after verification; port `18000` confirmed closed).

### 2.1 Health, Auth & Demo Ingestion + Mobile DTO / ETag 304 Metrics

- `GET /health` → `200 OK`, `X-Process-Time-Ms: 1.92`, `{"status": "ok", "service": "api-gateway", "service_mode": "embedded"}`
- `POST /api/v1/auth/login`:
  - `gv_cmp6086` / `demo1234` → `200 OK`, `role: lecturer`, `X-Process-Time-Ms: 1.47`
  - `admin` / `admin1234` → `200 OK`, `role: admin`, `X-Process-Time-Ms: 1.0`
- `POST /api/v1/batches/demo/CMP6086` (`gv_cmp6086`) → `200 OK`, `batch_id=1`, `students=10`, `X-Process-Time-Ms: 693.17`

| Course | Batch ID | Status | Students | Discrepancies | POST Demo (ms) | `?view=full` Raw / GZip (ms) | `?view=mobile` Raw / GZip (ms) | Raw Payload Reduction | ETag `304` Full / Mobile (ms) |
|---|---:|---|---:|---:|---:|---|---|---:|---|
| `CMP6086` | 2 | `calculated` | 10 | 0 | 171.70 | 14,411 B / 3,258 B (5.90 ms) | 6,217 B / 1,359 B (5.56 ms) | **56.9%** | `304` (6.31 ms) / `304` (6.51 ms) |
| `COS120` | 3 | `calculated` | 51 | 0 | 1106.78 | 56,446 B / 8,584 B (9.43 ms) | 25,268 B / 4,096 B (12.50 ms) | **55.2%** | `304` (13.58 ms) / `304` (8.97 ms) |
| `COS321` | 4 | `reconciling` | 25 | 2 | 555.06 | 32,025 B / 5,328 B (7.24 ms) | 12,930 B / 2,369 B (6.89 ms) | **59.6%** | `304` (16.65 ms) / `304` (10.90 ms) |
| `CMP1048` | 5 | `calculated` | 29 | 0 | 61.43 | 27,593 B / 3,412 B (8.66 ms) | 15,179 B / 2,010 B (8.78 ms) | **45.0%** | `304` (14.07 ms) / `304` (9.59 ms) |

### 2.2 Exported ZIP Verification (`D:\1.Cong_Viec\thi\Gotalent\B\outputs_verified\`)

All 3 ZIP archives were downloaded via `GET /api/v1/batches/{id}/export/zip` and inspected with `openpyxl` (`data_only=False`) and `python-docx`:

| Archive | Size (bytes) | Export Time (ms) | Files | `_external_links` | `M1-MasterPlan_courses` | Exact Student Row Counts | DOCX Integrity |
|---|---:|---:|---:|---:|---:|---|---|
| `CMP6086_verified.zip` | 140,587 | 14524.35 | 7 (5 `.xlsx`, 2 `.docx`) | **0** across all 5 `.xlsx` | **0** occurrences | `Tinh_diem_CLO` (`Bang1=10/10`, `TongHop=10/10`), `BM05a=10/10`, `BM05b=10/10`, `BM06` (`CLO1..CLO4`: `10/10` each), `BM05a!B28` blank | `Rubric` (9p, 1t), `So_theo_doi_KTDG` (10p, 3t) |
| `COS120_verified.zip` | 165,602 | 11477.81 | 7 (5 `.xlsx`, 2 `.docx`) | **0** across all 5 `.xlsx` | **0** occurrences | `Tinh_diem_CLO` (`Bang1=51/51`, `TongHop=51/51`), `BM05a=51/51`, `BM05b=51/51`, `BM06` (`CLO1..CLO4`: `51/51` each), `BM05a!B28` blank | `Rubric` (9p, 1t), `So_theo_doi_KTDG` (10p, 3t) |
| `COS321_verified.zip` | 143,445 | 28956.08 | 7 (5 `.xlsx`, 2 `.docx`) | **0** across all 5 `.xlsx` | **0** occurrences | `Tinh_diem_CLO` (`Bang1=25/25`, `TongHop=25/25`), `BM05a=25/25`, `BM05b=25/25`, `BM06` (`CLO1..CLO3`: `25/25` each), `BM05a!B28` blank | `Rubric` (8p, 1t), `So_theo_doi_KTDG` (10p, 3t) |

### 2.3 Golden Spot-Check (`CMP6086`)

Compared generated `CMP6086_Tinh_diem_CLO_26DKHA1.xlsx!TongHop_CLO` and API `/api/v1/batches/2` summary against `D:\1.Cong_Viec\thi\Gotalent\data_GV\CMP6086_BM_QT06_TinhCLO\CMP6086_BM_QT06_TinhCLO\CMP6086_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx` (`TongHop_CLO` row 18):

| CLO | Max Point | Threshold (60%) | Golden Pass Count | API Summary Pass Count | Generated `TongHop_CLO` Formula & Pass Count | Match |
|---|---:|---:|---:|---:|---|---|
| `CLO1` | 1.0 | 0.60 | **9 / 10** (90%) | **9 / 10** | `=COUNTIF(E5:E14,">="&E17)` → **9 / 10** | Exact |
| `CLO2` | 4.0 | 2.40 | **10 / 10** (100%) | **10 / 10** | `=COUNTIF(F5:F14,">="&F17)` → **10 / 10** | Exact |
| `CLO3` | 3.0 | 1.80 | **9 / 10** (90%) | **9 / 10** | `=COUNTIF(G5:G14,">="&G17)` → **9 / 10** | Exact |
| `CLO4` | 2.0 | 1.20 | **10 / 10** (100%) | **10 / 10** | `=COUNTIF(H5:H14,">="&H17)` → **10 / 10** | Exact |

### 2.4 AI Agent Formula Anomaly Query (`COS321`)

- `POST /api/v1/agent/ask` (`batch_id=4`, question: `"Kiểm tra lỗi công thức anomaly trong batch COS321"`)
- Response: `200 OK`, `X-Process-Time-Ms: 30.71`, `tool_traces: ['audit_formula_anomalies']`
- Answer excerpt: `[CRITICAL] Mẫu_bảng_điểm!L10: Phát hiện lỗi tráo trọng số công thức tại Mẫu_bảng_điểm!L10 (ảnh hưởng 21 dòng L10:L33): Tiêu đề I8 (Buổi 4)=10% và J8 (Buổi 5)=15%, nhưng công thức lại nhân I*0.15 + J*0.10.`

---

## Check 3: Django Upgraded App Tests

**Command:**
```powershell
$env:PYTHONPYCACHEPREFIX="D:\antigravity\.cache\pycache"
D:\1.Cong_Viec\thi\Gotalent\B\.venv\Scripts\python.exe D:\1.Cong_Viec\thi\Gotalent\B\Project\manage.py test outcomes -v 2
```
**Result:** `Ran 7 tests in 78.986s — OK` (`System check identified no issues (0 silenced)`):
- `test_e2e_cmp1048_golden_and_real` ... ok
- `test_e2e_cmp6086_golden_real_and_raw` ... ok
- `test_e2e_cos120_zip` ... ok
- `test_e2e_cos321_zip` ... ok
- `test_fr01_wrong_course_file_rejected` ... ok
- `test_fr03_calculators_all_courses` ... ok
- `test_nfr01_permissions_and_nfr02_reimport_and_reconciliation` ... ok

---

## Check 4: Wix Design System Web Build

**Directory:** `D:\1.Cong_Viec\thi\Gotalent\B\frontend-web`  
**CSS Import Check:** `Select-String -Path ... -Pattern "styles\.global\.css"` matched exactly 1 line:
- `src\main.tsx:3:import "@wix/design-system/styles.global.css";`

**TypeScript & Production Build (`npx tsc --noEmit` + `npm run build`):**
- `tsc --noEmit` → exit code `0` (0 errors)
- `vite build` (`vite v5.4.21`) → exit code `0`, `7173 modules transformed`, built in `14.39s`
- Bundle sizes:
  - `dist/index.html`: `0.47 kB` (`gzip: 0.35 kB`)
  - `dist/assets/index-DaZiXugE.css`: `1,235.74 kB` (`gzip: 129.07 kB`)
  - `dist/assets/index-B0xH0vex.js`: `774.65 kB` (`gzip: 252.42 kB`)

---

## Check 5: Flutter Mobile App Verification

**Directory:** `D:\1.Cong_Viec\thi\Gotalent\B\mobile-flutter` (`$env:PUB_CACHE="D:\antigravity\.cache\pub"`)
- `flutter analyze --no-pub --suppress-analytics --no-version-check` → `No issues found! (ran in 22.2s)`
- `flutter test --no-pub --suppress-analytics --no-version-check` → `00:06 +8: All tests passed!`:
  1. `CMP6086 (10 SV), COS120 (51 SV), COS321 (25 SV), CMP1048 (29 SV) match exact counts and anomalies`
  2. `Mandatory reconciliation reason validation blocks empty/short reasons and accepts valid input`
  3. `ApiGatewayService handles ETag 304 Not Modified & X-Process-Time-Ms header`
  4. `1) 375x667 (iPhone SE Compact): NavigationBar + ListView.builder + zero overflows`
  5. `2) 360x800 (Android Compact): NavigationBar + Reconciliation validation + zero overflows`
  6. `3) 440x956 (iPhone 16 Pro Max Compact): NavigationBar + Live HUD sheet + zero overflows`
  7. `4) 720x880 (Galaxy Z Fold Unfolded Medium): NavigationRail + DataTable + zero overflows`
  8. `5) 1200x900 (iPad/Desktop Expanded): Extended NavigationRail + maxWidth 1200 + Master-Detail + zero overflows`

---

## Check 6: D-Drive & Repo Hygiene Check

- `git -C D:\1.Cong_Viec\thi\Gotalent\B status --short --ignored`:
  - Properly ignored (`!!`): `.venv/`, `frontend-web/node_modules/`, `frontend-web/dist/`, `mobile-flutter/build/`, `mobile-flutter/.dart_tool/`, `.pytest_cache/`, `outputs_verified/`
  - `.gitignore` rules verified for `__pycache__/`, `*.pyc`, `services/data/*.db`, `outputs_verified/`, `.venv/`, `node_modules/`, `frontend-web/dist/`, `mobile-flutter/build/`, `mobile-flutter/.dart_tool/`
  - No `*.db` files created inside `services/data/` during verification
- `C:\Users\anhdu\.gemini\antigravity\scratch`: checked `LastWriteTime >= 2026-12-01` → **0 files** modified or created (unpolluted).

---

## Post-Audit Hardening & Final Pre-Push Verification (2026-12-13)

Following a full adversarial cross-stack audit before pushing to `origin/main`, 4 additional real-world defects were identified and fixed:
1. **`services/export-service/excel_exporter.py` (`BM04` & `BM05a,b`)**:
   - `export_bm04`: Updated Table 1 & Table 2 dynamic row resizing (`_ensure_capacity(ws, 15, len(criteria), 4)` and `_ensure_capacity(ws, table2_start, len(t2_rows), 4)`), `CLO4` header handling, and dynamic Table 2 `=SUM(D...)` range (`=SUM(D33:D40)` for CMP6086, `=SUM(D32:D45)` for COS120, `=SUM(D32:D38)` for COS321).
   - `export_bm05ab`: Cleared stray template formula `BM05a!N20` (`=J26`) and dynamically rewrote all shifted formulas below the `BM05b` student rows (`sum_tot_r`, 20 `COUNTIFS`/`IFERROR` histogram bins, and `hist_tot_r`) so zero stale references (`E18:E48`, `A48`, `E72:E111`, `E51:E68`) remain for any class size (`10`, `25`, `29`, `51`).
2. **`Project/outcomes/services/excel_exporter.py` (Django Core)**:
   - Replaced all 16 silent `ws.cell(r, c, None)` no-ops with `.value = None`, cleared `BM05a!N20` and `BM05a!A28:D28` stale sample student (`2011068944`), prevented `CLO4` description from overwriting `BM05b!R14`, updated `BM04` Table 2 `SUM`, and added shifted `BM05b` summary/histogram formula rewrites. Restored `Project/db.sqlite3` to clean HEAD.
3. **`mobile-flutter` Live Wire Compatibility**:
   - `ApiGatewayService.askAgent`: Safely parses numeric `batch_id` (`int.tryParse`) and omits non-numeric offline IDs while forwarding `course_code`.
   - `BatchDetail.fromJson`: Maps Gateway `decisions[]` back onto `StudentCloRow` (`reconciledSource`, `reconciledReason`, `reconciledValue`).
   - `BatchRepository`: Auto-authenticates (`_ensureAuthenticated`) when switching to Live Gateway mode with smooth offline fallback.
4. **Final Re-Verification Results (All Passed Post-Fix)**:
   - **Microservices Pytest (`tests/test_e2e_all_courses.py`)**: `7 passed, 1 warning in 10.84s` (including strict `BM04` & `BM05b` formula assertions across `CMP6086`, `COS120`, `COS321`).
   - **Regenerated Verified ZIPs (`outputs_verified/`)**: `CMP6086_verified.zip` (`140,519 B`), `COS120_verified.zip` (`165,604 B`), `COS321_verified.zip` (`143,293 B`) — 0 `_external_links`, 0 stale template formulas, 0 bad cells across all 15 `.xlsx` + 6 `.docx`.
   - **Django Core (`manage.py test outcomes -v 2`)**: `Ran 7 tests in 46.157s — OK`.
   - **Web WDS (`tsc && vite build`)**: `0` errors (`vite v5.4.21`, `7173 modules transformed` in `48.50s`).
   - **Flutter Mobile (`flutter analyze` + `flutter test`)**: `No issues found! (ran in 73.0s)` + `9/9 tests passed` (`00:08 +9`).

---

## Universal Zero-Template Auto-Discovery Verification (2026-12-13)

Post-upgrade verification after implementing the **Universal Zero-Template QT06 Auto-Discovery Engine** (`universal_inferrer.py`, Dynamic Course SQLite Registry, `/api/v1/courses/infer`, `/api/v1/batches/{id}/recalculate`, Web WDS **Universal Auto-Infer Wizard**, and Flutter dynamic course DTO round-trip):

1. **Full Microservices Pytest Suite (`tests/test_e2e_all_courses.py` + `tests/test_universal_any_course.py`)**:
   - Command: `D:\1.Cong_Viec\thi\Gotalent\B\.venv\Scripts\pytest.exe -v D:\1.Cong_Viec\thi\Gotalent\B\tests`
   - Result: **`13 passed, 1 warning in 11.63s`** (all 7 golden real-dataset tests + all 6 adversarial unseen-course tests):
     - `SE2026` (`40/60`, 5 CLOs, formula-swap `FORMULA_ANOMALY`, `AUTO` upload, dynamic `/api/v1/courses` persistence, 5-CLO `BM06`/`BM04`/`BM05ab`/`Tinh_diem_CLO`/DOCX clean exports)
     - Rule Edit & Recalculate (`PUT /api/v1/courses/SE2026` + `POST /api/v1/batches/{id}/recalculate` empty-body DB reload and inline preset override)
     - `AI3010` (ZIP with `"Rubric QT"` / `"Rubric CK"` sheets + DOCX syllabus — correctly detected as `AI3010`, not misclassified as `CMP6086`)
     - `DB2044` (additive CK scoring + `'V'` absent handling)
     - `LAB109` (`100% QT`, `has_ck=False`, formula-only weights `0.3/0.7`, 2 CLOs)
     - `NET401` custom-course RBAC owner isolation (`200` owner/admin, `403` cross-lecturer & locked courses)
2. **Django Core (`Project/manage.py test outcomes -v 2`)**:
   - Result: **`Ran 7 tests in 39.786s — OK`** (`System check identified no issues (0 silenced)`).
3. **Web WDS (`frontend-web/`: `npx tsc --noEmit` + `npm run build`)**:
   - Result: Exit code `0`, `vite v5.4.21` built `7173 modules transformed` in `17.68s` (`dist/assets/index-DaZiXugE.css` `1,235.74 kB`, `dist/assets/index-BDl_rTOs.js` `784.26 kB`).
4. **Flutter Mobile (`mobile-flutter/`: `flutter analyze` + `flutter test`)**:
   - Result: `No issues found! (ran in 3.9s)` and **`10 / 10` tests passed** (`00:03 +10: All tests passed!`, including `CourseConfig.fromJson` & `toBackendJson` round-trip for unseen 5-CLO `SE2026`).

---

## 100% Golden Output Fidelity Upgrade (8/8 Deliverables, 2026-12-13)

Upgraded `services/export-service` ([excel_exporter.py](file:///D:/1.Cong_Viec/thi/Gotalent/B/services/export-service/excel_exporter.py), [docx_exporter.py](file:///D:/1.Cong_Viec/thi/Gotalent/B/services/export-service/docx_exporter.py), [pdf_exporter.py](file:///D:/1.Cong_Viec/thi/Gotalent/B/services/export-service/pdf_exporter.py), [main.py](file:///D:/1.Cong_Viec/thi/Gotalent/B/services/export-service/main.py)) and Web WDS Export Bar ([AnalyticsTab.tsx](file:///D:/1.Cong_Viec/thi/Gotalent/B/frontend-web/src/components/AnalyticsTab.tsx)) so every batch exports all **8/8 deliverables** (`5 .xlsx + 2 .docx + 1 .pdf`) matching Golden Lecturer templates:
- `Tinh_diem_CLO.xlsx`: Per-CLO live formulas on `Bang1_QT`/`Bang2_CK`, live cross-sheet references (`=Bang1_QT!J5`, `=Bang1_QT!K5+Bang2_CK!J5`) + `Kiểm tra` + `Lệch` columns on `TongHop_CLO`.
- `BM05a,b.xlsx`: Live `=ROUND(...)` HP formula in `BM05a` total column and clean stripping of stray template cells beyond `tot_col`.
- `BM06.xlsx`: Criteria label in `E14` + CLO score normalized `/10` in column `E`.
- `Rubric.docx` & `[CODE]_Rubric_HP.pdf`: Full 3-table Golden Rubric (`DOCX`) and 2-page A4 print-ready `PDF` rendered via PyMuPDF `Story` with Windows Vietnamese Times New Roman font subsetting (`126,293 B` for `CMP6086`).
- `So_theo_doi_KTDG.docx`: Full 4-section Golden layout with embedded 180-DPI vector PNG bar chart (`Hình 1`) and 2-column signature table (`len(tables)=5`, `len(inline_shapes)=1`).
- Unpacked 8-file Golden-grade outputs generated in `outputs_verified/CMP6086_26DKHA1/` and `outputs_verified/COS120_25DTHB3/`.

**Post-Final-Edit Re-Verification (All 4 Suites Passed):**
- **Pytest (`tests/`)**: `13 passed, 1 warning in 24.95s`
- **Django (`manage.py test outcomes -v 2`)**: `Ran 7 tests in 41.697s — OK`
- **Web WDS (`npx tsc --noEmit && npm run build`)**: Exit code `0`, `7173 modules transformed` in `11.36s`
- **Flutter (`flutter analyze` + `flutter test`)**: `No issues found! (ran in 4.8s)`, `10 / 10` passed (`00:02 +10: All tests passed!`)

---

## HUTECH University Portal (DKC), 4-Tier RBAC Isolation, Live Browser QA & 4-Course Golden Line-by-Line + Template Format Audit (2026-12-15)

### 1. Automated Cross-Stack Test Suites (Post-Final-Edit)
- **Microservices Pytest (`tests/`)**: **`17 passed, 1 warning in 25.68s`** (added `tests/test_hutech_catalog_and_branding.py` and `tests/test_auth_isolation_and_ai_roles.py` verifying 59 MOET majors / 16 prefixes / 28 canonical subjects, official HUTECH logo in DOCX & PDF, ZIP Vietnamese NFC decoding, persistent SQLite PBKDF2 registration, strict 4-tier `lecturer`/`dept_head`/`faculty_admin`/`admin` isolation, and role-aware AI tools).
- **Django Core (`Project/manage.py test outcomes -v 2`)**: **`Ran 7 tests in 38.167s — OK`** (`System check identified no issues (0 silenced)`).
- **Web WDS (`frontend-web/`: `npx tsc --noEmit && npm run build`)**: Exit code `0`, `7175 modules transformed` in `8.73s` (`dist/assets/index-CMl0DgqX.css` `1,237.52 kB`, `dist/assets/index-DSSUz1EL.js` `818.46 kB`). Confirmed `TelemetryBar` removed from `App.tsx`, `@wix/design-system/styles.global.css` imported strictly once (`main.tsx`).
- **Flutter Mobile (`mobile-flutter/`)**: `flutter analyze` → **`No issues found! (3.1s)`**; `flutter test` → **`15 / 15 passed`** (`00:03 +15: All tests passed!`).
- **Cross-Stack HUTECH Catalog Parity**: **`0` diffs** across `services/shared/hutech_catalog.py`, `frontend-web/src/data/hutechCatalogData.ts`, `mobile-flutter/lib/data/services/hutech_catalog_data.dart`, and `docs/HUTECH_Majors_and_Courses_Catalog.md` (`59` MOET 7-digit majors, `16` course prefixes, `28` canonical subjects).

### 2. Live Browser Visual & Functional QA (`http://127.0.0.1:4173/` → `/api` Proxy → `:8000`)
- **Console errors**: **`0`** across all Desktop (`1440×900`) and Mobile (`390×844`) checks; **`0`** functional HTTP `>= 400` errors.
- **Production Auth Gate & Self-Service Registration**:
  - Official HUTECH logo (`343×119` PNG) rendered cleanly (`naturalWidth > 0`); **0** developer/debug bars (`TelemetryBar`, `Gateway: http://`, raw JSON `Sự kiện:`).
  - `Khoa / Viện` & `Bộ môn` dropdowns populated with official Vietnamese names (`Khoa Công nghệ Thông tin (CNTT)`, `Bộ môn Khoa học dữ liệu & AI`, `0` `undefined`).
  - Self-service registered `gv_qa_v3` persisted with `faculty_code="CNTT"`, `department_code="BM_KHDL"`, landing in a clean `0`-batch personal workspace.
- **4-Tier Isolation & Clean UTF-8 ZIP Extraction**:
  - `gv_cmp6086` ran `Input_CMP6086.zip` → all 4 source documents rendered in clean Vietnamese NFC (`[CMP6086] Rubric HP Nhập môn ngành KHDL.pdf`, `[CMP6086] Đề cương HP Nhập môn ngành KHDL.pdf`, `0` mojibake).
  - `gv_cos120` saw `0` batches (`[]`); `tbm_khdl` saw `gv_cmp6086`'s Batch `#1` with **`Người phụ trách`** column (`0px` overlap, `0px` Desktop horizontal scroll).
- **Role-Aware Trợ lý AI QT06**:
  - Full-width chat input (`741.26px` at `1440px`), formatted Vietnamese response with **0** raw `**` markers and **0** raw JSON `args:` visible by default (collapsed behind `"Xem nhật ký kiểm toán"`).
- **Mobile `390×844` Responsive Audit**:
  - AuthGate, Tab 1, Tab 2, Tab 5 measured **`0px` horizontal wheel shift** and **0 right-edge clipping**.

### 3. 4-Course Input → Output Cell-by-Cell & Template Visual Format Audit
All 4 real lecturer datasets in `D:\1.Cong_Viec\thi\Gotalent\data_GV` were uploaded via `POST /api/v1/batches/upload` (`course_code=AUTO`), exported via `GET /api/v1/batches/{id}/export/zip`, unpacked to `outputs_verified/`, and audited cell-by-cell & format-by-format against Golden HUTECH templates:

| Dataset (Auto-Detected) | SV | Golden Cell-by-Cell Accuracy | ZIP Files (`5 xlsx + 2 docx + 1 pdf`) | `_external_links` | Template Visual & Branding Fidelity |
|---|---:|---|---:|---:|---|
| `CMP6086` (`26DKHA1`, `Input_CMP6086.zip`) | 10 | **`40/40` CLO cells (0 diffs)** · **`10/10` MROUND(0.5) finals (0 diffs)** · Pass `9/10, 10/10, 9/10, 10/10` | **8 / 8** | **0** | `Tinh_diem_CLO` (`143`/`121`/`173` bordered cells, `Times New Roman`, Navy `#1F4E78` headers, A4 Landscape); `BM05a!P29:Q29=None`; `BM06!CLO1!E18=7.5, E26=0`; `Rubric.docx` A4 Portrait + HUTECH Logo (`1` shape); `So_theo_doi_KTDG.docx` A4 Landscape + `BM03a/QT08/ĐT` + Logo & Hình 1 (`2` shapes); `Rubric.pdf` 2p A4 + Logo (`1` img) |
| `CMP1048` (`23DKHA1`, `CMP1048_Tinh diem CLO.xlsx`) | 29 | **`116/116` CLO cells (0 diffs)** · **`28/28` non-absent finals (0 diffs)** · Pass `27, 28, 28, 28` | **8 / 8** | **0** | Auto-detected `23DKHA1`; full `Times New Roman` + A4 Landscape + HUTECH Logo in DOCX/PDF |
| `COS120` (`25DTHB3`, `Input_COS120...zip`) | 51 | `51/51` MSSV in `BM05a` & `BM05b` · 4 real anomalies caught · 10/10 ZIP filenames clean NFC UTF-8 | **8 / 8** | **0** | Full `Times New Roman` + A4 Landscape + HUTECH Logo in DOCX/PDF |
| `COS321` (`25DTHD1`, `Input_COS321...zip`) | 25 | `L10` critical formula swap + 2 discrepancies caught · 3-sheet `BM06` (`CLO1..CLO3`) · 9/9 ZIP filenames clean NFC UTF-8 | **8 / 8** | **0** | 2-sheet `Tinh_diem_CLO` (`Bang1_QT`, `TongHop_CLO`) + A4 Landscape + HUTECH Logo in DOCX/PDF |

---

## Polyglot C# 13 / .NET 9 CLO Engine & Clean Code Refactor Verification (2026-12-15)

Post-upgrade verification after introducing the **C# 13 / .NET 9 CLO Calculation Microservice** (`services/clo-engine-service-dotnet/`), SSoT `services/shared/builtin_course_presets.json` (`28,715` bytes), Python domain policy module (`services/shared/qt06_rules.py`), `services/clo-engine-service/engine.py` helper decomposition, and `frontend-web/` Clean Code modularization (`mappers.ts`, `offlineOrgUnits.ts`, `CourseInferWizardModal.tsx`):

1. **C# 13 / .NET 9 Release Build (`Qt06CloEngine.csproj`)**:
   - Command: `dotnet build services/clo-engine-service-dotnet/Qt06CloEngine.csproj -c Release` (`$env:NUGET_PACKAGES="D:\antigravity\.cache\nuget"`, `$env:DOTNET_CLI_HOME="D:\antigravity\.local\dotnet"`)
   - Result: **`Build succeeded. 0 Warning(s), 0 Error(s) in 1.41s`** (`<TreatWarningsAsErrors>true</TreatWarningsAsErrors>`, zero external NuGet dependencies).
2. **Full Pytest Suite + Cross-Engine Parity (`tests/`)**:
   - Command: `$env:PYTHONPYCACHEPREFIX="D:\antigravity\.cache\pycache"; D:\1.Cong_Viec\thi\Gotalent\B\.venv\Scripts\pytest.exe -v -s D:\1.Cong_Viec\thi\Gotalent\B\tests`
   - Result: **`20 passed, 1 warning in 29.03s`** (including `tests/test_polyglot_dotnet_parity.py` asserting **0 diffs** between `.NET 9` and Python `engine.py` across `CMP6086`, `CMP1048`, `COS120`, `COS321`, and 5-CLO `SE2026`).
3. **1,000-Student Benchmark (`CMP6086`)**:
   - **Python 3.12 (`engine.py` in-process)**: `90.74 ms`
   - **C# 13 / .NET 9 (`CloCalculationService` server-side `X-Process-Time-Ms`)**: **`12.21 ms`** (**`7.43×` faster** compute; `.NET 9` HTTP loopback RTT `24.53 ms`)
   - **Parity**: **`0 / 1,000` diffs** across all calculated QT, CK, HP, CLO scores, pass flags, and letter grades.
4. **Web WDS Clean Code Modularization (`frontend-web/`)**:
   - `src/services/api.ts` reduced `937 → 734` lines (extracted `src/services/mappers.ts` `115` lines and `src/data/offlineOrgUnits.ts` `115` lines); `src/components/WorkspaceTab.tsx` reduced `897 → 619` lines (extracted `src/components/CourseInferWizardModal.tsx` `325` lines).
   - `npx tsc --noEmit` → exit code `0`; `npm run build` (`vite v5.4.21`) → exit code `0`, `7179 modules transformed` in `10.36s` (`dist/assets/index-SdCmX-6l.css` `1,237.69 kB`, `dist/assets/index-8ZuUcYYW.js` `835.06 kB`).

---

## High-Concurrency Performance Optimization & `Mẫu.zip` Template-Fidelity Forensic Audit (2026-12-15)

### 1. High-Concurrency Optimization & 100–1,000 User Stress Benchmark
- **Architecture Upgrades**: Rust `python-calamine` (`fast_excel.py`) + lazy formula audit + parallel multi-doc ZIP parsing (`30 MB` / `100 MB` / `200` entries guards); SQLite WAL one-time `init_db()`, `read_only=True` connections, `busy_timeout=10000`, `synchronous=NORMAL`, `executemany()`, 5 composite indexes; non-blocking Gateway (`asyncio.to_thread` + `_HEAVY_INGEST_SEM`/`_HEAVY_EXPORT_SEM`, shared `httpx.AsyncClient` pool, Singleflight request coalescing + 64 MB Bounded LRU Export Cache + `ETag 304`, Scoped SSE, sliding-window rate limiter); Vite `manualChunks` (`index-*.js`: `828.64 kB → 107.39 kB`, gzip `39.83 kB`) + `React.lazy` 4 tabs + 400ms debounced SSE + `AbortController` + 50-row student pagination; Nginx `gzip`/`keepalive 64`/`limit_req`/`limit_conn` + Docker `mem_limit`.
- **Single-Request Ingestion Speedup**: `Input_CMP6086.zip` `118.4 → 58.2 ms` (`2.0×`), `Input_COS321.zip` `422.2 → 224.9 ms` (`1.9×`), `Input_COS120.zip` `645.6 → 417.5 ms` (`1.55×`).
- **50-Way Concurrent Same-Batch ZIP Singleflight**: `50/50` HTTP `200` in **`1,315.7 ms`** (`cache_tags: {'MISS': 1, 'COALESCED': 23, 'HIT': 26}`); warm cache HIT **`4.03 ms`**, ETag `304` **`3.27 ms`**.
- **100 Concurrent Lecturers Mixed Workload (220 ops incl. 10 concurrent ZIP uploads + 100 list + 100 mobile detail + 10 ZIP exports)**: Completed in **`1.93s`** with **`0` errors** and **`0` SQLite lock exceptions**.
- **1,000-Request Burst (`concurrency=150`)**: **`1,000 / 1,000` OK (`200`/`304`)**, **`0` HTTP 5xx** in **`6.43s`** (`155.5 req/s` single-process Windows uvicorn).

### 2. Live `Mẫu.zip` Template Fidelity & Clean 4-Course ZIP Forensic Audit
Verified live downloads from `http://127.0.0.1:8000/api/v1/batches/{id}/export/zip` across all **4 courses (`CMP6086`, `CMP1048`, `COS120`, `COS321`) — `32 / 32` files (`20 xlsx + 8 docx + 4 pdf`)**:
- **`0` junk files** (`__MACOSX`, `.DS_Store`, `._*`, `~$*`, `Thumbs.db`), **`0` wrong root folders** (`{CODE}_BM_QT06_TinhCLO/` exact).
- **`0` `_external_links`**, **`0` overlapping merges**, **`0` broken formulas (`#REF!`, `#NAME?`, `[1]`)**, **`4` Excel charts per course** (`1 BarChart` in `TongHop_CLO` + `3 auto-shifted charts` in `BM05b`).
- **Merge Preservation (`CMP6086` Batch #14 vs `Mẫu.zip` / Golden)**: `BM02b`: `9/9`; `BM04`: `35/35`; `BM05a`: `22` (all header/CLO/footer merges preserved); `BM05b`: `212/213` merges + 3 charts shifted cleanly to `R30:R47` / `R51:R90`; `BM06`: `12` merges/sheet across `CLO1..CLO4`.
- **Word & PDF Upgrades**: `Rubric.docx` / `Rubric.pdf` 6-column Table 1 + criterion-specific 4-level descriptors (`rubric_descriptors.py`); `So_theo_doi_KTDG.docx` grouped `ĐÁNH GIÁ QUÁ TRÌNH` / `CUỐI KỲ` Table 1 + 2-row merged `STT..Mã lớp` & `Điểm quá trình*` Table 2 + `2` embedded images (Logo HUTECH & Hình 1).

### 3. Regression Suites After Final Edits
- **`pytest -v tests/`**: **`20 passed, 1 warning in 25.60s`** (with `DATA_GV_DIR=D:\1.Cong_Viec\thi\Gotalent\data_GV`, including merge-count, `TongHop_CLO` chart, and 6-col Rubric assertions).
- **`Project/manage.py test outcomes -v 2`**: **`Ran 7 tests in 39.567s — OK`**.
- **`dotnet build services/clo-engine-service-dotnet/Qt06CloEngine.csproj -c Release --no-restore`**: **`0 Warning(s), 0 Error(s)`**.
- **`frontend-web` (`npx tsc --noEmit && npm run build`)**: **`0` errors**, `index-*.js` **`107.39 kB`** (gzip `39.83 kB`) + lazy tab chunks.
- **`mobile-flutter` (`flutter analyze --no-pub && flutter test --no-pub`)**: **`No issues found! (3.0s)`**, **`15 / 15 passed`** (`NO_PROXY=127.0.0.1,localhost`).
- **`docker compose --env-file .env.example config -q`**: **exit code `0`**.
