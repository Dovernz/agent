import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def load_module_from_path(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestHubCore(unittest.TestCase):

    def test_context_sharder(self):
        sharder_mod = load_module_from_path(
            "context_sharder", REPO_ROOT / "common" / "scripts" / "context_sharder.py"
        )
        sharder = sharder_mod.ContextSharder(REPO_ROOT)

        repo_skills_file = sharder.skills_json_path
        self.assertTrue(
            repo_skills_file.exists(), f"Repo skills.json not found at {repo_skills_file}"
        )

        hash_before = hashlib.sha256(repo_skills_file.read_bytes()).hexdigest()

        with tempfile.TemporaryDirectory() as tmpdir:
            temp_global_json = Path(tmpdir) / "skills.json"
            sharder.global_skills_json = temp_global_json

            sharder.set_shard("core")
            self.assertTrue(temp_global_json.exists())
            core_skills_data = json.loads(temp_global_json.read_text(encoding="utf-8"))
            core_count = len(core_skills_data.get("entries", []))

            detected = sharder.detect_shard("dental clinic patient booking")
            self.assertIsInstance(detected, str)
            sharder.set_shard(detected)

            sharder.set_shard("all")
            all_skills_data = json.loads(temp_global_json.read_text(encoding="utf-8"))
            full_count = len(all_skills_data.get("entries", []))

            sharder.set_shard("core")

            self.assertLess(
                core_count,
                full_count,
                f"Core shard skills ({core_count}) should be fewer than full ({full_count})",
            )

        hash_after = hashlib.sha256(repo_skills_file.read_bytes()).hexdigest()
        self.assertEqual(
            hash_before, hash_after, "Repo skills.json was modified during test execution"
        )

    def test_sync_rules(self):
        script_path = REPO_ROOT / "common" / "scripts" / "sync_rules.py"
        res = subprocess.run(
            [sys.executable, str(script_path), "--check"], capture_output=True, text=True
        )
        self.assertEqual(
            res.returncode,
            0,
            f"sync_rules.py --check failed:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}",
        )

    def test_validate_system(self):
        script_path = REPO_ROOT / "common" / "scripts" / "validate_system.py"
        res = subprocess.run(
            [sys.executable, str(script_path)], capture_output=True, text=True
        )
        self.assertEqual(
            res.returncode,
            0,
            f"validate_system.py failed:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}",
        )

    def test_weekly_health_report(self):
        script_path = REPO_ROOT / "common" / "scripts" / "weekly_health_report.py"
        res = subprocess.run(
            [sys.executable, str(script_path), "--json", "--skip-tests"],
            capture_output=True,
            text=True,
        )
        self.assertIn(res.returncode, (0, 1))
        data = json.loads(res.stdout)
        self.assertIn(data.get("overall_status"), ("PASS", "FAIL"))
        checks = data.get("checks", {})
        self.assertEqual(checks.get("sync_rules", {}).get("status"), "PASS")
        self.assertEqual(checks.get("validate_system", {}).get("status"), "PASS")
        self.assertEqual(checks.get("gemini_offloader", {}).get("status"), "PASS")
        self.assertEqual(checks.get("context_sharder", {}).get("status"), "PASS")
        self.assertEqual(checks.get("unit_tests", {}).get("status"), "SKIP")

    def test_gemini_offloader_thread_safety(self):
        offloader_mod = load_module_from_path(
            "gemini_offloader", REPO_ROOT / "common" / "scripts" / "gemini_offloader.py"
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            cache_file = Path(tmpdir) / "cache.json"
            state_file = Path(tmpdir) / "state.json"

            offloader_mod.get_cache_file = lambda: cache_file
            offloader_mod.get_state_file = lambda: state_file

            def worker(thread_id):
                for i in range(5):
                    key = f"key_{thread_id}_{i}"
                    offloader_mod.set_cached_response(
                        key, {"output": f"value_{key}", "timestamp": time.time()}
                    )
                    offloader_mod.record_cache_hit("x" * 40)

            threads = [threading.Thread(target=worker, args=(t,)) for t in range(12)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            self.assertTrue(cache_file.exists())
            with open(cache_file, "r", encoding="utf-8") as f:
                cache_data = json.load(f)

            self.assertEqual(len(cache_data), 60)
            for t in range(12):
                for i in range(5):
                    key = f"key_{t}_{i}"
                    self.assertIn(key, cache_data)

            self.assertTrue(state_file.exists())
            with open(state_file, "r", encoding="utf-8") as f:
                state_data = json.load(f)

            self.assertEqual(state_data.get("cache_hits"), 60)
            self.assertGreater(state_data.get("tokens_saved", 0), 0)

    def test_mcp_server(self):
        server_path = (
            REPO_ROOT / "common" / "mcp" / "web-search-interactive" / "server.py"
        )
        server_mod = load_module_from_path("mcp_server", server_path)

        tools = getattr(server_mod, "TOOLS", {})
        if isinstance(tools, dict):
            self.assertIn("browser_close", tools)
        elif isinstance(tools, (list, tuple)):
            tool_names = [
                t.name if hasattr(t, "name") else (t.get("name") if isinstance(t, dict) else str(t))
                for t in tools
            ]
            self.assertIn("browser_close", tool_names)

        res = server_mod.close_browser_session()
        if isinstance(res, dict):
            self.assertEqual(res.get("status"), "SUCCESS")
        else:
            self.assertIn("SUCCESS", str(res))

        browser_session = getattr(server_mod, "_browser_session", {})
        self.assertIn("headless", browser_session)

    def test_hub_doctor_docker_flag(self):
        from unittest.mock import patch, MagicMock
        doctor_mod = load_module_from_path(
            "hub_doctor", REPO_ROOT / "common" / "scripts" / "hub_doctor.py"
        )
        fake_fail = MagicMock(returncode=1, stdout="", stderr="daemon not running")
        with patch.object(doctor_mod.subprocess, "run", return_value=fake_fail):
            res_default = doctor_mod.check_docker(require_docker=False)
            self.assertEqual(res_default["status"], "WARN")
            res_strict = doctor_mod.check_docker(require_docker=True)
            self.assertEqual(res_strict["status"], "ERROR")

    def test_orchestrator_agents_wave_dispatch(self):
        for name in ("master-agent.md", "project-pm.md"):
            content = (REPO_ROOT / "common" / "agents" / name).read_text(encoding="utf-8")
            parts = content.split("---", 2)
            self.assertGreaterEqual(len(parts), 3, f"{name} missing YAML frontmatter")
            fm = parts[1]
            desc_lines = [l for l in fm.splitlines() if l.strip().startswith("description:")]
            self.assertEqual(len(desc_lines), 1, f"{name} missing description")
            desc_val = desc_lines[0].split("description:", 1)[1].strip()
            self.assertLessEqual(len(desc_val), 120, f"{name} description > 120 chars ({len(desc_val)})")
            self.assertIn("- run_workflow", fm, f"{name} missing run_workflow in tools")
            self.assertNotIn("- write_file", fm, f"{name} must not have write_file")
            self.assertNotIn("- edit_file", fm, f"{name} must not have edit_file")
            self.assertIn("owned_files", content, f"{name} missing owned_files rule")
            self.assertIn("Wave", content, f"{name} missing Wave dispatch rule")

    def test_m2m_protocol_rules_and_limits(self):
        path = REPO_ROOT / "rules" / "m2m-protocol.md"
        content = path.read_text(encoding="utf-8")
        lines = content.splitlines()
        self.assertLessEqual(len(lines), 200, f"m2m-protocol.md exceeds 200 lines ({len(lines)})")
        for legacy in ("lead-frontend", "lead-backend", "lead-devops", "lead-qa"):
            self.assertNotIn(legacy, content, f"Legacy role {legacy} still present in m2m-protocol.md")
        for agent in ("project-pm", "api-dev-worker", "qa-verifier", "data-analyst", "gitops-gatekeeper"):
            self.assertIn(agent, content, f"Missing custom subagent {agent} in m2m-protocol.md")
        self.assertIn("owned_files", content)
        self.assertIn('Workspace: "branch"', content)


if __name__ == "__main__":
    unittest.main()