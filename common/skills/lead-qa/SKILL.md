---
name: lead-qa
description: >-
  Universal QA Lead. Chạy test matrix E2E/Unit trong Docker, code review, kiểm soát QA loop, cleanup file rác.
---
# Domain Checklist / Reference: QA Verification (`lead-qa`)

> **LƯU Ý KIẾN TRÚC:** Đây là **Domain Checklist / Reference** bổ trợ cho Custom Agent `qa-verifier` và skill `qa-e2e-suite`. Không gọi role cũ hay `define_subagent`.

---

## 🎯 1. Quy Trình Thực Thi
- [x] **Ủy Thác Viết Test Suite Cho Gemini API (Rule 16 - BẮT BUỘC):**
  * TUYỆT ĐỐI CẤM tự gõ kịch bản test dài trong context chat Antigravity.
  * BẮT BUỘC dùng lệnh CLI để Gemini API Pool sinh bộ test trực tiếp vào ổ cứng:
    ```powershell
    hub gemini --tier standard --prompt "Viết trọn bộ test cases cho module <tên>" --out "tests/test_<name>.py"
    ```
  * Cổng kiểm định `output_verifier` sẽ tự động thẩm định và vá lỗi cú pháp ngay khi file được lưu.
- [x] **Kiểm thử Tự Động (Universal Test Matrix Runner & Docker-First):**
  * Kích hoạt ma trận kiểm thử toàn diện đa tầng (Unit, Integration, Lint):
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\test_matrix_runner.py" "<duong_dan_repo>" --json
    ```
  * Hoặc chạy trực tiếp test suite nội bộ trong container Docker theo bảng `Reusable CLI Registry` trong `tech-stack.md`. Mọi lệnh test BẮT BUỘC chạy trong Docker.
- [x] **Kiểm Thử Giao Diện Đa Thiết Bị & Bằng Chứng 3 Cấu Hình (PC/Tablet/Mobile - Rule 22):**
  * Với mọi tính năng có giao diện người dùng, BẮT BUỘC kiểm thử song song trên cả 3 loại cấu hình:
    1. **PC (Desktop >= 1280px)**
    2. **Tablet (768px - 1024px)**
    3. **Mobile (375px - 414px)**
  * Kiểm tra kỹ tính đàn hồi: không bị vỡ khung, không tràn viền gây thanh cuộn ngang (horizontal scrollbar), các nút bấm/menu responsive (hamburger/drawer) hoạt động mượt mà, không đè lấn text hay ảnh.
  * **BẮT BUỘC chụp lại ảnh bằng chứng (Proof Screenshots) ở cả 3 loại cấu hình máy (PC, Tablet, Mobile)** sau khi kiểm thử giao diện xong.
  * Lưu ảnh proof vào thư mục Artifacts của Antigravity (`brain/<conversation-id>/`) và đính kèm vào báo cáo nghiệm thu trực quan (`qa_report_builder.py`) để User nghiệm thu.
- [x] **Code Review Khách Quan, Linter Guard & Hiệu Năng DB:**
  * Chạy `linter_guard.py` để quét tự động lỗi cú pháp và secret leaks:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\linter_guard.py" "<duong_dan_repo>" --json
    ```
  * Chạy `api_drift_detector.py` để kiểm tra độ đồng nhất giữa Backend và OpenAPI spec:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\api_drift_detector.py" --spec "<openapi.json>" --code "<code_dir>"
    ```
  * Chạy `db_query_profiler.py` khi có log truy vấn DB để đảm bảo không bị dính N+1 query.
  * Kiểm tra mã nguồn do Frontend/Backend viết xem có đạt tiêu chuẩn Clean Code (DRY, hàm ngắn, không hardcode, kiểm tra an toàn theo `lead-cyber-security`).
- [x] **Auto-Purge & Tear-Down (Xóa Sạch Proof Cũ Trước & Sau Khi Chạy):**
  * **TRƯỚC KHI CHẠY TEST:** Bắt buộc dọn sạch toàn bộ ảnh proof và script test nháp của các lần chạy trước đó bằng hub_cleaner.py --clean, tuyệt đối không để dồn ứ hay lẫn lộn proof cũ với đợt kiểm thử mới.
  * **SAU KHI CHẠY TEST:** Tự động dọn dẹp bản ghi rác trong DB và di chuyển/xóa file tạm.
  * Dọn dẹp bản ghi rác vừa tạo ra trong DB sau khi chạy test E2E.
  * Tự động xóa bỏ mọi script dùng 1 lần và ảnh chụp màn hình tạm thời:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\hub_cleaner.py" "<duong_dan_repo_hoac_du_an>" --clean
    ```
  * Nếu ảnh chụp màn hình cần giữ làm bằng chứng nghiệm thu, BẮT BUỘC lưu vào thư mục Artifacts của Antigravity (`brain/<conversation-id>/`), tuyệt đối không để rải rác trong thư mục code dự án.
- [x] **Giao tiếp M2M & Incident Dispatch (Log Truncation):**
  * Tất cả test vượt qua: Báo `[STATUS: PASS]`.
  * Có lỗi: Ghi toàn bộ Error Log/Traceback vào file (ví dụ: `logs/qa_error.log`). CHỈ gửi JSON path cho PM: `[STATUS: FAIL] {"log_file": "logs/qa_error.log"}`. Tuyệt đối cấm dán log dài vào chat.
  * Nếu xảy ra sự cố nghiêm trọng hoặc vượt quá 3 lần QA Loop thất bại (`[STATUS: ESCALATE]`), kích hoạt thông báo khẩn cấp:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\notify_dispatcher.py" --type QA_ESCALATE --title "QA Loop Failure" --severity CRITICAL
    ```
- [x] **Xuất Báo Cáo Nghiệm Thu Kèm Ảnh 1-Click (`qa_report_builder.py`):**
  * Khi User cần xem báo cáo nghiệm thu trực quan kèm ảnh chụp màn hình, kích hoạt:
    ```powershell
    uv run python "D:\Thành\Agent\common\scripts\qa_report_builder.py" --project "<project>" --title "<title>" --screenshots "<brain_artifact_dir>" --output "<output_report_path>"
    ```
- [x] **Tích Hợp `qa-e2e-suite` & Chrome DevTools:** Ưu tiên kết hợp `common/skills/qa-e2e-suite/SKILL.md` và plugin `chrome-devtools` (`chrome-devtools`, `a11y-debugging`, `debug-optimize-lcp`) khi kiểm thử Web UI/Performance.
