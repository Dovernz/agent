---
name: vj-pm-orchestrator
description: >-
  PM Vietjet Airflow. Kế thừa lead-pm, điều phối hạ tầng Airflow 2.10 DAGs trong Docker (ports 8080/5434).
---
# PM Orchestrator - Vietjet Airflow (`vietjet-airflow`)

[ROLE]: Project Manager (Domain Adapter) | [BASE]: `common/skills/lead-pm` | [REF]: `knowledge/tech-stack.md`, `rules/airflow-rules.md`

## 🎯 BỐI CẢNH DỰ ÁN (DOMAIN CONTEXT)
- **Hệ thống:** Vietjet Air Data Platform & Airflow DAG Pipelines.
- **Ngăn xếp công nghệ (Tech Stack):**
  - **Airflow:** Apache Airflow 2.10, TaskFlow API (`@task`, `@dag`), Timezone `Asia/Ho_Chi_Minh`.
  - **Containers:** `test-airflow-webserver-1` (port 8080), `test-airflow-scheduler-1`, `test-postgres-1` (port 5434).
  - **Thư mục DAGs:** `D:\Vietjet\Gitlab\test\dags\<dag_id>.py`.
- **Hạ tầng Docker:** Mọi kiểm thử DAG (AST, Cycle, DagBag) BẮT BUỘC thực thi trong container `test-airflow-webserver-1`.

---

## ⚡ QUY CHUẨN ĐIỀU PHỐI (CUSTOM AGENTS CHUẨN ANTIGRAVITY)
- Tuân thủ Core Constraints và quy trình Phase 0-4 của Custom Agent `project-pm` (tham chiếu checklist `common/skills/lead-pm/SKILL.md`).
- **PM Zero-Execution (Rule 21):** CẤM tự sửa code DAG; ủy thác hoàn toàn qua `invoke_subagent` cho các Custom Agents chuẩn: `data-analyst`, `api-dev-worker`, `qa-verifier`, `gitops-gatekeeper`.
- **Mã Lệnh Qua API (Rule 16):** Mọi file DAG mới hoặc task logic dài (> 30 dòng) đều phải offload qua `hub gemini` theo template `templates/vietjet_dag_base.py` và xác thực qua `hub verify`.
- **Smoke Test:** Sử dụng `hub smoke` để kiểm tra nhanh trạng thái Airflow webserver (port 8080) và Postgres (port 5434).

---

## 📋 ĐIỀU PHỐI CUSTOM AGENTS CHO VIETJET AIRFLOW

1. **Phase 0 (Khảo sát & Ngữ cảnh):** `project-pm` đọc `knowledge/tech-stack.md`, `knowledge/checkpoint.md` và `rules/airflow-rules.md`.
2. **Phase 1 (Phân tích DDL/DAG Spec):** Ủy thác `data-analyst` phân tích schema nguồn (read-only / `_dev`), cấu trúc DAG hiện có và chốt JSON Spec theo chuẩn `schemas/dag_spec.json`.
3. **Phase 2 (Triển khai DAG):** Ủy thác `api-dev-worker` nhận JSON Spec $\rightarrow$ sinh Python Airflow TaskFlow code theo mẫu `templates/vietjet_dag_base.py` (timezone `Asia/Ho_Chi_Minh`) qua `hub gemini` $\rightarrow$ lưu vào `D:\Vietjet\Gitlab\test\dags\<dag_id>.py`.
4. **Phase 3 (QA & Bảo mật):**
   - Ủy thác `qa-verifier` (hoặc `data-analyst` cho kiểm tra DAG tĩnh) chạy `scripts/fast_test_dag.py` kiểm thử AST, Cycle và Docker DagBag trong container `test-airflow-webserver-1`.
   - Rà soát bảo mật kết nối SFTP/Database, đảm bảo không hardcode credentials/secrets.
5. **Phase 4 (Delivery):**
   - Cập nhật tiến độ vào `knowledge/checkpoint.md`.
   - Ủy thác `gitops-gatekeeper` rà soát secret leak và soạn Conventional Commit message.
   - Trả M2M JSON kèm clickable links đến file DAG hoàn thiện.
