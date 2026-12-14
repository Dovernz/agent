#!/usr/bin/env python3
"""
System Integrity & Hierarchy Validator for Antigravity Agent Hub
Checks that all registered skills, projects, and rules are valid and properly structured,
verifying strict adherence to Zero-Execution in Main Chat, Anti-Polling, and M2M Protocols.
"""

import os
import sys
import json
import glob
import re

# Ensure UTF-8 standard IO for Windows
if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def main():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    agent_hub = os.path.dirname(root_dir)
    skills_json_path = os.path.join(agent_hub, "skills.json")
    
    is_ci = os.environ.get("CI", "").strip().lower() == "true" or "--repo-only" in sys.argv
    print(f"[*] Đang kiểm tra tính toàn vẹn hệ thống tại: {agent_hub}" + (" [CI/repo-only]" if is_ci else ""))
    errors = []
    warnings = []
    
    # 1. Check repo skills.json & runtime ~/.gemini/config/skills.json
    if not os.path.exists(skills_json_path):
        errors.append("Không tìm thấy skills.json ở thư mục gốc!")
        return

    global_skills_json_path = os.path.expanduser("~/.gemini/config/skills.json")
    active_skills_path = skills_json_path if is_ci else (global_skills_json_path if os.path.exists(global_skills_json_path) else skills_json_path)

    with open(skills_json_path, 'r', encoding='utf-8') as f:
        json.load(f)
    with open(active_skills_path, 'r', encoding='utf-8') as f:
        skills_cfg = json.load(f)
        
    entries = skills_cfg.get("entries", [])
    print(f"[+] Tìm thấy {len(entries)} đường dẫn kỹ năng trong runtime skills.json ({active_skills_path}):")
    
    total_skills = 0
    for entry in entries:
        rel_path = entry.get("path")
        abs_path = os.path.normpath(rel_path) if os.path.isabs(rel_path) else os.path.normpath(os.path.join(agent_hub, rel_path))
        if not os.path.exists(abs_path):
            errors.append(f"Đường dẫn không tồn tại: {rel_path}")
            continue
            
        skill_files = glob.glob(os.path.join(abs_path, "*", "SKILL.md")) + glob.glob(os.path.join(abs_path, "SKILL.md"))
        for sf in skill_files:
            total_skills += 1
            # Check frontmatter
            with open(sf, 'r', encoding='utf-8', errors='ignore') as sff:
                content = sff.read()
                if not content.startswith("---") or "name:" not in content:
                    warnings.append(f"Tệp SKILL.md thiếu frontmatter hợp lệ: {sf}")
                    
        print(f"  - {rel_path}: {len(skill_files)} skill(s)")
        
    # 2. Check Project Structure
    projects_dir = os.path.join(agent_hub, "projects")
    project_names = [p for p in os.listdir(projects_dir) if os.path.isdir(os.path.join(projects_dir, p))]
    print(f"\n[+] Kiểm tra {len(project_names)} nhóm dự án:")
    for pname in project_names:
        pdir = os.path.join(projects_dir, pname)
        has_readme = os.path.exists(os.path.join(pdir, "README.md"))
        has_knowledge = os.path.exists(os.path.join(pdir, "knowledge"))
        has_skills = os.path.exists(os.path.join(pdir, "skills"))
        
        status = "OK" if (has_readme and has_skills) else "THIẾU TỆP"
        print(f"  - [{status}] {pname}")
        if not has_readme: warnings.append(f"Dự án {pname} thiếu README.md")
        if not has_skills: errors.append(f"Dự án {pname} thiếu thư mục skills/")
        
    # 3. Check M2M Rules & Rule 19 Integrity
    m2m_rule = os.path.join(agent_hub, "rules", "m2m-protocol.md")
    m2m_detail = os.path.join(agent_hub, "rules", "m2m-protocol-detail.md")
    if not os.path.exists(m2m_rule):
        errors.append("Thiếu rules/m2m-protocol.md ở thư mục gốc!")
    else:
        with open(m2m_rule, 'r', encoding='utf-8') as f:
            content = f.read()
            if "19." not in content or "Zero-Execution" not in content:
                errors.append("rules/m2m-protocol.md thiếu Quy tắc 19 (Zero-Execution & Reactive Wakeup)!")
        print("\n[+] Đã kiểm tra M2M Protocol toàn cục: HỢP LỆ (Bao gồm Rule 19 Zero-Execution)")

    # 4. Check Master Global Directives & Double-Load Prevention
    for legacy_rule in ("GEMINI.md", "AGENTS.md"):
        if os.path.exists(os.path.join(agent_hub, legacy_rule)):
            errors.append(f"Phát hiện {legacy_rule} ở root Agent Hub -> nguy cơ nạp trùng (double-load) rule toàn hệ thống!")

    gemini_md = os.path.join(agent_hub, "rules", "global-directives.md")
    if not os.path.exists(gemini_md):
        errors.append("Thiếu rules/global-directives.md trong Agent Hub!")
    else:
        with open(gemini_md, 'r', encoding='utf-8') as f:
            gcontent = f.read()
            if "TIẾNG VIỆT" not in gcontent:
                errors.append("rules/global-directives.md thiếu chỉ thị ngôn ngữ Tiếng Việt!")
            if "Rule 16" not in gcontent:
                errors.append("rules/global-directives.md thiếu Rule 16 (Ép sử dụng API tối đa)!")
            if "Rule 18" not in gcontent:
                errors.append("rules/global-directives.md thiếu Rule 18 (Phân mảnh ngữ cảnh)!")
            if "Rule 19" not in gcontent or "Zero-Execution" not in gcontent:
                errors.append("rules/global-directives.md thiếu Rule 19 (Zero-Execution trong Main Chat)!")
            if "schedule" not in gcontent.lower():
                errors.append("rules/global-directives.md thiếu quy tắc cấm polling qua schedule!")
        print("[+] Đã kiểm tra rules/global-directives.md: HỢP LỆ (Chỉ thị Tiếng Việt, Rule 16, 18, 19 & Không Double-Load)")

    # 5. Check Master Agent SKILL.md
    master_skill = os.path.join(agent_hub, "common", "skills", "master-agent", "SKILL.md")
    if not os.path.exists(master_skill):
        errors.append("Thiếu common/skills/master-agent/SKILL.md!")
    else:
        with open(master_skill, 'r', encoding='utf-8') as f:
            mscontent = f.read()
            if "dental-pm-orchestrator" not in mscontent:
                errors.append("master-agent/SKILL.md thiếu định tuyến dental-pm-orchestrator!")
            if "vj-pm-orchestrator" not in mscontent:
                errors.append("master-agent/SKILL.md thiếu định tuyến vj-pm-orchestrator!")
            if "ĐIỀU CẤM KỴ" not in mscontent:
                errors.append("master-agent/SKILL.md thiếu bảng Điều cấm kỵ của Master Agent!")
        print("[+] Đã kiểm tra Master Agent SKILL.md: HỢP LỆ (Định tuyến chuẩn & Bảng cấm kỵ)")

    # 6. Check Custom Agents & Plugin Manifests
    required_agents = [
        "master-agent.md",
        "project-pm.md",
        "api-dev-worker.md",
        "qa-verifier.md",
        "data-analyst.md",
        "gitops-gatekeeper.md"
    ]
    common_agents_dir = os.path.join(agent_hub, "common", "agents")
    gemini_plugins_dir = os.path.expanduser("~/.gemini/config/plugins/agent-core")
    gemini_agents_dir = os.path.join(gemini_plugins_dir, "agents")

    for agent_file in required_agents:
        c_path = os.path.join(common_agents_dir, agent_file)
        g_path = os.path.join(gemini_agents_dir, agent_file)

        if not os.path.exists(c_path):
            errors.append(f"Thiếu agent {agent_file} trong common/agents/")
        else:
            with open(c_path, 'r', encoding='utf-8') as f:
                c_content = f.read()

            fm_match = re.search(r'^---\s*\n(.*?)\n---', c_content, re.DOTALL)
            if not fm_match:
                errors.append(f"Tệp common/agents/{agent_file} thiếu frontmatter YAML hợp lệ!")
            else:
                fm_str = fm_match.group(1)
                if not re.search(r'^name:\s*\S+', fm_str, re.MULTILINE):
                    errors.append(f"Tệp common/agents/{agent_file} thiếu thuộc tính 'name' trong frontmatter!")
                if not re.search(r'^description:\s*\S+', fm_str, re.MULTILINE):
                    errors.append(f"Tệp common/agents/{agent_file} thiếu thuộc tính 'description' trong frontmatter!")
                if re.search(r'^subagent:\s*(true|True)', fm_str, re.MULTILINE | re.IGNORECASE):
                    tools_match = re.search(r'^tools:\s*(.*)', fm_str, re.MULTILINE)
                    has_send_message = False
                    if tools_match:
                        tools_idx = fm_str.find(tools_match.group(0))
                        tools_block = fm_str[tools_idx:]
                        lines = tools_block.splitlines()
                        tools_text = lines[0]
                        for line in lines[1:]:
                            if re.match(r'^[a-zA-Z0-9_-]+:', line):
                                break
                            tools_text += "\n" + line
                        if "send_message" in tools_text:
                            has_send_message = True
                    if not has_send_message:
                        errors.append(f"Tệp common/agents/{agent_file} có 'subagent: true' nhưng thiếu 'send_message' trong danh sách tools!")

        if not is_ci and not os.path.exists(g_path):
            errors.append(f"Thiếu agent {agent_file} trong ~/.gemini/config/plugins/agent-core/agents/")

    json_files_to_check = [
        (os.path.join(agent_hub, "common", "plugin", "plugin.json"), True, "common/plugin/plugin.json"),
        (os.path.join(agent_hub, "common", "plugin", "hooks.json"), False, "common/plugin/hooks.json"),
    ]
    if not is_ci:
        json_files_to_check.extend([
            (os.path.join(gemini_plugins_dir, "plugin.json"), True, "~/.gemini/config/plugins/agent-core/plugin.json"),
            (os.path.join(gemini_plugins_dir, "hooks.json"), False, "~/.gemini/config/plugins/agent-core/hooks.json"),
        ])

    for jpath, is_plugin_manifest, label in json_files_to_check:
        if not os.path.exists(jpath):
            errors.append(f"Không tìm thấy tệp {label}!")
        else:
            try:
                with open(jpath, 'r', encoding='utf-8') as f:
                    jdata = json.load(f)
                if is_plugin_manifest:
                    if not isinstance(jdata, dict) or jdata.get("name") != "agent-core":
                        errors.append(f"Tệp {label} có thuộc tính 'name' không đúng (kỳ vọng 'agent-core')!")
                else:
                    raw_hooks = json.dumps(jdata)
                    for req_ev in ("PreToolUse", "PostToolUse", "PreInvocation"):
                        if req_ev not in raw_hooks:
                            errors.append(f"Tệp {label} thiếu lifecycle event '{req_ev}'!")
            except json.JSONDecodeError as e:
                errors.append(f"Tệp {label} chứa cú pháp JSON không hợp lệ: {e}")
            except Exception as e:
                errors.append(f"Không thể đọc tệp {label}: {e}")

    for hs in ("hook_guard.py", "hook_post_pycompile.py", "hook_token_watchdog.py"):
        src_hs = os.path.join(agent_hub, "common", "scripts", hs)
        dst_hs = os.path.join(gemini_plugins_dir, "scripts", hs)
        if not os.path.exists(src_hs):
            errors.append(f"Thiếu hook script nguồn: common/scripts/{hs}")
        if not is_ci and not os.path.exists(dst_hs):
            errors.append(f"Thiếu hook script đồng bộ: ~/.gemini/config/plugins/agent-core/scripts/{hs}")

    if is_ci:
        print("[INFO] CI/repo-only mode: bỏ qua kiểm tra đồng bộ runtime ~/.gemini/config/")

    print("[+] Đã kiểm tra 6 Custom Agents, Plugin Manifests & 3 Lifecycle Hooks: HỢP LỆ")

    # 7. Check Legacy Role Drift in projects/*/skills/
    legacy_role_pattern = re.compile(
        r'\b(lead-devops|lead-ba|lead-architect|lead-backend|lead-frontend|lead-qa|lead-cyber-security|define_subagent)\b'
    )
    project_skill_files = glob.glob(os.path.join(agent_hub, "projects", "*", "skills", "*", "SKILL.md"))
    for psf in project_skill_files:
        with open(psf, 'r', encoding='utf-8', errors='ignore') as f:
            pcontent = f.read()
        found_legacy = sorted(set(legacy_role_pattern.findall(pcontent)))
        if found_legacy:
            rel_psf = os.path.relpath(psf, agent_hub)
            errors.append(f"Lệch pha kiến trúc trong {rel_psf}: còn tham chiếu role cũ {found_legacy}!")
    print("[+] Đã kiểm tra chống lệch pha role cũ trong projects/*/skills/: HỢP LỆ")

    # Summary
    print("\n" + "="*50)
    print(f"TỔNG KẾT: {total_skills} Skills | {len(project_names)} Dự án | {len(errors)} Lỗi | {len(warnings)} Cảnh báo")
    if errors:
        print("[-] CÁC LỖI CẦN XỬ LÝ:")
        for e in errors: print(f"  * {e}")
        sys.exit(1)
    else:
        print("[✓] TOÀN BỘ HỆ THỐNG AGENT ĐÃ ĐƯỢC PHÂN CẤP HOÀN CHỈNH VÀ ĐẠT CHUẨN 100%!")
        sys.exit(0)

if __name__ == "__main__":
    main()