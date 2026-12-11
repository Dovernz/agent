#!/usr/bin/env python3
r"""
sync_rules.py - Antigravity Global Rule Sync Engine
Đồng bộ duy nhất 1 chiều từ Master (D:\Thành\Agent\rules\global-directives.md)
sang Global Plugin Runtime (~/.gemini/config/plugins/agent-core/rules/GEMINI.md).
Tuyệt đối KHÔNG nhân bản file rác vào các thư mục dự án con và KHÔNG để GEMINI.md ở root Agent Hub.

Usage:
    hub sync              - Đồng bộ master sang global plugin
    hub sync --check      - Kiểm tra tính nhất quán
"""

import sys
import os
import shutil
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

AGENT_HUB = Path(os.environ.get("AGENT_HUB", r"D:\Thành\Agent"))
SOURCE_GEMINI = AGENT_HUB / "rules" / "global-directives.md"
SOURCE_AGENTS = AGENT_HUB / "common" / "agents"
GLOBAL_PLUGIN_ROOT = Path.home() / ".gemini" / "config" / "plugins" / "agent-core"
GLOBAL_PLUGIN_RULES = GLOBAL_PLUGIN_ROOT / "rules"
GLOBAL_PLUGIN_AGENTS = GLOBAL_PLUGIN_ROOT / "agents"


def sync(check_only: bool = False) -> bool:
    for legacy_name in ("GEMINI.md", "AGENTS.md"):
        legacy_file = AGENT_HUB / legacy_name
        if legacy_file.exists():
            print(f"[WARNING] Phát hiện file cũ {legacy_file} ở root Agent Hub! Có thể gây nạp trùng (double-load) khi mở workspace Agent Hub.")

    if not SOURCE_GEMINI.exists():
        print(f"[ERROR] Source không tồn tại: {SOURCE_GEMINI}")
        return False

    if not GLOBAL_PLUGIN_RULES.exists():
        if not check_only:
            GLOBAL_PLUGIN_RULES.mkdir(parents=True, exist_ok=True)
        else:
            print(f"[MISSING] Thư mục plugin toàn cầu chưa tồn tại: {GLOBAL_PLUGIN_RULES}")
            return False

    dest_gemini = GLOBAL_PLUGIN_RULES / "GEMINI.md"

    # Kiểm tra trạng thái
    up_to_date = True
    src_stat = SOURCE_GEMINI.stat()

    if not dest_gemini.exists():
        up_to_date = False
    else:
        dst_stat = dest_gemini.stat()
        if src_stat.st_size != dst_stat.st_size or src_stat.st_mtime > dst_stat.st_mtime:
            up_to_date = False

    # Dọn dẹp AGENTS.md nếu còn sót (chống nạp trùng rule làm nhân đôi token)
    dest_agents = GLOBAL_PLUGIN_RULES / "AGENTS.md"
    if dest_agents.exists() and not check_only:
        try:
            dest_agents.unlink()
        except Exception:
            pass

    if check_only:
        status = "ĐỒNG BỘ 100%" if up_to_date else "CẦN CẬP NHẬT (STALE)"
        print(f"Trạng thái Global Plugin Rules: [{status}]")
        agents_ok = sync_agents(check_only=True)
        return up_to_date and agents_ok

    try:
        shutil.copy2(SOURCE_GEMINI, dest_gemini)
        print(f"[SUCCESS] Đã đồng bộ Master rules/global-directives.md -> Global Plugin Rules:")
        print(f"  • {dest_gemini}")
        agents_ok = sync_agents(check_only=False)
        return agents_ok
    except Exception as e:
        print(f"[ERROR] Thất bại khi đồng bộ: {e}")
        return False


def sync_agents(check_only: bool = False) -> bool:
    if not SOURCE_AGENTS.exists():
        print(f"[INFO] Không tìm thấy thư mục Custom Agents: {SOURCE_AGENTS}")
        return True

    src_files = sorted(SOURCE_AGENTS.glob("*.md"))
    if not src_files:
        return True

    if not GLOBAL_PLUGIN_AGENTS.exists():
        if check_only:
            print(f"[MISSING] Thư mục Global Plugin Agents chưa tồn tại: {GLOBAL_PLUGIN_AGENTS}")
            return False
        GLOBAL_PLUGIN_AGENTS.mkdir(parents=True, exist_ok=True)

    stale = []
    for src in src_files:
        dst = GLOBAL_PLUGIN_AGENTS / src.name
        if not dst.exists():
            stale.append(src)
        else:
            s_stat, d_stat = src.stat(), dst.stat()
            if s_stat.st_size != d_stat.st_size or s_stat.st_mtime > d_stat.st_mtime:
                stale.append(src)

    if check_only:
        status = f"ĐỒNG BỘ 100% ({len(src_files)} agents)" if not stale else f"CẦN CẬP NHẬT ({len(stale)}/{len(src_files)} agents)"
        print(f"Trạng thái Global Plugin Agents: [{status}]")
        return not stale

    try:
        for src in src_files:
            shutil.copy2(src, GLOBAL_PLUGIN_AGENTS / src.name)
        print(f"[SUCCESS] Đã đồng bộ {len(src_files)} Custom Agents -> {GLOBAL_PLUGIN_AGENTS}")
        return True
    except Exception as e:
        print(f"[ERROR] Thất bại khi đồng bộ Custom Agents: {e}")
        return False


def main():
    args = sys.argv[1:]
    check_only = "--check" in args or "--list" in args
    sync(check_only=check_only)


if __name__ == "__main__":
    main()
