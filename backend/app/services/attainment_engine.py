"""
Attainment calculation engine.

Combines Internal (CIE), External (SEE), and Survey (Indirect) results
into the final CO attainment, then maps CO attainments to PO/PSO outcomes.

Verified formulas:
  Direct %    = CIE% × 0.4 + SEE% × 0.6
  Direct Lvl  = CIE_Lvl × 0.4 + SEE_Lvl × 0.6
  Total %     = Direct% × 0.8 + Indirect% × 0.2
  Total Lvl   = Direct_Lvl × 0.8 + Indirect_Lvl × 0.2

PO/PSO Mapping (verified against workbook):
  PO Avg        = mean of NON-ZERO mapping values for that PO
  PO Weightage  = PO Avg / 3.0
  PO Attainment = Avg(ALL CO Total Levels) × PO Weightage
  PO Target     = PO Avg × 0.7
  Target Met    = PO Attainment >= PO Target
"""

from typing import Dict, List, Optional

from app.models.schemas import (
    InternalResult,
    ExternalResult,
    SurveyResult,
    COPOMapping,
    AttainmentResult,
    COResult,
    POResult,
)


def calculate_attainment(
    internal: InternalResult,
    external: ExternalResult,
    survey: SurveyResult,
    co_po_mapping: Optional[COPOMapping] = None,
) -> AttainmentResult:
    """
    Run the full attainment calculation pipeline.

    1. Compute CO-level direct and total attainment (% and levels).
    2. Map CO attainments to PO/PSOs using the verified formulas.
    """
    co_results: list[COResult] = []
    all_cos = list(internal.co_assessment_pct.keys())

    # ── Step 1: Per-CO attainment ────────────────────────────────
    for co in all_cos:
        cie_pct = internal.co_assessment_pct.get(co, 0.0)
        see_pct = external.co_assessment_pct.get(co, 0.0)
        survey_pct = survey.co_percentages.get(co, 0.0)

        cie_lvl = float(internal.co_cie_levels.get(co, 0))
        see_lvl = float(external.co_see_levels.get(co, 0))
        survey_grade = survey.co_grades.get(co, 0.0)

        # Direct attainment = CIE × 0.4 + SEE × 0.6
        direct_pct = (0.4 * cie_pct) + (0.6 * see_pct)
        direct_lvl = (0.4 * cie_lvl) + (0.6 * see_lvl)

        # Total attainment = Direct × 0.8 + Indirect × 0.2
        total_pct = (0.8 * direct_pct) + (0.2 * survey_pct)
        total_lvl = (0.8 * direct_lvl) + (0.2 * survey_grade)

        co_results.append(COResult(
            co_id=co,
            cie_percentage=cie_pct,
            see_percentage=see_pct,
            direct_percentage=direct_pct,
            indirect_percentage=survey_pct,
            total_percentage=total_pct,
            cie_level=cie_lvl,
            see_level=see_lvl,
            direct_level=direct_lvl,
            survey_grade=survey_grade,
            total_level=total_lvl,
            target_value=0.0,
            attained="NO",
        ))

    # ── Step 2: Average of ALL CO total levels ──────────────────
    avg_total_lvl = 0.0
    if co_results:
        avg_total_lvl = sum(r.total_level for r in co_results) / len(co_results)

    # ── Step 3: PO/PSO Attainment Mapping ───────────────────────
    po_results: list[POResult] = []

    if co_po_mapping and co_po_mapping.po_ids:
        for po in co_po_mapping.po_ids:
            # Collect non-zero mapping values and their CO ids
            non_zero_values: list[float] = []
            mapped_co_ids: list[str] = []

            for co in all_cos:
                val = co_po_mapping.mapping.get(co, {}).get(po, 0.0)
                if val > 0:
                    non_zero_values.append(val)
                    mapped_co_ids.append(co)

            if len(non_zero_values) == 0:
                # No COs mapped to this PO — skip entirely
                continue

            # PO Avg = mean of non-zero mapping values
            po_avg = sum(non_zero_values) / len(non_zero_values)

            # PO Weightage = PO Avg / 3.0
            po_weightage = po_avg / 3.0

            # PO Attainment = Avg(ALL CO Total Levels) × PO Weightage
            po_attainment = avg_total_lvl * po_weightage

            # PO Target = PO Avg × 0.7
            po_target = po_avg * 0.7

            # Target achieved?
            target_met = "YES" if po_attainment >= po_target - 0.0001 else "NO"

            po_results.append(POResult(
                po_id=po,
                mapping_avg=round(po_avg, 5),
                po_weightage=round(po_weightage, 5),
                attainment_value=round(po_attainment, 5),
                target_value=round(po_target, 5),
                target_met=target_met,
                mapped_cos=mapped_co_ids,
            ))

        # Update CO-level target and attainment status
        # CO target = (avg of non-zero PO mapping weights for this CO) × 0.7
        for co_result in co_results:
            co_mapping = co_po_mapping.mapping.get(co_result.co_id, {})
            nonzero_weights = [w for w in co_mapping.values() if w > 0]
            if nonzero_weights:
                co_avg = sum(nonzero_weights) / len(nonzero_weights)
            else:
                co_avg = 0.0

            co_result.target_value = co_avg * 0.7
            co_result.attained = (
                "YES" if (co_result.total_level - co_result.target_value) >= -0.0001
                else "NO"
            )

    return AttainmentResult(
        co_results=co_results,
        po_results=po_results,
        course_attainment_avg=avg_total_lvl,
        co_target=0.0,
    )
