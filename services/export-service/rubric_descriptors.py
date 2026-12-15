"""Domain-specific Vietnamese 4-level Rubric descriptors and assessment tool names per criterion category."""

from __future__ import annotations

from typing import Any


def assessment_tool_name(crit: Any) -> str:
    """Return HUTECH QT06 assessment tool name tailored to criterion key/label."""
    key = str(getattr(crit, "key", "") or "").upper()
    lbl = str(getattr(crit, "label", "") or "").lower()
    if key == "AT" or "chuyên cần" in lbl or "điểm danh" in lbl:
        return "Điểm danh & Rubric chuyên cần"
    if "nhóm" in lbl or key.startswith("CW2"):
        return "Rubric bài tập nhóm"
    if key.startswith("CW") or "bài tập" in lbl:
        return "Rubric bài tập cá nhân"
    if key.startswith("LAB") or key.startswith("BUOI") or "thực hành" in lbl:
        return "Rubric bài thực hành"
    if "thu hoạch" in lbl or "kiến tập" in lbl or key == "EXAM":
        return "Bài kiểm tra / Thu hoạch"
    if "giữa kỳ" in lbl or key == "MID":
        return "Đề thi giữa kỳ"
    if "vấn đáp" in lbl or key.startswith("PRE_TC4"):
        return "Rubric vấn đáp (Q&A)"
    if "ứng dụng ai" in lbl or key.startswith("PRE_TC2"):
        return "Rubric ứng dụng AI & kỹ năng số"
    if "nghề nghiệp" in lbl or key.startswith("PRE_TC3"):
        return "Rubric phản ánh nghề nghiệp"
    if key.startswith("PRE") or "thuyết trình" in lbl or "báo cáo" in lbl:
        return "Rubric thuyết trình & báo cáo"
    if getattr(crit, "component", "") == "CK":
        return "Đáp án & Thang điểm thi CK"
    return "Rubric đánh giá tiêu chí"


def describe_rubric_levels(crit: Any) -> tuple[str, str, str, str]:
    """Return (Tốt 10-9, Khá 8.9-7, Trung bình 6.9-5, Yếu <5) specific to the criterion."""
    key = str(getattr(crit, "key", "") or "").upper()
    lbl = str(getattr(crit, "label", "") or "").lower()
    comp = str(getattr(crit, "component", "") or "").upper()

    if key == "AT" or "chuyên cần" in lbl or "tích cực" in lbl:
        return (
            "Tham dự đầy đủ ≥ 90% số buổi, đúng giờ, chủ động phát biểu và hoàn thành tốt nhiệm vụ trên lớp.",
            "Tham dự 80–89% số buổi, đi học đúng giờ, có tham gia thảo luận và tương tác học tập.",
            "Tham dự 70–79% số buổi hoặc ít tham gia thảo luận; đôi lúc còn đi trễ/nộp trễ nhiệm vụ ngắn.",
            "Vắng quá 30% số buổi trở lên hoặc không tham gia hoạt động lớp theo quy định học phần.",
        )
    if "nhóm" in lbl or key.startswith("CW2"):
        return (
            "Nhóm phân công rõ ràng, sản phẩm đúng hạn, giải pháp sáng tạo, lập luận chặt chẽ và đầy đủ minh chứng.",
            "Sản phẩm nhóm hoàn chỉnh đúng hạn, phối hợp tốt, chỉ còn 1–2 lỗi nhỏ về trình bày hoặc phân tích.",
            "Hoàn thành các nội dung tối thiểu theo đề bài nhưng phối hợp rời rạc, phân tích còn sơ sài.",
            "Không nộp bài nhóm, thiếu đóng góp cá nhân hoặc sản phẩm sai lệch hoàn toàn yêu cầu.",
        )
    if key.startswith("CW") or "bài tập" in lbl:
        return (
            "Trình bày khoa học, giải quyết chính xác 90–100% yêu cầu bài tập, dẫn nguồn và phân tích sâu sắc.",
            "Đạt 70–89% yêu cầu bài tập, lập luận hợp lý, còn vài sai sót nhỏ không ảnh hưởng kết luận.",
            "Đạt 50–69% nội dung cơ bản, trình bày ở mức chấp nhận được nhưng thiếu chiều sâu.",
            "Không nộp bài, làm sai trọng tâm hoặc đạt dưới 50% yêu cầu tối thiểu của bài tập.",
        )
    if "ứng dụng ai" in lbl or key.startswith("PRE_TC2"):
        return (
            "Ứng dụng công cụ AI và kỹ năng số hiệu quả, kiểm chứng thông tin chặt chẽ, ghi nhận minh bạch và sáng tạo.",
            "Biết vận dụng AI hỗ trợ trình bày và xử lý thông tin tốt, còn ít điểm chưa tối ưu trong kiểm chứng.",
            "Có sử dụng công cụ số/AI ở mức cơ bản nhưng còn lệ thuộc hoặc thiếu đối chiếu kiểm chứng nguồn.",
            "Không ứng dụng công cụ số theo yêu cầu hoặc lạm dụng AI thiếu kiểm chứng, sai lệch nội dung.",
        )
    if "nghề nghiệp" in lbl or key.startswith("PRE_TC3"):
        return (
            "Liên hệ thực tiễn doanh nghiệp/ngành nghề sắc sảo, phản ánh rõ bài học cá nhân và định hướng phát triển.",
            "Liên hệ khá tốt thực tiễn ngành nghề, nêu được thu hoạch chính sau hoạt động kiến tập/tìm hiểu.",
            "Phản ánh nghề nghiệp dừng ở mức mô tả chung, liên hệ bản thân còn mờ nhạt.",
            "Không có nội dung phản ánh nghề nghiệp hoặc sao chép máy móc, không đạt ngưỡng tối thiểu.",
        )
    if "vấn đáp" in lbl or key.startswith("PRE_TC4"):
        return (
            "Trả lời vấn đáp lưu loát, tự tin, giải thích đúng bản chất và mở rộng được câu hỏi phản biện từ giảng viên.",
            "Trả lời đúng phần lớn câu hỏi, nắm vững nội dung báo cáo, đôi chỗ cần gợi mở thêm.",
            "Trả lời được câu hỏi mức cơ bản nhưng còn ngập ngừng, chưa giải thích rõ phần nâng cao.",
            "Không trả lời được câu hỏi trọng tâm, thiếu hiểu biết về nội dung bài làm hoặc vắng mặt.",
        )
    if key.startswith("PRE") or "thuyết trình" in lbl or "báo cáo" in lbl:
        return (
            "Nội dung báo cáo logic, slide trực quan, thuyết trình tự tin, truyền đạt lôi cuốn và làm chủ thời gian.",
            "Nội dung đầy đủ, bố cục rõ ràng, trình bày tự tin nhưng còn vài điểm chưa thật sự sắc nét.",
            "Đáp ứng cấu trúc báo cáo cơ bản, cách trình bày còn đọc nhiều theo slide/tài liệu.",
            "Báo cáo sơ sài, sai lệch nội dung cốt lõi hoặc không hoàn thành phần trình bày.",
        )
    if key.startswith("LAB") or key.startswith("BUOI") or "thực hành" in lbl:
        return (
            "Cài đặt/thực thi hoàn chỉnh, đúng chuẩn thuật toán, chạy đúng mọi test case và giải thích rõ mã nguồn.",
            "Hoàn thành tốt các bài thực hành chính, kết quả chạy đúng phần lớn test case, code rõ ràng.",
            "Hoàn thành mức tối thiểu bài thực hành theo hướng dẫn, còn lỗi ở các trường hợp biên.",
            "Không hoàn thành bài thực hành tại lớp hoặc chương trình không chạy / vắng buổi thực hành.",
        )
    if "thu hoạch" in lbl or "kiến tập" in lbl or key == "EXAM" or key == "MID":
        return (
            "Nắm chắc kiến thức trọng tâm, phân tích và vận dụng linh hoạt để giải quyết trọn vẹn 90–100% yêu cầu.",
            "Vận dụng đúng phương pháp giải quyết 70–89% yêu cầu đề kiểm tra, sai sót nhỏ ở chi tiết.",
            "Đạt 50–69% yêu cầu cơ bản, còn lúng túng ở câu hỏi phân tích hoặc vận dụng.",
            "Dưới 50% yêu cầu bài kiểm tra, sai kiến thức nền tảng hoặc bỏ bài/vắng kiểm tra.",
        )
    if comp == "CK" or key.startswith("BAI"):
        return (
            "Giải chính xác 90–100% nội dung đánh giá cuối kỳ, lập luận/cài đặt tối ưu và trình bày chuẩn mực.",
            "Giải đúng 70–89% yêu cầu bài đánh giá cuối kỳ, phương pháp phù hợp, chỉ sai sót tiểu tiết.",
            "Đạt 50–69% yêu cầu chuẩn kiến thức tối thiểu, còn thiếu ở phần tổng hợp nâng cao.",
            "Đạt dưới 50% yêu cầu bài đánh giá cuối kỳ hoặc vắng thi (V).",
        )
    return (
        f"Hoàn thành xuất sắc tiêu chí {key} ({getattr(crit, 'label', '')}), chính xác và đầy đủ minh chứng.",
        f"Hoàn thành tốt tiêu chí {key}, đáp ứng phần lớn yêu cầu với sai sót nhỏ.",
        f"Đạt mức yêu cầu cơ bản tối thiểu của tiêu chí {key}, cần bổ sung chi tiết giải thích.",
        f"Không đạt ngưỡng tối thiểu tiêu chí {key} hoặc vắng/không nộp bài.",
    )
