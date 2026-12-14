---
name: office-doc-suite
description: 'Bo ky nang dung chung doc/xuat Excel, Word, BRD va Policy (Peek-and-Script, tham chieu scripts vietjet-ancillary & vietjet-brd).'
---

# Kỹ năng Office Doc Suite (Antigravity Standard)

## 1. Mục đích
Bộ kỹ năng này được thiết kế để hợp nhất quy chuẩn xử lý tài liệu văn phòng
trong toàn bộ hệ sinh thái dự án. Mục tiêu chính bao gồm:
- Thống nhất đường dẫn và phương thức gọi script đọc/xuất tài liệu Office.
- Hỗ trợ các định dạng: Excel (.xlsx, .csv), Word (.docx), BRD và Policy.
- Phục vụ đa vai trò: project-pm, api-dev-worker và data-analyst.
- Đảm bảo hiệu suất hệ thống khi xử lý tệp tin có dung lượng lớn.

## 2. Nguyên tắc bắt buộc
Để đảm bảo tính ổn định và an toàn dữ liệu, mọi tác vụ phải tuân thủ:

### 2.1. Chiến lược Peek-and-Script
- Nghiêm cấm hành vi đọc toàn bộ nội dung file Excel hoặc CSV lớn vào context.
- Chỉ thực hiện "Peek": Đọc header và tối đa 3 dòng dữ liệu mẫu.
- Việc xử lý dữ liệu chi tiết phải được thực hiện thông qua script thực thi.

### 2.2. Bảo toàn tương thích ngược
- Tuyệt đối không xóa hoặc thay đổi logic của các script gốc tại dự án.
- Các script mới phải được kế thừa hoặc gọi tham chiếu từ các script hiện có.
- Đảm bảo các module cũ vẫn hoạt động bình thường sau khi cập nhật suite.

## 3. Danh mục Script thực tế (Đường dẫn tuyệt đối)
Hệ thống sử dụng các script tập trung tại các thư mục dự án trọng điểm:

- **Excel Inspection & Sampling:**
  `projects/vietjet-ancillary/skills/excel-builder/scripts/peek_data_sample.ps1`
  `projects/vietjet-ancillary/skills/excel-builder/scripts/inspect_workspace_files.ps1`

- **Excel Processing & Generation:**
  `projects/vietjet-ancillary/skills/excel-builder/scripts/build_consolidated_workbook.ps1`
  `projects/vietjet-ancillary/skills/excel-builder/scripts/generate_executive_excel.ps1`

- **BRD & Data Reading (Python):**
  `projects/vietjet-brd/scripts/excel_reader.py`
  `projects/vietjet-brd/scripts/brd_builder.py`

## 4. Quy trình thực hiện 3 bước
Mọi yêu cầu xử lý tài liệu phải tuân thủ quy trình nghiêm ngặt sau:

### Bước 1: Peek & Schema
- Sử dụng `peek_data_sample.ps1` hoặc `excel_reader.py` để lấy cấu trúc.
- Xác định các cột dữ liệu, kiểu dữ liệu và các ràng buộc liên quan.
- Xác nhận schema với yêu cầu của người dùng trước khi xử lý diện rộng.

### Bước 2: Xử lý & Đối chiếu ngoài Context
- Viết hoặc gọi script để thực hiện logic tính toán, so khớp dữ liệu.
- Mọi thao tác logic phức tạp phải diễn ra trong môi trường thực thi script.
- LLM chỉ đóng vai trò điều phối và kiểm soát luồng chạy.

### Bước 3: Xuất báo cáo & Trả kết quả M2M
- Sử dụng các builder script để tạo file đầu ra (Excel, Word, BRD).
- Trả về đường dẫn file đã xuất cho người dùng.
- Đồng thời trả về kết quả định dạng M2M JSON để tích hợp tự động.

---
*Ghi chú: Luôn kiểm tra quyền truy cập file trước khi thực thi script.*