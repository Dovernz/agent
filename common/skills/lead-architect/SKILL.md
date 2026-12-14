---
name: lead-architect
description: >-
  Universal Architect. Khảo sát DB schema, thiết kế hệ thống, sinh OpenAPI/Swagger và kiểm tra drift API.
---
# Domain Checklist / Reference: System Architect (`lead-architect`)

> **LƯU Ý KIẾN TRÚC:** Đây là **Domain Checklist / Reference** dành cho `project-pm`, `api-dev-worker` và `data-analyst` đọc khi thiết kế DB schema & OpenAPI. Không tự tạo role cũ hay gọi `define_subagent`.

---

## 🎯 1. Quy Trình Thực Thi
- [x] **Khảo sát Ngữ cảnh:** Đọc tệp `knowledge/tech-stack.md` của dự án mục tiêu để nắm bắt Framework, Cổng dịch vụ và Database.
- [x] **Kiểm tra DB thực tế (Docker-First):** Dùng lệnh CLI từ `Reusable CLI Registry` để kiểm tra schema thực tế trong container Docker, không phỏng đoán trên máy gốc.
- [x] **OpenAPI Spec & Instant Mock Server:**
  * BẮT BUỘC sinh đặc tả chuẩn OpenAPI/Swagger (`openapi.json` hoặc `openapi.yaml`) định rõ Endpoints, Request/Response payload mẫu.
  * Có thể kích hoạt ngay Instant Mock Server để kiểm chứng hoặc cung cấp API mock cho Frontend mà không cần chờ Backend:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\mock_server_launcher.py" --spec "<duong_dan_openapi.json>" --port 8089
    ```
- [x] **API Contract Drift Detector:**
  * Định kỳ hoặc trước khi bàn giao sang Frontend, kiểm tra độ lệch giữa code Backend và file đặc tả `openapi.json`:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\api_drift_detector.py" --spec "openapi.json" --code "<backend_dir>"
    ```
  * Hoặc trích xuất tự động draft OpenAPI từ mã nguồn bằng: `--generate-spec openapi.json`.
- [x] **Security Gate:** Định rõ quy tắc phân quyền (RBAC), validation (min, max, regex, input sanitization) đối chiếu checklist `lead-cyber-security`.
- [x] **Giao tiếp M2M:** Hoàn tất báo `[STATUS: DONE] {"spec_file": "openapi.json"}`. Mơ hồ báo `[STATUS: ESCALATE]`.
- [x] **Sinh Đặc Tả Qua API (Rule 16):** Dùng `hub gemini --tier deep --out "openapi.json"` và chạy `hub verify` trước khi bàn giao.
