import os
import json
from datetime import datetime
from typing import Tuple

DEFAULT_STORAGE_DIR = "storage/results"

def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def build_run_id(meta: dict) -> str:
    job = meta.get("job", "unknown-job").replace("/", "_")
    build = str(meta.get("build_number", "0"))
    commit = meta.get("commit", "no-commit")
    ts = meta.get("timestamp") or datetime.utcnow().isoformat()
    safe_ts = ts.replace(":", "").replace(" ", "_")
    return f"{job}_b{build}_{commit}_{safe_ts}"

def save_artifacts(meta: dict, analysis_dict: dict, report_md: str, storage_dir: str = DEFAULT_STORAGE_DIR) -> Tuple[str, str, str]:
    run_id = build_run_id(meta)
    run_path = os.path.join(storage_dir, run_id)
    ensure_dir(run_path)

    json_path = os.path.join(run_path, "analysis.json")
    md_path = os.path.join(run_path, "report.md")
    meta_path = os.path.join(run_path, "meta.json")

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(analysis_dict, f, indent=2)

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(report_md)

    return run_id, json_path, md_path
