import io
import os
import zipfile
from decimal import Decimal
import openpyxl
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from outcomes.management.commands.seed_courses import ensure_courses_seeded
from outcomes.models import ImportBatch, ReconciliationDecision
from outcomes.services.calculator import calculate_cmp1048_student, calculate_cmp6086_student
from outcomes.services.excel_exporter import (
    export_all_zip,
    export_bm02b,
    export_bm04,
    export_bm05ab,
    export_bm06,
)
from outcomes.services.excel_importer import import_gradebook_workbook


CMP1048_DIR = r"c:\Users\nhoca\OneDrive\Máy tính\THIN\CMP1048_BM_QT06_TinhCLO"
CMP6086_DIR = os.path.join(CMP1048_DIR, "CMP6086_BM_QT06_TinhCLO")
GOLDEN_DIR = r"A:\Project\golden_data"


class FullAcceptanceMatrixTests(TestCase):
    def setUp(self):
        seeded = ensure_courses_seeded()
        self.cfg6086, self.sec6086 = seeded["CMP6086"]
        self.cfg1048, self.sec1048 = seeded["CMP1048"]

    def _assert_clean_4_workbooks(self, batch: ImportBatch, expected_students: int):
        for name, fn in [
            ("bm02b", export_bm02b),
            ("bm04", export_bm04),
            ("bm05ab", export_bm05ab),
            ("bm06", export_bm06),
        ]:
            raw = fn(batch)
            wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=False)
            self.assertEqual(len(getattr(wb, "_external_links", [])), 0, f"{name} has external links")
            for sheet in wb.sheetnames:
                ws = wb[sheet]
                for row in ws.iter_rows(values_only=True):
                    for val in row:
                        if isinstance(val, str):
                            self.assertNotIn("M1-MasterPlan_courses", val)

        wb5 = openpyxl.load_workbook(io.BytesIO(export_bm05ab(batch)), data_only=False)
        self.assertEqual(wb5["BM05a"].cell(29 + expected_students + 1, 4).value, expected_students)

        wb6 = openpyxl.load_workbook(io.BytesIO(export_bm06(batch)), data_only=False)
        self.assertEqual(wb6.sheetnames, ["CLO1", "CLO2", "CLO3", "CLO4"])
        self.assertEqual(wb6["CLO1"].cell(18 + expected_students + 3, 5).value, expected_students)

        z_bytes = export_all_zip(batch)
        with zipfile.ZipFile(io.BytesIO(z_bytes)) as zf:
            self.assertEqual(len(zf.namelist()), 4)

    def test_fr03_calculators_both_courses(self):
        r6 = calculate_cmp6086_student(
            {
                "AT": Decimal("10"),
                "CW1": Decimal("7.5"),
                "CW2": Decimal("7.5"),
                "EXAM": Decimal("10"),
                "PRE_TC1": Decimal("8.5"),
                "PRE_TC2": Decimal("8.5"),
                "PRE_TC3": Decimal("8.5"),
                "PRE_TC4": Decimal("8.5"),
            }
        )
        self.assertEqual(r6["calc_qt"], Decimal("9.0"))
        self.assertEqual(r6["calc_ck"], Decimal("8.5"))
        self.assertEqual(r6["calc_total"], Decimal("8.8"))

        # CMP1048: PRE_TC1=8.0 contributes 1.6 to CLO2 and 0.4 to CLO4 (BM06 PRE_CLO4 = 0.8)
        r10 = calculate_cmp1048_student(
            {
                "AT": Decimal("10"),
                "CW": Decimal("7.5"),
                "EXAM": Decimal("7.4"),
                "PRE_TC1": Decimal("8"),
                "PRE_TC2": Decimal("8"),
                "PRE_TC3": Decimal("8"),
                "PRE_TC4": Decimal("8"),
            }
        )
        self.assertEqual(r10["calc_qt"], Decimal("8.0"))
        self.assertEqual(r10["calc_ck"], Decimal("8.0"))
        self.assertAlmostEqual(r10["clo_scores"]["CLO1"], 1.125, places=4)
        self.assertAlmostEqual(r10["clo_scores"]["CLO2"], 3.88, places=4)
        self.assertAlmostEqual(r10["clo_scores"]["CLO3"], 1.20, places=4)
        self.assertAlmostEqual(r10["clo_scores"]["CLO4"], 0.40, places=4)
        self.assertAlmostEqual(r10["clo_scores"]["PRE_CLO4"], 0.80, places=4)

    def test_fr01_wrong_course_file_rejected(self):
        wrong_file = os.path.join(GOLDEN_DIR, "CMP1048_Golden_Anon.xlsx")
        batch = ImportBatch.objects.create(class_section=self.sec6086, source_filename="wrong.xlsx")
        with open(wrong_file, "rb") as f:
            import_gradebook_workbook(f, batch)
        self.assertTrue(any("FR01" in e for e in batch.errors_json))

    def test_e2e_cmp6086_golden_and_real(self):
        # Golden anonymized dataset (10 students, leading zeros preserved)
        g_path = os.path.join(GOLDEN_DIR, "CMP6086_Golden_Anon.xlsx")
        b_gold = ImportBatch.objects.create(class_section=self.sec6086, source_filename="CMP6086_Golden_Anon.xlsx")
        with open(g_path, "rb") as f:
            import_gradebook_workbook(f, b_gold)
        self.assertEqual(b_gold.errors_json, [])
        self.assertEqual(b_gold.students.count(), 10)
        self.assertEqual(b_gold.students.first().student_id, "00260001")
        self._assert_clean_4_workbooks(b_gold, 10)

        # Real CMP6086 Tinh diem CLO
        r_path = os.path.join(CMP6086_DIR, "CMP6086_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx")
        b_real = ImportBatch.objects.create(class_section=self.sec6086, source_filename="CMP6086_Real.xlsx")
        with open(r_path, "rb") as f:
            import_gradebook_workbook(f, b_real)
        self.assertEqual(b_real.errors_json, [])
        self.assertEqual(b_real.students.count(), 10)
        self._assert_clean_4_workbooks(b_real, 10)

    def test_e2e_cmp1048_golden_and_real(self):
        # Golden anonymized dataset (10 students, merged name, V absence warning)
        g_path = os.path.join(GOLDEN_DIR, "CMP1048_Golden_Anon.xlsx")
        b_gold = ImportBatch.objects.create(class_section=self.sec1048, source_filename="CMP1048_Golden_Anon.xlsx")
        with open(g_path, "rb") as f:
            import_gradebook_workbook(f, b_gold)
        self.assertEqual(b_gold.errors_json, [])
        self.assertEqual(b_gold.students.count(), 10)
        self.assertEqual(b_gold.students.first().student_id, "00230001")
        self.assertTrue(any("vắng" in w.lower() for w in b_gold.warnings_json))
        self._assert_clean_4_workbooks(b_gold, 10)

        # Real CMP1048 Tinh diem CLO (29 students)
        r_path = os.path.join(CMP1048_DIR, "CMP1048_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx")
        b_real = ImportBatch.objects.create(class_section=self.sec1048, source_filename="CMP1048_Real.xlsx")
        with open(r_path, "rb") as f:
            import_gradebook_workbook(f, b_real)
        self.assertEqual(b_real.errors_json, [])
        self.assertEqual(b_real.students.count(), 29)
        self._assert_clean_4_workbooks(b_real, 29)

    def test_nfr01_permissions_and_nfr02_reimport_and_reconciliation(self):
        # Unauthenticated redirects to login
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

        # Login as gv_cmp6086
        self.assertTrue(self.client.login(username="gv_cmp6086", password="demo1234"))
        g6 = os.path.join(GOLDEN_DIR, "CMP6086_Golden_Anon.xlsx")
        with open(g6, "rb") as f:
            up1 = SimpleUploadedFile("g6.xlsx", f.read(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp = self.client.post(reverse("dashboard"), {"action": "upload", "section_id": self.sec6086.id, "gradebook_file": up1})
        self.assertEqual(resp.status_code, 302)
        b1 = ImportBatch.objects.latest("id")

        # Create a batch under sec1048 and verify gv_cmp6086 gets 403 Forbidden
        b1048 = ImportBatch.objects.create(class_section=self.sec1048, source_filename="1048.xlsx")
        self.assertEqual(self.client.get(reverse("batch_detail", args=[b1048.id])).status_code, 403)
        self.assertEqual(self.client.get(reverse("download_export", args=[b1048.id, "zip"])).status_code, 403)

        # NFR02: Re-import creates new versioned batch without duplicating rows or altering b1
        with open(g6, "rb") as f:
            up2 = SimpleUploadedFile("g6_v2.xlsx", f.read(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.client.post(reverse("dashboard"), {"action": "upload", "section_id": self.sec6086.id, "gradebook_file": up2})
        b2 = ImportBatch.objects.latest("id")
        self.assertNotEqual(b1.id, b2.id)
        self.assertEqual(b1.students.count(), 10)
        self.assertEqual(b2.students.count(), 10)

        # FR05: Reconciliation requires reason
        st = b1.students.first()
        st.has_discrepancy = True
        st.discrepancy_fields = ["QT"]
        st.save()
        self.client.post(
            reverse("save_decision", args=[b1.id, st.id]),
            {"field_name": "QT", "chosen_source": "calc", "reason": ""},
        )
        self.assertEqual(ReconciliationDecision.objects.count(), 0)
        self.client.post(
            reverse("save_decision", args=[b1.id, st.id]),
            {"field_name": "QT", "chosen_source": "calc", "reason": "Khớp quy tắc làm tròn"},
        )
        self.assertEqual(ReconciliationDecision.objects.count(), 1)
        self.client.post(reverse("finalize_batch", args=[b1.id]))
        b1.refresh_from_db()
        self.assertEqual(b1.status, "finalized")
