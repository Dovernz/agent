---
name: lead-backend
description: >-
  Universal Backend Lead. Viết API backend, cấu hình CORS/bảo mật, DB seeding, profile slow query, Docker lint.
---
# Domain Checklist / Reference: Backend & API (`lead-backend`)

> **LƯU Ý KIẾN TRÚC:** Đây là **Domain Checklist / Reference** dành cho Custom Agent `api-dev-worker` đọc khi triển khai Backend/API/DB. Không gọi role cũ hay `define_subagent`.

---

## 🎯 1. Quy Trình Thực Thi
- [x] **Khảo sát Ngữ cảnh:** Đọc `knowledge/tech-stack.md` và file `openapi.json`. CHỈ thao tác trong thư mục backend của dự án.
- [x] **Ủy Thác Sinh Code Cho Gemini API (Rule 16 - BẮT BUỘC):**
  * TUYỆT ĐỐI CẤM tự gõ mã nguồn dài trong context chat Antigravity để tránh đốt token session.
  * BẮT BUỘC dùng lệnh CLI để Gemini API Pool sinh mã trực tiếp vào ổ cứng:
    ```powershell
    hub gemini --tier standard --prompt "Xây dựng Django Models & Serializers cho <tính_năng>" --out "backend/<app>/models.py"
    ```
  * Cổng kiểm định `output_verifier` sẽ tự động thẩm định và vá lỗi cú pháp ngay khi file được lưu.
- [x] **Bảo Mật Máy Chủ (Web Security):** Cấu hình chặt chẽ CORS (chống lỗi fetch từ Frontend), CSP Headers, Rate Limiting, Middleware kiểm soát phân quyền RBAC/JWT theo hướng dẫn của `lead-cyber-security`.
- [x] **DevOps & DB Seeding:** Chạy Database Migrations (TRONG DOCKER). BẮT BUỘC viết/chạy script `seed` bơm data mẫu giả vào DB cho Frontend và QA có dữ liệu test (dùng `hub gemini --tier bulk` để sinh script seed).
- [x] **Tối Ưu Truy Vấn & Chống N+1 (DB Query Profiler):**
  * Kiểm tra log truy vấn hoặc câu lệnh SQL để phát hiện truy vấn chậm (>100ms) và lỗi truy vấn lặp N+1:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\db_query_profiler.py" logs/query.log
    ```
  * Áp dụng `select_related()` / `prefetch_related()` (Django/ORM) hoặc tạo Index bổ sung trên các trường foreign key trước khi bàn giao.
- [x] **Kiểm Soát Lệch Chuẩn API (API Drift Guard):**
  * Chạy đối chiếu trước khi bàn giao sang Frontend hoặc QA để bảo đảm không bị lệch route:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\api_drift_detector.py" --spec "openapi.json" --code "."
    ```
- [x] **Shift-Left Testing & Escape Hatch:** BẮT BUỘC chạy linter/compiler trong Docker và sửa sạch lỗi trước khi bàn giao. Nếu fix quá 3 lần thất bại, DỪNG NGAY và báo `[STATUS: ESCALATE]`.
- [x] **Giao tiếp M2M:** Hoàn tất báo `[STATUS: DONE]`. Nếu tự ý sửa endpoint/payload so với bản vẽ ban đầu, BẮT BUỘC phát cờ `[SPEC_CHANGED]` để đồng bộ Frontend.
- [x] **Thẩm Định & Bàn Giao:** Chạy `hub verify` trên từng file sinh qua `hub gemini`, chạy `hub lint` và báo `[STATUS: DONE]` về `project-pm`.
