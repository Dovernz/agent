---
name: databricks-sql-runner
description: Chay va doi chieu SQL query tren Databricks SQL Warehouse qua Docker container (an toan, doc moi catalog, chi ghi tren dev va cac catalog/schema hau to _dev).
---

# Databricks SQL Runner Skill

## 1. Thông tin môi trường
- **Thư mục chạy lệnh (Working Directory):** `D:\Vietjet\Gitlab\databrick_query`
- **Cluster mặc định:** SQL Warehouse (kết nối thông qua cấu hình trong file `.env`)
- **Quy tắc bảo mật thông tin:** Tuyệt đối không đọc, không in ra màn hình hoặc tiết lộ nội dung bên trong file `.env`.

---

## 2. Các lệnh thực thi qua Docker
*Lưu ý: Không cài đặt thư viện trực tiếp trên máy host, tất cả thực thi bên trong Docker container.*

- **Cơ chế hoạt động:** Container `databricks-sql` được giữ sống giữa các lệnh truy vấn để tránh khởi động lại liên tục, và tự động tắt sau 10 phút không hoạt động (`IDLE_TIMEOUT_SECONDS=600`).

- **Chạy file SQL:**
  ```bash
  python run_docker.py python run_query.py queries/<file>.sql --limit 50
  ```

- **Chạy lệnh SQL trực tiếp (Inline SQL):**
  ```bash
  python run_docker.py python run_query.py --sql "SELECT * FROM catalog.schema.table LIMIT 10"
  ```

- **Chạy kiểm thử (Pytest):**
  ```bash
  python run_docker.py pytest -v
  ```

---

## 3. Quy tắc bảo vệ dữ liệu
- **Cấu hình ghi:** `DATABRICKS_WRITE_CATALOG=dev` (hỗ trợ mặc định catalog `dev`, mọi catalog có hậu tố `_dev` như `gold_dev`, `silver_dev`, `bronze_dev`, và mọi schema có hậu tố `_dev` như `<catalog>.<schema>_dev`).
- **Quyền đọc:** Cho phép thực hiện câu lệnh `SELECT` và đọc dữ liệu từ **mọi catalog** (kể cả khi `CREATE VIEW` / `CREATE FUNCTION` / `INSERT` / `MERGE` trên đối tượng đích `_dev` có đọc dữ liệu từ bảng production như `silver.*`, `gold.*`).
- **Quyền ghi/thay đổi:** Chặn tuyệt đối tất cả các câu lệnh ghi dữ liệu và thay đổi cấu trúc (`CREATE`, `ALTER`, `DROP`, `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `TRUNCATE`, `COPY`, `REPLACE`) nhắm tới các catalog/schema production không có `_dev` (ví dụ: `gold.com.*`, `silver.analytics.*`, `bronze.*`, `prod.*`). Chỉ cho phép ghi vào catalog `dev`, catalog kết thúc bằng `_dev`, schema kết thúc bằng `_dev`, hoặc `TEMP`/`TEMPORARY` objects.

---

## 4. Quy trình đối chiếu Metric View / Query cho User
1. **Lưu file truy vấn:** Lưu trữ các file SQL cần kiểm tra hoặc đối chiếu vào thư mục `queries/`.
2. **Thực thi qua Docker:** Chạy câu lệnh thông qua Docker container theo cú pháp tiêu chuẩn đã định nghĩa ở mục 2.
3. **Phân tích kết quả:** Tổng hợp số dòng chênh lệch, so sánh kết quả đầu ra và xác định rõ nguyên nhân gốc rễ (root cause) nếu có sai lệch so với kỳ vọng của user.