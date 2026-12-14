import json
import os
import sys

# Reconfigure stdin and stdout to utf-8 safely
if hasattr(sys.stdin, "reconfigure"):
    try:
        sys.stdin.reconfigure(encoding="utf-8")
    except Exception:
        pass

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main():
    try:
        # Read JSON from stdin
        raw_input = sys.stdin.read()
        if not raw_input.strip():
            print("{}")
            sys.exit(0)

        payload = json.loads(raw_input)
        if not isinstance(payload, dict):
            print("{}")
            sys.exit(0)

        # If payload has a non-empty error key, exit 0
        if payload.get("error"):
            print("{}")
            sys.exit(0)

        # Extract toolCall
        tool_call = payload.get("toolCall")
        if not isinstance(tool_call, dict):
            print("{}")
            sys.exit(0)

        tool_name = tool_call.get("name")
        if tool_name not in ("write_file", "edit_file"):
            print("{}")
            sys.exit(0)

        args = tool_call.get("args")
        if not isinstance(args, dict):
            print("{}")
            sys.exit(0)

        # Check Path or path
        file_path = args.get("Path") or args.get("path")
        if not file_path or not isinstance(file_path, str):
            print("{}")
            sys.exit(0)

        # Only run if path ends with .py (case-insensitive) and os.path.isfile(path)
        if not file_path.lower().endswith(".py"):
            print("{}")
            sys.exit(0)

        if not os.path.isfile(file_path):
            print("{}")
            sys.exit(0)

        # Read file bytes
        try:
            with open(file_path, "rb") as f:
                source_bytes = f.read()
        except Exception:
            print("{}")
            sys.exit(0)

        # Run built-in compile in-memory (allow top-level await for run_workflow scripts)
        import ast
        flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT if "workflows" in os.path.normpath(file_path).lower().split(os.sep) else 0
        try:
            compile(source_bytes, file_path, "exec", flags=flags)
        except (SyntaxError, ValueError) as e:
            line_no = getattr(e, "lineno", "unknown")
            msg = getattr(e, "msg", str(e))
            warning_msg = (
                f"SyntaxError in {file_path} at line {line_no}: {msg}. "
                "Please fix this syntax error immediately."
            )
            output = {"overwriteResult": warning_msg}
            print(json.dumps(output, ensure_ascii=False))
            sys.exit(0)

        # On valid syntax, print {}
        print("{}")
        sys.exit(0)

    except Exception:
        # Fail-safe: any unexpected error prints empty JSON object {} and exits 0
        print("{}")
        sys.exit(0)


if __name__ == "__main__":
    main()