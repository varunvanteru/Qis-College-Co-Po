"""
Course End Survey Engine

Computes survey grades and percentages using the exact workbook formula:

  GRADE      = ROUND(((C*5 + D*4 + E*3 + F*2 + G*1) / SUM(C:G)) * (3/5), 2)
  PERCENTAGE = GRADE * (100/3)

Where:
  C = count of "Strongly Agree" (weight 5)
  D = count of "Agree" (weight 4)
  E = count of "Neutral" (weight 3)
  F = count of "Disagree" (weight 2)
  G = count of "Strongly Disagree" (weight 1)

Verified against workbook:
  C126.1: GRADE = 2.59, % = 86.33
"""

from __future__ import annotations

import logging
import math

from app.models.schemas import SurveyResponse, SurveyResult

logger = logging.getLogger(__name__)


def _compute_survey_grade(resp: SurveyResponse) -> tuple[float, float]:
    """
    Compute the survey grade and percentage for a single CO.

    Formula:
      weighted_sum = C*5 + D*4 + E*3 + F*2 + G*1
      total = C + D + E + F + G
      GRADE = ROUND((weighted_sum / total) * (3/5), 2)
      PERCENTAGE = GRADE * (100/3)

    Returns (grade, percentage).
    """
    c = resp.strongly_agree       # 5 - Strongly Agree
    d = resp.agree                # 4 - Agree
    e = resp.neutral              # 3 - Neutral
    f = resp.disagree             # 2 - Disagree
    g = resp.strongly_disagree    # 1 - Strongly Disagree

    total = c + d + e + f + g
    if total == 0:
        return 0.0, 0.0

    weighted_sum = (c * 5) + (d * 4) + (e * 3) + (f * 2) + (g * 1)

    # GRADE = ROUND(((weighted_sum / total) * (3/5)), 2)
    grade = round((weighted_sum / total) * (3 / 5), 2)

    # PERCENTAGE = GRADE * (100/3)
    percentage = round(grade * (100 / 3), 2)

    return grade, percentage


def run_survey_engine(
    responses: list[SurveyResponse],
) -> SurveyResult:
    """
    Run the course-end survey engine.

    For each CO survey response, compute grade and percentage.
    Returns the result with CO-wise grades and percentages.
    """
    computed_responses: list[SurveyResponse] = []
    co_grades: dict[str, float] = {}
    co_percentages: dict[str, float] = {}

    for resp in responses:
        resp_copy = resp.model_copy(deep=True)

        # Compute total responses
        total = (
            resp_copy.strongly_agree
            + resp_copy.agree
            + resp_copy.neutral
            + resp_copy.disagree
            + resp_copy.strongly_disagree
        )
        resp_copy.total_responses = total

        # Compute grade and percentage
        grade, pct = _compute_survey_grade(resp_copy)
        resp_copy.grade = grade
        resp_copy.percentage = pct

        co_grades[resp_copy.co_id] = grade
        co_percentages[resp_copy.co_id] = pct

        computed_responses.append(resp_copy)

        logger.debug(
            "Survey %s: grade=%.2f, pct=%.2f (total=%d)",
            resp_copy.co_id, grade, pct, total,
        )

    logger.info(
        "Survey engine complete: %d COs, grades=%s",
        len(computed_responses),
        {k: f"{v:.2f}" for k, v in co_grades.items()},
    )

    return SurveyResult(
        responses=computed_responses,
        co_grades=co_grades,
        co_percentages=co_percentages,
        num_cos=len(computed_responses),
    )
