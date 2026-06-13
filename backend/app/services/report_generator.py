"""
Report Generator — NBA-compliant Excel output.

Generates a formatted .xlsx report with:
  - Total Attainment % (percentages section)
  - Total Attainment Levels (levels section)
  - CO-PO/PSO Mapping Matrix
  - PO/PSO Attainment Summary (with Weightage row)
"""

import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
import os

from app.models.schemas import AttainmentResult


def generate_report(
    attainment: AttainmentResult,
    filepath: str,
    course_name: str,
    faculty_name: str,
    academic_year: str,
) -> str:
    """Generate a formatted Excel attainment report."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Total Attainment %"

    # ── Styles ───────────────────────────────────────────────────
    bold_font = Font(bold=True)
    bold_white = Font(bold=True, color="FFFFFF")
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )
    fill_blue = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    fill_green = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    fill_yellow = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    fill_dark_blue = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    fill_yes = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    fill_no = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

    def _style_cell(cell, font=None, fill=None, align=center_align, border=thin_border):
        if font:
            cell.font = font
        if fill:
            cell.fill = fill
        if align:
            cell.alignment = align
        if border:
            cell.border = border

    # ── Header ───────────────────────────────────────────────────
    ws.merge_cells("A1:R1")
    ws["A1"] = "QIS COLLEGE OF ENGINEERING AND TECHNOLOGY"
    ws["A1"].font = Font(bold=True, size=14)

    ws.merge_cells("A3:R3")
    ws["A3"] = f"Academic Year: {academic_year}    Class: II B. Tech. II Sem.    Section(s): ALL"
    ws["A3"].font = bold_font

    ws.merge_cells("A4:R4")
    ws["A4"] = f"Course Name: {course_name}"
    ws["A4"].font = bold_font

    ws.merge_cells("A5:R5")
    ws["A5"] = f"Faculty Name: {faculty_name}"
    ws["A5"].font = bold_font

    ws.merge_cells("A7:R7")
    ws["A7"] = "Course Outcomes Contribution towards POs and PSOs attainment"
    ws["A7"].font = Font(bold=True, size=12)

    ws["A9"] = "CO Attainments calculations"
    ws["A9"].font = bold_font

    ws["A11"] = "CO target set = 70% of (CO average obtained during mapping of CO Vs PO & PSO)"
    ws["A11"].font = bold_font

    ws["A12"] = "Total Marks % = CIE (40%) + SEE (60%)    |    Total Attainment = Direct (80%) + Indirect (20%)"
    ws["A12"].font = bold_font

    # ══════════════════════════════════════════════════════════════
    # SECTION A: PERCENTAGE TABLES
    # ══════════════════════════════════════════════════════════════

    # ── Section headers (row 14) ─────────────────────────────────
    section_headers = [
        ("A14:D14", "Direct Attainment %"),
        ("F14:G14", "Indirect Attainment %"),
        ("I14:L14", "Total Attainment %"),
        ("N14:R14", "Course Attainment % Analysis"),
    ]
    for merge_range, title in section_headers:
        ws.merge_cells(merge_range)
        cell = ws[merge_range.split(":")[0]]
        cell.value = title
        _style_cell(cell, font=bold_white, fill=fill_dark_blue)

    # ── Column headers (row 15) ──────────────────────────────────
    pct_headers = [
        ("A15", "CO No."), ("B15", "CIE"), ("C15", "SEE"), ("D15", "Total"),
        ("F15", "CO No."), ("G15", "Course End Survey"),
        ("I15", "CO No."), ("J15", "Direct"), ("K15", "Indirect"), ("L15", "Total"),
        ("N15", "CO No."), ("O15", "CO Average"), ("P15", "CO Target"),
        ("Q15", "Attained"), ("R15", "Target Achieved"),
    ]
    for cell_ref, val in pct_headers:
        ws[cell_ref] = val
        _style_cell(ws[cell_ref], font=bold_font, fill=fill_blue)

    # ── Data rows ────────────────────────────────────────────────
    row_idx = 16
    for co in attainment.co_results:
        co_avg = co.target_value / 0.7 if co.target_value > 0 else 0.0

        data_cells = [
            ("A", co.co_id), ("B", round(co.cie_percentage, 2)),
            ("C", round(co.see_percentage, 2)), ("D", round(co.direct_percentage, 2)),
            ("F", co.co_id), ("G", round(co.indirect_percentage, 2)),
            ("I", co.co_id), ("J", round(co.direct_percentage, 2)),
            ("K", round(co.indirect_percentage, 2)), ("L", round(co.total_percentage, 2)),
            ("N", co.co_id), ("O", round(co_avg, 2)), ("P", round(co.target_value, 2)),
            ("Q", round(co.total_percentage, 2)),
            ("R", co.attained),
        ]
        for col, val in data_cells:
            cell = ws[f"{col}{row_idx}"]
            cell.value = val
            _style_cell(cell)
            # Conditional formatting for YES/NO
            if col == "R":
                cell.fill = fill_yes if val == "YES" else fill_no

        row_idx += 1

    # Average row
    avg_row = row_idx
    ws[f"A{avg_row}"] = "Average"
    ws[f"A{avg_row}"].font = bold_font
    if attainment.co_results:
        n = len(attainment.co_results)
        ws[f"D{avg_row}"] = round(sum(c.direct_percentage for c in attainment.co_results) / n, 2)
        ws[f"G{avg_row}"] = round(sum(c.indirect_percentage for c in attainment.co_results) / n, 2)
        ws[f"L{avg_row}"] = round(sum(c.total_percentage for c in attainment.co_results) / n, 2)
        for col in ["D", "G", "L"]:
            _style_cell(ws[f"{col}{avg_row}"], font=bold_font, fill=fill_yellow)

    # ══════════════════════════════════════════════════════════════
    # SECTION B: LEVEL TABLES
    # ══════════════════════════════════════════════════════════════

    level_start_row = avg_row + 2

    level_section_headers = [
        (f"A{level_start_row}:D{level_start_row}", "Direct Attainment Levels"),
        (f"F{level_start_row}:G{level_start_row}", "Indirect Attainment Levels"),
        (f"I{level_start_row}:L{level_start_row}", "Total Attainment Levels"),
        (f"N{level_start_row}:R{level_start_row}", "Course Attainment Levels Analysis"),
    ]
    for merge_range, title in level_section_headers:
        ws.merge_cells(merge_range)
        cell = ws[merge_range.split(":")[0]]
        cell.value = title
        _style_cell(cell, font=bold_white, fill=fill_dark_blue)

    level_header_row = level_start_row + 1
    level_headers = [
        ("A", "CO No."), ("B", "CIE"), ("C", "SEE"), ("D", "Total"),
        ("F", "CO No."), ("G", "Survey Grade"),
        ("I", "CO No."), ("J", "Direct"), ("K", "Indirect"), ("L", "Total"),
        ("N", "CO No."), ("O", "CO Avg"), ("P", "CO Target"),
        ("Q", "Attained"), ("R", "Target Achieved"),
    ]
    for col, val in level_headers:
        cell = ws[f"{col}{level_header_row}"]
        cell.value = val
        _style_cell(cell, font=bold_font, fill=fill_green)

    row_idx = level_header_row + 1
    for co in attainment.co_results:
        co_avg = co.target_value / 0.7 if co.target_value > 0 else 0.0

        data_cells = [
            ("A", co.co_id), ("B", co.cie_level),
            ("C", co.see_level), ("D", round(co.direct_level, 3)),
            ("F", co.co_id), ("G", round(co.survey_grade, 2)),
            ("I", co.co_id), ("J", round(co.direct_level, 3)),
            ("K", round(co.survey_grade, 2)), ("L", round(co.total_level, 3)),
            ("N", co.co_id), ("O", round(co_avg, 3)),
            ("P", round(co.target_value, 3)),
            ("Q", round(co.total_level, 3)),
            ("R", co.attained),
        ]
        for col, val in data_cells:
            cell = ws[f"{col}{row_idx}"]
            cell.value = val
            _style_cell(cell)
            if col == "R":
                cell.fill = fill_yes if val == "YES" else fill_no

        row_idx += 1

    # Average row for levels
    avg_lvl_row = row_idx
    ws[f"A{avg_lvl_row}"] = "Average"
    ws[f"A{avg_lvl_row}"].font = bold_font
    if attainment.co_results:
        n = len(attainment.co_results)
        ws[f"D{avg_lvl_row}"] = round(sum(c.direct_level for c in attainment.co_results) / n, 3)
        ws[f"G{avg_lvl_row}"] = round(sum(c.survey_grade for c in attainment.co_results) / n, 2)
        ws[f"L{avg_lvl_row}"] = round(attainment.course_attainment_avg, 3)
        for col in ["D", "G", "L"]:
            _style_cell(ws[f"{col}{avg_lvl_row}"], font=bold_font, fill=fill_yellow)

    # ══════════════════════════════════════════════════════════════
    # SECTION C: PO/PSO ATTAINMENT
    # ══════════════════════════════════════════════════════════════

    po_start_row = avg_lvl_row + 3
    ws.merge_cells(f"A{po_start_row}:R{po_start_row}")
    ws[f"A{po_start_row}"] = "Course Contribution towards POs and PSOs attainment"
    _style_cell(ws[f"A{po_start_row}"], font=Font(bold=True, size=12), fill=fill_dark_blue,
                align=Alignment(horizontal="center", vertical="center"))
    ws[f"A{po_start_row}"].font = Font(bold=True, size=12, color="FFFFFF")

    # PO table header
    po_header_row = po_start_row + 2
    ws[f"A{po_header_row}"] = "Course"
    ws[f"B{po_header_row}"] = course_name
    ws[f"B{po_header_row}"].font = bold_font

    po_ids = [po.po_id for po in attainment.po_results]

    # PO column headers
    po_label_row = po_header_row + 1
    ws[f"A{po_label_row}"] = ""
    _style_cell(ws[f"A{po_label_row}"], font=bold_font, fill=fill_blue)

    col_idx = 2  # Start from column B
    for po_id in po_ids:
        cell = ws.cell(row=po_label_row, column=col_idx)
        cell.value = po_id
        _style_cell(cell, font=bold_font, fill=fill_blue)
        col_idx += 1

    # Row: PO Avg
    r = po_label_row + 1
    ws[f"A{r}"] = "PO Avg"
    _style_cell(ws[f"A{r}"], font=bold_font)
    col_idx = 2
    for po in attainment.po_results:
        cell = ws.cell(row=r, column=col_idx)
        cell.value = round(po.mapping_avg, 5)
        _style_cell(cell)
        col_idx += 1

    # Row: PO Weightage
    r += 1
    ws[f"A{r}"] = "PO Weightage"
    _style_cell(ws[f"A{r}"], font=bold_font)
    col_idx = 2
    for po in attainment.po_results:
        cell = ws.cell(row=r, column=col_idx)
        cell.value = round(po.po_weightage, 5)
        _style_cell(cell)
        col_idx += 1

    # Row: PO Target
    r += 1
    ws[f"A{r}"] = "PO Target"
    _style_cell(ws[f"A{r}"], font=bold_font)
    col_idx = 2
    for po in attainment.po_results:
        cell = ws.cell(row=r, column=col_idx)
        cell.value = round(po.target_value, 5)
        _style_cell(cell)
        col_idx += 1

    # Row: PO Attainment
    r += 1
    ws[f"A{r}"] = "PO Attainment"
    _style_cell(ws[f"A{r}"], font=bold_font, fill=fill_yellow)
    col_idx = 2
    for po in attainment.po_results:
        cell = ws.cell(row=r, column=col_idx)
        cell.value = round(po.attainment_value, 5)
        _style_cell(cell, fill=fill_yellow)
        col_idx += 1

    # Row: Target Achieved
    r += 1
    ws[f"A{r}"] = "Target Achieved"
    _style_cell(ws[f"A{r}"], font=bold_font)
    col_idx = 2
    for po in attainment.po_results:
        cell = ws.cell(row=r, column=col_idx)
        cell.value = po.target_met
        fill = fill_yes if po.target_met == "YES" else fill_no
        _style_cell(cell, font=bold_font, fill=fill)
        col_idx += 1

    # ── Column widths ────────────────────────────────────────────
    for col_letter in ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L",
                       "M", "N", "O", "P", "Q", "R"]:
        ws.column_dimensions[col_letter].width = 14

    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["E"].width = 3  # Gap column
    ws.column_dimensions["H"].width = 3  # Gap column
    ws.column_dimensions["M"].width = 3  # Gap column

    wb.save(filepath)
    return filepath
