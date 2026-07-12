from fastapi import APIRouter, UploadFile, File, HTTPException
import os
import shutil
from pathlib import Path
from app.services.excel_parser import parse_workbook
from app.services.format_engine import is_format_workbook, parse_format_workbook

router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Only .xlsx or .xls files are allowed")

    file_path = UPLOAD_DIR / file.filename
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # RAW FORMAT workbook (faculty uploads raw marks; system computes all)
        if is_format_workbook(str(file_path)):
            raw = parse_format_workbook(str(file_path))
            return {
                "filename": file.filename,
                "sheets": ["Internal Evaluation", "External Evaluation", "Course End Survey"],
                "num_students": len(raw["internal"]["students"]),
                "num_cos": len(raw["co_labels"]),
                "is_format": True,
                "message": "FORMAT workbook uploaded — raw marks detected, "
                           "all values will be calculated by the system",
            }

        # Legacy completed workbook
        parsed = parse_workbook(str(file_path))
        num_students = len(parsed.internal_students)

        return {
            "filename": file.filename,
            "sheets": parsed.sheet_names,
            "num_students": num_students,
            "num_cos": parsed.num_cos,
            "is_format": False,
            "message": "File uploaded and parsed successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
