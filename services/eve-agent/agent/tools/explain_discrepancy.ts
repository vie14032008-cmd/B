import { z } from "zod";

export const explainDiscrepancySchema = z.object({
  batch_id: z.number().int().positive(),
  student_id: z.string().optional(),
});

export async function explainDiscrepancy(input: z.infer<typeof explainDiscrepancySchema>) {
  const baseUrl = process.env.QT06_API_GATEWAY_URL ?? "http://127.0.0.1:8000";
  const token = process.env.QT06_API_TOKEN ?? "";
  const target = input.student_id ? ` sinh viên ${input.student_id}` : "";
  const res = await fetch(`${baseUrl}/api/v1/agent/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({
      batch_id: input.batch_id,
      question: `Giải thích chênh lệch điểm Excel vs App${target}`,
    }),
  });
  if (!res.ok) throw new Error(`Explain discrepancy failed: ${res.status}`);
  return res.json();
}
