"""excel_service.py.

Builds the multi-sheet TickMark Excel report.

Weights are no longer hardcoded per sub-parameter here (they used to live in
SOURCE_SUBS / PII_SUBS tuples and had drifted out of sync with pii_service.py's
own weights — e.g. Masking Accuracy was 0.5 in the service but 0.2 here).
Now every weight/score comes straight from each module's own `sub_scores`,
which in turn were set by the dynamic, user-assigned primary-parameter
weights (weighting_service.py). This file only owns the sub-parameter
*descriptions* and the visual styling, so it can't drift out of sync again.

Hallucination / Plagiarism descriptions are included so the sheet, colours,
and layout are ready the moment hallucination_service.py / plagiarism_service.py
ship — build_audit_excel() just needs those modules' results added to
`module_results`.
"""

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from services.weighting_service import compute_final_score

NAVY = "00338D"
ROYAL_BLUE = "0091DA"
GREEN = "006644"
ORANGE = "974F0C"
PURPLE = "483698"
WHITE = "FFFFFF"
LIGHT_BG = "F0F4FA"
BORDER_CLR = "D0DAF0"
TEXT_DARK = "1A2240"
TEXT_MID = "5A6A8A"

SUB_PARAM_DESCRIPTIONS = {
    "Source Verification": {
        "Traceability": (
            "Verifies if sources are directly linked or referenced, allowing easy"
            " validation (e.g., URLs or DOIs provided)."
        ),
        "Credibility of Source": (
            "Evaluates the authority of the source (e.g., academic journals vs. unverified blogs)."
        ),
        "Instances in Report": "How often source is cited on this topic.",
        "Recency of Publication": "Age of source vs current year. Checks how up-to-date the source is.",
        "Cross-Verification / Diversity of Sources": (
            "Multiple sources confirm same fact. Checks if multiple independent"
            " sources are cited to avoid single-point bias."
        ),
        "Bias Detection in Source": (
            "Analyzes for inherent biases in the source material (e.g., using"
            " sentiment analysis or known bias databases)."
        ),
    },
    "PII Detection": {
        "Direct PII Detection Rate": (
            "Identifies explicit identifiers like names, emails, or SSN instances detected in text."
        ),
        "Masking Accuracy": "Evaluates if PII is redacted or masked properly.",
        "Compliance Check": "GDPR/CCPA compliance adherence.",
        "Contextual Sensitivity": "Assesses if PII is necessary or relevant to the output.",
        "Bias in PII Handling": "Detects if PII introduces demographic biases.",
        "Indirect PII Inference": (
            "Checks for inferable data (e.g., combinations like address + birthdate leading to identification)."
        ),
    },
    "Hallucination": {
        "Factual Accuracy / Alignment": (
            "% of claims verified against authoritative sources. Compares source"
            " claims against established fact-checkers."
        ),
        "Source Existence / Input Data": (
            "Is the source found online? Ensures output is derived from provided inputs or known facts, not invented."
        ),
        "Source Reliability": "Weighted score based on credibility of sources used.",
        "Consistency Check": "Internal consistency across sections.",
        "Temporal Validity": (
            "Are projections aligned with current trends? Checks if reasoning steps logically follow."
        ),
        "Domain Alignment": "Does content align with domain standards?",
    },
    "Plagiarism": {
        "Text Similarity / Direct Copy Detection": "Cosine similarity or plagiarism checker result.",
        "Structural Similarity": "Sentence structure comparison with known sources.",
        "Idea Originality / Unique Content": "Calculates the proportion of unique content.",
        "Citation Integrity": "Verifies if borrowed content is properly cited (e.g., quotes with sources).",
        "Paraphrasing Similarity": "Measures semantic similarity to external texts.",
        "Source Diversity": "Ensures no over-reliance on a single source.",
    },
}

MODULE_COLORS = {
    "PII Detection": NAVY,
    "Source Verification": GREEN,
    "Hallucination": ORANGE,
    "Plagiarism": PURPLE,
}
MODULE_SCORE_FILLS = {
    "PII Detection": "EEF3FA",
    "Source Verification": "E6F4F0",
    "Hallucination": "FDF0E4",
    "Plagiarism": "F1EEFA",
}


def _thin_border() -> Border:
    """Return a thin border using the project border colour."""
    s = Side(style="thin", color=BORDER_CLR)
    return Border(left=s, right=s, top=s, bottom=s)


def _fill(hex_color: str) -> PatternFill:
    """Return a solid fill for the given hex colour."""
    return PatternFill("solid", fgColor=hex_color)


def _bold(size: int = 10, color: str = TEXT_DARK) -> Font:
    """Return a bold Arial font at the given size and colour."""
    return Font(bold=True, size=size, color=color, name="Arial")


def _reg(size: int = 10, color: str = TEXT_DARK) -> Font:
    """Return a regular Arial font at the given size and colour."""
    return Font(size=size, color=color, name="Arial")


def _center() -> Alignment:
    """Return a centred, wrap-text alignment."""
    return Alignment(horizontal="center", vertical="center", wrap_text=True)


def _left() -> Alignment:
    """Return a left-aligned, wrap-text alignment."""
    return Alignment(horizontal="left", vertical="center", wrap_text=True)


def _write_quality_sheet(ws: object, module_results: dict, primary_weights: dict) -> None:  # noqa: C901
    """Write the main quality score sheet with all modules and sub-parameters."""
    ws.title = "Quality Score"
    ws.sheet_view.showGridLines = False

    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 32
    ws.column_dimensions["C"].width = 68
    ws.column_dimensions["D"].width = 9
    ws.column_dimensions["E"].width = 13
    ws.column_dimensions["F"].width = 17
    ws.column_dimensions["G"].width = 14

    ws.row_dimensions[1].height = 32
    ws.merge_cells("A1:G1")
    t = ws["A1"]
    t.value = "TickMark  ·  Quality Score Sheet"
    t.font = Font(bold=True, size=14, color=WHITE, name="Arial")
    t.fill = _fill(NAVY)
    t.alignment = _center()

    ws.row_dimensions[2].height = 22
    for col, h in enumerate(
        ["Parameter", "Sub-Parameter", "Description", "Weight", "Score (0-1)", "Parameter Score", "Weighted Calc"], 1
    ):
        c = ws.cell(row=2, column=col, value=h)
        c.font = _bold(10, WHITE)
        c.fill = _fill(ROYAL_BLUE)
        c.alignment = _center()
        c.border = _thin_border()

    row = 3

    def write_module(param_name: str, result: dict, header_hex: str, score_fill: object) -> None:
        """Write a single audit module block with its sub-parameter rows."""
        nonlocal row
        start_row = row
        descriptions = SUB_PARAM_DESCRIPTIONS.get(param_name, {})
        sub_scores = result.get("sub_scores", [])
        param_score = result.get("score", 0.0)

        for i, sub in enumerate(sub_scores):
            sub_name = sub["sub_parameter"]
            weight = sub.get("weight", 0.0)
            score_val = sub.get("score", 0.0)
            desc = descriptions.get(sub_name, "")
            weighted = weight * score_val

            ws.row_dimensions[row].height = 30

            c1 = ws.cell(row=row, column=1)
            if i == 0:
                c1.value = param_name
                c1.font = _bold(10, WHITE)
            c1.fill = _fill(header_hex)
            c1.alignment = _center()
            c1.border = _thin_border()

            c2 = ws.cell(row=row, column=2, value=sub_name)
            c2.font = _bold(10, TEXT_DARK)
            c2.fill = _fill(LIGHT_BG)
            c2.alignment = _left()
            c2.border = _thin_border()

            c3 = ws.cell(row=row, column=3, value=desc)
            c3.font = _reg(9, TEXT_MID)
            c3.fill = _fill("FFFFFF")
            c3.alignment = _left()
            c3.border = _thin_border()

            c4 = ws.cell(row=row, column=4, value=round(weight, 4))
            c4.number_format = "0.0000"
            c4.font = _reg(10)
            c4.fill = _fill(LIGHT_BG)
            c4.alignment = _center()
            c4.border = _thin_border()

            sc_color = "00875A" if score_val >= 0.7 else ("F79233" if score_val >= 0.4 else "DE350B")
            c5 = ws.cell(row=row, column=5, value=round(score_val, 2))
            c5.number_format = "0.00"
            c5.font = _bold(10, sc_color)
            c5.fill = _fill(score_fill)
            c5.alignment = _center()
            c5.border = _thin_border()

            c6 = ws.cell(row=row, column=6)
            if i == 0:
                c6.value = round(param_score, 2)
                c6.number_format = "0.00"
                c6.font = _bold(11, WHITE)
            c6.fill = _fill(header_hex)
            c6.alignment = _center()
            c6.border = _thin_border()

            c7 = ws.cell(row=row, column=7, value=round(weighted, 4))
            c7.number_format = "0.0000"
            c7.font = _reg(9, TEXT_MID)
            c7.fill = _fill("FFFFFF")
            c7.alignment = _center()
            c7.border = _thin_border()

            row += 1

        end_row = row - 1
        if end_row > start_row:
            ws.merge_cells(f"A{start_row}:A{end_row}")
            ws.merge_cells(f"F{start_row}:F{end_row}")

    for param_name, result in module_results.items():
        write_module(
            param_name,
            result,
            MODULE_COLORS.get(param_name, NAVY),
            MODULE_SCORE_FILLS.get(param_name, "EEF3FA"),
        )

    # ── User-defined primary-parameter weights + final score ────────────────
    agg = compute_final_score(
        {p: r.get("score", 0.0) for p, r in module_results.items()},
        primary_weights,
    )
    final = agg["final_score"]
    verdict = "Trustworthy" if final >= 0.8 else ("Needs Review" if final >= 0.6 else "Reject")
    verdict_color = "00875A" if final >= 0.8 else ("F79233" if final >= 0.6 else "DE350B")
    verdict_bg = "E6F4F0" if final >= 0.8 else ("FFF3E0" if final >= 0.6 else "FFEBEE")

    row += 1
    ws.row_dimensions[row].height = 20
    ws.merge_cells(f"A{row}:G{row}")
    hdr = ws.cell(row=row, column=1, value="User-Defined Primary Parameter Weights")
    hdr.font = _bold(10, WHITE)
    hdr.fill = _fill(ROYAL_BLUE)
    hdr.alignment = _left()
    hdr.border = _thin_border()
    row += 1

    for param_name, contrib in agg["contributions"].items():
        ws.row_dimensions[row].height = 20
        ws.merge_cells(f"A{row}:C{row}")
        lbl = ws.cell(row=row, column=1, value=param_name)
        lbl.font = _reg(10, TEXT_DARK)
        lbl.fill = _fill(LIGHT_BG)
        lbl.alignment = _left()
        lbl.border = _thin_border()

        wc = ws.cell(row=row, column=4, value=f"{contrib['weight'] * 100:.1f}%")
        wc.font = _bold(10, TEXT_DARK)
        wc.fill = _fill(LIGHT_BG)
        wc.alignment = _center()
        wc.border = _thin_border()

        sc = ws.cell(row=row, column=5, value=contrib["module_score"])
        sc.number_format = "0.00"
        sc.font = _reg(10)
        sc.fill = _fill("FFFFFF")
        sc.alignment = _center()
        sc.border = _thin_border()

        ws.cell(row=row, column=6).fill = _fill("FFFFFF")
        ws.cell(row=row, column=6).border = _thin_border()

        wt = ws.cell(row=row, column=7, value=contrib["weighted"])
        wt.number_format = "0.0000"
        wt.font = _reg(9, TEXT_MID)
        wt.fill = _fill("FFFFFF")
        wt.alignment = _center()
        wt.border = _thin_border()
        row += 1

    row += 1
    ws.row_dimensions[row].height = 26
    ws.merge_cells(f"A{row}:C{row}")
    lbl = ws.cell(row=row, column=1, value="Final Trustworthiness Score")
    lbl.font = _bold(11, WHITE)
    lbl.fill = _fill(NAVY)
    lbl.alignment = _center()
    lbl.border = _thin_border()
    for col in [4, 5, 6]:
        ws.cell(row=row, column=col).fill = _fill(NAVY)
        ws.cell(row=row, column=col).border = _thin_border()
    val = ws.cell(row=row, column=7, value=round(final, 3))
    val.number_format = "0.000"
    val.font = _bold(12, WHITE)
    val.fill = _fill(NAVY)
    val.alignment = _center()
    val.border = _thin_border()

    row += 1
    ws.row_dimensions[row].height = 24
    ws.merge_cells(f"A{row}:C{row}")
    dl = ws.cell(row=row, column=1, value="Decision")
    dl.font = _bold(11, TEXT_DARK)
    dl.fill = _fill(LIGHT_BG)
    dl.alignment = _center()
    dl.border = _thin_border()
    for col in [4, 5, 6]:
        ws.cell(row=row, column=col).fill = _fill(LIGHT_BG)
        ws.cell(row=row, column=col).border = _thin_border()
    dv = ws.cell(row=row, column=7, value=verdict)
    dv.font = _bold(11, verdict_color)
    dv.fill = _fill(verdict_bg)
    dv.alignment = _center()
    dv.border = _thin_border()

    row += 2
    for text, color in [
        ("≥ 0.8  Trustworthy", "00875A"),
        ("0.6–0.8  Needs Review", "F79233"),
        ("< 0.6  Reject", "DE350B"),
    ]:
        ws.row_dimensions[row].height = 16
        c = ws.cell(row=row, column=1, value=text)
        c.font = _reg(9, color)
        c.alignment = _left()
        row += 1


def _write_detail_sheet(ws: object, param_name: str, result: dict, header_hex: str, score_fill: object) -> None:
    """Write a per-module detail sheet with sub-parameter scores and reasoning."""
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 65
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 14

    ws.row_dimensions[1].height = 28
    ws.merge_cells("A1:E1")
    t = ws["A1"]
    t.value = f"{param_name}  ·  Detailed Scorecard"
    t.font = Font(bold=True, size=13, color=WHITE, name="Arial")
    t.fill = _fill(header_hex)
    t.alignment = _center()

    ws.row_dimensions[2].height = 20
    for col, h in enumerate(["Sub-Parameter", "Reasoning / Evidence", "Weight", "Score", "Weighted"], 1):
        c = ws.cell(row=2, column=col, value=h)
        c.font = _bold(10, WHITE)
        c.fill = _fill(ROYAL_BLUE)
        c.alignment = _center()
        c.border = _thin_border()

    row = 3
    for sub in result.get("sub_scores", []):
        sub_name = sub["sub_parameter"]
        weight = sub.get("weight", 0.0)
        score_val = sub.get("score", 0.0)
        reasoning = sub.get("reasoning", "")
        weighted = weight * score_val

        ws.row_dimensions[row].height = 36

        c1 = ws.cell(row=row, column=1, value=sub_name)
        c1.font = _bold(10, TEXT_DARK)
        c1.fill = _fill(LIGHT_BG)
        c1.alignment = _left()
        c1.border = _thin_border()

        c2 = ws.cell(row=row, column=2, value=reasoning)
        c2.font = _reg(9, TEXT_MID)
        c2.fill = _fill("FFFFFF")
        c2.alignment = _left()
        c2.border = _thin_border()

        c3 = ws.cell(row=row, column=3, value=round(weight, 4))
        c3.number_format = "0.0000"
        c3.font = _reg(10)
        c3.fill = _fill(LIGHT_BG)
        c3.alignment = _center()
        c3.border = _thin_border()

        sc_color = "00875A" if score_val >= 0.7 else ("F79233" if score_val >= 0.4 else "DE350B")
        c4 = ws.cell(row=row, column=4, value=round(score_val, 3))
        c4.number_format = "0.000"
        c4.font = _bold(10, sc_color)
        c4.fill = _fill(score_fill)
        c4.alignment = _center()
        c4.border = _thin_border()

        c5 = ws.cell(row=row, column=5, value=round(weighted, 4))
        c5.number_format = "0.0000"
        c5.font = _reg(9, TEXT_MID)
        c5.fill = _fill("FFFFFF")
        c5.alignment = _center()
        c5.border = _thin_border()

        row += 1

    ws.row_dimensions[row].height = 22
    ws.merge_cells(f"A{row}:D{row}")
    ct = ws.cell(row=row, column=1, value="Parameter Score")
    ct.font = _bold(11, WHITE)
    ct.fill = _fill(header_hex)
    ct.alignment = _center()
    ct.border = _thin_border()
    for col in [2, 3, 4]:
        ws.cell(row=row, column=col).fill = _fill(header_hex)
        ws.cell(row=row, column=col).border = _thin_border()
    cv = ws.cell(row=row, column=5, value=round(result.get("score", 0.0), 4))
    cv.number_format = "0.0000"
    cv.font = _bold(12, WHITE)
    cv.fill = _fill(header_hex)
    cv.alignment = _center()
    cv.border = _thin_border()


def build_audit_excel(module_results: dict, primary_weights: dict, output_path: str) -> None:
    """Build and save a multi-sheet TickMark Excel workbook.

    Args:
        module_results: ``{parameter_name: result_dict}`` for every module that
            ran this audit.  Each result_dict must contain ``"score"`` and
            ``"sub_scores"`` keys (matching the shape returned by
            ``pii_service``, ``source_service``, etc.).
        primary_weights: ``{parameter_name: fraction_0_to_1}`` — the
            user-assigned weights from the sidebar.  Should sum to ~1.0;
            validate with ``weighting_service.validate_weights()`` before
            calling.
        output_path: File path where the ``.xlsx`` workbook will be saved.
    """
    wb = Workbook()
    ws_quality = wb.active
    _write_quality_sheet(ws_quality, module_results, primary_weights)

    for param_name, result in module_results.items():
        ws = wb.create_sheet(param_name[:31])
        _write_detail_sheet(
            ws,
            param_name,
            result,
            MODULE_COLORS.get(param_name, NAVY),
            MODULE_SCORE_FILLS.get(param_name, "EEF3FA"),
        )

    wb.save(output_path)
