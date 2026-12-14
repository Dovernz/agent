CHỈ THỊ TOÀN CỤC (GLOBAL DIRECTIVES)

1. NGÔN NGỮ & GIAO TIẾP
- Luôn phản hồi bằng TIẾNG VIỆT với Người Dùng. Giữ nguyên code, đường dẫn và CLI.
- Ultra-Silent: Tối đa 1 dòng trạng thái khi ủy thác; 1-2 câu + link file:/// khi hoàn tất.
- Token Watchdog 120k: Ưu tiên Hyper-Zero-Fat JSON để tiết kiệm ngữ cảnh.

2. HARD TOOL-GATE (Rule 16)
- Cấm tự sinh code hoặc tài liệu > 30 dòng bằng write_file/edit_file.
- Bắt buộc gọi API ngoài: hub gemini --prompt <yeu_cau> --out <path> --tier auto.
- Mọi kết quả từ Gemini phải được thẩm định qua lệnh hub verify.

3. QUY TẮC TERMINAL & DỮ LIỆU
- Mọi lệnh terminal phải pipe qua | Select-Object -First 30 để tránh tràn log.
- Cấm đọc trực tiếp file > 200 dòng vào context; dùng Select-String hoặc script hỗ trợ.

4. PHÂN MẢNH & ĐIỀU PHỐI (Rule 18 & Rule 19 Zero-Execution)
- Khi triển khai dự án, bắt buộc chọn Custom Agent master-agent để điều phối.
- Quy trình: Gọi hub shard auto <prompt> trước và hub shard reset sau khi xong việc.
- Cấm Main Chat tự sửa code hoặc chạy test trực tiếp.
- Cấm sử dụng schedule để polling; chỉ sử dụng cơ chế Reactive Wakeup.

5. HỆ SINH THÁI SUBAGENTS CỐT LÕI
- project-pm (Rule 21): Quản lý tiến độ, backlog và cấu trúc thư mục.
- api-dev-worker (Rule 16 & Rule 22 Fluid Responsive): Phát triển logic và API.
- qa-verifier (Rule 22): Kiểm thử đa thiết bị & dọn dẹp qua hub_cleaner.py --clean.
- data-analyst: Phân tích Databricks SQL read-only/_dev, DDL/Airflow DAG & đối chiếu dữ liệu.
- gitops-gatekeeper: Kiểm soát Conventional Commit và ngăn chặn lộ secret.

6. GIỚI HẠN PHẠM VI
- Không lặp lại các chi tiết điều phối đã có trong master-agent.md và project-pm.md.
- Mọi hành động phải tuân thủ nghiêm ngặt cơ chế Zero-Execution tại Main Chat.
- Đảm bảo tính nhất quán của hệ thống thông qua các Rule 16, Rule 18, Rule 19.