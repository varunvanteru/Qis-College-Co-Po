"""
FORMAT Workbook Router

Handles the new raw-upload flow: the faculty uploads the workbook in the
"CN-I CO Attainment 15.06.2026 (FORMAT)" layout (3 sheets of raw marks) and
the system computes every derived table.

Endpoints:
  POST /api/format/calculate  — run the full pipeline on an uploaded file
  (also used internally by /api/calculate when a FORMAT file is detected)
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.services.format_engine import run_format_pipeline, ALL_PO_IDS
from app.services.format_report import generate_format_report

logger = logging.getLogger(__name__)

router = APIRouter()
UPLOAD_DIR = Path("uploads")
GENERATED_DIR = Path("generated")
GENERATED_DIR.mkdir(parents=True, exist_ok=True)


class FormatCalcRequest(BaseModel):
    filename: str
    benchmark_pct: float = 50.0   # % of max marks used as benchmark
    target_pct: float = 70.0      # course target percentage
    # faculty's manual PART-B drop choices: {roll_no: [i, j]} (0-based CO idx)
    drop_overrides: Optional[dict[str, list[int]]] = None
    course_name: Optional[str] = None
    academic_year: Optional[str] = None
    faculty_name: Optional[str] = None


def _legacy_survey(survey: dict) -> dict:
    responses = []
    grades, pcts = {}, {}
    for i, r in enumerate(survey["rows"]):
        co_key = f"CO{i+1}"
        lv = r["levels"]
        responses.append({
            "co_id": r["co_label"],
            "co_statement": r["description"],
            "strongly_agree": lv["5"], "agree": lv["4"], "neutral": lv["3"],
            "disagree": lv["2"], "strongly_disagree": lv["1"],
            "total_responses": r["num_students"],
            "grade": r["level"] or 0.0,
            "percentage": r["pct"] or 0.0,
        })
        grades[co_key] = r["level"] or 0.0
        pcts[co_key] = r["pct"] or 0.0
    return {"responses": responses, "co_grades": grades,
            "co_percentages": pcts, "num_cos": len(responses)}


def _legacy_table4(internal: dict, target_pct: float) -> dict:
    cp = internal["co_po"]
    mapping, co_avgs = {}, {}
    co_ids = []
    for row in cp["rows"]:
        lbl = row["co_label"]
        co_ids.append(lbl)
        mapping[lbl] = {pid: (row["values"][pid] or 0.0) for pid in ALL_PO_IDS}
        co_avgs[lbl] = row["co_average"] or 0.0
    return {
        "title": "Mapping of COs with POs and PSOs",
        "mapping": mapping,
        "co_ids": co_ids,
        "po_ids": list(ALL_PO_IDS),
        "co_averages": co_avgs,
        "po_averages": cp["avg_row"],
        "po_weightages": cp["weightage_row"],
        "course_avg": cp["course_avg"] or 0.0,
        "course_target": cp["course_target"] or 0.0,
    }


def _legacy_table5(rows: list[dict], internal: bool) -> dict:
    co_results = []
    for t in rows:
        co_results.append({
            "co_id": t["co_label"],
            "sub_avg": t.get("sub_avg"),
            "obj_avg": t.get("obj_avg"),
            "asg_avg": t.get("asg_avg"),
            "co_avg": t["co_avg"] or 0.0,
            "co_level": t["co_level"],
            "attainment": t["attainment"],
            "question_pcts": t.get("cells", {}),
        })
    return {
        "title": "Map the COs with Questions",
        "co_results": co_results,
        "question_co_map": {},
        "question_headers": [],
        "question_groups": {},
    }


def _build_response(result: dict, report_filename: str, target_pct: float,
                    course_meta: dict) -> dict:
    """Build a response covering both the legacy CalculationData shape and
    the new sheet-accurate `sheets` structure."""
    internal, external = result["internal"], result["external"]
    survey, total = result["survey"], result["total"]
    labels = result["co_labels"]

    # legacy internal/external student summaries
    int_students = [{
        "sno": s["sno"], "roll_no": s["roll_no"], "name": s["name"],
        "mid1_total": s["total_mid1"], "mid2_total": s["total_mid2"],
        "percent_cal": s["pct_cal"], "assignment_total": s["total_assignment"],
        "final_internal": s["total_marks"], "is_absent": s["is_absent"],
    } for s in internal["students"]]

    ext_students = [{
        "sno": s["sno"], "roll_no": s["roll_no"], "name": s["name"],
        "co_marks": {f"CO{i+1}": (s["final_cos"].get(f"CO{i+1}") or 0.0) for i in range(6)},
        "total": sum(v for v in s["final_cos"].values() if v is not None),
        "is_absent": s["is_absent"],
    } for s in external["students"]]

    co_key = {lbl: f"CO{i+1}" for i, lbl in enumerate(labels)}
    cie_pct = {co_key[l]: round(v, 2) for l, v in internal["co_avg_list"].items()}
    see_pct = {co_key[l]: round(v, 2) for l, v in external["co_avg_list"].items()}

    table4 = _legacy_table4(internal, target_pct)

    # legacy attainment co_results / po_results
    co_results = []
    for i, lbl in enumerate(labels):
        d = total["direct_pct"][i]
        tp = total["total_pct"][i]
        dl = total["direct_levels"][i]
        il = total["indirect_levels"][i]
        tl = total["total_levels"][i]
        ca = total["course_att_levels_analysis"][i]
        co_results.append({
            "co_id": lbl,
            "cie_percentage": d["cie"], "see_percentage": d["see"],
            "direct_percentage": d["total"],
            "indirect_percentage": tp["indirect"],
            "total_percentage": tp["total"],
            "cie_level": dl["cie"], "see_level": dl["see"],
            "direct_level": dl["total"],
            "survey_grade": il["survey_grade"],
            "total_level": tl["total"],
            "target_value": ca["co_target"],
            "attained": ca["target_achieved"],
        })
    po_results = [{
        "po_id": r["po_id"],
        "mapping_avg": r["po_avg"],
        "po_weightage": internal["co_po"]["weightage_row"].get(r["po_id"], 0.0) or 0.0,
        "attainment_value": r["po_attainment"],
        "target_value": r["po_target"],
        "target_met": r["target_achieved"],
        "mapped_cos": [],
    } for r in total["po_rows"]]

    total_attainment = {
        "course_name": course_meta.get("course_name", ""),
        "course_code": course_meta.get("course_code", ""),
        "academic_year": course_meta.get("academic_year", ""),
        "faculty_name": course_meta.get("faculty_name", ""),
        "direct_pct": total["direct_pct"],
        "direct_pct_avg": total["direct_pct_avg"],
        "indirect_pct": total["indirect_pct"],
        "indirect_pct_avg": total["indirect_pct_avg"],
        "total_pct": total["total_pct"],
        "total_pct_avg": total["total_pct_avg"],
        "course_att_pct_analysis": total["course_att_pct_analysis"],
        "direct_levels": total["direct_levels"],
        "direct_levels_avg": total["direct_levels_avg"],
        "indirect_levels": total["indirect_levels"],
        "indirect_levels_avg": total["indirect_levels_avg"],
        "total_levels": total["total_levels"],
        "total_levels_avg": total["total_levels_avg"],
        "course_att_levels_analysis": total["course_att_levels_analysis"],
        "po_results": po_results,
        "table4": table4,
    }

    # strip non-serializable helpers (raw floats fine) from sheets copy
    return {
        "message": "FORMAT workbook processed successfully",
        "report_filename": report_filename,
        "internal": {
            "students": int_students,
            "co_assessment_pct": cie_pct,
            "co_cie_levels": {co_key[l]: (3 if v >= 80 else 2 if v >= 70 else 1)
                              for l, v in internal["co_avg_list"].items()},
            "num_cos": 6,
        },
        "external": {
            "students": ext_students,
            "co_assessment_pct": see_pct,
            "co_see_levels": {co_key[l]: (3 if v >= 70 else 2 if v >= 60 else 1)
                              for l, v in external["co_avg_list"].items()},
            "num_cos": 6,
        },
        "survey": _legacy_survey(survey),
        "attainment": {
            "co_results": co_results,
            "po_results": po_results,
            "course_attainment_avg": total["avg_attained_level"],
            "co_target": internal["co_po"]["course_target"] or 0.0,
        },
        "internal_eval": {
            "tab_name": "Internal Evaluation",
            "table4": table4,
            "table5": _legacy_table5(internal["table5"], internal=True),
            "co_assessment_pct": cie_pct,
            "co_levels": {},
        },
        "external_eval": {
            "tab_name": "External Evaluation",
            "table4": table4,
            "table5": _legacy_table5(external["final_table"], internal=False),
            "co_assessment_pct": see_pct,
            "co_levels": {},
        },
        "total_attainment": total_attainment,
        # New: complete sheet-accurate data for the frontend sheet views
        "sheets": result,
        "is_format": True,
    }


def process_format_file(filename: str, benchmark_pct: float = 50.0,
                        target_pct: float = 70.0,
                        course_meta: Optional[dict] = None,
                        drop_overrides: Optional[dict] = None) -> dict:
    file_path = UPLOAD_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found. Please upload again.")

    result = run_format_pipeline(
        str(file_path),
        benchmark_pct=benchmark_pct / 100.0,
        target_pct=target_pct / 100.0,
        drop_overrides=drop_overrides,
    )

    out_filename = f"CO_PO_Final_{Path(filename).stem}.xlsx"
    out_path = GENERATED_DIR / out_filename
    try:
        generate_format_report(result, str(out_path), course_meta or {})
    except Exception:
        logger.exception("Report generation failed")
        out_filename = ""

    payload = _build_response(result, out_filename, target_pct / 100.0,
                              course_meta or {})
    payload["source_filename"] = filename

    # Persist to the database (best effort — the API works without a DB)
    try:
        _save_to_db(payload, course_meta or {}, str(out_path))
    except Exception as db_err:
        logger.warning("Database save skipped: %s", db_err)

    return payload


def _save_to_db(payload: dict, meta: dict, report_path: str) -> None:
    from app.db.database import SessionLocal
    from app.models import orm

    db = SessionLocal()
    try:
        course = (db.query(orm.Course)
                  .filter_by(course_code=meta.get("course_code") or "A0203",
                             academic_year=meta.get("academic_year") or "N/A",
                             semester=meta.get("semester") or "N/A")
                  .first())
        if course is None:
            course = orm.Course(
                course_code=meta.get("course_code") or "A0203",
                course_name=meta.get("course_name") or "Course",
                academic_year=meta.get("academic_year") or "N/A",
                semester=meta.get("semester") or "N/A",
                faculty_name=meta.get("faculty_name") or "Faculty",
            )
            db.add(course)
            db.flush()
        db.add(orm.ComputationResult(course_id=course.id,
                                     result_json=payload,
                                     report_path=report_path))
        db.commit()
        logger.info("Saved computation result for course id=%s", course.id)
    finally:
        db.close()


@router.post("/api/format/calculate")
async def format_calculate(req: FormatCalcRequest):
    try:
        meta = {
            "course_name": req.course_name or "",
            "academic_year": req.academic_year or "",
            "faculty_name": req.faculty_name or "",
        }
        payload = process_format_file(req.filename, req.benchmark_pct,
                                      req.target_pct, meta,
                                      drop_overrides=req.drop_overrides)
        return JSONResponse(content=payload)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("FORMAT calculation failed")
        raise HTTPException(status_code=500, detail=f"Calculation failed: {e}")
