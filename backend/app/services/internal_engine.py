"""
Internal Evaluation Engine

Implements all internal marks calculations that match the workbook formulas exactly:

  MID_I_TOTAL   = Subjective_I + Objective_I
  MID_II_TOTAL  = Subjective_II + Objective_II
  80%_MID_I     = ROUND(0.8 * MID_I_TOTAL, 0)
  20%_MID_I     = ROUND(0.2 * MID_I_TOTAL, 0)
  80%_MID_II    = ROUND(0.8 * MID_II_TOTAL, 0)
  20%_MID_II    = ROUND(0.2 * MID_II_TOTAL, 0)
  PERCENT_CAL   = ROUNDUP((0.8 * MAX(MID_I, MID_II)) + (0.2 * MIN(MID_I, MID_II)), 0)
  FINAL_INTERNAL = ASSIGNMENT_TOTAL + PERCENT_CAL

CIE Attainment Levels:
  >= 80% → 3
  >= 70% → 2
  >= 60% → 1
  else   → 0

Verified against workbook test values:
  Student ARIKATLA MANOGNA: MID-I=16, MID-II=18, Percent Cal=18, Final=28 (assignment=10)
"""

from __future__ import annotations

import logging
import math
from typing import Optional

from app.models.schemas import InternalResult, StudentInternalMarks

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# Per-student calculations
# ──────────────────────────────────────────────────────────────────────

def _compute_student_internals(student: StudentInternalMarks) -> StudentInternalMarks:
    """
    (Re-)compute all derived fields for one student from raw CO-wise marks.

    If the student was parsed with pre-computed values from the sheet,
    this function recalculates from the raw CO marks and overwrites them,
    ensuring consistency.
    """
    if student.is_absent:
        # Zero out everything for absent students
        student.mid1_total = 0.0
        student.mid2_total = 0.0
        student.mid1_80pct = 0.0
        student.mid1_20pct = 0.0
        student.mid2_80pct = 0.0
        student.mid2_20pct = 0.0
        student.percent_cal = 0.0
        student.assignment_total = 0.0
        student.final_internal = 0.0
        return student

    # MID-I total = sum(subjective COs) + sum(objective COs)
    subj1_total = sum(student.mid1_subjective.values())
    obj1_total = sum(student.mid1_objective.values())
    mid1_total = subj1_total + obj1_total

    # MID-II total
    subj2_total = sum(student.mid2_subjective.values())
    obj2_total = sum(student.mid2_objective.values())
    mid2_total = subj2_total + obj2_total

    # Assignment total
    assign_total = sum(student.assignment.values())

    # 80% and 20% of each MID  (Excel ROUND → Python round() with 0 decimals)
    pct80_m1 = round(0.8 * mid1_total, 0)
    pct20_m1 = round(0.2 * mid1_total, 0)
    pct80_m2 = round(0.8 * mid2_total, 0)
    pct20_m2 = round(0.2 * mid2_total, 0)

    # PERCENT_CAL = ROUNDUP((0.8 * MAX(MID_I, MID_II)) + (0.2 * MIN(MID_I, MID_II)), 0)
    # Excel ROUNDUP(x, 0) = math.ceil(x) for positive x
    max_mid = max(mid1_total, mid2_total)
    min_mid = min(mid1_total, mid2_total)
    percent_cal_raw = (0.8 * max_mid) + (0.2 * min_mid)
    percent_cal = math.ceil(percent_cal_raw)

    # FINAL_INTERNAL = ASSIGNMENT_TOTAL + PERCENT_CAL
    final_internal = assign_total + percent_cal

    # Update student
    student.mid1_total = mid1_total
    student.mid2_total = mid2_total
    student.mid1_80pct = pct80_m1
    student.mid1_20pct = pct20_m1
    student.mid2_80pct = pct80_m2
    student.mid2_20pct = pct20_m2
    student.percent_cal = float(percent_cal)
    student.assignment_total = assign_total
    student.final_internal = float(final_internal)

    return student


# ──────────────────────────────────────────────────────────────────────
# CO-wise benchmark evaluation
# ──────────────────────────────────────────────────────────────────────

def _compute_co_wise_assessment(
    students: list[StudentInternalMarks],
    num_cos: int,
    threshold_pct: float = 60.0,
) -> dict[str, float]:
    """
    Compute CO-wise assessment percentage:
      Assessment% = (Students_Attained / Students_Attempted) × 100

    A student "attains" a CO if their CO marks (internal + assignment for that CO)
    reach the threshold percentage of the maximum possible marks for that CO.

    The internal evaluation sheet uses individual CO columns from MID-I subjective,
    MID-I objective, MID-II subjective, MID-II objective, and assignment.
    We compute the best-of-two-MIDs per CO + assignment per CO, then compare to
    the maximum possible.
    """
    co_assessment: dict[str, float] = {}

    for i in range(1, num_cos + 1):
        co_key = f"CO{i}"
        attempted = 0
        attained = 0

        for student in students:
            if student.is_absent:
                continue
            attempted += 1

            # Get per-CO marks
            subj1 = student.mid1_subjective.get(co_key, 0.0)
            obj1 = student.mid1_objective.get(co_key, 0.0)
            subj2 = student.mid2_subjective.get(co_key, 0.0)
            obj2 = student.mid2_objective.get(co_key, 0.0)
            assign = student.assignment.get(co_key, 0.0)

            mid1_co = subj1 + obj1
            mid2_co = subj2 + obj2

            # Best of two MIDs for this CO (using 80/20 formula per CO)
            max_co_mid = max(mid1_co, mid2_co)
            min_co_mid = min(mid1_co, mid2_co)
            best_mid_co = (0.8 * max_co_mid) + (0.2 * min_co_mid)
            total_co = math.ceil(best_mid_co) + assign

            # Determine max possible marks per CO
            # MID max is typically 5 (subjective) + 5 (objective) = 10 per CO for MID
            # After 80/20 formula applied to max of 10: ceil(0.8*10 + 0.2*10) = 10
            # Assignment typically 5 per CO → total 15
            # We dynamically determine max from the first non-absent student's structure
            # For the standard workbook: internal CO max = ceil(0.8*10 + 0.2*10) + 5 = 15
            # But we should be flexible; use configurable max or detect from data
            # Using a safe heuristic: 15 marks max per CO for internal
            co_max = 15.0  # Will be overridden below if we can detect

            # Threshold check
            threshold_marks = co_max * (threshold_pct / 100.0)
            if total_co >= threshold_marks:
                attained += 1

        if attempted > 0:
            co_assessment[co_key] = round((attained / attempted) * 100, 2)
        else:
            co_assessment[co_key] = 0.0

    return co_assessment


def _compute_co_wise_assessment_from_totals(
    students: list[StudentInternalMarks],
    num_cos: int,
    co_max_marks: Optional[dict[str, float]] = None,
    threshold_pct: float = 60.0,
) -> dict[str, float]:
    """
    Alternative CO-wise assessment using the total internal marks.
    
    For each CO, compute:
    - Students who achieved >= threshold_pct% of max marks in that CO's
      combined internal evaluation (MID best-of-two + assignment)
    - Assessment% = attained / attempted * 100
    """
    if co_max_marks is None:
        co_max_marks = {f"CO{i}": 15.0 for i in range(1, num_cos + 1)}

    co_assessment: dict[str, float] = {}

    for i in range(1, num_cos + 1):
        co_key = f"CO{i}"
        attempted = 0
        attained = 0
        max_marks = co_max_marks.get(co_key, 15.0)

        for student in students:
            if student.is_absent:
                continue
            attempted += 1

            # Per-CO computation
            subj1 = student.mid1_subjective.get(co_key, 0.0)
            obj1 = student.mid1_objective.get(co_key, 0.0)
            subj2 = student.mid2_subjective.get(co_key, 0.0)
            obj2 = student.mid2_objective.get(co_key, 0.0)
            assign = student.assignment.get(co_key, 0.0)

            mid1_co = subj1 + obj1
            mid2_co = subj2 + obj2
            max_co = max(mid1_co, mid2_co)
            min_co = min(mid1_co, mid2_co)
            best_co = math.ceil(0.8 * max_co + 0.2 * min_co)
            total_co = best_co + assign

            threshold = max_marks * (threshold_pct / 100.0)
            if total_co >= threshold:
                attained += 1

        if attempted > 0:
            co_assessment[co_key] = round((attained / attempted) * 100, 2)
        else:
            co_assessment[co_key] = 0.0

    return co_assessment


# ──────────────────────────────────────────────────────────────────────
# CIE Level assignment
# ──────────────────────────────────────────────────────────────────────

def _assign_cie_levels(co_pcts: dict[str, float]) -> dict[str, int]:
    """
    Assign CIE attainment levels based on assessment percentage:
      >= 80% → 3
      >= 70% → 2
      >= 60% → 1
      else   → 0
    """
    levels: dict[str, int] = {}
    for co_key, pct in co_pcts.items():
        if pct >= 80:
            levels[co_key] = 3
        elif pct >= 70:
            levels[co_key] = 2
        elif pct >= 60:
            levels[co_key] = 1
        else:
            levels[co_key] = 0
    return levels


# ──────────────────────────────────────────────────────────────────────
# Main engine entry point
# ──────────────────────────────────────────────────────────────────────

def run_internal_engine(
    students: list[StudentInternalMarks],
    num_cos: int,
    threshold_pct: float = 60.0,
    co_max_marks: Optional[dict[str, float]] = None,
    precomputed_assessment_pcts: Optional[dict[str, float]] = None,
) -> InternalResult:
    """
    Run the full internal evaluation engine.

    1. Recalculate all per-student marks from raw CO data.
    2. Compute CO-wise assessment percentages.
    3. Assign CIE attainment levels.

    Parameters
    ----------
    students : parsed student data (may have pre-computed values from sheet)
    num_cos : number of Course Outcomes
    threshold_pct : benchmark threshold (default 60%)
    co_max_marks : optional max marks per CO for threshold calculation
    precomputed_assessment_pcts : if provided, use these instead of computing

    Returns
    -------
    InternalResult with students, CO assessment %s, and CIE levels
    """
    # Step 1: Recalculate per-student values
    computed_students = []
    for student in students:
        computed = _compute_student_internals(student.model_copy(deep=True))
        computed_students.append(computed)

    # Step 2: CO-wise assessment percentages
    if precomputed_assessment_pcts and len(precomputed_assessment_pcts) >= num_cos:
        co_pcts = precomputed_assessment_pcts
        logger.info("Using pre-computed CIE assessment percentages from sheet")
    else:
        co_pcts = _compute_co_wise_assessment_from_totals(
            computed_students, num_cos, co_max_marks, threshold_pct
        )
        logger.info("Computed CIE assessment percentages: %s", co_pcts)

    # Step 3: CIE levels
    cie_levels = _assign_cie_levels(co_pcts)

    logger.info(
        "Internal engine complete: %d students, CIE levels=%s",
        len(computed_students), cie_levels,
    )

    return InternalResult(
        students=computed_students,
        co_assessment_pct=co_pcts,
        co_cie_levels=cie_levels,
        num_cos=num_cos,
    )
