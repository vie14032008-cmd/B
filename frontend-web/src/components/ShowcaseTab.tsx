import React from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Divider,
  Heading,
  Text,
} from "@wix/design-system";
import { Check, Sparkles, UploadExport } from "@wix/wix-ui-icons-common";
import type { CoursePreset } from "../types/qt06";
import hutechLogoUrl from "../assets/hutech-logo.png";

interface ShowcaseTabProps {
  courses: CoursePreset[];
  onGoWorkspace: () => void;
  onGoAnalytics: () => void;
  onGoAgent: () => void;
  onGoCatalog?: () => void;
}

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Nạp đa nguồn (.xlsx / .zip)",
    desc: "Tự nhận diện sheet Rubric QT/CK, Điểm Quá trình/CK, Mẫu_bảng_điểm và trích xuất Đề cương, Rubric, Khung đề, PLO-PI.",
  },
  {
    step: "02",
    title: "Kiểm toán công thức Excel",
    desc: "Phân tích cả giá trị lẫn công thức gốc (data_only=False) để bắt lỗi đảo trọng số (vd: COS321 L10) hoặc header copy-paste.",
  },
  {
    step: "03",
    title: "Tính CLO/HP chuẩn Decimal",
    desc: "Hỗ trợ 3 hoặc 4 CLO, làm tròn ROUND_HALF_UP / MROUND 0.5, điểm cộng raw Bài 1..4 và tách tỷ lệ 1-to-many.",
  },
  {
    step: "04",
    title: "Đối soát & Chốt (Finalize)",
    desc: "Truy vết từng ô Excel nguồn, so sánh App vs Excel và yêu cầu lý do bắt buộc trước khi khóa sổ điểm.",
  },
  {
    step: "05",
    title: "Xuất trọn bộ hồ sơ QT06",
    desc: "1-click sinh 5 file Excel có công thức sống (TinhDiemCLO, BM02b, BM04, BM05a,b, BM06) + 2 file Word + gói ZIP.",
  },
];

export const ShowcaseTab: React.FC<ShowcaseTabProps> = ({
  courses,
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
              HUTECH (DKC) · QT06
            </Badge>
            <Badge skin="success" uppercase={false}>
              59 Ngành · Zero-Template AI
            </Badge>
            <Badge skin="standard" uppercase={false}>
              Decimal · Web &amp; Mobile
            </Badge>
          </Box>
          <Heading size="large" light>
            Cổng ĐBCL &amp; Tự động hóa Đánh giá Chuẩn Đầu Ra Học Phần (QT06 CLO)
          </Heading>
          <Text light size="medium">
            Chuẩn hóa quy trình đánh giá CLO toàn trường HUTECH (59 mã ngành chính quy, 4 học phần mẫu
            CMP6086/CMP1048/COS120/COS321 và chế độ Zero-Template AI tự suy luận cấu trúc mọi môn học):
            kiểm toán công thức Excel ẩn, đối soát minh bạch từng sinh viên và xuất trọn bộ BM02b, BM04,
            BM05a,b, BM06, TinhDiemCLO, DOCX &amp; PDF có nhận diện HUTECH.
          </Text>
          <Box direction="horizontal" gap="SP2" flexWrap="wrap" paddingTop="SP1">
            <Button prefixIcon={<UploadExport />} onClick={onGoWorkspace}>
              Vào Không gian Giảng viên
            </Button>
            <Button priority="secondary" onClick={onGoAnalytics}>
              Xem Phân tích &amp; Đối soát CLO
            </Button>
            <Button priority="secondary" prefixIcon={<Sparkles />} onClick={onGoAgent}>
              Hỏi Trợ lý AI QT06
            </Button>
            {onGoCatalog && (
              <Button priority="secondary" onClick={onGoCatalog}>
                Danh mục 55+ Ngành &amp; HP HUTECH
              </Button>
            )}
          </Box>
        </Box>
      </Box>

      {/* Pain Points Comparison */}
      <div className="qt06-grid-2col">
        <Card>
          <Card.Header
            title="Thực trạng thủ công (AS-IS)"
            subtitle="Vì sao giảng viên mất 4–8 giờ mỗi lớp cuối học kỳ?"
            suffix={<Badge skin="danger" uppercase={false}>Rủi ro cao</Badge>}
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP2">
              <Text size="small">
                • Bảng điểm giảng viên mỗi môn một cấu trúc: CMP6086 dùng Rubric QT/CK, COS120 dùng Bài 1..4 cộng raw, COS321 100% QT chỉ có 3 CLO.
              </Text>
              <Text size="small">
                • Lỗi công thức Excel ẩn khó phát hiện: vd COS321 ô L10 đảo trọng số I10 (10%) và J10 (15%), hoặc ký tự &apos;V&apos; gây #VALUE! khi tính trung bình.
              </Text>
              <Text size="small">
                • Chênh lệch làm tròn giữa BM05a (ROUND 0.1) và TongHop_CLO (MROUND 0.5) nhưng không có nhật ký lý do đối soát.
              </Text>
              <Text size="small">
                • Copy-paste thủ công sang 5 file Excel QT06 dễ dính External Links hỏng (`M1-MasterPlan_courses`) và mất công thức động.
              </Text>
            </Box>
          </Card.Content>
        </Card>

        <Card>
          <Card.Header
            title="Giải pháp QT06 Automation (TO-BE)"
            subtitle="Chuẩn hóa 1-click với truy vết đến từng ô Excel"
            suffix={<Badge skin="success" uppercase={false}>Chuẩn ĐBCL</Badge>}
          />
          <Card.Divider />
          <Card.Content>
            <Box direction="vertical" gap="SP2">
              <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                <Check />
                <Text size="small">
                  Nạp trực tiếp file `.xlsx` hoặc trọn gói `.zip` hồ sơ môn học — tự trích xuất PDF/DOCX/TXT đi kèm.
                </Text>
              </Box>
              <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                <Check />
                <Text size="small">
                  Bộ phát hiện bất thường công thức (`FORMULA_ANOMALY`) đối chiếu header vs công thức từng ô.
                </Text>
              </Box>
              <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                <Check />
                <Text size="small">
                  Động cơ `Decimal ROUND_HALF_UP` tính chính xác QT, CK, HP, điểm chữ A..F và tỷ lệ đạt 60% / 70%.
                </Text>
              </Box>
              <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                <Check />
                <Text size="small">
                  Xuất 5 workbook Excel giữ công thức sống (`=MROUND`, `=COUNTIF`, `=IF`) + 2 file Word + ZIP sạch External Links.
                </Text>
              </Box>
            </Box>
          </Card.Content>
        </Card>
      </div>

      {/* 5-step Workflow Pipeline */}
      <Card>
        <Card.Header
          title="Quy trình Xử lý 5 Bước Chuẩn QT06"
          subtitle="Từ tệp điểm thô đến bộ hồ sơ ĐBCL hoàn chỉnh"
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

      {/* Cross-Device Screen Adaptation & Latency Explainer */}
      <Card>
        <Card.Header
          title="Kiến trúc Microservices, Thích ứng Đa Màn hình & Tối ưu Độ trễ"
          subtitle="Giải thích cơ chế nhận diện kích thước màn hình trên mọi thiết bị & kiểm soát độ trễ bằng 0ms cục bộ"
          suffix={<Badge skin="neutralStandard" uppercase={false}>Web WDS + Flutter</Badge>}
        />
        <Card.Divider />
        <Card.Content>
          <div className="qt06-grid-2col">
            <Box direction="vertical" gap="SP2">
              <Text weight="bold" size="small">
                1. Nhận diện kích thước màn hình chính xác trên mọi thiết bị
              </Text>
              <Text size="small">
                • <strong>Flutter Mobile/Web:</strong> Đọc trực tiếp từ OS WindowMetrics qua{" "}
                <code>MediaQuery.sizeOf(context)</code>, <code>LayoutBuilder</code>,{" "}
                <code>paddingOf(context)</code> (tai thỏ/SafeArea) và <code>devicePixelRatioOf</code>.
                Không bao giờ hardcode kích thước máy hay khóa xoay; phân 3 tầng Material 3:{" "}
                <em>Compact (&lt;600dp)</em>, <em>Medium (600–839dp)</em>, <em>Expanded (≥840dp)</em>.
              </Text>
              <Text size="small">
                • <strong>Web WDS (ứng dụng này):</strong> Dùng <code>viewport-fit=cover</code>,{" "}
                <code>env(safe-area-inset-*)</code>, đơn vị <code>100dvh</code> và CSS Container Queries{" "}
                (<code>@container</code>) để từng Card/Grid tự co giãn mượt mà trên cả điện thoại
                360px lẫn màn hình máy tính 1440px+.
              </Text>
            </Box>

            <Box direction="vertical" gap="SP2">
              <Text weight="bold" size="small">
                2. Có độ trễ (latency) khi thích ứng hoặc chuyển thiết bị không?
              </Text>
              <Text size="small">
                • <strong>Độ trễ bố cục (Layout latency) = 0ms mạng:</strong> Toàn bộ phép tính ràng buộc
                layout chạy nội bộ trong <code>&lt;2ms</code> ngay trên trình duyệt/Impeller trước frame kế
                tiếp (trong ngân sách 8.3ms ở 120Hz hoặc 16.6ms ở 60Hz).
              </Text>
              <Text size="small">
                • <strong>Độ trễ dữ liệu khi đổi thiết bị:</strong> API Gateway tích hợp{" "}
                <code>GZipMiddleware</code>, <code>ETag / 304 Not Modified</code>, DTO gọn{" "}
                <code>?view=mobile</code>, parse JSON trên Isolate (<code>compute()</code>) và đồng bộ
                trạng thái tức thời qua <strong>SSE</strong> (<code>/api/v1/events/stream</code>).
              </Text>
            </Box>
          </div>
        </Card.Content>
      </Card>

      {/* 4-Course Matrix */}
      <Card>
        <Card.Header
          title="Ma trận 4 Học phần Thực tế được Chuẩn hóa"
          subtitle="Bao phủ đầy đủ biến thể QT/CK, 3–4 CLO, điểm cộng raw, làm tròn kép và kiểm toán công thức"
        />
        <Card.Divider />
        <Card.Content>
          <div className="qt06-grid-auto">
            {courses.map((c) => (
              <Box
                key={c.code}
                padding="SP3"
                backgroundColor="D70"
                borderRadius="8px"
                direction="vertical"
                gap="SP2"
              >
                <Box direction="horizontal" align="space-between" verticalAlign="middle">
                  <Badge skin="standard" uppercase={false}>
                    {c.code}
                  </Badge>
                  <Badge skin="neutral" uppercase={false}>
                    {c.clos.length} CLO · {c.rounding_mode}
                  </Badge>
                </Box>
                <Text weight="bold" size="small">
                  {c.name}
                </Text>
                <Text size="tiny" secondary>
                  Tỷ lệ: QT {Math.round(c.qt_weight * 100)}% / CK{" "}
                  {Math.round(c.ck_weight * 100)}% · {c.criteria.length} tiêu chí
                </Text>
                <Divider />
                <Box direction="vertical" gap="SP1">
                  {c.clos.map((clo) => (
                    <Text key={clo.code} size="tiny">
                      • <strong>{clo.code}</strong> ({clo.max_point}đ /{" "}
                      {Math.round(clo.weight * 100)}%): {clo.plo} {clo.pi}
                    </Text>
                  ))}
                </Box>
                {c.notes[0] && (
                  <Text size="tiny" skin="primary">
                    Lưu ý: {c.notes[0]}
                  </Text>
                )}
              </Box>
            ))}
          </div>
        </Card.Content>
      </Card>
    </Box>
  );
};
