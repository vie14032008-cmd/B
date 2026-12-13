import { z } from "zod";

export const traceStudentCloSchema = z.object({
  batch_id: z.number().int().positive(),
  student_id: z.string().min(4),
});

export async function traceStudentClo(input: z.infer<typeof traceStudentCloSchema>) {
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
      question: `Truy vết điểm CLO sinh viên ${input.student_id}`,
    }),
  });
  if (!res.ok) throw new Error(`Trace failed: ${res.status}`);
  return res.json();
}
