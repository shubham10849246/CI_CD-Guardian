import json
import os
from typing import Dict, Any, List

HISTORY_PATH_DEFAULT = "storage/flaky_history.json"

def load_history(path: str = HISTORY_PATH_DEFAULT) -> Dict[str, Any]:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_history(history: Dict[str, Any], path: str = HISTORY_PATH_DEFAULT) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

def _ensure(history: Dict[str, Any], key: str, job: str, build: str) -> None:
    if key not in history:
        history[key] = {"passes": 0, "fails": 0, "last_job": job, "last_build": build}

def _parent_class(test_id: str) -> str:
    # Converts com.demo.Class.method -> com.demo.Class
    if "." in test_id:
        parts = test_id.split(".")
        if len(parts) >= 2:
            return ".".join(parts[:-1])
    return test_id

def update_history(meta: Dict[str, Any], failed_tests: List[str], history_path: str = HISTORY_PATH_DEFAULT) -> Dict[str, Any]:
    """
    Records failures for:
      - failing method (if method exists in string)
      - parent class (derived)
    This makes flakiness detectable even when passes are only known at class level.
    """
    history = load_history(history_path)
    build = str(meta.get("build_number", "0"))
    job = meta.get("job", "unknown")

    for t in failed_tests:
        # method-level fail
        _ensure(history, t, job, build)
        history[t]["fails"] += 1
        history[t]["last_job"] = job
        history[t]["last_build"] = build

        # class-level fail (important)
        cls = _parent_class(t)
        _ensure(history, cls, job, build)
        history[cls]["fails"] += 1
        history[cls]["last_job"] = job
        history[cls]["last_build"] = build

    save_history(history, history_path)
    return history

def add_pass_events(meta: Dict[str, Any], test_identifiers: List[str], history_path: str = HISTORY_PATH_DEFAULT) -> Dict[str, Any]:
    history = load_history(history_path)
    build = str(meta.get("build_number", "0"))
    job = meta.get("job", "unknown")
    for t in test_identifiers:
        _ensure(history, t, job, build)
        history[t]["passes"] += 1
        history[t]["last_job"] = job
        history[t]["last_build"] = build
    save_history(history, history_path)
    return history

def compute_flaky(history: Dict[str, Any], min_total: int = 3) -> List[Dict[str, Any]]:
    flaky = []
    for test, stats in history.items():
        p = int(stats.get("passes", 0))
        f = int(stats.get("fails", 0))
        total = p + f
        if total < min_total:
            continue
        if p > 0 and f > 0:
            fail_rate = round(f / total, 2)
            flaky.append({
                "test": test,
                "passes": p,
                "fails": f,
                "total": total,
                "fail_rate": fail_rate,
                "last_job": stats.get("last_job"),
                "last_build": stats.get("last_build")
            })
    flaky.sort(key=lambda x: x["fail_rate"], reverse=True)
    return flaky[:10]
