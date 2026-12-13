from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from outcomes.management.commands.seed_courses import ensure_courses_seeded
from outcomes.models import (
    ClassSection,
    CourseConfig,
    ImportBatch,
    ReconciliationDecision,
    StudentScore,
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


def _check_section_access(user, section: ClassSection) -> None:
    """Enforce per-lecturer class ownership (NFR01)."""
    if user.is_superuser:
        return
    if section.owner_id is not None and section.owner_id != user.id:
        raise PermissionDenied("Bạn không có quyền truy cập lớp học phần này.")


def login_view(request):
    ensure_courses_seeded()
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Tên đăng nhập hoặc mật khẩu không đúng.")
    return render(request, "outcomes/login.html")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def dashboard(request):
    """Home page: select class section owned by user, preview rules, upload Excel gradebook, view recent batches."""
    ensure_courses_seeded()
    configs = CourseConfig.objects.filter(is_active=True)
    if request.user.is_superuser:
        sections = ClassSection.objects.select_related("course_config").all()
        batches = ImportBatch.objects.select_related("class_section", "class_section__course_config")[:20]
    else:
        sections = ClassSection.objects.select_related("course_config").filter(owner=request.user)
        batches = ImportBatch.objects.select_related("class_section", "class_section__course_config").filter(
            class_section__owner=request.user
        )[:20]

    if request.method == "POST":
        action = request.POST.get("action", "upload")
        if action == "create_section":
            cfg = get_object_or_404(CourseConfig, pk=request.POST.get("course_config_id"))
            sec = ClassSection.objects.create(
                course_config=cfg,
                class_code=request.POST.get("class_code", "").strip() or "26DKHA1",
                group_code=request.POST.get("group_code", "").strip() or "01",
                academic_year=request.POST.get("academic_year", "").strip() or "2026 – 2027",
                semester=request.POST.get("semester", "").strip() or "1A",
                cohort=request.POST.get("cohort", "").strip() or "2026",
                lecturer_name=request.POST.get("lecturer_name", "").strip() or request.user.get_full_name() or request.user.username,
                department=request.POST.get("department", "").strip() or "Khoa CNTT",
                owner=request.user,
            )
            messages.success(request, f"Đã tạo lớp {sec}.")
            return redirect("dashboard")

        section = get_object_or_404(ClassSection, pk=request.POST.get("section_id"))
        _check_section_access(request.user, section)

        uploaded = request.FILES.get("gradebook_file")
        if not uploaded:
            messages.error(request, "Vui lòng chọn tệp Excel (.xlsx) hoặc gói (.zip) để nạp.")
            return redirect("dashboard")
        lower_name = uploaded.name.lower()
        if not (lower_name.endswith(".xlsx") or lower_name.endswith(".zip")):
            messages.error(request, "Chỉ hỗ trợ định dạng .xlsx hoặc .zip.")
            return redirect("dashboard")

        batch = ImportBatch.objects.create(
            class_section=section,
            uploaded_by=request.user,
            source_filename=uploaded.name,
            status="draft",
        )
        import_gradebook_workbook(uploaded, batch)
        if batch.errors_json:
            messages.warning(request, f"Đã nạp {uploaded.name} nhưng có {len(batch.errors_json)} lỗi cần kiểm tra.")
        else:
            messages.success(request, f"Đã nạp và tính CLO cho {batch.students.count()} sinh viên.")
        return redirect("batch_detail", batch_id=batch.id)

    return render(
        request,
        "outcomes/dashboard.html",
        {
            "configs": configs,
            "sections": sections,
            "batches": batches,
        },
    )


@login_required
def batch_detail(request, batch_id: int):
    """Batch detail: 3-zone view with CLO summary, student table, discrepancy reconciliation, and 4-file export."""
    batch = get_object_or_404(
        ImportBatch.objects.select_related("class_section", "class_section__course_config"),
        pk=batch_id,
    )
    _check_section_access(request.user, batch.class_section)

    filter_mode = request.GET.get("filter", "all")
    students_qs = batch.students.all().prefetch_related("decisions")
    if filter_mode == "discrepancy":
        students_qs = students_qs.filter(has_discrepancy=True)

    students = []
    for st in students_qs:
        decisions_map = {d.field_name: d for d in st.decisions.all()}
        students.append(
            {
                "obj": st,
                "decisions": decisions_map,
                "eff_qt": decisions_map["QT"].chosen_value if "QT" in decisions_map else st.calc_qt,
                "eff_ck": decisions_map["CK"].chosen_value if "CK" in decisions_map else st.calc_ck,
                "eff_hp": decisions_map["HP"].chosen_value if "HP" in decisions_map else st.calc_total,
            }
        )

    return render(
        request,
        "outcomes/batch_detail.html",
        {
            "batch": batch,
            "course_code": batch.class_section.course_config.code,
            "students": students,
            "filter_mode": filter_mode,
            "open_discrepancies": batch.open_discrepancy_count,
        },
    )


@login_required
@require_POST
def save_decision(request, batch_id: int, student_id: int):
    """Save a reconciliation decision with mandatory reason for one discrepant field."""
    batch = get_object_or_404(ImportBatch.objects.select_related("class_section"), pk=batch_id)
    _check_section_access(request.user, batch.class_section)

    student = get_object_or_404(StudentScore, pk=student_id, batch=batch)
    field_name = request.POST.get("field_name", "").strip()
    chosen_source = request.POST.get("chosen_source", "calc")
    reason = request.POST.get("reason", "").strip()

    if not reason:
        messages.error(request, "Bắt buộc nhập lý do khi xác nhận ngoại lệ.")
        return redirect("batch_detail", batch_id=batch.id)

    calc_map = {"QT": student.calc_qt, "CK": student.calc_ck, "HP": student.calc_total}
    excel_map = {"QT": student.excel_qt, "CK": student.excel_ck, "HP": student.excel_total}
    calc_val = calc_map.get(field_name)
    excel_val = excel_map.get(field_name)

    if chosen_source == "calc":
        chosen_val = calc_val
    elif chosen_source == "excel":
        chosen_val = excel_val if excel_val is not None else calc_val
    else:
        try:
            chosen_val = Decimal(request.POST.get("custom_value", "").replace(",", "."))
        except (InvalidOperation, ValueError):
            messages.error(request, "Giá trị tùy chỉnh không hợp lệ.")
            return redirect("batch_detail", batch_id=batch.id)

    ReconciliationDecision.objects.update_or_create(
        student_score=student,
        field_name=field_name,
        defaults={
            "calc_value": calc_val,
            "excel_value": excel_val,
            "chosen_source": chosen_source,
            "chosen_value": chosen_val,
            "reason": reason,
            "decided_by": request.user,
        },
    )
    messages.success(request, f"Đã lưu quyết định {field_name} cho MSSV {student.student_id}.")
    return redirect("batch_detail", batch_id=batch.id)


@login_required
@require_POST
def finalize_batch(request, batch_id: int):
    """Lock batch only when there are no blocking errors and no open discrepancies."""
    batch = get_object_or_404(ImportBatch.objects.select_related("class_section"), pk=batch_id)
    _check_section_access(request.user, batch.class_section)

    if batch.errors_json:
        messages.error(request, "Không thể chốt vì còn lỗi dữ liệu đầu vào.")
        return redirect("batch_detail", batch_id=batch.id)
    if batch.open_discrepancy_count > 0:
        messages.error(request, f"Còn {batch.open_discrepancy_count} dòng chênh lệch chưa có lý do xác nhận.")
        return redirect("batch_detail", batch_id=batch.id)
    batch.status = "finalized"
    batch.save(update_fields=["status", "updated_at"])
    messages.success(request, "Đã chốt hồ sơ thành công! Bạn có thể tải bộ 5 tệp Excel QT06.")
    return redirect("batch_detail", batch_id=batch.id)


@login_required
def download_export(request, batch_id: int, kind: str):
    """Download one of the 4 QT06 Excel workbooks or a combined ZIP."""
    batch = get_object_or_404(
        ImportBatch.objects.select_related("class_section", "class_section__course_config"),
        pk=batch_id,
    )
    _check_section_access(request.user, batch.class_section)

    code = batch.class_section.course_config.code
    cls = batch.class_section.class_code

    if kind == "zip":
        data = export_all_zip(batch)
        resp = HttpResponse(data, content_type="application/zip")
        resp["Content-Disposition"] = f'attachment; filename="QT06_{code}_{cls}.zip"'
        return resp

    exporters = {
        "bm02b": (export_bm02b, f"2024_BM02b_QT06_{code}_{cls}.xlsx"),
        "bm04": (export_bm04, f"2024_BM04_QT06_{code}_{cls}.xlsx"),
        "bm05ab": (export_bm05ab, f"2024_BM05a,b_QT06_{code}_{cls}.xlsx"),
        "bm06": (export_bm06, f"2024_BM06_QT06_{code}_{cls}.xlsx"),
        "tinh_clo": (export_tinh_clo, f"{code}_Tinh diem CLO (Bang 1, Bang 2, Tong hop).xlsx"),
    }
    if kind not in exporters:
        return HttpResponse("Loại biểu mẫu không hợp lệ.", status=400)
    fn, filename = exporters[kind]
    data = fn(batch)
    resp = HttpResponse(
        data,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp
