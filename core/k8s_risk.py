from typing import List, Dict, Any, Tuple
import yaml

def _iter_docs(manifest_text: str):
    for doc in yaml.safe_load_all(manifest_text):
        if doc:
            yield doc

def assess_k8s_manifest(manifest_text: str) -> Tuple[int, List[Dict[str, Any]]]:
    """
    Returns (risk_score_0_to_100, findings[])
    """
    findings: List[Dict[str, Any]] = []
    score = 0

    for doc in _iter_docs(manifest_text):
        kind = doc.get("kind", "Unknown")
        metadata = doc.get("metadata", {}) or {}
        name = metadata.get("name", "unknown")

        # Only check workload-ish objects
        spec = doc.get("spec", {}) or {}
        template = spec.get("template", {}) or {}
        pod_spec = (template.get("spec", {}) or {}) if template else {}
        containers = pod_spec.get("containers", []) or []

        for c in containers:
            cname = c.get("name", "container")
            image = c.get("image", "")
            resources = c.get("resources", {})
            sc = c.get("securityContext", {}) or {}
            lprobe = c.get("livenessProbe")
            rprobe = c.get("readinessProbe")

            # 1) latest tag risk
            if ":latest" in image or (image and ":" not in image):
                score += 20
                findings.append({
                    "severity": "HIGH",
                    "object": f"{kind}/{name}:{cname}",
                    "issue": "Image tag is 'latest' or tag is missing.",
                    "recommendation": "Pin to an immutable version tag (e.g., demo-app:1.2.3) or digest."
                })

            # 2) Missing resources
            limits = (resources.get("limits") if isinstance(resources, dict) else None) or {}
            requests = (resources.get("requests") if isinstance(resources, dict) else None) or {}
            if not limits or not requests:
                score += 15
                findings.append({
                    "severity": "MEDIUM",
                    "object": f"{kind}/{name}:{cname}",
                    "issue": "CPU/Memory requests or limits are missing.",
                    "recommendation": "Set resources.requests and resources.limits to prevent noisy-neighbor issues."
                })

            # 3) Missing probes
            if not lprobe or not rprobe:
                score += 15
                findings.append({
                    "severity": "MEDIUM",
                    "object": f"{kind}/{name}:{cname}",
                    "issue": "Readiness/Liveness probes are missing.",
                    "recommendation": "Add readinessProbe and livenessProbe for safer rollouts and self-healing."
                })

            # 4) Privileged container risk
            if sc.get("privileged") is True:
                score += 25
                findings.append({
                    "severity": "HIGH",
                    "object": f"{kind}/{name}:{cname}",
                    "issue": "Container runs as privileged.",
                    "recommendation": "Avoid privileged unless absolutely required; use least privilege securityContext."
                })

            # 5) hostPath volumes (if present)
        # hostPath volume check at pod level
        volumes = pod_spec.get("volumes", []) or []
        for v in volumes:
            if isinstance(v, dict) and "hostPath" in v:
                score += 25
                findings.append({
                    "severity": "HIGH",
                    "object": f"{kind}/{name}",
                    "issue": "hostPath volume is used.",
                    "recommendation": "Avoid hostPath where possible; prefer PVC or managed storage."
                })

    # cap score
    score = min(100, score)
    return score, findings
