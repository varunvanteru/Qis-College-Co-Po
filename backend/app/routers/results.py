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
    # Fetch the most recent computation result from the database.
    # Degrade gracefully when the DB is unreachable — the app must keep
    # working from the in-browser session data.
    try:
        latest_comp = db.query(orm.ComputationResult).order_by(desc(orm.ComputationResult.computed_at)).first()
    except Exception:
        return {
            "status": "no_data",
            "message": "Database unavailable — results are kept in the browser session only.",
        }

    if latest_comp is None:
        return {
            "status": "no_data",
            "message": "No calculations have been performed yet. Please upload a workbook and run calculations first.",
        }
    return {"status": "ok", "data": latest_comp.result_json}
