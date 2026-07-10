"""
Wizard Router — Phase 4

Step-by-step API endpoints for the Internal Evaluation wizard.
Provides parse, recalculate, settings, and finalize endpoints.
"""

from fastapi import APIRouter, HTTPException
from pathlib import Path
from typing import Any, Optional
import logging
import math

from app.models.schemas import (
    WizardSettings,
    WizardStudentRow,
    WizardAssessmentRow,
    WizardStepData,
    WizardParseResponse,
    WizardRecalcRequest,
    WizardRecalcResponse,
    Table4Result,
)
from app.services.wizard_engine import (
    process_all_students,
    compute_assessment_rows,
    compute_co_question_average,
    compute_table5_from_assessment,
)
from app.services.excel_parser import parse_workbook

logger = logging.getLogger(__name__)

router = APIRouter()
UPLOAD_DIR = Path("uploads")

# In-memory session storage (for MVP — production would use DB/Redis)
_wizard_sessions: dict[str, dict] = {}

# Step definitions
WIZARD_STEPS = [
    WizardStepData(step_number=1, step_title="MID-I Subjective",
                   step_description="CO-1, CO-2, CO-3 Subjective marks → Total Subjective auto-calculated",
                   is_editable=True),
    WizardStepData(step_number=2, step_title="MID-I Objective",
                   step_description="CO-1, CO-2, CO-3 Objective marks → Total Objective + TOTAL I MID auto-calculated",
                   is_editable=True),
    WizardStepData(step_number=3, step_title="MID-II Subjective",
                   step_description="CO-4, CO-5, CO-6 Subjective marks → Total Subjective II auto-calculated",
                   is_editable=True),
    WizardStepData(step_number=4, step_title="MID-II Objective",
                   step_description="CO-4, CO-5, CO-6 Objective marks → Total Objective II + TOTAL II MID auto-calculated",
                   is_editable=True),
    WizardStepData(step_number=5, step_title="Assignment",
                   step_description="Assignment marks → TOTAL Assignment auto-calculated",
                   is_editable=True),
    WizardStepData(step_number=6, step_title="80/20 Formula + Total Marks",
                   step_description="Auto: 80% best MID + 20% worst MID → % Cal. → Total Marks",
                   is_editable=False),
    WizardStepData(step_number=7, step_title="Assessment Table",
                   step_description="Auto: No. Attempted, Benchmark, Scored, Assessment %, Attainment",
                   is_editable=False),
    WizardStepData(step_number=8, step_title="CO-Question Mapping",
                   step_description="Mark '1' in CO-Question cells → Average auto-calculated",
                   is_editable=True),
    WizardStepData(step_number=9, step_title="CO-PO Mapping + Table 5",
                   step_description="Set target %, upload CO-PO mapping → CO Avg, Level, Attainment auto-calculated",
                   is_editable=True),
]


def _safe_float(val, default=0.0):
    if val is None:
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _parse_for_wizard(file_path: str, settings: WizardSettings) -> dict:
    """
    Parse the Excel file and build wizard data structure.
    Returns a dict with all data needed for the wizard steps.
    """
    import openpyxl

    wb = openpyxl.load_workbook(file_path, data_only=True)

    if "Internal Evaluation" not in wb.sheetnames:
        raise HTTPException(status_code=422, detail="'Internal Evaluation' sheet not found")

    ws = wb["Internal Evaluation"]

    # ── Find header row ──
    header_row = None
    for r in range(1, 20):
        v = str(ws.cell(r, 1).value or "").strip().lower()
        if "s." in v and "no" in v:
            header_row = r
            break
    if not header_row:
        header_row = 11

    # ── Parse max marks from row (header_row + 4) ──
    max_marks_row = header_row + 4
    max_marks = {}
    for c in range(4, ws.max_column + 1):
        v = _safe_float(ws.cell(max_marks_row, c).value)
        if v > 0:
            max_marks[c] = v

    # ── Parse CO labels from row (header_row + 2) ──
    co_header_row = header_row + 2
    col_co_map = {}
    for c in range(4, ws.max_column + 1):
        v = str(ws.cell(co_header_row, c).value or "").strip()
        if v:
            col_co_map[c] = v

    # ── Parse students ──
    data_start = header_row + 5
    students_raw = []

    for r in range(data_start, ws.max_row + 1):
        sno_val = ws.cell(r, 1).value
        if sno_val is None:
            continue
        try:
            sno = int(float(str(sno_val).strip()))
        except (ValueError, TypeError):
            continue
        if sno <= 0:
            break

        roll = str(ws.cell(r, 2).value or "").strip()
        name = str(ws.cell(r, 3).value or "").strip()

        is_absent = sno_val == -1 or roll.upper() in ("AB", "ABSENT")

        # MID-I Subjective: cols 4-7 (CO-1 has 2 sub-questions at 4,5)
        mid1_subj = {
            "CO1": _safe_float(ws.cell(r, 4).value) + _safe_float(ws.cell(r, 5).value),
            "CO2": _safe_float(ws.cell(r, 6).value),
            "CO3": _safe_float(ws.cell(r, 7).value),
        }

        # MID-I Objective: cols 9-11
        mid1_obj = {
            "CO1": _safe_float(ws.cell(r, 9).value),
            "CO2": _safe_float(ws.cell(r, 10).value),
            "CO3": _safe_float(ws.cell(r, 11).value),
        }

        # MID-II Subjective: cols 14-17 (CO-4 has 2 sub-questions at 14,15)
        mid2_subj = {
            "CO4": _safe_float(ws.cell(r, 14).value) + _safe_float(ws.cell(r, 15).value),
            "CO5": _safe_float(ws.cell(r, 16).value),
            "CO6": _safe_float(ws.cell(r, 17).value),
        }

        # MID-II Objective: cols 19-21
        mid2_obj = {
            "CO4": _safe_float(ws.cell(r, 19).value),
            "CO5": _safe_float(ws.cell(r, 20).value),
            "CO6": _safe_float(ws.cell(r, 21).value),
        }

        # Assignment: cols 24-27 (configurable COs)
        assignment = {}
        asg_cols = [24, 25, 26, 27]
        default_asg_cos = settings.assignment_cos or ["CO1", "CO2", "CO4", "CO5"]
        for i, col in enumerate(asg_cols):
            if i < len(default_asg_cos):
                assignment[default_asg_cos[i]] = _safe_float(ws.cell(r, col).value)

        students_raw.append({
            "sno": sno,
            "roll_no": roll,
            "name": name,
            "is_absent": is_absent,
            "mid1_subjective": mid1_subj,
            "mid1_objective": mid1_obj,
            "mid2_subjective": mid2_subj,
            "mid2_objective": mid2_obj,
            "assignment": assignment,
        })

    # ── Process all students through Steps 1-6 ──
    processed = process_all_students(students_raw, settings.assignment_cos)

    # Convert to WizardStudentRow models
    wizard_students = []
    for s in processed:
        wizard_students.append(WizardStudentRow(
            sno=s["sno"],
            roll_no=s["roll_no"],
            name=s.get("name", ""),
            is_absent=s.get("is_absent", False),
            mid1_subjective=s.get("mid1_subjective", {}),
            mid1_objective=s.get("mid1_objective", {}),
            mid2_subjective=s.get("mid2_subjective", {}),
            mid2_objective=s.get("mid2_objective", {}),
            assignment=s.get("assignment", {}),
            total_subj_1=s.get("total_subj_1", 0),
            total_obj_1=s.get("total_obj_1", 0),
            total_mid1=s.get("total_mid1", 0),
            total_subj_2=s.get("total_subj_2", 0),
            total_obj_2=s.get("total_obj_2", 0),
            total_mid2=s.get("total_mid2", 0),
            total_assignment=s.get("total_assignment", 0),
            pct_80_mid1=s.get("pct_80_mid1", 0),
            pct_20_mid1=s.get("pct_20_mid1", 0),
            pct_80_mid2=s.get("pct_80_mid2", 0),
            pct_20_mid2=s.get("pct_20_mid2", 0),
            pct_cal=s.get("pct_cal", 0),
            best_mid=s.get("best_mid", ""),
            total_marks=s.get("total_marks", 0),
        ))

    # ── Build Assessment Table (Step 7) ──
    # Define question columns for the assessment table
    question_columns = [
        # MID-I Subjective
        {"label": "M1_Sub_CO1", "section": "mid1_subjective", "co_id": "CO1",
         "key_in_section": "CO1", "type": "subjective", "max_marks": max_marks.get(4, 5.0) + max_marks.get(5, 0)},
        {"label": "M1_Sub_CO2", "section": "mid1_subjective", "co_id": "CO2",
         "key_in_section": "CO2", "type": "subjective", "max_marks": max_marks.get(6, 5.0)},
        {"label": "M1_Sub_CO3", "section": "mid1_subjective", "co_id": "CO3",
         "key_in_section": "CO3", "type": "subjective", "max_marks": max_marks.get(7, 5.0)},
        # MID-I Objective
        {"label": "M1_Obj_CO1", "section": "mid1_objective", "co_id": "CO1",
         "key_in_section": "CO1", "type": "objective", "max_marks": max_marks.get(9, 3.5)},
        {"label": "M1_Obj_CO2", "section": "mid1_objective", "co_id": "CO2",
         "key_in_section": "CO2", "type": "objective", "max_marks": max_marks.get(10, 3.5)},
        {"label": "M1_Obj_CO3", "section": "mid1_objective", "co_id": "CO3",
         "key_in_section": "CO3", "type": "objective", "max_marks": max_marks.get(11, 3.0)},
        # MID-II Subjective
        {"label": "M2_Sub_CO4", "section": "mid2_subjective", "co_id": "CO4",
         "key_in_section": "CO4", "type": "subjective", "max_marks": max_marks.get(14, 5.0) + max_marks.get(15, 0)},
        {"label": "M2_Sub_CO5", "section": "mid2_subjective", "co_id": "CO5",
         "key_in_section": "CO5", "type": "subjective", "max_marks": max_marks.get(16, 5.0)},
        {"label": "M2_Sub_CO6", "section": "mid2_subjective", "co_id": "CO6",
         "key_in_section": "CO6", "type": "subjective", "max_marks": max_marks.get(17, 5.0)},
        # MID-II Objective
        {"label": "M2_Obj_CO4", "section": "mid2_objective", "co_id": "CO4",
         "key_in_section": "CO4", "type": "objective", "max_marks": max_marks.get(19, 3.5)},
        {"label": "M2_Obj_CO5", "section": "mid2_objective", "co_id": "CO5",
         "key_in_section": "CO5", "type": "objective", "max_marks": max_marks.get(20, 3.5)},
        {"label": "M2_Obj_CO6", "section": "mid2_objective", "co_id": "CO6",
         "key_in_section": "CO6", "type": "objective", "max_marks": max_marks.get(21, 3.0)},
    ]

    # Add assignment columns
    asg_cos = settings.assignment_cos or ["CO1", "CO2", "CO4", "CO5"]
    asg_col_starts = [24, 25, 26, 27]
    for i, co in enumerate(asg_cos):
        if i < len(asg_col_starts):
            question_columns.append({
                "label": f"Asg_{co}",
                "section": "assignment",
                "co_id": co,
                "key_in_section": co,
                "type": "assignment",
                "max_marks": max_marks.get(asg_col_starts[i], 5.0),
            })

    # Build per-question marks matrix
    marks_per_question = {}
    max_marks_per_question = {}
    question_types = {}
    for qcol in question_columns:
        label = qcol["label"]
        section = qcol["section"]
        key = qcol["key_in_section"]
        marks = []
        for s in processed:
            section_data = s.get(section, {})
            marks.append(section_data.get(key, 0.0))
        marks_per_question[label] = marks
        max_marks_per_question[label] = qcol.get("max_marks", 5.0)
        question_types[label] = qcol["type"]

    # Compute assessment rows
    benchmark_frac = (settings.benchmark_pct or 50.0) / 100.0
    assessment_data = compute_assessment_rows(marks_per_question, max_marks_per_question, benchmark_frac)

    # Convert to WizardAssessmentRow models
    assessment_rows = []
    for qcol in question_columns:
        label = qcol["label"]
        ad = assessment_data.get(label, {})
        assessment_rows.append(WizardAssessmentRow(
            question_label=label,
            question_type=qcol["type"],
            co_id=qcol["co_id"],
            max_marks=max_marks_per_question.get(label, 0),
            students_attempted=ad.get("students_attempted", 0),
            benchmark=ad.get("benchmark", 0),
            students_scored=ad.get("students_scored", 0),
            assessment_pct=ad.get("assessment_pct", 0),
            attainment=ad.get("attainment", 0),
        ))

    # ── Step 8: CO-Question Mapping ──
    # Build default mapping: each CO maps to its questions
    co_ids = [f"CO{i}" for i in range(1, settings.num_cos + 1)]
    co_question_mapping = {}
    for co in co_ids:
        co_map = {}
        for qcol in question_columns:
            label = qcol["label"]
            # Auto-assign: mark "1" if this question belongs to this CO
            if qcol["co_id"] == co:
                co_map[label] = 1
            else:
                co_map[label] = 0
        co_question_mapping[co] = co_map

    # Compute averages
    co_question_averages = compute_co_question_average(co_question_mapping, assessment_data)

    # ── Step 9: Table 5 from assessment ──
    table5_results = compute_table5_from_assessment(
        co_question_mapping, assessment_data, question_types
    )

    # ── Also parse Table 4 from the existing parser ──
    parsed = parse_workbook(file_path)
    table4 = parsed.table4

    # ── Detect CO labels ──
    co_labels = parsed.co_labels or [f"CO{i}" for i in range(1, 7)]

    # Course metadata
    course_metadata = parsed.course_metadata or {}

    return {
        "filename": Path(file_path).name,
        "co_labels": co_labels,
        "num_students": len(wizard_students),
        "num_cos": len(co_ids),
        "settings": settings,
        "students": wizard_students,
        "assessment_columns": assessment_rows,
        "max_marks": {str(k): v for k, v in max_marks.items()},
        "question_columns": question_columns,
        "co_question_mapping": co_question_mapping,
        "co_question_averages": co_question_averages,
        "table4": table4,
        "table5_results": table5_results,
        "steps": WIZARD_STEPS,
        "course_metadata": course_metadata,
    }


# ──────────────────────────────────────────────────────────────────────
# API Endpoints
# ──────────────────────────────────────────────────────────────────────

@router.post("/api/wizard/parse", response_model=WizardParseResponse)
async def wizard_parse(request: dict):
    """Parse uploaded file for wizard step-by-step processing."""
    filename = request.get("filename", "")
    if not filename:
        raise HTTPException(status_code=400, detail="filename is required")

    file_path = UPLOAD_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found. Please upload again.")

    settings_data = request.get("settings", {})
    settings = WizardSettings(**settings_data) if settings_data else WizardSettings()

    try:
        result = _parse_for_wizard(str(file_path), settings)

        # Cache in session
        _wizard_sessions[filename] = result

        return WizardParseResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Wizard parse failed")
        raise HTTPException(status_code=500, detail=f"Parse failed: {str(e)}")


@router.post("/api/wizard/recalculate", response_model=WizardRecalcResponse)
async def wizard_recalculate(request: WizardRecalcRequest):
    """Recalculate wizard data after faculty edits."""
    filename = request.filename

    # Build raw student data from edited students
    students_raw = []
    for s in request.edited_students:
        students_raw.append({
            "sno": s.sno,
            "roll_no": s.roll_no,
            "name": s.name,
            "is_absent": s.is_absent,
            "mid1_subjective": s.mid1_subjective,
            "mid1_objective": s.mid1_objective,
            "mid2_subjective": s.mid2_subjective,
            "mid2_objective": s.mid2_objective,
            "assignment": s.assignment,
        })

    settings = request.settings

    # Re-process all students through Steps 1-6
    processed = process_all_students(students_raw, settings.assignment_cos)

    # Convert back to WizardStudentRow
    wizard_students = []
    for s in processed:
        wizard_students.append(WizardStudentRow(
            sno=s["sno"], roll_no=s["roll_no"], name=s.get("name", ""),
            is_absent=s.get("is_absent", False),
            mid1_subjective=s.get("mid1_subjective", {}),
            mid1_objective=s.get("mid1_objective", {}),
            mid2_subjective=s.get("mid2_subjective", {}),
            mid2_objective=s.get("mid2_objective", {}),
            assignment=s.get("assignment", {}),
            total_subj_1=s.get("total_subj_1", 0),
            total_obj_1=s.get("total_obj_1", 0),
            total_mid1=s.get("total_mid1", 0),
            total_subj_2=s.get("total_subj_2", 0),
            total_obj_2=s.get("total_obj_2", 0),
            total_mid2=s.get("total_mid2", 0),
            total_assignment=s.get("total_assignment", 0),
            pct_80_mid1=s.get("pct_80_mid1", 0),
            pct_20_mid1=s.get("pct_20_mid1", 0),
            pct_80_mid2=s.get("pct_80_mid2", 0),
            pct_20_mid2=s.get("pct_20_mid2", 0),
            pct_cal=s.get("pct_cal", 0),
            best_mid=s.get("best_mid", ""),
            total_marks=s.get("total_marks", 0),
        ))

    # Rebuild assessment table if we have session data
    cached = _wizard_sessions.get(filename, {})
    question_columns = cached.get("question_columns", [])
    question_types = {}
    marks_per_question = {}
    max_marks_per_question = {}

    for qcol in question_columns:
        label = qcol["label"]
        section = qcol["section"]
        key = qcol["key_in_section"]
        question_types[label] = qcol["type"]
        max_marks_per_question[label] = qcol.get("max_marks", 5.0)
        marks = []
        for s in processed:
            section_data = s.get(section, {})
            marks.append(section_data.get(key, 0.0))
        marks_per_question[label] = marks

    benchmark_frac = (settings.benchmark_pct or 50.0) / 100.0
    assessment_data = compute_assessment_rows(marks_per_question, max_marks_per_question, benchmark_frac)

    assessment_rows = []
    for qcol in question_columns:
        label = qcol["label"]
        ad = assessment_data.get(label, {})
        assessment_rows.append(WizardAssessmentRow(
            question_label=label, question_type=qcol["type"], co_id=qcol["co_id"],
            max_marks=max_marks_per_question.get(label, 0),
            students_attempted=ad.get("students_attempted", 0),
            benchmark=ad.get("benchmark", 0),
            students_scored=ad.get("students_scored", 0),
            assessment_pct=ad.get("assessment_pct", 0),
            attainment=ad.get("attainment", 0),
        ))

    # CO-Question mapping (use edited or cached)
    co_question_mapping = request.edited_co_question_mapping or cached.get("co_question_mapping", {})
    co_question_averages = compute_co_question_average(co_question_mapping, assessment_data)

    # Table 5
    table5_results = compute_table5_from_assessment(co_question_mapping, assessment_data, question_types)

    # Table 4
    table4 = cached.get("table4")

    return WizardRecalcResponse(
        students=wizard_students,
        assessment_columns=assessment_rows,
        co_question_averages=co_question_averages,
        table4=table4,
        table5_results=table5_results,
        message="Recalculated successfully",
    )


@router.get("/api/wizard/settings")
async def get_wizard_settings():
    """Get default wizard settings."""
    return WizardSettings()


@router.post("/api/wizard/settings")
async def save_wizard_settings(settings: WizardSettings):
    """Save wizard settings (for session)."""
    return {"status": "ok", "settings": settings, "message": "Settings saved"}
