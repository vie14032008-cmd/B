---
name: qt06-auditor
description: Audit QT06 Excel gradebooks, CLO calculations, formula anomalies, and reconciliation readiness across CMP6086, CMP1048, COS120, and COS321.
---

# QT06 Auditor Skill

## Workflow
1. Identify the course code (`CMP6086`, `CMP1048`, `COS120`, `COS120_CHECKLIST`, `COS321`) and call `inspect_course_rules`.
2. When inspecting an imported batch, run `audit_formula_anomalies` first to surface critical formula bugs (such as COS321 `Mẫu_bảng_điểm!L10` swapped weights) before trusting Excel totals.
3. For any student discrepancy, call `trace_student_clo` and `explain_discrepancy` to provide cell-level evidence so the lecturer can record a reasoned `ReconciliationDecision`.
4. Before final export (`TinhDiemCLO`, `BM02b`, `BM04`, `BM05a,b`, `BM06`, `So_theo_doi_KTDG.docx`, `Rubric.docx`), call `verify_qt06_readiness` to ensure zero pending discrepancies.
