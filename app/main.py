from fastapi import FastAPI, UploadFile, File, Request, HTTPException
from fastapi.responses import FileResponse
from fastapi.templating import Jinja2Templates
import json
import os
from pathlib import Path

from core.config import try_load_dotenv
from core.classifier import classify
from core.recommender import recommendations
from core.models import AnalysisResponse, EvidenceItem
from core.report import to_markdown
from core.storage import save_artifacts

from parsers.maven_tests import extract_failed_tests, extract_running_classes
from core.flaky import update_history, add_pass_events, compute_flaky, load_history
from core.k8s_risk import assess_k8s_manifest

try_load_dotenv()

app = FastAPI(title="CI/CD Guardian")
templates = Jinja2Templates(directory="templates")

BASE_RESULTS_DIR = Path(os.getenv("STORAGE_DIR", "storage/results")).resolve()


@app.get("/")
def ui(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
def health():
    return {"status": "ok", "service": "cicd-guardian"}


def _safe_run_id(run_id: str) -> str:
    # Prevent path traversal
    if not run_id or ".." in run_id or "/" in run_id or "\\" in run_id:
        raise HTTPException(status_code=400, detail="Invalid run_id")
    return run_id


@app.get("/results")
def list_results():
    if not BASE_RESULTS_DIR.exists():
        return {"runs": []}
    runs = sorted([p.name for p in BASE_RESULTS_DIR.iterdir() if p.is_dir()], reverse=True)
    return {"runs": runs[:50]}  # last 50


@app.get("/results/{run_id}/report")
def download_report(run_id: str):
    run_id = _safe_run_id(run_id)
    path = (BASE_RESULTS_DIR / run_id / "report.md").resolve()
    if not str(path).startswith(str(BASE_RESULTS_DIR)):
        raise HTTPException(status_code=400, detail="Invalid path")
    if not path.exists():
        raise HTTPException(status_code=404, detail="report not found")
    return FileResponse(path, media_type="text/markdown", filename="guardian_report.md")


@app.get("/results/{run_id}/analysis")
def download_analysis(run_id: str):
    run_id = _safe_run_id(run_id)
    path = (BASE_RESULTS_DIR / run_id / "analysis.json").resolve()
    if not str(path).startswith(str(BASE_RESULTS_DIR)):
        raise HTTPException(status_code=400, detail="Invalid path")
    if not path.exists():
        raise HTTPException(status_code=404, detail="analysis not found")
    return FileResponse(path, media_type="application/json", filename="guardian_analysis.json")


@app.post("/analyze", response_model=AnalysisResponse)
async def analyze(
    meta: UploadFile = File(...),
    maven_log: UploadFile = File(None),
    deploy_log: UploadFile = File(None),
    docker_log: UploadFile = File(None),
    k8s_manifest: UploadFile = File(None),
):
    # ---- Read inputs ----
    meta_bytes = await meta.read()
    meta_json = json.loads(meta_bytes.decode("utf-8"))

    maven_text = (await maven_log.read()).decode("utf-8", errors="ignore") if maven_log else ""
    deploy_text = (await deploy_log.read()).decode("utf-8", errors="ignore") if deploy_log else ""
    docker_text = (await docker_log.read()).decode("utf-8", errors="ignore") if docker_log else ""
    manifest_text = (await k8s_manifest.read()).decode("utf-8", errors="ignore") if k8s_manifest else ""

    # ---- Classify ----
    category, confidence, evidence_pairs, secondary = classify(
        meta_json, maven_log=maven_text, deploy_log=deploy_text, docker_log=docker_text
    )
    actions, missing = recommendations(category)

    # ---- Cleaner summary ----
    stage_info = meta_json.get("stages", {})
    if isinstance(stage_info, dict):
        stage_str = ", ".join([f"{k}={v}" for k, v in stage_info.items()])
    else:
        stage_str = str(stage_info)
    summary = f"{category} detected. Result={meta_json.get('result', 'UNKNOWN')}. Stages: {stage_str}."

    evidence = [EvidenceItem(source=s, line=l) for (s, l) in evidence_pairs]

    # ---- Insights ----
    insights = {}

    # Flaky tracking
    failed_tests = extract_failed_tests(maven_text)
    running_classes = extract_running_classes(maven_text)

    if failed_tests:
        update_history(meta_json, failed_tests)

    if str(meta_json.get("result", "")).upper() == "SUCCESS" and running_classes:
        add_pass_events(meta_json, running_classes)

    history = load_history()
    flaky = compute_flaky(history, min_total=3)
    if flaky:
        insights["flaky_tests_top"] = flaky

    # K8s manifest risk scan (optional)
    if manifest_text.strip():
        risk_score, findings = assess_k8s_manifest(manifest_text)
        insights["k8s_risk_score"] = risk_score
        insights["k8s_findings"] = findings

    # ---- Response ----
    response = AnalysisResponse(
        primary_category=category,
        confidence=round(float(confidence), 2),
        primary_summary=summary,
        secondary_issues=secondary,
        evidence=evidence,
        recommended_actions=actions,
        missing_info=missing,
        insights=insights if insights else None,
    )

    # ---- Store artifacts + attach run_id to insights ----
    analysis_dict = response.model_dump()
    report_md = to_markdown(meta_json, analysis_dict)
    run_id, json_path, md_path = save_artifacts(meta_json, analysis_dict, report_md, storage_dir=str(BASE_RESULTS_DIR))

    # Ensure insights exists and expose run_id for UI download links
    if response.insights is None:
        response.insights = {}
    response.insights["run_id"] = run_id

    return response
