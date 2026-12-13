import React, { useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Input,
  SectionHelper,
  Text,
} from "@wix/design-system";
import { Refresh, Settings } from "@wix/wix-ui-icons-common";
import type { TelemetryState } from "../types/qt06";

interface TelemetryBarProps {
  telemetry: TelemetryState;
  gatewayUrl: string;
  onGatewayUrlChange: (url: string) => void;
  onRetryConnection: () => void;
}

export const TelemetryBar: React.FC<TelemetryBarProps> = ({
  telemetry,
  gatewayUrl,
  onGatewayUrlChange,
  onRetryConnection,
}) => {
  const [editingUrl, setEditingUrl] = useState(false);
  const [draftUrl, setDraftUrl] = useState(gatewayUrl);

  const sseBadgeSkin =
    telemetry.sseStatus === "connected"
      ? "success"
      : telemetry.sseStatus === "connecting" || telemetry.sseStatus === "reconnecting"
        ? "warning"
        : "neutralDanger";

  const sseLabel =
    telemetry.sseStatus === "connected"
      ? "SSE Live"
      : telemetry.sseStatus === "connecting"
        ? "SSE Connecting..."
        : telemetry.sseStatus === "reconnecting"
          ? "SSE Reconnecting..."
          : "SSE Offline";

  return (
    <Box direction="vertical" gap="SP2">
      <Card>
        <Box
          padding="SP2 SP3"
          direction="horizontal"
          align="space-between"
          verticalAlign="middle"
          flexWrap="wrap"
          gap="SP2"
        >
          <Box direction="horizontal" gap="SP2" verticalAlign="middle" flexWrap="wrap">
            <Badge skin="neutralStandard" uppercase={false}>
              Viewport: {telemetry.windowWidth}×{telemetry.windowHeight}px
            </Badge>
            <Badge skin="neutral" uppercase={false}>
              DPR: {telemetry.dpr.toFixed(2)}x
            </Badge>
            <Badge skin="standard" uppercase={false}>
              @container: {telemetry.containerTier} ({telemetry.containerWidth}px)
            </Badge>
            <Badge skin="neutralSuccess" uppercase={false}>
              X-Process-Time-Ms:{" "}
              {telemetry.lastProcessTimeMs !== null
                ? `${telemetry.lastProcessTimeMs.toFixed(1)} ms`
                : "—"}
            </Badge>
            <Badge skin="neutral" uppercase={false}>
              RTT:{" "}
              {telemetry.lastRoundTripMs !== null
                ? `${telemetry.lastRoundTripMs} ms`
                : "—"}
            </Badge>
            <Badge skin={sseBadgeSkin} uppercase={false}>
              {sseLabel}
            </Badge>
            {telemetry.lastSseEvent && (
              <Text size="tiny" secondary>
                Sự kiện: {telemetry.lastSseEvent}
              </Text>
            )}
          </Box>

          <Box direction="horizontal" gap="SP1" verticalAlign="middle">
            {editingUrl ? (
              <>
                <Box width="220px">
                  <Input
                    size="small"
                    value={draftUrl}
                    onChange={(e) => setDraftUrl(e.target.value)}
                    placeholder="http://127.0.0.1:8000"
                  />
                </Box>
                <Button
                  size="small"
                  onClick={() => {
                    onGatewayUrlChange(draftUrl.trim() || "http://127.0.0.1:8000");
                    setEditingUrl(false);
                  }}
                >
                  Lưu
                </Button>
                <Button
                  size="small"
                  priority="secondary"
                  onClick={() => {
                    setDraftUrl(gatewayUrl);
                    setEditingUrl(false);
                  }}
                >
                  Hủy
                </Button>
              </>
            ) : (
              <>
                <Text size="tiny" secondary>
                  Gateway: {gatewayUrl}
                </Text>
                <Button
                  size="tiny"
                  priority="secondary"
                  prefixIcon={<Settings />}
                  onClick={() => {
                    setDraftUrl(gatewayUrl);
                    setEditingUrl(true);
                  }}
                >
                  Cấu hình
                </Button>
                <Button
                  size="tiny"
                  priority="secondary"
                  prefixIcon={<Refresh />}
                  onClick={onRetryConnection}
                >
                  Kết nối lại
                </Button>
              </>
            )}
          </Box>
        </Box>
      </Card>

      {!telemetry.gatewayOnline && (
        <SectionHelper
          skin="warning"
          title="API Gateway chưa sẵn sàng — Đang chạy chế độ Offline Snapshot Demo"
          actionText="Thử kết nối lại Gateway"
          onAction={onRetryConnection}
          fullWidth
        >
          Không thể kết nối tới {gatewayUrl}. Ứng dụng tự động chuyển sang bộ dữ liệu thực tế
          nhúng sẵn (CMP6086 10 SV, COS120 51 SV, COS321 25 SV, CMP1048 29 SV) để bạn trải nghiệm
          đầy đủ quy trình tính CLO, đối soát và hỏi đáp AI.
        </SectionHelper>
      )}
    </Box>
  );
};
