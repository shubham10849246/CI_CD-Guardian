import re
from typing import List, Dict

# Captures full test method like: com.demo.TestClass.testMethod
FAIL_PATTERN = re.compile(r"^\[ERROR\]\s+([a-zA-Z0-9_.$]+)\s+Time elapsed:.*<<<\s+FAILURE!", re.IGNORECASE)
ALT_FAIL_PATTERN = re.compile(r"^\[ERROR\]\s+([a-zA-Z0-9_.$]+):\d+.*", re.IGNORECASE)

def extract_failed_tests(maven_log: str) -> List[str]:
    if not maven_log:
        return []
    failed = []
    for line in maven_log.splitlines():
        m = FAIL_PATTERN.match(line.strip())
        if m:
            failed.append(m.group(1))
    # Deduplicate
    out = []
    seen = set()
    for t in failed:
        if t not in seen:
            out.append(t)
            seen.add(t)
    return out

def extract_overall_counts(maven_log: str) -> Dict[str, int]:
    # Best-effort parse: "Tests run: 12, Failures: 1, Errors: 0, Skipped: 0"
    counts = {"run": 0, "failures": 0, "errors": 0, "skipped": 0}
    if not maven_log:
        return counts
    for line in maven_log.splitlines():
        if "Tests run:" in line and "Failures:" in line:
            # naive extraction
            try:
                parts = line.replace("[INFO]", "").replace("[ERROR]", "").strip()
                # find numbers by keys
                for key in ["Tests run", "Failures", "Errors", "Skipped"]:
                    m = re.search(rf"{key}:\s*(\d+)", parts)
                    if m:
                        val = int(m.group(1))
                        if key == "Tests run":
                            counts["run"] = val
                        elif key == "Failures":
                            counts["failures"] = val
                        elif key == "Errors":
                            counts["errors"] = val
                        elif key == "Skipped":
                            counts["skipped"] = val
            except Exception:
                pass
    return counts

CLASS_PATTERN = re.compile(r"^\[INFO\]\s+Running\s+([a-zA-Z0-9_.$]+)\s*$", re.IGNORECASE)

def extract_running_classes(maven_log: str) -> List[str]:
    if not maven_log:
        return []
    classes = []
    for line in maven_log.splitlines():
        m = CLASS_PATTERN.match(line.strip())
        if m:
            classes.append(m.group(1))
    # Deduplicate
    out = []
    seen = set()
    for c in classes:
        if c not in seen:
            out.append(c)
            seen.add(c)
    return out
