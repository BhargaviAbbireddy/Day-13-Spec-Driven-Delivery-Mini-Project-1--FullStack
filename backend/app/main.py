import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.exceptions import AppProblemError, app_problem_handler, problem_response
from app.routers import auth, health, tickets

logger = logging.getLogger("ticket_sla_api")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

settings.validate_runtime_secrets()

app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="Spec-Driven Employee Support Ticket System with Weekend-Aware SLA Tracking",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppProblemError, app_problem_handler)  # type: ignore[arg-type]


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return problem_response(
        status_code=exc.status_code,
        title="HTTP Error",
        detail=str(exc.detail),
        instance=str(request.url.path),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    sanitized_errors = [
        {
            "loc": list(err.get("loc", [])),
            "msg": err.get("msg", "Invalid value"),
            "type": err.get("type", "validation_error"),
        }
        for err in exc.errors()
    ]
    return problem_response(
        status_code=422,
        title="Validation Error",
        detail="One or more request fields failed validation.",
        instance=str(request.url.path),
        error_type="https://example.local/problems/validation-error",
        errors=sanitized_errors,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error on %s", request.url.path)
    return problem_response(
        status_code=500,
        title="Internal Server Error",
        detail="An unexpected server error occurred.",
        instance=str(request.url.path),
    )


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    logger.info("request_id=%s method=%s path=%s status=%s duration_ms=%s",
                request_id, request.method, request.url.path, response.status_code, elapsed_ms)
    return response


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(tickets.router)
