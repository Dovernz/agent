# TÀI LIỆU HƯỚNG DẪN THIẾT LẬP VÀ VẬN HÀNH HỆ THỐNG AGENT ĐA MÁY TÍNH (CROSS-MACHINE SETUP)

* **Đường dẫn tài liệu:** `D:\Thành\Agent\common\docs\cross-machine-setup.md`
* **Phiên bản:** 2.0.0
* **Ngày cập nhật:** 2026-03-30
* **Phạm vi áp dụng:** Toàn bộ máy tính tham gia vào mạng lưới Agent của hệ thống.

---

## 1. TỔNG QUAN PHÂN TẦNG HỆ THỐNG AGENT

Hệ thống Agent được thiết kế theo mô hình phân tầng hình tháp (3-Tier Multi-Agent Architecture) nhằm đảm bảo tính cô lập, khả năng mở rộng linh hoạt và tối ưu hóa việc phân bổ tài nguyên tính toán cũng như hạn ngạch API.

```
+-----------------------------------------------------------------------+
|                       TẦNG 1: GLOBAL AGENTS                           |
|    GEMINI.md (Global) | master-agent | gitops-gatekeeper | web-search |
+-----------------------------------------------------------------------+
                                   |
                     (Hub Shard Auto -> invoke_subagent)
                                   v
+-----------------------------------------------------------------------+
|                 TẦNG 2: PROJECT ORCHESTRATORS (PMs)                  |
|  lead-pm | dental-pm-orchestrator | vj-pm-orchestrator | pc-builder   |
|  vietjet-pm-orchestrator | vietjet-brd-architect | app-packager     |
|  translate-pm-orchestrator | supervisor-orchestrator                  |
+-----------------------------------------------------------------------+
                                   |
                    (PM Phân rã Task -> Điều phối)
                                   v
+-----------------------------------------------------------------------+
|              TẦNG 3: SQUAD SPECIALISTS / DOMAIN WORKERS               |
|  lead-ba | lead-architect | lead-backend | lead-frontend | lead-qa    |
|  lead-cyber-security | Domain Workers (Coder, Tester, Security...)    |
+-----------------------------------------------------------------------+
```

---

### Tầng 1: Global (Hạt Nhân Hệ Thống & 5 Custom Agents)
Tầng điều phối toàn cục, được đồng bộ 1 chiều vào Global Plugin `~/.gemini/config/plugins/agent-core/` (`plugin.json`, `hooks.json`, `rules/GEMINI.md`, `agents/*.md`) thông qua lệnh `hub sync`:

*   **`GEMINI.md` toàn cầu:** Nguồn gốc tại `rules/global-directives.md` (Rule 16 Hard Tool-Gate, Rule 18 Context Sharding, Rule 19 Zero-Execution).
*   **5 Custom Agents (`common/agents/`):**
    1. `master-agent` (Main Agent): Trung tâm chỉ huy, gọi `hub shard auto` và điều phối qua `invoke_subagent`.
    2. `project-pm` (Subagent): Quản lý tiến độ, backlog và cấu trúc dự án.
    3. `api-dev-worker` (Subagent): Thực thi mã nguồn 100% qua Gemini API Pool (`hub gemini --out`).
    4. `qa-verifier` (Subagent): Kiểm thử đa thiết bị (Rule 22) và dọn file rác (`hub_cleaner.py`).
    5. `gitops-gatekeeper` (Subagent): Bảo vệ Git, chặn secret, soạn Conventional Commit.
*   **Zero-Token Safety Hook (`hooks.json` + `hook_guard.py`):** Chạy cục bộ 0 token, chặn `git push --force`, `git reset --hard` và rò rỉ `.env`/API key.
*   **`web-search-interactive` (MCP Server):** Tự động chuẩn hóa đường dẫn trong `~/.gemini/config/mcp_config.json` khi chạy `hub setup` hoặc `hub sync`.

---

### Tầng 2: Project Orchestrators (Quản Lý Dự Án Chuyên Biệt)
Tầng các Quản lý dự án (PM/Orchestrators). Sau khi `master-agent` thực hiện `hub shard auto` để chọn cấu hình API tối ưu, nó sẽ kích hoạt các Agent Tầng 2 bằng hàm `invoke_subagent`. Tầng này bao gồm:

*   **`lead-pm`:** Quản lý dự án chung cho các bài toán phần mềm tiêu chuẩn.
*   **`dental-pm-orchestrator`:** Quản lý dự án chuyên biệt cho hệ thống nha khoa (Dental Suite).
*   **`vj-pm-orchestrator` / `vietjet-pm-orchestrator`:** Điều phối dự án cho hệ thống VietJet.
*   **`vietjet-brd-architect`:** KTS chuyên trách phân tích và kiến trúc tài liệu yêu cầu nghiệp vụ (BRD) của VietJet.
*   **`pc-builder`:** Chuyên gia cấu hình, tối ưu phần cứng và hạ tầng máy tính.
*   **`translate-pm-orchestrator`:** Điều phối quy trình dịch thuật đa ngôn ngữ và bản địa hóa.
*   **`supervisor-orchestrator`:** Giám sát chất lượng tiến độ, phát hiện bế tắc (deadlock) và tối ưu quy trình giữa các Agent.
*   **`app-packager`:** Quản lý quy trình đóng gói ứng dụng (Docker, Binary, Installer, Cross-platform build).

---

### Tầng 3: Squad Specialists / Workers (Chuyên Gia Kỹ Thuật & Công Nhân Thực Thi)
Tầng thực thi chi tiết. Các PM Orchestrator ở Tầng 2 sẽ phân rã công việc thành các sub-tasks chuyên biệt và giao cho các Squad Lead cùng Domain Workers thuộc Tầng 3 thực hiện:

*   **`lead-ba`:** Phân tích nghiệp vụ, viết User Story, Use Case, BRD chi tiết.
*   **`lead-architect`:** Thiết kế kiến trúc phần mềm, cơ sở dữ liệu, API spec và System Design.
*   **`lead-backend`:** Lập trình xử lý logic phía server, API, CSDL, Caching.
*   **`lead-frontend`:** Phát triển giao diện người dùng (UI/UX), State Management, Client Performance.
*   **`lead-qa`:** Viết Test Plan, Automation Test, Integration Test và kiểm thử hiệu năng.
*   **`lead-cyber-security`:** Kiểm tra lỗ hổng bảo mật (DAST/SAST), Audit Code, Đảm bảo tiêu chuẩn ISO/OWASP.
*   **`Domain Workers`:** Các worker thực thi tác vụ nhỏ lẻ (Viết script, format code, gen mock data...).

---

## 2. QUY TRÌNH THIẾT LẬP HỆ THỐNG TRÊN MÁY MỚI (STEP-BY-STEP)

Để khởi chạy hệ thống trên một máy tính mới trong mạng lưới, hãy thực hiện chính xác theo các bước dưới đây:

### Bước 1: Chuẩn Bị Môi Trường & Clone Repository

1. Cài đặt các công cụ bắt buộc trên máy host:
   * **Git** (Phiên bản 2.38+)
   * **Python** (Phiên bản 3.10 trở lên, đã add vào PATH)
   * **Docker Desktop** (Đã bật WSL2 backend đối với Windows)

2. Mở Terminal (PowerShell hoặc Command Prompt với quyền Administrator) và thực hiện clone dự án vào đúng thư mục làm việc:

```bash
mkdir -p D:\Thành
cd D:\Thành
git clone <URL_REPOSITORY_CỦA_BẠN> Agent
cd D:\Thành\Agent
```

---

### Bước 2: Cấu Hình 7 API Key Gemini Trong File `.env`

Hệ thống sử dụng cơ chế **Hub Shards Rotation** với 7 API Key Gemini riêng biệt để tối ưu hóa hạn ngạch (Rate Limit/Quota), tránh bế tắc và tăng tốc độ xử lý song song.

1. Tạo file `.env` tại thư mục gốc `D:\Thành\Agent\.env` bằng cách copy từ file mẫu:

```bash
cp .env.example .env
```

2. Cấu hình đủ 7 Gemini API Keys vào file `.env`:

```env
# ==========================================
# GEMINI API KEYS CONFIGURATION (7 SHARDS)
# ==========================================
GEMINI_API_KEY_1=AIzaSy...Key_Shard_1
GEMINI_API_KEY_2=AIzaSy...Key_Shard_2
GEMINI_API_KEY_3=AIzaSy...Key_Shard_3
GEMINI_API_KEY_4=AIzaSy...Key_Shard_4
GEMINI_API_KEY_5=AIzaSy...Key_Shard_5
GEMINI_API_KEY_6=AIzaSy...Key_Shard_6
GEMINI_API_KEY_7=AIzaSy...Key_Shard_7

# CONFIGURATION SETTINGS
CURRENT_SHARD_MODE=auto
HUB_ENVIRONMENT=production
LOG_LEVEL=INFO
```

---

### Bước 3: Chạy Script Khởi Tạo 1-Click (`hub setup`)

Hệ thống hỗ trợ công cụ cài đặt tự động 1-click. Tùy chọn chạy bằng lệnh CLI alias hoặc gọi trực tiếp script Python:

**Cách 1: Chạy trực tiếp qua Python script**
```bash
python common/scripts/setup_machine.py
```

**Cách 2: Chạy thông qua công cụ CLI `hub` (nếu đã tạo alias)**
```bash
hub setup
```

*Script khởi tạo (`hub setup` / `hub sync`) sẽ tự động:*
* Đồng bộ `rules/global-directives.md` -> `agent-core/rules/GEMINI.md`, 5 Custom Agents (`common/agents/*.md`), `plugin.json`, `hooks.json` & `hook_guard.py`.
* Chuẩn hóa đường dẫn MCP Server `web-search-interactive` trong `~/.gemini/config/mcp_config.json` theo Python & `AGENT_HUB` hiện tại.
* Reset context shard về `core` (`entries: []`, 0 skills trùng lặp) và copy CLI `hub.bat`/`hub.ps1`.
* Kiểm tra đủ 7 keys `GEMINI_API_KEY_1..7` trong `.env` và chạy `hub doctor`.

> Khi cập nhật rules, custom agents hoặc hooks trên máy đang dùng, chỉ cần chạy `hub sync` để đồng bộ tức thì sang `agent-core`.

---

### Bước 4: Kiểm Tra Và Xác Nhận Hệ Thống

Sau khi cài đặt thành công, thực hiện kiểm tra sức khỏe và hạn ngạch hệ thống qua 2 lệnh bắt buộc:

1. **Kiểm tra sức khỏe tổng thể hệ thống:**
   ```bash
   hub doctor
   ```
   *Kết quả mong đợi:* Tất cả các mục Python Environment, Docker Engine, Directory Structures, 7 API Keys Status đều hiển thị trạng thái `[PASS]` hoặc `[OK]`.

2. **Kiểm tra hạn ngạch và trạng thái 7 API Key Gemini:**
   ```bash
   hub usage
   ```
   *Kết quả mong đợi:* Hiển thị bảng phân bổ quota, latency và trạng thái sẵn sàng của cả 7 Key Shard (Active/Standby).

---

## 3. MA TRẬN PHÂN LOẠI KỸ NĂNG & VAI TRÒ (SKILL MATRIX)

| Tầng (Tier) | Agent / Role | Kỹ Năng Core (Core Skills) | Nhiệm Vụ Chính (Key Responsibilities) | Trực Thuộc / Phụ Trụ (Inputs/Outputs) |
| :--- | :--- | :--- | :--- | :--- |
| **Tầng 1** | `master-agent` | Intent Analysis, Router Architecture, Token Sharding, Context Balancing | Tiếp nhận YC người dùng, gọi `hub shard auto`, kích hoạt Sub-agent Tầng 2 bằng `invoke_subagent`. | Input: User Request<br>Output: Route to Tier 2 |
| **Tầng 1** | `gitops-gatekeeper` | Git Flow, Security Scanning, CI/CD, Code Linting, Pre-commit validation | Kiểm soát an toàn codebase, duyệt pull request, ngăn ngừa lọt API Key/Secret. | Input: Code Commit/PR<br>Output: Approve/Reject Git Ops |
| **Tầng 1** | `web-search-interactive` | Web Scraping, Real-time Search, Information Extraction, Filtering | Thu thập tin tức, tài liệu công nghệ, dữ liệu bên ngoài phục vụ context cho hệ thống. | Input: Search Query<br>Output: Structured Web Knowledge |
| **Tầng 2** | `lead-pm` | Project Management, Task Breakdown, Resource Allocation | Điều phối chung các dự án phần mềm tổng hợp, theo dõi tiến độ công việc. | Input: Master Agent Task<br>Output: Sub-tasks to Tier 3 |
| **Tầng 2** | `dental-pm-orchestrator` | Domain-driven Design (Dental), HIPAA/Medical Compliance, Workflow Mgmt | Quản lý và điều phối toàn bộ hệ thống phần mềm quản lý phòng khám nha khoa. | Input: Dental Requirements<br>Output: Squad Specs for Dental |
| **Tầng 2** | `vj-pm-orchestrator` / `vietjet-pm-orchestrator` | Airline Domain Knowledge, High-load Architecture, System Integration | Điều phối các dự án dịch vụ, vé máy bay và tích hợp nghiệp vụ VietJet. | Input: VietJet System Specs<br>Output: Directives for VJ Squad |
| **Tầng 2** | `vietjet-brd-architect` | Business Requirement Decomposition, Architecture Blueprint | Phân tích chi tiết yêu cầu nghiệp vụ ngành hàng không, lập bản vẽ kiến trúc BRD. | Input: Raw Business Request<br>Output: Detailed BRD Specs |
| **Tầng 2** | `pc-builder` | Hardware Optimization, Compatibility Matrix, Performance Tuning | Tư vấn, tính toán cấu hình máy tính, thiết kế phần cứng và hạ tầng tối ưu. | Input: Hardware Specs Request<br>Output: PC Build Blueprint |
| **Tầng 2** | `translate-pm-orchestrator` | Localization (i18n), Translation Pipeline, NLP Context Alignment | Quản lý quy trình dịch thuật đa ngôn ngữ cho tài liệu và phần mềm. | Input: Source Content<br>Output: Localized Products |
| **Tầng 2** | `supervisor-orchestrator` | Deadlock Detection, Quality Gate Auditing, Performance Monitor | Giám sát chất lượng đầu ra của các PM, phát hiện xung đột giữa các agent. | Input: System Execution Logs<br>Output: Audit Report & Fix Alert |
| **Tầng 2** | `app-packager` | Docker Engine, Electron/PyInstaller, Cross-platform Packaging | Đóng gói sản phẩm thành các gói cài đặt (Installer, Image, Executable). | Input: Compiled Source Code<br>Output: Release Packages |
| **Tầng 3** | `lead-ba` | User Story, Wireframing, ERD/DFD, Business Process Modeling | Viết tài liệu nghiệp vụ chi tiết, quy trình vận hành cho Coder thực thi. | Input: PM Directives<br>Output: User Stories & Specs |
| **Tầng 3** | `lead-architect` | Microservices, RESTful/gRPC, Database Schema Design, Patterns | Thiết kế tổng thể cấu trúc mã nguồn, bản vẽ kiến trúc phần mềm và API specs. | Input: BRD / BA Specs<br>Output: System Architecture |
| **Tầng 3** | `lead-backend` | Python, Node.js, Go, Database Management, API Development | Viết mã nguồn Backend, xử lý dữ liệu, tối ưu hóa truy vấn CSDL. | Input: Architecture Specs<br>Output: Backend APIs & Services |
| **Tầng 3** | `lead-frontend` | React, Vue, State Management, UI/UX Implementation, Web Performance | Xây dựng giao diện ứng dụng, tích hợp API, tối ưu trải nghiệm người dùng. | Input: UI Designs & APIs<br>Output: Web/Mobile Application UI |
| **Tầng 3** | `lead-qa` | Unit Test, Integration Test, Selenium/Playwright, Load Testing | Kiểm thử chất lượng phần mềm, đảm bảo không có lỗi trước khi phát hành. | Input: Feature Source Code<br>Output: Test Reports & Bug Tickets |
| **Tầng 3** | `lead-cyber-security` | OWASP Top 10, Penetration Testing, Code Audit, Encryption | Kiểm tra bảo mật mã nguồn, rà soát lỗ hổng, đảm bảo tuân thủ an toàn thông tin. | Input: Codebase & Infra<br>Output: Security Audit Report |
| **Tầng 3** | `Domain Workers` | Scripting, Code Formatting, Data Parsing, Task Execution | Thực hiện các tác vụ đơn lẻ theo chỉ đạo trực tiếp của Squad Leads. | Input: Execution Task<br>Output: Code Snippet / Script File |

---

## 4. XỬ LÝ SỰ CỐ THƯỜNG GẶP (TROUBLESHOOTING)

*   **Lỗi API Key Exhausted Rate Limit (429):**
    *   *Nguyên nhân:* 1 trong các Key bị hết hạn ngạch ngày/phút.
    *   *Khắc phục:* Hệ thống tự động chuyển Shard qua lệnh `hub shard auto`. Để kiểm tra thủ công, chạy `hub usage` để kiểm tra trạng thái từng Key.
*   **Lỗi `invoke_subagent` không tìm thấy Sub-agent Tầng 2/Tầng 3:**
    *   *Nguyên nhân:* Đường dẫn thư mục hoặc file cấu hình Agent bị thiếu khi clone.
    *   *Khắc phục:* Chạy lại `hub setup` hoặc `python common/scripts/setup_machine.py` để bổ sung và định tuyến lại Registry.