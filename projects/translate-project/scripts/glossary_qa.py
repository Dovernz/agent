#!/usr/bin/env python3
import os
import sys
import re
import json
import csv
import argparse
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Union, Any

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

@dataclass
class QAError:
    file: str
    line: Optional[int]
    type: str
    message: str
    context: Optional[str] = None

class GlossaryQA:
    def __init__(self, glossary_path: Optional[str] = None):
        self.glossary: Dict[str, str] = {}
        if glossary_path:
            self._load_glossary(glossary_path)
        
        self.errors: List[QAError] = []

    def _load_glossary(self, path: str):
        p = Path(path)
        try:
            if p.suffix.lower() == '.json':
                with open(p, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        self.glossary = data
                    elif isinstance(data, list):
                        # Assume list of {source: "", target: ""}
                        for item in data:
                            self.glossary[item.get('source', '')] = item.get('target', '')
            elif p.suffix.lower() == '.csv':
                with open(p, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    for row in reader:
                        if len(row) >= 2:
                            self.glossary[row[0].strip()] = row[1].strip()
        except Exception as e:
            print(f"Error loading glossary: {e}", file=sys.stderr)

    def log_error(self, file: str, type: str, message: str, line: int = None, context: str = None):
        self.errors.append(QAError(file, line, type, message, context))

    def parse_srt(self, content: str):
        # Regex for SRT blocks: Index, Timestamp, Text
        pattern = re.compile(r'(\d+)\n(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\n([\s\S]*?)(?:\n\n|\Z)')
        return pattern.findall(content)

    def validate_srt_structure(self, file_path: Path, content: str):
        blocks = self.parse_srt(content)
        if not blocks:
            # Check if file is empty or just badly formatted
            if content.strip():
                self.log_error(str(file_path), "SRT_FORMAT", "No valid SRT blocks found. Check line endings and timestamp format.")
            return []

        last_end_time = None
        expected_index = 1

        for idx_str, start_str, end_str, text in blocks:
            idx = int(idx_str)
            
            # 1. Sequential Index
            if idx != expected_index:
                self.log_error(str(file_path), "SRT_INDEX", f"Non-sequential index: expected {expected_index}, got {idx}", line=idx)
            
            # 2. Timestamp Logic
            try:
                start_dt = datetime.strptime(start_str, "%H:%M:%S,%f")
                end_dt = datetime.strptime(end_str, "%H:%M:%S,%f")
                
                if start_dt >= end_dt:
                    self.log_error(str(file_path), "SRT_TIME", f"Start time {start_str} >= End time {end_str}", line=idx)
                
                if last_end_time and start_dt < last_end_time:
                    self.log_error(str(file_path), "SRT_OVERLAP", f"Overlap detected with previous block at {start_str}", line=idx)
                
                last_end_time = end_dt
            except ValueError as e:
                self.log_error(str(file_path), "SRT_TIME_FORMAT", f"Invalid timestamp format: {e}", line=idx)

            # 3. Empty Blocks
            if not text.strip():
                self.log_error(str(file_path), "SRT_EMPTY", "Empty subtitle text block", line=idx)

            expected_index += 1
        
        return blocks

    def check_untranslated(self, file_path: Path, target_text: str, source_text: str):
        """Detects lines that are identical to source, ignoring numbers and punctuation."""
        def clean(s: str):
            return re.sub(r'[^\w\s]', '', s).strip()

        target_lines = target_text.splitlines()
        source_lines = source_text.splitlines()

        # Basic line-by-line comparison for .md and .txt
        # For .srt, this is more complex, but we'll treat them as raw lines for generic detection
        for i, (t, s) in enumerate(zip(target_lines, source_lines)):
            t_clean = clean(t)
            s_clean = clean(s)
            
            # Ignore lines that are just numbers (like SRT indices) or empty
            if not t_clean or t_clean.isdigit():
                continue
                
            if t_clean == s_clean and len(t_clean) > 1:
                self.log_error(str(file_path), "UNTRANSLATED", "Line matches source exactly", line=i+1, context=t[:50])

    def check_glossary_consistency(self, file_path: Path, target_content: str, source_content: Optional[str] = None):
        if not self.glossary:
            return

        for src_term, tgt_term in self.glossary.items():
            # If source content is provided, only flag if src_term is in source but tgt_term is NOT in target
            if source_content:
                if src_term.lower() in source_content.lower():
                    if tgt_term.lower() not in target_content.lower():
                        self.log_error(str(file_path), "GLOSSARY", f"Missing glossary term: '{src_term}' -> '{tgt_term}'")
            else:
                # If no source provided, flag if src_term still exists in target (potential untranslated term)
                if src_term.lower() in target_content.lower():
                    self.log_error(str(file_path), "GLOSSARY_STALE", f"Source term '{src_term}' found in target. Expected '{tgt_term}'", context=src_term)

    def run(self, target_path: str, source_path: Optional[str] = None):
        target = Path(target_path)
        files = list(target.rglob('*')) if target.is_dir() else [target]
        
        source_map = {}
        if source_path:
            s_path = Path(source_path)
            if s_path.is_dir():
                for f in s_path.rglob('*'):
                    source_map[f.name] = f
            else:
                source_map[target.name] = s_path

        for f_path in files:
            if f_path.suffix.lower() not in ['.srt', '.md', '.txt']:
                continue

            try:
                with open(f_path, 'r', encoding='utf-8') as f:
                    target_content = f.read()
                
                source_content = None
                if f_path.name in source_map:
                    with open(source_map[f_path.name], 'r', encoding='utf-8') as f:
                        source_content = f.read()

                # 1. SRT Specific Checks
                if f_path.suffix.lower() == '.srt':
                    self.validate_srt_structure(f_path, target_content)

                # 2. Untranslated Checks
                if source_content:
                    self.check_untranslated(f_path, target_content, source_content)

                # 3. Glossary Checks
                self.check_glossary_consistency(f_path, target_content, source_content)

            except Exception as e:
                self.log_error(str(f_path), "FILE_ERROR", str(e))

def main():
    parser = argparse.ArgumentParser(description="Glossary and QA Validator for translated files.")
    parser.add_argument("target", help="Path to translated file or directory")
    parser.add_argument("--glossary", help="Path to glossary file (JSON or CSV)")
    parser.add_argument("--source", help="Path to original source file or directory for comparison")
    parser.add_argument("--json", action="store_true", help="Output results in compact JSON format")
    
    args = parser.parse_args()

    qa = GlossaryQA(args.glossary)
    qa.run(args.target, args.source)

    if args.json:
        print(json.dumps([asdict(e) for e in qa.errors], ensure_ascii=False))
    else:
        if not qa.errors:
            print("✅ No issues found.")
        else:
            current_file = ""
            for err in qa.errors:
                if err.file != current_file:
                    print(f"\n📄 File: {err.file}")
                    current_file = err.file
                line_info = f"Line {err.line}: " if err.line else ""
                print(f"  [{err.type}] {line_info}{err.message}")
                if err.context:
                    print(f"    Context: {err.context}")
            
            print(f"\nTotal errors found: {len(qa.errors)}")

    sys.exit(0 if not qa.errors else 1)

if __name__ == "__main__":
    main()