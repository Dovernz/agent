# Project Checkpoint: dental-project (Phòng Khám Nha Khoa Minh Sinh)

- **Cập nhật lần cuối:** 2026-11-16 08:58
- **Trạng thái hiện tại:** 
  - Đang ở nhánh Git `main` (Mã nguồn đã commit sạch sẽ và push lên `origin/main`).
  - Toàn bộ 4 phân hệ (Booking Web, EMR 32 Răng, Django Unfold Admin, WordPress CMS) đã được đồng bộ, tối ưu hoàn chỉnh.

---

## 📌 Các Mốc Tính Năng Đã Hoàn Thành (Milestone Progress)

5. **Đồng Bộ Cơ Sở Động, Quản Lý Khung Giờ & Dark Mode Admin (2026-11-16):**
   - **Đồng bộ Cơ sở Động (Dynamic Clinics):** Danh sách cơ sở trên web đặt lịch (`/dat-lich/`) fetch 100% động từ Django API `/api/clinics/`. Thêm/sửa cơ sở trong Django Admin lập tức hiển thị ngoài web kèm hotline, địa chỉ và Google Maps tương ứng.
   - **Quản lý Slot & Capacity tự động:** Slot giờ nào kín (active bookings >= total_chairs của cơ sở) tự động hiển thị màu xám, disabled, nhãn "Đã kín". Khi hủy ('cancelled') hoặc xong sớm ('completed'), slot lập tức được giải phóng ("Còn X chỗ").
   - **Tối ưu Giao diện Chọn Dịch vụ:** Mở rộng container Bước 1, bỏ giới hạn scroll cũ (`max-height: 250px`), thiết kế grid thoáng đãng, card sắc nét, responsive đa thiết bị.
   - **Dark Mode Admin Lịch Ngày (`/admin/operations/dailyschedule/`):** Hoàn thiện dark mode cho các nút filter ("Sắp tới", "Đã xong", "Đã hủy"), selector cơ sở và date input đồng bộ 100% với giao diện Unfold.


1. **Đồng Bộ Giao Diện Header / Footer (WordPress & Booking Portal):**
   - Đồng bộ hoàn toàn Header và Footer của Cổng đặt lịch (`/booking/` và `/booking/success/`) theo WordPress Theme `minhsinh-dental`.
   - Màu sắc Header trắng thanh lịch, nút CTA đặt lịch dạng pill bo góc `border-radius: 9999px` xanh dương `#2563eb`.
   - Footer đổi sang tone màu sáng `#f8fafc`, loại bỏ nền đen tối cũ (`#0b132b`).
   - Xóa bỏ triệt để Cơ sở 3 (789 Cầu Giấy, Hà Nội), chuẩn hóa hệ thống 2 cơ sở chính thức:
     - *Cơ sở 1:* 123 Phố Huế, Hai Bà Trưng, Hà Nội.
     - *Cơ sở 2:* 456 Nguyễn Trãi, Thanh Xuân, Hà Nội.

2. **Cơ Chế Phân Quyền Động & Tối Ưu UX Phân Quyền (Dynamic RBAC):**
   - Loại bỏ cơ chế fix cứng chỉ Admin & Marketing; hỗ trợ cấp quyền linh hoạt theo từng menu cho từng User cụ thể (ví dụ: Bác sĩ được cấp quyền viết bài thì sidebar tự mở mục WordPress).
   - Bộ lọc Tab nhanh (Quick Tabs Filter) theo từng nhóm menu giúp chọn phân quyền tức thì mà không cần cuộn trang.
   - Thẻ Pills gọn gàng cho việc chọn Nhóm quyền (Group/Role Selector).
   - Sửa lỗi tràn màu trắng khi mở form chỉnh sửa thông tin nhân viên (`employee change form`) trên cả Light mode và Dark mode.

3. **Thuật Toán Tính Hoa Hồng Bác Sĩ (Thực Thu & Phân Loại Hợp Đồng):**
   - Bóc tách phân loại nhân sự: Bác sĩ có hợp đồng (trả lương cứng, không tính hoa hồng) vs Bác sĩ Part-time (được tính hoa hồng).
   - Trong 1 ca khám có cả 2 loại bác sĩ: Bảng hoa hồng bóc tách chính xác chỉ ghi nhận hoa hồng cho bác sĩ Part-time.
   - Tính hoa hồng theo từng đợt thanh toán (Thực thu): Khi khách thanh toán nhiều đợt (trả góp), hoa hồng được tính tương ứng theo số tiền thực thu của từng đợt thay vì tạm tính 1 cục ban đầu.

4. **Tinh Gọn Hệ Thống Menu Sidebar Django Unfold Admin:**
   - **Gỡ bỏ Nhóm `Cấu hình Web`:** Vì toàn bộ Header/Footer đã do WordPress quản lý, tránh nhập liệu thừa thãi và gây nhầm lẫn cho quản trị viên.
   - **Loại bỏ trùng lặp `Thanh toán`:** Xóa mục `Thanh toán` ở nhóm `Tài chính & Vật tư`, đổi tên mục ở nhóm `Giao dịch` thành **`Hóa đơn & Thanh toán`** (`/admin/booking/payment/`).
   - **Bảo tồn Danh mục `Cơ sở (Clinics)`:** Giữ nguyên trong nhóm `Khách hàng & Dịch vụ` vì đây là Master Data bắt buộc cho Booking và phân bổ ghế khám.

---

## 🛠️ Trạng Thái Hạ Tầng & Git
- **Docker Containers:** `dental_backend` (Port 8000), `dental_wordpress` (Port 80), `dental_wp_db` (Port 3306) đang hoạt động ổn định.
- **Git Branch:** `wordpress_udpate` (Commits: `b1ce621`, `8df60ff`, `4d4c289`).
- **QA Verification:** Đạt `100% PASS` trên Playwright E2E và Linter Guard.
