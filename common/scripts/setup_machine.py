import os
import sys
import json
import shutil
import subprocess
from pathlib import Path

def main():
    hub_root = Path(__file__).resolve().parents[2]
    home_dir = Path.home()
    gemini_dir = home_dir / ".gemini"
    config_dir = gemini_dir / "config"
    plugins_dir = config_dir / "plugins"
    agent_core_dir = plugins_dir / "agent-core"
    rules_dir = agent_core_dir / "rules"
    agents_dir = agent_core_dir / "agents"
    bin_dir = gemini_dir / "antigravity" / "bin"

    print(f" Hub Root: {hub_root}")
    print(f" Gemini Config: {config_dir}")

    # 1. Create ~/.gemini/config/plugins/agent-core/rules, agents, scripts and sync plugin.json/hooks.json
    rules_dir.mkdir(parents=True, exist_ok=True)
    agents_dir.mkdir(parents=True, exist_ok=True)
    scripts_dir = agent_core_dir / "scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)
    plugin_src_dir = hub_root / "common" / "plugin"
    plugin_json_src = plugin_src_dir / "plugin.json"
    plugin_json_path = agent_core_dir / "plugin.json"
    if plugin_json_src.exists():
        shutil.copy2(plugin_json_src, plugin_json_path)
    else:
        plugin_meta = {
            "name": "agent-core",
            "displayName": "Antigravity Agent Core",
            "version": "2.0.0",
            "description": "Antigravity Agent Core Plugin"
        }
        with open(plugin_json_path, "w", encoding="utf-8") as f:
            json.dump(plugin_meta, f, indent=2, ensure_ascii=False)
    print(f"[✓] Initialized {plugin_json_path}")

    hooks_json_src = plugin_src_dir / "hooks.json"
    if hooks_json_src.exists():
        shutil.copy2(hooks_json_src, agent_core_dir / "hooks.json")
        print(f"[✓] Copied hooks.json to {agent_core_dir / 'hooks.json'}")
    for hook_script_name in ("hook_guard.py", "hook_post_pycompile.py", "hook_token_watchdog.py"):
        hook_script_src = hub_root / "common" / "scripts" / hook_script_name
        if hook_script_src.exists():
            shutil.copy2(hook_script_src, scripts_dir / hook_script_name)
            print(f"[✓] Copied {hook_script_name} to {scripts_dir / hook_script_name}")

    # 2. Ensure ~/.gemini/config/plugins.json uses clean schema (auto-discovered plugins/agent-core does not need an explicit entry)
    plugins_config_path = config_dir / "plugins.json"
    agent_core_norm = os.path.normcase(os.path.normpath(str(agent_core_dir)))

    plugins_data = {"entries": []}
    if plugins_config_path.exists():
        try:
            with open(plugins_config_path, "r", encoding="utf-8") as f:
                content = json.load(f)
                if isinstance(content, dict):
                    plugins_data = content
        except Exception as e:
            print(f"[!] Warning reading plugins.json: {e}")

    plugins_data.pop("plugins", None)
    raw_entries = plugins_data.get("entries", [])
    clean_entries = []
    if isinstance(raw_entries, list):
        for entry in raw_entries:
            epath = entry.get("path", "") if isinstance(entry, dict) else (entry if isinstance(entry, str) else "")
            if epath and os.path.normcase(os.path.normpath(epath)) == agent_core_norm:
                continue
            clean_entries.append(entry)
    plugins_data["entries"] = clean_entries

    with open(plugins_config_path, "w", encoding="utf-8") as f:
        json.dump(plugins_data, f, indent=2, ensure_ascii=False)
    print(f"[✓] Updated {plugins_config_path}")

    # 3. Copy rules/global-directives.md & common/agents/*.md from Hub and execute sync_rules.py if available
    gemini_md_src = hub_root / "rules" / "global-directives.md"
    gemini_md_dst = rules_dir / "GEMINI.md"
    if gemini_md_src.exists():
        shutil.copy2(gemini_md_src, gemini_md_dst)
        print(f"[✓] Copied rules/global-directives.md to {gemini_md_dst}")
    else:
        print(f"[!] Master rule not found at {gemini_md_src}")

    agents_src_dir = hub_root / "common" / "agents"
    if agents_src_dir.exists():
        agent_files = sorted(agents_src_dir.glob("*.md"))
        for af in agent_files:
            shutil.copy2(af, agents_dir / af.name)
        print(f"[✓] Copied {len(agent_files)} Custom Agents to {agents_dir}")

    sync_rules_script = hub_root / "common" / "scripts" / "sync_rules.py"
    if sync_rules_script.exists():
        print("Running sync_rules.py...")
        subprocess.run([sys.executable, str(sync_rules_script)], check=False)

    # 4. Call context_sharder.py --reset or fallback to creating standard skills.json
    sharder_script = hub_root / "common" / "scripts" / "context_sharder.py"
    if sharder_script.exists():
        print("Running context_sharder.py --reset...")
        subprocess.run([sys.executable, str(sharder_script), "--reset"], check=False)
    else:
        skills_json_path = config_dir / "skills.json"
        skills_data = {
            "active_shard": "core",
            "shard_name": "Core Orchestrator (Ultra-Lean)",
            "entries": []
        }
        with open(skills_json_path, "w", encoding="utf-8") as f:
            json.dump(skills_data, f, indent=2, ensure_ascii=False)
        print(f"[✓] Created standard {skills_json_path}")

    # 5. Copy hub.bat and hub.ps1 to ~/.gemini/antigravity/bin if directory exists
    if bin_dir.exists() and bin_dir.is_dir():
        for bin_file in ["hub.bat", "hub.ps1"]:
            src_file = hub_root / bin_file
            if src_file.exists():
                shutil.copy2(src_file, bin_dir / bin_file)
                print(f"[✓] Copied {bin_file} to {bin_dir}")
    else:
        print(f"[-] Bin directory {bin_dir} does not exist. Skipping binary copy.")

    # 6. Check .env for 7 keys GEMINI_API_KEY_1..7 and generate .env.example
    env_example_path = hub_root / ".env.example"
    if not env_example_path.exists():
        example_content = "\n".join([f"GEMINI_API_KEY_{i}=your_key_here" for i in range(1, 8)]) + "\n"
        with open(env_example_path, "w", encoding="utf-8") as f:
            f.write(example_content)
        print(f"[✓] Generated template {env_example_path}")

    env_path = hub_root / ".env"
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            env_content = f.read()
        missing_keys = [f"GEMINI_API_KEY_{i}" for i in range(1, 8) if f"GEMINI_API_KEY_{i}" not in env_content]
        if missing_keys:
            print(f"[!] Warning: Missing environment keys in .env: {', '.join(missing_keys)}")
        else:
            print("[✓] .env file contains all 7 GEMINI_API_KEY_1..7 keys.")
    else:
        print(f"[!] .env file not found at {env_path}. Please copy .env.example to .env and fill keys.")

    # 7. Run hub doctor to check system
    print("\n--- Running Hub Doctor ---")
    hub_bat = hub_root / "hub.bat"
    try:
        if os.name == "nt" and hub_bat.exists():
            subprocess.run([str(hub_bat), "doctor"], check=False)
        else:
            subprocess.run(["hub", "doctor"], check=False)
    except Exception as e:
        print(f"[!] Failed to run hub doctor: {e}")

if __name__ == "__main__":
    main()