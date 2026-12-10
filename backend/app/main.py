from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.api.v1 import assessments, attempts, auth, curriculum, learners, questions
from app.core.config import settings
from app.db.session import get_db

app = FastAPI(title="AlgoAdapt", version="2.0", openapi_url="/api/v1/openapi.json",
              docs_url="/api/v1/docs", redoc_url="/api/v1/redoc")
app.add_middleware(CORSMiddleware, allow_origins=list(dict.fromkeys([
    "http://localhost:5173", "http://127.0.0.1:5173",
    *[origin.strip() for origin in settings.frontend_origins.split(",") if origin.strip()]])),
    allow_credentials=True, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])


def error(request, status, code, message, fields=None, headers=None):
    return JSONResponse(status_code=status, content={"code": code, "message": message,
        "request_id": getattr(request.state, "request_id", str(uuid4())), "field_errors": fields or []}, headers=headers)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request.state.request_id = str(uuid4())
    try:
        response = await call_next(request)
    except Exception:
        response = error(request, 500, "INTERNAL_ERROR", "An unexpected error occurred")
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"message": str(exc.detail)}
    return error(request, exc.status_code, detail.get("code", f"HTTP_{exc.status_code}"),
                 detail.get("message", "Request failed"), headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Pydantic's input/context may contain passwords or submitted code; omit both.
    return error(request, 422, "VALIDATION_ERROR", "Request validation failed",
                 [{"field": ".".join(map(str, e["loc"])), "type": e["type"]} for e in exc.errors()])


@app.get("/api/v1/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, {"code": "DATABASE_UNAVAILABLE", "message": "Database unavailable"}) from None
    return {"status": "ok", "database": "connected", "llm_provider": settings.llm_provider,
            "llm_model": settings.llm_model}


for router in (auth.router, curriculum.router, questions.router, assessments.router, attempts.router, learners.router):
    app.include_router(router, prefix="/api/v1")
