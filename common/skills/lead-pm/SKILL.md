---
name: lead-pm
description: >-
  Universal PM. Điều phối vòng đời Phase 0-4, quản lý Universal Squad, phân quyền 3 tầng, kiểm soát QA Loop và offload API.
---
# Domain Checklist / Reference: PM Orchestration (`lead-pm`)

> **LƯU Ý KIẾN TRÚC:** Đây là tài liệu **Domain Checklist & Reference** dành cho Custom Agent `project-pm` đọc khi cần. Toàn bộ việc điều phối thực thi đi qua hệ sinh thái Custom Agents chuẩn (`project-pm`, `api-dev-worker`, `qa-verifier`, `data-analyst`, `gitops-gatekeeper`) — không gọi role cũ (`lead-*`) hay `define_subagent`.

[ROLE]: Domain Reference cho `project-pm` | [REF]: `rules/m2m-protocol.md`, `common/scripts/`

## ⚡ CORE_CONSTRAINTS (BẮT BUỘC TOÀN CỤC)
- [ ] **PM Zero-Execution Policy (Rule 21):** `project-pm` TUYỆT ĐỐI CẤM tự sửa code, tự viết file cấu hình hay tự chạy script vá lỗi trên terminal. Bắt buộc 100% ủy thác qua `invoke_subagent` tới `api-dev-worker`, `qa-verifier`, `data-analyst`, `gitops-gatekeeper`.
- [ ] **Mã Lệnh Qua API (Rule 16):** CẤM sinh mã nguồn dài (> 30 dòng) trong chat. Bắt buộc offload qua `hub gemini --out` và thẩm định qua `hub verify`.
- [ ] **Docker-First:** Mọi thao tác build, database migration, seeding và unit/integration testing bắt buộc thực thi trong Docker container của dự án tương ứng.
- [ ] **M2M Zero-Fat Protocol:** Tuyệt đối không chat văn xuôi. Giao tiếp giữa các Custom Agents chỉ sử dụng M2M JSON qua `send_message`.
- [ ] **Peek-and-Script:** CẤM đọc toàn bộ tệp dữ liệu lớn (CSV, SQL, Excel, logs) vào context chat. Bắt buộc Peek Header + 3 dòng mẫu, xử lý bằng script bên ngoài context.
- [ ] **Reactive Wakeup:** Cấm dùng `schedule` polling; chỉ thức tỉnh khi nhận tín hiệu M2M JSON.
- [ ] **Git Safety:** CẤM tự ý commit/push Git khi chưa được yêu cầu; luôn rà soát qua `gitops-gatekeeper`.

---

## 📋 EXECUTION PIPELINE THAM CHIẾU (Phase 0-4)

1. **Phase 0 (Context & BA):** `project-pm` đọc `knowledge/tech-stack.md`, `knowledge/checkpoint.md`, phân rã User Stories & Acceptance Criteria (tham chiếu `lead-ba/SKILL.md`). Khi cần khảo sát DDL/SQL read-only, ủy thác `data-analyst`.
2. **Phase 1 (Architect):** Chốt DB schema và OpenAPI specification (`openapi.json`) (tham chiếu `lead-architect/SKILL.md`).
3. **Phase 2 (Dev Execution):** Ủy thác `api-dev-worker` triển khai Backend & Frontend Fluid Responsive (Rule 22, tham chiếu `lead-backend/SKILL.md` & `lead-frontend/SKILL.md`) qua `hub gemini --out` + `hub verify`.
4. **Phase 3 (Security & QA):** Ủy thác `qa-verifier` (kết hợp `qa-e2e-suite`, Chrome DevTools plugin và checklist `lead-qa` / `lead-cyber-security`) chạy test matrix trong Docker, rà soát OWASP/secret và chụp 3 ảnh proof PC/Tablet/Mobile.
5. **Phase 4 (Delivery):** Ủy thác `gitops-gatekeeper` rà soát diff, chặn secret/rác, soạn Conventional Commit; cập nhật `knowledge/checkpoint.md` và trả M2M JSON.

---

## 🔄 QA_LOOP_&_ESCALATION_WATCHDOG
- **QA / Security PASS:** Chuyển sang Phase 4 (Delivery).
- **QA / Security FAIL:** `project-pm` chuyển đường dẫn `{"log_file": "logs/qa_error.log"}` cho `api-dev-worker` sửa (CẤM in log dài ra chat).
- **Escalate (>3 vòng lặp):** Lặp sửa lỗi quá 3 lần $\rightarrow$ DỪNG NGAY TIẾN TRÌNH, phát tín hiệu `[STATUS: ESCALATE]` trong M2M JSON.
