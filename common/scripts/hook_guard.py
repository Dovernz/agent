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
        if "git" in cmd:
            import re
            if re.search(r"\bgit\s+push\b.*?(?:--force|\s-f(?:\s|$))", cmd):
                respond("deny", "Force push is prohibited.")
            if re.search(r"\bgit\s+reset\s+--hard\b", cmd):
                respond("deny", "Hard reset is prohibited.")
            if ".env" in cmd and re.search(r"\bgit\s+add\b.*?(?:^|\s|/|\\)\.env(?!\.example)", cmd):
                respond("deny", "Staging .env files is prohibited.")

    elif name in ("write_file", "edit_file"):
        path = str(args.get("Path", ""))
        if ".env" in path:
            import re
            if re.search(r"(?:^|[/\\])\.env(?!\.example)", path):
                respond("deny", "Modifying .env files is prohibited.")

        text_content = []
        for key in ("Content", "Replacement", "Edits"):
            if key in args:
                text_content.extend(extract_strings(args[key]))

        combined_text = "\n".join(text_content)
        if any(tok in combined_text for tok in ("AIzaSy", "AQ.Ab8RN6", "sk-", "ghp_", "PRIVATE KEY")):
            import re
            secret_patterns = [
                r"AIzaSy[0-9A-Za-z_-]{20,}",
                r"AQ\.Ab8RN6[0-9A-Za-z._-]{20,}",
                r"sk-[0-9A-Za-z]{20,}",
                r"ghp_[0-9A-Za-z]{20,}",
                r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY",
            ]

            for pattern in secret_patterns:
                if re.search(pattern, combined_text):
                    respond("deny", "Content contains potential API secret or key.")

    respond("allow")


if __name__ == "__main__":
    main()