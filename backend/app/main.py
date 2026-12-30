from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="Examinations and Grading ERP",
    description=(
        "REST API for examination planning, eligibility, "
        "assessment management and result processing."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["System"])
def root():
    return {
        "application": "Examinations and Grading ERP",
        "version": "0.1.0",
        "status": "running",
        "message": "Welcome to the Examinations and Grading ERP API",
    }


@app.get("/api/v1/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "examination-grading-backend",
        "version": "0.1.0",
    }