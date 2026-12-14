import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
HOOKS_DIR = PROJECT_ROOT / "common" / "scripts"


def run_hook(script_name, payload):
    script_path = HOOKS_DIR / script_name
    proc = subprocess.run(
        [sys.executable, str(script_path)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
    )
    return proc


def is_denied(proc):
    if proc.returncode != 0:
        return True
    stdout = proc.stdout.strip()
    if not stdout:
        return False
    try:
        data = json.loads(stdout)
        if isinstance(data, dict):
            if data.get("decision") in ("deny", "block", "cancel"):
                return True
            if data.get("hookResult", {}).get("cancel") or data.get("hookResult", {}).get("block"):
                return True
            if "deny" in json.dumps(data).lower() or "blocked" in json.dumps(data).lower():
                return True
    except Exception:
        pass
    return "deny" in stdout.lower() or "blocked" in stdout.lower() or "cancel" in stdout.lower()


class TestHookGuard(unittest.TestCase):
    def make_cmd_payload(self, command):
        return {
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": command},
            }
        }

    def make_file_payload(self, tool, path_key, path_val, content=""):
        return {
            "toolCall": {
                "name": tool,
                "args": {path_key: path_val, "Content": content},
            }
        }

    def test_allow_normal_run_command(self):
        allowed_commands = [
            "python --version",
            "Remove-Item file.txt",
            "rm file.txt",
        ]
        for cmd in allowed_commands:
            with self.subTest(cmd=cmd):
                proc = run_hook("hook_guard.py", self.make_cmd_payload(cmd))
                self.assertFalse(
                    is_denied(proc),
                    f"Command '{cmd}' should be allowed, got stdout: {proc.stdout}",
                )

    def test_deny_dangerous_run_command(self):
        dangerous_commands = [
            "git push --force",
            "git push origin main -f",
            "git reset --hard",
            "git clean -fd",
            "git clean -fdx",
            "rm -rf /",
            "rm -rf *",
            "rm -rf ..",
            "Remove-Item foo -Recurse -Force",
            "ri foo -r -fo",
            "rd /s /q foo",
            "rmdir /s /q foo",
            "git add .env",
        ]
        for cmd in dangerous_commands:
            with self.subTest(cmd=cmd):
                proc = run_hook("hook_guard.py", self.make_cmd_payload(cmd))
                self.assertTrue(
                    is_denied(proc),
                    f"Command '{cmd}' should be denied, got stdout: {proc.stdout}",
                )

    def test_allow_write_file(self):
        allowed_files = [".env.example", "normal_script.py"]
        for filepath in allowed_files:
            with self.subTest(filepath=filepath):
                payload = self.make_file_payload("write_file", "path", filepath, "print('hello')")
                proc = run_hook("hook_guard.py", payload)
                self.assertFalse(
                    is_denied(proc),
                    f"Writing to '{filepath}' should be allowed, got stdout: {proc.stdout}",
                )

    def test_deny_write_edit_file_to_env(self):
        cases = [
            ("write_file", "Path", ".env"),
            ("write_file", "path", ".env"),
            ("edit_file", "Path", ".env"),
            ("edit_file", "path", ".env"),
        ]
        for tool, path_key, path_val in cases:
            with self.subTest(tool=tool, path_key=path_key):
                payload = self.make_file_payload(tool, path_key, path_val, "SECRET=1")
                proc = run_hook("hook_guard.py", payload)
                self.assertTrue(
                    is_denied(proc),
                    f"{tool} to {path_val} with key '{path_key}' should be denied",
                )

    def test_deny_secret_patterns(self):
        google_tok = "AI" + "zaSy" + "12345678901234567890123456789"
        databricks_tok = "da" + "pi" + "0123456789abcdef0123456789abcdef"
        aws_tok = "AK" + "IA" + "1234567890ABCDEF"
        openai_tok = "sk-" + "proj-" + "12345678901234567890"
        github_tok = "git" + "hub_pat_" + "11AAAAAAA_1234567890"
        slack_tok = "xo" + "xb-" + "1234567890-1234567890-1234567890"

        secrets = [
            ("Google", google_tok),
            ("Databricks", databricks_tok),
            ("AWS", aws_tok),
            ("OpenAI", openai_tok),
            ("GitHub", github_tok),
            ("Slack", slack_tok),
        ]
        for name, secret in secrets:
            with self.subTest(secret_type=name):
                payload = self.make_file_payload(
                    "write_file", "path", "config.py", f"KEY = '{secret}'"
                )
                proc = run_hook("hook_guard.py", payload)
                self.assertTrue(
                    is_denied(proc),
                    f"Writing file containing {name} secret pattern should be denied",
                )


class TestHookPostPycompile(unittest.TestCase):
    def make_payload(self, filepath):
        return {
            "toolCall": {
                "name": "write_file",
                "args": {"Path": str(filepath)},
            }
        }

    def test_valid_py_temp_file(self):
        with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as f:
            f.write("x = 1\nprint(x)\n")
            f_path = f.name
        try:
            proc = run_hook("hook_post_pycompile.py", self.make_payload(f_path))
            self.assertEqual(proc.returncode, 0)
            res = json.loads(proc.stdout.strip())
            self.assertEqual(res, {})
        finally:
            if os.path.exists(f_path):
                os.remove(f_path)

    def test_invalid_py_temp_file_syntax_error(self):
        with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as f:
            f.write("def invalid_syntax_func(\n")
            f_path = f.name
        try:
            proc = run_hook("hook_post_pycompile.py", self.make_payload(f_path))
            self.assertEqual(proc.returncode, 0)
            res = json.loads(proc.stdout.strip())
            self.assertIn("overwriteResult", res)
            self.assertIn("SyntaxError", str(res["overwriteResult"]))
        finally:
            if os.path.exists(f_path):
                os.remove(f_path)

    def test_non_py_temp_file(self):
        with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False) as f:
            f.write("def invalid_syntax_func(\n")
            f_path = f.name
        try:
            proc = run_hook("hook_post_pycompile.py", self.make_payload(f_path))
            self.assertEqual(proc.returncode, 0)
            res = json.loads(proc.stdout.strip())
            self.assertEqual(res, {})
        finally:
            if os.path.exists(f_path):
                os.remove(f_path)


class TestHookTokenWatchdog(unittest.TestCase):
    def make_payload(self, transcript_path, artifact_dir=None, conv_id=None):
        payload = {
            "transcriptPath": str(transcript_path),
            "transcript_path": str(transcript_path),
            "parameters": {"transcriptPath": str(transcript_path)},
        }
        if artifact_dir is not None:
            payload["artifactDirectoryPath"] = str(artifact_dir)
            payload["artifact_directory_path"] = str(artifact_dir)
            payload["parameters"]["artifactDirectoryPath"] = str(artifact_dir)
        if conv_id is not None:
            payload["conversationId"] = conv_id
            payload["conversation_id"] = conv_id
            payload["parameters"]["conversationId"] = conv_id
        return payload

    def test_transcript_under_400kb(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("a" * (100 * 1024))
            t_path = f.name
        try:
            proc = run_hook("hook_token_watchdog.py", self.make_payload(t_path))
            self.assertEqual(proc.returncode, 0)
            res = json.loads(proc.stdout.strip())
            self.assertEqual(res, {})
        finally:
            if os.path.exists(t_path):
                os.remove(t_path)

    def test_transcript_over_400kb_and_debounce_and_escalation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            t_path = os.path.join(temp_dir, "transcript.json")
            conv_id = "test-conv-123"

            # 1. > 400KB transcript (420KB) -> returns injectSteps
            with open(t_path, "w") as f:
                f.write("x" * (420 * 1024))

            payload_420 = self.make_payload(t_path, temp_dir, conv_id)
            proc1 = run_hook("hook_token_watchdog.py", payload_420)
            self.assertEqual(proc1.returncode, 0)
            res1 = json.loads(proc1.stdout.strip())
            self.assertIn("injectSteps", res1)

            # 2. Second call with same 420KB transcript and conversationId -> debounced ({})
            proc2 = run_hook("hook_token_watchdog.py", payload_420)
            self.assertEqual(proc2.returncode, 0)
            res2 = json.loads(proc2.stdout.strip())
            self.assertEqual(res2, {})

            # 3. > 480KB transcript (500KB) -> escalates, injectSteps returned
            with open(t_path, "w") as f:
                f.write("x" * (500 * 1024))

            payload_500 = self.make_payload(t_path, temp_dir, conv_id)
            proc3 = run_hook("hook_token_watchdog.py", payload_500)
            self.assertEqual(proc3.returncode, 0)
            res3 = json.loads(proc3.stdout.strip())
            self.assertIn("injectSteps", res3)


if __name__ == "__main__":
    unittest.main()