import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
import os

from app.models.schemas import AttainmentResult

def generate_report(attainment: AttainmentResult, filepath: str, course_name: str, faculty_name: str, academic_year: str) -> str:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Total Attainment %"
    
    # Styles
    bold_font = Font(bold=True)
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
    fill_blue = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    fill_green = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    fill_yellow = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    
    # Headers
    ws.merge_cells("A1:E1")
    ws["A1"] = "QIS COLLEGE OF ENGINEERING AND TECHNOLOGY"
    ws["A1"].font = bold_font
    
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
    ws["A7"].font = bold_font
    
    ws["A9"] = "CO Attainments calculations"
    ws["A9"].font = bold_font
    
    ws["A11"] = "CO target set = 70% of (CO average obtained during mapping of CO Vs PO & PSO)"
    ws["A11"].font = bold_font
    
    ws["A12"] = "Total Marks % = CIE (40%)+ SEE (60%)"
    ws["A12"].font = bold_font
    
    # Percentage Section Header
    ws.merge_cells("A14:D14")
    ws["A14"] = "Direct attainment %"
    ws["A14"].font = bold_font
    ws["A14"].fill = fill_blue
    ws["A14"].alignment = center_align
    
    ws.merge_cells("F14:G14")
    ws["F14"] = "Indirect attainment %"
    ws["F14"].font = bold_font
    ws["F14"].fill = fill_blue
    ws["F14"].alignment = center_align
    
    ws.merge_cells("I14:L14")
    ws["I14"] = "Total attainment %"
    ws["I14"].font = bold_font
    ws["I14"].fill = fill_blue
    ws["I14"].alignment = center_align
    
    ws.merge_cells("N14:R14")
    ws["N14"] = "Course Attainment % Analysis"
    ws["N14"].font = bold_font
    ws["N14"].fill = fill_blue
    ws["N14"].alignment = center_align
    
    headers = [
        ("A15", "CO No."), ("B15", "CIE"), ("C15", "SEE"), ("D15", "Total"),
        ("F15", "CO No."), ("G15", "Course End Survey"),
        ("I15", "CO No."), ("J15", "Direct"), ("K15", "Indirect"), ("L15", "Total"),
        ("N15", "CO No."), ("O15", "CO Average"), ("P15", "CO Target"), ("Q15", "Attained"), ("R15", "Target Achieved")
    ]
    
    for cell, val in headers:
        ws[cell] = val
        ws[cell].font = bold_font
        ws[cell].alignment = center_align
        ws[cell].border = thin_border
        
    row_idx = 16
    for co in attainment.co_results:
        # direct
        ws[f"A{row_idx}"] = co.co_id
        ws[f"B{row_idx}"] = round(co.cie_percentage, 8)
        ws[f"C{row_idx}"] = round(co.see_percentage, 8)
        ws[f"D{row_idx}"] = round(co.direct_percentage, 8)
        
        # indirect
        ws[f"F{row_idx}"] = co.co_id
        ws[f"G{row_idx}"] = round(co.indirect_percentage, 8)
        
        # total
        ws[f"I{row_idx}"] = co.co_id
        ws[f"J{row_idx}"] = round(co.direct_percentage, 8)
        ws[f"K{row_idx}"] = round(co.indirect_percentage, 8)
        ws[f"L{row_idx}"] = round(co.total_percentage, 8)
        
        # analysis
        ws[f"N{row_idx}"] = co.co_id
        # CO Average = Target / 0.7 if we computed it that way
        co_avg = co.target_value / 0.7 if co.target_value else 0.0
        ws[f"O{row_idx}"] = round(co_avg, 2)
        ws[f"P{row_idx}"] = round(co.target_value, 2)
        ws[f"Q{row_idx}"] = round(co.total_percentage, 8)
        ws[f"R{row_idx}"] = "YES" if co.total_percentage >= co.target_value else "NO"
        
        for col in ["A", "B", "C", "D", "F", "G", "I", "J", "K", "L", "N", "O", "P", "Q", "R"]:
            ws[f"{col}{row_idx}"].border = thin_border
            ws[f"{col}{row_idx}"].alignment = center_align
            
        row_idx += 1
        
    # Average Row
    ws[f"A{row_idx}"] = "Average of CO"
    ws[f"A{row_idx}"].font = bold_font
    
    # Levels Section Header
    level_start_row = row_idx + 2
    ws.merge_cells(f"A{level_start_row}:D{level_start_row}")
    ws[f"A{level_start_row}"] = "Direct attainment Levels"
    ws[f"A{level_start_row}"].font = bold_font
    ws[f"A{level_start_row}"].fill = fill_green
    ws[f"A{level_start_row}"].alignment = center_align
    
    ws.merge_cells(f"F{level_start_row}:G{level_start_row}")
    ws[f"F{level_start_row}"] = "Indirect attainment Levels"
    ws[f"F{level_start_row}"].font = bold_font
    ws[f"F{level_start_row}"].fill = fill_green
    ws[f"F{level_start_row}"].alignment = center_align
    
    ws.merge_cells(f"I{level_start_row}:L{level_start_row}")
    ws[f"I{level_start_row}"] = "Total attainment Levels"
    ws[f"I{level_start_row}"].font = bold_font
    ws[f"I{level_start_row}"].fill = fill_green
    ws[f"I{level_start_row}"].alignment = center_align
    
    ws.merge_cells(f"N{level_start_row}:R{level_start_row}")
    ws[f"N{level_start_row}"] = "Course Attainment Levels Analysis"
    ws[f"N{level_start_row}"].font = bold_font
    ws[f"N{level_start_row}"].fill = fill_green
    ws[f"N{level_start_row}"].alignment = center_align
    
    level_header_row = level_start_row + 1
    for cell, val in headers:
        cell_ref = cell.replace("15", str(level_header_row))
        ws[cell_ref] = val
        ws[cell_ref].font = bold_font
        ws[cell_ref].alignment = center_align
        ws[cell_ref].border = thin_border
        
    row_idx = level_header_row + 1
    for co in attainment.co_results:
        ws[f"A{row_idx}"] = co.co_id
        ws[f"B{row_idx}"] = co.cie_level
        ws[f"C{row_idx}"] = co.see_level
        ws[f"D{row_idx}"] = round(co.direct_level, 3)
        
        ws[f"F{row_idx}"] = co.co_id
        ws[f"G{row_idx}"] = round(co.survey_grade, 2)
        
        ws[f"I{row_idx}"] = co.co_id
        ws[f"J{row_idx}"] = round(co.direct_level, 3)
        ws[f"K{row_idx}"] = round(co.survey_grade, 2)
        ws[f"L{row_idx}"] = round(co.total_level, 3)
        
        ws[f"N{row_idx}"] = co.co_id
        co_avg = co.target_value / 0.7 if co.target_value else 0.0
        ws[f"O{row_idx}"] = round(co_avg, 3)
        ws[f"P{row_idx}"] = round(co.target_value, 3)
        ws[f"Q{row_idx}"] = round(co.total_level, 3)
        ws[f"R{row_idx}"] = co.attained
        
        for col in ["A", "B", "C", "D", "F", "G", "I", "J", "K", "L", "N", "O", "P", "Q", "R"]:
            ws[f"{col}{row_idx}"].border = thin_border
            ws[f"{col}{row_idx}"].alignment = center_align
            
        row_idx += 1
        
    ws[f"A{row_idx}"] = "Average of CO"
    ws[f"A{row_idx}"].font = bold_font
    
    # PO Section
    po_start_row = row_idx + 2
    ws.merge_cells(f"A{po_start_row}:R{po_start_row}")
    ws[f"A{po_start_row}"] = "Course Contribution towards POs and PSOs attainment"
    ws[f"A{po_start_row}"].font = bold_font
    
    po_header_row = po_start_row + 2
    ws[f"A{po_header_row}"] = f"Course Code: {course_name}"
    ws.merge_cells(f"C{po_header_row}:P{po_header_row}")
    ws[f"C{po_header_row}"] = "ASSESSMENT OF POs and PSOs through the COURSE"
    ws[f"C{po_header_row}"].font = bold_font
    ws[f"C{po_header_row}"].alignment = center_align
    
    ws[f"Q{po_header_row}"] = "Avg"
    
    # Write PO Headers
    col_idx = 3 # C
    po_ids = [po.po_id for po in attainment.po_results]
    po_row = po_header_row + 1
    
    for po_id in po_ids:
        cell = ws.cell(row=po_row, column=col_idx)
        cell.value = po_id
        cell.font = bold_font
        cell.alignment = center_align
        cell.border = thin_border
        col_idx += 1
        
    # Write PO Averages
    avg_row = po_row + 1
    ws[f"A{avg_row}"] = "PO Avg"
    col_idx = 3
    for po in attainment.po_results:
        cell = ws.cell(row=avg_row, column=col_idx)
        cell.value = round(po.mapping_avg, 3)
        cell.alignment = center_align
        cell.border = thin_border
        col_idx += 1
        
    # Write PO Attainment
    att_row = avg_row + 1
    ws[f"A{att_row}"] = "PO Attainment"
    col_idx = 3
    for po in attainment.po_results:
        cell = ws.cell(row=att_row, column=col_idx)
        cell.value = round(po.attainment_value, 3)
        cell.alignment = center_align
        cell.border = thin_border
        col_idx += 1
        
    # Write PO Target
    tgt_row = att_row + 1
    ws[f"A{tgt_row}"] = "PO Target"
    col_idx = 3
    for po in attainment.po_results:
        cell = ws.cell(row=tgt_row, column=col_idx)
        cell.value = round(po.target_value, 3)
        cell.alignment = center_align
        cell.border = thin_border
        col_idx += 1
        
    # Write Target Achieved
    ach_row = tgt_row + 1
    ws[f"A{ach_row}"] = "Target Achieved"
    col_idx = 3
    for po in attainment.po_results:
        cell = ws.cell(row=ach_row, column=col_idx)
        cell.value = po.target_met
        cell.alignment = center_align
        cell.border = thin_border
        col_idx += 1

    wb.save(filepath)
    return filepath
