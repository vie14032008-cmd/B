import React from "react";
import {
  Badge,
  Box,
  CustomModalLayout,
  Divider,
  FormField,
  Input,
  Modal,
  SectionHelper,
  Text,
} from "@wix/design-system";
import type { CourseInferResponse, CoursePreset } from "../types/qt06";

export interface InferWizardState {
  file: File;
  inferResult: CourseInferResponse;
  draft: CoursePreset;
}

export interface CourseInferWizardModalProps {
  inferWizard: InferWizardState | null;
  classCode: string;
  busy: boolean;
  onClose: () => void;
  onChange: React.Dispatch<React.SetStateAction<InferWizardState | null>>;
  onConfirm: (file: File, preset: CoursePreset, classCode: string) => void;
}

function parseCloSplitsText(raw: string): Record<string, number> {
  const out: Record<string, number> = {};
  for (const part of raw.split(",")) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const [k, v] = trimmed.split(":").map((s) => s.trim());
    const num = Number(v);
    if (k && Number.isFinite(num) && num >= 0) {
      out[k.toUpperCase()] = num;
    }
  }
  return out;
}

function formatCloSplitsText(splits: Record<string, number>): string {
  return Object.entries(splits)
    .map(([k, v]) => `${k}:${v}`)
    .join(", ");
}

export const CourseInferWizardModal: React.FC<CourseInferWizardModalProps> = ({
  inferWizard,
  classCode,
  busy,
  onClose,
  onChange,
  onConfirm,
}) => {
  return (
    <Modal
      isOpen={inferWizard !== null}
      onRequestClose={onClose}
      shouldCloseOnOverlayClick
      scrollableContent
    >
      {inferWizard && (
        <CustomModalLayout
          title={`Kiểm tra & Xác nhận Cấu trúc Học phần — ${inferWizard.draft.code}`}
          subtitle={`Phát hiện ${inferWizard.inferResult.student_count} sinh viên · Tệp: ${inferWizard.file.name}`}
          width="min(840px, 94vw)"
          maxHeight="85dvh"
          showHeaderDivider
          showFooterDivider
          closeButtonProps={{ onClick: onClose }}
          secondaryButtonText="Hủy"
          secondaryButtonOnClick={onClose}
          primaryButtonText="Lưu quy tắc môn & Tính CLO ngay"
          primaryButtonProps={{
            disabled: busy || (inferWizard.inferResult.errors?.length ?? 0) > 0,
          }}
          primaryButtonOnClick={() => {
            onConfirm(inferWizard.file, inferWizard.draft, classCode);
          }}
          content={
            <Box direction="vertical" gap="SP3">
              <Box direction="horizontal" gap="SP1" flexWrap="wrap" verticalAlign="middle">
                <Badge
                  skin={inferWizard.inferResult.student_count > 0 ? "success" : "warning"}
                  uppercase={false}
                >
                  {inferWizard.inferResult.student_count} sinh viên mẫu
                </Badge>
                <Badge skin="standard" uppercase={false}>
                  {inferWizard.draft.clos.length} CLO
                </Badge>
                <Badge skin="neutralStandard" uppercase={false}>
                  {inferWizard.draft.criteria.length} cột tiêu chí
                </Badge>
                {inferWizard.inferResult.detected_sheets.map((sh, idx) => {
                  const label =
                    typeof sh === "string"
                      ? sh
                      : `${sh.name ?? sh.sheet ?? "Sheet"} (${sh.role ?? "auto"})`;
                  return (
                    <Badge key={`${label}-${idx}`} size="small" skin="neutral" uppercase={false}>
                      Sheet: {label}
                    </Badge>
                  );
                })}
              </Box>

              {(inferWizard.inferResult.errors?.length ?? 0) > 0 && (
                <SectionHelper
                  skin="danger"
                  title={`Đã chặn tính điểm — Tệp còn ${inferWizard.inferResult.errors?.length} lỗi ảnh hưởng kết quả`}
                  size="small"
                  fullWidth
                >
                  <Box direction="vertical" gap="SP1">
                    {inferWizard.inferResult.errors?.map((errMsg, idx) => (
                      <Text key={idx} size="small">
                        • {errMsg}
                      </Text>
                    ))}
                  </Box>
                </SectionHelper>
              )}

              {inferWizard.inferResult.anomalies.map((an, idx) => (
                <SectionHelper key={idx} skin="danger" size="small" fullWidth>
                  [{an.code}] {an.message}
                </SectionHelper>
              ))}

              {inferWizard.inferResult.inference_notes.length > 0 && (
                <SectionHelper skin="standard" size="small" fullWidth>
                  {inferWizard.inferResult.inference_notes.join(" · ")}
                </SectionHelper>
              )}

              <Box direction="horizontal" gap="SP2" flexWrap="wrap">
                <Box width="150px">
                  <FormField label="Mã học phần">
                    <Input
                      size="small"
                      value={inferWizard.draft.code}
                      onChange={(e) =>
                        onChange((prev) =>
                          prev
                            ? {
                                ...prev,
                                draft: {
                                  ...prev.draft,
                                  code: e.target.value.toUpperCase(),
                                },
                              }
                            : null
                        )
                      }
                    />
                  </FormField>
                </Box>
                <Box width="260px">
                  <FormField label="Tên học phần">
                    <Input
                      size="small"
                      value={inferWizard.draft.name}
                      onChange={(e) =>
                        onChange((prev) =>
                          prev
                            ? { ...prev, draft: { ...prev.draft, name: e.target.value } }
                            : null
                        )
                      }
                    />
                  </FormField>
                </Box>
                <Box width="120px">
                  <FormField label="Tỷ trọng QT">
                    <Input
                      size="small"
                      type="number"
                      step={0.05}
                      value={String(inferWizard.draft.qt_weight)}
                      onChange={(e) => {
                        const qt = Number(e.target.value);
                        if (!Number.isFinite(qt)) return;
                        onChange((prev) =>
                          prev
                            ? {
                                ...prev,
                                draft: {
                                  ...prev.draft,
                                  qt_weight: qt,
                                  ck_weight: Number(Math.max(0, 1 - qt).toFixed(2)),
                                  has_ck: 1 - qt > 0.001,
                                },
                              }
                            : null
                        );
                      }}
                    />
                  </FormField>
                </Box>
                <Box width="120px">
                  <FormField label="Tỷ trọng CK">
                    <Input
                      size="small"
                      type="number"
                      step={0.05}
                      value={String(inferWizard.draft.ck_weight)}
                      onChange={(e) => {
                        const ck = Number(e.target.value);
                        if (!Number.isFinite(ck)) return;
                        onChange((prev) =>
                          prev
                            ? {
                                ...prev,
                                draft: {
                                  ...prev.draft,
                                  ck_weight: ck,
                                  has_ck: ck > 0.001,
                                },
                              }
                            : null
                        );
                      }}
                    />
                  </FormField>
                </Box>
              </Box>

              <Divider />
              <Text size="small" weight="bold">
                Cấu hình từng cột điểm &amp; Tách CLO (có thể chỉnh trước khi tính)
              </Text>

              <Box direction="vertical" gap="SP2">
                {inferWizard.draft.criteria.map((cr, idx) => (
                  <Box
                    key={`${cr.key}-${idx}`}
                    padding="SP2"
                    backgroundColor="D70"
                    borderRadius="8px"
                    direction="horizontal"
                    gap="SP2"
                    flexWrap="wrap"
                    verticalAlign="bottom"
                  >
                    <Box width="180px">
                      <FormField label={`Cột (${cr.component} · ${cr.scoring_mode})`}>
                        <Input
                          size="small"
                          value={cr.label}
                          onChange={(e) => {
                            const val = e.target.value;
                            onChange((prev) => {
                              if (!prev) return null;
                              const nextCriteria = [...prev.draft.criteria];
                              nextCriteria[idx] = { ...cr, label: val };
                              return {
                                ...prev,
                                draft: { ...prev.draft, criteria: nextCriteria },
                              };
                            });
                          }}
                        />
                      </FormField>
                    </Box>
                    <Box width="100px">
                      <FormField label="Trọng số HP">
                        <Input
                          size="small"
                          type="number"
                          step={0.05}
                          value={String(cr.weight_hp)}
                          onChange={(e) => {
                            const w = Number(e.target.value);
                            if (!Number.isFinite(w)) return;
                            onChange((prev) => {
                              if (!prev) return null;
                              const nextCriteria = [...prev.draft.criteria];
                              nextCriteria[idx] = { ...cr, weight_hp: w };
                              return {
                                ...prev,
                                draft: { ...prev.draft, criteria: nextCriteria },
                              };
                            });
                          }}
                        />
                      </FormField>
                    </Box>
                    <Box width="90px">
                      <FormField label="Max Raw">
                        <Input
                          size="small"
                          type="number"
                          step={0.5}
                          value={String(cr.max_raw)}
                          onChange={(e) => {
                            const m = Number(e.target.value);
                            if (!Number.isFinite(m) || m <= 0) return;
                            onChange((prev) => {
                              if (!prev) return null;
                              const nextCriteria = [...prev.draft.criteria];
                              nextCriteria[idx] = { ...cr, max_raw: m };
                              return {
                                ...prev,
                                draft: { ...prev.draft, criteria: nextCriteria },
                              };
                            });
                          }}
                        />
                      </FormField>
                    </Box>
                    <Box width="220px">
                      <FormField label="Phân bổ CLO (vd: CLO1:0.5, CLO2:0.5)">
                        <Input
                          size="small"
                          value={formatCloSplitsText(cr.clo_splits)}
                          onChange={(e) => {
                            const parsed = parseCloSplitsText(e.target.value);
                            onChange((prev) => {
                              if (!prev) return null;
                              const nextCriteria = [...prev.draft.criteria];
                              nextCriteria[idx] = { ...cr, clo_splits: parsed };
                              return {
                                ...prev,
                                draft: { ...prev.draft, criteria: nextCriteria },
                              };
                            });
                          }}
                        />
                      </FormField>
                    </Box>
                  </Box>
                ))}
              </Box>
            </Box>
          }
        />
      )}
    </Modal>
  );
};
