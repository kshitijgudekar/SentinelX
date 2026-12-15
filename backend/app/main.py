from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.api.platform_routes import router as platform_router

app = FastAPI(
    title="SentinelX API",
    description="Defensive cyber event analysis and incident investigation API.",
    version="0.1.0",
)

# Development origins only. Restrict these before public deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Content-Type", "Authorization"],
)
app.include_router(router, prefix="/api")
app.include_router(platform_router, prefix="/api")


@app.get("/", tags=["root"])
def root():
    return {"name": "SentinelX", "status": "development", "docs": "/docs"}
