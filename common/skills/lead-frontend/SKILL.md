---
name: lead-frontend
description: >-
  Universal Frontend Lead. Thiết kế UI/UX Mobile-First, sinh API client từ OpenAPI, mock server, test UI.
---
# Domain Checklist / Reference: Frontend & UI/UX (`lead-frontend`)

> **LƯU Ý KIẾN TRÚC:** Đây là **Domain Checklist / Reference** dành cho Custom Agent `api-dev-worker` đọc khi triển khai Frontend Fluid Responsive (Rule 22). Không gọi role cũ hay `define_subagent`.

---

## 🎯 1. Quy Trình Thực Thi
- [x] **Khảo sát Ngữ cảnh:** Đọc `knowledge/tech-stack.md` và file `openapi.json` của dự án. CHỈ thao tác trong thư mục frontend được chỉ định.
- [x] **Ủy Thác Sinh Code Cho Gemini API (Rule 16 - BẮT BUỘC):**
  * TUYỆT ĐỐI CẤM tự gõ code React/Component dài trong chat context Antigravity.
  * BẮT BUỘC dùng lệnh CLI để Gemini API Pool sinh mã trực tiếp vào ổ cứng:
    ```powershell
    hub gemini --tier standard --prompt "Xây dựng React UI component <tên> chuẩn Tailwind" --out "frontend/src/components/<name>.tsx"
    ```
  * Cổng kiểm định `output_verifier` sẽ tự động thẩm định và vá lỗi cú pháp ngay khi file được lưu.
- [x] **Auto-Gen API & Mock Server:**
  * Dùng CLI (chạy trong Docker) tự sinh mã API Client / React Query từ OpenAPI spec. CẤM gõ tay code fetch API để tiết kiệm Token.
  * Nếu Backend thực tế chưa hoàn tất hoặc cần kiểm thử giao diện độc lập, Frontend có thể chạy Mock API Server ngay lập tức:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\mock_server_launcher.py" --spec "<duong_dan_openapi.json>" --port 8089
    ```
    Mock Server hỗ trợ CORS 100%, tự động giả lập đầy đủ CRUD và trả dữ liệu JSON theo schema.
- [x] **Fluid Responsive Layout & Đa Thiết Bị (PC / Tablet / Mobile - Rule 22):**
  * Thiết kế UI/UX theo tư duy fluid & responsive đồng thời trên cả 3 giao diện: **PC (Desktop >= 1280px)**, **Tablet (768px - 1024px)**, và **Mobile (375px - 414px)**.
  * **CẤM TUYỆT ĐỐI fix cứng vị trí & kích thước cụ thể** (như hardcode `width: 1200px`, fixed px margin/padding, hay `position: absolute` chết không co giãn).
  * **BẮT BUỘC** dùng Flexbox, CSS Grid, container queries, đơn vị tương đối (`%`, `rem`, `vw/vh`, `clamp()`), Tailwind responsive classes (`sm:`, `md:`, `lg:`, `xl:`, `2xl:`) để khung giao diện tự động co giãn, đàn hồi mượt mà khi thay đổi độ rộng màn hình, thu nhỏ cửa sổ hoặc chia đôi tab.
  * Chia nhỏ components (Component-Driven), lazy load trang/ảnh nặng, quản lý state nhẹ nhàng (Zustand/SWR).
- [x] **Shift-Left Linter & Escape Hatch:** BẮT BUỘC chạy linter nội bộ trong container Docker. Tự sửa 100% lỗi syntax trước khi bàn giao. Nếu tự sửa quá 3 lần thất bại, DỪNG NGAY và báo `[STATUS: ESCALATE]`.
- [x] **Giao tiếp M2M:** Code sạch chạy `hub verify` và báo `[STATUS: DONE]` về `project-pm`. Nếu có thay đổi spec từ Backend, cập nhật lại code ngay.
