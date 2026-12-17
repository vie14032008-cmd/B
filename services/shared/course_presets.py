"""Authoritative course presets for CMP6086, CMP1048, COS120, COS120_CHECKLIST, and COS321."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from services.shared.schemas import AssessmentCriterion, CloDefinition, CoursePreset, PloMapping


COURSE_PRESETS: dict[str, CoursePreset] = {
    "CMP6086": CoursePreset(
        code="CMP6086",
        name="Nhập môn ngành Khoa học dữ liệu",
        english_name="Introduction to Data Science",
        credits="3 (2, 1)",
        total_hours="30 + 45",
        version="2026.1",
        qt_weight=0.5,
        ck_weight=0.5,
        has_ck=True,
        rounding_mode="mround_0.5",
        individual_threshold=0.60,
        class_threshold=0.70,
        criteria=[
            AssessmentCriterion(
                key="AT",
                label="Chuyên cần, tích cực",
                component="QT",
                weight_hp=0.20,
                weight_in_component=0.40,
                clo_splits={"CLO4": 0.20},
            ),
            AssessmentCriterion(
                key="CW1",
                label="Bài tập cá nhân",
                component="QT",
                weight_hp=0.10,
                weight_in_component=0.20,
                clo_splits={"CLO1": 0.10},
            ),
            AssessmentCriterion(
                key="CW2",
                label="Bài tập nhóm",
                component="QT",
                weight_hp=0.10,
                weight_in_component=0.20,
                clo_splits={"CLO2": 0.10},
            ),
            AssessmentCriterion(
                key="EXAM",
                label="Bài thu hoạch kiến tập",
                component="QT",
                weight_hp=0.10,
                weight_in_component=0.20,
                clo_splits={"CLO3": 0.10},
            ),
            AssessmentCriterion(
                key="PRE_TC1",
                label="TC1 Nội dung báo cáo và trình bày",
                component="CK",
                weight_hp=0.15,
                weight_in_component=0.30,
                clo_splits={"CLO2": 0.15},
            ),
            AssessmentCriterion(
                key="PRE_TC2",
                label="TC2 Ứng dụng AI và kỹ năng học tập",
                component="CK",
                weight_hp=0.15,
                weight_in_component=0.30,
                clo_splits={"CLO2": 0.15},
            ),
            AssessmentCriterion(
                key="PRE_TC3",
                label="TC3 Phản ánh nghề nghiệp và kiến tập",
                component="CK",
                weight_hp=0.10,
                weight_in_component=0.20,
                clo_splits={"CLO3": 0.10},
            ),
            AssessmentCriterion(
                key="PRE_TC4",
                label="TC4 Vấn đáp",
                component="CK",
                weight_hp=0.10,
                weight_in_component=0.20,
                clo_splits={"CLO3": 0.10},
            ),
        ],
        clos=[
            CloDefinition(
                code="CLO1",
                weight=0.10,
                max_point=1.0,
                plo="PLO6",
                pi="PI6.1",
                description="Nhận biết được tổng quan về ngành học, cấu trúc chương trình đào tạo, yêu cầu và khả năng sau khi tốt nghiệp.",
            ),
            CloDefinition(
                code="CLO2",
                weight=0.40,
                max_point=4.0,
                plo="PLO4",
                pi="PI4.1",
                description="Trình bày được các kỹ năng học đại học, năng lực số và ứng dụng AI cho học tập.",
            ),
            CloDefinition(
                code="CLO3",
                weight=0.30,
                max_point=3.0,
                plo="PLO6",
                pi="PI6.2",
                description="Vận dụng được kiến thức và kỹ năng đã học để tham gia kiến tập và định hướng nghề nghiệp.",
            ),
            CloDefinition(
                code="CLO4",
                weight=0.20,
                max_point=2.0,
                plo="PLO6",
                pi="PI6.3",
                description="Thể hiện thái độ chuyên cần và tích cực trong học tập để tự điều chỉnh và phát triển năng lực học tập suốt đời.",
            ),
        ],
        plo_mappings=[
            PloMapping(
                plo="PLO4",
                pi="PI4.1",
                description="Sử dụng công nghệ mới trong quản lý hoạt động chuyên môn.",
                evidence="Bài tập nhóm + Báo cáo môn học - CLO2",
            ),
            PloMapping(
                plo="PLO6",
                pi="PI6.1",
                description="Nhận biết được cơ hội khởi nghiệp.",
                evidence="Bài tập cá nhân - CLO1",
            ),
            PloMapping(
                plo="PLO6",
                pi="PI6.2",
                description="Thể hiện tư duy khởi nghiệp trong các tình huống kỹ thuật.",
                evidence="Bài thu hoạch kiến tập - CLO3",
            ),
            PloMapping(
                plo="PLO6",
                pi="PI6.3",
                description="Thích ứng nhanh với môi trường làm việc, có ý tưởng sáng tạo để tạo việc làm cho mình và cho người khác.",
                evidence="Chuyên cần - CLO4",
            ),
        ],
        notes=[
            "QT = MROUND(0.4*AT + 0.2*CW1 + 0.2*CW2 + 0.2*EXAM, 0.5)",
            "CK = MROUND(0.3*PRE_TC1 + 0.3*PRE_TC2 + 0.2*PRE_TC3 + 0.2*PRE_TC4, 0.5)",
            "HP (BM05a) = ROUND((QT + CK)/2, 1); HP (TongHop_CLO) = MROUND((QT + CK)/2, 0.5)",
        ],
    ),
    "CMP1048": CoursePreset(
        code="CMP1048",
        name="Mạng xã hội",
        english_name="Social Networks",
        credits="3",
        total_hours="45",
        version="2026.1",
        qt_weight=0.5,
        ck_weight=0.5,
        has_ck=True,
        rounding_mode="round_0.1",
        individual_threshold=0.60,
        class_threshold=0.70,
        criteria=[
            AssessmentCriterion(
                key="AT",
                label="Chuyên cần, tích cực",
                component="QT",
                weight_hp=0.15,
                weight_in_component=0.30,
                clo_splits={},
            ),
            AssessmentCriterion(
                key="CW",
                label="Bài tập về nhà",
                component="QT",
                weight_hp=0.15,
                weight_in_component=0.30,
                clo_splits={"CLO1": 0.15},
            ),
            AssessmentCriterion(
                key="EXAM",
                label="Bài kiểm tra tại lớp",
                component="QT",
                weight_hp=0.20,
                weight_in_component=0.40,
                clo_splits={"CLO2": 0.20},
            ),
            AssessmentCriterion(
                key="PRE_TC1",
                label="TC1 Nội dung báo cáo",
                component="CK",
                weight_hp=0.25,
                weight_in_component=0.50,
                clo_splits={"CLO2": 0.20, "CLO4": 0.05},
            ),
            AssessmentCriterion(
                key="PRE_TC2",
                label="TC2 Kỹ năng trình bày",
                component="CK",
                weight_hp=0.05,
                weight_in_component=0.10,
                clo_splits={"CLO3": 0.05},
            ),
            AssessmentCriterion(
                key="PRE_TC3",
                label="TC3 Trả lời câu hỏi",
                component="CK",
                weight_hp=0.10,
                weight_in_component=0.20,
                clo_splits={"CLO2": 0.10},
            ),
            AssessmentCriterion(
                key="PRE_TC4",
                label="TC4 Làm việc nhóm",
                component="CK",
                weight_hp=0.10,
                weight_in_component=0.20,
                clo_splits={"CLO3": 0.10},
            ),
        ],
        clos=[
            CloDefinition(
                code="CLO1",
                weight=0.15,
                max_point=1.5,
                plo="PLO2",
                pi="PI2.2",
                description="Thiết kế, xây dựng và lập trình một mạng xã hội phục vụ mục đích cụ thể.",
            ),
            CloDefinition(
                code="CLO2",
                weight=0.50,
                max_point=5.0,
                plo="PLO3",
                pi="PI3.2",
                description="Đánh giá, khai thác các mạng xã hội có sẵn phục vụ cho các ý tưởng phát triển của cá nhân và đơn vị.",
            ),
            CloDefinition(
                code="CLO3",
                weight=0.15,
                max_point=1.5,
                plo="PLO4",
                pi="PI4.1",
                description="Lập luận, phân tích và giải quyết các vấn đề phân tích trong lĩnh vực công nghệ thông tin như: phát triển mạng xã hội.",
            ),
            CloDefinition(
                code="CLO4",
                weight=0.05,
                max_point=0.5,
                plo="PLO5",
                pi="PI5.3",
                description="Đọc hiểu tài liệu tiếng Anh để tìm hiểu kiến thức và công nghệ mới.",
            ),
        ],
        plo_mappings=[
            PloMapping(
                plo="PLO2",
                pi="PI2.2",
                description="Xây dựng các giải pháp khả thi để giải quyết các vấn đề thuộc lĩnh vực CNTT",
                evidence="Điểm bài tập về nhà (CLO1)",
            ),
            PloMapping(
                plo="PLO3",
                pi="PI3.2",
                description="Phân tích và đánh giá các giải pháp công nghệ",
                evidence="Điểm bài kiểm tra tại lớp; điểm Nội dung và Trả lời câu hỏi của báo cáo đề tài (CLO2)",
            ),
            PloMapping(
                plo="PLO4",
                pi="PI4.1",
                description="Sử dụng công nghệ mới và kỹ năng giao tiếp, làm việc nhóm",
                evidence="Điểm kỹ năng trình bày và làm việc nhóm của báo cáo đề tài (CLO3)",
            ),
            PloMapping(
                plo="PLO5",
                pi="PI5.3",
                description="Tự học và đọc hiểu tài liệu chuyên ngành tiếng Anh",
                evidence="Điểm tiêu chí Nội dung bài trình bày của báo cáo đề tài (CLO4)",
            ),
        ],
        notes=[
            "AT (15%) nằm ngoài 4 CLO (Tổng trọng số 4 CLO = 85% = 8.5 điểm).",
            "PRE_TC1 (25%) chia 1-nhiều: 20% CLO2 + 5% CLO4.",
        ],
    ),
    "COS120": CoursePreset(
        code="COS120",
        name="Cấu trúc dữ liệu và giải thuật",
        english_name="Data Structures and Algorithms",
        credits="3 (3, 0)",
        total_hours="45",
        version="2026.1",
        qt_weight=0.5,
        ck_weight=0.5,
        has_ck=True,
        rounding_mode="mround_0.5",
        individual_threshold=0.60,
        class_threshold=0.70,
        criteria=[
            AssessmentCriterion(
                key="AT",
                label="Chuyên cần, tích cực",
                component="QT",
                weight_hp=0.20,
                weight_in_component=0.40,
                clo_splits={"CLO4": 0.20},
            ),
            AssessmentCriterion(
                key="CW",
                label="Bài tập về nhà",
                component="QT",
                weight_hp=0.15,
                weight_in_component=0.30,
                clo_splits={"CLO1": 0.05, "CLO2": 0.05, "CLO3": 0.05},
            ),
            AssessmentCriterion(
                key="MID",
                label="Kiểm tra giữa kỳ",
                component="QT",
                weight_hp=0.15,
                weight_in_component=0.30,
                clo_splits={"CLO1": 0.10, "CLO3": 0.05},
            ),
            AssessmentCriterion(
                key="BAI1",
                label="Bài 1: Sắp xếp & Tìm kiếm (max 2.0đ)",
                component="CK",
                weight_hp=0.10,
                weight_in_component=0.20,
                max_raw=2.0,
                scoring_mode="additive",
                clo_splits={"CLO1": 0.25, "CLO3": 0.25},
                clo_rational_splits={"CLO1": (1, 4), "CLO3": (1, 4)},
            ),
            AssessmentCriterion(
                key="BAI2",
                label="Bài 2: Danh sách liên kết đơn (max 3.0đ)",
                component="CK",
                weight_hp=0.15,
                weight_in_component=0.30,
                max_raw=3.0,
                scoring_mode="additive",
                clo_splits={"CLO1": 1 / 3, "CLO2": 1 / 6},
                clo_rational_splits={"CLO1": (1, 3), "CLO2": (1, 6)},
            ),
            AssessmentCriterion(
                key="BAI3",
                label="Bài 3: Stack (max 2.0đ)",
                component="CK",
                weight_hp=0.10,
                weight_in_component=0.20,
                max_raw=2.0,
                scoring_mode="additive",
                clo_splits={"CLO1": 0.25, "CLO3": 0.25},
                clo_rational_splits={"CLO1": (1, 4), "CLO3": (1, 4)},
            ),
            AssessmentCriterion(
                key="BAI4",
                label="Bài 4: Cây nhị phân / BST (max 3.0đ)",
                component="CK",
                weight_hp=0.15,
                weight_in_component=0.30,
                max_raw=3.0,
                scoring_mode="additive",
                clo_splits={"CLO1": 1 / 6, "CLO3": 1 / 3},
                clo_rational_splits={"CLO1": (1, 6), "CLO3": (1, 3)},
            ),
        ],
        clos=[
            CloDefinition(
                code="CLO1",
                weight=0.40,
                max_point=4.0,
                plo="PLO2",
                pi="PI2.1",
                description="Biểu diễn được các cấu trúc dữ liệu phù hợp cho bài toán tìm kiếm, sắp xếp, danh sách liên kết, hàng đợi, ngăn xếp, cây nhị phân và bảng băm.",
            ),
            CloDefinition(
                code="CLO2",
                weight=0.10,
                max_point=1.0,
                plo="PLO2",
                pi="PI2.2",
                description="Phân tích được độ phức tạp trong các giải thuật.",
            ),
            CloDefinition(
                code="CLO3",
                weight=0.30,
                max_point=3.0,
                plo="PLO3",
                pi="PI2.3",
                description="Áp dụng cấu trúc dữ liệu và giải thuật phù hợp để giải quyết các bài toán cụ thể.",
            ),
            CloDefinition(
                code="CLO4",
                weight=0.20,
                max_point=2.0,
                plo="PLO6",
                pi="PI6.3",
                description="Thể hiện thái độ chuyên cần và tích cực trong học tập để tự điều chỉnh và phát triển năng lực học tập suốt đời.",
            ),
        ],
        plo_mappings=[
            PloMapping(
                plo="PLO2",
                pi="PI2.1",
                description="Phân tích và nhận diện các vấn đề cần giải quyết trong lĩnh vực CNTT.",
                evidence="Bài tập, Kiểm tra giữa kỳ, Thi cuối kỳ (CLO1)",
            ),
            PloMapping(
                plo="PLO2",
                pi="PI2.2",
                description="Xây dựng và thực thi các giải pháp khả thi dựa trên kiến thức chuyên ngành.",
                evidence="Bài tập (Bài 1-2), Câu 2.3 Thi cuối kỳ (CLO2)",
            ),
            PloMapping(
                plo="PLO2",
                pi="PI2.3",
                description="Áp dụng cấu trúc dữ liệu và giải thuật giải quyết bài toán cụ thể (Lưu ý: DCCT ghi nhầm PLO3, PLO-PI chuẩn thuộc PLO2).",
                evidence="Bài tập, Kiểm tra giữa kỳ, Thi cuối kỳ (CLO3)",
            ),
            PloMapping(
                plo="PLO6",
                pi="PI6.3",
                description="Thích ứng và phát triển năng lực học tập suốt đời.",
                evidence="Chuyên cần, tích cực (CLO4)",
            ),
        ],
        notes=[
            "CK dùng thang điểm cộng trực tiếp (Bài 1 max 2đ, Bài 2 max 3đ, Bài 3 max 2đ, Bài 4 max 3đ = 10đ) theo Khung đề thi 2026.",
            "Không có cột tiểu mục (1.1, 1.2, 2.1...) trong sheet 'Điểm thi CK', nên tách CLO theo tỷ lệ Khung đề thi 2026.",
            "Lưu ý DCCT mục 10 ghi nhầm PI2.3 thuộc PLO3; đối chiếu PLO-PI.pdf là PLO2.",
        ],
    ),
    "COS120_CHECKLIST": CoursePreset(
        code="COS120_CHECKLIST",
        name="Cấu trúc dữ liệu và giải thuật (Checklist)",
        english_name="Data Structures and Algorithms (Checklist Mapping)",
        credits="3 (3, 0)",
        total_hours="45",
        version="2026.1-checklist",
        qt_weight=0.5,
        ck_weight=0.5,
        has_ck=True,
        rounding_mode="mround_0.5",
        individual_threshold=0.60,
        class_threshold=0.70,
        criteria=[
            AssessmentCriterion(
                key="AT",
                label="Chuyên cần, tích cực",
                component="QT",
                weight_hp=0.20,
                weight_in_component=0.40,
                clo_splits={"CLO4": 0.20},
            ),
            AssessmentCriterion(
                key="CW",
                label="Bài tập về nhà",
                component="QT",
                weight_hp=0.15,
                weight_in_component=0.30,
                clo_splits={"CLO1": 0.05, "CLO2": 0.05, "CLO3": 0.05},
            ),
            AssessmentCriterion(
                key="MID",
                label="Kiểm tra giữa kỳ",
                component="QT",
                weight_hp=0.15,
                weight_in_component=0.30,
                clo_splits={"CLO1": 0.10, "CLO3": 0.05},
            ),
            AssessmentCriterion(
                key="BAI1",
                label="Bài 1 (CK Checklist 30% CLO1 / 20% CLO3)",
                component="CK",
                weight_hp=0.10,
                weight_in_component=0.20,
                max_raw=2.0,
                scoring_mode="additive",
                clo_splits={"CLO1": 0.30, "CLO3": 0.20},
                clo_rational_splits={"CLO1": (3, 10), "CLO3": (2, 10)},
            ),
            AssessmentCriterion(
                key="BAI2",
                label="Bài 2 (CK Checklist 30% CLO1 / 20% CLO3)",
                component="CK",
                weight_hp=0.15,
                weight_in_component=0.30,
                max_raw=3.0,
                scoring_mode="additive",
                clo_splits={"CLO1": 0.30, "CLO3": 0.20},
                clo_rational_splits={"CLO1": (3, 10), "CLO3": (2, 10)},
            ),
            AssessmentCriterion(
                key="BAI3",
                label="Bài 3 (CK Checklist 30% CLO1 / 20% CLO3)",
                component="CK",
                weight_hp=0.10,
                weight_in_component=0.20,
                max_raw=2.0,
                scoring_mode="additive",
                clo_splits={"CLO1": 0.30, "CLO3": 0.20},
                clo_rational_splits={"CLO1": (3, 10), "CLO3": (2, 10)},
            ),
            AssessmentCriterion(
                key="BAI4",
                label="Bài 4 (CK Checklist 30% CLO1 / 20% CLO3)",
                component="CK",
                weight_hp=0.15,
                weight_in_component=0.30,
                max_raw=3.0,
                scoring_mode="additive",
                clo_splits={"CLO1": 0.30, "CLO3": 0.20},
                clo_rational_splits={"CLO1": (3, 10), "CLO3": (2, 10)},
            ),
        ],
        clos=[
            CloDefinition(
                code="CLO1",
                weight=0.45,
                max_point=4.5,
                plo="PLO2",
                pi="PI2.1",
                description="Biểu diễn được các cấu trúc dữ liệu phù hợp (Checklist: 5% BT + 10% KT + 30% CK).",
            ),
            CloDefinition(
                code="CLO2",
                weight=0.05,
                max_point=0.5,
                plo="PLO2",
                pi="PI2.2",
                description="Phân tích được độ phức tạp trong các giải thuật (Checklist: 5% BT).",
            ),
            CloDefinition(
                code="CLO3",
                weight=0.30,
                max_point=3.0,
                plo="PLO2",
                pi="PI2.3",
                description="Áp dụng cấu trúc dữ liệu phù hợp (Checklist: 5% BT + 5% KT + 20% CK).",
            ),
            CloDefinition(
                code="CLO4",
                weight=0.20,
                max_point=2.0,
                plo="PLO6",
                pi="PI6.3",
                description="Thể hiện thái độ chuyên cần và tích cực trong học tập.",
            ),
        ],
        plo_mappings=[],
        notes=["Biến thể ánh xạ tỷ trọng theo CheckList PDF (CK: 30% CLO1 + 20% CLO3)."],
    ),
    "COS321": CoursePreset(
        code="COS321",
        name="Thực hành cấu trúc dữ liệu và giải thuật",
        english_name="Practice: Data Structures and Algorithms",
        credits="1 (0, 1)",
        total_hours="30",
        version="2026.1",
        qt_weight=1.0,
        ck_weight=0.0,
        has_ck=False,
        rounding_mode="mround_0.5",
        individual_threshold=0.60,
        class_threshold=0.70,
        criteria=[
            AssessmentCriterion(
                key="AT",
                label="Chuyên cần, tích cực",
                component="QT",
                weight_hp=0.30,
                weight_in_component=0.30,
                clo_splits={"CLO3": 0.30},
            ),
            AssessmentCriterion(
                key="TH1",
                label="Buổi 1: Tìm kiếm và Sắp xếp",
                component="QT",
                weight_hp=0.10,
                weight_in_component=0.10,
                clo_splits={"CLO1": 0.10},
            ),
            AssessmentCriterion(
                key="TH2",
                label="Buổi 2: Danh sách liên kết đơn",
                component="QT",
                weight_hp=0.10,
                weight_in_component=0.10,
                clo_splits={"CLO1": 0.10},
            ),
            AssessmentCriterion(
                key="TH3",
                label="Buổi 3: DSLK đơn với dữ liệu cấu trúc",
                component="QT",
                weight_hp=0.15,
                weight_in_component=0.15,
                clo_splits={"CLO1": 0.15},
            ),
            AssessmentCriterion(
                key="TH4",
                label="Buổi 4: Stack & Queue",
                component="QT",
                weight_hp=0.10,
                weight_in_component=0.10,
                clo_splits={"CLO2": 0.10},
            ),
            AssessmentCriterion(
                key="TH5",
                label="Buổi 5: Cây nhị phân tìm kiếm",
                component="QT",
                weight_hp=0.15,
                weight_in_component=0.15,
                clo_splits={"CLO2": 0.15},
            ),
            AssessmentCriterion(
                key="TH6",
                label="Buổi 6: Bảng băm",
                component="QT",
                weight_hp=0.10,
                weight_in_component=0.10,
                clo_splits={"CLO2": 0.10},
            ),
        ],
        clos=[
            CloDefinition(
                code="CLO1",
                weight=0.35,
                max_point=3.5,
                plo="PLO2",
                pi="PI2.1",
                description="Lựa chọn được các cấu trúc dữ liệu phù hợp cho bài toán cần giải quyết.",
            ),
            CloDefinition(
                code="CLO2",
                weight=0.35,
                max_point=3.5,
                plo="PLO2",
                pi="PI2.2",
                description="Cài đặt được các thuật toán trên cấu trúc dữ liệu phù hợp kết hợp với các công cụ AI.",
            ),
            CloDefinition(
                code="CLO3",
                weight=0.30,
                max_point=3.0,
                plo="PLO6",
                pi="PI6.3",
                description="Thể hiện thái độ chuyên cần và tích cực trong học tập để tự điều chỉnh và phát triển năng lực học tập suốt đời.",
            ),
        ],
        plo_mappings=[
            PloMapping(
                plo="PLO2",
                pi="PI2.1",
                description="Phân tích và nhận diện các vấn đề cần giải quyết trong lĩnh vực CNTT.",
                evidence="Bài thực hành 1, 2, 3 (CLO1)",
            ),
            PloMapping(
                plo="PLO2",
                pi="PI2.2",
                description="Xây dựng và thực thi các giải pháp khả thi dựa trên kiến thức chuyên ngành.",
                evidence="Bài thực hành 4, 5, 6 (CLO2)",
            ),
            PloMapping(
                plo="PLO6",
                pi="PI6.3",
                description="Thể hiện thái độ chuyên cần và tích cực trong học tập.",
                evidence="Chuyên cần, tích cực (CLO3)",
            ),
        ],
        notes=[
            "Học phần thực hành đánh giá 100% quá trình (không có thi cuối kỳ CK), chỉ có 3 CLO (CLO1=3.5, CLO2=3.5, CLO3=3.0).",
            "Giá trị 'V' là vắng thi/vắng học: ghi nhận vắng, điểm tính toán = 0, điểm chữ = 'F'.",
            "Cần kiểm tra công thức L10..L33 trong sheet Mẫu_bảng_điểm (lỗi tráo trọng số I10*0.15 + J10*0.10 so với tiêu đề I8=10%, J8=15%).",
        ],
    ),
}


def get_course_preset(course_code: str) -> CoursePreset:
    key = (course_code or "").strip().upper()
    if key in COURSE_PRESETS:
        # Built-in presets can still be overridden by custom edits in DB if saved, otherwise return built-in
        try:
            from services.shared.db import get_course_from_db

            db_preset = get_course_from_db(key)
            if db_preset is not None:
                return db_preset
        except Exception:
            pass
        return COURSE_PRESETS[key]
    try:
        from services.shared.db import get_course_from_db

        db_preset = get_course_from_db(key)
        if db_preset is not None:
            return db_preset
    except Exception:
        pass
    raise KeyError(f"Unsupported course code: {course_code}")


def resolve_course_preset(course_code: str, override_preset: Any = None) -> CoursePreset:
    """Resolve CoursePreset from an inline dict/CoursePreset object first, then DB, then built-ins."""
    if override_preset is not None:
        if isinstance(override_preset, CoursePreset):
            return override_preset
        if isinstance(override_preset, dict):
            return CoursePreset.model_validate(override_preset)
    return get_course_preset(course_code)


def validate_course_preset_weights(preset: CoursePreset, tolerance: float = 0.005) -> list[str]:
    """Validate that course preset QT/CK and criterion weights sum to 100% (1.0)."""
    errors: list[str] = []
    if preset.has_ck:
        comp_sum = round(preset.qt_weight + preset.ck_weight, 6)
        if abs(comp_sum - 1.0) > tolerance:
            errors.append(
                f"[Cấu hình học phần '{preset.code}'] Tổng trọng số QT ({preset.qt_weight*100:g}%) + CK ({preset.ck_weight*100:g}%) = {comp_sum*100:g}% (khác 100%). "
                "Cách sửa: Điều chỉnh tỷ trọng QT và CK sao cho tổng đúng bằng 100%."
            )
    else:
        if abs(preset.qt_weight - 1.0) > tolerance:
            errors.append(
                f"[Cấu hình học phần '{preset.code}'] Học phần 100% Quá trình nhưng trọng số QT = {preset.qt_weight*100:g}% (khác 100%). "
                "Cách sửa: Đặt trọng số QT = 100% (1.0) và CK = 0%."
            )

    if not preset.criteria:
        errors.append(
            f"[Cấu hình học phần '{preset.code}'] Chưa có tiêu chí đánh giá nào. "
            "Cách sửa: Bổ sung ít nhất 1 cột tiêu chí đánh giá với tổng trọng số bằng 100%."
        )
        return errors

    hp_sum = round(sum(c.weight_hp for c in preset.criteria), 6)
    if abs(hp_sum - 1.0) > tolerance:
        errors.append(
            f"[Cấu hình học phần '{preset.code}'] Tổng trọng số các tiêu chí trong học phần = {hp_sum*100:g}% (khác 100%). "
            "Cách sửa: Cập nhật trọng số học phần của các tiêu chí sao cho tổng bằng 100%."
        )

    qt_criteria = [c for c in preset.criteria if c.component == "QT"]
    if qt_criteria and all(c.scoring_mode == "weighted_10" for c in qt_criteria):
        qt_w_sum = round(sum(c.weight_in_component for c in qt_criteria), 6)
        if abs(qt_w_sum - 1.0) > tolerance:
            errors.append(
                f"[Cấu hình học phần '{preset.code}', thành phần QT] Tổng trọng số tiêu chí Quá trình = {qt_w_sum*100:g}% (khác 100%). "
                "Cách sửa: Chỉnh trọng số các cột tiêu chí QT sao cho tổng bằng 100%."
            )

    ck_criteria = [c for c in preset.criteria if c.component == "CK"]
    if preset.has_ck and ck_criteria and all(c.scoring_mode == "weighted_10" for c in ck_criteria):
        ck_w_sum = round(sum(c.weight_in_component for c in ck_criteria), 6)
        if abs(ck_w_sum - 1.0) > tolerance:
            errors.append(
                f"[Cấu hình học phần '{preset.code}', thành phần CK] Tổng trọng số tiêu chí Cuối kỳ = {ck_w_sum*100:g}% (khác 100%). "
                "Cách sửa: Chỉnh trọng số các cột tiêu chí CK sao cho tổng bằng 100%."
            )

    return errors


def export_builtin_presets_json(target_path: Path | str | None = None) -> Path:
    """Export built-in COURSE_PRESETS as a canonical JSON Single Source of Truth for polyglot engines."""
    dest = Path(target_path) if target_path else (Path(__file__).resolve().parent / "builtin_course_presets.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = {code: preset.model_dump(mode="json") for code, preset in COURSE_PRESETS.items()}
    dest.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dest
