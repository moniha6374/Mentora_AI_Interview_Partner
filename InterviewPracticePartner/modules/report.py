from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm


def generate_pdf(filename, role, level, evaluation,
                 candidate_name="", candidate_email="",
                 interview_date="", interview_time="",
                 interview_end_time="", interview_duration="",
                 recommendations=None):
    """
    Generates a professional, emoji-free PDF report for the interview session.

    Parameters
    ----------
    filename         : Output PDF filename / path.
    role             : Job role string.
    level            : Experience level string.
    evaluation       : Evaluation dict from generate_interview_evaluation().
    candidate_name   : Candidate's full name (from session state).
    candidate_email  : Candidate's email address (from session state).
    interview_date   : Formatted date string, e.g. "28 June 2026".
    interview_time   : Formatted start time string, e.g. "10:42 AM".
    interview_end_time : Formatted end time string.
    interview_duration : Duration string, e.g. "12m 35s".
    recommendations  : Optional dict from generate_recommendations() with
                       'overall_readiness', 'readiness_detail', 'recommendations' keys.
    """
    doc = SimpleDocTemplate(
        filename,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=15
    )

    section_title = ParagraphStyle(
        'SectionTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#0F172A'),
        spaceBefore=12,
        spaceAfter=8
    )

    normal_style = ParagraphStyle(
        'DocNormal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#334155'),
        spaceAfter=6
    )

    bold_normal_style = ParagraphStyle(
        'DocBoldNormal',
        parent=normal_style,
        fontName='Helvetica-Bold'
    )

    bullet_style = ParagraphStyle(
        'DocBullet',
        parent=normal_style,
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )

    info_label_style = ParagraphStyle(
        'InfoLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=2
    )

    info_value_style = ParagraphStyle(
        'InfoValue',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=0
    )

    justification_style = ParagraphStyle(
        'Justification',
        parent=normal_style,
        fontName='Helvetica-Oblique',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#475569'),
        leftIndent=10,
        spaceAfter=6
    )

    content = []

    # ── Title Block ──────────────────────────────────────────────────────────
    content.append(Paragraph("AI Interview Practice Partner — Performance Report", title_style))
    content.append(Paragraph(f"Role: {role} ({level})", normal_style))
    content.append(Spacer(1, 8))
    content.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#0EA5E9'), spaceAfter=16))

    # ── Candidate Information Block ───────────────────────────────────────────
    content.append(Paragraph("Candidate Information", section_title))

    # Build a 2x4 info table (label | value, two columns side by side)
    info_rows = []

    # Row 1: Name + Email
    name_cell = [
        Paragraph("CANDIDATE NAME", info_label_style),
        Paragraph(candidate_name if candidate_name else "Not provided", info_value_style)
    ]
    email_cell = [
        Paragraph("EMAIL ADDRESS", info_label_style),
        Paragraph(candidate_email if candidate_email else "Not provided", info_value_style)
    ]
    info_rows.append([name_cell, email_cell])

    # Row 2: Date + Time
    date_cell = [
        Paragraph("INTERVIEW DATE", info_label_style),
        Paragraph(interview_date if interview_date else "—", info_value_style)
    ]
    time_cell = [
        Paragraph("START TIME", info_label_style),
        Paragraph(interview_time if interview_time else "—", info_value_style)
    ]
    info_rows.append([date_cell, time_cell])

    # Row 3: End Time + Duration
    end_cell = [
        Paragraph("END TIME", info_label_style),
        Paragraph(interview_end_time if interview_end_time else "—", info_value_style)
    ]
    dur_cell = [
        Paragraph("DURATION", info_label_style),
        Paragraph(interview_duration if interview_duration else "—", info_value_style)
    ]
    info_rows.append([end_cell, dur_cell])

    # Each cell is itself a list of Paragraphs — wrap in inner table for alignment
    def _make_cell_table(cell_content):
        t = Table([[cell_content[0]], [cell_content[1]]], colWidths=[9 * cm])
        t.setStyle(TableStyle([
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))
        return t

    page_width = doc.width  # usable width between margins
    col_w = page_width / 2

    for row in info_rows:
        left_tbl = _make_cell_table(row[0])
        right_tbl = _make_cell_table(row[1])
        row_tbl = Table([[left_tbl, right_tbl]], colWidths=[col_w, col_w])
        row_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.HexColor('#F8FAFC')]),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        content.append(row_tbl)

    content.append(Spacer(1, 14))
    content.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#CBD5E1'), spaceAfter=15))

    # ── Performance Metrics ───────────────────────────────────────────────────
    content.append(Paragraph("Performance Metrics", section_title))
    scores_text = (
        f"<b>Overall Score:</b> {evaluation.get('overall_score', 0)}/10 &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<b>Communication Score:</b> {evaluation.get('communication_score', 0)}/10 &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<b>Technical Score:</b> {evaluation.get('technical_score', 0)}/10 &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<b>Behavioral Score:</b> {evaluation.get('behavioral_score', 0)}/10"
    )
    content.append(Paragraph(scores_text, normal_style))
    content.append(Spacer(1, 8))

    # ── Feedback Summary ──────────────────────────────────────────────────────
    content.append(Paragraph("Feedback Summary", section_title))
    content.append(Paragraph(evaluation.get('feedback_summary', 'No summary available.'), normal_style))
    content.append(Spacer(1, 8))

    # ── Areas for Improvement ─────────────────────────────────────────────────
    content.append(Paragraph("Areas for Improvement", section_title))
    for area in evaluation.get('areas_for_improvement', []):
        content.append(Paragraph(f"&bull; {area}", bullet_style))
    content.append(Spacer(1, 12))
    content.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#E2E8F0'), spaceAfter=15))

    # ── Detailed Question Breakdown ───────────────────────────────────────────
    content.append(Paragraph("Detailed Question Breakdown", section_title))

    for i, detail in enumerate(evaluation.get('question_breakdowns', []), 1):
        content.append(Paragraph(f"<b>Question {i}:</b> {detail.get('question', '')}", bold_normal_style))
        content.append(Paragraph(f"<b>Answer Given:</b> {detail.get('answer', '')}", normal_style))
        content.append(Paragraph(f"<b>Strengths:</b> {detail.get('strengths', '')}", normal_style))
        content.append(Paragraph(f"<b>Weaknesses:</b> {detail.get('weaknesses', '')}", normal_style))
        content.append(Paragraph(f"<b>Suggested Improved Answer:</b> {detail.get('better_answer', '')}", normal_style))

        # Score + Justification
        score_val = detail.get('score', 0)
        justification = detail.get('score_justification', '')
        content.append(Paragraph(f"<b>Score:</b> {score_val}/10", bold_normal_style))
        if justification:
            content.append(Paragraph(f"<i>Reason: {justification}</i>", justification_style))

        content.append(Spacer(1, 10))
        content.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#F1F5F9'), spaceAfter=10))

    # ── Recommendations Section ───────────────────────────────────────────────
    if recommendations:
        content.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#0EA5E9'), spaceAfter=10))
        content.append(Paragraph("Personalised Recommendations", section_title))

        readiness      = recommendations.get("overall_readiness", "—")
        readiness_det  = recommendations.get("readiness_detail", "")

        # Readiness badge line
        readiness_style = ParagraphStyle(
            'ReadinessBadge',
            parent=normal_style,
            fontName='Helvetica-Bold',
            fontSize=11,
            textColor=colors.HexColor('#0F172A'),
            spaceAfter=4
        )
        content.append(Paragraph(f"Overall Readiness Level: {readiness}", readiness_style))
        if readiness_det:
            content.append(Paragraph(readiness_det, normal_style))
        content.append(Spacer(1, 8))

        reco_list = recommendations.get("recommendations", [])
        for reco in reco_list:
            cat    = reco.get("category", "")
            advice = reco.get("advice", "")
            if cat:
                content.append(Paragraph(f"<b>{cat}</b>", bold_normal_style))
            if advice:
                content.append(Paragraph(f"&bull; {advice}", bullet_style))
            content.append(Spacer(1, 4))

        content.append(Spacer(1, 10))

    doc.build(content)