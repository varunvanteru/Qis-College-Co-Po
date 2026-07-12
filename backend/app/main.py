from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import upload, calculate, download, mapping, results, wizard, format_router

app = FastAPI(title="CO-PO Attainment System")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For MVP. In production, restrict to frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload.router)
app.include_router(calculate.router)
app.include_router(download.router)
app.include_router(mapping.router)
app.include_router(results.router)
app.include_router(wizard.router)
app.include_router(format_router.router)

@app.get("/")
async def root():
    return {"message": "CO-PO Attainment System API is running"}

