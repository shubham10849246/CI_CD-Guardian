import os
import httpx
from typing import Dict, Any

def webhook_url() -> str:
    return os.getenv("SLACK_WEBHOOK_URL") or os.getenv("TEAMS_WEBHOOK_URL") or ""

def build_message(meta: Dict[str, Any], analysis: Dict[str, Any]) -> Dict[str, Any]:
    # Slack & Teams both accept simple JSON payloads (Teams via connector webhook also works with text)
    job = meta.get("job", "unknown")
    build = meta.get("build_number", "?")
    url = meta.get("build_url", "")
    category = analysis.get("primary_category", "UNKNOWN")
    confidence = analysis.get("confidence", 0)
    summary = analysis.get("primary_summary", "")

    text = (
        f"CI/CD Guardian 🚨\n"
        f"Job: {job} | Build: {build}\n"
        f"Category: {category} (conf: {confidence})\n"
        f"Summary: {summary}\n"
        f"Link: {url}"
    )

    return {"text": text}

async def notify(meta: Dict[str, Any], analysis: Dict[str, Any]) -> bool:
    url = webhook_url()
    if not url:
        return False

    payload = build_message(meta, analysis)
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
    return True
