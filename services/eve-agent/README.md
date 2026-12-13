# QT06 Eve Agent (Filesystem-First Pattern)

Filesystem-first AI Auditor layout modeled on Vercel's `eve` agent pattern:

- `agent/instructions.md`: System audit persona & zero-hallucination rules.
- `agent/skills/qt06-auditor/SKILL.md`: Domain workflow skill for QT06 CLO auditing.
- `agent/tools/*.ts`: 5 strongly-typed Zod tools (`inspect_course_rules`, `audit_formula_anomalies`, `trace_student_clo`, `explain_discrepancy`, `verify_qt06_readiness`) delegating to the local `agent-service` / `api-gateway` with zero hardcoded secrets and zero paid LLM API calls.

## Configuration

Set runtime environment variables (never commit secrets):

```bash
export QT06_API_GATEWAY_URL="http://127.0.0.1:8000"
export QT06_API_TOKEN="<jwt-token-from-login>"
```
