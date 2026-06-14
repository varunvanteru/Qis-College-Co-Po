"""
Excel Parser Service — Phase 3

Parses the CO-PO Attainment workbook by reading the EVALUATION sheets
directly (Internal Evaluation, External Evaluation, Course End Survey).

This parser reads:
  1. Student marks from 'Internal Evaluation' sheet (rows 11-110ish)
  2. Assessment % and Attainment rows (rows 113-117)
  3. Table 5a: Question-CO mapping (rows 119-131) — the "1" markers
  4. Table 4: CO-PO mapping with levels (rows 132-144)
  5. Table 5b: CO Avg, CO Level, Attainment (rows 146-165)
  6. Same structure from 'External Evaluation' sheet
  7. Course End Survey data
  8. Course metadata from 'Total Attainment %' header rows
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
    QuestionAssessment,
    Table4Result,
    Table5Result,
    Table5COResult,
    EvaluationTabResult,
)

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────

def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    if isinstance(val, str):
        val = val.strip()
        if val.upper() in ("AB", "A", "ABSENT", "-", "", "#REF!"):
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
    return int(_safe_float(val, float(default)))


def _safe_str(val: Any, default: str = "") -> str:
    if val is None:
        return default
    return str(val).strip()


# ──────────────────────────────────────────────────────────────────────
# Internal Evaluation Parser
# ──────────────────────────────────────────────────────────────────────

def _find_row_with_text(ws, text: str, col_range: range = range(1, 5), max_row: int = 200) -> Optional[int]:
    """Find the first row containing the given text in the specified columns."""
    text_lower = text.lower()
    for r in range(1, min(max_row, ws.max_row + 1)):
        for c in col_range:
            v = _safe_str(ws.cell(r, c).value).lower()
            if text_lower in v:
                return r
    return None


def _parse_internal_evaluation(wb: openpyxl.Workbook):
    """
    Parse the 'Internal Evaluation' sheet for:
    - Student marks
    - Assessment % per question
    - Table 4 (CO-PO mapping)
    - Table 5 (CO Avg, Level, Attainment)
    """
    if "Internal Evaluation" not in wb.sheetnames:
        logger.warning("'Internal Evaluation' sheet not found")
        return None, [], 6, [], None, None

    ws = wb["Internal Evaluation"]

    # ── Parse student marks (rows 16 onwards until blank S.No) ──
    # Row 11: Header row with S.No, Roll No, Name, FIRST MID...
    # Row 12-15: Sub-headers and max marks
    # Row 16+: Student data

    header_row = _find_row_with_text(ws, "S. No", range(1, 3)) or 11
    max_marks_row = header_row + 4  # row 15 typically has max marks
    data_start = header_row + 5     # row 16 typically

    # Parse question structure from header rows
    # Row 13: CO-1, CO-2, CO-3, Total Subjective, CO-1, CO-2, CO-3, Total Objective
    # Row 14: sub-question labels (a, b, etc.)
    # Row 15: max marks per question

    # Detect CO labels from row 13
    row13 = {}
    for c in range(4, ws.max_column + 1):
        v = _safe_str(ws.cell(header_row + 2, c).value)
        if v:
            row13[c] = v

    # Parse max marks from row 15
    max_marks = {}
    for c in range(4, ws.max_column + 1):
        v = _safe_float(ws.cell(header_row + 4, c).value)
        if v > 0:
            max_marks[c] = v

    # Parse students
    students = []
    for r in range(data_start, ws.max_row + 1):
        sno_val = ws.cell(r, 1).value
        if sno_val is None:
            continue
        try:
            sno = int(_safe_float(sno_val))
        except (ValueError, TypeError):
            continue
        if sno <= 0:
            break  # End of student data

        roll_no = _safe_str(ws.cell(r, 2).value)
        name = _safe_str(ws.cell(r, 3).value)

        # Check for absent
        is_absent = False
        if sno_val == -1 or roll_no.upper() in ("AB", "ABSENT"):
            is_absent = True

        # Parse marks from columns
        # We need to detect which columns are subjective, objective, assignment
        # Using the structure from the workbook:
        # Cols 4-7: MID-I Subjective (CO-1 a,b; CO-2; CO-3)
        # Col 8: Total Subjective I
        # Cols 9-11: MID-I Objective (CO-1, CO-2, CO-3)
        # Col 12: Total Objective I
        # Col 13: TOTAL I MID
        # Cols 14-17: MID-II Subjective (CO-4 a,b; CO-5; CO-6)
        # Col 18: Total Subjective II
        # Cols 19-21: MID-II Objective (CO-4, CO-5, CO-6)
        # Col 22: Total Objective II
        # Col 23: TOTAL II MID
        # Cols 24-27: Assignment (CO-1, CO-2, CO-4, CO-5)

        mid1_subj = {}
        mid1_obj = {}
        mid2_subj = {}
        mid2_obj = {}
        assignment = {}

        # MID-I Subjective: CO-1(a=4,b=5), CO-2(a=6), CO-3(a=7)
        mid1_subj["CO1"] = _safe_float(ws.cell(r, 4).value) + _safe_float(ws.cell(r, 5).value)
        mid1_subj["CO2"] = _safe_float(ws.cell(r, 6).value)
        mid1_subj["CO3"] = _safe_float(ws.cell(r, 7).value)

        # MID-I Objective: CO-1(9), CO-2(10), CO-3(11)
        mid1_obj["CO1"] = _safe_float(ws.cell(r, 9).value)
        mid1_obj["CO2"] = _safe_float(ws.cell(r, 10).value)
        mid1_obj["CO3"] = _safe_float(ws.cell(r, 11).value)

        # MID-II Subjective: CO-4(a=14,b=15), CO-5(a=16), CO-6(a=17)
        mid2_subj["CO4"] = _safe_float(ws.cell(r, 14).value) + _safe_float(ws.cell(r, 15).value)
        mid2_subj["CO5"] = _safe_float(ws.cell(r, 16).value)
        mid2_subj["CO6"] = _safe_float(ws.cell(r, 17).value)

        # MID-II Objective: CO-4(19), CO-5(20), CO-6(21)
        mid2_obj["CO4"] = _safe_float(ws.cell(r, 19).value)
        mid2_obj["CO5"] = _safe_float(ws.cell(r, 20).value)
        mid2_obj["CO6"] = _safe_float(ws.cell(r, 21).value)

        # Assignment: CO-1(24), CO-2(25), CO-4(26), CO-5(27)
        assignment["CO1"] = _safe_float(ws.cell(r, 24).value)
        assignment["CO2"] = _safe_float(ws.cell(r, 25).value)
        assignment["CO4"] = _safe_float(ws.cell(r, 26).value)
        assignment["CO5"] = _safe_float(ws.cell(r, 27).value)

        student = StudentInternalMarks(
            sno=sno, roll_no=roll_no, name=name,
            mid1_subjective=mid1_subj, mid1_objective=mid1_obj,
            mid2_subjective=mid2_subj, mid2_objective=mid2_obj,
            assignment=assignment, is_absent=is_absent,
        )
        students.append(student)

    logger.info("Internal Evaluation: Parsed %d students", len(students))

    # ── Parse Assessment % and Attainment rows ──
    assessment_row = _find_row_with_text(ws, "Assessment", range(1, 3), 200)
    question_assessments = []
    if assessment_row:
        # Parse per-question assessment % from the Assessment row
        for c in range(4, ws.max_column + 1):
            val = _safe_float(ws.cell(assessment_row, c).value)
            if val > 0:
                # Determine which CO this column maps to
                col_header = _safe_str(row13.get(c, ""))
                q_label = _safe_str(ws.cell(header_row + 3, c).value)
                att_val = _safe_int(ws.cell(assessment_row + 1, c).value) if assessment_row + 1 <= ws.max_row else 0
                attempted = _safe_int(ws.cell(assessment_row - 2, c).value)
                benchmark = _safe_float(ws.cell(assessment_row - 1, c).value)
                scored = _safe_int(ws.cell(assessment_row, c).value) if val > 1 else 0

                question_assessments.append(QuestionAssessment(
                    question_label=q_label or f"C{c}",
                    co_id=col_header,
                    assessment_pct=val,
                    attainment_level=att_val,
                    students_attempted=attempted,
                    benchmark=benchmark,
                    max_marks=max_marks.get(c, 0),
                ))

    # ── Parse Table 4: CO-PO Mapping ──
    table4 = _parse_table4(ws)

    # ── Parse Table 5b: CO Avg, CO Level, Attainment ──
    table5 = _parse_table5_internal(ws)

    # ── Detect CO labels from Table 5 ──
    co_labels = []
    if table5:
        co_labels = [r.co_id for r in table5.co_results]
    if not co_labels:
        co_labels = [f"CO{i}" for i in range(1, 7)]

    num_cos = len(co_labels)

    return students, question_assessments, num_cos, co_labels, table4, table5


def _parse_table4(ws) -> Optional[Table4Result]:
    """Parse Table 4: Map the Course Outcome LEVEL with POs and PSOs."""
    # Find the table header
    table4_row = _find_row_with_text(ws, "Map the Course Outcome LEVEL", range(1, 5))
    if not table4_row:
        return None

    # Find "CO No." header row (usually table4_row + 3)
    co_no_row = None
    for r in range(table4_row, table4_row + 5):
        v = _safe_str(ws.cell(r, 3).value)
        if "co no" in v.lower():
            co_no_row = r
            break
    if not co_no_row:
        return None

    # Parse PO headers from co_no_row
    po_ids = []
    po_cols = {}  # po_id -> column
    for c in range(4, ws.max_column + 1):
        v = _safe_str(ws.cell(co_no_row, c).value)
        if v and (v.startswith("PO") or v.startswith("PSO")):
            po_ids.append(v)
            po_cols[v] = c
        elif v and ("average" in v.lower() or "avg" in v.lower()):
            avg_col = c
            break

    # Find the Average column
    avg_col = None
    for c in range(4, ws.max_column + 1):
        v = _safe_str(ws.cell(co_no_row, c).value).lower()
        if "average" in v or "avg" in v or "co average" in v:
            avg_col = c
            break

    # Parse CO rows
    mapping = {}
    co_ids = []
    co_averages = {}

    for r in range(co_no_row + 1, co_no_row + 20):
        co_id = _safe_str(ws.cell(r, 3).value)
        if not co_id or co_id.lower() in ("avg", "weightage", "course target"):
            if "avg" in co_id.lower():
                # Parse AVG row
                break
            continue
        if "course target" in co_id.lower():
            break

        co_ids.append(co_id)
        row_mapping = {}
        for po_id, col in po_cols.items():
            val = _safe_float(ws.cell(r, col).value)
            if val > 0:
                row_mapping[po_id] = val
        mapping[co_id] = row_mapping

        # CO Average
        if avg_col:
            co_averages[co_id] = _safe_float(ws.cell(r, avg_col).value)
        else:
            # Compute: average of non-zero values
            nonzero = [v for v in row_mapping.values() if v > 0]
            co_averages[co_id] = sum(nonzero) / len(nonzero) if nonzero else 0

    # Parse AVG row
    avg_row = None
    for r in range(co_no_row + 1, co_no_row + 20):
        v = _safe_str(ws.cell(r, 3).value).lower()
        if v == "avg":
            avg_row = r
            break

    po_averages = {}
    po_weightages = {}
    if avg_row:
        for po_id, col in po_cols.items():
            po_averages[po_id] = _safe_float(ws.cell(avg_row, col).value)
        # WEIGHTAGE row (avg_row + 1)
        wt_row = avg_row + 1
        for po_id, col in po_cols.items():
            po_weightages[po_id] = _safe_float(ws.cell(wt_row, col).value)

    # Course Target Value
    course_avg = sum(co_averages.values()) / len(co_averages) if co_averages else 0
    target_row = None
    for r in range(co_no_row + 1, co_no_row + 20):
        v = _safe_str(ws.cell(r, 3).value).lower()
        if "target" in v:
            target_row = r
            break
    course_target = 0.0
    if target_row and avg_col:
        course_target = _safe_float(ws.cell(target_row, avg_col).value)
    else:
        course_target = course_avg * 0.7

    return Table4Result(
        mapping=mapping,
        co_ids=co_ids,
        po_ids=po_ids,
        co_averages=co_averages,
        po_averages=po_averages,
        po_weightages=po_weightages,
        course_avg=course_avg,
        course_target=course_target,
    )


def _parse_table5_internal(ws) -> Optional[Table5Result]:
    """Parse Table 5b from Internal Evaluation (CO Avg, CO Level, Attainment)."""
    # Find the second "Map the COs with Questions" section
    # This is the one after Table 4 (around row 146-165)

    # Strategy: find all rows with "Map the COs with Questions" and take the LAST one
    map_rows = []
    for r in range(1, ws.max_row + 1):
        for c in range(1, 5):
            v = _safe_str(ws.cell(r, c).value)
            if "map the cos with" in v.lower() and "questions" in v.lower():
                map_rows.append(r)
                break

    if len(map_rows) < 2:
        logger.warning("Could not find Table 5b in Internal Evaluation")
        return None

    # The second occurrence is Table 5b
    table5_start = map_rows[-1]

    # Find "CO No." row
    co_no_row = None
    for r in range(table5_start, table5_start + 5):
        v = _safe_str(ws.cell(r, 3).value)
        if "co no" in v.lower():
            co_no_row = r
            break
    if not co_no_row:
        return None

    # Find CO Avg, CO Level, Attainment columns
    avg_col = level_col = att_col = None
    sub_avg_col = obj_avg_col = asg_avg_col = None
    for c in range(4, ws.max_column + 1):
        v = _safe_str(ws.cell(co_no_row, c).value).lower()
        if "sub" in v and "avg" in v:
            sub_avg_col = c
        elif "obj" in v and "avg" in v:
            obj_avg_col = c
        elif "asg" in v and "avg" in v:
            asg_avg_col = c
        elif "co avg" in v or "co_avg" in v or v == "co avg.":
            avg_col = c
        elif "co level" in v or v == "co level":
            level_col = c
        elif "attainment" in v:
            att_col = c

    co_results = []
    for r in range(co_no_row + 3, co_no_row + 20):
        co_id = _safe_str(ws.cell(r, 3).value)
        if not co_id or not (co_id.startswith("C") or co_id.startswith("CO")):
            break

        sub_avg = _safe_float(ws.cell(r, sub_avg_col).value) if sub_avg_col else None
        obj_avg = _safe_float(ws.cell(r, obj_avg_col).value) if obj_avg_col else None
        asg_avg = _safe_float(ws.cell(r, asg_avg_col).value) if asg_avg_col else None
        co_avg = _safe_float(ws.cell(r, avg_col).value) if avg_col else 0
        co_level = _safe_int(ws.cell(r, level_col).value) if level_col else 0
        attainment = _safe_str(ws.cell(r, att_col).value) if att_col else "NO"

        # Parse per-question values for display
        question_pcts = {}
        for c in range(4, (sub_avg_col or 22)):
            val = _safe_float(ws.cell(r, c).value)
            if val > 0:
                q_label = _safe_str(ws.cell(co_no_row + 2, c).value) or f"Q{c}"
                question_pcts[f"C{c}"] = val

        co_results.append(Table5COResult(
            co_id=co_id,
            sub_avg=sub_avg if sub_avg and sub_avg > 0 else None,
            obj_avg=obj_avg if obj_avg and obj_avg > 0 else None,
            asg_avg=asg_avg if asg_avg and asg_avg > 0 else None,
            co_avg=co_avg,
            co_level=co_level,
            attainment=attainment,
            question_pcts=question_pcts,
        ))

    return Table5Result(co_results=co_results)


# ──────────────────────────────────────────────────────────────────────
# External Evaluation Parser
# ──────────────────────────────────────────────────────────────────────

def _parse_external_evaluation(wb: openpyxl.Workbook):
    """Parse 'External Evaluation' sheet."""
    if "External Evaluation" not in wb.sheetnames:
        logger.warning("'External Evaluation' sheet not found")
        return None, [], 6, [], None, None

    ws = wb["External Evaluation"]

    # Parse students - External marks have different structure
    # Row 8: Headers (S.No, Roll No, Marks, ...)
    # CO columns are at the end (detected by CO1/CO2/etc headers)

    # Detect CO columns
    co_columns = {}
    for c in range(1, ws.max_column + 1):
        v = _safe_str(ws.cell(1, c).value)
        if not v:
            v = _safe_str(ws.cell(8, c).value)
        if v and re.match(r'^CO\d+$', v):
            co_columns[v] = c

    if not co_columns:
        # Fallback: look for CO columns in row 8
        for c in range(1, ws.max_column + 1):
            for r_check in [1, 7, 8]:
                v = _safe_str(ws.cell(r_check, c).value)
                if v and re.match(r'^CO\d+$', v):
                    co_columns[v] = c

    if not co_columns:
        # Last resort: columns 26-31
        for i in range(6):
            co_columns[f"CO{i+1}"] = 26 + i

    num_cos = len(co_columns)

    # Find data start row
    data_start = 10  # default
    for r in range(8, 15):
        v = ws.cell(r, 1).value
        if v is not None:
            try:
                sno = int(_safe_float(v))
                if sno == 1:
                    data_start = r
                    break
            except (ValueError, TypeError):
                continue

    # Parse students
    students = []
    co_max_values = {co: 0.0 for co in co_columns}

    for r in range(data_start, ws.max_row + 1):
        sno_val = ws.cell(r, 1).value
        if sno_val is None:
            continue
        try:
            sno = int(_safe_float(sno_val))
        except (ValueError, TypeError):
            continue
        if sno <= 0:
            break

        roll_no = _safe_str(ws.cell(r, 2).value)
        name = _safe_str(ws.cell(r, 3).value)

        # Check for absent
        is_absent = False
        marks_val = ws.cell(r, 3).value
        if isinstance(marks_val, str) and marks_val.strip().upper() in ("AB", "ABSENT"):
            is_absent = True

        co_marks = {}
        for co_key, col_idx in co_columns.items():
            val = _safe_float(ws.cell(r, col_idx).value)
            co_marks[co_key] = val
            if val > co_max_values[co_key]:
                co_max_values[co_key] = val

        total_marks = sum(co_marks.values())

        student = StudentExternalMarks(
            sno=sno, roll_no=roll_no, name=name,
            co_marks=co_marks, total=total_marks, is_absent=is_absent,
        )
        students.append(student)

    co_max_marks = {co: max(v, 1.0) for co, v in co_max_values.items()}

    logger.info("External Evaluation: Parsed %d students", len(students))

    # Parse Table 4 and Table 5 from External Evaluation
    table4 = _parse_table4(ws)
    table5 = _parse_table5_external(ws)

    # Parse question-level assessments
    assessment_row = _find_row_with_text(ws, "Assessment", range(1, 3), 200)
    question_assessments = []

    co_labels = []
    if table5:
        co_labels = [r.co_id for r in table5.co_results]

    return students, question_assessments, num_cos, co_labels, table4, table5, co_max_marks


def _parse_table5_external(ws) -> Optional[Table5Result]:
    """Parse Table 5b from External Evaluation."""
    # Find the second "Map the COs with Questions" section
    map_rows = []
    for r in range(1, ws.max_row + 1):
        for c in range(1, 5):
            v = _safe_str(ws.cell(r, c).value)
            if "map the cos with" in v.lower() and "questions" in v.lower():
                map_rows.append(r)
                break

    if len(map_rows) < 2:
        logger.warning("Could not find Table 5b in External Evaluation")
        return None

    table5_start = map_rows[-1]

    # Find "CO No." row
    co_no_row = None
    for r in range(table5_start, table5_start + 5):
        v = _safe_str(ws.cell(r, 3).value)
        if "co no" in v.lower():
            co_no_row = r
            break
    if not co_no_row:
        return None

    # Find CO Avg, CO Level, Attainment columns
    avg_col = level_col = att_col = None
    for c in range(4, ws.max_column + 1):
        v = _safe_str(ws.cell(co_no_row, c).value).lower()
        if "co avg" in v or v == "co avg.":
            avg_col = c
        elif "co level" in v or v == "co level":
            level_col = c
        elif "attain" in v:
            att_col = c

    co_results = []
    for r in range(co_no_row + 3, co_no_row + 20):
        co_id = _safe_str(ws.cell(r, 3).value)
        if not co_id or not (co_id.startswith("C") or co_id.startswith("CO")):
            break

        co_avg = _safe_float(ws.cell(r, avg_col).value) if avg_col else 0
        co_level = _safe_int(ws.cell(r, level_col).value) if level_col else 0
        attainment = _safe_str(ws.cell(r, att_col).value) if att_col else "NO"

        # Parse per-question assessment values
        question_pcts = {}
        end_col = avg_col if avg_col else 20
        for c in range(4, end_col):
            val = _safe_float(ws.cell(r, c).value)
            if val > 0:
                question_pcts[f"C{c}"] = val

        co_results.append(Table5COResult(
            co_id=co_id,
            co_avg=co_avg,
            co_level=co_level,
            attainment=attainment,
            question_pcts=question_pcts,
        ))

    return Table5Result(co_results=co_results)


# ──────────────────────────────────────────────────────────────────────
# Course End Survey Parser
# ──────────────────────────────────────────────────────────────────────

def _parse_survey(wb: openpyxl.Workbook) -> list[SurveyResponse]:
    """Parse 'Course End Survey' sheet."""
    responses = []

    sheet_name = "Course End Survey"
    if sheet_name not in wb.sheetnames:
        logger.warning("'Course End Survey' sheet not found")
        return responses

    ws = wb[sheet_name]

    # Find the header row
    header_row = 8
    for r in range(1, min(15, ws.max_row + 1)):
        val = _safe_str(ws.cell(r, 1).value).lower()
        if "co no" in val or "co_no" in val:
            header_row = r
            break
        val8 = _safe_str(ws.cell(r, 8).value).lower()
        if "grade" in val8:
            header_row = r
            break

    for row_idx in range(header_row + 1, ws.max_row + 1):
        co_id = _safe_str(ws.cell(row_idx, 1).value)
        if not co_id:
            continue
        if "total" in co_id.lower() or "average" in co_id.lower():
            continue

        co_statement = _safe_str(ws.cell(row_idx, 2).value)
        strongly_agree = _safe_int(ws.cell(row_idx, 3).value)
        agree = _safe_int(ws.cell(row_idx, 4).value)
        neutral = _safe_int(ws.cell(row_idx, 5).value)
        disagree = _safe_int(ws.cell(row_idx, 6).value)
        strongly_disagree = _safe_int(ws.cell(row_idx, 7).value)
        grade = _safe_float(ws.cell(row_idx, 8).value)
        percentage = _safe_float(ws.cell(row_idx, 9).value)
        total_responses = strongly_agree + agree + neutral + disagree + strongly_disagree

        response = SurveyResponse(
            co_id=co_id,
            co_statement=co_statement,
            C=strongly_agree, D=agree, E=neutral, F=disagree, G=strongly_disagree,
            total_responses=total_responses,
            grade=grade, percentage=percentage,
        )
        responses.append(response)

    logger.info("Survey: Parsed %d CO responses", len(responses))
    return responses


# ──────────────────────────────────────────────────────────────────────
# Course Metadata Parser
# ──────────────────────────────────────────────────────────────────────

def _parse_course_metadata(wb: openpyxl.Workbook) -> dict[str, str]:
    """Parse course metadata from 'Total Attainment %' header."""
    metadata = {
        "course_name": "",
        "course_code": "",
        "academic_year": "",
        "faculty_name": "",
    }

    if "Total Attainment %" not in wb.sheetnames:
        return metadata

    ws = wb["Total Attainment %"]

    for r in range(1, 10):
        val = _safe_str(ws.cell(r, 1).value)
        if "academic year" in val.lower():
            metadata["academic_year"] = val
        elif "course name" in val.lower():
            parts = val.split(":")
            if len(parts) >= 2:
                name_part = parts[1].strip()
                # Extract course code if present
                code_match = re.search(r'(?:Corse|Course)\s*Code:\s*(\S+)', val)
                if code_match:
                    metadata["course_code"] = code_match.group(1)
                metadata["course_name"] = name_part.split("Corse")[0].split("Course")[0].strip()
        elif "faculty name" in val.lower():
            parts = val.split(":")
            if len(parts) >= 2:
                metadata["faculty_name"] = parts[1].strip().split("Designation")[0].strip()

    return metadata


# ──────────────────────────────────────────────────────────────────────
# Main entry point
# ──────────────────────────────────────────────────────────────────────

class ParsedWorkbook:
    """Container for all data parsed from an uploaded workbook."""

    def __init__(self):
        self.filename: str = ""
        self.sheet_names: list[str] = []
        self.sheet_types: dict[str, str] = {}

        # Students
        self.internal_students: list[StudentInternalMarks] = []
        self.external_students: list[StudentExternalMarks] = []
        self.external_co_max_marks: dict[str, float] = {}

        # Survey
        self.survey_responses: list[SurveyResponse] = []

        # CO-PO Mapping (from Table 4)
        self.co_po_mapping: COPOMapping = COPOMapping()
        self.table4: Optional[Table4Result] = None

        # Table 5 results
        self.internal_table5: Optional[Table5Result] = None
        self.external_table5: Optional[Table5Result] = None

        # Pre-computed assessment percentages from evaluation sheets
        self.internal_assessment_pcts: dict[str, float] = {}
        self.external_assessment_pcts: dict[str, float] = {}

        # Question-level assessments
        self.internal_question_assessments: list[QuestionAssessment] = []
        self.external_question_assessments: list[QuestionAssessment] = []

        # CO labels and naming
        self.co_labels: list[str] = []  # e.g. ["C126.1", "C126.2", ...]
        self.num_cos: int = 6
        self.num_students: int = 0

        # Course metadata
        self.course_metadata: dict[str, str] = {}


def _build_co_label_map(co_labels: list[str]) -> dict[str, str]:
    """Build mapping from generic CO1 to file-specific labels like C126.1."""
    label_map = {}
    for i, label in enumerate(co_labels):
        label_map[f"CO{i+1}"] = label
    return label_map


def parse_workbook(filepath: str | Path) -> ParsedWorkbook:
    """
    Parse an entire CO-PO attainment workbook.
    Reads directly from the Internal/External Evaluation sheets.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Workbook not found: {filepath}")

    logger.info("Parsing workbook: %s", filepath.name)

    wb = openpyxl.load_workbook(str(filepath), data_only=True)
    result = ParsedWorkbook()
    result.filename = filepath.name
    result.sheet_names = wb.sheetnames

    # 1. Parse Internal Evaluation
    int_result = _parse_internal_evaluation(wb)
    if int_result:
        result.internal_students = int_result[0] or []
        result.internal_question_assessments = int_result[1] or []
        result.num_cos = int_result[2]
        result.co_labels = int_result[3] or []
        result.table4 = int_result[4]
        result.internal_table5 = int_result[5]

        # Extract CO Avg from Table 5b as assessment percentages
        if result.internal_table5:
            for co_res in result.internal_table5.co_results:
                # Map the file CO label to generic CO key
                idx = result.co_labels.index(co_res.co_id) + 1 if co_res.co_id in result.co_labels else 0
                if idx > 0:
                    result.internal_assessment_pcts[f"CO{idx}"] = co_res.co_avg

    # 2. Parse External Evaluation
    ext_result = _parse_external_evaluation(wb)
    if ext_result:
        result.external_students = ext_result[0] or []
        result.external_question_assessments = ext_result[1] or []
        ext_co_labels = ext_result[3] or []
        result.external_table5 = ext_result[5]
        result.external_co_max_marks = ext_result[6] if len(ext_result) > 6 else {}

        # Extract CO Avg from External Table 5b
        if result.external_table5:
            for co_res in result.external_table5.co_results:
                idx = result.co_labels.index(co_res.co_id) + 1 if co_res.co_id in result.co_labels else 0
                if idx > 0:
                    result.external_assessment_pcts[f"CO{idx}"] = co_res.co_avg

    # 3. Parse Survey
    result.survey_responses = _parse_survey(wb)

    # 4. Parse Course Metadata
    result.course_metadata = _parse_course_metadata(wb)

    # 5. Build CO-PO mapping from Table 4
    if result.table4:
        # Convert Table4 mapping to COPOMapping using generic CO keys
        generic_mapping = {}
        label_map = _build_co_label_map(result.co_labels)
        reverse_map = {v: k for k, v in label_map.items()}

        for co_label, po_map in result.table4.mapping.items():
            generic_co = reverse_map.get(co_label, co_label)
            generic_mapping[generic_co] = po_map

        result.co_po_mapping = COPOMapping(
            mapping=generic_mapping,
            po_ids=result.table4.po_ids,
            co_ids=list(generic_mapping.keys()),
        )

    # 6. Set final counts
    result.num_students = max(len(result.internal_students), len(result.external_students))

    wb.close()

    logger.info(
        "Parsing complete: %d internal, %d external, %d survey, %d COs, labels=%s",
        len(result.internal_students),
        len(result.external_students),
        len(result.survey_responses),
        result.num_cos,
        result.co_labels,
    )

    return result
