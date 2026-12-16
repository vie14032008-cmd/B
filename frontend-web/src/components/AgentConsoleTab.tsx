import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Badge,
  Box,
  Button,
  Card,
  Divider,
  Input,
  Loader,
  SectionHelper,
  Text,
  TextButton,
} from "@wix/design-system";
import { AIChatbot, Send, Sparkles } from "@wix/wix-ui-icons-common";
import type { AgentChatTurn, AgentToolTrace, AuthUser, BatchDetailDTO } from "../types/qt06";

interface AgentConsoleTabProps {
  user: AuthUser;
  activeBatch: BatchDetailDTO | null;
  busy: boolean;
  pendingPrompt?: string | null;
  onClearPendingPrompt?: () => void;
  onAskAgent: (
    question: string,
    history: AgentChatTurn[]
  ) => Promise<{
    answer: string;
    tool_traces: AgentToolTrace[];
    engine_mode?: string;
    model_name?: string | null;
  }>;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  traces?: AgentToolTrace[];
}

const TOOL_LABELS_VI: Record<string, string> = {
  analyze_class_ai_insights: "AI Phân tích Rủi ro, Z-score & Tương quan Pearson",
  inspect_course_rules: "Tra cứu quy tắc & công thức học phần",
  audit_formula_anomalies: "Kiểm toán công thức & bất thường Excel",
  trace_student_clo: "Truy vết điểm CLO từng sinh viên",
  explain_discrepancy: "Giải thích chênh lệch App vs Excel",
  verify_qt06_readiness: "Kiểm tra điều kiện Chốt hồ sơ QT06",
  draft_improvement_report: "Soạn báo cáo Phân tích & Cải tiến QT06",
  summarize_scope_governance: "Tổng hợp tiến độ & điểm nghẽn theo phạm vi",
};

function renderInlineMarkdown(text: string): React.ReactNode {
  const tokens = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*)/g);
  return tokens.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code key={idx} className="qt06-md-code">
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={idx}>{part.slice(1, -1)}</em>;
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function renderFormattedText(content: string): React.ReactNode {
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks: React.ReactNode[] = [];
  let listItems: React.ReactNode[] = [];
  let listOrdered = false;

  const flushList = (keySeed: number) => {
    if (listItems.length === 0) return;
    if (listOrdered) {
      blocks.push(
        <ol key={`ol-${keySeed}`} className="qt06-md-list">
          {listItems}
        </ol>
      );
    } else {
      blocks.push(
        <ul key={`ul-${keySeed}`} className="qt06-md-list">
          {listItems}
        </ul>
      );
    }
    listItems = [];
  };

  lines.forEach((rawLine, idx) => {
    const trimmed = rawLine.trim();
    if (!trimmed) {
      flushList(idx);
      return;
    }
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      flushList(idx);
      blocks.push(<hr key={`hr-${idx}`} className="qt06-md-hr" />);
      return;
    }
    const headingMatch = trimmed.match(/^(#{1,3})\s+(.+)$/);
    if (headingMatch) {
      flushList(idx);
      blocks.push(
        <div key={`h-${idx}`} className="qt06-md-heading">
          {renderInlineMarkdown(headingMatch[2])}
        </div>
      );
      return;
    }
    const bulletMatch = trimmed.match(/^[-*•]\s+(.+)$/);
    if (bulletMatch) {
      if (listItems.length > 0 && listOrdered) flushList(idx);
      listOrdered = false;
      listItems.push(<li key={`li-${idx}`}>{renderInlineMarkdown(bulletMatch[1])}</li>);
      return;
    }
    const numMatch = trimmed.match(/^\d+[.)]\s+(.+)$/);
    if (numMatch) {
      if (listItems.length > 0 && !listOrdered) flushList(idx);
      listOrdered = true;
      listItems.push(<li key={`li-${idx}`}>{renderInlineMarkdown(numMatch[1])}</li>);
      return;
    }
    flushList(idx);
    blocks.push(
      <p key={`p-${idx}`} className="qt06-md-p">
        {renderInlineMarkdown(trimmed)}
      </p>
    );
  });
  flushList(lines.length);
  return <div className="qt06-md">{blocks}</div>;
}

export const AgentConsoleTab: React.FC<AgentConsoleTabProps> = ({
  user,
  activeBatch,
  busy,
  pendingPrompt,
  onClearPendingPrompt,
  onAskAgent,
}) => {
  const [input, setInput] = useState("");
  const [expandedTraces, setExpandedTraces] = useState<Record<string, boolean>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const chatEndRef = useRef<HTMLDivElement | null>(null);
  const [engineBadge, setEngineBadge] = useState<{ label: string; liveLlm: boolean }>({
    label: "AI Phân tích & Kiểm toán QT06",
    liveLlm: false,
  });
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Xin chào! Tôi là Trợ lý AI QT06 của HUTECH. Tôi hỗ trợ hội thoại nhiều lượt, tự gọi 8 công cụ phân tích rủi ro/Z-score/kiểm toán công thức trên dữ liệu điểm thật để không bao giờ bịa số liệu.",
    },
  ]);

  useEffect(() => {
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    chatEndRef.current?.scrollIntoView({
      behavior: reduce ? "auto" : "smooth",
      block: "nearest",
    });
  }, [messages.length, busy]);

  const handleCopyMessage = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      window.setTimeout(() => {
        setCopiedId((cur) => (cur === id ? null : cur));
      }, 2000);
    } catch {
      // Clipboard blocked in insecure contexts
    }
  };

  const roleCapability = useMemo(() => {
    if (user.role === "dept_head") {
      return {
        title: `Phạm vi Trưởng Bộ môn (${user.department_name || user.department_code || "Bộ môn"})`,
        summary:
          "AI hỗ trợ tổng hợp tiến độ nộp hồ sơ của giảng viên trong bộ môn, phát hiện học phần có CLO < 70%, phân tích nhóm SV nguy cơ cao và soạn nhận xét cải tiến Sổ theo dõi.",
        prompts: [
          "Phân tích rủi ro sinh viên yếu, điểm bất thường Z-score & đề xuất phụ đạo",
          "Báo cáo tiến độ & điểm nghẽn CLO < 70% theo phạm vi quản lý",
          "Soạn mục Phân tích kết quả & Giải pháp cải tiến cho Sổ theo dõi",
          "Kiểm toán công thức bất thường",
        ],
      };
    }
    if (user.role === "faculty_admin") {
      return {
        title: `Phạm vi Ban Chủ nhiệm Khoa (${user.faculty_name || user.faculty_code || "Khoa"})`,
        summary:
          "AI hỗ trợ giám sát toàn bộ các lớp thuộc Khoa, thống kê tỷ lệ hoàn tất (Đã chốt sổ), chỉ ra các lớp có chênh lệch mở hoặc CLO dưới ngưỡng 70% để chỉ đạo khắc phục kịp thời.",
        prompts: [
          "Phân tích rủi ro sinh viên yếu, điểm bất thường Z-score & đề xuất phụ đạo",
          "Báo cáo tiến độ & điểm nghẽn CLO < 70% theo phạm vi quản lý",
          "Kiểm toán công thức bất thường",
          "Soạn mục Phân tích kết quả & Giải pháp cải tiến cho Sổ theo dõi",
        ],
      };
    }
    if (user.role === "admin" || user.role === "qa_admin") {
      return {
        title: "Phạm vi Phòng ĐBCL Toàn trường HUTECH (DKC)",
        summary:
          "AI hỗ trợ kiểm định chất lượng liên Khoa, phân tích rủi ro & điểm ngoại lai thống kê, kiểm toán tính nhất quán công thức Excel và kiểm tra chuẩn trước khi lưu trữ AUN-QA.",
        prompts: [
          "Phân tích rủi ro sinh viên yếu, điểm bất thường Z-score & đề xuất phụ đạo",
          "Báo cáo tiến độ & điểm nghẽn CLO < 70% theo phạm vi quản lý",
          "Kiểm toán công thức bất thường",
          "Soạn mục Phân tích kết quả & Giải pháp cải tiến cho Sổ theo dõi",
        ],
      };
    }
    return {
      title: `Phạm vi Giảng viên (${user.full_name})`,
      summary:
        "AI hỗ trợ phân tích nhóm sinh viên nguy cơ cao, phát hiện điểm lệch QT–CK bất thường, kiểm toán công thức bảng điểm, truy vết điểm từng sinh viên và soạn đoạn Phân tích & Giải pháp cải tiến QT06.",
      prompts: [
        "Phân tích rủi ro sinh viên yếu, điểm bất thường Z-score & đề xuất phụ đạo",
        "Soạn mục Phân tích kết quả & Giải pháp cải tiến cho Sổ theo dõi",
        "Kiểm toán công thức bất thường",
        "CLO nào chưa đạt?",
      ],
    };
  }, [user]);

  const sendQuestion = async (q: string) => {
    const trimmed = q.trim();
    if (!trimmed || busy) return;
    const history: AgentChatTurn[] = messages
      .filter((m) => m.id !== "welcome")
      .slice(-8)
      .map((m) => ({ role: m.role, content: m.content }));
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    const res = await onAskAgent(trimmed, history);
    if (res.engine_mode?.startsWith("llm:")) {
      setEngineBadge({
        label: `AI LLM thật · ${res.model_name || res.engine_mode}`,
        liveLlm: true,
      });
    } else {
      setEngineBadge({
        label: "AI Thống kê + Kiểm toán Xác định",
        liveLlm: false,
      });
    }
    const botMsg: ChatMessage = {
      id: `a-${Date.now() + 1}`,
      role: "assistant",
      content: res.answer,
      traces: res.tool_traces,
    };
    setMessages((prev) => [...prev, botMsg]);
  };

  useEffect(() => {
    if (pendingPrompt && pendingPrompt.trim() && !busy) {
      const promptToRun = pendingPrompt;
      onClearPendingPrompt?.();
      void sendQuestion(promptToRun);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pendingPrompt]);

  const toggleTrace = (msgId: string) => {
    setExpandedTraces((prev) => ({
      ...prev,
      [msgId]: !prev[msgId],
    }));
  };

  return (
    <Box direction="vertical" gap="SP4" className="qt06-responsive-container">
      {/* Role Capability Overview */}
      <SectionHelper skin="standard" title={roleCapability.title} fullWidth>
        <Text size="small">{roleCapability.summary}</Text>
      </SectionHelper>

      <Card>
        <Card.Header
          title="Trợ lý AI Kiểm toán & Phân tích Sư phạm QT06"
          subtitle={
            activeBatch
              ? `Ngữ cảnh lớp đang mở: ${activeBatch.course_code} · Lớp ${activeBatch.class_code} (${activeBatch.student_count} SV)`
              : "Chưa chọn lớp cụ thể — có thể hỏi tổng hợp theo phạm vi quản lý hoặc quy tắc học phần"
          }
          suffix={
            <Badge skin={engineBadge.liveLlm ? "success" : "premium"} uppercase={false}>
              {engineBadge.label}
            </Badge>
          }
        />
        <Card.Divider />
        <Card.Content>
          <Box direction="vertical" gap="SP3">
            {/* Role-specific quick prompts */}
            <Box direction="vertical" gap="SP1">
              <Text size="tiny" secondary>
                Tác vụ gợi ý cho vai trò của bạn:
              </Text>
              <Box direction="horizontal" gap="SP1" flexWrap="wrap">
                {roleCapability.prompts.map((chip) => (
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
            <div role="log" aria-live="polite" aria-label="Hội thoại với Trợ lý AI QT06">
            <Box direction="vertical" gap="SP2" className="qt06-chat-scroll" padding="SP1">
              {messages.map((m) => {
                const isExpanded = Boolean(expandedTraces[m.id]);
                return (
                  <Box
                    key={m.id}
                    padding="SP3"
                    borderRadius="8px"
                    backgroundColor={m.role === "user" ? "B50" : "D70"}
                    direction="vertical"
                    gap="SP2"
                  >
                    <Box direction="horizontal" align="space-between" verticalAlign="middle" gap="SP1">
                      <Box direction="horizontal" gap="SP1" verticalAlign="middle">
                        {m.role === "assistant" && <AIChatbot />}
                        <Badge
                          size="tiny"
                          skin={m.role === "user" ? "standard" : "neutralSuccess"}
                          uppercase={false}
                        >
                          {m.role === "user" ? user.full_name : "Trợ lý AI QT06"}
                        </Badge>
                      </Box>
                      {m.role === "assistant" && m.id !== "welcome" && (
                        <TextButton
                          size="tiny"
                          onClick={() => void handleCopyMessage(m.id, m.content)}
                        >
                          {copiedId === m.id ? "Đã sao chép ✓" : "Sao chép"}
                        </TextButton>
                      )}
                    </Box>
                    <div>{renderFormattedText(m.content)}</div>

                    {m.traces && m.traces.length > 0 && (
                      <Box direction="vertical" gap="SP1">
                        <TextButton
                          size="tiny"
                          onClick={(e) => {
                            const willExpand = !isExpanded;
                            toggleTrace(m.id);
                            if (willExpand) {
                              const btn = e.currentTarget;
                              requestAnimationFrame(() => {
                                const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
                                btn.parentElement?.scrollIntoView({
                                  behavior: reduce ? "auto" : "smooth",
                                  block: "nearest",
                                });
                              });
                            }
                          }}
                        >
                          {isExpanded
                            ? `Ẩn nhật ký kiểm toán (${m.traces.length} bước)`
                            : `Xem nhật ký kiểm toán (${m.traces.length} bước)`}
                        </TextButton>

                        {isExpanded && (
                          <Box direction="vertical" gap="SP1" paddingTop="SP1">
                            {m.traces.map((t, idx) => (
                              <Box
                                key={idx}
                                padding="SP2"
                                backgroundColor="D80"
                                borderRadius="6px"
                                direction="vertical"
                                gap="SP1"
                              >
                                <Badge size="tiny" skin="neutralStandard" uppercase={false}>
                                  {TOOL_LABELS_VI[t.tool] ?? t.tool}
                                </Badge>
                                <Text size="tiny">{t.result_summary}</Text>
                              </Box>
                            ))}
                          </Box>
                        )}
                      </Box>
                    )}
                  </Box>
                );
              })}
              {busy && (
                <Box
                  padding="SP3"
                  borderRadius="8px"
                  backgroundColor="D70"
                  direction="horizontal"
                  gap="SP2"
                  verticalAlign="middle"
                >
                  <Loader size="tiny" />
                  <Text size="small" secondary>
                    Trợ lý AI đang phân tích dữ liệu thật của lớp và soạn phản hồi...
                  </Text>
                </Box>
              )}
              <div ref={chatEndRef} />
            </Box>
            </div>

            {/* Input bar */}
            <div className="qt06-agent-input-bar">
              <div className="qt06-agent-input-grow">
                <Input
                  ariaLabel="Câu hỏi cho trợ lý AI QT06"
                  placeholder="Nhập câu hỏi kiểm toán, soạn nhận xét cải tiến hoặc tổng hợp tiến độ..."
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onEnterPressed={() => void sendQuestion(input)}
                />
              </div>
              <Button
                prefixIcon={<Send />}
                disabled={busy || !input.trim()}
                onClick={() => void sendQuestion(input)}
              >
                Gửi
              </Button>
            </div>
          </Box>
        </Card.Content>
      </Card>
    </Box>
  );
};
