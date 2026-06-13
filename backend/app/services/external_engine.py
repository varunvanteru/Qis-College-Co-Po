"""
External (SEE) Evaluation Engine

Processes CO-wise external marks and computes:
  - CO totals per student
  - Benchmark evaluation per CO
  - SEE attainment levels

SEE Attainment Levels (DIFFERENT from CIE thresholds):
  >= 70% → 3
  >= 60% → 2
  >= 50% → 1
  else   → 0

Typical external marks structure (per the workbook):
  Part A: 2-mark questions mapped to COs
  Part B: 10-mark questions mapped to COs
  CO1 = Q(D) + Q(E) + Q(N)  → max 14M
  CO2 = Q(F) + Q(O)         → max 12M
  CO3 = Q(G) + Q(H) + Q(P)  → max 14M
  etc.
"""

from __future__ import annotations

import logging
import math
from typing import Optional

from app.models.schemas import ExternalResult, StudentExternalMarks

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# CO-wise benchmark evaluation
# ──────────────────────────────────────────────────────────────────────

def _compute_see_assessment(
    students: list[StudentExternalMarks],
    num_cos: int,
    co_max_marks: dict[str, float],
    threshold_pct: float = 50.0,
) -> dict[str, float]:
    """
    Compute CO-wise SEE assessment percentage:
      Assessment% = (Students_Attained / Students_Attempted) × 100

    A student "attains" a CO if their marks for that CO >= threshold_pct% of max marks.
    """
    co_assessment: dict[str, float] = {}

    for i in range(1, num_cos + 1):
        co_key = f"CO{i}"
        attempted = 0
        attained = 0
        max_marks = co_max_marks.get(co_key, 14.0)

        if max_marks <= 0:
            co_assessment[co_key] = 0.0
            continue

        for student in students:
            if student.is_absent:
                continue
            attempted += 1

            marks = student.co_marks.get(co_key, 0.0)
            threshold = max_marks * (threshold_pct / 100.0)
            if marks >= threshold:
                attained += 1

        if attempted > 0:
            co_assessment[co_key] = round((attained / attempted) * 100, 2)
        else:
            co_assessment[co_key] = 0.0

    return co_assessment


# ──────────────────────────────────────────────────────────────────────
# SEE Level assignment
# ──────────────────────────────────────────────────────────────────────

def _assign_see_levels(co_pcts: dict[str, float]) -> dict[str, int]:
    """
    Assign SEE attainment levels based on assessment percentage:
      >= 70% → 3
      >= 60% → 2
      >= 50% → 1
      else   → 0

    NOTE: These thresholds are DIFFERENT from CIE (80/70/60).
    """
    levels: dict[str, int] = {}
    for co_key, pct in co_pcts.items():
        if pct >= 70:
            levels[co_key] = 3
        elif pct >= 60:
            levels[co_key] = 2
        elif pct >= 50:
            levels[co_key] = 1
        else:
            levels[co_key] = 0
    return levels


# ──────────────────────────────────────────────────────────────────────
# Main engine entry point
# ──────────────────────────────────────────────────────────────────────

def run_external_engine(
    students: list[StudentExternalMarks],
    num_cos: int,
    co_max_marks: Optional[dict[str, float]] = None,
    threshold_pct: float = 50.0,
    precomputed_assessment_pcts: Optional[dict[str, float]] = None,
) -> ExternalResult:
    """
    Run the full external evaluation engine.

    1. Validate student CO marks.
    2. Compute CO-wise SEE assessment percentages.
    3. Assign SEE attainment levels.

    Parameters
    ----------
    students : parsed student external marks
    num_cos : number of Course Outcomes
    co_max_marks : maximum possible marks per CO
    threshold_pct : benchmark threshold for SEE (default 50%)
    precomputed_assessment_pcts : optional pre-computed percentages from sheet

    Returns
    -------
    ExternalResult with students, CO assessment %s, and SEE levels
    """
    # Default max marks if not provided
    if co_max_marks is None:
        # Standard distribution from workbook:
        # CO1=14M, CO2=12M, CO3=14M, CO4=12M, CO5=14M, CO6=12M (approximate)
        defaults = [14.0, 12.0, 14.0, 12.0, 14.0, 12.0]
        co_max_marks = {}
        for i in range(1, num_cos + 1):
            co_max_marks[f"CO{i}"] = defaults[(i - 1) % len(defaults)]

    # Ensure all COs are covered
    for i in range(1, num_cos + 1):
        co_key = f"CO{i}"
        if co_key not in co_max_marks or co_max_marks[co_key] <= 0:
            co_max_marks[co_key] = 14.0

    # Compute assessment percentages
    if precomputed_assessment_pcts and len(precomputed_assessment_pcts) >= num_cos:
        co_pcts = precomputed_assessment_pcts
        logger.info("Using pre-computed SEE assessment percentages")
    else:
        co_pcts = _compute_see_assessment(
            students, num_cos, co_max_marks, threshold_pct
        )
        logger.info("Computed SEE assessment percentages: %s", co_pcts)

    # Assign SEE levels
    see_levels = _assign_see_levels(co_pcts)

    logger.info(
        "External engine complete: %d students, SEE levels=%s",
        len(students), see_levels,
    )

    return ExternalResult(
        students=students,
        co_assessment_pct=co_pcts,
        co_see_levels=see_levels,
        co_max_marks=co_max_marks,
        num_cos=num_cos,
    )
