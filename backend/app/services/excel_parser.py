"""
Excel Parser Service — V2

Parses the CO-PO Attainment workbook by detecting sheets BY NAME and
extracting data from their known layouts.

Workbook structure (from inspection):
  'Internal Marks'        — Raw student marks with MID-I/II + Quiz + Assignment per CO
  'Sheet2'                — Consolidated internal totals (MID-I Total, MID-II Total, Final)
  'External Marks'        — Question marks + pre-computed CO totals (cols 26-31)
  'Sheet3'                — Master CO-wise breakdown with D/Q/T per CO
  'Internal Evaluation'   — CIE assessment summary with percentages
  'External Evaluation'   — SEE assessment summary with percentages
  'Course End Survey'     — Likert-scale survey responses per CO
  'Total Attainment %'    — Output sheet (we replicate this)
"""

from __future__ import annotations

import logging
import math
import re
from pathlib import Path
from typing import Any, Optional

import openpyxl

from app.models.schemas import (
    COPOMapping,
    StudentExternalMarks,
    StudentInternalMarks,
    SurveyResponse,
)

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────

def _safe_float(val: Any, default: float = 0.0) -> float:
    """Convert a cell value to float, treating AB/None/blanks as default."""
    if val is None:
        return default
    if isinstance(val, str):
        val = val.strip()
        if val.upper() in ("AB", "A", "ABSENT", "-", ""):
            return default
        try:
            return float(val)
        except ValueError:
            return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _safe_int(val: Any, default: int = 0) -> int:
    """Convert a cell value to int."""
    return int(_safe_float(val, float(default)))


def _safe_str(val: Any, default: str = "") -> str:
    """Convert a cell value to string."""
    if val is None:
        return default
    return str(val).strip()


def _is_absent(row_values: list) -> bool:
    """Check if a student row indicates absence (all marks are AB or 0)."""
    for v in row_values:
        if isinstance(v, str) and v.strip().upper() in ("AB", "ABSENT"):
            return True
    return False


# ──────────────────────────────────────────────────────────────────────
# Internal Marks Parser (from 'Internal Marks' sheet)
# ──────────────────────────────────────────────────────────────────────

def _parse_internal_marks(wb: openpyxl.Workbook) -> tuple[list[StudentInternalMarks], int]:
    """
    Parse the 'Internal Marks' sheet for per-CO marks.
    
    Layout:
      Row 1: Headers — S.No, Rollnumber, Name, then CO columns
      Row 2: Sub-headers for MID blocks
      Row 3: More sub-headers (D, Q, T per CO)
      Row 4+: Student data
    
    Also tries 'Sheet3' which has a cleaner per-CO layout.
    """
    students = []
    num_cos = 6  # default
    
    # Try 'Sheet3' first (master CO breakdown with D/Q/T per CO)
    if 'Sheet3' in wb.sheetnames:
        ws = wb['Sheet3']
        students, num_cos = _parse_sheet3(ws)
        if students:
            return students, num_cos
    
    # Fallback: try 'Internal Marks' sheet
    if 'Internal Marks' in wb.sheetnames:
        ws = wb['Internal Marks']
        students, num_cos = _parse_internal_marks_sheet(ws)
        if students:
            return students, num_cos
    
    return students, num_cos


def _parse_sheet3(ws) -> tuple[list[StudentInternalMarks], int]:
    """
    Parse Sheet3 — Master CO-wise breakdown.
    
    Structure (from inspection):
      Row 1: Course Name, COS, CO1(col3), CO2(col13), CO3(col23), CO4(col33), CO5(col43)
      Row 5: Column headers with max marks info
      Row 6: D, Q, T sub-columns per CO
      Row 7+: Student data
      
    Each CO block spans 10 columns:
      D(Descriptive), Q(Quiz), T(Total), TL(threshold check),
      Assignment, TL, External, TL, Survey, TL
    """
    students = []
    
    # Detect CO positions from Row 1
    row1 = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
    co_start_cols = []  # 0-indexed column positions where each CO block starts
    
    for c_idx, val in enumerate(row1):
        if val and isinstance(val, str) and re.match(r'^CO\d+$', val.strip()):
            co_start_cols.append(c_idx + 1)  # Convert to 1-indexed
    
    num_cos = len(co_start_cols)
    if num_cos == 0:
        logger.warning("Sheet3: Could not detect CO columns from row 1")
        return [], 0
    
    logger.info("Sheet3: Detected %d COs at columns: %s", num_cos, co_start_cols)
    
    # Parse student rows starting from row 7
    for row_idx in range(7, ws.max_row + 1):
        sno_val = ws.cell(row=row_idx, column=1).value
        roll_val = ws.cell(row=row_idx, column=2).value
        
        if sno_val is None or roll_val is None:
            continue
        
        try:
            sno = int(_safe_float(sno_val))
        except (ValueError, TypeError):
            continue
        
        if sno <= 0:
            continue
        
        roll_no = _safe_str(roll_val)
        name = ""  # Sheet3 doesn't have names, we'll fill from Sheet2
        
        mid1_subj = {}
        mid1_obj = {}
        mid2_subj = {}
        mid2_obj = {}
        assignment = {}
        
        for co_idx, start_col in enumerate(co_start_cols):
            co_key = f"CO{co_idx + 1}"
            
            # Within each CO block: D(+0), Q(+1), T(+2)
            d_val = _safe_float(ws.cell(row=row_idx, column=start_col).value)
            q_val = _safe_float(ws.cell(row=row_idx, column=start_col + 1).value)
            
            mid1_subj[co_key] = d_val
            mid1_obj[co_key] = q_val
            
            # Assignment is at offset +4 from CO start
            assign_val = _safe_float(ws.cell(row=row_idx, column=start_col + 4).value)
            assignment[co_key] = assign_val
        
        student = StudentInternalMarks(
            sno=sno,
            roll_no=roll_no,
            name=name,
            mid1_subjective=mid1_subj,
            mid1_objective=mid1_obj,
            mid2_subjective=mid2_subj,
            mid2_objective=mid2_obj,
            assignment=assignment,
        )
        students.append(student)
    
    logger.info("Sheet3: Parsed %d students with %d COs", len(students), num_cos)
    return students, num_cos


def _parse_internal_marks_sheet(ws) -> tuple[list[StudentInternalMarks], int]:
    """
    Parse 'Internal Marks' sheet — raw student marks.
    
    Layout from inspection:
      Row 1: S.No, Rollnumber, Name... then MID-I columns, MID-II columns, Assignment columns
      Row 2: Sub-headers
      Row 3+: Student data
    """
    students = []
    num_cos = 6
    
    # Detect structure from row 1 headers
    headers = []
    for c in range(1, ws.max_column + 1):
        val = ws.cell(row=1, column=c).value
        headers.append(_safe_str(val))
    
    # Find key column positions
    name_col = None
    roll_col = None
    sno_col = None
    
    for i, h in enumerate(headers):
        h_lower = h.lower()
        if 'name' in h_lower and name_col is None:
            name_col = i + 1
        if 'roll' in h_lower and roll_col is None:
            roll_col = i + 1
        if 's.no' in h_lower or 's. no' in h_lower or h_lower == 'sno':
            sno_col = i + 1
    
    if sno_col is None:
        sno_col = 1
    if roll_col is None:
        roll_col = 2
    if name_col is None:
        name_col = 3
    
    # Parse student rows
    for row_idx in range(3, ws.max_row + 1):
        sno_val = ws.cell(row=row_idx, column=sno_col).value
        if sno_val is None:
            continue
        try:
            sno = int(_safe_float(sno_val))
        except (ValueError, TypeError):
            continue
        if sno <= 0:
            continue
        
        roll_no = _safe_str(ws.cell(row=row_idx, column=roll_col).value)
        name = _safe_str(ws.cell(row=row_idx, column=name_col).value)
        
        student = StudentInternalMarks(
            sno=sno,
            roll_no=roll_no,
            name=name,
            mid1_subjective={},
            mid1_objective={},
            mid2_subjective={},
            mid2_objective={},
            assignment={},
        )
        students.append(student)
    
    logger.info("Internal Marks sheet: Parsed %d students", len(students))
    return students, num_cos


# ──────────────────────────────────────────────────────────────────────
# Consolidated Internal (Sheet2) — fills in totals
# ──────────────────────────────────────────────────────────────────────

def _parse_sheet2(wb: openpyxl.Workbook, students: list[StudentInternalMarks]) -> list[StudentInternalMarks]:
    """
    Parse 'Sheet2' for consolidated internal totals.
    
    Layout:
      Row 2: Internal-I(B), Internal-II(E), Assignment(H)
      Row 3: Mid-I(B), Quiz-I(C), Total(D), Mid-II(E), Quiz-II(F), Total(G),
              Assign(H), Total(I), Final(J), A-I(K), A-II(L)
      Row 4+: Student data matching the order of Internal Marks sheet
    """
    if 'Sheet2' not in wb.sheetnames:
        return students
    
    ws = wb['Sheet2']
    
    # Map: B=2=mid1_score, C=3=quiz1, D=4=mid1_total, E=5=mid2_score,
    #       F=6=quiz2, G=7=mid2_total, H=8=assign, I=9=assign_total,
    #       J=10=final, K=11=assign1, L=12=assign2
    
    row_idx = 4  # Data starts at row 4
    for student in students:
        if row_idx > ws.max_row:
            break
        
        mid1_total = _safe_float(ws.cell(row=row_idx, column=4).value)
        mid2_total = _safe_float(ws.cell(row=row_idx, column=7).value)
        assign_total = _safe_float(ws.cell(row=row_idx, column=9).value)
        final_internal = _safe_float(ws.cell(row=row_idx, column=10).value)
        
        student.mid1_total = mid1_total
        student.mid2_total = mid2_total
        student.assignment_total = assign_total
        student.final_internal = final_internal
        
        # Compute percent_cal from totals
        max_mid = max(mid1_total, mid2_total)
        min_mid = min(mid1_total, mid2_total)
        student.percent_cal = float(math.ceil(0.8 * max_mid + 0.2 * min_mid))
        
        row_idx += 1
    
    logger.info("Sheet2: Updated %d students with consolidated totals", len(students))
    return students


# ──────────────────────────────────────────────────────────────────────
# External Marks Parser
# ──────────────────────────────────────────────────────────────────────

def _parse_external_marks(wb: openpyxl.Workbook) -> tuple[list[StudentExternalMarks], dict[str, float], int]:
    """
    Parse 'External Marks' sheet.
    
    Layout (from inspection):
      Row 1: S.No(1), Rollnumber(2), Marks(3), SLIP barcode(4),
              Q1(5-18 individual), Total(19), Q2-Q7(20-25 Part-B),
              CO1(26), CO2(27), CO3(28), CO4(29), CO5(30), CO6(31)
      Row 2: Sub-unit labels
      Row 3+: Student data
    """
    students = []
    co_max_marks = {}
    num_cos = 6
    
    sheet_name = 'External Marks'
    if sheet_name not in wb.sheetnames:
        logger.warning("'External Marks' sheet not found")
        return students, co_max_marks, num_cos
    
    ws = wb[sheet_name]
    
    # Detect CO columns from Row 1 (look for "CO1", "CO2", etc.)
    co_columns = {}  # {co_key: column_index}
    row1 = {c: ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)}
    
    for col_idx, val in row1.items():
        if val and isinstance(val, str):
            match = re.match(r'^(CO\d+)$', val.strip())
            if match:
                co_columns[match.group(1)] = col_idx
    
    if not co_columns:
        # Fallback: columns 26-31 based on inspection
        for i in range(6):
            co_columns[f"CO{i+1}"] = 26 + i
    
    num_cos = len(co_columns)
    logger.info("External Marks: Detected %d COs at columns: %s", num_cos, co_columns)
    
    # Detect max marks per CO from all student data
    co_max_values = {co: 0.0 for co in co_columns}
    
    # Parse student rows starting from row 3
    for row_idx in range(3, ws.max_row + 1):
        sno_val = ws.cell(row=row_idx, column=1).value
        roll_val = ws.cell(row=row_idx, column=2).value
        
        if sno_val is None or roll_val is None:
            continue
        
        try:
            sno = int(_safe_float(sno_val))
        except (ValueError, TypeError):
            continue
        
        if sno <= 0:
            continue
        
        roll_no = _safe_str(roll_val)
        total_marks = _safe_float(ws.cell(row=row_idx, column=3).value)  # Marks column
        
        # Check for absent
        is_absent_flag = False
        marks_val = ws.cell(row=row_idx, column=3).value
        if isinstance(marks_val, str) and marks_val.strip().upper() in ("AB", "ABSENT"):
            is_absent_flag = True
        
        # Extract CO marks
        co_marks = {}
        for co_key, col_idx in co_columns.items():
            val = _safe_float(ws.cell(row=row_idx, column=col_idx).value)
            co_marks[co_key] = val
            if val > co_max_values[co_key]:
                co_max_values[co_key] = val
        
        # Name: External Marks sheet doesn't have names in the standard columns
        # We'll try to get it from column 3 if it's text, else leave empty
        name = ""
        
        student = StudentExternalMarks(
            sno=sno,
            roll_no=roll_no,
            name=name,
            co_marks=co_marks,
            total=total_marks,
            is_absent=is_absent_flag,
        )
        students.append(student)
    
    # Set max marks — use detected maximums, rounded up to reasonable values
    for co_key, max_val in co_max_values.items():
        # Round up to nearest 5 or use as-is
        co_max_marks[co_key] = max(max_val, 1.0)
    
    logger.info("External Marks: Parsed %d students, max marks: %s", len(students), co_max_marks)
    return students, co_max_marks, num_cos


# ──────────────────────────────────────────────────────────────────────
# Course End Survey Parser
# ──────────────────────────────────────────────────────────────────────

def _parse_survey(wb: openpyxl.Workbook) -> list[SurveyResponse]:
    """
    Parse 'Course End Survey' sheet.
    
    Layout (from inspection):
      Row 1: College name (merged)
      Row 3: Academic Year
      Row 4: Course Name
      Row 5: Faculty Name
      Row 7: Header: 'INDIRECT ASSESSMENT', col10='No. of Students'
      Row 8: CO No.(1), Description(2), Levels: 5(3), 4(4), 3(5), 2(6), 1(7), GRADE(8), % age(9)
      Row 9+: Data rows per CO
    """
    responses = []
    
    sheet_name = 'Course End Survey'
    if sheet_name not in wb.sheetnames:
        logger.warning("'Course End Survey' sheet not found")
        return responses
    
    ws = wb[sheet_name]
    
    # Find the header row (contains 'CO No.' or 'GRADE')
    header_row = 8  # Default from inspection
    for r in range(1, min(15, ws.max_row + 1)):
        val = _safe_str(ws.cell(row=r, column=1).value).lower()
        if 'co no' in val or 'co_no' in val:
            header_row = r
            break
        val8 = _safe_str(ws.cell(row=r, column=8).value).lower()
        if 'grade' in val8:
            header_row = r
            break
    
    logger.info("Survey: Header row detected at row %d", header_row)
    
    # Parse data rows after header
    for row_idx in range(header_row + 1, ws.max_row + 1):
        co_id = _safe_str(ws.cell(row=row_idx, column=1).value)
        if not co_id:
            continue
        
        # Skip summary/total rows
        if 'total' in co_id.lower() or 'average' in co_id.lower():
            continue
        
        co_statement = _safe_str(ws.cell(row=row_idx, column=2).value)
        
        # Likert scale counts: col 3=5(SA), col 4=4(A), col 5=3(N), col 6=2(D), col 7=1(SD)
        strongly_agree = _safe_int(ws.cell(row=row_idx, column=3).value)
        agree = _safe_int(ws.cell(row=row_idx, column=4).value)
        neutral = _safe_int(ws.cell(row=row_idx, column=5).value)
        disagree = _safe_int(ws.cell(row=row_idx, column=6).value)
        strongly_disagree = _safe_int(ws.cell(row=row_idx, column=7).value)
        
        # Pre-computed values
        grade = _safe_float(ws.cell(row=row_idx, column=8).value)
        percentage = _safe_float(ws.cell(row=row_idx, column=9).value)
        
        total_responses = strongly_agree + agree + neutral + disagree + strongly_disagree
        
        response = SurveyResponse(
            co_id=co_id,
            co_statement=co_statement,
            C=strongly_agree,
            D=agree,
            E=neutral,
            F=disagree,
            G=strongly_disagree,
            total_responses=total_responses,
            grade=grade,
            percentage=percentage,
        )
        responses.append(response)
    
    logger.info("Survey: Parsed %d CO responses", len(responses))
    return responses


# ──────────────────────────────────────────────────────────────────────
# Evaluation Summary Parsers (assessment percentages)
# ──────────────────────────────────────────────────────────────────────

def _parse_evaluation_summary(wb: openpyxl.Workbook, sheet_name: str) -> dict[str, float]:
    """
    Parse 'Internal Evaluation' or 'External Evaluation' summary sheets
    to extract pre-computed CO-wise assessment percentages.
    
    These sheets have a summary table with:
      - Row with "Assessment" or "Assessment %" in a cell
      - CO-wise percentage values in that row or nearby
    """
    pcts = {}
    
    if sheet_name not in wb.sheetnames:
        return pcts
    
    ws = wb[sheet_name]
    
    # Scan for assessment percentage row
    for row_idx in range(1, ws.max_row + 1):
        for col_idx in range(1, min(ws.max_column + 1, 40)):
            val = _safe_str(ws.cell(row=row_idx, column=col_idx).value).lower()
            if 'assessment' in val and '%' in val:
                # Found it — read CO values from this row
                logger.info("%s: Found assessment %% at row %d, col %d", sheet_name, row_idx, col_idx)
                
                # Look for CO values in subsequent columns
                for c in range(col_idx + 1, min(ws.max_column + 1, col_idx + 20)):
                    cell_val = ws.cell(row=row_idx, column=c).value
                    if cell_val is not None:
                        pct = _safe_float(cell_val)
                        if 0 < pct <= 100:
                            co_key = f"CO{len(pcts) + 1}"
                            pcts[co_key] = pct
                
                if pcts:
                    return pcts
    
    # Alternative: look for a row with "No. of Students Scored Benchmark" pattern
    for row_idx in range(1, ws.max_row + 1):
        for col_idx in range(1, min(ws.max_column + 1, 10)):
            val = _safe_str(ws.cell(row=row_idx, column=col_idx).value).lower()
            if 'assessment' in val:
                # Try reading percentage values from nearby rows
                for check_row in range(row_idx, min(row_idx + 5, ws.max_row + 1)):
                    for c in range(col_idx + 1, min(ws.max_column + 1, col_idx + 20)):
                        cell_val = ws.cell(row=check_row, column=c).value
                        if cell_val is not None:
                            pct = _safe_float(cell_val)
                            if 0 < pct <= 100:
                                co_key = f"CO{len(pcts) + 1}"
                                pcts[co_key] = pct
                    if pcts:
                        return pcts
    
    logger.info("%s: Could not find assessment percentages", sheet_name)
    return pcts


# ──────────────────────────────────────────────────────────────────────
# Name Resolver — fills in student names across sheets
# ──────────────────────────────────────────────────────────────────────

def _resolve_names(
    internal_students: list[StudentInternalMarks],
    external_students: list[StudentExternalMarks],
    wb: openpyxl.Workbook,
) -> None:
    """
    Fill in student names by cross-referencing roll numbers across sheets.
    Internal Marks sheet has Name in column 3.
    """
    # Build roll_no -> name mapping from 'Internal Marks' sheet
    name_map = {}
    
    if 'Internal Marks' in wb.sheetnames:
        ws = wb['Internal Marks']
        for row_idx in range(2, ws.max_row + 1):
            roll = _safe_str(ws.cell(row=row_idx, column=2).value)
            name = _safe_str(ws.cell(row=row_idx, column=3).value)
            if roll and name:
                name_map[roll] = name
    
    # Apply names
    for student in internal_students:
        if not student.name and student.roll_no in name_map:
            student.name = name_map[student.roll_no]
    
    for student in external_students:
        if not student.name and student.roll_no in name_map:
            student.name = name_map[student.roll_no]


# ──────────────────────────────────────────────────────────────────────
# Main entry point
# ──────────────────────────────────────────────────────────────────────

class ParsedWorkbook:
    """Container for all data parsed from an uploaded workbook."""

    def __init__(self):
        self.filename: str = ""
        self.sheet_names: list[str] = []
        self.sheet_types: dict[str, str] = {}
        self.internal_students: list[StudentInternalMarks] = []
        self.external_students: list[StudentExternalMarks] = []
        self.external_co_max_marks: dict[str, float] = {}
        self.survey_responses: list[SurveyResponse] = []
        self.co_po_mapping: COPOMapping = COPOMapping()
        self.internal_assessment_pcts: dict[str, float] = {}
        self.num_cos: int = 6
        self.num_students: int = 0


def parse_workbook(filepath: str | Path) -> ParsedWorkbook:
    """
    Parse an entire CO-PO attainment workbook.
    Detects sheets by name and extracts all relevant data.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Workbook not found: {filepath}")

    logger.info("Parsing workbook: %s", filepath.name)

    wb = openpyxl.load_workbook(str(filepath), data_only=True)
    result = ParsedWorkbook()
    result.filename = filepath.name
    result.sheet_names = wb.sheetnames

    # 1. Parse internal marks (Sheet3 or Internal Marks)
    result.internal_students, num_cos_internal = _parse_internal_marks(wb)

    # 2. Enrich with consolidated totals from Sheet2
    if result.internal_students:
        result.internal_students = _parse_sheet2(wb, result.internal_students)

    # 3. Parse external marks
    result.external_students, result.external_co_max_marks, num_cos_external = _parse_external_marks(wb)

    # 4. Parse survey
    result.survey_responses = _parse_survey(wb)

    # 5. Parse evaluation summaries for pre-computed assessment %
    result.internal_assessment_pcts = _parse_evaluation_summary(wb, 'Internal Evaluation')
    external_pcts = _parse_evaluation_summary(wb, 'External Evaluation')
    # Store external pcts if needed (currently the engine computes them)

    # 6. Resolve student names across sheets
    _resolve_names(result.internal_students, result.external_students, wb)

    # 7. Set final counts
    result.num_cos = max(num_cos_internal, num_cos_external, len(result.survey_responses))
    result.num_students = max(len(result.internal_students), len(result.external_students))

    wb.close()

    logger.info(
        "Parsing complete: %d internal students, %d external students, "
        "%d survey responses, %d COs",
        len(result.internal_students),
        len(result.external_students),
        len(result.survey_responses),
        result.num_cos,
    )

    return result
