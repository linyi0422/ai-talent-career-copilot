from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..schemas.report import AITalentReport

HERMES_ORANGE = colors.HexColor("#F28A2E")
DEEP_ORANGE = colors.HexColor("#B95A18")
INK_BLACK = colors.HexColor("#151210")
ESPRESSO = colors.HexColor("#3B2A22")
POWDER_PINK_WHITE = colors.HexColor("#FFF5F3")
WARM_PAPER = colors.HexColor("#F8EEE8")
SOFT_BLUSH = colors.HexColor("#F6E4DF")
LINE_BEIGE = colors.HexColor("#E7D8CF")
WARM_GRAY = colors.HexColor("#8D817A")
CARD_IVORY = colors.HexColor("#FFF8F6")


class TalentTheme:
    def __init__(self) -> None:
        self.accent = HERMES_ORANGE
        self.accent_dark = DEEP_ORANGE
        self.bg = POWDER_PINK_WHITE
        self.paper = WARM_PAPER
        self.blush = SOFT_BLUSH
        self.line = LINE_BEIGE
        self.text = INK_BLACK
        self.copy = ESPRESSO
        self.muted = WARM_GRAY
        self.card = CARD_IVORY


def build_styles(body_font: str, theme: TalentTheme) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "kicker": ParagraphStyle(
            "AIKicker",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=9.5,
            leading=12,
            textColor=theme.accent,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "title": ParagraphStyle(
            "AITitle",
            parent=base["Title"],
            fontName=body_font,
            fontSize=27,
            leading=31,
            textColor=theme.text,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "summary": ParagraphStyle(
            "AISummary",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=12.2,
            leading=18,
            textColor=theme.copy,
            alignment=TA_CENTER,
            spaceAfter=14,
        ),
        "section": ParagraphStyle(
            "AISection",
            parent=base["Heading2"],
            fontName=body_font,
            fontSize=11.5,
            leading=14,
            textColor=theme.accent,
            spaceBefore=0,
            spaceAfter=10,
        ),
        "meta_label": ParagraphStyle(
            "AIMetaLabel",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=7.8,
            leading=10,
            textColor=theme.accent,
            spaceAfter=3,
        ),
        "meta_value": ParagraphStyle(
            "AIMetaValue",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=9.8,
            leading=14,
            textColor=theme.copy,
            spaceAfter=8,
        ),
        "quote": ParagraphStyle(
            "AIQuote",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=14,
            leading=20,
            textColor=theme.accent_dark,
            spaceAfter=0,
        ),
        "card_index": ParagraphStyle(
            "AICardIndex",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=8,
            leading=10,
            textColor=theme.muted,
            spaceAfter=4,
        ),
        "card_title": ParagraphStyle(
            "AICardTitle",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=12.5,
            leading=15,
            textColor=theme.text,
            spaceAfter=3,
        ),
        "card_score": ParagraphStyle(
            "AICardScore",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=8.5,
            leading=11,
            textColor=theme.accent,
            spaceAfter=6,
        ),
        "card_body": ParagraphStyle(
            "AICardBody",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=9.6,
            leading=14,
            textColor=theme.copy,
            wordWrap="CJK",
            spaceAfter=0,
        ),
        "mentor_name": ParagraphStyle(
            "AIMentorName",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=11.8,
            leading=15,
            textColor=theme.text,
            spaceAfter=4,
        ),
        "move_index": ParagraphStyle(
            "AIMoveIndex",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=8.5,
            leading=11,
            textColor=theme.accent,
            spaceAfter=0,
        ),
        "narrative": ParagraphStyle(
            "AINarrative",
            parent=base["BodyText"],
            fontName=body_font,
            fontSize=10.4,
            leading=16,
            textColor=theme.copy,
            wordWrap="CJK",
            spaceAfter=0,
        ),
    }


class AITalentPdfExporter:
    def __init__(self) -> None:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        self.body_font = "STSong-Light"

    def export(self, report: dict[str, Any], output_path: str) -> Path:
        parsed_report = AITalentReport.model_validate(report)
        theme = TalentTheme()
        styles = build_styles(self.body_font, theme)

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        document = SimpleDocTemplate(
            str(output),
            pagesize=A4,
            leftMargin=17 * mm,
            rightMargin=17 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
        )
        story = self._build_story(parsed_report, styles, theme)
        document.build(
            story,
            onFirstPage=lambda canvas, doc: self._draw_page(canvas, doc, theme, page_number=1),
            onLaterPages=lambda canvas, doc: self._draw_page(canvas, doc, theme, page_number=doc.page),
        )
        return output

    def _build_story(
        self,
        report: AITalentReport,
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> list[Any]:
        story: list[Any] = [
            Spacer(1, 18 * mm),
            Paragraph("AI TALENT", styles["kicker"]),
            Paragraph(escape_text(report.title), styles["title"]),
            Paragraph(escape_text(report.shareable_summary), styles["summary"]),
            self._build_hero_card(report, styles, theme),
            Spacer(1, 6 * mm),
            Paragraph("天赋信号", styles["section"]),
            self._build_signal_grid(report, styles, theme),
            PageBreak(),
            Spacer(1, 14 * mm),
            Paragraph("导师阵容", styles["section"]),
            self._build_mentor_grid(report, styles, theme),
            Spacer(1, 6 * mm),
            Paragraph("为什么现在适合", styles["section"]),
            self._build_narrative_card(report, styles, theme),
            Spacer(1, 6 * mm),
            Paragraph("未来 30 天", styles["section"]),
            self._build_next_moves(report, styles, theme),
        ]
        return story

    def _build_hero_card(
        self,
        report: AITalentReport,
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> Table:
        focus_line = report.direction_signals[0] if report.direction_signals else report.shareable_summary
        mentor_names = "<br/>".join(escape_text(_display_mentor_name(mentor["name"])) for mentor in report.mentor_roster[:3])
        left = [
            Paragraph("这份报告的判断", styles["meta_label"]),
            Paragraph(f'"{escape_text(report.executive_summary)}"', styles["quote"]),
        ]
        right = [
            Paragraph("当前方向", styles["meta_label"]),
            Paragraph(escape_text(focus_line), styles["meta_value"]),
            Paragraph("导师阵容", styles["meta_label"]),
            Paragraph(mentor_names, styles["meta_value"]),
        ]
        table = Table([[left, right]], colWidths=[110 * mm, 58 * mm], hAlign="LEFT")
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, 0), theme.blush),
                    ("BACKGROUND", (1, 0), (1, 0), theme.card),
                    ("BOX", (0, 0), (-1, -1), 1.2, theme.accent),
                    ("INNERGRID", (0, 0), (-1, -1), 0.6, theme.line),
                    ("LEFTPADDING", (0, 0), (-1, -1), 14),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                    ("TOPPADDING", (0, 0), (-1, -1), 12),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        return table

    def _build_signal_grid(
        self,
        report: AITalentReport,
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> Table:
        cards = [
            self._build_signal_card(tag, index + 1, styles, theme)
            for index, tag in enumerate(report.talent_dimension_tags[:3])
        ]
        while len(cards) < 3:
            cards.append(Spacer(1, 1))
        table = Table([cards], colWidths=[56 * mm, 56 * mm, 56 * mm], hAlign="LEFT")
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return table

    def _build_signal_card(
        self,
        tag: Any,
        index: int,
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> Table:
        body = [
            Paragraph(f"信号 0{index}", styles["card_index"]),
            Paragraph(escape_text(tag.name), styles["card_title"]),
            Paragraph(f"{tag.score:.0f} / 100", styles["card_score"]),
            self._build_score_bar(tag.score, theme),
            Spacer(1, 2 * mm),
            Paragraph(escape_text(tag.description), styles["card_body"]),
        ]
        table = Table([[body]], colWidths=[52 * mm], hAlign="LEFT")
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), theme.card),
                    ("BOX", (0, 0), (-1, -1), 0.9, theme.line),
                    ("LEFTPADDING", (0, 0), (-1, -1), 12),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                    ("TOPPADDING", (0, 0), (-1, -1), 12),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                ]
            )
        )
        return table

    def _build_mentor_grid(
        self,
        report: AITalentReport,
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> Table:
        cards = [
            self._build_mentor_card(mentor, index + 1, styles, theme)
            for index, mentor in enumerate(report.mentor_roster[:3])
        ]
        while len(cards) < 3:
            cards.append(Spacer(1, 1))
        table = Table([cards], colWidths=[56 * mm, 56 * mm, 56 * mm], hAlign="LEFT")
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return table

    def _build_mentor_card(
        self,
        mentor: dict[str, Any],
        index: int,
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> Table:
        body = [
            Paragraph(f"导师 0{index}", styles["card_index"]),
            Paragraph(escape_text(_display_mentor_name(mentor["name"])), styles["mentor_name"]),
            Paragraph(escape_text(_mentor_focus_copy(mentor)), styles["card_body"]),
        ]
        table = Table([[body]], colWidths=[52 * mm], hAlign="LEFT")
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), theme.blush),
                    ("BOX", (0, 0), (-1, -1), 0.9, theme.line),
                    ("LINEABOVE", (0, 0), (-1, 0), 2.0, theme.accent),
                    ("LEFTPADDING", (0, 0), (-1, -1), 12),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                    ("TOPPADDING", (0, 0), (-1, -1), 12),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                ]
            )
        )
        return table

    def _build_narrative_card(
        self,
        report: AITalentReport,
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> Table:
        body = Table(
            [[Spacer(1, 1), Paragraph(escape_text(report.personal_narrative), styles["narrative"])]],
            colWidths=[4 * mm, 164 * mm],
            hAlign="LEFT",
        )
        body.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, 0), theme.accent),
                    ("BACKGROUND", (1, 0), (1, 0), theme.card),
                    ("BOX", (0, 0), (-1, -1), 0.9, theme.line),
                    ("LEFTPADDING", (0, 0), (0, 0), 0),
                    ("RIGHTPADDING", (0, 0), (0, 0), 0),
                    ("TOPPADDING", (0, 0), (0, 0), 0),
                    ("BOTTOMPADDING", (0, 0), (0, 0), 0),
                    ("LEFTPADDING", (1, 0), (1, 0), 12),
                    ("RIGHTPADDING", (1, 0), (1, 0), 12),
                    ("TOPPADDING", (1, 0), (1, 0), 12),
                    ("BOTTOMPADDING", (1, 0), (1, 0), 12),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        outer = Table([[body]], colWidths=[168 * mm], hAlign="LEFT")
        outer.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        return outer

    def _build_next_moves(
        self,
        report: AITalentReport,
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> Table:
        rows = [[self._build_move_card(index + 1, mentor, styles, theme)] for index, mentor in enumerate(report.mentor_roster[:3])]
        table = Table(rows, colWidths=[168 * mm], hAlign="LEFT")
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return table

    def _build_move_card(
        self,
        index: int,
        mentor: dict[str, Any],
        styles: dict[str, ParagraphStyle],
        theme: TalentTheme,
    ) -> Table:
        action = _micro_action((mentor.get("atomic_actions") or ["待生成动作"])[0])
        card = Table(
            [
                [
                    Paragraph(f"0{index}", styles["move_index"]),
                    Paragraph(escape_text(_display_mentor_name(mentor["name"])), styles["mentor_name"]),
                    Paragraph(escape_text(action), styles["card_body"]),
                ]
            ],
            colWidths=[12 * mm, 42 * mm, 114 * mm],
            hAlign="LEFT",
        )
        card.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), theme.card),
                    ("BOX", (0, 0), (-1, -1), 0.9, theme.line),
                    ("LINEBEFORE", (1, 0), (1, 0), 0.6, theme.line),
                    ("LINEBEFORE", (2, 0), (2, 0), 0.6, theme.line),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        return card

    def _build_score_bar(self, score: float, theme: TalentTheme) -> Table:
        total_width = 34 * mm
        filled_width = max(8 * mm, min(total_width, total_width * (score / 100)))
        remaining_width = max(2 * mm, total_width - filled_width)
        bar = Table([["", ""]], colWidths=[filled_width, remaining_width], rowHeights=[1.8 * mm])
        bar.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, 0), theme.accent),
                    ("BACKGROUND", (1, 0), (1, 0), theme.line),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        return bar

    def _draw_page(self, canvas: Any, _: Any, theme: TalentTheme, *, page_number: int) -> None:
        width, height = A4
        canvas.saveState()
        canvas.setFillColor(theme.bg)
        canvas.rect(0, 0, width, height, fill=1, stroke=0)
        if page_number == 1:
            canvas.setFillColor(theme.accent)
            canvas.rect(0, height - 19 * mm, width, 19 * mm, fill=1, stroke=0)
            canvas.setFillColor(colors.Color(1, 1, 1, alpha=0.14))
            canvas.circle(width - 26 * mm, height - 16 * mm, 28 * mm, fill=1, stroke=0)
            canvas.setFillColor(colors.Color(1, 0.93, 0.88, alpha=0.18))
            canvas.circle(width - 8 * mm, height - 30 * mm, 18 * mm, fill=1, stroke=0)
        else:
            canvas.setFillColor(theme.accent)
            canvas.rect(0, height - 11 * mm, width, 11 * mm, fill=1, stroke=0)
        canvas.setStrokeColor(theme.line)
        canvas.setLineWidth(1)
        canvas.roundRect(9 * mm, 9 * mm, width - 18 * mm, height - 18 * mm, 8 * mm, stroke=1, fill=0)
        canvas.setFillColor(theme.muted)
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(width - 12 * mm, 10 * mm, f"{page_number:02d}")
        canvas.restoreState()


def export_report_pdf_from_payload(payload: dict[str, Any], output_path: str | Path) -> Path:
    exporter = AITalentPdfExporter()
    report_data = payload.get("report", payload)
    return exporter.export(report_data, str(output_path))


def load_report_payload(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def escape_text(text: str) -> str:
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\[(\d+)\]", r'<font color="#8D817A" size="8"><sup>*</sup></font>', safe)


def _display_mentor_name(name: str) -> str:
    if "(" in name and ")" in name:
        inner = name.split("(", 1)[1].split(")", 1)[0].strip()
        if inner:
            return inner
    return name


def _mentor_focus_copy(mentor: dict[str, Any]) -> str:
    rationale = mentor.get("rationale", "").strip()
    for marker in ("放大成",):
        if marker in rationale:
            phrase = rationale.split(marker, 1)[1].strip().strip("。")
            return f"把这条优势继续放大成{phrase}。"
    grounding = mentor.get("grounding_signals", [])
    if grounding:
        return f"适合把{grounding[0]}继续扩成更高杠杆的职业标准。"
    return "适合帮你校准下一阶段的方向。"


def _micro_action(text: str) -> str:
    cleaned = text.strip().rstrip(".。")
    for delimiter in ("，再", "，然后", "，并", ", then ", " and "):
        if delimiter in cleaned:
            cleaned = cleaned.split(delimiter, 1)[0]
    return cleaned
