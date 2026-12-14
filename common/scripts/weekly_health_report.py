#!/usr/bin/env python3
"""
Weekly Agent Health Report CLI Script
Path: D:\\Thành\\Agent\\common\\scripts\\weekly_health_report.py
"""

import argparse
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# 1. UTF-8 safe stdout reconfiguration on Windows
if sys.platform == "win32":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def get_hub_dir(args_hub: str | None) -> Path:

    """2. Determine HUB_DIR from --hub arg, env AGENT_HUB, or Path(__file__).resolve().parents[2]."""
    if args_hub:
        return Path(args_hub).resolve()
    env_hub = os.environ.get("AGENT_HUB")
    if env_hub:
        return Path(env_hub).resolve()
    return Path(__file__).resolve().parents[2]


def run_check(script_path: Path, args: list[str]) -> tuple[int, str, str]:
    """Helper to run standard Python subprocess checks with required params."""
    if not script_path.is_file():
        return -1, "", f"Script not found: {script_path}"
    cmd = [sys.executable, str(script_path)] + args
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except Exception as e:
        return -1, "", str(e)


def sanitize_output(text: str) -> str:
    """CRITICAL SECURITY RULE: Scrub potential API keys or key patterns from output."""
    key_patterns = [
        r"AIza[0-9A-Za-z_-]{20,}",
        r"AQ[0-9A-Za-z_-]{20,}",
        r"sk-[0-9A-Za-z_-]{20,}",
        r"gkey-[0-9A-Za-z_-]{20,}",
    ]
    for pattern in key_patterns:
        text = re.sub(pattern, "[REDACTED_KEY]", text)
    return text


def parse_validate_output(stdout: str, stderr: str) -> dict[str, int]:
    """Parse validate_system summary line (skills, projects, errors, warnings)."""
    combined = stdout + "\n" + stderr
    summary_match = re.search(
        r"TỔNG\s*KẾT\s*:\s*(\d+)\s*Skills?\s*\|\s*(\d+)\s*(?:Dự\s*án|Projects?)\s*\|\s*(\d+)\s*(?:Lỗi|Errors?)\s*\|\s*(\d+)\s*(?:Cảnh\s*báo|Warnings?)",
        combined,
        re.IGNORECASE,
    )
    if summary_match:
        return {
            "skills": int(summary_match.group(1)),
            "projects": int(summary_match.group(2)),
            "errors": int(summary_match.group(3)),
            "warnings": int(summary_match.group(4)),
        }

    skills = re.search(r"(\d+)\s+skills?", combined, re.IGNORECASE)
    projects = re.search(r"(\d+)\s+(?:projects?|dự\s*án)", combined, re.IGNORECASE)
    errors = re.search(r"(\d+)\s+(?:errors?|lỗi)", combined, re.IGNORECASE)
    warnings = re.search(r"(\d+)\s+(?:warnings?|cảnh\s*báo)", combined, re.IGNORECASE)

    def extract_val(match: re.Match | None) -> int:
        return int(match.group(1)) if match else 0

    return {
        "skills": extract_val(skills),
        "projects": extract_val(projects),
        "errors": extract_val(errors),
        "warnings": extract_val(warnings),
    }


def parse_doctor_output(stdout: str, stderr: str) -> dict[str, int]:

    """Count Docker containers if mentioned in hub_doctor output."""
    combined = stdout + "\n" + stderr
    match = (
        re.search(r"số\s+container\s+đang\s+chạy\s*:\s*(\d+)", combined, re.IGNORECASE)
        or re.search(r"(\d+)\s+(?:docker\s+)?containers?", combined, re.IGNORECASE)
        or re.search(r"containers?:\s*(\d+)", combined, re.IGNORECASE)
    )
    containers = int(match.group(1)) if match else 0
    return {"docker_containers": containers}


def parse_gemini_output(stdout: str) -> dict[str, int]:

    """Parse pool status metrics: total keys, ready keys ('SẴN SÀNG'), cooldown keys."""
    ready = 0
    cooldown = 0
    total = 0

    for line in stdout.splitlines():
        if not re.match(r"^\s*#\d+\s*\|", line):
            continue
        line_u = line.upper()
        total += 1
        if "SẴN SÀNG" in line_u or "READY" in line_u:
            ready += 1
        elif "COOLDOWN" in line_u or "CHỜ" in line_u or "COOLING" in line_u:
            cooldown += 1

    if total < (ready + cooldown):
        total = ready + cooldown

    return {
        "total_keys": total,
        "ready_keys": ready,
        "cooldown_keys": cooldown,
    }


def parse_sharded_context(stdout: str) -> dict[str, str | int]:
    """Parse JSON output from context_sharder.py --list --json for current_shard info."""
    try:
        raw = stdout.strip()
        json_start = raw.find("{")
        if json_start == -1:
            json_start = raw.find("[")
        data = json.loads(raw[json_start:] if json_start >= 0 else raw)
        current_shard = "unknown"
        skills_count = 0
        tokens_per_turn = 0

        if isinstance(data, dict):
            current_shard = (
                data.get("current_shard") or data.get("active_shard") or "default"
            )
            shards = data.get("shards", {})
            if isinstance(shards, dict) and current_shard in shards:
                shard_info = shards[current_shard]
                metrics = shard_info.get("metrics", {}) if isinstance(shard_info, dict) else {}
                skills_count = metrics.get(
                    "skills_count", shard_info.get("skills_count", len(shard_info.get("skills", [])))
                )
                tokens_per_turn = metrics.get("tokens_per_turn", shard_info.get("tokens_per_turn", 0))
            elif isinstance(shards, list):
                for s in shards:
                    if s.get("name") == current_shard or s.get("is_current"):
                        metrics = s.get("metrics", {}) if isinstance(s, dict) else {}
                        skills_count = metrics.get(
                            "skills_count", s.get("skills_count", len(s.get("skills", [])))
                        )
                        tokens_per_turn = metrics.get("tokens_per_turn", s.get("tokens_per_turn", 0))
                        break
        elif isinstance(data, list):
            for item in data:
                if item.get("is_current") or item.get("active"):
                    current_shard = item.get("name", "active")
                    metrics = item.get("metrics", {}) if isinstance(item, dict) else {}
                    skills_count = metrics.get(
                        "skills_count", item.get("skills_count", len(item.get("skills", [])))
                    )
                    tokens_per_turn = metrics.get("tokens_per_turn", item.get("tokens_per_turn", 0))
                    break

        return {
            "current_shard": str(current_shard),
            "skills_count": int(skills_count),
            "tokens_per_turn": int(tokens_per_turn),
        }
    except Exception:
        return {
            "current_shard": "unknown",
            "skills_count": 0,
            "tokens_per_turn": 0,
        }


def run_unit_tests(hub_dir: Path) -> tuple[int, dict[str, int | str]]:
    """Run python -m unittest discover -s tests -v with recursion guard."""
    tests_dir = hub_dir / "tests"
    if not tests_dir.is_dir():
        return 0, {"tests_run": 0, "status_detail": "no tests/ dir"}
    env = os.environ.copy()
    env["HUB_HEALTH_SKIP_TESTS"] = "1"
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir), "-v"],
            cwd=str(hub_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
            env=env,
        )
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        m = re.search(r"Ran\s+(\d+)\s+tests?", combined)
        tests_run = int(m.group(1)) if m else 0
        return proc.returncode, {"tests_run": tests_run}
    except Exception as e:
        return -1, {"tests_run": 0, "error": str(e)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Weekly Agent Health Report")
    parser.add_argument("--hub", type=str, help="Path to hub directory")
    parser.add_argument(
        "--json", action="store_true", help="Output compact JSON summary"
    )
    parser.add_argument(
        "--skip-tests", action="store_true", help="Skip running unittest suite"
    )
    args = parser.parse_args()

    hub_dir = get_hub_dir(args.hub)
    scripts_dir = hub_dir / "common" / "scripts"
    skip_tests = args.skip_tests or os.environ.get("HUB_HEALTH_SKIP_TESTS") == "1"
    start_ts = time.perf_counter()

    # Run independent checks in parallel while preserving fixed report ordering
    with ThreadPoolExecutor(max_workers=6) as executor:
        fut_sync = executor.submit(run_check, scripts_dir / "sync_rules.py", ["--check"])
        fut_val = executor.submit(run_check, scripts_dir / "validate_system.py", [])
        fut_doc = executor.submit(run_check, scripts_dir / "hub_doctor.py", [])
        fut_gem = executor.submit(run_check, scripts_dir / "gemini_offloader.py", ["--pool-status"])
        fut_ctx = executor.submit(
            run_check,
            scripts_dir / "context_sharder.py",
            ["--hub", str(hub_dir), "--list", "--json"],
        )
        fut_tests = None if skip_tests else executor.submit(run_unit_tests, hub_dir)

        code_sync, out_sync, err_sync = fut_sync.result()
        code_val, out_val, err_val = fut_val.result()
        code_doc, out_doc, err_doc = fut_doc.result()
        code_gem, out_gem, err_gem = fut_gem.result()
        code_ctx, out_ctx, err_ctx = fut_ctx.result()
        if fut_tests is None:
            code_tests, test_metrics = 0, {"tests_run": 0, "skipped": True}
        else:
            code_tests, test_metrics = fut_tests.result()

    elapsed_sec = round(time.perf_counter() - start_ts, 2)
    pass_sync = code_sync == 0
    pass_val = code_val == 0
    val_metrics = parse_validate_output(out_val, err_val)
    pass_doc = code_doc == 0
    doc_metrics = parse_doctor_output(out_doc, err_doc)
    gem_metrics = parse_gemini_output(out_gem)
    ctx_metrics = parse_sharded_context(out_ctx)
    pass_tests = True if skip_tests else (code_tests == 0)

    # Requirement 5: Exit code 0 if sync, validate, doctor, and unit tests all PASS
    overall_pass = pass_sync and pass_val and pass_doc and pass_tests

    if args.json:
        report_data = {
            "timestamp": datetime.datetime.now().isoformat(),
            "hub_dir": str(hub_dir),
            "elapsed_sec": elapsed_sec,
            "overall_status": "PASS" if overall_pass else "FAIL",
            "checks": {
                "sync_rules": {
                    "status": "PASS" if pass_sync else "FAIL",
                    "exit_code": code_sync,
                },
                "validate_system": {
                    "status": "PASS" if pass_val else "FAIL",
                    "exit_code": code_val,
                    "metrics": val_metrics,
                },
                "hub_doctor": {
                    "status": "PASS" if pass_doc else "FAIL",
                    "exit_code": code_doc,
                    "metrics": doc_metrics,
                },
                "gemini_offloader": {
                    "status": "PASS" if code_gem == 0 else "FAIL",
                    "exit_code": code_gem,
                    "metrics": gem_metrics,
                },
                "context_sharder": {
                    "status": "PASS" if code_ctx == 0 else "FAIL",
                    "exit_code": code_ctx,
                    "metrics": ctx_metrics,
                },
                "unit_tests": {
                    "status": "SKIP" if skip_tests else ("PASS" if pass_tests else "FAIL"),
                    "exit_code": code_tests,
                    "metrics": test_metrics,
                },
            },
        }
        output_str = json.dumps(report_data, ensure_ascii=False)
        print(sanitize_output(output_str))
    else:
        # Requirement 4: Markdown table strictly < 25 lines suitable for /schedule weekly cron
        test_status_str = "SKIP" if skip_tests else ("PASS" if pass_tests else "FAIL")
        test_detail_str = "Skipped (nested run)" if skip_tests else f"{test_metrics.get('tests_run', 0)} test cases"
        lines = [
            f"### 🏥 Weekly Agent Health Report (`{'PASS' if overall_pass else 'FAIL'}`)",
            f"**Hub:** `{hub_dir}` | **Elapsed:** `{elapsed_sec}s`",
            "",
            "| Check | Status | Metrics / Key Details |",
            "| :--- | :---: | :--- |",
            f"| Sync Rules | `{'PASS' if pass_sync else 'FAIL'}` | Exit code {code_sync} |",
            f"| System Validate | `{'PASS' if pass_val else 'FAIL'}` | Skills: {val_metrics['skills']}, Proj: {val_metrics['projects']}, Err: {val_metrics['errors']}, Warn: {val_metrics['warnings']} |",
            f"| Hub Doctor | `{'PASS' if pass_doc else 'FAIL'}` | Containers: {doc_metrics['docker_containers']} |",
            f"| Gemini Offloader | `{'PASS' if code_gem == 0 else 'FAIL'}` | Total: {gem_metrics['total_keys']}, Ready: {gem_metrics['ready_keys']}, Cooldown: {gem_metrics['cooldown_keys']} |",
            f"| Context Sharder | `{'PASS' if code_ctx == 0 else 'FAIL'}` | Shard: `{ctx_metrics['current_shard']}` ({ctx_metrics['skills_count']} skills, {ctx_metrics['tokens_per_turn']} tok/turn) |",
            f"| Unit Tests | `{test_status_str}` | {test_detail_str} |",
        ]
        md_output = "\n".join(lines)
        print(sanitize_output(md_output))

    sys.exit(0 if overall_pass else 1)


if __name__ == "__main__":
    main()