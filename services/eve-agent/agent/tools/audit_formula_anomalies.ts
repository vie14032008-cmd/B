import { z } from "zod";

export const auditFormulaAnomaliesSchema = z.object({
  batch_id: z.number().int().positive(),
});

export async function auditFormulaAnomalies(input: z.infer<typeof auditFormulaAnomaliesSchema>) {
  const baseUrl = process.env.QT06_API_GATEWAY_URL ?? "http://127.0.0.1:8000";
  const token = process.env.QT06_API_TOKEN ?? "";
  const res = await fetch(`${baseUrl}/api/v1/agent/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({
      batch_id: input.batch_id,
      question: "Kiểm tra lỗi công thức anomaly trong batch này",
    }),
  });
  if (!res.ok) throw new Error(`Audit failed: ${res.status}`);
  return res.json();
}
