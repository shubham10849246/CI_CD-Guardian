from typing import Dict, Any

def to_markdown(meta: Dict[str, Any], analysis: Dict[str, Any]) -> str:
    lines = []
    lines.append("# CI/CD Guardian Report")
    lines.append("")
    lines.append("## Run Info")
    lines.append(f"- **Job:** {meta.get('job')}")
    lines.append(f"- **Build Number:** {meta.get('build_number')}")
    lines.append(f"- **Commit:** {meta.get('commit')}")
    lines.append(f"- **Branch:** {meta.get('branch')}")
    lines.append(f"- **Result:** {meta.get('result')}")
    lines.append(f"- **Build URL:** {meta.get('build_url')}")
    lines.append("")

    lines.append("## Summary")
    lines.append(f"- **Primary Category:** `{analysis.get('primary_category')}`")
    lines.append(f"- **Confidence:** `{analysis.get('confidence')}`")
    lines.append(f"- **Summary:** {analysis.get('primary_summary')}")
    lines.append("")

    lines.append("## Evidence (key log lines)")
    for e in analysis.get("evidence", []):
        src = e.get("source")
        ln = e.get("line")
        lines.append(f"- **{src}:** `{ln}`")
    lines.append("")

    lines.append("## Recommended Actions")
    for a in analysis.get("recommended_actions", []):
        lines.append(f"{a.get('step')}. **{a.get('action')}** — {a.get('reason')}")
    lines.append("")

    if analysis.get("missing_info"):
        lines.append("## Missing Info (to confirm root cause)")
        for m in analysis.get("missing_info", []):
            lines.append(f"- **Need:** {m.get('need')}")
            lines.append(f"  - **Why:** {m.get('why')}")
            lines.append(f"  - **Command:** `{m.get('example_command')}`")
        lines.append("")

    return "\n".join(lines)
