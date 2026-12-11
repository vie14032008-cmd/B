from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from outcomes.models import ClassSection, CourseConfig
from outcomes.services.calculator import CMP1048_DEFAULT_CONFIG, CMP6086_DEFAULT_CONFIG


def ensure_courses_seeded() -> dict[str, tuple[CourseConfig, ClassSection]]:
    User = get_user_model()
    gv6086, created6086 = User.objects.get_or_create(
        username="gv_cmp6086",
        defaults={"first_name": "Bùi Danh", "last_name": "Hường", "email": "gv6086@example.edu.vn"},
    )
    if created6086 or not gv6086.password or not gv6086.has_usable_password():
        gv6086.set_password("demo1234")
        gv6086.save()

    gv1048, created1048 = User.objects.get_or_create(
        username="gv_cmp1048",
        defaults={"first_name": "Lê Nhật", "last_name": "Tùng", "email": "gv1048@example.edu.vn"},
    )
    if created1048 or not gv1048.password or not gv1048.has_usable_password():
        gv1048.set_password("demo1234")
        gv1048.save()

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
    help = "Seed CMP6086 and CMP1048 CourseConfig, default ClassSections, and demo lecturer accounts"

    def handle(self, *args, **options):
        res = ensure_courses_seeded()
        for code, (cfg, sec) in res.items():
            self.stdout.write(self.style.SUCCESS(f"Seeded {cfg} and {sec} (owner={sec.owner})"))
