"""
PDF Generator — Creates formal company letters using ReportLab.
Produces A4 letterhead PDFs for:
  - Interview Call Letters
  - Offer / Appointment Letters
"""

import io
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm, cm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from backend.app.config import settings

# ── Brand Colours ─────────────────────────────────────────────
CORAL   = colors.HexColor("#EF4623")
INK     = colors.HexColor("#2D3B42")
PEACH   = colors.HexColor("#FDF1EE")
LIGHT   = colors.HexColor("#F7F8FA")
WHITE   = colors.white
DARK50  = colors.HexColor("#8A9BA5")


# ─────────────────────────────────────────────────────────────
#  SHARED HELPERS & FONT INITIALIZATION
# ─────────────────────────────────────────────────────────────

DEV_FONT_REG = None
DEV_FONT_BOLD = None

def _init_devanagari_fonts():
    """Register Devanagari TTF/TTC fonts and font family for Marathi rendering."""
    global DEV_FONT_REG, DEV_FONT_BOLD
    if DEV_FONT_REG:
        return DEV_FONT_REG, DEV_FONT_BOLD

    # 1. Prefer Windows Nirmala.ttc (full Devanagari + Latin glyphs, Regular & Bold subfonts)
    nirmala_ttc = r"C:\Windows\Fonts\Nirmala.ttc"
    if os.path.exists(nirmala_ttc):
        try:
            pdfmetrics.registerFont(TTFont("DevanagariReg", nirmala_ttc, subfontIndex=0))
            try:
                pdfmetrics.registerFont(TTFont("DevanagariBld", nirmala_ttc, subfontIndex=1))
                DEV_FONT_BOLD = "DevanagariBld"
            except Exception:
                DEV_FONT_BOLD = "DevanagariReg"
            DEV_FONT_REG = "DevanagariReg"
            pdfmetrics.registerFontFamily(
                "DevanagariReg",
                normal="DevanagariReg",
                bold=DEV_FONT_BOLD,
                italic="DevanagariReg",
                boldItalic=DEV_FONT_BOLD,
            )
            return DEV_FONT_REG, DEV_FONT_BOLD
        except Exception:
            pass

    # 2. Fallback to standalone TTF fonts (Mangal, Aparajita, DejaVu)
    candidates = [
        (r"C:\Windows\Fonts\mangal.ttf", r"C:\Windows\Fonts\mangalb.ttf"),
        (r"C:\Windows\Fonts\Nirmala.ttf", r"C:\Windows\Fonts\NirmalaB.ttf"),
        (r"C:\Windows\Fonts\aparaj.ttf", r"C:\Windows\Fonts\aparajb.ttf"),
        ("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf", "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for reg, bold in candidates:
        if os.path.exists(reg):
            try:
                pdfmetrics.registerFont(TTFont("DevanagariReg", reg))
                DEV_FONT_REG = "DevanagariReg"
                if os.path.exists(bold):
                    pdfmetrics.registerFont(TTFont("DevanagariBld", bold))
                    DEV_FONT_BOLD = "DevanagariBld"
                else:
                    DEV_FONT_BOLD = "DevanagariReg"
                pdfmetrics.registerFontFamily(
                    "DevanagariReg",
                    normal="DevanagariReg",
                    bold=DEV_FONT_BOLD,
                    italic="DevanagariReg",
                    boldItalic=DEV_FONT_BOLD,
                )
                return DEV_FONT_REG, DEV_FONT_BOLD
            except Exception:
                pass
    return None, None


def _styles(is_marathi: bool = False):
    """Return a dict of ParagraphStyles."""
    f_reg = "Helvetica"
    f_bold = "Helvetica-Bold"

    if is_marathi:
        d_reg, d_bld = _init_devanagari_fonts()
        if d_reg:
            f_reg = d_reg
            f_bold = d_bld or d_reg

    return {
        "company_name": ParagraphStyle(
            "company_name",
            fontName="Helvetica-Bold",
            fontSize=20,
            textColor=CORAL,
            leading=24,
        ),
        "company_tagline": ParagraphStyle(
            "company_tagline",
            fontName="Helvetica",
            fontSize=9,
            textColor=DARK50,
            leading=13,
        ),
        "letter_title": ParagraphStyle(
            "letter_title",
            fontName=f_bold,
            fontSize=14,
            textColor=INK,
            leading=18,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "ref_line": ParagraphStyle(
            "ref_line",
            fontName=f_reg,
            fontSize=9,
            textColor=DARK50,
            leading=13,
        ),
        "body": ParagraphStyle(
            "body",
            fontName=f_reg,
            fontSize=10,
            textColor=INK,
            leading=16,
            alignment=TA_JUSTIFY,
        ),
        "body_bold": ParagraphStyle(
            "body_bold",
            fontName=f_bold,
            fontSize=10,
            textColor=INK,
            leading=16,
        ),
        "small": ParagraphStyle(
            "small",
            fontName=f_reg,
            fontSize=8.5,
            textColor=DARK50,
            leading=13,
        ),
        "footer_text": ParagraphStyle(
            "footer_text",
            fontName="Helvetica",
            fontSize=8,
            textColor=DARK50,
            alignment=TA_CENTER,
            leading=12,
        ),
        "highlight_key": ParagraphStyle(
            "highlight_key",
            fontName=f_bold,
            fontSize=9,
            textColor=INK,
            leading=13,
        ),
        "highlight_val": ParagraphStyle(
            "highlight_val",
            fontName=f_reg,
            fontSize=9,
            textColor=INK,
            leading=13,
        ),
    }


def _header_block(story, s):
    """Top letterhead with company branding."""
    # Header row: Logo placeholder + Company Info + Address
    logo_cell = Paragraph(
        "<b><font color='#EF4623' size=28>P</font></b>",
        ParagraphStyle("logop", fontName="Helvetica-Bold", fontSize=28,
                       textColor=CORAL, leading=34, alignment=TA_CENTER)
    )
    logo_bg_table = Table(
        [[logo_cell]],
        colWidths=[18 * mm], rowHeights=[18 * mm]
    )
    logo_bg_table.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), CORAL),
        ("TEXTCOLOR",    (0, 0), (-1, -1), WHITE),
        ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("ROUNDEDCORNERS", [4]),
    ]))

    company_col = [
        Paragraph(settings.COMPANY_NAME.upper(), ParagraphStyle(
            "cn", fontName="Helvetica-Bold", fontSize=18, textColor=CORAL, leading=22)),
        Spacer(1, 2),
        Paragraph(settings.COMPANY_TAGLINE, s["company_tagline"]),
    ]

    addr_col = [
        Paragraph(settings.COMPANY_ADDRESS, ParagraphStyle(
            "ca", fontName="Helvetica", fontSize=8, textColor=DARK50, leading=12, alignment=TA_RIGHT)),
        Spacer(1, 2),
        Paragraph(f"✆ {settings.COMPANY_PHONE}", ParagraphStyle(
            "cp", fontName="Helvetica", fontSize=8, textColor=DARK50, leading=12, alignment=TA_RIGHT)),
        Paragraph(f"✉ {settings.COMPANY_EMAIL}", ParagraphStyle(
            "ce", fontName="Helvetica", fontSize=8, textColor=CORAL, leading=12, alignment=TA_RIGHT)),
    ]

    header_table = Table(
        [[logo_bg_table, company_col, addr_col]],
        colWidths=[22 * mm, 90 * mm, None],
    )
    header_table.setStyle(TableStyle([
        ("VALIGN",  (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",  (1, 0), (1, 0), 10),
        ("RIGHTPADDING", (2, 0), (2, 0), 0),
    ]))

    story.append(header_table)
    story.append(Spacer(1, 4))
    story.append(HRFlowable(
        width="100%", thickness=2, color=CORAL, spaceAfter=8, spaceBefore=4))


def _footer_block(story):
    """Bottom footer bar."""
    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=1, color=CORAL, spaceBefore=6, spaceAfter=6))
    footer_text = (
        f"{settings.COMPANY_NAME}  ·  {settings.COMPANY_ADDRESS}  ·  "
        f"{settings.COMPANY_PHONE}  ·  {settings.COMPANY_EMAIL}  ·  {settings.COMPANY_WEBSITE}"
    )
    story.append(Paragraph(footer_text, _styles()["footer_text"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "This is a computer-generated letter and is valid without a physical signature.",
        ParagraphStyle("disc", fontName="Helvetica-Oblique", fontSize=7, textColor=DARK50, alignment=TA_CENTER)
    ))


def _detail_table(rows, s=None):
    """Render a two-column details table (key/value pairs)."""
    if s is None:
        s = _styles()
    data = [[Paragraph(k, s["highlight_key"]), Paragraph(v, s["highlight_val"])] for k, v in rows]
    t = Table(data, colWidths=[55 * mm, None])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (0, -1), PEACH),
        ("BACKGROUND",    (1, 0), (1, -1), LIGHT),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [PEACH, LIGHT]),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("GRID",          (0, 0), (-1, -1), 0.4, colors.HexColor("#E0E5E8")),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [PEACH, WHITE]),
    ]))
    return t


# ─────────────────────────────────────────────────────────────
#  1. INTERVIEW CALL LETTER
# ─────────────────────────────────────────────────────────────

def generate_interview_letter(
    candidate_name: str,
    candidate_email: str | None,
    candidate_phone: str,
    job_role: str,
    company: str,
    interview_date: str,
    interview_time: str,
    interview_venue: str,
    hr_name: str,
    ref_no: str = None,
    language: str = "en",
) -> bytes:
    """Generate a formal Interview Call Letter PDF in English or Marathi. Returns raw bytes."""
    is_mr = (language or "en").lower() == "mr"
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=2 * cm,
    )

    story = []
    s = _styles(is_marathi=is_mr)
    today = datetime.now().strftime("%d %B %Y")
    ref = ref_no or f"PG/INT/{datetime.now().strftime('%Y%m%d%H%M%S')}"

    # ── Header ───────────────────────────────────────────────
    _header_block(story, s)

    # ── Ref & Date row ───────────────────────────────────────
    ref_label = "संदर्भ क्र (Ref No):" if is_mr else "Ref No:"
    date_label = "तारीख (Date):" if is_mr else "Date:"
    ref_table = Table(
        [[Paragraph(f"{ref_label} <b>{ref}</b>", s["ref_line"]),
          Paragraph(f"{date_label} <b>{today}</b>", ParagraphStyle(
              "date", fontName=s["ref_line"].fontName, fontSize=9, textColor=DARK50,
              leading=13, alignment=TA_RIGHT))]],
        colWidths=["50%", "50%"]
    )
    story.append(ref_table)
    story.append(Spacer(1, 14))

    # ── Subject banner ───────────────────────────────────────
    banner_text = "मुलाखत आमंत्रण पत्र / INTERVIEW CALL LETTER" if is_mr else "INTERVIEW CALL LETTER"
    banner = Table(
        [[Paragraph(banner_text, ParagraphStyle(
            "banner", fontName=s["body_bold"].fontName, fontSize=12, textColor=WHITE,
            alignment=TA_CENTER, leading=16))]],
        colWidths=["100%"], rowHeights=[28]
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, -1), CORAL),
        ("TOPPADDING",  (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(banner)
    story.append(Spacer(1, 14))

    # ── Salutation & Body ────────────────────────────────────
    to_label = "प्रति / To," if is_mr else "To,"
    story.append(Paragraph(to_label, s["body"]))
    story.append(Paragraph(f"<b>{candidate_name}</b>", s["body_bold"]))

    contact_bits = [f"मोबाईल / Mob: {candidate_phone}"]
    if candidate_email and candidate_email.strip():
        contact_bits.append(f"Email: {candidate_email.strip()}")
    story.append(Paragraph(" | ".join(contact_bits), s["small"]))
    story.append(Spacer(1, 10))

    if is_mr:
        story.append(Paragraph(f"सस्नेह नमस्कार <b>{candidate_name}</b>,", s["body"]))
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"आपल्याला कळविण्यास आनंद होत आहे की प्रशांत ग्रुप तर्फे <b>{company}</b> मधील "
            f"<b>{job_role}</b> या पदाच्या मुलाखतीसाठी आपली निवड (Shortlist) करण्यात आली आहे. "
            f"आपण खालील तपशिलानुसार निश्चित केलेल्या वेळेवर मुलाखतीसाठी उपस्थित राहावे:",
            s["body"]
        ))
    else:
        story.append(Paragraph(f"Dear <b>{candidate_name.split()[0]}</b>,", s["body"]))
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"We are pleased to inform you that your application for the position of "
            f"<b>{job_role}</b> at <b>{company}</b> has been shortlisted. "
            f"You are hereby invited for a personal interview as per the details mentioned below:",
            s["body"]
        ))
    story.append(Spacer(1, 12))

    # ── Interview Details Table ──────────────────────────────
    if is_mr:
        details = [
            ("उमेदवाराचे नाव (Candidate Name)",  candidate_name),
            ("अर्ज केलेले पद (Position)", job_role),
            ("कंपनीचे नाव (Client Company)", company),
            ("मुलाखत तारीख (Date)",   interview_date),
            ("मुलाखत वेळ (Time)",   interview_time),
            ("स्थळ / पत्ता (Venue)", interview_venue),
            ("संपर्क अधिकारी (HR Contact)", hr_name),
        ]
    else:
        details = [
            ("Candidate Name",  candidate_name),
            ("Position Applied", job_role),
            ("Client Company",   company),
            ("Interview Date",   interview_date),
            ("Interview Time",   interview_time),
            ("Venue / Location", interview_venue),
            ("HR Contact",       hr_name),
        ]
    story.append(_detail_table(details, s=s))
    story.append(Spacer(1, 14))

    # ── Instructions ─────────────────────────────────────────
    inst_header = "<b>महत्त्वाच्या सूचना (Important Instructions):</b>" if is_mr else "<b>Important Instructions:</b>"
    story.append(Paragraph(inst_header, s["body_bold"]))
    story.append(Spacer(1, 5))

    if is_mr:
        instructions = [
            "कृपया ठरलेल्या मुलाखतीच्या वेळेच्या <b>१५ मिनिटे अगोदर</b> उपस्थित राहावे.",
            "हे आमंत्रण पत्र आणि सोबत सर्व <b>मूळ ओळखपत्रे</b> (आधार कार्ड, पॅन कार्ड) सोबत आणावीत.",
            "सोबत <b>२ पासपोर्ट आकाराचे फोटो</b> व शैक्षणिक/अनुभव प्रमाणपत्रे आणावीत.",
            "मुलाखतीसाठी योग्य आणि औपचारिक वेशात उपस्थित राहावे.",
            f"काही अडचण असल्यास त्वरित संपर्क साधावा: <b>{settings.COMPANY_PHONE}</b> | <b>{settings.COMPANY_EMAIL}</b>",
        ]
    else:
        instructions = [
            "Please arrive <b>15 minutes before</b> the scheduled interview time.",
            "Carry this letter along with all <b>original identity documents</b> (Aadhaar, PAN, etc.).",
            "Bring <b>2 passport-size photographs</b> and all educational/experience certificates.",
            "Dress formally and present yourself professionally.",
            f"For any queries, contact us at <b>{settings.COMPANY_EMAIL}</b> or <b>{settings.COMPANY_PHONE}</b>.",
        ]

    for i, inst in enumerate(instructions, 1):
        story.append(Paragraph(f"{i}. {inst}", s["body"]))
        story.append(Spacer(1, 3))

    story.append(Spacer(1, 16))

    # ── Signature block ──────────────────────────────────────
    closing_lbl = "आपला नम्र (Yours sincerely)," if is_mr else "Yours sincerely,"
    sig_table = Table(
        [[Paragraph(closing_lbl, s["body"]),
          Paragraph("For Office Use Only", ParagraphStyle(
              "ofu", fontName="Helvetica", fontSize=8, textColor=DARK50,
              alignment=TA_RIGHT, leading=12))]],
        colWidths=["60%", "40%"]
    )
    story.append(sig_table)
    story.append(Spacer(1, 24))

    sig2_table = Table(
        [[Paragraph(f"<b>{hr_name}</b>", s["body_bold"]),
          Paragraph("Stamp / Seal", ParagraphStyle(
              "seal", fontName="Helvetica", fontSize=8, textColor=DARK50,
              alignment=TA_CENTER, leading=12))]],
        colWidths=["60%", "40%"]
    )
    story.append(sig2_table)
    dept_lbl = "मानव संसाधन विभाग (HR Department)" if is_mr else "HR Department"
    story.append(Paragraph(dept_lbl, s["small"]))
    story.append(Paragraph(settings.COMPANY_NAME, ParagraphStyle(
        "cn2", fontName="Helvetica-Bold", fontSize=9, textColor=CORAL, leading=13)))

    # ── Footer ───────────────────────────────────────────────
    _footer_block(story)

    doc.build(story)
    return buffer.getvalue()


# ─────────────────────────────────────────────────────────────
#  2. OFFER / APPOINTMENT LETTER
# ─────────────────────────────────────────────────────────────

def generate_offer_letter(
    candidate_name: str,
    candidate_email: str | None,
    candidate_phone: str,
    worker_id: str,
    job_role: str,
    company: str,
    joining_date: str,
    shift: str,
    salary: str,
    reporting_manager: str = "Supervisor – Prashant Group",
    ref_no: str = None,
    language: str = "en",
) -> bytes:
    """Generate a formal Appointment / Offer Letter PDF in English or Marathi. Returns raw bytes."""
    is_mr = (language or "en").lower() == "mr"
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=2 * cm,
    )

    story = []
    s = _styles(is_marathi=is_mr)
    today = datetime.now().strftime("%d %B %Y")
    ref = ref_no or f"PG/OFR/{datetime.now().strftime('%Y%m%d%H%M%S')}"

    # ── Header ───────────────────────────────────────────────
    _header_block(story, s)

    # ── Ref & Date ───────────────────────────────────────────
    ref_label = "संदर्भ क्र (Ref No):" if is_mr else "Ref No:"
    date_label = "तारीख (Date):" if is_mr else "Date:"
    ref_table = Table(
        [[Paragraph(f"{ref_label} <b>{ref}</b>", s["ref_line"]),
          Paragraph(f"{date_label} <b>{today}</b>", ParagraphStyle(
              "date", fontName=s["ref_line"].fontName, fontSize=9, textColor=DARK50,
              leading=13, alignment=TA_RIGHT))]],
        colWidths=["50%", "50%"]
    )
    story.append(ref_table)
    story.append(Spacer(1, 14))

    # ── Subject banner ───────────────────────────────────────
    banner_text = "नियुक्ती व निवड पत्र / APPOINTMENT LETTER" if is_mr else "APPOINTMENT / OFFER LETTER"
    banner = Table(
        [[Paragraph(banner_text, ParagraphStyle(
            "banner2", fontName=s["body_bold"].fontName, fontSize=12, textColor=WHITE,
            alignment=TA_CENTER, leading=16))]],
        colWidths=["100%"], rowHeights=[28]
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), INK),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(banner)
    story.append(Spacer(1, 14))

    # ── Address block ────────────────────────────────────────
    to_label = "प्रति / To," if is_mr else "To,"
    story.append(Paragraph(to_label, s["body"]))
    story.append(Paragraph(f"<b>{candidate_name}</b>", s["body_bold"]))

    contact_bits = [f"मोबाईल / Mob: {candidate_phone}"]
    if candidate_email and candidate_email.strip():
        contact_bits.append(f"Email: {candidate_email.strip()}")
    story.append(Paragraph(" | ".join(contact_bits), s["small"]))
    story.append(Spacer(1, 10))

    # ── Opening ──────────────────────────────────────────────
    if is_mr:
        story.append(Paragraph(f"हार्दिक अभिनंदन <b>{candidate_name}</b>,", s["body"]))
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"प्रशांत ग्रुप द्वारे आपली <b>{company}</b> येथे <b>{job_role}</b> या पदावर यशस्वीरित्या "
            f"नियुक्ती करण्यात आली आहे. हे पत्र आपल्या नियुक्तीच्या अटी व शर्तींची पुष्टी करते.",
            s["body"]
        ))
    else:
        story.append(Paragraph(f"Dear <b>{candidate_name.split()[0]}</b>,", s["body"]))
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"We are delighted to offer you the position of <b>{job_role}</b> at "
            f"<b>{company}</b>, arranged through <b>{settings.COMPANY_NAME}</b>. "
            f"This letter confirms your appointment on the terms and conditions stated herein.",
            s["body"]
        ))
    story.append(Spacer(1, 12))

    # ── Worker ID highlight strip ─────────────────────────────
    wid_label = "कामगार आयडी\nWORKER ID" if is_mr else "WORKER ID"
    wid_strip = Table(
        [[Paragraph(wid_label, ParagraphStyle(
              "wid_lbl", fontName=s["body_bold"].fontName, fontSize=8, textColor=CORAL,
              alignment=TA_CENTER, leading=11)),
          Paragraph(f"<b>{worker_id}</b>", ParagraphStyle(
              "wid_val", fontName="Helvetica-Bold", fontSize=18, textColor=INK,
              alignment=TA_CENTER, leading=22))]],
        colWidths=[40 * mm, None]
    )
    wid_strip.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (0, 0), PEACH),
        ("BACKGROUND",    (1, 0), (1, 0), LIGHT),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#E0E5E8")),
    ]))
    story.append(wid_strip)
    story.append(Spacer(1, 12))

    # ── Appointment Details ───────────────────────────────────
    apt_title = "<b>नियुक्तीचा तपशील (Appointment Details):</b>" if is_mr else "<b>Appointment Details:</b>"
    story.append(Paragraph(apt_title, s["body_bold"]))
    story.append(Spacer(1, 6))

    if is_mr:
        apt_details = [
            ("कामगार आयडी (Worker ID)", worker_id),
            ("पूर्ण नाव (Full Name)", candidate_name),
            ("पद / काम (Designation)", job_role),
            ("कंपनी (Client Company)", company),
            ("व्यवस्थापन (Arranged By)", settings.COMPANY_NAME),
            ("हजर होण्याची तारीख (Joining)", joining_date),
            ("पाळी (Shift)", shift),
            ("वेतन / मानधन (Salary)", salary if salary else "कंपनीच्या नियमानुसार"),
            ("पर्यवेक्षक (Supervisor)", reporting_manager),
        ]
    else:
        apt_details = [
            ("Worker ID",          worker_id),
            ("Full Name",          candidate_name),
            ("Position / Role",    job_role),
            ("Client Company",     company),
            ("Arranged By",        settings.COMPANY_NAME),
            ("Date of Joining",    joining_date),
            ("Shift",              shift),
            ("CTC / Salary",       salary if salary else "As per company norms"),
            ("Reporting Manager",  reporting_manager),
        ]
    story.append(_detail_table(apt_details, s=s))
    story.append(Spacer(1, 14))

    # ── Terms & Conditions ───────────────────────────────────
    terms_title = "<b>अटी व शर्ती (Terms &amp; Conditions):</b>" if is_mr else "<b>Terms &amp; Conditions:</b>"
    story.append(Paragraph(terms_title, s["body_bold"]))
    story.append(Spacer(1, 6))

    if is_mr:
        terms = [
            "ही नियुक्ती सादर केलेल्या सर्व मूळ कागदपत्रांच्या पडताळणीवर अवलंबून आहे.",
            "कर्मचाऱ्याने नमूद केलेल्या तारखेला मूळ ओळखपत्रांसह कामाच्या ठिकाणी वेळेवर हजर राहावे.",
            "रोजची हजेरी आणि वेतन वितरण प्रशांत ग्रुपच्या डिजिटल प्रणालीद्वारे व्यवस्थापित केले जाईल.",
            "कामाच्या ठिकाणी कोणतीही अडचण किंवा तक्रार असल्यास नियुक्त पर्यवेक्षकाकडे नोंदवावी.",
            "हे पत्र प्रशांत ग्रुप सोबत थेट कायमस्वरूपी नोकरीचा करार मानले जाणार नाही.",
        ]
    else:
        terms = [
            "This appointment is subject to successful verification of all original documents submitted.",
            "The employee must report to the client company on the specified joining date with all original certificates.",
            "Attendance, salary disbursement, and welfare shall be managed through Prashant Group.",
            "Any grievance or work-related complaint must be formally reported to the assigned Prashant Group Supervisor.",
            "This letter does not constitute a permanent employment contract with Prashant Group India.",
        ]

    for i, term in enumerate(terms, 1):
        story.append(Paragraph(f"{i}. {term}", s["body"]))
        story.append(Spacer(1, 3))

    story.append(Spacer(1, 14))

    # ── Acceptance ───────────────────────────────────────────
    if is_mr:
        story.append(Paragraph(
            f"प्रशांत ग्रुप परिवारात आपले मनःपूर्वक स्वागत! "
            f"काही अडचण असल्यास संपर्क साधावा: <b>{settings.COMPANY_PHONE}</b> | <b>{settings.COMPANY_EMAIL}</b>",
            s["body"]
        ))
    else:
        story.append(Paragraph(
            "We look forward to welcoming you to our workforce. "
            "Please acknowledge your acceptance of this offer by reporting on the joining date. "
            f"For any queries, contact us at <b>{settings.COMPANY_EMAIL}</b>.",
            s["body"]
        ))
    story.append(Spacer(1, 18))

    # ── Signature ────────────────────────────────────────────
    auth_lbl = "अधिकृत स्वाक्षरी (Authorised Signatory)" if is_mr else "Authorised Signatory"
    ack_lbl = "कर्मचाऱ्याची स्वाक्षरी (Employee Ack)" if is_mr else "Employee Acknowledgement"
    sig_table = Table(
        [[Paragraph(auth_lbl, s["small"]),
          Paragraph(ack_lbl, ParagraphStyle(
              "ack", fontName="Helvetica", fontSize=8, textColor=DARK50,
              alignment=TA_RIGHT, leading=12))]],
        colWidths=["50%", "50%"]
    )
    story.append(sig_table)
    story.append(Spacer(1, 24))

    sig2_table = Table(
        [[Paragraph("<b>HR Department</b>", s["body_bold"]),
          Paragraph("Signature: ______________________", ParagraphStyle(
              "esig", fontName="Helvetica", fontSize=9, textColor=DARK50,
              alignment=TA_RIGHT, leading=13))]],
        colWidths=["50%", "50%"]
    )
    story.append(sig2_table)
    story.append(Paragraph(settings.COMPANY_NAME, ParagraphStyle(
        "cn3", fontName="Helvetica-Bold", fontSize=9, textColor=CORAL, leading=13)))
    story.append(Paragraph(f"Date: {today}", s["small"]))

    # ── Footer ───────────────────────────────────────────────
    _footer_block(story)

    doc.build(story)
    return buffer.getvalue()


# ─────────────────────────────────────────────────────────────
#  3. TERMINATION / SEPARATION LETTER
# ─────────────────────────────────────────────────────────────

def generate_termination_letter(
    employee_name: str,
    employee_email: str,
    employee_phone: str,
    employee_id: str,
    role: str,
    company: str,
    effective_date: str,
    reason: str,
    hr_name: str = "HR Department – Prashant Group",
    is_supervisor: bool = False,
    ref_no: str = None,
) -> bytes:
    """Generate a formal Termination / Relieving Notice Letter PDF. Returns raw bytes."""

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=2 * cm,
    )

    story = []
    s = _styles()
    today = datetime.now().strftime("%d %B %Y")
    ref = ref_no or f"PG/TRM/{datetime.now().strftime('%Y%m%d%H%M%S')}"

    # ── Header ───────────────────────────────────────────────
    _header_block(story, s)

    # ── Ref & Date ───────────────────────────────────────────
    ref_table = Table(
        [[Paragraph(f"Ref No: <b>{ref}</b>", s["ref_line"]),
          Paragraph(f"Date: <b>{today}</b>", ParagraphStyle(
              "date", fontName="Helvetica", fontSize=9, textColor=DARK50,
              leading=13, alignment=TA_RIGHT))]],
        colWidths=["50%", "50%"]
    )
    story.append(ref_table)
    story.append(Spacer(1, 16))

    # ── Subject banner ───────────────────────────────────────
    title_text = "OFFICIAL NOTICE OF TERMINATION" if not is_supervisor else "NOTICE OF SUPERVISOR CONTRACT TERMINATION"
    banner = Table(
        [[Paragraph(title_text, ParagraphStyle(
            "banner_term", fontName="Helvetica-Bold", fontSize=12, textColor=WHITE,
            alignment=TA_CENTER, leading=16))]],
        colWidths=["100%"], rowHeights=[28]
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#B91C1C")), # Deep Red
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(banner)
    story.append(Spacer(1, 16))

    # ── Address block ────────────────────────────────────────
    story.append(Paragraph("To,", s["body"]))
    story.append(Paragraph(f"<b>{employee_name}</b>", s["body_bold"]))
    story.append(Paragraph(f"ID: <b>{employee_id}</b> | {employee_email} | {employee_phone}", s["small"]))
    story.append(Spacer(1, 12))

    # ── Opening ──────────────────────────────────────────────
    story.append(Paragraph(
        f"Dear <b>{employee_name.split()[0]}</b>,",
        s["body"]
    ))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        f"This letter serves as formal notification that your deployment as <b>{role}</b> "
        f"at <b>{company}</b> through <b>{settings.COMPANY_NAME}</b> is being terminated, "
        f"effective <b>{effective_date}</b>.",
        s["body"]
    ))
    story.append(Spacer(1, 12))

    # ── Termination Details Table ─────────────────────────────
    story.append(Paragraph("<b>Separation Details:</b>", s["body_bold"]))
    story.append(Spacer(1, 6))
    story.append(_detail_table([
        ("Employee ID",        employee_id),
        ("Employee Name",      employee_name),
        ("Designation / Role", role),
        ("Client Enterprise",  company),
        ("Effective Date",     effective_date),
        ("Status",             "TERMINATED"),
    ]))
    story.append(Spacer(1, 14))

    # ── Reason for Termination ────────────────────────────────
    story.append(Paragraph("<b>Reason for Action:</b>", s["body_bold"]))
    story.append(Spacer(1, 6))
    
    reason_table = Table(
        [[Paragraph(f"<font color='#991B1B'><b>Official Grounds:</b></font><br/>{reason}", s["body"])]],
        colWidths=["100%"]
    )
    reason_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#FEF2F2")),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("BOX",           (0, 0), (-1, -1), 1, colors.HexColor("#FCA5A5")),
    ]))
    story.append(reason_table)
    story.append(Spacer(1, 14))

    # ── Next Steps & Handover ─────────────────────────────────
    story.append(Paragraph("<b>Handover &amp; Final Settlement Instructions:</b>", s["body_bold"]))
    story.append(Spacer(1, 6))
    steps = [
        "You are required to return all company-issued assets, ID badges, uniform, and access tokens immediately.",
        "Your final dues and clearance will be processed as per standard payroll settlement policies.",
        "Your access to company digital portals and supervisor/worker dashboards has been revoked.",
        f"For any queries regarding final clearance or experience certificates, please contact <b>{settings.COMPANY_EMAIL}</b> or <b>{settings.COMPANY_PHONE}</b>.",
    ]
    for i, step in enumerate(steps, 1):
        story.append(Paragraph(f"{i}. {step}", s["body"]))
        story.append(Spacer(1, 3))

    story.append(Spacer(1, 18))

    # ── Signature ────────────────────────────────────────────
    sig_table = Table(
        [[Paragraph("Yours faithfully,", s["body"]),
          Paragraph("HR Administration Seal", ParagraphStyle(
              "seal2", fontName="Helvetica", fontSize=8, textColor=DARK50,
              alignment=TA_RIGHT, leading=12))]],
        colWidths=["60%", "40%"]
    )
    story.append(sig_table)
    story.append(Spacer(1, 26))

    sig2_table = Table(
        [[Paragraph(f"<b>{hr_name}</b>", s["body_bold"]),
          Paragraph("Stamp / Authorized Sign", ParagraphStyle(
              "stamp2", fontName="Helvetica", fontSize=8, textColor=DARK50,
              alignment=TA_RIGHT, leading=12))]],
        colWidths=["60%", "40%"]
    )
    story.append(sig2_table)
    story.append(Paragraph(settings.COMPANY_NAME, ParagraphStyle(
        "cn_term", fontName="Helvetica-Bold", fontSize=9, textColor=CORAL, leading=13)))
    story.append(Paragraph(f"Date: {today}", s["small"]))

    # ── Footer ───────────────────────────────────────────────
    _footer_block(story)

    doc.build(story)
    return buffer.getvalue()


# ─────────────────────────────────────────────────────────────
#  WORKER ATTENDANCE & PAYMENT STATEMENT (PDF)
# ─────────────────────────────────────────────────────────────

def generate_worker_attendance_payment_report(
    worker_info: dict,
    summary_counts: dict,
    attendance_records: list,
    payroll_records: list,
    generated_by: str = "HR Administration"
) -> bytes:
    """Generate official A4 statement of attendance and payment status from start to current."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    s = _styles()
    story = []

    # ── Letterhead Header ─────────────────────────────────────
    _header_block(story, s)

    # ── Title Block ───────────────────────────────────────────
    title_p = Paragraph(
        "WORKER ATTENDANCE &amp; PAYMENT STATUS STATEMENT",
        ParagraphStyle("att_title", fontName="Helvetica-Bold", fontSize=13, textColor=INK, leading=17, alignment=TA_CENTER)
    )
    story.append(title_p)
    gen_date = datetime.now().strftime("%d %B %Y, %I:%M %p")
    meta_p = Paragraph(
        f"<font color='#8A9BA5'>Statement Period: Deployment to Current Date &nbsp;|&nbsp; Generated on: {gen_date}</font>",
        ParagraphStyle("att_meta", fontName="Helvetica", fontSize=8, alignment=TA_CENTER, leading=12)
    )
    story.append(meta_p)
    story.append(Spacer(1, 10))

    # ── Worker Information Box ────────────────────────────────
    w_name = worker_info.get("full_name", "Worker")
    w_id = worker_info.get("worker_id_str", "—")
    w_company = worker_info.get("company", "—")
    w_role = worker_info.get("job_role", "—")
    w_phone = worker_info.get("phone", "—")
    w_shift = worker_info.get("shift", "—")
    w_area = worker_info.get("area", "—")

    worker_table_data = [
        [
            Paragraph(f"<b>Worker Name:</b> {w_name}", s["body"]),
            Paragraph(f"<b>Worker ID:</b> <code>{w_id}</code>", s["body"]),
        ],
        [
            Paragraph(f"<b>Assigned Client:</b> {w_company}", s["body"]),
            Paragraph(f"<b>Designation:</b> {w_role}", s["body"]),
        ],
        [
            Paragraph(f"<b>Contact:</b> {w_phone}", s["body"]),
            Paragraph(f"<b>Shift / Area:</b> {w_shift} · {w_area}", s["body"]),
        ],
    ]
    w_box = Table(worker_table_data, colWidths=["50%", "50%"])
    w_box.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), LIGHT),
        ("BOX",           (0, 0), (-1, -1), 1, colors.HexColor("#E2E8F0")),
        ("INNERGRID",     (0, 0), (-1, -1), 0.5, colors.HexColor("#EDF2F7")),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
    ]))
    story.append(w_box)
    story.append(Spacer(1, 12))

    # ── Attendance Statistics Summary ─────────────────────────
    total_days = summary_counts.get("total_days", len(attendance_records))
    present_cnt = summary_counts.get("PRESENT", 0)
    absent_cnt = summary_counts.get("ABSENT", 0)
    half_cnt = summary_counts.get("HALF_DAY", 0)
    leave_cnt = summary_counts.get("LEAVE", 0)
    att_rate = f"{(present_cnt / total_days * 100):.1f}%" if total_days > 0 else "0.0%"

    stats_data = [
        [
            Paragraph(f"<font color='#6B7280' size='8'>TOTAL LOGGED</font><br/><b><font size='13'>{total_days} Days</font></b>", s["body"]),
            Paragraph(f"<font color='#16A34A' size='8'>PRESENT</font><br/><b><font size='13' color='#16A34A'>{present_cnt} Days</font></b>", s["body"]),
            Paragraph(f"<font color='#DC2626' size='8'>ABSENT</font><br/><b><font size='13' color='#DC2626'>{absent_cnt} Days</font></b>", s["body"]),
            Paragraph(f"<font color='#D97706' size='8'>HALF/LEAVE</font><br/><b><font size='13' color='#D97706'>{half_cnt + leave_cnt} Days</font></b>", s["body"]),
            Paragraph(f"<font color='#2563EB' size='8'>ATTENDANCE RATE</font><br/><b><font size='13' color='#2563EB'>{att_rate}</font></b>", s["body"]),
        ]
    ]
    stats_table = Table(stats_data, colWidths=["20%", "20%", "20%", "20%", "20%"])
    stats_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), PEACH),
        ("BOX",           (0, 0), (-1, -1), 1, colors.HexColor("#FCD34D")),
        ("INNERGRID",     (0, 0), (-1, -1), 0.5, colors.HexColor("#FDE68A")),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(stats_table)
    story.append(Spacer(1, 14))

    # ── Payroll & Payment History ─────────────────────────────
    story.append(Paragraph("<b>Payroll &amp; Payment Status (Start to Current)</b>", s["body_bold"]))
    story.append(Spacer(1, 4))

    if payroll_records:
        pay_rows = [["Month / Year", "Basic Salary", "Deductions", "Net Disbursed", "Payment Status"]]
        for p in payroll_records:
            st = str(p.get("status", "PAID")).upper()
            status_txt = f"<font color='#16A34A'><b>PAID</b></font>" if st in ("PAID", "COMPLETED") else f"<font color='#DC2626'><b>{st}</b></font>"
            pay_rows.append([
                Paragraph(f"{p.get('month')} {p.get('year')}", s["body"]),
                Paragraph(f"₹{float(p.get('basic_salary', 0)):,.2f}", s["body"]),
                Paragraph(f"₹{float(p.get('deductions', 0)):,.2f}", s["body"]),
                Paragraph(f"<b>₹{float(p.get('net_salary', 0)):,.2f}</b>", s["body"]),
                Paragraph(status_txt, s["body"]),
            ])
        pay_table = Table(pay_rows, colWidths=["24%", "19%", "19%", "20%", "18%"])
        pay_table.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), INK),
            ("TEXTCOLOR",     (0, 0), (-1, 0), WHITE),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, 0), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("INNERGRID",     (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ]))
        story.append(pay_table)
    else:
        story.append(Paragraph("<i>No formal payroll records processed yet. Direct wage disbursement on file.</i>", s["small"]))

    story.append(Spacer(1, 14))

    # ── Detailed Attendance Log (Recent/All) ───────────────────
    story.append(Paragraph(f"<b>Attendance Detailed Log ({len(attendance_records)} Records)</b>", s["body_bold"]))
    story.append(Spacer(1, 4))

    if attendance_records:
        att_rows = [["Date", "Status", "Check In", "Check Out", "GPS Verification / Location"]]
        for r in attendance_records[:60]:
            st = r.get("status", "PRESENT")
            st_color = {"PRESENT": "#16A34A", "ABSENT": "#DC2626", "HALF_DAY": "#D97706", "LEAVE": "#6B7280"}.get(st, "#2D3B42")
            gps_info = "GPS Verified" if r.get("is_gps_verified") else "Manual Record"
            if r.get("location_address"):
                gps_info += f" ({r['location_address'][:25]}...)"
            
            att_rows.append([
                Paragraph(str(r.get("date")), s["small"]),
                Paragraph(f"<font color='{st_color}'><b>{st}</b></font>", s["small"]),
                Paragraph(str(r.get("check_in", "—"))[:5] if r.get("check_in") else "—", s["small"]),
                Paragraph(str(r.get("check_out", "—"))[:5] if r.get("check_out") else "—", s["small"]),
                Paragraph(gps_info, s["small"]),
            ])

        att_table = Table(att_rows, colWidths=["20%", "18%", "18%", "18%", "26%"])
        att_table.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#334155")),
            ("TEXTCOLOR",     (0, 0), (-1, 0), WHITE),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, 0), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING",    (0, 0), (-1, -1), 4),
            ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("INNERGRID",     (0, 0), (-1, -1), 0.5, colors.HexColor("#F1F5F9")),
        ]))
        story.append(att_table)
    else:
        story.append(Paragraph("<i>No attendance logged for this worker yet.</i>", s["small"]))

    story.append(Spacer(1, 16))

    # ── Certification & Signature ─────────────────────────────
    cert_text = (
        "This document is an authentic computerized statement extracted from the official "
        f"workforce management database of {settings.COMPANY_NAME}. All logged attendance "
        "and payroll disbursements have been validated by assigned field supervisors and HR administrators."
    )
    story.append(Paragraph(cert_text, s["small"]))
    story.append(Spacer(1, 14))

    sig_table = Table(
        [[
            Paragraph(f"<b>Authorized Signatory</b><br/>{generated_by}<br/>{settings.COMPANY_NAME}", s["body"]),
            Paragraph("Official Stamp / Seal<br/>[VERIFIED BY PRASHANT GROUP HR]", ParagraphStyle(
                "seal_att", fontName="Helvetica", fontSize=8, textColor=DARK50, alignment=TA_RIGHT, leading=12
            ))
        ]],
        colWidths=["60%", "40%"]
    )
    story.append(sig_table)

    _footer_block(story)
    doc.build(story)
    return buffer.getvalue()

