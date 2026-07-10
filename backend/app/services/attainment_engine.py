"""
Attainment calculation engine.
Calculates total attainment combining internal, external, and survey results.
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
    co_results = []
    all_cos = list(internal.co_assessment_pct.keys())
    
    for co in all_cos:
        cie_pct = internal.co_assessment_pct.get(co, 0.0)
        see_pct = external.co_assessment_pct.get(co, 0.0)
        survey_pct = survey.co_percentages.get(co, 0.0)
        
        cie_lvl = float(internal.co_cie_levels.get(co, 0))
        see_lvl = float(external.co_see_levels.get(co, 0))
        survey_grade = survey.co_grades.get(co, 0.0)
        
        direct_pct = (0.4 * cie_pct) + (0.6 * see_pct)
        total_pct = (0.8 * direct_pct) + (0.2 * survey_pct)
        
        direct_lvl = (0.4 * cie_lvl) + (0.6 * see_lvl)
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
            attained="NO"
        ))
        
    po_results = []
    
    if co_po_mapping and co_po_mapping.po_ids:
        # Calculate PO Results
        for po in co_po_mapping.po_ids:
            mapping_values = [
                co_po_mapping.mapping.get(co, {}).get(po, 0.0)
                for co in all_cos
            ]
            
            # Average across ALL COs for PO Avg
            po_avg = sum(mapping_values) / len(mapping_values) if mapping_values else 0.0
            
            total_weight = sum(mapping_values)
            if total_weight > 0:
                weighted_sum = sum(
                    co_po_mapping.mapping.get(c.co_id, {}).get(po, 0.0) * c.total_level
                    for c in co_results
                )
                po_attainment = weighted_sum / total_weight
            else:
                po_attainment = 0.0
                
            po_target = po_avg * 0.7
            
            po_results.append(POResult(
                po_id=po,
                mapping_avg=po_avg,
                attainment_value=po_attainment,
                target_value=po_target,
                target_met="YES" if (po_attainment - po_target) >= -0.0001 else "NO"
            ))
            
        # Update CO targets and attainment status
        for co in co_results:
            # Average of non-zero mapping weights for this CO
            nonzero_weights = [w for w in co_po_mapping.mapping.get(co.co_id, {}).values() if w > 0]
            if nonzero_weights:
                co_avg = sum(nonzero_weights) / len(nonzero_weights)
            else:
                co_avg = 0.0
                
            co.target_value = co_avg * 0.7
            co.attained = "YES" if (co.total_level - co.target_value) >= -0.0001 else "NO"
            
    avg_total_lvl = 0.0
    if co_results:
        avg_total_lvl = sum(r.total_level for r in co_results) / len(co_results)
            
    return AttainmentResult(
        co_results=co_results,
        po_results=po_results,
        course_attainment_avg=avg_total_lvl,
        co_target=0.0
    )
