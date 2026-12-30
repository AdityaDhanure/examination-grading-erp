from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.routers.system import router as system_router


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "REST API for examination planning, eligibility, "
        "assessment management and result processing."
    ),
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    debug=settings.DEBUG,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(system_router)


@app.get("/", tags=["System"])
def root():

    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "message": (
            "Welcome to the Examinations "
            "and Grading ERP API"
        ),
    }