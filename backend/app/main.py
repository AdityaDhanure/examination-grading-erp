from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config.settings import settings
from app.routers.system import router as system_router
from app.routers.administration import router as administration_router
from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.academic import router as academic_router
from app.routers.examination import router as examination_router
from app.routers.eligibility import router as eligibility_router
from app.routers.assessment import router as assessment_router
from app.routers.results import router as results_router
from app.routers.reports import router as reports_router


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


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):

    errors = [
        {
            "loc": list(error["loc"]),
            "msg": "Invalid request value",
            "type": error["type"],
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content={"detail": errors},
    )


app.include_router(system_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(academic_router)
app.include_router(examination_router)
app.include_router(eligibility_router)
app.include_router(assessment_router)
app.include_router(results_router)
app.include_router(reports_router)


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

app.include_router(administration_router)
