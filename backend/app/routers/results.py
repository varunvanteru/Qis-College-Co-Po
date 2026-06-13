from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional
from app.db.database import get_db
from app.models import orm

router = APIRouter()

def store_results(results: dict):
    # Deprecated for MVP, we now save via db_service during calculate
    pass

@router.get("/api/results")
async def get_results(db: Session = Depends(get_db)):
    # Fetch the most recent computation result from PostgreSQL
    latest_comp = db.query(orm.ComputationResult).order_by(desc(orm.ComputationResult.computed_at)).first()
    
    if latest_comp is None:
        return {
            "status": "no_data",
            "message": "No calculations have been performed yet. Please upload a workbook and run calculations first.",
        }
    return {"status": "ok", "data": latest_comp.result_json}
