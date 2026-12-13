import io
import zipfile
from decimal import Decimal
from pathlib import Path
import openpyxl
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from outcomes.management.commands.seed_courses import ensure_courses_seeded
from outcomes.models import ImportBatch, ReconciliationDecision
from outcomes.services.calculator import (
    calculate_cmp1048_student,
    calculate_cmp6086_student,
    calculate_cos120_student,
    calculate_cos321_student,
)
from outcomes.services.excel_exporter import (
    export_all_zip,
    export_bm02b,
    export_bm04,
    export_bm05ab,
    export_bm06,
    export_tinh_clo,
)
from outcomes.services.excel_importer import import_gradebook_workbook


GOLDEN_DIR = Path(settings.BASE_DIR) / "golden_data"
DATA_GV_DIR = Path(settings.BASE_DIR).parent.parent / "data_GV"
CMP1048_DIR = DATA_GV_DIR / "CMP1048_BM_QT06_TinhCLO"
CMP6086_DIR = DATA_GV_DIR / "CMP6086_BM_QT06_TinhCLO" / "CMP6086_BM_QT06_TinhCLO"
INPUT_CMP6086_XLSX = DATA_GV_DIR / "Input_CMP6086" / "Input_CMP6086" / "Rubric Bảng điểm QT-CK 26DKHA1.xlsx"
INPUT_CMP6086_ZIP = DATA_GV_DIR / "Input_CMP6086.zip"
INPUT_COS120_ZIP = DATA_GV_DIR / "Input_COS120_Cau truc du lieu & Giai thuat.zip"
INPUT_COS321_ZIP = DATA_GV_DIR / "Input_COS321_TH cau truc du lieu & Giai thuat.zip"


class FullAcceptanceMatrixTests(TestCase):
    def setUp(self):
        seeded = ensure_courses_seeded()
        self.cfg6086, self.sec6086 = seeded["CMP6086"]
        self.cfg1048, self.sec1048 = seeded["CMP1048"]
        self.cfg120, self.sec120 = seeded["COS120"]
        self.cfg321, self.sec321 = seeded["COS321"]

    def _assert_clean_5_workbooks(self, batch: ImportBatch, expected_students: int, expected_clos: int = 4):
        for name, fn in [
            ("bm02b", export_bm02b),
            ("bm04", export_bm04),
            ("bm05ab", export_bm05ab),
            ("bm06", export_bm06),
            ("tinh_clo", export_tinh_clo),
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
        expected_sheets = [f"CLO{i}" for i in range(1, expected_clos + 1)]
        self.assertEqual(wb6.sheetnames, expected_sheets)
        self.assertEqual(wb6["CLO1"].cell(18 + expected_students + 3, 5).value, expected_students)

        wbt = openpyxl.load_workbook(io.BytesIO(export_tinh_clo(batch)), data_only=False)
        self.assertEqual(wbt.sheetnames, ["Bang1_QT", "Bang2_CK", "TongHop_CLO"])
        self.assertTrue(str(wbt["TongHop_CLO"].cell(5, 5).value).startswith("="))

        z_bytes = export_all_zip(batch)
        with zipfile.ZipFile(io.BytesIO(z_bytes)) as zf:
            self.assertEqual(len(zf.namelist()), 5)

    def test_fr03_calculators_all_courses(self):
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

        # COS120: additive CK (2+3+2+3=10), max CLOs = 4.0, 1.0, 3.0, 2.0
        r120 = calculate_cos120_student(
            {
                "AT": Decimal("10"),
                "HW": Decimal("10"),
                "GK": Decimal("10"),
                "CK_B1": Decimal("2"),
                "CK_B2": Decimal("3"),
                "CK_B3": Decimal("2"),
                "CK_B4": Decimal("3"),
            }
        )
        self.assertEqual(r120["calc_qt"], Decimal("10.0"))
        self.assertEqual(r120["calc_ck"], Decimal("10.00"))
        self.assertEqual(r120["calc_total"], Decimal("10.0"))
        self.assertAlmostEqual(r120["clo_scores"]["CLO1"], 4.0, places=4)
        self.assertAlmostEqual(r120["clo_scores"]["CLO2"], 1.0, places=4)
        self.assertAlmostEqual(r120["clo_scores"]["CLO3"], 3.0, places=4)
        self.assertAlmostEqual(r120["clo_scores"]["CLO4"], 2.0, places=4)

        # COS321: 100% QT, 3 CLOs; student 2380602307 with B4=10 (10%) & B5=0 (15%) gives 6.5 (vs swapped 7.0)
        r321 = calculate_cos321_student(
            {
                "AT": Decimal("6.7"),
                "B1": Decimal("0"),
                "B2": Decimal("10"),
                "B3": Decimal("10"),
                "B4": Decimal("10"),
                "B5": Decimal("0"),
                "B6": Decimal("10"),
            }
        )
        self.assertEqual(r321["calc_qt"], Decimal("6.5"))
        self.assertEqual(r321["calc_total"], Decimal("6.5"))
        self.assertEqual(set(r321["clo_passed"].keys()), {"CLO1", "CLO2", "CLO3"})
        self.assertAlmostEqual(r321["clo_scores"]["CLO1"], 2.5, places=4)
        self.assertAlmostEqual(r321["clo_scores"]["CLO2"], 2.0, places=4)
        self.assertAlmostEqual(r321["clo_scores"]["CLO3"], 2.01, places=4)

    def test_fr01_wrong_course_file_rejected(self):
        wrong_file = GOLDEN_DIR / "CMP1048_Golden_Anon.xlsx"
        batch = ImportBatch.objects.create(class_section=self.sec6086, source_filename="wrong.xlsx")
        with open(wrong_file, "rb") as f:
            import_gradebook_workbook(f, batch)
        self.assertTrue(any("FR01" in e for e in batch.errors_json))

        # Uploading COS321 ZIP under COS120 must also be rejected with FR01
        batch2 = ImportBatch.objects.create(class_section=self.sec120, source_filename="Input_COS321.zip")
        with open(INPUT_COS321_ZIP, "rb") as f:
            import_gradebook_workbook(f, batch2)
        self.assertTrue(any("FR01" in e for e in batch2.errors_json))

    def test_e2e_cmp6086_golden_real_and_raw(self):
        # Golden anonymized dataset (10 students, leading zeros preserved)
        g_path = GOLDEN_DIR / "CMP6086_Golden_Anon.xlsx"
        b_gold = ImportBatch.objects.create(class_section=self.sec6086, source_filename="CMP6086_Golden_Anon.xlsx")
        with open(g_path, "rb") as f:
            import_gradebook_workbook(f, b_gold)
        self.assertEqual(b_gold.errors_json, [])
        self.assertEqual(b_gold.students.count(), 10)
        self.assertEqual(b_gold.students.first().student_id, "00260001")
        self._assert_clean_5_workbooks(b_gold, 10)

        # Real CMP6086 Tinh diem CLO
        r_path = CMP6086_DIR / "CMP6086_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx"
        b_real = ImportBatch.objects.create(class_section=self.sec6086, source_filename="CMP6086_Real.xlsx")
        with open(r_path, "rb") as f:
            import_gradebook_workbook(f, b_real)
        self.assertEqual(b_real.errors_json, [])
        self.assertEqual(b_real.students.count(), 10)
        self._assert_clean_5_workbooks(b_real, 10)

        # Raw Input_CMP6086 (Rubric QT + Rubric CK) and ZIP bundle
        b_raw = ImportBatch.objects.create(class_section=self.sec6086, source_filename="Rubric Bảng điểm QT-CK 26DKHA1.xlsx")
        with open(INPUT_CMP6086_XLSX, "rb") as f:
            import_gradebook_workbook(f, b_raw)
        self.assertEqual(b_raw.errors_json, [])
        self.assertEqual(b_raw.students.count(), 10)
        self._assert_clean_5_workbooks(b_raw, 10)

        b_zip = ImportBatch.objects.create(class_section=self.sec6086, source_filename="Input_CMP6086.zip")
        with open(INPUT_CMP6086_ZIP, "rb") as f:
            import_gradebook_workbook(f, b_zip)
        self.assertEqual(b_zip.errors_json, [])
        self.assertEqual(b_zip.students.count(), 10)

    def test_e2e_cmp1048_golden_and_real(self):
        # Golden anonymized dataset (10 students, merged name, V absence warning)
        g_path = GOLDEN_DIR / "CMP1048_Golden_Anon.xlsx"
        b_gold = ImportBatch.objects.create(class_section=self.sec1048, source_filename="CMP1048_Golden_Anon.xlsx")
        with open(g_path, "rb") as f:
            import_gradebook_workbook(f, b_gold)
        self.assertEqual(b_gold.errors_json, [])
        self.assertEqual(b_gold.students.count(), 10)
        self.assertEqual(b_gold.students.first().student_id, "00230001")
        self.assertTrue(any("vắng" in w.lower() for w in b_gold.warnings_json))
        self._assert_clean_5_workbooks(b_gold, 10)

        # Real CMP1048 Tinh diem CLO (29 students)
        r_path = CMP1048_DIR / "CMP1048_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx"
        b_real = ImportBatch.objects.create(class_section=self.sec1048, source_filename="CMP1048_Real.xlsx")
        with open(r_path, "rb") as f:
            import_gradebook_workbook(f, b_real)
        self.assertEqual(b_real.errors_json, [])
        self.assertEqual(b_real.students.count(), 29)
        self._assert_clean_5_workbooks(b_real, 29)

    def test_e2e_cos120_zip(self):
        b120 = ImportBatch.objects.create(class_section=self.sec120, source_filename="Input_COS120.zip")
        with open(INPUT_COS120_ZIP, "rb") as f:
            import_gradebook_workbook(f, b120)
        self.assertEqual(b120.errors_json, [])
        self.assertEqual(b120.students.count(), 51)
        self.assertEqual(set(b120.summary_json["clos"].keys()), {"CLO1", "CLO2", "CLO3", "CLO4"})
        self._assert_clean_5_workbooks(b120, 51, expected_clos=4)

    def test_e2e_cos321_zip(self):
        b321 = ImportBatch.objects.create(class_section=self.sec321, source_filename="Input_COS321.zip")
        with open(INPUT_COS321_ZIP, "rb") as f:
            import_gradebook_workbook(f, b321)
        self.assertEqual(b321.errors_json, [])
        self.assertEqual(b321.students.count(), 25)
        self.assertEqual(set(b321.summary_json["clos"].keys()), {"CLO1", "CLO2", "CLO3"})
        # Formula swap warning detected in column L (e.g. J10*0.1+I10*0.15)
        self.assertTrue(any("hoán đổi" in w.lower() and "L10" in w for w in b321.warnings_json))
        # Absence warnings for 'V' rows
        self.assertTrue(any("vắng" in w.lower() for w in b321.warnings_json))
        # Discrepancy detected on 2380602307 (6.5 vs Excel 7.0 due to formula swap)
        tri = b321.students.get(student_id="2380602307")
        self.assertTrue(tri.has_discrepancy)
        self.assertEqual(tri.calc_qt, Decimal("6.5"))
        self.assertEqual(tri.excel_qt, Decimal("7.0"))
        self._assert_clean_5_workbooks(b321, 25, expected_clos=3)

    def test_nfr01_permissions_and_nfr02_reimport_and_reconciliation(self):
        # Unauthenticated redirects to login
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

        # Login as gv_cmp6086
        self.assertTrue(self.client.login(username="gv_cmp6086", password="demo1234"))
        g6 = GOLDEN_DIR / "CMP6086_Golden_Anon.xlsx"
        with open(g6, "rb") as f:
            up1 = SimpleUploadedFile("g6.xlsx", f.read(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp = self.client.post(reverse("dashboard"), {"action": "upload", "section_id": self.sec6086.id, "gradebook_file": up1})
        self.assertEqual(resp.status_code, 302)
        b1 = ImportBatch.objects.latest("id")

        # Download TinhDiemCLO endpoint returns 200 xlsx
        resp_tc = self.client.get(reverse("download_export", args=[b1.id, "tinh_clo"]))
        self.assertEqual(resp_tc.status_code, 200)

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

        # Verify gv_cos120 login & ZIP upload via dashboard
        self.client.logout()
        self.assertTrue(self.client.login(username="gv_cos120", password="demo1234"))
        with open(INPUT_COS321_ZIP, "rb") as f:
            up_zip = SimpleUploadedFile("cos321.zip", f.read(), content_type="application/zip")
        resp_zip = self.client.post(reverse("dashboard"), {"action": "upload", "section_id": self.sec321.id, "gradebook_file": up_zip})
        self.assertEqual(resp_zip.status_code, 302)
        b_zip = ImportBatch.objects.latest("id")
        self.assertEqual(b_zip.students.count(), 25)
