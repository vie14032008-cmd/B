from django.conf import settings
from django.db import models


class CourseConfig(models.Model):
    """Course-level CLO/PLO configuration and assessment weight rules."""

    code = models.CharField(max_length=20)
    name = models.CharField(max_length=200)
    version = models.CharField(max_length=32, default="2026.1")
    rounding_mode = models.CharField(max_length=32, default="mround_0.5")
    individual_threshold = models.DecimalField(max_digits=4, decimal_places=2, default=0.60)
    class_threshold = models.DecimalField(max_digits=4, decimal_places=2, default=0.70)
    clo_definitions = models.JSONField(default=dict)
    plo_mappings = models.JSONField(default=list)
    assessment_rules = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("code", "version")
        ordering = ["code", "-version"]

    def __str__(self) -> str:
        return f"{self.code} - {self.name} (v{self.version})"


class ClassSection(models.Model):
    """A specific class offering for a course configuration."""

    course_config = models.ForeignKey(CourseConfig, on_delete=models.PROTECT, related_name="sections")
    class_code = models.CharField(max_length=50)
    group_code = models.CharField(max_length=20, default="01")
    academic_year = models.CharField(max_length=32, default="2026 – 2027")
    semester = models.CharField(max_length=16, default="1A")
    cohort = models.CharField(max_length=16, default="2026")
    lecturer_name = models.CharField(max_length=120)
    department = models.CharField(max_length=120, default="Khoa CNTT")
    program_name = models.CharField(max_length=120, default="Công nghệ thông tin")
    degree_level = models.CharField(max_length=64, default="Đại học")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="class_sections",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.course_config.code} | Nhóm {self.group_code} | Lớp {self.class_code}"


class ImportBatch(models.Model):
    """One import & calculation run for a class section."""

    STATUS_CHOICES = [
        ("draft", "Nháp"),
        ("validated", "Đã kiểm tra dữ liệu"),
        ("calculated", "Đã tính"),
        ("reconciling", "Đang đối soát"),
        ("finalized", "Hoàn tất"),
    ]

    class_section = models.ForeignKey(ClassSection, on_delete=models.CASCADE, related_name="batches")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="import_batches",
    )
    source_filename = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    errors_json = models.JSONField(default=list)
    warnings_json = models.JSONField(default=list)
    summary_json = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Batch #{self.id} ({self.class_section.class_code}) - {self.get_status_display()}"

    @property
    def open_discrepancy_count(self) -> int:
        open_count = 0
        for row in self.students.filter(has_discrepancy=True).prefetch_related("decisions"):
            decided_fields = {d.field_name for d in row.decisions.all()}
            if any(f not in decided_fields for f in row.discrepancy_fields):
                open_count += 1
        return open_count


class StudentScore(models.Model):
    """Per-student raw scores, calculated CLO/HP scores, and source cell traceability."""

    batch = models.ForeignKey(ImportBatch, on_delete=models.CASCADE, related_name="students")
    row_no = models.PositiveIntegerField()
    student_id = models.CharField(max_length=32)
    last_name = models.CharField(max_length=120)
    first_name = models.CharField(max_length=80, blank=True, default="")
    raw_scores = models.JSONField(default=dict)
    source_cells = models.JSONField(default=dict)

    excel_qt = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    excel_ck = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    excel_total = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    calc_qt_raw = models.DecimalField(max_digits=6, decimal_places=4, null=True, blank=True)
    calc_qt = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    calc_ck_raw = models.DecimalField(max_digits=6, decimal_places=4, null=True, blank=True)
    calc_ck = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    calc_total = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    calc_total_mround = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    clo_scores = models.JSONField(default=dict)
    clo_passed = models.JSONField(default=dict)
    has_discrepancy = models.BooleanField(default=False)
    discrepancy_fields = models.JSONField(default=list)

    class Meta:
        ordering = ["row_no"]

    @property
    def full_name(self) -> str:
        return f"{self.last_name} {self.first_name}".strip()


class ReconciliationDecision(models.Model):
    """Lecturer decision and reason when calculated score differs from Excel score."""

    SOURCE_CHOICES = [
        ("calc", "Dùng điểm ứng dụng tính"),
        ("excel", "Giữ điểm Excel"),
        ("custom", "Nhập giá trị khác"),
    ]

    student_score = models.ForeignKey(StudentScore, on_delete=models.CASCADE, related_name="decisions")
    field_name = models.CharField(max_length=20)
    calc_value = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    excel_value = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    chosen_source = models.CharField(max_length=16, choices=SOURCE_CHOICES)
    chosen_value = models.DecimalField(max_digits=5, decimal_places=2)
    reason = models.TextField()
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    decided_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student_score", "field_name")
        ordering = ["field_name"]
