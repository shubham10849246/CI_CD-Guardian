import os
import smtplib
from email.message import EmailMessage
from typing import Dict, Any, Optional


def is_email_enabled() -> bool:
    return os.getenv("EMAIL_ENABLED", "false").lower() == "true"


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def build_email(meta: Dict[str, Any], analysis: Dict[str, Any], report_md: Optional[str] = None) -> EmailMessage:
    job = meta.get("job", "unknown")
    build_number = meta.get("build_number", "?")
    category = analysis.get("primary_category", "UNKNOWN")
    confidence = analysis.get("confidence", 0)
    build_url = meta.get("build_url", "")

    subject = f"[CI/CD Guardian] {category} - {job} #{build_number}"

    # Keep body compliance-friendly: summary + evidence + actions; NO raw logs
    lines = []
    lines.append("CI/CD Guardian Alert")
    lines.append("")
    lines.append(f"Job: {job}")
    lines.append(f"Build: {build_number}")
    lines.append(f"Category: {category} (confidence: {confidence})")
    if build_url:
        lines.append(f"Build URL: {build_url}")
    lines.append("")
    lines.append("Summary:")
    lines.append(analysis.get("primary_summary", ""))
    lines.append("")

    lines.append("Evidence (key log lines):")
    for e in analysis.get("evidence", [])[:6]:
        src = e.get("source", "")
        ln = e.get("line", "")
        lines.append(f"- {src}: {ln}")
    lines.append("")

    lines.append("Recommended Actions:")
    for a in analysis.get("recommended_actions", [])[:6]:
        step = a.get("step", "")
        action = a.get("action", "")
        reason = a.get("reason", "")
        lines.append(f"{step}. {action} — {reason}")

    body = "\n".join(lines)

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = _env("SMTP_FROM")
    msg["To"] = _env("SMTP_TO")
    msg.set_content(body)

    # Optional attachment: Markdown report (safe). Disabled by default unless report_md provided.
    if report_md:
        msg.add_attachment(report_md.encode("utf-8"), maintype="text", subtype="markdown", filename="guardian_report.md")

    return msg


def send_email(meta: Dict[str, Any], analysis: Dict[str, Any], report_md: Optional[str] = None) -> bool:
    """
    Sends email only if EMAIL_ENABLED=true and required SMTP settings exist.
    Returns True if sent, False if skipped.
    """
    if not is_email_enabled():
        return False

    host = _env("SMTP_HOST")
    port = int(_env("SMTP_PORT", "587") or "587")
    use_tls = _env("SMTP_USE_TLS", "true").lower() == "true"
    username = _env("SMTP_USERNAME")
    password = _env("SMTP_PASSWORD")
    sender = _env("SMTP_FROM")
    recipient = _env("SMTP_TO")

    # Safety checks: if missing essential config, skip instead of failing pipeline
    if not host or not sender or not recipient:
        return False

    msg = build_email(meta, analysis, report_md=report_md)

    if use_tls:
        # STARTTLS (common on 587)
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            if username and password:
                server.login(username, password)
            server.send_message(msg)
    else:
        # Plain SMTP (common on internal relay port 25)
        with smtplib.SMTP(host, port, timeout=15) as server:
            if username and password:
                server.login(username, password)
            server.send_message(msg)

    return True
