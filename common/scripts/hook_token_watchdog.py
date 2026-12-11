import json
import os
import sys

def main():
    try:
        # 1) Reconfigure stdin and stdout to utf-8 safely
        if hasattr(sys.stdin, "reconfigure"):
            sys.stdin.reconfigure(encoding="utf-8")
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")

        # 2) Read JSON from stdin. Wrap everything in try/except so any unexpected error prints {} and exits 0.
        try:
            raw_input = sys.stdin.read()
            if not raw_input.strip():
                print("{}")
                sys.exit(0)
            payload = json.loads(raw_input)
        except Exception:
            print("{}")
            sys.exit(0)

        # 3) Check invocationNum (default 0 if missing): if invocationNum != 0, print {} and exit 0.
        invocation_num = payload.get("invocationNum", 0)
        if invocation_num != 0:
            print("{}")
            sys.exit(0)

        # 4) Read transcriptPath from payload (camelCase). If missing or file does not exist, print {} and exit 0.
        transcript_path = payload.get("transcriptPath")
        if not transcript_path or not os.path.exists(transcript_path):
            print("{}")
            sys.exit(0)

        # 5) Get file size in bytes. Define thresholds. Estimate tokens.
        try:
            size_bytes = os.path.getsize(transcript_path)
        except Exception:
            print("{}")
            sys.exit(0)

        WARN_BYTES = 400 * 1024  # 100k tokens
        CRIT_BYTES = 480 * 1024  # 120k tokens
        
        if size_bytes < WARN_BYTES:
            current_bucket = None
        elif size_bytes < CRIT_BYTES:
            current_bucket = "100k"
        else:
            current_bucket = "120k"

        # 6) Debounce using state file at artifactDirectoryPath/scratch/.token_watchdog_state.json
        artifact_dir = payload.get("artifactDirectoryPath")
        conversation_id = payload.get("conversationId")

        if artifact_dir and conversation_id:
            scratch_dir = os.path.join(artifact_dir, "scratch")
            state_file_path = os.path.join(scratch_dir, ".token_watchdog_state.json")

            state_data = {}
            try:
                if os.path.exists(state_file_path):
                    with open(state_file_path, "r", encoding="utf-8") as f:
                        state_data = json.load(f)
            except Exception:
                state_data = {}

            if current_bucket is None:
                if conversation_id in state_data:
                    del state_data[conversation_id]
                    try:
                        os.makedirs(scratch_dir, exist_ok=True)
                        with open(state_file_path, "w", encoding="utf-8") as f:
                            json.dump(state_data, f)
                    except Exception:
                        pass
                print("{}")
                sys.exit(0)

            recorded_bucket = state_data.get(conversation_id)
            if recorded_bucket == current_bucket:
                print("{}")
                sys.exit(0)

            # Update state file safely
            state_data[conversation_id] = current_bucket
            try:
                os.makedirs(scratch_dir, exist_ok=True)
                with open(state_file_path, "w", encoding="utf-8") as f:
                    json.dump(state_data, f)
            except Exception:
                pass
        else:
            if current_bucket is None:
                print("{}")
                sys.exit(0)

        # Estimate metrics for message
        est_tokens = size_bytes // 4
        est_k_tokens = est_tokens // 1000
        size_kb = size_bytes // 1024

        if current_bucket == "120k":
            warning_text = (
                f"[CẢNH BÁO KHẨN CẤP] Ngữ cảnh đã đạt khoảng {est_k_tokens}k tokens (~{size_kb} KB), "
                "gần chạm giới hạn 120k tokens! Vui lòng thực hiện lệnh /compact ngay lập tức "
                "hoặc mở phiên làm việc mới để tránh mất dữ liệu hoặc lỗi."
            )
        else:
            warning_text = (
                f"[CẢNH BÁO] Ngữ cảnh hiện tại khoảng {est_k_tokens}k tokens (~{size_kb} KB). "
                "Hãy cân nhắc sử dụng lệnh /compact hoặc chuẩn bị mở phiên làm việc mới trước khi đạt 120k tokens."
            )

        result = {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": warning_text
                    }
                }
            ],
            "terminationBehavior": ""
        }

        print(json.dumps(result, ensure_ascii=False))
        sys.exit(0)

    except Exception:
        print("{}")
        sys.exit(0)

if __name__ == "__main__":
    main()