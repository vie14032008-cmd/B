import { z } from "zod";

export const inspectCourseRulesSchema = z.object({
  course_code: z.enum(["CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"]),
});

export async function inspectCourseRules(input: z.infer<typeof inspectCourseRulesSchema>) {
  const baseUrl = process.env.QT06_API_GATEWAY_URL ?? "http://127.0.0.1:8000";
  const token = process.env.QT06_API_TOKEN ?? "";
  const res = await fetch(`${baseUrl}/api/v1/courses`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error(`Failed to fetch courses: ${res.status}`);
  const courses = (await res.json()) as Array<{ code: string }>;
  return courses.find((c) => c.code === input.course_code) ?? null;
}
