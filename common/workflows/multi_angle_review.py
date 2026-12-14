"""
Multi-angle Parallel Code Review Workflow
Performs concurrent Security, Performance, and UI/UX reviews using specialized agents.
"""

# 1. Extract inputs from global args with safe defaults
target = args.get('target', '.')
context = args.get('context', '')
model_tier = args.get('model', 'flash')

# Define the shared schema for individual review angles
review_schema = {
    "type": "object",
    "properties": {
        "angle": {"type": "string"},
        "status": {"type": "string", "enum": ["PASS", "WARN", "FAIL", "NA"]},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "enum": ["HIGH", "MED", "LOW"]},
                    "location": {"type": "string"},
                    "summary": {"type": "string"},
                    "fix": {"type": "string"}
                },
                "required": ["severity", "location", "summary", "fix"]
            }
        }
    },
    "required": ["angle", "status", "issues"]
}

# 2. Phase: Fan-Out Review
# Execute three specialized agents concurrently
phase('Fan-Out Review')

review_angles = [
    (
        "Security Reviewer",
        f"Review the code at '{target}' for security vulnerabilities. Focus on OWASP Top 10, secret leaks, injection, and auth/RBAC. Additional context: {context}",
    ),
    (
        "Performance Reviewer",
        f"Review the code at '{target}' for performance bottlenecks. Focus on N+1 queries, memory/CPU hotspots, blocking I/O, and payload size. Additional context: {context}",
    ),
    (
        "UI/UX Reviewer",
        f"Review the code at '{target}' for UI/UX. Apply Rule 22 Fluid Responsive (Mobile 375px, Tablet 768px, Desktop 1440px). Check overflow, touch targets, and a11y. If this is backend-only code, return status 'NA'. Additional context: {context}",
    ),
]

# Wait for all parallel reviews to complete
review_results = await parallel(
    review_angles,
    lambda item: agent(
        role=item[0],
        model=model_tier,
        prompt=item[1],
        schema=review_schema,
    ),
)

# 3. Phase: Aggregate Report
# Synthesize the findings into a single Vietnamese Markdown report
phase('Aggregate Report')

aggregator_prompt = f"""
Bạn là chuyên gia Review Aggregator. Hãy tổng hợp 3 kết quả review sau đây thành một báo cáo Markdown bằng tiếng Việt.
Yêu cầu:
1. Độ dài tối đa 25 dòng.
2. Ưu tiên các vấn đề theo mức độ nghiêm trọng (HIGH -> MED -> LOW).
3. Đưa ra các hành động cụ thể (actionable).
4. Target: {target}

Kết quả từ các chuyên gia:
{review_results}
"""

report = await agent(
    role="Review Aggregator",
    model="flash",
    prompt=aggregator_prompt,
    schema={"type": "string"}
)

# 4. Final Output
log(report)
print(report)