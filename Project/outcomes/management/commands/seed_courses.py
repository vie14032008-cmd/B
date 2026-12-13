from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from outcomes.models import ClassSection, CourseConfig
from outcomes.services.calculator import (
    CMP1048_DEFAULT_CONFIG,
    CMP6086_DEFAULT_CONFIG,
    COS120_DEFAULT_CONFIG,
    COS321_DEFAULT_CONFIG,
)


def _get_or_create_demo_user(username: str, first_name: str, last_name: str, email: str):
    User = get_user_model()
    user, created = User.objects.get_or_create(
        username=username,
        defaults={"first_name": first_name, "last_name": last_name, "email": email},
    )
    if created or not user.password or not user.has_usable_password():
        user.set_password("demo1234")
        user.save()
    return user


def ensure_courses_seeded() -> dict[str, tuple[CourseConfig, ClassSection]]:
    gv6086 = _get_or_create_demo_user("gv_cmp6086", "Bùi Danh", "Hường", "gv6086@example.edu.vn")
    gv1048 = _get_or_create_demo_user("gv_cmp1048", "Lê Nhật", "Tùng", "gv1048@example.edu.vn")
    gv_cos120 = _get_or_create_demo_user("gv_cos120", "Võ Tấn", "Dũng", "gv_cos120@example.edu.vn")

    result = {}
    for cfg_data, sec_defaults, owner in [
        (
            CMP6086_DEFAULT_CONFIG,
            {
                "class_code": "26DKHA1",
                "group_code": "01",
                "academic_year": "2026 – 2027",
                "semester": "1A",
                "cohort": "2026",
                "lecturer_name": "Bùi Danh Hường",
                "department": "Khoa CNTT",
                "program_name": "Công nghệ thông tin",
                "degree_level": "Đại học",
            },
            gv6086,
        ),
        (
            CMP1048_DEFAULT_CONFIG,
            {
                "class_code": "23DKHA1",
                "group_code": "01",
                "academic_year": "2026 – 2027",
                "semester": "1A",
                "cohort": "2023",
                "lecturer_name": "Lê Nhật Tùng",
                "department": "Khoa CNTT",
                "program_name": "Công nghệ thông tin",
                "degree_level": "Đại học",
            },
            gv1048,
        ),
        (
            COS120_DEFAULT_CONFIG,
            {
                "class_code": "25DTHB3",
                "group_code": "08",
                "academic_year": "2026 – 2027",
                "semester": "1A",
                "cohort": "2025",
                "lecturer_name": "Võ Tấn Dũng",
                "department": "Khoa CNTT",
                "program_name": "Công nghệ thông tin",
                "degree_level": "Đại học",
            },
            gv_cos120,
        ),
        (
            COS321_DEFAULT_CONFIG,
            {
                "class_code": "25DTHD1",
                "group_code": "12",
                "academic_year": "2026 – 2027",
                "semester": "1A",
                "cohort": "2025",
                "lecturer_name": "Võ Tấn Dũng",
                "department": "Khoa CNTT",
                "program_name": "Công nghệ thông tin",
                "degree_level": "Đại học",
            },
            gv_cos120,
        ),
    ]:
        cfg, _ = CourseConfig.objects.update_or_create(
            code=cfg_data["code"],
            version=cfg_data["version"],
            defaults={
                "name": cfg_data["name"],
                "rounding_mode": cfg_data["rounding_mode"],
                "individual_threshold": cfg_data["individual_threshold"],
                "class_threshold": cfg_data["class_threshold"],
                "clo_definitions": cfg_data["clo_definitions"],
                "plo_mappings": cfg_data["plo_mappings"],
                "assessment_rules": cfg_data["assessment_rules"],
                "is_active": True,
            },
        )
        sec, created = ClassSection.objects.get_or_create(
            course_config=cfg,
            class_code=sec_defaults["class_code"],
            group_code=sec_defaults["group_code"],
            academic_year=sec_defaults["academic_year"],
            semester=sec_defaults["semester"],
            defaults={**sec_defaults, "owner": owner},
        )
        if not created and sec.owner is None:
            sec.owner = owner
            sec.save(update_fields=["owner"])
        result[cfg_data["code"]] = (cfg, sec)
    return result


class Command(BaseCommand):
    help = "Seed CMP6086, CMP1048, COS120, and COS321 CourseConfig, default ClassSections, and demo lecturer accounts"

    def handle(self, *args, **options):
        res = ensure_courses_seeded()
        for code, (cfg, sec) in res.items():
            self.stdout.write(self.style.SUCCESS(f"Seeded {cfg} and {sec} (owner={sec.owner})"))
