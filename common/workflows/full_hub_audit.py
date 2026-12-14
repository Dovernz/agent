from pathlib import Path
import os
from datetime import datetime

# 1. Discover Projects
phase('Discover Projects')
hub_base = Path(args.get('hub_path', WORKSPACES[0] if WORKSPACES else r'D:\Thành\Agent'))
projects_root = hub_base / 'projects'

if not projects_root.exists():
    log(f"Error: Projects directory not found at {projects_root}")
    project_dirs = []
else:
    # Filter: directories only, exclude starting with _ or .
    all_dirs = [
        p for p in projects_root.iterdir() 
        if p.is_dir() and not p.name.startswith(('_', '.'))
    ]
    
    # Optional filter from args
    filter_list = args.get('projects')
    if filter_list:
        project_dirs = [p for p in all_dirs if p.name in filter_list]
    else:
        project_dirs = all_dirs

log(f"Discovered {len(project_dirs)} projects: {[p.name for p in project_dirs]}")

# 2. Parallel Project Audit
phase('Parallel Project Audit')
model = args.get('model', 'flash_lite')

async def audit_project(p: Path):
    """Worker function to analyze a single project directory."""
    # Gather file metadata for the agent
    files_info = []
    checkpoint_path = None
    
    # Check for checkpoint files
    cp_options = [p / 'knowledge' / 'checkpoint.md', p / 'checkpoint.md']
    found_cp = next((f for f in cp_options if f.exists()), None)
    
    checkpoint_status = 'MISSING'
    if found_cp:
        mtime = datetime.fromtimestamp(found_cp.stat().st_mtime)
        days_old = (datetime.now() - mtime).days
        checkpoint_status = 'OK' if days_old < 7 else 'STALE'
        checkpoint_path = found_cp

    # Scan for rule files and SKILL.md to check token hotspots and drift
    rule_content_snippet = ""
    hotspots = []
    
    for root, _, files in os.walk(p):
        for file in files:
            if file.endswith('.md'):
                f_path = Path(root) / file
                try:
                    lines = f_path.read_text(encoding='utf-8').splitlines()
                    line_count = len(lines)
                    
                    # Token Hotspot check (> 200 lines)
                    if line_count > 200:
                        hotspots.append(f"{file} ({line_count} lines)")
                    
                    # Capture rule content for drift analysis
                    if 'rule' in file.lower() or 'skill' in file.lower():
                        rule_content_snippet += f"\n--- File: {file} ---\n" + "\n".join(lines[:100]) # First 100 lines
                except Exception:
                    continue

    audit_schema = {
        "type": "object",
        "properties": {
            "project": {"type": "string"},
            "checkpoint_status": {"type": "string", "enum": ["OK", "STALE", "MISSING"]},
            "rule_drift": {"type": "array", "items": {"type": "string"}},
            "token_hotspots": {"type": "array", "items": {"type": "string"}},
            "health": {"type": "string", "enum": ["GREEN", "YELLOW", "RED"]},
        },
        "required": ["project", "checkpoint_status", "rule_drift", "token_hotspots", "health"],
    }

    # Invoke Agent for qualitative analysis
    audit_result = await agent(
        prompt=f"""Perform a structural audit for project: {p.name}
Context:
- Files found: {[f.name for f in p.glob('**/*.md')]}
- Checkpoint Status: {checkpoint_status}
- Token Hotspots (>200 lines): {hotspots}
- Rule Snippets: {rule_content_snippet}

Analyze for:
1. Rule Drift: Check deprecated role names, missing rules/skills structure, or conflicts with Global Rule 16 (Gemini API Offload), Rule 19 (Zero-Execution), Rule 22 (Fluid Responsive).
2. Health: GREEN (clean), YELLOW (minor drift/stale), RED (missing checkpoint/major drift).
""",
        schema=audit_schema,
        role=f'Audit {p.name}',
        model=model
    )
    
    return audit_result

# Execute parallel audit
results = await parallel(project_dirs, audit_project)

# 3. Executive Summary
phase('Executive Summary')

# Aggregate stats
stats = {'GREEN': 0, 'YELLOW': 0, 'RED': 0}
table_rows = ["| Project | Health | Checkpoint | Hotspots | Drift? |", "| :--- | :--- | :--- | :--- | :--- |"]

for res in results:
    h = res.get('health', 'RED')
    stats[h] += 1
    
    # Format row
    drift_summary = "Yes" if res.get('rule_drift') else "No"
    hotspot_summary = len(res.get('token_hotspots', []))
    table_rows.append(f"| {res['project']} | {h} | {res['checkpoint_status']} | {hotspot_summary} | {drift_summary} |")

# Top 3 Action Items logic
action_items = []
red_projects = [r['project'] for r in results if r['health'] == 'RED']
stale_checkpoints = [r['project'] for r in results if r['checkpoint_status'] == 'STALE']
large_files = [f"{r['project']}:{r['token_hotspots'][0]}" for r in results if r.get('token_hotspots')]

if red_projects: action_items.append(f"Fix critical drift/missing files in: {', '.join(red_projects[:2])}")
if stale_checkpoints: action_items.append(f"Refresh stale checkpoints in: {', '.join(stale_checkpoints[:2])}")
if large_files: action_items.append(f"Refactor large files (Rule 19): {', '.join(large_files[:2])}")

# Final Output Construction
summary_md = f"""
### Hub Audit Results ({datetime.now().strftime('%Y-%m-%d')})
**Summary:** {stats['GREEN']} Green, {stats['YELLOW']} Yellow, {stats['RED']} Red

{chr(10).join(table_rows[:18])}

**Top Action Items:**
1. {action_items[0] if len(action_items) > 0 else "No immediate actions."}
2. {action_items[1] if len(action_items) > 1 else "Maintain current standards."}
3. {action_items[2] if len(action_items) > 2 else "Monitor token growth."}
"""

log(summary_md)
print(summary_md)