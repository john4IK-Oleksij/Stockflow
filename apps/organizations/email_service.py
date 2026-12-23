"""Brevo HTTP API email sender and lightweight PDF onboarding sheet generator."""

from __future__ import annotations

import base64
import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)


def _pdf_escape(text: str) -> str:
    ascii_text = text.encode("ascii", errors="replace").decode("ascii")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_invite_pdf_bytes(
    *,
    organization_name: str,
    email: str,
    role: str,
    invite_url: str,
) -> bytes:
    """Generate a lightweight, valid PDF 1.4 onboarding memo without system dependencies."""
    lines = [
        "StockFlow - Employee Onboarding / Zaproszenie",
        "------------------------------------------------------------",
        f"Company / Firma: {organization_name}",
        f"Account / E-mail: {email}",
        f"Assigned Role / Rola: {role}",
        "Validity / Waznosc linku: 15 minutes / 15 minut",
        "------------------------------------------------------------",
        "1. Open the activation link below within 15 minutes.",
        "2. Set your own strong password (min 8 characters).",
        "3. You will be signed in directly to your company workspace.",
        "------------------------------------------------------------",
        f"Activation URL: {invite_url}",
    ]
    text_cmds = ["BT", "/F1 11 Tf", "50 760 Td", "18 TL"]
    for idx, line in enumerate(lines):
        escaped = _pdf_escape(line)
        text_cmds.append(f"({escaped}) Tj" if idx == 0 else f"T* ({escaped}) Tj")
    text_cmds.append("ET")
    stream = "\n".join(text_cmds).encode("ascii")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        ),
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        (
            f"5 0 obj << /Length {len(stream)} >> stream\n".encode("ascii")
            + stream
            + b"\nendstream endobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(pdf)


def send_invite_email_via_brevo(
    *,
    to_email: str,
    full_name: str,
    organization_name: str,
    organization_slug: str,
    role: str,
    invite_url: str,
) -> bool:
    """Send bilingual (PL + UK) HTML invite email with PDF attachment via Brevo HTTP API.

    Returns True if sent via Brevo, False if BREVO_API_KEY is not configured or delivery failed.
    """
    api_key = os.environ.get("BREVO_API_KEY", "").strip()
    sender_email = os.environ.get("DEFAULT_FROM_EMAIL", "").strip()
    sender_name = os.environ.get("DEFAULT_FROM_NAME", "StockFlow").strip()

    if not api_key or not sender_email:
        logger.info(
            "Brevo not configured (BREVO_API_KEY/DEFAULT_FROM_EMAIL missing); "
            "skipping email delivery for %s",
            to_email,
        )
        return False

    pdf_bytes = build_invite_pdf_bytes(
        organization_name=organization_name,
        email=to_email,
        role=role,
        invite_url=invite_url,
    )
    pdf_b64 = base64.b64encode(pdf_bytes).decode("ascii")

    html_content = (
        '<div style="font-family:Arial,sans-serif;max-width:600px;'
        'margin:0 auto;padding:24px;color:#0f172a;">'
        '<h2 style="color:#109963;margin-top:0;">'
        "StockFlow — Zaproszenie / Запрошення</h2>"
        f"<p><strong>[PL]</strong> Zostałeś zaproszony do firmy "
        f"<strong>{organization_name}</strong> z rolą <strong>{role}</strong>. "
        "Link jest ważny przez <strong>15 minut</strong>.</p>"
        f"<p><strong>[UK]</strong> Вас запрошено до компанії "
        f"<strong>{organization_name}</strong> із роллю <strong>{role}</strong>. "
        "Посилання дійсне протягом <strong>15 хвилин</strong>.</p>"
        '<p style="margin:24px 0;">'
        f'<a href="{invite_url}" style="background:#109963;color:#ffffff;'
        'padding:12px 20px;border-radius:6px;text-decoration:none;font-weight:bold;">'
        "Aktywuj konto / Активувати акаунт</a></p>"
        '<p style="font-size:12px;color:#64748b;">'
        "Jeśli przycisk nie działa / Якщо кнопка не працює:<br>"
        f"{invite_url}</p></div>"
    )

    payload = {
        "sender": {"name": sender_name, "email": sender_email},
        "to": [{"email": to_email, "name": full_name or to_email}],
        "subject": f"StockFlow: Zaproszenie do {organization_name} / Запрошення (15 min)",
        "htmlContent": html_content,
        "attachment": [
            {
                "content": pdf_b64,
                "name": f"StockFlow_Invite_{organization_slug}.pdf",
            }
        ],
    }

    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.URLError, TimeoutError):
        logger.exception("Brevo API email delivery failed for %s", to_email)
        return False
