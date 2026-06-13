from fastapi import APIRouter
from typing import Optional

router = APIRouter()

# In-memory store for the latest calculation results (Phase 1 MVP)
_latest_results: Optional[dict] = None


def store_results(results: dict):
    """Called by the calculate router after a successful computation."""
    global _latest_results
    _latest_results = results


def get_stored_results() -> Optional[dict]:
    """Return the latest stored results."""
    return _latest_results


@router.get("/api/results")
async def get_results():
    if _latest_results is None:
        return {
            "status": "no_data",
            "message": "No calculations have been performed yet. Please upload a workbook and run calculations first.",
        }
    return {"status": "ok", "data": _latest_results}
