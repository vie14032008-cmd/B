import React, { useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Divider,
  Input,
  Text,
} from "@wix/design-system";
import { AIChatbot, Send, Sparkles } from "@wix/wix-ui-icons-common";
import type { AgentToolTrace, BatchDetailDTO } from "../types/qt06";

interface AgentConsoleTabProps {
  activeBatch: BatchDetailDTO | null;
  busy: boolean;
  onAskAgent: (question: string) => Promise<{
    answer: string;
    tool_traces: AgentToolTrace[];
  }>;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  traces?: AgentToolTrace[];
}

const QUICK_AUDIT_CHIPS = [
  "Kiểm tra lỗi đảo công thức COS321 tại ô L10 và danh sách SV vắng 'V'",
  "Giải thích chênh lệch làm tròn giữa BM05a và TongHop_CLO ở CMP6086",
  "Phân tích cách tách điểm Bài 1..4 (2/3/2/3) của COS120 theo Khung đề 2026",
  "Kiểm tra điều kiện Chốt bảng điểm (Finalize) cho Batch hiện tại",
];

export const AgentConsoleTab: React.FC<AgentConsoleTabProps> = ({
  activeBatch,
  busy,
  onAskAgent,
}) => {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Xin chào! Tôi là Trợ lý Kiểm toán AI QT06 (5 công cụ: inspect_course_rules, audit_formula_anomalies, trace_student_clo, explain_discrepancy, verify_qt06_readiness). Hãy chọn 1 câu hỏi gợi ý bên dưới hoặc nhập câu hỏi của bạn.",
    },
  ]);

  const sendQuestion = async (q: string) => {
    const trimmed = q.trim();
    if (!trimmed || busy) return;
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    const res = await onAskAgent(trimmed);
    const botMsg: ChatMessage = {
      id: `a-${Date.now() + 1}`,
      role: "assistant",
      content: res.answer,
      traces: res.tool_traces,
    };
    setMessages((prev) => [...prev, botMsg]);
  };

  return (
    <Box direction="vertical" gap="SP4" className="qt06-responsive-container">
      <Card>
        <Card.Header
          title="Trợ lý AI Kiểm toán QT06 (Agent Console)"
          subtitle={
            activeBatch
              ? `Đang gắn ngữ cảnh: ${activeBatch.course_code} · Lớp ${activeBatch.class_code} (Batch #${activeBatch.id})`
              : "Chưa chọn Batch — hỏi đáp theo quy tắc chung 4 học phần"
          }
          suffix={
            <Badge skin="premium" uppercase={false}>
              5 Deterministic Audit Tools
            </Badge>
          }
        />
        <Card.Divider />
        <Card.Content>
          <Box direction="vertical" gap="SP3">
            {/* Quick audit chips */}
            <Box direction="vertical" gap="SP1">
              <Text size="tiny" secondary>
                Gợi ý kiểm toán nhanh (Quick Audit Chips):
              </Text>
              <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                {QUICK_AUDIT_CHIPS.map((chip) => (
                  <Button
                    key={chip}
                    size="tiny"
                    priority="secondary"
                    prefixIcon={<Sparkles />}
                    disabled={busy}
                    onClick={() => void sendQuestion(chip)}
                  >
                    {chip}
                  </Button>
                ))}
              </Box>
            </Box>

            <Divider />

            {/* Chat feed */}
            <Box direction="vertical" gap="SP2" className="qt06-chat-scroll" padding="SP1">
              {messages.map((m) => (
                <Box
                  key={m.id}
                  padding="SP3"
                  borderRadius="8px"
                  backgroundColor={m.role === "user" ? "B50" : "D70"}
                  direction="vertical"
                  gap="SP2"
                >
                  <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                    {m.role === "assistant" && <AIChatbot />}
                    <Badge
                      size="tiny"
                      skin={m.role === "user" ? "standard" : "neutralSuccess"}
                      uppercase={false}
                    >
                      {m.role === "user" ? "Giảng viên" : "QT06 AI Auditor"}
                    </Badge>
                  </Box>
                  <Text size="small">{m.content}</Text>

                  {m.traces && m.traces.length > 0 && (
                    <Box direction="vertical" gap="SP1" paddingTop="SP1">
                      <Text size="tiny" weight="bold" secondary>
                        Tool Traces ({m.traces.length}):
                      </Text>
                      {m.traces.map((t, idx) => (
                        <Box
                          key={idx}
                          padding="SP2"
                          backgroundColor="D80"
                          borderRadius="6px"
                          direction="vertical"
                          gap="SP1"
                        >
                          <Box direction="horizontal" gap="SP1" verticalAlign="middle" flexWrap="wrap">
                            <Badge size="tiny" skin="neutralStandard" uppercase={false}>
                              {t.tool}
                            </Badge>
                            <Text size="tiny" secondary>
                              args: <code>{JSON.stringify(t.arguments)}</code>
                            </Text>
                          </Box>
                          <Text size="tiny">{t.result_summary}</Text>
                        </Box>
                      ))}
                    </Box>
                  )}
                </Box>
              ))}
            </Box>

            {/* Input bar */}
            <Box direction="horizontal" gap="SP2" verticalAlign="middle">
              <Box flexGrow={1}>
                <Input
                  placeholder="Nhập câu hỏi kiểm toán công thức, truy vết MSSV hoặc quy tắc QT06..."
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onEnterPressed={() => void sendQuestion(input)}
                />
              </Box>
              <Button
                prefixIcon={<Send />}
                disabled={busy || !input.trim()}
                onClick={() => void sendQuestion(input)}
              >
                Gửi
              </Button>
            </Box>
          </Box>
        </Card.Content>
      </Card>
    </Box>
  );
};
