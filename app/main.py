from fastapi import FastAPI, UploadFile, File
import json
import os

from core.classifier import classify
from core.recommender import recommendations
from core.models import AnalysisResponse, EvidenceItem
from core.report import to_markdown
from core.storage import save_artifacts
from core.config import try_load_dotenv

from parsers.maven_tests import extract_failed_tests, extract_running_classes
from core.flaky import update_history, add_pass_events, compute_flaky, load_history
from core.k8s_risk import assess_k8s_manifest

try_load_dotenv()

app = FastAPI(title="CI/CD Guardian")

@app.get("/health")
def health():
    return {"status": "ok", "service": "cicd-guardian"}

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze(
    meta: UploadFile = File(...),
    maven_log: UploadFile = File(None),
    deploy_log: UploadFile = File(None),
    docker_log: UploadFile = File(None),
    k8s_manifest: UploadFile = File(None)  # optional: risk scan
):
    meta_bytes = await meta.read()
    meta_json = json.loads(meta_bytes.decode("utf-8"))

    maven_text = (await maven_log.read()).decode("utf-8", errors="ignore") if maven_log else ""
    deploy_text = (await deploy_log.read()).decode("utf-8", errors="ignore") if deploy_log else ""
    docker_text = (await docker_log.read()).decode("utf-8", errors="ignore") if docker_log else ""
    manifest_text = (await k8s_manifest.read()).decode("utf-8", errors="ignore") if k8s_manifest else ""

    category, confidence, evidence_pairs, secondary = classify(
        meta_json, maven_log=maven_text, deploy_log=deploy_text, docker_log=docker_text
    )

    actions, missing = recommendations(category)

    stage_info = meta_json.get("stages", {})
    summary = f"Detected failure category: {category}. Pipeline result: {meta_json.get('result', 'UNKNOWN')}. Stages: {stage_info}"

    evidence = [EvidenceItem(source=s, line=l) for (s, l) in evidence_pairs]

    # -------------------
    # Phase 4: Insights
    # -------------------
    insights = {}

    # Flaky test tracking
    failed_tests = extract_failed_tests(maven_text)
    running_classes = extract_running_classes(maven_text)

    # Update failure history
    if failed_tests:
        update_history(meta_json, failed_tests)

    # Update pass history when build succeeded (class-level marker)
    if str(meta_json.get("result", "")).upper() == "SUCCESS" and running_classes:
        add_pass_events(meta_json, running_classes)

    # Compute flaky list from history
    history = load_history()
    flaky = compute_flaky(history, min_total=3)
    if flaky:
        insights["flaky_tests_top"] = flaky

    # K8s manifest risk scan (optional)
    if manifest_text.strip():
        risk_score, findings = assess_k8s_manifest(manifest_text)
        insights["k8s_risk_score"] = risk_score
        insights["k8s_findings"] = findings

    response = AnalysisResponse(
        primary_category=category,
        confidence=round(float(confidence), 2),
        primary_summary=summary,
        secondary_issues=secondary,
        evidence=evidence,
        recommended_actions=actions,
        missing_info=missing,
        insights=insights if insights else None
    )

    # Save report + artifacts (still local)
    analysis_dict = response.model_dump()
    report_md = to_markdown(meta_json, analysis_dict)
    storage_dir = os.getenv("STORAGE_DIR", "storage/results")
    save_artifacts(meta_json, analysis_dict, report_md, storage_dir=storage_dir)

    return response
