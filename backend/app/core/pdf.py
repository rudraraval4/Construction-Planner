"""PDF report generator using ReportLab.

Produces a multi-page professional construction pre-construction report:
  Cover → Project info → Cost summary → BOQ → Materials → Schedule → Compliance.
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models import (
    BOQItem,
    ComplianceItem,
    CostSummary,
    MaterialRequirement,
    Project,
    ProjectSpecs,
    ScheduleActivity,
    User,
)

BRAND = colors.HexColor("#ea580c")
DARK = colors.HexColor("#0f172a")
MUTED = colors.HexColor("#64748b")
LIGHT = colors.HexColor("#f1f5f9")
BORDER = colors.HexColor("#e2e8f0")


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "t",
            parent=base["Title"],
            fontSize=22,
            leading=26,
            textColor=DARK,
            spaceAfter=4,
            alignment=TA_LEFT,
        ),
        "subtitle": ParagraphStyle(
            "st",
            parent=base["Normal"],
            fontSize=11,
            leading=14,
            textColor=MUTED,
            spaceAfter=12,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontSize=13,
            leading=16,
            textColor=BRAND,
            spaceBefore=16,
            spaceAfter=8,
        ),
        "body": ParagraphStyle(
            "b",
            parent=base["Normal"],
            fontSize=9,
            leading=12,
            textColor=DARK,
        ),
        "small": ParagraphStyle(
            "s",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            textColor=MUTED,
        ),
        "cell": ParagraphStyle(
            "c",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            textColor=DARK,
        ),
        "cellRight": ParagraphStyle(
            "cr",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            textColor=DARK,
            alignment=TA_RIGHT,
        ),
        "disclaimer": ParagraphStyle(
            "d",
            parent=base["Normal"],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#92400e"),
            backColor=colors.HexColor("#fef3c7"),
            borderPadding=6,
            alignment=TA_CENTER,
        ),
    }


def _inr(n: float | None) -> str:
    """Indian-format integer with commas. 4500000 -> 45,00,000"""
    if n is None:
        return "-"
    digits = str(int(round(n)))
    if len(digits) <= 3:
        return digits
    last3 = digits[-3:]
    rest = digits[:-3]
    groups: list[str] = []
    while len(rest) > 2:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.insert(0, rest)
    return ",".join(groups) + "," + last3


def _on_page(canvas, doc, project_name: str):
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(BORDER)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.line(15 * mm, 15 * mm, w - 15 * mm, 15 * mm)
    canvas.drawString(15 * mm, 10 * mm, f"{project_name} — Preliminary Estimate")
    canvas.drawRightString(w - 15 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def generate_report_pdf(
    *,
    project: Project,
    specs: ProjectSpecs | None,
    user: User,
    cost: CostSummary,
    boq: list[BOQItem],
    materials: list[MaterialRequirement],
    schedule: list[ScheduleActivity],
    compliance: list[ComplianceItem],
) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=20 * mm,
        title=f"{project.name} — Pre-Construction Report",
        author=user.name or user.email,
    )
    S = _styles()
    story: list = []

    # ---------------- Header ----------------
    story.append(Paragraph(project.name, S["title"]))
    sub = " · ".join(
        x
        for x in [
            project.client_name,
            f"{project.city}, {project.state}" if project.city else None,
            project.project_type.title() if project.project_type else None,
        ]
        if x
    )
    story.append(Paragraph(sub or "Pre-construction estimate", S["subtitle"]))

    # ---------------- Project info block ----------------
    info_rows = [
        ["Plot area", f"{project.plot_area_sqft or '—'} sqft"],
        ["Built-up area", f"{project.total_bua_sqft or '—'} sqft ({project.floors or 1} floors)"],
        ["Structure", (specs.structure_type if specs else "—") or "—"],
        ["Quality tier", (specs.quality_tier if specs else "—") or "—"],
        [
            "Concrete / Steel",
            f"{(specs.concrete_grade if specs else '—')} / {(specs.steel_grade if specs else '—')}",
        ],
        [
            "Walls",
            f"{(specs.wall_material if specs else '—')} ({(specs.wall_thickness_external_mm if specs else '—')}/{(specs.wall_thickness_internal_mm if specs else '—')} mm)",
        ],
        ["Prepared by", f"{user.name or '—'} ({user.email})"],
        ["Generated", datetime.now().strftime("%d %b %Y, %I:%M %p")],
    ]
    t = Table(info_rows, colWidths=[45 * mm, 130 * mm])
    t.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), "Helvetica", 9),
                ("TEXTCOLOR", (0, 0), (0, -1), MUTED),
                ("TEXTCOLOR", (1, 0), (1, -1), DARK),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (0, 0), (-1, -2), 0.25, BORDER),
            ]
        )
    )
    story.append(t)

    # ---------------- Cost summary ----------------
    story.append(Paragraph("Cost Summary", S["h2"]))
    cost_rows = [
        ["Subtotal (direct cost)", f"Rs. {_inr(cost.subtotal)}"],
        [f"Overhead ({cost.overhead_percent:.0f}%)", f"Rs. {_inr(cost.overhead_amount)}"],
        [f"Contingency ({cost.contingency_percent:.0f}%)", f"Rs. {_inr(cost.contingency_amount)}"],
        [f"GST ({cost.gst_percent:.0f}%)", f"Rs. {_inr(cost.gst_amount)}"],
        ["TOTAL PROJECT COST", f"Rs. {_inr(cost.total_cost)}"],
        ["Cost per sqft", f"Rs. {_inr(cost.cost_per_sqft)} / sqft"],
        ["Rate source", cost.rate_source or "—"],
    ]
    t = Table(cost_rows, colWidths=[100 * mm, 75 * mm])
    t.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), "Helvetica", 10),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("TEXTCOLOR", (0, 0), (-1, -1), DARK),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, 0), (-1, -2), 0.25, BORDER),
                ("BACKGROUND", (0, 4), (-1, 4), LIGHT),
                ("FONT", (0, 4), (-1, 4), "Helvetica-Bold", 11),
                ("TEXTCOLOR", (0, 4), (-1, 4), BRAND),
            ]
        )
    )
    story.append(t)

    # ---------------- BOQ ----------------
    story.append(PageBreak())
    story.append(Paragraph("Bill of Quantities", S["h2"]))

    boq_data = [["#", "Category", "Description", "Unit", "Qty", "Rate", "Amount"]]
    for i, b in enumerate(boq, 1):
        desc = b.description + (" (custom)" if b.is_custom else "")
        boq_data.append(
            [
                str(i),
                Paragraph(b.category, S["cell"]),
                Paragraph(desc, S["cell"]),
                b.unit,
                f"{b.quantity:,.2f}",
                f"{_inr(b.rate)}",
                f"{_inr(b.amount)}",
            ]
        )
    t = Table(
        boq_data,
        colWidths=[8 * mm, 26 * mm, 65 * mm, 14 * mm, 18 * mm, 20 * mm, 24 * mm],
        repeatRows=1,
    )
    t.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8),
                ("BACKGROUND", (0, 0), (-1, 0), BRAND),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ALIGN", (4, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("FONT", (0, 1), (-1, -1), "Helvetica", 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.25, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(t)

    # ---------------- Materials ----------------
    if materials:
        story.append(PageBreak())
        story.append(Paragraph("Material Requirements", S["h2"]))
        m_data = [["Material", "Unit", "Quantity", "Rate", "Amount"]]
        for m in materials:
            m_data.append(
                [
                    Paragraph(m.material, S["cell"]),
                    m.unit,
                    f"{m.quantity:,.2f}",
                    f"Rs. {_inr(m.rate)}",
                    f"Rs. {_inr(m.amount)}",
                ]
            )
        t = Table(m_data, colWidths=[70 * mm, 18 * mm, 28 * mm, 28 * mm, 31 * mm], repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                    ("FONT", (0, 1), (-1, -1), "Helvetica", 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.25, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(t)

    # ---------------- Schedule ----------------
    if schedule:
        story.append(PageBreak())
        total_days = max((a.end_day for a in schedule), default=0)
        story.append(
            Paragraph(
                f"Construction Schedule — {total_days} days (~{round(total_days/30, 1)} months)",
                S["h2"],
            )
        )
        s_data = [["#", "Activity", "Phase", "Start (D)", "End (D)", "Days"]]
        for a in schedule:
            s_data.append(
                [
                    str(a.sequence + 1),
                    Paragraph(a.name, S["cell"]),
                    a.phase,
                    f"D{a.start_day}",
                    f"D{a.end_day}",
                    str(a.duration_days),
                ]
            )
        t = Table(
            s_data, colWidths=[8 * mm, 75 * mm, 35 * mm, 18 * mm, 18 * mm, 16 * mm], repeatRows=1
        )
        t.setStyle(
            TableStyle(
                [
                    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8),
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                    ("FONT", (0, 1), (-1, -1), "Helvetica", 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.25, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(t)

    # ---------------- Compliance ----------------
    if compliance:
        story.append(PageBreak())
        done = sum(1 for c in compliance if c.checked)
        story.append(
            Paragraph(
                f"Compliance Checklist — {done} / {len(compliance)} completed",
                S["h2"],
            )
        )
        c_data = [["", "Approval / Permission", "Authority", "Phase", "Priority"]]
        for c in compliance:
            c_data.append(
                [
                    "[X]" if c.checked else "[ ]",
                    Paragraph(
                        f"<b>{c.title}</b><br/><font color='#64748b' size='7'>{c.description or ''}</font>",
                        S["cell"],
                    ),
                    Paragraph(c.authority or "—", S["cell"]),
                    c.phase or "—",
                    (c.priority or "—").title(),
                ]
            )
        t = Table(c_data, colWidths=[10 * mm, 75 * mm, 40 * mm, 25 * mm, 20 * mm], repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8),
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                    ("FONT", (0, 1), (-1, -1), "Helvetica", 8),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.25, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(t)

    # ---------------- Disclaimer ----------------
    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            "PRELIMINARY ESTIMATE — Site verification required. "
            "Quantities and rates are computed from standard IS-code thumb rules and city-level rate seeds. "
            "Actual values may vary based on site conditions, market fluctuations, and detailed engineering drawings.",
            S["disclaimer"],
        )
    )

    project_name = project.name
    doc.build(
        story,
        onFirstPage=lambda c, d: _on_page(c, d, project_name),
        onLaterPages=lambda c, d: _on_page(c, d, project_name),
    )
    return buf.getvalue()
