import React from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Heading,
  Text,
} from "@wix/design-system";
import { Sparkles, UploadExport } from "@wix/wix-ui-icons-common";
import type { CoursePreset } from "../types/qt06";
import hutechLogoUrl from "../assets/hutech-logo.png";

interface ShowcaseTabProps {
  courses?: CoursePreset[];
  onGoWorkspace: () => void;
  onGoAnalytics: () => void;
  onGoAgent: () => void;
  onGoCatalog?: () => void;
}

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Nạp bảng điểm & Hồ sơ",
    desc: "Tải tệp điểm Excel (.xlsx) hoặc gói hồ sơ môn học (.zip) gồm Đề cương chi tiết, Rubric và Khung đề.",
  },
  {
    step: "02",
    title: "Kiểm tra công thức & Dữ liệu",
    desc: "Tự động rà soát lỗi công thức ẩn, sai lệch trọng số giữa tiêu đề và công thức, sinh viên vắng hoặc trùng mã.",
  },
  {
    step: "03",
    title: "Tính điểm HP & Chuẩn CLO",
    desc: "Tính chuẩn xác điểm quá trình, cuối kỳ, học phần, xếp loại chữ A..F và tỷ lệ đạt từng chuẩn đầu ra CLO.",
  },
  {
    step: "04",
    title: "Đối soát & Chốt sổ điểm",
    desc: "Hiển thị các trường hợp chênh lệch giữa tệp giảng viên và quy chế QT06, ghi nhận lý do trước khi chốt hồ sơ.",
  },
  {
    step: "05",
    title: "Xuất trọn bộ 8 biểu mẫu",
    desc: "Xuất đồng thời 5 bảng Excel (TinhDiemCLO, BM02b, BM04, BM05a,b, BM06), Rubric (Word/PDF) và Sổ theo dõi KTDG.",
  },
];

export const ShowcaseTab: React.FC<ShowcaseTabProps> = ({
  onGoWorkspace,
  onGoAnalytics,
  onGoAgent,
  onGoCatalog,
}) => {
  return (
    <Box direction="vertical" gap="SP4" className="qt06-responsive-container">
      {/* Hero Banner */}
      <Box padding="SP6" className="qt06-hero-surface">
        <Box direction="vertical" gap="SP3" className="qt06-wrap-text">
          <Box direction="horizontal" gap="SP1" verticalAlign="middle" flexWrap="wrap">
            <img
              src={hutechLogoUrl}
              alt="HUTECH Logo"
              className="qt06-hutech-logo-hero"
            />
            <Badge skin="premium" uppercase={false}>
              HUTECH (DKC) · Quy trình QT06
            </Badge>
            <Badge skin="success" uppercase={false}>
              59 Ngành đào tạo
            </Badge>
            <Badge skin="standard" uppercase={false}>
              Trọn bộ 8 biểu mẫu ĐBCL
            </Badge>
          </Box>
          <Heading size="large" light>
            Cổng ĐBCL &amp; Tự động hóa Đánh giá Chuẩn Đầu Ra Học Phần (QT06)
          </Heading>
          <Text light size="medium">
            Hỗ trợ giảng viên, Trưởng Bộ môn, Ban Chủ nhiệm Khoa và Phòng Đảm bảo Chất lượng Trường Đại học
            Công nghệ TP.HCM (HUTECH) kiểm toán bảng điểm, tính mức độ đạt CLO và xuất trọn bộ biểu mẫu
            QT06 (BM02b, BM04, BM05a,b, BM06, TinhDiemCLO, Rubric &amp; Sổ theo dõi) nhanh chóng, chuẩn xác.
          </Text>
          <Box direction="horizontal" gap="SP2" flexWrap="wrap" paddingTop="SP1">
            <Button prefixIcon={<UploadExport />} onClick={onGoWorkspace}>
              Nạp bảng điểm &amp; Tính CLO
            </Button>
            <Button priority="secondary" onClick={onGoAnalytics}>
              Xem Kết quả &amp; Đối soát CLO
            </Button>
            <Button priority="secondary" prefixIcon={<Sparkles />} onClick={onGoAgent}>
              Hỏi Trợ lý AI QT06
            </Button>
            {onGoCatalog && (
              <Button priority="secondary" onClick={onGoCatalog}>
                Tra cứu 59 Ngành &amp; Học phần
              </Button>
            )}
          </Box>
        </Box>
      </Box>

      {/* 5-step Workflow Pipeline */}
      <Card>
        <Card.Header
          title="Quy trình Nghiệp vụ 5 Bước Theo Chuẩn QT06/ĐBCL"
          subtitle="Từ bảng điểm giảng viên đến bộ hồ sơ đánh giá chuẩn đầu ra hoàn chỉnh"
        />
        <Card.Divider />
        <Card.Content>
          <div className="qt06-grid-5step">
            {WORKFLOW_STEPS.map((item) => (
              <Box
                key={item.step}
                padding="SP3"
                backgroundColor="D70"
                borderRadius="8px"
                direction="vertical"
                gap="SP1"
              >
                <Badge skin="standard" uppercase={false}>
                  Bước {item.step}
                </Badge>
                <Text weight="bold" size="small">
                  {item.title}
                </Text>
                <Text size="tiny" secondary>
                  {item.desc}
                </Text>
              </Box>
            ))}
          </div>
        </Card.Content>
      </Card>
    </Box>
  );
};
