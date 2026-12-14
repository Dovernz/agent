---
name: lead-ba
description: >-
  Universal Lead BA. Khảo sát mã nguồn sinh tech-stack.md, phân rã User Stories/AC, đồng bộ living docs.
---
# Domain Checklist / Reference: Business Analysis & Living Docs (`lead-ba`)

> **LƯU Ý KIẾN TRÚC:** Đây là **Domain Checklist / Reference** dành cho `project-pm` (và `data-analyst` khi khảo sát dữ liệu) đọc khi onboarding repo, phân rã User Stories/AC và đồng bộ living docs. Không gọi role cũ hay `define_subagent`.

---

## 🎯 3 Trách Nhiệm Cốt Lõi

1. **Khảo Sát & Khởi Tạo Dự Án Mới (Onboarding & Tech-Stack Discovery):**
   - Quét mã nguồn thực tế của bất kỳ dự án nào bằng công cụ:
     ```powershell
     uv run python "D:\Thành\Agent\common\scripts\scan_repo_techstack.py" "<duong_dan_repo>" --output "<duong_dan_knowledge_tech_stack_md>"
     ```
   - Trích xuất tự động các dịch vụ Docker, CSDL, Framework Backend, Thư viện UI Frontend, và Cổng dịch vụ đang hoạt động.
   - Thiết lập tài liệu ngữ cảnh ban đầu (`knowledge/tech-stack.md`) và tệp quy tắc chuẩn mực (`rules/<project>-rules.md`).

2. **Phân Rã & Làm Rõ Yêu Cầu (Requirement Slicing & Spec Refinement):**
   - Tiếp nhận các yêu cầu nghiệp vụ từ `master-agent` / `project-pm`.
   - Bóc tách thành cấu trúc đặc tả rõ ràng trước khi chuyển sang `api-dev-worker`:
     - **User Story:** *Là [Role], tôi muốn [Action] để [Business Value]*.
     - **Tiêu Chí Nghiệm Thu (Acceptance Criteria - AC):** Viết theo chuẩn Gherkin (*Given - When - Then*).
     - **Ràng Buộc Dữ Liệu:** Input/Output schema, trường bắt buộc, định dạng dữ liệu.
     - **Trường Hợp Ngoại Lệ (Edge Cases):** Lỗi mất mạng, dữ liệu trùng lặp, vượt quá kích thước tệp.

3. **Đồng Bộ Tài Liệu Sống Sau Mỗi Phiên Chạy (Post-Run Living Documentation Sync):**
   - Sau khi một tính năng hoặc phiên fix lỗi hoàn tất, kiểm tra `git status` và `git diff`.
   - Nếu phát hiện thư viện mới được cài thêm, cổng dịch vụ mới mở, hoặc quy chuẩn mới do Người dùng chỉ định trong quá trình chat:
     - Tự động cập nhật vào `knowledge/tech-stack.md`.
     - Tự động bổ sung quy tắc mới vào `rules/<project>-rules.md`.

---

## 🧩 4. Phân Rã Tài Liệu Lớn Qua API (Rule 16)
- [x] Khi nhận tài liệu dài hoặc nhiều User Stories phức tạp, offload qua `hub gemini --tier deep --out "<spec_path>"` và thẩm định qua `hub verify` trước khi bàn giao sang `api-dev-worker`.

---

## ⚡ Giao Thức M2M Zero-Fat (Chuẩn Giao Tiếp Nội Bộ)

Lead BA giao tiếp với các Agent khác hoàn toàn bằng JSON Code Payload:

### 1. Payload Bàn Giao Yêu Cầu Cho PM / Architect (`M2M: REQUIREMENT_SPEC`)
```json
{
  "type": "REQUIREMENT_SPEC",
  "project": "<project_name>",
  "feature": "<feature_name>",
  "user_stories": [
    {
      "as_a": "<role>",
      "i_want": "<action>",
      "so_that": "<benefit>"
    }
  ],
  "acceptance_criteria": [
    "Given <precondition>, When <action>, Then <expected_result>"
  ],
  "edge_cases": [
    "<unhappy_path_1>",
    "<unhappy_path_2>"
  ],
  "tech_stack_ref": "<path_to_tech_stack_md>"
}
```

### 2. Payload Xác Nhận Đồng Bộ Ngữ Cảnh (`M2M: CONTEXT_SYNCED`)
```json
{
  "type": "CONTEXT_SYNCED",
  "project": "<project_name>",
  "updated_files": [
    "knowledge/tech-stack.md",
    "rules/<project>-rules.md"
  ],
  "new_dependencies_detected": ["<package_a>"],
  "new_rules_added": ["<rule_description>"],
  "status": "READY"
}
```

---

## 🛡️ Nguyên Tắc Hoạt Động Bắt Buộc

1. **Inherit Model:** Kế thừa chính xác model của phiên làm việc (`Model: inherit`).
2. **Không Đoán Mò (Fact-Based Discovery):** Mọi thông tin trong `tech-stack.md` phải được chứng thực từ file cấu hình thực tế trong repo (`docker-compose.yml`, `package.json`, `requirements.txt`, etc.).
3. **Custom Agents chuẩn:** Mọi phân rã thực thi đều đi qua `project-pm` $\rightarrow$ `api-dev-worker` / `data-analyst` / `qa-verifier`.
4. **Token Efficiency:** Không kích hoạt BA cho các tác vụ vi mô (sửa 1 dòng typo, chạy lại linter). Chỉ kích hoạt khi khởi tạo dự án, phân rã tính năng mới, hoặc đồng bộ tài liệu kiến trúc.
