from fastapi import APIRouter
from app.models.schemas import COPOMapping, MappingResponse

router = APIRouter()

# In-memory storage for MVP. In Phase 2, this will be in PostgreSQL.
current_mapping = None

@router.get("/api/mapping", response_model=COPOMapping)
async def get_mapping():
    global current_mapping
    if current_mapping:
        return current_mapping
    # Return default empty structure if none saved
    return COPOMapping(
        mapping={},
        po_ids=[],
        co_ids=[]
    )

@router.post("/api/mapping", response_model=MappingResponse)
async def save_mapping(mapping: COPOMapping):
    global current_mapping
    current_mapping = mapping
    return MappingResponse(
        mapping=mapping,
        message="Mapping saved successfully"
    )
