"""Brevo HTTP API email sender and branded bilingual (PL/UK) PDF onboarding generator."""

from __future__ import annotations

import base64
import json
import logging
import os
import urllib.error
import urllib.request
from pathlib import Path

from fpdf import FPDF

logger = logging.getLogger(__name__)

_ROLE_LABELS: dict[str, str] = {
    "OWNER": "Właściciel / Власник",
    "MANAGER": "Menedżer / Менеджер",
    "VIEWER": "Obserwator / Спостерігач",
}

_FONT_CANDIDATES: list[tuple[str, str]] = [
    (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
    (
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ),
]


def _resolve_unicode_fonts() -> tuple[str, str] | None:
    for regular, bold in _FONT_CANDIDATES:
        if Path(regular).is_file() and Path(bold).is_file():
            return regular, bold
    return None


def build_invite_pdf_bytes(
    *,
    organization_name: str,
    email: str,
    role: str,
    invite_url: str,
) -> bytes:
    """Generate a branded, colorful, bilingual (PL + UK) PDF onboarding sheet via fpdf2."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()

    fonts = _resolve_unicode_fonts()
    if fonts:
        regular_path, bold_path = fonts
        pdf.add_font("BrandSans", "", regular_path)
        pdf.add_font("BrandSans", "B", bold_path)
        font_family = "BrandSans"
    else:
        font_family = "Helvetica"

    # 1. Dark navy header banner
    pdf.set_fill_color(15, 23, 42)  # #0f172a
    pdf.rect(0, 0, 210, 42, style="F")

    # Emerald accent strip below header
    pdf.set_fill_color(16, 153, 99)  # #109963
    pdf.rect(0, 42, 210, 2.5, style="F")

    # Logo badge "SF"
    pdf.set_fill_color(16, 153, 99)
    pdf.rect(16, 11, 16, 16, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(font_family, "B", 13)
    pdf.set_xy(16, 15)
    pdf.cell(16, 8, "SF", align="C")

    # Brand title + bilingual subtitle
    pdf.set_xy(37, 11)
    pdf.set_font(font_family, "B", 19)
    pdf.cell(150, 9, "StockFlow")
    pdf.set_xy(37, 21)
    pdf.set_text_color(148, 163, 184)  # #94a3b8
    pdf.set_font(font_family, "", 10)
    pdf.cell(155, 6, "Zaproszenie do zespołu  •  Запрошення до команди")

    # 2. Details card
    card_y = 54
    pdf.set_fill_color(248, 250, 252)  # #f8fafc
    pdf.set_draw_color(226, 232, 240)  # #e2e8f0
    pdf.set_line_width(0.4)
    pdf.rect(16, card_y, 178, 48, style="DF")

    role_display = _ROLE_LABELS.get(role.upper(), role)
    rows = [
        ("Firma / Компанія:", organization_name, (15, 23, 42)),
        ("Konto / Акаунт:", email, (15, 23, 42)),
        ("Rola / Роль:", role_display, (16, 153, 99)),
        ("Ważność / Термін дії:", "15 minut / 15 хвилин", (225, 29, 72)),
    ]
    y_cursor = card_y + 6
    for label, value, val_color in rows:
        pdf.set_xy(22, y_cursor)
        pdf.set_font(font_family, "B", 10)
        pdf.set_text_color(100, 116, 139)  # #64748b
        pdf.cell(52, 8, label)

        pdf.set_font(font_family, "B", 10)
        pdf.set_text_color(*val_color)
        pdf.cell(114, 8, value)
        y_cursor += 9.5

    # 3. Polish instructions block
    pl_y = 112
    pdf.set_fill_color(16, 153, 99)
    pdf.rect(16, pl_y, 2, 34, style="F")
    pdf.set_xy(22, pl_y)
    pdf.set_font(font_family, "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(170, 7, "PL — Jak aktywować konto")
    pdf.set_font(font_family, "", 9.5)
    pdf.set_text_color(51, 65, 85)
    pdf.set_xy(22, pl_y + 8)
    pdf.multi_cell(
        170,
        6,
        "1. Kliknij zielony przycisk poniżej lub otwórz link w ciągu 15 minut.\n"
        "2. Ustaw własne silne hasło (minimum 8 znaków).\n"
        "3. Zostaniesz automatycznie zalogowany do panelu swojej firmy.",
    )

    # 4. Ukrainian instructions block
    uk_y = 154
    pdf.set_fill_color(37, 99, 235)  # #2563eb
    pdf.rect(16, uk_y, 2, 34, style="F")
    pdf.set_xy(22, uk_y)
    pdf.set_font(font_family, "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(170, 7, "UK — Як активувати акаунт")
    pdf.set_font(font_family, "", 9.5)
    pdf.set_text_color(51, 65, 85)
    pdf.set_xy(22, uk_y + 8)
    pdf.multi_cell(
        170,
        6,
        "1. Натисніть зелену кнопку нижче або відкрийте посилання протягом 15 хвилин.\n"
        "2. Встановіть власний надійний пароль (мінімум 8 символів).\n"
        "3. Ви автоматично увійдете до робочого кабінету вашої компанії.",
    )

    # 5. Clickable CTA button
    btn_y = 198
    pdf.set_fill_color(16, 153, 99)
    pdf.rect(45, btn_y, 120, 13, style="F")
    pdf.set_xy(45, btn_y + 2.5)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(font_family, "B", 11)
    pdf.cell(120, 8, "Aktywuj konto  /  Активувати акаунт", align="C", link=invite_url)

    # 6. Wrapped direct URL box
    url_y = 218
    pdf.set_fill_color(241, 245, 249)  # #f1f5f9
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(16, url_y, 178, 24, style="DF")
    pdf.set_xy(20, url_y + 3)
    pdf.set_font(font_family, "B", 8.5)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(170, 5, "Link aktywacyjny / Посилання для активації:")
    pdf.set_xy(20, url_y + 9)
    pdf.set_font(font_family, "", 8)
    pdf.set_text_color(37, 99, 235)
    pdf.multi_cell(170, 4.5, invite_url)

    # 7. Footer
    pdf.set_draw_color(226, 232, 240)
    pdf.line(16, 276, 194, 276)
    pdf.set_xy(16, 279)
    pdf.set_font(font_family, "", 8.5)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(
        178,
        5,
        "StockFlow — B2B Inventory & Procurement Platform  •  Poufne / Конфіденційно",
        align="C",
    )

    return bytes(pdf.output())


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
