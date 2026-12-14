import sys
import os
import shutil
import json
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

AGENT_HUB = Path(os.environ.get("AGENT_HUB", str(Path(__file__).resolve().parents[2])))
SOURCE_GEMINI = AGENT_HUB / "rules" / "global-directives.md"
SOURCE_AGENTS = AGENT_HUB / "common" / "agents"
GLOBAL_PLUGIN_ROOT = Path.home() / ".gemini" / "config" / "plugins" / "agent-core"
GLOBAL_PLUGIN_RULES = GLOBAL_PLUGIN_ROOT / "rules"
GLOBAL_PLUGIN_AGENTS = GLOBAL_PLUGIN_ROOT / "agents"

SOURCE_PLUGIN_DIR = AGENT_HUB / "common" / "plugin"
SOURCE_HOOK_SCRIPTS = [
    "hook_guard.py",
    "hook_post_pycompile.py",
    "hook_token_watchdog.py",
]
GLOBAL_PLUGIN_SCRIPTS = GLOBAL_PLUGIN_ROOT / "scripts"
MCP_CONFIG_PATH = Path.home() / ".gemini" / "config" / "mcp_config.json"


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
        elif os.environ.get("CI", "").strip().lower() == "true":
            print("[INFO] CI mode: bỏ qua kiểm tra runtime ~/.gemini/config (source rules/agents hợp lệ).")
            return True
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
        assets_ok = sync_plugin_assets(check_only=True)
        mcp_ok = sync_mcp_config(check_only=True)
        return up_to_date and agents_ok and assets_ok and mcp_ok

    try:
        shutil.copy2(SOURCE_GEMINI, dest_gemini)
        print(f"[SUCCESS] Đã đồng bộ Master rules/global-directives.md -> Global Plugin Rules:")
        print(f"  • {dest_gemini}")
        agents_ok = sync_agents(check_only=False)
        assets_ok = sync_plugin_assets(check_only=False)
        mcp_ok = sync_mcp_config(check_only=False)
        return agents_ok and assets_ok and mcp_ok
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


def sync_plugin_assets(check_only: bool = False) -> bool:
    items_to_sync = []

    for name in ("plugin.json", "hooks.json"):
        src = SOURCE_PLUGIN_DIR / name
        if src.exists():
            items_to_sync.append((src, GLOBAL_PLUGIN_ROOT / name))

    for script_name in SOURCE_HOOK_SCRIPTS:
        src = AGENT_HUB / "common" / "scripts" / script_name
        if src.exists():
            items_to_sync.append((src, GLOBAL_PLUGIN_SCRIPTS / script_name))

    if not items_to_sync:
        return True

    stale = []
    for src, dst in items_to_sync:
        if not dst.exists():
            stale.append((src, dst))
        else:
            s_stat, d_stat = src.stat(), dst.stat()
            if s_stat.st_size != d_stat.st_size or s_stat.st_mtime > d_stat.st_mtime:
                stale.append((src, dst))

    if check_only:
        status = "ĐỒNG BỘ 100%" if not stale else f"CẦN CẬP NHẬT ({len(stale)}/{len(items_to_sync)} assets)"
        print(f"Trạng thái Global Plugin Assets: [{status}]")
        return not stale

    try:
        for src, dst in items_to_sync:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        print(f"[SUCCESS] Đã đồng bộ {len(items_to_sync)} Plugin Assets -> {GLOBAL_PLUGIN_ROOT}")
        return True
    except Exception as e:
        print(f"[ERROR] Thất bại khi đồng bộ Plugin Assets: {e}")
        return False


def sync_mcp_config(check_only: bool = False) -> bool:
    mcp_server_script = AGENT_HUB / "common" / "mcp" / "web-search-interactive" / "server.py"
    if not mcp_server_script.exists():
        return True

    expected_cmd = sys.executable
    expected_args = [str(mcp_server_script)]

    config_data = {"mcpServers": {}}
    if MCP_CONFIG_PATH.exists():
        try:
            with open(MCP_CONFIG_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    config_data = loaded
        except Exception:
            pass

    if "mcpServers" not in config_data or not isinstance(config_data["mcpServers"], dict):
        config_data["mcpServers"] = {}

    current_entry = config_data["mcpServers"].get("web-search-interactive", {})
    up_to_date = (
        current_entry.get("command") == expected_cmd and
        current_entry.get("args") == expected_args
    )

    if check_only:
        status = "ĐỒNG BỘ 100%" if up_to_date else "CẦN CẬP NHẬT (STALE)"
        print(f"Trạng thái MCP Config (web-search-interactive): [{status}]")
        return up_to_date

    if not up_to_date:
        config_data["mcpServers"]["web-search-interactive"] = {
            "command": expected_cmd,
            "args": expected_args
        }
        try:
            MCP_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(MCP_CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(config_data, f, ensure_ascii=False, indent=2)
            print(f"[SUCCESS] Đã cập nhật MCP Config -> {MCP_CONFIG_PATH}")
            return True
        except Exception as e:
            print(f"[ERROR] Thất bại khi ghi MCP Config: {e}")
            return False

    return True


def main():
    args = sys.argv[1:]
    check_only = "--check" in args or "--list" in args
    sync(check_only=check_only)


if __name__ == "__main__":
    main()