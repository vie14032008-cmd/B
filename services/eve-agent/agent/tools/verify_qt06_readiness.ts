import { z } from "zod";

export const verifyQt06ReadinessSchema = z.object({
  batch_id: z.number().int().positive(),
});

export async function verifyQt06Readiness(input: z.infer<typeof verifyQt06ReadinessSchema>) {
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
      question: "Kiểm tra điều kiện sẵn sàng chốt sổ và xuất hồ sơ QT06",
    }),
  });
  if (!res.ok) throw new Error(`Readiness check failed: ${res.status}`);
  return res.json();
}
