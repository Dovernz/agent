#!/usr/bin/env python3
"""
hub_doctor.py
Unified Health Check, Diagnostic & Pre-flight Inspection Engine
Checks Agent Hub git sync, skills integrity, Docker daemon, container health,
port bindings, active token budget health, global rules sync, and custom agents/plugins in one unified pass.
"""

import os
import re
import sys
import json
import glob
import socket
import argparse
import subprocess
from pathlib import Path

# Ensure UTF-8 standard IO for Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def check_socket_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        result = s.connect_ex(('127.0.0.1', port))
        return result == 0

def check_git_hub(agent_hub_dir):
    res = {"status": "OK", "details": []}
    try:
        branch = subprocess.run(
            ["git", "-C", agent_hub_dir, "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=3
        ).stdout.strip()
        
        diff = subprocess.run(
            ["git", "-C", agent_hub_dir, "status", "--porcelain"],
            capture_output=True, text=True, timeout=3
        ).stdout.strip()
        
        if diff:
            res["status"] = "WARN"
            res["details"].append(f"Hub có thay đổi chưa commit (Branch `{branch}`)")
        else:
            res["details"].append(f"Đồng bộ sạch sẽ trên nhánh `{branch}`")
    except Exception as e:
        res["status"] = "ERROR"
        res["details"].append(f"Lỗi kiểm tra Git: {e}")
    return res

def check_skills_integrity(agent_hub_dir):
    res = {"status": "OK", "skills_count": 0, "projects_count": 0, "errors": []}
    repo_skills_json = os.path.join(agent_hub_dir, "skills.json")
    global_skills_json = str(Path.home() / ".gemini" / "config" / "skills.json")
    skills_json_path = global_skills_json if os.path.exists(global_skills_json) else repo_skills_json
    if not os.path.exists(repo_skills_json):
        res["status"] = "ERROR"
        res["errors"].append("Không tìm thấy skills.json ở repo gốc")
        return res
        
    try:
        with open(skills_json_path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
        for entry in cfg.get("entries", []):
            rel_p = entry.get("path")
            abs_p = os.path.normpath(rel_p) if os.path.isabs(rel_p) else os.path.normpath(os.path.join(agent_hub_dir, rel_p))
            if not os.path.exists(abs_p):
                res["status"] = "ERROR"
                res["errors"].append(f"Đường dẫn skill không tồn tại: {rel_p}")
                continue
            sf = glob.glob(os.path.join(abs_p, "*", "SKILL.md")) + glob.glob(os.path.join(abs_p, "SKILL.md"))
            res["skills_count"] += len(sf)
            
        p_dir = os.path.join(agent_hub_dir, "projects")
        p_names = [p for p in os.listdir(p_dir) if os.path.isdir(os.path.join(p_dir, p))]
        res["projects_count"] = len(p_names)
    except Exception as e:
        res["status"] = "ERROR"
        res["errors"].append(f"Lỗi kiểm tra kỹ năng: {e}")
    return res

def check_docker(require_docker=False):
    res = {"status": "OK", "running_containers": [], "details": "Docker Daemon hoạt động bình thường"}
    try:
        v = subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"], capture_output=True, text=True, timeout=5)
        if v.returncode != 0:
            res["status"] = "ERROR" if require_docker else "WARN"
            res["details"] = "Docker daemon không chạy hoặc không thể kết nối."
            return res
            
        ps = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}|{{.Image}}|{{.Status}}|{{.Ports}}"],
            capture_output=True, text=True, timeout=5
        )
        for line in ps.stdout.splitlines():
            if line.strip():
                parts = line.split("|")
                res["running_containers"].append({
                    "name": parts[0],
                    "image": parts[1] if len(parts) > 1 else "",
                    "status": parts[2] if len(parts) > 2 else "",
                    "ports": parts[3] if len(parts) > 3 else ""
                })
    except Exception as e:
        res["status"] = "ERROR" if require_docker else "WARN"
        res["details"] = f"Lỗi gọi docker: {e}"
    return res

def check_ports():
    ports_to_check = [80, 8000, 3000, 5432, 3306, 8080]
    active_ports = {}
    for p in ports_to_check:
        active_ports[p] = check_socket_port(p)
    return active_ports

def check_token_budget():
    res = {"status": "OK", "tokens": 0, "advice": None}
    try:
        base_dir = Path.home() / ".gemini" / "antigravity" / "brain"
        t_files = list(base_dir.glob("*/.system_generated/logs/transcript.jsonl"))
        if not t_files:
            return res
        latest_transcript = max(t_files, key=lambda f: f.stat().st_mtime)
        
        total_tokens = 0
        with open(latest_transcript, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                if not line.strip(): continue
                try:
                    obj = json.loads(line)
                    content = str(obj.get("content", ""))
                    thinking = str(obj.get("thinking", ""))
                    total_tokens += int(len(content) / 3.8) + int(len(thinking) / 3.8)
                except Exception:
                    pass
        res["tokens"] = total_tokens
        if total_tokens > 120000:
            res["status"] = "WARN"
            res["advice"] = "Ngân sách token vượt 120,000! Khuyến nghị gõ `/compact` để nén ngữ cảnh."
        elif total_tokens > 90000:
            res["status"] = "INFO"
            res["advice"] = "Ngân sách token ở mức cao (>90k). Cân nhắc dùng `/compact` khi phiên kéo dài."
    except Exception:
        pass
    return res

def parse_frontmatter(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        return None, f"Không thể đọc tệp: {e}"

    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "Thiếu YAML frontmatter (không bắt đầu bằng ---)"
    
    end_idx = -1
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx == -1:
        return None, "Thiếu thẻ đóng `---` cho YAML frontmatter"

    fm_lines = lines[1:end_idx]
    
    data = {}
    current_key = None
    
    for line in fm_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        
        if line.startswith("  - ") or line.startswith("\t- ") or (stripped.startswith("- ") and current_key):
            item = stripped.lstrip("- ").strip().strip("\"'")
            if current_key:
                if not isinstance(data.get(current_key), list):
                    data[current_key] = []
                data[current_key].append(item)
            continue
            
        if ":" in stripped:
            parts = stripped.split(":", 1)
            key = parts[0].strip()
            val = parts[1].strip()
            current_key = key
            
            if not val:
                data[key] = []
            else:
                if val.startswith("[") and val.endswith("]"):
                    items = [i.strip().strip("\"'") for i in val[1:-1].split(",") if i.strip()]
                    data[key] = items
                else:
                    val_clean = val.strip("\"'")
                    if val_clean.lower() == "true":
                        data[key] = True
                    elif val_clean.lower() == "false":
                        data[key] = False
                    else:
                        data[key] = val_clean
                        
    return data, None

def check_custom_agents_and_plugin(agent_hub_dir):
    res = {"status": "OK", "errors": [], "details": []}
    
    agent_files = [
        "master-agent.md",
        "project-pm.md",
        "api-dev-worker.md",
        "qa-verifier.md",
        "data-analyst.md",
        "gitops-gatekeeper.md"
    ]
    
    common_agents_dir = os.path.join(agent_hub_dir, "common", "agents")
    synced_agents_dir = Path.home() / ".gemini" / "config" / "plugins" / "agent-core" / "agents"
    
    # 1. Check existence in both common/agents/ and ~/.gemini/config/plugins/agent-core/agents/
    for af in agent_files:
        c_path = os.path.join(common_agents_dir, af)
        s_path = synced_agents_dir / af
        
        if not os.path.exists(c_path):
            res["status"] = "ERROR"
            res["errors"].append(f"Agent thiếu trong common/agents/: {af}")
        if not s_path.exists():
            res["status"] = "ERROR"
            res["errors"].append(f"Agent thiếu trong plugin đồng bộ (~/.gemini/.../agent-core/agents/): {af}")
            
    # 2. Validate YAML frontmatter in common/agents/
    for af in agent_files:
        c_path = os.path.join(common_agents_dir, af)
        if not os.path.exists(c_path):
            continue
            
        data, err = parse_frontmatter(c_path)
        if err:
            res["status"] = "ERROR"
            res["errors"].append(f"Lỗi frontmatter tệp {af}: {err}")
            continue
            
        if not data.get("name"):
            res["status"] = "ERROR"
            res["errors"].append(f"Agent {af} thiếu thuộc tính 'name' trong frontmatter")
            
        if not data.get("description"):
            res["status"] = "ERROR"
            res["errors"].append(f"Agent {af} thiếu thuộc tính 'description' trong frontmatter")
            
        is_subagent = data.get("subagent")
        if is_subagent is True or str(is_subagent).lower() == "true":
            tools = data.get("tools", [])
            if isinstance(tools, str):
                tools_list = [t.strip() for t in tools.split(",")]
            elif isinstance(tools, list):
                tools_list = [str(t).strip() for t in tools]
            else:
                tools_list = []
                
            if "send_message" not in tools_list:
                res["status"] = "ERROR"
                res["errors"].append(f"Agent {af} có subagent: true nhưng thiếu 'send_message' trong tools")

    # 3. Check JSON plugin & hooks files
    json_files = [
        ("common/plugin/plugin.json", os.path.join(agent_hub_dir, "common", "plugin", "plugin.json")),
        ("common/plugin/hooks.json", os.path.join(agent_hub_dir, "common", "plugin", "hooks.json")),
        ("agent-core/plugin.json", Path.home() / ".gemini" / "config" / "plugins" / "agent-core" / "plugin.json"),
        ("agent-core/hooks.json", Path.home() / ".gemini" / "config" / "plugins" / "agent-core" / "hooks.json")
    ]

    for label, path in json_files:
        p = Path(path)
        if not p.exists():
            res["status"] = "ERROR"
            res["errors"].append(f"Không tìm thấy tệp JSON: {label} ({p})")
        else:
            try:
                with open(p, "r", encoding="utf-8") as f:
                    json.load(f)
            except Exception as e:
                res["status"] = "ERROR"
                res["errors"].append(f"Lỗi cú pháp JSON trong {label}: {e}")

    # 4. Check hook scripts in common/scripts/ and agent-core/scripts/
    for hs in ("hook_guard.py", "hook_post_pycompile.py", "hook_token_watchdog.py"):
        src_hs = os.path.join(agent_hub_dir, "common", "scripts", hs)
        dst_hs = Path.home() / ".gemini" / "config" / "plugins" / "agent-core" / "scripts" / hs
        if not os.path.exists(src_hs):
            res["status"] = "ERROR"
            res["errors"].append(f"Thiếu hook script trong common/scripts/: {hs}")
        if not dst_hs.exists():
            res["status"] = "ERROR"
            res["errors"].append(f"Thiếu hook script đồng bộ trong agent-core/scripts/: {hs}")

    # 5. Check Legacy Role Drift in projects/*/skills/
    legacy_pattern = re.compile(
        r'\b(lead-devops|lead-ba|lead-architect|lead-backend|lead-frontend|lead-qa|lead-cyber-security|define_subagent)\b'
    )
    for psf in Path(agent_hub_dir).glob("projects/*/skills/*/SKILL.md"):
        try:
            pcontent = psf.read_text(encoding="utf-8", errors="ignore")
            found_legacy = sorted(set(legacy_pattern.findall(pcontent)))
            if found_legacy:
                res["status"] = "ERROR"
                res["errors"].append(f"Lệch pha role cũ trong {psf.relative_to(agent_hub_dir)}: {found_legacy}")
        except Exception as e:
            res["status"] = "ERROR"
            res["errors"].append(f"Không thể đọc {psf}: {e}")

    if res["status"] == "OK":
        res["details"].append("Tất cả 6 custom agents, plugin JSONs, 3 lifecycle hooks & chống lệch pha role cũ đều hợp lệ 100%.")

    return res

def main():
    parser = argparse.ArgumentParser(description="Unified Hub Doctor for Antigravity Agent Hub")
    parser.add_argument(
        "--require-docker",
        action="store_true",
        default=False,
        help="Báo FAIL (exit 1) nếu Docker daemon đang tắt (mặc định chỉ cảnh báo WARN).",
    )
    args = parser.parse_args()
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    print("=" * 65)
    print("🩺 BÁC SĨ TOÀN DIỆN AGENT HUB (UNIFIED HUB DOCTOR)")
    print("=" * 65)
    
    # 1. Hub Git
    git_res = check_git_hub(root_dir)
    git_badge = "[✓] OK" if git_res["status"] == "OK" else f"[{git_res['status']}]"
    print(f"\n1. Hệ Thống Agent Hub (Git): {git_badge}")
    for d in git_res["details"]:
        print(f"   * {d}")
        
    # 2. Skills Integrity
    skills_res = check_skills_integrity(root_dir)
    skill_badge = "[✓] OK" if skills_res["status"] == "OK" else "[ERROR]"
    print(f"\n2. Kỹ Năng & Phân Cấp Dự Án: {skill_badge}")
    print(f"   * Tổng số kỹ năng đã đăng ký: {skills_res['skills_count']} skills")
    print(f"   * Tổng số nhóm dự án: {skills_res['projects_count']} projects")
    for err in skills_res.get("errors", []):
        print(f"   [-] {err}")
        
    # 3. Docker Health
    doc_res = check_docker(require_docker=args.require_docker)
    if doc_res["status"] == "OK":
        doc_badge = "[✓] OK"
    elif doc_res["status"] == "WARN":
        doc_badge = "[WARN]"
    else:
        doc_badge = "[ERROR]"
    print(f"\n3. Môi Trường Docker Container: {doc_badge}")
    print(f"   * Trạng thái daemon: {doc_res['details']}")
    print(f"   * Số container đang chạy: {len(doc_res['running_containers'])}")
    for c in doc_res["running_containers"]:
        ports_summary = f"({c['ports']})" if c['ports'] else ""
        print(f"     - `{c['name']}`: {c['status']} {ports_summary}")
        
    # 4. Port Bindings
    ports_map = check_ports()
    print(f"\n4. Cổng Dịch Vụ Mạng (Local Ports):")
    for port, active in ports_map.items():
        state = "🟢 Đang mở / Đã bind" if active else "⚪ Sẵn sàng / Rảnh"
        print(f"   * Cổng {port:<5}: {state}")
        
    # 5. Token Budget
    tok_res = check_token_budget()
    tok_badge = "[✓] OK" if tok_res["status"] == "OK" else f"[{tok_res['status']}]"
    print(f"\n5. Giám Sát Ngân Sách Token: {tok_badge}")
    print(f"   * Lượng token phiên hiện tại: ~{tok_res['tokens']:,} tokens")
    if tok_res.get("advice"):
        print(f"   * 💡 Gợi ý: {tok_res['advice']}")

    # 6. Global Rules Synchronization Check
    print(f"\n6. Đồng Bộ Quy Tắc Toàn Cầu (Global Plugin Rules):")
    try:
        from sync_rules import AGENT_HUB, SOURCE_GEMINI, GLOBAL_PLUGIN_RULES
        dest_gemini = GLOBAL_PLUGIN_RULES / "GEMINI.md"

        if (AGENT_HUB / "GEMINI.md").exists() or (AGENT_HUB / "AGENTS.md").exists():
            print(f"   * [WARN] Phát hiện GEMINI.md/AGENTS.md ở root {AGENT_HUB} -> nguy cơ đọc 2 lần (double-load)!")

        plugins_json_path = Path.home() / ".gemini" / "config" / "plugins.json"
        if plugins_json_path.exists():
            try:
                pdata = json.loads(plugins_json_path.read_text(encoding="utf-8"))
                if isinstance(pdata, dict) and "plugins" in pdata:
                    print(f"   * [WARN] {plugins_json_path} chứa key 'plugins' sai schema!")
            except Exception:
                pass

        synced = True
        if not SOURCE_GEMINI.exists() or not dest_gemini.exists():
            synced = False
        else:
            src_stat = SOURCE_GEMINI.stat()
            dst_stat = dest_gemini.stat()
            if src_stat.st_size != dst_stat.st_size or src_stat.st_mtime > dst_stat.st_mtime:
                synced = False

        if synced:
            print(f"   * [✓] OK: Global Plugin Rule (GEMINI.md) đồng bộ 100% với Master (rules/global-directives.md)")
            print(f"   * 💡 Tự động nạp cho mọi Workspace (không trùng lặp, tối ưu token)")
        else:
            print(f"   * [WARN] Global Plugin Rules cần cập nhật từ rules/global-directives.md!")
            print("     -> Chạy `hub sync` để đồng bộ ngay lập tức!")
    except Exception as e:
        print(f"   * [WARN] Không thể kiểm tra rules sync: {e}")

    # 7. Custom Agents & Plugin Integrity Check
    agent_plugin_res = check_custom_agents_and_plugin(root_dir)
    ap_badge = "[✓] OK" if agent_plugin_res["status"] == "OK" else "[ERROR]"
    print(f"\n7. Kiểm Tra Agents Tùy Chỉnh & Plugin (agent-core): {ap_badge}")
    if agent_plugin_res["status"] == "OK":
        for d in agent_plugin_res["details"]:
            print(f"   * {d}")
    else:
        for err in agent_plugin_res["errors"]:
            print(f"   [-] {err}")

    # Summary
    print("\n" + "=" * 65)
    overall_ok = (git_res["status"] != "ERROR" and skills_res["status"] == "OK" and doc_res["status"] != "ERROR" and agent_plugin_res["status"] == "OK")
    if overall_ok:
        print("🎯 TỔNG KẾT: TOÀN BỘ HỆ THỐNG ĐẠT CHUẨN SẴN SÀNG 100%!")
        sys.exit(0)
    else:
        print("⚠️ TỔNG KẾT: CÓ MỘT SỐ HẠNG MỤC CẦN LƯU Ý!")
        sys.exit(1)

if __name__ == "__main__":
    main()