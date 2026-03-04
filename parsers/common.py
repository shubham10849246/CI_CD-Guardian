import re
from typing import List

KEYWORDS = [
    "ERROR", "Error", "Exception", "FAILURE", "BUILD FAILURE", "Caused by",
    "CrashLoopBackOff", "ImagePullBackOff", "CreateContainerConfigError",
    "Liveness probe failed", "Readiness probe failed",
    "exceeded its progress deadline", "permission denied", "Unauthorized",
    "OutOfMemoryError", "Killed", "timeout", "timed out"
]

def extract_key_lines(text: str, max_lines: int = 30) -> List[str]:
    if not text:
        return []
    lines = text.splitlines()
    picked = []
    for ln in lines:
        if any(k in ln for k in KEYWORDS):
            picked.append(ln.strip())
    # If nothing picked, take tail (last 30 lines) as fallback
    if not picked:
        picked = [l.strip() for l in lines[-max_lines:]]
    # Deduplicate while keeping order
    seen = set()
    out = []
    for l in picked:
        if l and l not in seen:
            out.append(l)
            seen.add(l)
    return out[:max_lines]
