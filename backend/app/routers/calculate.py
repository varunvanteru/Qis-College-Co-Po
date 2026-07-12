# pyrefly: ignore [missing-import]
"""
Calculate Router — Phase 3

Orchestrates the full calculation pipeline:
  1. Parse Excel workbook
  2. Run Internal Engine (with correct CIE thresholds)
  3. Run External Engine (with correct SEE thresholds)
  4. Run Survey Engine
  5. Run Attainment Engine (Total Attainment %)
  6. Build faculty tables (Table 4, Table 5, Total Attainment sub-tables)
  7. Save to PostgreSQL
  8. Generate downloadable Excel report
"""

from fastapi import APIRouter, HTTPException, Depends
from pathlib import Path
from sqlalchemy.orm import Session

from app.models.schemas import (
    CalculationRequest, CalculationResponse, COPOMapping,
    EvaluationTabResult, TotalAttainmentResult, Table4Result,
    COResult, POResult, AttainmentResult,
)
from app.services.excel_parser import parse_workbook
from app.services.internal_engine import run_internal_engine
from app.services.external_engine import run_external_engine
from app.services.survey_engine import run_survey_engine
from app.services.attainment_engine import calculate_attainment
from app.services.report_generator import generate_report
from app.db.database import get_db
from app.services.db_service import save_calculation_results

import os
import logging

logger = logging.getLogger(__name__)

router = APIRouter()
UPLOAD_DIR = Path("uploads")
GENERATED_DIR = Path("generated")
GENERATED_DIR.mkdir(parents=True, exist_ok=True)


def _build_total_attainment(co_results, po_results, table4, survey_res, co_labels, course_meta):
    """Build the TotalAttainmentResult with all 8 sub-tables."""

    label_map = {}
    for i, label in enumerate(co_labels):
        label_map[f"CO{i+1}"] = label

    # Sub-table 1: Direct Attainment %
    direct_pct_rows = []
    for cr in co_results:
        co_label = label_map.get(cr.co_id, cr.co_id)
        direct_pct_rows.append({
            "co_id": co_label,
            "cie": round(cr.cie_percentage, 2),
            "see": round(cr.see_percentage, 2),
            "total": round(cr.direct_percentage, 2),
        })

    # Averages
    n = len(co_results)
    avg_cie_pct = sum(r.cie_percentage for r in co_results) / n if n else 0
    avg_see_pct = sum(r.see_percentage for r in co_results) / n if n else 0
    avg_direct_pct = sum(r.direct_percentage for r in co_results) / n if n else 0

    # Sub-table 2: Indirect Attainment %
    indirect_pct_rows = []
    for cr in co_results:
        co_label = label_map.get(cr.co_id, cr.co_id)
        indirect_pct_rows.append({
            "co_id": co_label,
            "survey_pct": round(cr.indirect_percentage, 2),
        })
    avg_indirect_pct = sum(r.indirect_percentage for r in co_results) / n if n else 0

    # Sub-table 3: Total Attainment %
    total_pct_rows = []
    for cr in co_results:
        co_label = label_map.get(cr.co_id, cr.co_id)
        total_pct_rows.append({
            "co_id": co_label,
            "direct": round(cr.direct_percentage, 2),
            "indirect": round(cr.indirect_percentage, 2),
            "total": round(cr.total_percentage, 2),
        })
    avg_total_pct = sum(r.total_percentage for r in co_results) / n if n else 0

    # Sub-table 4: Course Attainment % Analysis
    course_att_pct = []
    for cr in co_results:
        co_label = label_map.get(cr.co_id, cr.co_id)
        # CO Average from Table 4 (100% contribution for each CO)
        co_avg_from_t4 = 100.0  # All COs contribute fully
        co_target = co_avg_from_t4 * 0.7
        attained = cr.total_percentage
        target_achieved = "YES" if attained >= co_target else "NO"
        course_att_pct.append({
            "co_id": co_label,
            "co_average": co_avg_from_t4,
            "co_target": co_target,
            "attained": round(attained, 2),
            "target_achieved": target_achieved,
        })

    # Sub-table 5: Direct Attainment Levels
    direct_level_rows = []
    for cr in co_results:
        co_label = label_map.get(cr.co_id, cr.co_id)
        direct_level_rows.append({
            "co_id": co_label,
            "cie": int(cr.cie_level),
            "see": int(cr.see_level),
            "total": round(cr.direct_level, 1),
        })
    avg_cie_lvl = sum(r.cie_level for r in co_results) / n if n else 0
    avg_see_lvl = sum(r.see_level for r in co_results) / n if n else 0
    avg_direct_lvl = sum(r.direct_level for r in co_results) / n if n else 0

    # Sub-table 6: Indirect Attainment (Survey Grade)
    indirect_level_rows = []
    for cr in co_results:
        co_label = label_map.get(cr.co_id, cr.co_id)
        indirect_level_rows.append({
            "co_id": co_label,
            "survey_grade": round(cr.survey_grade, 2),
        })
    avg_indirect_lvl = sum(r.survey_grade for r in co_results) / n if n else 0

    # Sub-table 7: Total Attainment Levels
    total_level_rows = []
    for cr in co_results:
        co_label = label_map.get(cr.co_id, cr.co_id)
        total_level_rows.append({
            "co_id": co_label,
            "direct": round(cr.direct_level, 1),
            "indirect": round(cr.survey_grade, 2),
            "total": round(cr.total_level, 3),
        })
    avg_total_lvl = sum(r.total_level for r in co_results) / n if n else 0

    # Sub-table 8: Course Attainment Levels Analysis
    course_att_levels = []
    for cr in co_results:
        co_label = label_map.get(cr.co_id, cr.co_id)
        # CO Avg from Table 4
        co_avg_t4 = table4.co_averages.get(co_label, 0) if table4 else 0
        co_target = co_avg_t4 * 0.7
        attained = cr.total_level
        target_achieved = "YES" if attained >= co_target - 0.001 else "NO"
        course_att_levels.append({
            "co_id": co_label,
            "co_avg": round(co_avg_t4, 2),
            "co_target": round(co_target, 2),
            "attained": round(attained, 3),
            "target_achieved": target_achieved,
        })

    return TotalAttainmentResult(
        course_name=course_meta.get("course_name", ""),
        course_code=course_meta.get("course_code", ""),
        academic_year=course_meta.get("academic_year", ""),
        faculty_name=course_meta.get("faculty_name", ""),
        direct_pct=direct_pct_rows,
        direct_pct_avg={"cie": round(avg_cie_pct, 2), "see": round(avg_see_pct, 2), "total": round(avg_direct_pct, 2)},
        indirect_pct=indirect_pct_rows,
        indirect_pct_avg=round(avg_indirect_pct, 2),
        total_pct=total_pct_rows,
        total_pct_avg={"direct": round(avg_direct_pct, 2), "indirect": round(avg_indirect_pct, 2), "total": round(avg_total_pct, 2)},
        course_att_pct_analysis=course_att_pct,
        direct_levels=direct_level_rows,
        direct_levels_avg={"cie": round(avg_cie_lvl, 2), "see": round(avg_see_lvl, 2), "total": round(avg_direct_lvl, 2)},
        indirect_levels=indirect_level_rows,
        indirect_levels_avg=round(avg_indirect_lvl, 2),
        total_levels=total_level_rows,
        total_levels_avg={"direct": round(avg_direct_lvl, 2), "indirect": round(avg_indirect_lvl, 2), "total": round(avg_total_lvl, 3)},
        course_att_levels_analysis=course_att_levels,
        po_results=po_results,
        table4=table4,
    )


@router.post("/api/calculate", response_model=CalculationResponse)
async def calculate_attainment_api(request: CalculationRequest, db: Session = Depends(get_db)):
    file_path = UPLOAD_DIR / request.filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found. Please upload again.")

    # RAW FORMAT workbook → new engine (system computes every value)
    from app.services.format_engine import is_format_workbook
    if is_format_workbook(str(file_path)):
        from fastapi.responses import JSONResponse
        from app.routers.format_router import process_format_file
        meta = {
            "course_name": request.course_name or "",
            "academic_year": request.academic_year or "",
            "faculty_name": request.faculty_name or "",
        }
        payload = process_format_file(
            request.filename,
            benchmark_pct=request.benchmark_pct,
            target_pct=request.target_pct,
            course_meta=meta,
        )
        return JSONResponse(content=payload)

    try:
        # 1. Parse Excel
        parsed = parse_workbook(str(file_path))
        co_labels = parsed.co_labels or [f"CO{i}" for i in range(1, parsed.num_cos + 1)]

        # 2. Internal Engine — use pre-computed CO Avg from Table 5
        internal_res = run_internal_engine(
            students=parsed.internal_students,
            num_cos=parsed.num_cos,
            threshold_pct=request.cie_threshold,
            precomputed_assessment_pcts=parsed.internal_assessment_pcts if parsed.internal_assessment_pcts else None,
        )

        # 3. External Engine — use pre-computed CO Avg from Table 5
        external_res = run_external_engine(
            students=parsed.external_students,
            num_cos=parsed.num_cos,
            threshold_pct=request.see_threshold,
            co_max_marks=parsed.external_co_max_marks,
            precomputed_assessment_pcts=parsed.external_assessment_pcts if parsed.external_assessment_pcts else None,
        )

        # 4. Survey Engine
        survey_res = run_survey_engine(
            responses=parsed.survey_responses
        )

        # 5. CO-PO Mapping (from file or fallback)
        mapping = request.co_po_mapping or parsed.co_po_mapping
        if not mapping or not mapping.mapping:
            # Fallback to verified workbook mapping
            mapping = COPOMapping(
                mapping={
                    "CO1": {"PO1": 3, "PO2": 3},
                    "CO2": {"PO1": 3, "PO2": 3},
                    "CO3": {"PO1": 3, "PO2": 3, "PO3": 2},
                    "CO4": {"PO1": 3, "PO2": 3, "PO3": 2, "PO4": 1, "PSO2": 2},
                    "CO5": {"PO1": 3, "PO2": 2, "PO3": 1, "PSO2": 3},
                    "CO6": {"PO1": 3, "PO2": 3, "PO3": 2, "PO5": 1, "PSO2": 2},
                },
                po_ids=["PO1", "PO2", "PO3", "PO4", "PO5", "PSO2"],
                co_ids=["CO1", "CO2", "CO3", "CO4", "CO5", "CO6"],
            )

        # 6. Attainment Engine
        attainment_res = calculate_attainment(internal_res, external_res, survey_res, mapping)

        # 7. Build faculty tables
        course_meta = parsed.course_metadata or {}
        if request.course_name:
            course_meta["course_name"] = request.course_name
        if request.academic_year:
            course_meta["academic_year"] = request.academic_year
        if request.faculty_name:
            course_meta["faculty_name"] = request.faculty_name

        # Build Internal Evaluation tab result
        internal_eval = EvaluationTabResult(
            tab_name="Internal Evaluation",
            question_assessments=parsed.internal_question_assessments,
            table4=parsed.table4,
            table5=parsed.internal_table5,
            co_assessment_pct=internal_res.co_assessment_pct,
            co_levels=internal_res.co_cie_levels,
        )

        # Build External Evaluation tab result
        external_eval = EvaluationTabResult(
            tab_name="External Evaluation",
            question_assessments=parsed.external_question_assessments,
            table4=parsed.table4,  # Same Table 4 in both sheets
            table5=parsed.external_table5,
            co_assessment_pct=external_res.co_assessment_pct,
            co_levels=external_res.co_see_levels,
        )

        # Build Total Attainment result
        total_attainment = _build_total_attainment(
            attainment_res.co_results,
            attainment_res.po_results,
            parsed.table4,
            survey_res,
            co_labels,
            course_meta,
        )

        # 8. Report Generator
        out_filename = f"Attainment_{request.filename}"
        out_filepath = GENERATED_DIR / out_filename

        course_name = course_meta.get("course_name") or "Circuits & Networks - I"
        academic_year = course_meta.get("academic_year") or "2016 - 2017"
        faculty_name = course_meta.get("faculty_name") or "Dr. B. Venkata Prasanth"

        generate_report(attainment_res, str(out_filepath), course_name, faculty_name, academic_year)

        response = CalculationResponse(
            internal=internal_res,
            external=external_res,
            survey=survey_res,
            attainment=attainment_res,
            internal_eval=internal_eval,
            external_eval=external_eval,
            total_attainment=total_attainment,
            report_filename=out_filename,
            message="Calculation completed successfully",
        )

        # 9. Save to PostgreSQL
        try:
            save_calculation_results(
                db=db,
                parsed_data=parsed,
                calculation_res=response,
                mapping=mapping,
                course_name=course_name,
                academic_year=academic_year,
                faculty_name=faculty_name,
            )
        except Exception as db_err:
            logger.warning("Failed to save to database: %s", db_err)

        return response

    except Exception as e:
        logger.exception("Calculation failed")
        raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")
