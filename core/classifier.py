from typing import Tuple, List
from parsers.common import extract_key_lines

def classify(meta: dict, maven_log: str = "", deploy_log: str = "", docker_log: str = "") -> Tuple[str, float, List[tuple], List[str]]:
    """
    Returns: (primary_category, confidence, evidence_pairs, secondary_issues)
    evidence_pairs: list of (source, line)
    """
    evidence = []
    secondary = []

    maven_keys = extract_key_lines(maven_log)
    deploy_keys = extract_key_lines(deploy_log)
    docker_keys = extract_key_lines(docker_log)

    # ---------------------------------------------------
    # 0) Explicit success / no failure case
    # ---------------------------------------------------
    meta_result = str(meta.get("result", "")).upper()
    if meta_result == "SUCCESS":
        # If logs clearly show success, treat as no-failure
        if "BUILD SUCCESS" in maven_log or (not deploy_log and not docker_log):
            evidence.append(("meta", f"Pipeline result is SUCCESS (build_number={meta.get('build_number')})"))
            if "BUILD SUCCESS" in maven_log:
                evidence.append(("maven", "[INFO] BUILD SUCCESS"))
            return "NO_FAILURE", 0.95, evidence, secondary

    # --- Maven patterns (failure) ---
    if "BUILD FAILURE" in maven_log or any("There are test failures" in l for l in maven_keys):
        # Distinguish test failure vs compilation/dependency
        if any("Tests run:" in l and "Failures:" in l for l in maven_log.splitlines()):
            cat = "TEST_FAILURE"
            conf = 0.88
        elif any("COMPILATION ERROR" in l for l in maven_log.splitlines()):
            cat = "MAVEN_COMPILATION"
            conf = 0.85
        elif any("Could not resolve dependencies" in l or "Could not find artifact" in l for l in maven_log.splitlines()):
            cat = "MAVEN_DEPENDENCY"
            conf = 0.85
        else:
            cat = "BUILD_TOOLING"
            conf = 0.65

        for l in maven_keys[:6]:
            evidence.append(("maven", l))
        return cat, conf, evidence, secondary

    # --- Kubernetes patterns (failure) ---
    if "ImagePullBackOff" in deploy_log:
        cat, conf = "K8S_IMAGE_PULL", 0.86
        for l in deploy_keys[:6]:
            evidence.append(("deploy", l))
        return cat, conf, evidence, secondary

    if "CrashLoopBackOff" in deploy_log:
        if "Liveness probe failed" in deploy_log or "Readiness probe failed" in deploy_log:
            cat, conf = "K8S_PROBE_FAIL", 0.84
        else:
            cat, conf = "K8S_CRASH_LOOP", 0.80
        for l in deploy_keys[:8]:
            evidence.append(("deploy", l))
        return cat, conf, evidence, secondary

    if "exceeded its progress deadline" in deploy_log:
        cat, conf = "K8S_CRASH_LOOP", 0.70
        for l in deploy_keys[:8]:
            evidence.append(("deploy", l))
        return cat, conf, evidence, secondary

    if "permission denied" in deploy_log or "Unauthorized" in deploy_log:
        cat, conf = "K8S_RBAC", 0.80
        for l in deploy_keys[:6]:
            evidence.append(("deploy", l))
        return cat, conf, evidence, secondary

    # --- Timeouts / OOM (generic) ---
    combined = (maven_log + "\n" + deploy_log + "\n" + docker_log)
    if "OutOfMemoryError" in combined or "Killed" in combined:
        cat, conf = "RESOURCE_OOM", 0.75
        for l in extract_key_lines(combined)[:6]:
            evidence.append(("meta", l))
        return cat, conf, evidence, secondary

    if "timeout" in combined or "timed out" in combined:
        cat, conf = "NETWORK_TIMEOUT", 0.60
        for l in extract_key_lines(combined)[:6]:
            evidence.append(("meta", l))
        return cat, conf, evidence, secondary

    # ---------------------------------------------------
    # If pipeline says SUCCESS but no explicit BUILD SUCCESS line, still treat as no-failure
    # ---------------------------------------------------
    if meta_result == "SUCCESS":
        evidence.append(("meta", f"Pipeline result is SUCCESS (build_number={meta.get('build_number')})"))
        return "NO_FAILURE", 0.90, evidence, secondary

    # Fallback (unknown failure)
    fallback_lines = deploy_keys or maven_keys or docker_keys
    for l in fallback_lines[:6]:
        evidence.append(("deploy" if deploy_keys else "maven" if maven_keys else "docker", l))
    return "UNKNOWN", 0.40, evidence, secondary
