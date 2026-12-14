import json
import sys

if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def respond(decision="allow", reason=None):
    res = {"decision": decision}
    if reason:
        res["reason"] = reason
    print(json.dumps(res))
    sys.exit(0)


def extract_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from extract_strings(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from extract_strings(item)


def main():
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            respond("allow")
        data = json.loads(raw)
    except Exception:
        respond("allow")

    tool_call = data.get("toolCall") if isinstance(data, dict) else None
    if not isinstance(tool_call, dict):
        respond("allow")

    name = tool_call.get("name", "")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}

    if name == "run_command":
        cmd = str(args.get("CommandLine", ""))
        cmd_low = cmd.lower()
        if "git" in cmd_low:
            import re
            if re.search(r"\bgit\s+push\b.*?(?:--force|\s-f(?:\s|$))", cmd):
                respond("deny", "Force push is prohibited.")
            if re.search(r"\bgit\s+reset\s+--hard\b", cmd):
                respond("deny", "Hard reset is prohibited.")
            if re.search(r"\bgit\s+clean\b.*?(?:-[a-zA-Z]*f[a-zA-Z]*d|-[a-zA-Z]*d[a-zA-Z]*f|-f\s+-d|-d\s+-f)", cmd):
                respond("deny", "Destructive git clean (-fd/-fdx) is prohibited.")
            if ".env" in cmd_low and re.search(r"\bgit\s+add\b.*?(?:^|\s|/|\\)\.env(?!\.example)", cmd, re.IGNORECASE):
                respond("deny", "Staging .env files is prohibited.")
        if any(tok in cmd_low for tok in ("rm ", "rm\t", "remove-item", "ri ", "rd ", "rmdir ")):
            import re
            if re.search(r"\brm\s+(?:-[a-zA-Z]*r[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r|-r\s+-f|-f\s+-r|--recursive\s+--force|--force\s+--recursive)\b", cmd):
                respond("deny", "Destructive rm -rf command is prohibited.")
            if re.search(r"\b(?:remove-item|ri)\b.*?(?:(?:-recurse\b|-r\b).*?(?:-force\b|-fo\b)|(?:-force\b|-fo\b).*?(?:-recurse\b|-r\b))", cmd, re.IGNORECASE):
                respond("deny", "Destructive Remove-Item -Recurse -Force command is prohibited.")
            if re.search(r"\b(?:rd|rmdir)\b.*?(?:/s\b.*?/q\b|/q\b.*?/s\b)", cmd, re.IGNORECASE):
                respond("deny", "Destructive rd/rmdir /s /q command is prohibited.")

    elif name in ("write_file", "edit_file"):
        path = str(args.get("Path") or args.get("path") or "")
        if ".env" in path.lower():
            import re
            if re.search(r"(?:^|[/\\])\.env(?!\.example)", path, re.IGNORECASE):
                respond("deny", "Modifying .env files is prohibited.")

        text_content = []
        for key in ("Content", "Replacement", "Edits"):
            if key in args:
                text_content.extend(extract_strings(args[key]))

        combined_text = "\n".join(text_content)
        if any(tok in combined_text for tok in ("AIzaSy", "AQ.Ab8RN6", "sk-", "ghp_", "github_pat_", "dapi", "AKIA", "xox", "PRIVATE KEY")):
            import re
            secret_patterns = [
                r"AIzaSy[0-9A-Za-z_-]{20,}",
                r"AQ\.Ab8RN6[0-9A-Za-z._-]{20,}",
                r"sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}",
                r"ghp_[0-9A-Za-z]{20,}",
                r"github_pat_[A-Za-z0-9_]{20,}",
                r"dapi[a-f0-9]{32}",
                r"AKIA[0-9A-Z]{16}",
                r"xox[baprs]-[A-Za-z0-9-]{10,}",
                r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY",
            ]

            for pattern in secret_patterns:
                if re.search(pattern, combined_text):
                    respond("deny", "Content contains potential API secret or key.")

    respond("allow")


if __name__ == "__main__":
    main()