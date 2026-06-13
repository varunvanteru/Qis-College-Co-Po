# pyrefly: ignore [missing-import]
from fastapi import APIRouter, HTTPException
from pathlib import Path
from app.models.schemas import CalculationRequest, CalculationResponse, COPOMapping
from app.services.excel_parser import parse_workbook
from app.services.internal_engine import run_internal_engine
from app.services.external_engine import run_external_engine
from app.services.survey_engine import run_survey_engine
from app.services.attainment_engine import calculate_attainment
from app.services.report_generator import generate_report
from app.routers.results import store_results
from sqlalchemy.orm import Session
from fastapi import Depends
from app.db.database import get_db
from app.services.db_service import save_calculation_results
import os

router = APIRouter()
UPLOAD_DIR = Path("uploads")
GENERATED_DIR = Path("generated")
GENERATED_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/api/calculate", response_model=CalculationResponse)
async def calculate_attainment_api(request: CalculationRequest, db: Session = Depends(get_db)):
    file_path = UPLOAD_DIR / request.filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found. Please upload again.")
        
    try:
        # 1. Parse Excel
        parsed = parse_workbook(str(file_path))
        
        # 2. Internal Engine
        internal_res = run_internal_engine(
            students=parsed.internal_students,
            num_cos=parsed.num_cos,
            threshold_pct=request.cie_threshold,
            precomputed_assessment_pcts=parsed.internal_assessment_pcts
        )
        
        # 3. External Engine
        external_res = run_external_engine(
            students=parsed.external_students,
            num_cos=parsed.num_cos,
            threshold_pct=request.see_threshold,
            co_max_marks=parsed.external_co_max_marks
        )
        
        # 4. Survey Engine
        survey_res = run_survey_engine(
            responses=parsed.survey_responses
        )
        
        # Default mapping if none provided
        mapping = request.co_po_mapping
        if not mapping:
            # Verified fallback mapping from the workbook
            # Only non-zero values are included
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
            
        # 5. Attainment Engine
        attainment_res = calculate_attainment(internal_res, external_res, survey_res, mapping)
        
        # 6. Report Generator
        out_filename = f"Attainment_{request.filename}"
        out_filepath = GENERATED_DIR / out_filename
        
        course_name = request.course_name or "Circuits & Networks - I"
        academic_year = request.academic_year or "2016 - 2017"
        faculty_name = request.faculty_name or "Dr. B. Venkata Prasanth"
        
        generate_report(attainment_res, str(out_filepath), course_name, faculty_name, academic_year)
        
        response = CalculationResponse(
            internal=internal_res,
            external=external_res,
            survey=survey_res,
            attainment=attainment_res,
            report_filename=out_filename,
            message="Calculation completed successfully"
        )
        
        # 7. Store results into PostgreSQL Database
        try:
            save_calculation_results(
                db=db,
                parsed_data=parsed,
                calculation_res=response,
                mapping=mapping,
                course_name=course_name,
                academic_year=academic_year,
                faculty_name=faculty_name,
                semester="1", # Default as requested
                course_code="DEFAULT-CODE" # Default as requested
            )
        except Exception as db_err:
            print(f"Warning: Failed to save to database: {db_err}")
            # We still return the response even if DB save fails for MVP resilience
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")

